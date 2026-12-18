"""Mục 20.3. Nhận dạng nguồn, quản lý vùng tự vẽ và từ chối lưu một phần."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from io import BytesIO
import json
import multiprocessing
import os
from pathlib import Path
import shutil
from threading import Barrier
from unittest.mock import Mock

import pytest

import main
import roi_drawer
from dashboard import web_app as web
from evaluation.benchmark import SystemBenchmark
from roi import ROIManager, storage
from roi.source import FileROI, resolve_roi
from roi.storage import ROIConflict, ROIError, write_roi
from utils.config_loader import ConfigError
from video_catalog import load_catalog, sha256


ROOT = Path(__file__).resolve().parents[1]
SCENE = "gemini_generated_video_144e1ad8"
MOVIE = ROOT / "data/videos" / (SCENE + ".mp4")
ORIGINAL = ROOT / "configs" / ("roi_" + SCENE + ".json")
WRONG = ROOT / "configs/roi_gemini_generated_video_1b48ceb7.json"
GOOD = [[1, 1], [200, 1], [200, 200]]
OTHER = [[600, 300], [800, 300], [600, 720]]
LINE = [[1, 1], [4, 4], [9, 9]]


@pytest.fixture
def scene(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("data/videos").mkdir(parents=True)
    Path("configs").mkdir()
    path = Path(shutil.copyfile(MOVIE, "data/videos/renamed.mp4"))
    shutil.copyfile(ORIGINAL, Path("configs") / ORIGINAL.name)
    return path


def payload(movie, polygons=None):
    info = web.get_roi_config(movie.name)
    return dict(video=movie.name, polygons=[GOOD] if polygons is None else polygons,
                resolution=dict(width=1280, height=720), source_sha256=info["source_sha256"],
                revision=info["revision"])


def post(body, role="admin"):
    handler = Mock(path="/api/roi/save", client_address=("127.0.0.1", 4321), wfile=BytesIO())
    handler._read_json_body.return_value = body, True
    handler._is_local_request.return_value = True
    handler._get_current_user.return_value = dict(username="tester", full_name="Thử", role=role)
    handler._require_roles.side_effect = lambda *a, **kw: web.DashboardHandler._require_roles(handler, *a, **kw)
    web.DashboardHandler.do_POST(handler)
    return handler.send_response.call_args.args[0], json.loads(handler.wfile.getvalue())


def test_all_sources_and_approved_variants(monkeypatch, tmp_path):
    # Chỉ đọc bộ đối chứng. Không phụ thuộc bản vẽ riêng của người dùng.
    monkeypatch.chdir(tmp_path)
    for item in load_catalog(ROOT / "configs/video_catalog.json"):
        source = FileROI.open(ROOT / item["video_path"])
        assert source.digest == item["sha256"]
        assert source.select() == Path(item["roi_path"])
        for key in ("roi_path", "baseline_roi_path"):
            if key in item:
                assert source.load(ROOT / item[key]).polygons
    scene = FileROI.open(ROOT / "data/videos/video test.mp4")
    assert scene.load(ROOT / "configs/roi_video_test.json").polygons
    assert scene.load(ROOT / "configs/roi_video_test_version_a.json").polygons != scene.load(
        ROOT / "configs/roi_video_test_version_b.json").polygons
    for movie in (ROOT / "data/videos").glob("*.mp4"):
        if movie.stem.startswith(("gemini_generated_video_", "5fd65760-")):
            clip = FileROI.open(movie)
            assert clip.approved and clip.load(ROOT / clip.select()).polygons


@pytest.mark.parametrize("options", [[], ["--edge-roi"], ["--roi-crop"]])
def test_cli_rejects_wrong_same_size_before_creating_db(scene, options, capsys):
    with pytest.raises(SystemExit) as exc:
        main.main(["--source", str(scene), "--config", str(WRONG), "--db", "test.db",
                   "--evidence-dir", "ev", "--headless", *options])
    assert exc.value.code == 2 and "không khớp SHA-256" in capsys.readouterr().err
    assert not Path("test.db").exists() and not Path("ev").exists()


def test_benchmark_cannot_borrow_roi(tmp_path):
    with pytest.raises(ConfigError, match="ROI"):
        SystemBenchmark(source=str(MOVIE), config_path=str(WRONG)).run_benchmark(False)


def test_renamed_clip_keeps_camera_and_reference(scene):
    assert resolve_roi(scene).camera_id == SCENE
    assert web.get_roi_videos_list()[0]["has_roi"]
    roi = Path("configs") / ORIGINAL.name
    assert sha256(roi) == sha256(ORIGINAL)
    with pytest.raises(ROIError):
        FileROI.open(scene).editor(roi)
    assert web.save_roi_config(payload(scene, [GOOD, OTHER]))["ok"]
    assert sha256(roi) == sha256(ORIGINAL)
    assert resolve_roi(scene).camera_id == SCENE
    assert resolve_roi(scene).polygons == web.get_roi_config(scene.name)["polygons"] == [GOOD, OTHER]
    assert resolve_roi(scene, roi).polygons == ROIManager(str(ORIGINAL)).polygons


def test_copied_or_tampered_config_cannot_borrow_identity(scene):
    # Đúng tên lẫn mã camera nhưng tọa độ thuộc cảnh khác.
    roi = Path("configs") / ORIGINAL.name
    data = json.loads(WRONG.read_bytes())
    data["camera_id"] = SCENE
    roi.write_text(json.dumps(data), encoding="utf8")
    with pytest.raises(ROIError):
        resolve_roi(scene)
    assert not web.get_roi_videos_list()[0]["has_roi"]
    assert not web.get_roi_config(scene.name)["has_existing"]


def test_replaced_file_cannot_reuse_previous_roi_or_stale_tab(scene, roi_db):
    old = payload(scene)
    assert web.save_roi_config(old)["ok"]
    previous = FileROI.open(scene).local
    before = previous.read_bytes()
    with scene.open("ab") as stream:
        stream.write(b"new content")
    shutil.copyfile(ORIGINAL, "configs/roi_renamed.json")
    shutil.copyfile(ORIGINAL, "configs/roi_camera1.json")
    assert not web.get_roi_config(scene.name)["has_existing"]
    with pytest.raises(ROIError):
        resolve_roi(scene)
    with pytest.raises(ROIError):
        resolve_roi(scene, previous)
    assert post(old)[0] == 409
    assert not roi_db.get_audit_logs()
    assert previous.read_bytes() == before
    assert web.save_roi_config(payload(scene))["ok"]
    assert resolve_roi(scene).camera_id != SCENE
    assert resolve_roi(scene).polygons == [GOOD]


@pytest.mark.parametrize("force", [False, True])
def test_no_automatic_recording_without_roi(scene, monkeypatch, force):
    scene.write_bytes(b"unregistered")
    shutil.copyfile(ORIGINAL, "configs/roi_camera1.json")
    capture = Mock()
    monkeypatch.setattr(web.cv2, "VideoCapture", capture)
    monkeypatch.setattr(web, "_ACTIVE_STREAM_TOKENS", {})
    monkeypatch.setattr(web, "build_evidence_from_settings", Mock())
    handler = Mock()
    web.DashboardHandler.stream_ai_video(handler, scene.name, 1, save_evidence=True, force_save=force)
    assert handler.send_error.call_args.args[0] == 422
    handler.send_response.assert_not_called()
    assert not web._ACTIVE_STREAM_TOKENS
    capture.assert_not_called()
    web.build_evidence_from_settings.assert_not_called()


@pytest.mark.parametrize("bad", [
    [], None, [LINE], [GOOD, LINE], [GOOD, [[1, 1], [10, 10]]],
    [[[1, 1], [40, 40], [1, 40], [40, 1]]],
    [[[1, 1], [1, 1], [2, 3], [6, 3]]],
    [[[1, 1], [10, 5], [2, -1]]], [[[1, 1], [1281, 1], [2, 3]]],
    [[[1, 1], [10, 5], [2, 721]]], [[[1, 1], [10, 5], [2]]],
    [[[1, 1], [10, 5], [True, 2]]], [[[1, 1], [10, 5], [1.1, 2]]],
    [[[1, 1], [10, 5], [float("nan"), 2]]], [[[1, 1], [10, 5], [2, float("inf")]]],
])
def test_web_and_opencv_keep_previous_on_invalid_geometry(scene, bad):
    src = FileROI.open(scene)
    write_roi(src.local, [GOOD], 1280, 720, SCENE, source_sha256=src.digest)
    before = src.local.read_bytes()
    result = web.save_roi_config({**payload(scene), "polygons": bad})
    assert not result["ok"] and not result.get("conflict") and not result.get("storage_error")
    with pytest.raises(ROIError):
        roi_drawer.save_roi_config(bad, 1280, 720, target_path=src.local)
    assert src.local.read_bytes() == before and resolve_roi(scene).polygons == [GOOD]
    assert not list(src.local.parent.glob("*.tmp"))


@pytest.mark.parametrize("res", [None, {}, {"width": 0, "height": 720}, {"width": 720, "height": 1280},
                                 {"width": 1280.0, "height": 720}, {"width": 1280, "height": -1}])
def test_web_checks_actual_decoded_size(scene, res):
    data = payload(scene)
    assert not web.save_roi_config({**data, "resolution": res})["ok"]
    assert not FileROI.open(scene).local.exists()


@pytest.fixture
def roi_db(scene, monkeypatch):
    database = web.ViolationDatabase("data/roi.db")
    monkeypatch.setattr(web, "db", database)
    return database


def block_roi_log(database):
    with closing(database.get_connection()) as conn, conn:
        conn.execute("""CREATE TRIGGER block_log BEFORE INSERT ON audit_logs
                        WHEN NEW.action='ROI_SAVE'
                        BEGIN SELECT RAISE(ABORT, 'audit unavailable'); END""")


def test_saved_roi_survives_failed_audit_and_reconciles_once(scene, roi_db, monkeypatch):
    data = payload(scene)
    block_roi_log(roi_db)
    status, saved = post(data)
    target = FileROI.open(scene).local
    assert resolve_roi(scene).polygons == [GOOD]
    assert status == 202 and saved["ok"] and saved["audit_pending"]
    assert saved["revision"] == sha256(target)
    assert web.get_roi_config(scene.name)["audit_pending"]
    assert post(data)[0] == 409
    blocked, reply = post(payload(scene, [OTHER]))
    assert blocked == 503 and not reply["ok"]
    assert sha256(target) == saved["revision"]
    assert not roi_db.get_audit_logs()
    with closing(roi_db.get_connection()) as conn, conn:
        conn.execute("DROP TRIGGER block_log")
    reopened = web.ViolationDatabase(roi_db.db_path)
    monkeypatch.setattr(web, "db", reopened)
    for _ in range(2):
        config = web.get_roi_config(scene.name)
        assert not config["audit_pending"] and config["revision"] == saved["revision"]
    assert post(data)[0] == 409
    log, = reopened.get_audit_logs()
    assert (log["username"], log["action"], log["target_id"]) == ("tester", "ROI_SAVE", scene.name)
    assert saved["revision"] in log["details"]


def test_read_only_audit_store_prevents_replacement(scene, roi_db, monkeypatch):
    assert post(payload(scene))[0] == 200
    target = FileROI.open(scene).local
    old = target.read_bytes()
    connect = roi_db.get_connection

    def readonly():
        conn = connect()
        conn.execute("PRAGMA query_only=ON")
        return conn

    monkeypatch.setattr(roi_db, "get_connection", readonly)
    status, result = post(payload(scene, [OTHER]))
    assert target.read_bytes() == old
    assert status == 500 and not result["ok"]
    assert len(roi_db.get_audit_logs()) == 1


def test_interrupted_save_recovered_at_startup_without_editor(scene, roi_db, monkeypatch):
    def interrupted(*args, **kwargs):
        raise SystemExit

    with monkeypatch.context() as patch:
        patch.setattr(roi_db, "log_audit", interrupted)
        with pytest.raises(SystemExit):
            post(payload(scene))
    assert resolve_roi(scene).polygons == [GOOD] and not roi_db.get_audit_logs()
    monkeypatch.setattr(web, "ThreadingHTTPServer", Mock())
    monkeypatch.setattr(web, "_dashboard_cfg", None)
    monkeypatch.setattr(web, "DB_PATH", None)
    shutil.copyfile(ROOT / "configs/bytetrack_custom.yaml", "configs/bytetrack_custom.yaml")
    for _ in range(2):
        web.run_dashboard(db_path=roi_db.db_path, cfg=main.load_settings(str(ROOT / "configs/settings.yaml")))
    assert [r["action"] for r in roi_db.get_audit_logs()] == ["ROI_SAVE"]


def test_interruption_before_replace_never_logs_success_and_allows_retry(scene, roi_db, monkeypatch):
    data = payload(scene)
    with monkeypatch.context() as patch:
        patch.setattr(storage.os, "replace", Mock(side_effect=SystemExit))
        with pytest.raises(SystemExit):
            post(data)
    assert not FileROI.open(scene).local.exists()
    assert not web.get_roi_config(scene.name)["audit_pending"]
    assert not roi_db.get_audit_logs()
    assert post(data)[0] == 200
    assert [r["action"] for r in roi_db.get_audit_logs()] == ["ROI_SAVE"]


def test_recovery_does_not_claim_or_overwrite_another_revision(scene, roi_db):
    block_roi_log(roi_db)
    post(payload(scene))
    src = FileROI.open(scene)
    newer = write_roi(src.local, [OTHER], 1280, 720, SCENE, source_sha256=src.digest)
    with closing(roi_db.get_connection()) as conn, conn:
        conn.execute("DROP TRIGGER block_log")
    config = web.get_roi_config(scene.name)
    assert config["revision"] == newer["revision"] and config["polygons"] == [OTHER]
    assert [r["action"] for r in roi_db.get_audit_logs()] == ["ROI_SAVE_UNVERIFIED"]


def test_post_permissions_audit_conflict_and_frame_digest(scene, roi_db):
    data = payload(scene)
    handler = Mock(path="/api/roi/frame?video=renamed.mp4", wfile=BytesIO())
    web.DashboardHandler.do_GET(handler)
    handler.send_header.assert_any_call("X-Source-SHA256", data["source_sha256"])
    handler.send_header.assert_any_call("Cache-Control", "no-store")
    assert handler.wfile.getvalue().startswith(b"\xff\xd8")
    assert post(data, role="officer")[0] == 403
    assert post({**data, "polygons": [GOOD, LINE]})[0] == 400
    assert not roi_db.get_audit_logs()
    status, saved = post(data)
    assert status == 200 and saved["total_regions"] == 1
    assert post({**data, "polygons": [OTHER]})[0] == 409
    assert resolve_roi(scene).polygons == [GOOD]
    assert post({**data, "revision": saved["revision"], "polygons": [OTHER]})[0] == 200
    assert resolve_roi(scene).polygons == [OTHER]
    logs = roi_db.get_audit_logs()
    assert [row["action"] for row in logs] == ["ROI_SAVE", "ROI_SAVE"]
    assert saved["revision"] in logs[0]["details"]


@pytest.mark.parametrize("fault", ["sync", "verify", "replace"])
def test_storage_failure_preserves_old_bytes_and_cleans_temp(scene, roi_db, monkeypatch, fault):
    src = FileROI.open(scene)
    write_roi(src.local, [GOOD], 1280, 720, SCENE, source_sha256=src.digest)
    prev = src.local.read_bytes()
    data = payload(scene, [OTHER])
    if fault == "verify":
        monkeypatch.setattr(storage, "ROIManager", Mock(return_value=Mock(polygons=[])))
    else:
        method = "fsync" if fault == "sync" else "replace"
        monkeypatch.setattr(storage.os, method, Mock(side_effect=PermissionError("unavailable")))
    status, response = post(data)
    assert status == (400 if fault == "verify" else 500) and not response["ok"]
    assert not web.get_roi_config(scene.name)["audit_pending"]
    assert not roi_db.get_audit_logs()
    assert src.local.read_bytes() == prev
    assert not list(src.local.parent.glob("*.tmp"))


def test_two_writers_cannot_commit_same_revision(tmp_path):
    dest = tmp_path / "roi.json"
    barrier = Barrier(2)

    def attempt(poly):
        barrier.wait(timeout=10)
        try:
            write_roi(dest, [poly], 1280, 720, "cam", expected_revision="")
            return True
        except ROIConflict:
            return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sum(pool.map(attempt, [GOOD, OTHER])) == 1
    assert ROIManager(str(dest)).polygons in ([GOOD], [OTHER])
    assert not list(tmp_path.glob("*.tmp"))


def _paused_drawer(path, digest, version, pipe):
    """Dừng đúng sau kiểm tra phiên bản, trước khi OpenCV công bố tệp thật."""
    replace = os.replace

    def pause(temp, target):
        pipe.send("ready")
        command = pipe.recv()
        if command == "crash":
            os._exit(17)
        if command == "race":
            pipe.poll(1.5)
        replace(temp, target)

    storage.os.replace = pause
    try:
        saved = roi_drawer.save_roi_config([OTHER], 1280, 720, SCENE, target_path=path,
                                           source_sha256=digest, expected_revision=version)
        pipe.send(saved["revision"])
    finally:
        storage.os.replace = replace
        pipe.close()


def _paused_dashboard(db_path, data, pipe):
    """Cho Dashboard khác đọc đúng lúc ý định đã commit, tệp sắp được thay."""
    web.db = web.ViolationDatabase(db_path)
    connect = web.db.get_connection

    def trace(statement):
        if statement == "BEGIN IMMEDIATE":
            pipe.send("ready")
            pipe.recv()
            pipe.poll(1.5)

    def traced_connection():
        conn = connect()
        conn.set_trace_callback(trace)
        return conn

    web.db.get_connection = traced_connection
    pipe.send(post(data))
    pipe.close()


@pytest.fixture
def paused_writer(scene):
    processes = []

    def start(database=None):
        ctx = multiprocessing.get_context("spawn")
        parent, child = ctx.Pipe()
        source = FileROI.open(scene)
        path, version, _, _ = source.editor()
        if database is None:
            proc = ctx.Process(target=_paused_drawer, args=(path, source.digest, version, child))
        else:
            proc = ctx.Process(target=_paused_dashboard, args=(database.db_path, payload(scene), child))
        proc.start()
        child.close()
        processes.append((parent, proc))
        assert parent.poll(45) and parent.recv() == "ready"
        return parent, proc

    yield start
    for pipe, proc in processes:
        pipe.close()
        proc.join(10)
        assert proc.exitcode in (0, 17)
        proc.close()


@pytest.mark.parametrize("existing", [False, True])
def test_web_cannot_publish_over_concurrent_opencv_save(scene, roi_db, paused_writer, existing):
    if existing:
        assert web.save_roi_config(payload(scene, [GOOD, OTHER]))["ok"]
    request = payload(scene)
    pipe, proc = paused_writer()
    pipe.send("race")
    status, result = post(request)
    assert pipe.poll(10)
    winner = pipe.recv()
    proc.join(10)
    assert proc.exitcode == 0
    assert status == 409 and result["conflict"]
    assert not roi_db.get_audit_logs()
    src = FileROI.open(scene)
    assert sha256(src.local) == winner and src.load().polygons == [OTHER]
    assert not list(src.local.parent.glob("*.tmp"))
    assert post(payload(scene))[0] == 200
    assert [log["action"] for log in roi_db.get_audit_logs()] == ["ROI_SAVE"]


def test_other_dashboard_cannot_cancel_active_save_on_reload(scene, roi_db, paused_writer):
    pipe, proc = paused_writer(roi_db)
    pipe.send("race")
    web.get_roi_config(scene.name)
    assert pipe.poll(10)
    status, result = pipe.recv()
    proc.join(10)
    assert proc.exitcode == 0
    assert status == 200 and not result["audit_pending"]
    assert resolve_roi(scene).polygons == [GOOD]
    assert [log["action"] for log in roi_db.get_audit_logs()] == ["ROI_SAVE"]


def test_busy_roi_does_not_block_another_file_or_record_a_false_save(scene, roi_db, paused_writer):
    data = payload(scene)
    pipe, proc = paused_writer()
    try:
        other = FileROI.open(scene).local.with_name("vùng khác.json")
        write_roi(other, [GOOD], 1280, 720, SCENE, expected_revision="")
        assert ROIManager(str(other)).polygons == [GOOD]
        status, result = post(data)
        assert status == 409 and result["conflict"]
        assert not roi_db.get_audit_logs()
        assert not FileROI.open(scene).local.exists()
    finally:
        pipe.send("release")
    assert pipe.poll(10)
    winner = pipe.recv()
    proc.join(10)
    assert proc.exitcode == 0 and winner == sha256(FileROI.open(scene).local)


def test_crashed_writer_releases_lock_and_next_save_cleans_only_its_temp(scene, paused_writer):
    data = payload(scene)
    src = FileROI.open(scene)
    pipe, proc = paused_writer()
    other_temp = src.local.parent / "unrelated.tmp"
    other_temp.write_bytes(b"other")
    pipe.send("crash")
    proc.join(10)
    assert proc.exitcode == 17
    assert not src.local.exists()
    assert web.save_roi_config(data)["ok"]
    assert src.load().polygons == [GOOD]
    assert list(src.local.parent.glob("*.tmp")) == [other_temp]
    assert other_temp.read_bytes() == b"other"


def test_identical_drawer_save_consumes_revision_even_in_same_second(scene, monkeypatch):
    monkeypatch.setattr(storage.time, "strftime", lambda *args: "2026-01-01 12:00:00")
    source = FileROI.open(scene)

    def draw(version):
        return roi_drawer.save_roi_config([GOOD], 1280, 720, SCENE, target_path=source.local,
                                          source_sha256=source.digest, expected_revision=version)

    first = draw("")["revision"]
    second = draw(first)["revision"]
    assert second != first
    with pytest.raises(ROIConflict):
        draw(first)


@pytest.mark.parametrize("keys,saved", [("q", False), ("sq", True)])
def test_opencv_s_explicitly_saves_bound_roi_q_never_writes(scene, monkeypatch, keys, saved):
    for name in ("namedWindow", "resizeWindow", "setMouseCallback", "imshow", "destroyAllWindows"):
        monkeypatch.setattr(roi_drawer.cv2, name, Mock())
    actions = iter(keys)

    def wait(_):
        roi_drawer.current_polygon = GOOD.copy()
        return ord(next(actions))

    monkeypatch.setattr(roi_drawer.cv2, "waitKey", wait)
    assert roi_drawer.run_roi_tool(str(scene))
    assert FileROI.open(scene).local.exists() == saved
    if saved:
        assert resolve_roi(scene).polygons[-1] == GOOD
    assert sha256(Path("configs") / ORIGINAL.name) == sha256(ORIGINAL)
