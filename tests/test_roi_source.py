"""Mục 20.3. Nhận dạng nguồn, quản lý vùng tự vẽ và từ chối lưu một phần."""
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import json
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


def test_replaced_file_cannot_reuse_previous_roi_or_stale_tab(scene, monkeypatch):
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
    monkeypatch.setattr(web, "db", Mock())
    assert post(old)[0] == 409
    web.db.log_audit.assert_not_called()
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


def test_post_permissions_audit_conflict_and_frame_digest(scene, monkeypatch):
    monkeypatch.setattr(web, "db", Mock())
    data = payload(scene)
    handler = Mock(path="/api/roi/frame?video=renamed.mp4", wfile=BytesIO())
    web.DashboardHandler.do_GET(handler)
    handler.send_header.assert_any_call("X-Source-SHA256", data["source_sha256"])
    handler.send_header.assert_any_call("Cache-Control", "no-store")
    assert handler.wfile.getvalue().startswith(b"\xff\xd8")
    assert post(data, role="officer")[0] == 403
    assert post({**data, "polygons": [GOOD, LINE]})[0] == 400
    web.db.log_audit.assert_not_called()
    status, saved = post(data)
    assert status == 200 and saved["total_regions"] == 1
    assert post({**data, "polygons": [OTHER]})[0] == 409
    assert resolve_roi(scene).polygons == [GOOD]
    assert post({**data, "revision": saved["revision"], "polygons": [OTHER]})[0] == 200
    assert resolve_roi(scene).polygons == [OTHER]
    assert web.db.log_audit.call_count == 2
    assert all(call.args[3] == "ROI_SAVE" for call in web.db.log_audit.call_args_list)


@pytest.mark.parametrize("fault", ["sync", "verify", "replace"])
def test_storage_failure_preserves_old_bytes_and_cleans_temp(scene, monkeypatch, fault):
    src = FileROI.open(scene)
    write_roi(src.local, [GOOD], 1280, 720, SCENE, source_sha256=src.digest)
    prev = src.local.read_bytes()
    data = payload(scene, [OTHER])
    monkeypatch.setattr(web, "db", Mock())
    if fault == "verify":
        monkeypatch.setattr(storage, "ROIManager", Mock(return_value=Mock(polygons=[])))
    else:
        method = "fsync" if fault == "sync" else "replace"
        monkeypatch.setattr(storage.os, method, Mock(side_effect=PermissionError("unavailable")))
    status, response = post(data)
    assert status == (400 if fault == "verify" else 500) and not response["ok"]
    web.db.log_audit.assert_not_called()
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
