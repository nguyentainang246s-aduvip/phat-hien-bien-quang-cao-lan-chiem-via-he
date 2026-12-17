"""Kiểm tra lưu hồ sơ bằng SQLite và JPEG thật trong thư mục riêng cho từng ca."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import sqlite3
from threading import Barrier
from unittest.mock import Mock

import cv2
import numpy as np
import pytest

from database import ViolationDatabase
from evidence import EvidenceSaver
from evidence import saver as images
from evidence.recorder import EvidenceRecorder
from tracking import TemporalVerifier
from violation import ViolationChecker


BOX = (10, 10, 30, 50)
ROI = [[[0, 0], [200, 0], [200, 120], [0, 120]]]
FRAME = np.full((120, 200, 3), 90, dtype=np.uint8)


def detection(tid=1, box=BOX):
    return {"track_id": tid, "box": box, "conf": 0.90,
            "spatial_res": {"overlap_pct": 95.0, "sidewalk_index": 2}}


@pytest.fixture
def recorder(tmp_path):
    return EvidenceRecorder(ViolationDatabase(str(tmp_path / "db.sqlite")),
                            EvidenceSaver(str(tmp_path / "ảnh")), "cam")


def rows(recorder):
    con = recorder.db.get_connection()
    try:
        return list(con.execute("SELECT * FROM violations ORDER BY id"))
    finally:
        con.close()


def assert_bundles(recorder, count):
    records = rows(recorder)
    assert len(records) == count
    paths = set()
    for row in records:
        assert row["status"] == "pending"
        for key in ("full_image_path", "crop_image_path", "raw_image_path"):
            p = Path(row[key])
            assert p.is_file() and p.stat().st_size > 0
            assert cv2.imdecode(np.fromfile(str(p), dtype=np.uint8), cv2.IMREAD_COLOR) is not None
            paths.add(p)
        assert hashlib.sha256(Path(row["full_image_path"]).read_bytes()).hexdigest() == row["evidence_sha256"]
    assert len(paths) == count * 3
    assert paths == {p for p in Path(recorder.saver.base_dir).rglob("*") if p.is_file()}


@pytest.mark.parametrize("layer", ["raw", "crops", "records"])
def test_partial_write_is_not_published(recorder, monkeypatch, layer):
    original = images._safe_imwrite

    def fail(path, img):
        if layer in Path(path).parts:
            Path(path).write_bytes(b"incomplete")
            return False
        return original(path, img)

    monkeypatch.setattr(images, "_safe_imwrite", fail)
    assert not recorder.record(detection(), FRAME)
    assert recorder.saved_count == 0 and recorder.failed_count == 1
    assert_bundles(recorder, 0)


def test_failed_rename_removes_only_current_files(recorder, monkeypatch):
    assert recorder.record(detection(), FRAME)
    rename = images.os.replace

    def broken(src, dst):
        if "records" in Path(dst).parts:
            raise PermissionError("simulated rename error")
        rename(src, dst)

    monkeypatch.setattr(images.os, "replace", broken)
    assert not recorder.record(detection(2, (35, 10, 55, 50)), FRAME)
    assert recorder.saved_count == 1
    assert_bundles(recorder, 1)


@pytest.mark.parametrize("layer", ["raw", "crops", "records"])
def test_required_hash_missing(recorder, monkeypatch, layer):
    digest = images._file_sha256
    monkeypatch.setattr(images, "_file_sha256", lambda p: "" if layer in Path(p).parts else digest(p))
    assert not recorder.record(detection(), FRAME)
    assert_bundles(recorder, 0)


def test_transient_error_never_links_half_a_bundle(recorder, monkeypatch):
    original = images._safe_imwrite
    calls = []

    def retry(path, image):
        calls.append(path)
        return False if len(calls) == 2 else original(path, image)

    monkeypatch.setattr(images, "_safe_imwrite", retry)
    assert recorder.record(detection(), FRAME)
    assert len(calls) == 5
    assert recorder.saved_count == 1 and recorder.failed_count == 0
    assert_bundles(recorder, 1)


def test_disabled_layers_and_empty_crop(tmp_path):
    saver = EvidenceSaver(str(tmp_path), save_raw=False, save_crop=False)
    result = saver.save_evidence(FRAME, BOX, 1)
    assert result["sha256"] and not result["crop_path"] and not result["raw_path"]
    assert not saver.save_evidence(FRAME, (-30, 4, -2, 90), 2)
    assert len(list(tmp_path.rglob("*.jpg"))) == 1


@pytest.mark.parametrize("enabled", ["full", "raw", "crop"])
def test_only_enabled_layers_are_required(recorder, enabled):
    for name in ("raw", "full", "crop"):
        setattr(recorder.saver, "save_" + name, name == enabled)
    assert recorder.record(detection(), FRAME)
    check = recorder.db.verify_evidence_integrity(1)
    assert check["valid"] and list(check["layers"]) == [enabled]
    assert recorder.db.update_violation_status(1, "confirmed", reviewed_by="demo")


@pytest.mark.parametrize("state", ["pending", "confirmed"])
@pytest.mark.parametrize("layer", ["raw", "full", "crop"])
def test_damaged_bundle_gets_one_linked_replacement(recorder, state, layer):
    db = recorder.db
    assert recorder.record(detection(), FRAME)
    if state == "confirmed":
        assert db.update_violation_status(1, state)
    original = db.get_violation_by_id(1)
    path = Path(original[layer + "_image_path"])
    path.write_bytes(path.read_bytes() + b"changed")
    assert not db.is_duplicate_violation("cam", BOX)
    assert recorder.record(detection(2), FRAME)
    assert recorder.record(detection(3), FRAME)
    assert recorder.saved_count == 2 and recorder.duplicate_count == 1
    assert db.get_violation_by_id(1) == original
    assert not db.verify_evidence_integrity(1)["valid"]
    replacement = db.get_violation_by_id(2)
    assert replacement["status"] == "pending" and replacement["supplements_id"] == 1
    assert next(r for r in db.get_violations() if r["id"] == 1)["supplemented_by"] == 2
    assert db.verify_evidence_integrity(2)["valid"]
    assert db.update_violation_status(2, "resolved")
    assert recorder.record(detection(4), FRAME)
    assert db.get_violation_by_id(3)["supplements_id"] is None


def test_two_writers_replace_missing_evidence_once(recorder, monkeypatch):
    assert recorder.record(detection(), FRAME)
    Path(rows(recorder)[0]["raw_image_path"]).unlink()
    other = EvidenceRecorder(ViolationDatabase(recorder.db.db_path), recorder.saver, "cam")
    barrier = Barrier(2, timeout=10)
    save = recorder.saver.save_evidence

    def concurrent_save(*args, **kwargs):
        bundle = save(*args, **kwargs)
        barrier.wait()
        return bundle

    monkeypatch.setattr(recorder.saver, "save_evidence", concurrent_save)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(r.record, detection(2), FRAME) for r in (recorder, other)]
        assert all(job.result(timeout=15) for job in jobs)
    assert [r["supplements_id"] for r in rows(recorder)] == [None, 1]
    assert len(list(Path(recorder.saver.base_dir).rglob("*.jpg"))) == 5


@pytest.mark.parametrize("state", ["pending", "confirmed", "dismissed"])
def test_incident_geometry_and_lifecycle(recorder, state):
    assert recorder.record(detection(), FRAME)
    db = recorder.db
    if state != "pending":
        db.update_violation_status(1, state, reviewed_by="test", dismiss_reason="test")
    for other in [(36, 10, 56, 50), (30, 10, 50, 50), (28, 10, 48, 50),
                  (10, 51, 30, 91), (10, 10, 10, 50)]:
        assert not db.is_duplicate_violation("cam", other)
    assert db.is_duplicate_violation("cam", (12, 11, 32, 51))
    assert not db.is_duplicate_violation("other", BOX)
    if state == "dismissed":
        con = db.get_connection()
        try:
            con.execute("UPDATE violations SET reviewed_at=datetime('now','localtime','-2 hours')")
            con.commit()
        finally:
            con.close()
        assert not db.is_duplicate_violation("cam", BOX, 60)
        assert db.is_duplicate_violation("cam", BOX)
    db.update_violation_status(1, "resolved", reviewed_by="test")
    assert not db.is_duplicate_violation("cam", BOX)


def test_duplicate_skip_and_force_mode(recorder):
    assert recorder.record(detection(), FRAME)
    assert recorder.record(detection(8, (11, 11, 31, 51)), FRAME)
    assert recorder.saved_count == recorder.duplicate_count == 1
    assert_bundles(recorder, 1)
    recorder.force_save = True
    assert recorder.record(detection(8), FRAME)
    assert_bundles(recorder, 2)
    assert {r["sidewalk_index"] for r in rows(recorder)} == {2}


@pytest.mark.parametrize("second,expected", [(BOX, 1), ((36, 10, 56, 50), 2)])
def test_two_competing_writers_recheck_under_sqlite_lock(recorder, monkeypatch, second, expected):
    # Mỗi phiên có kết nối riêng. Đợi cả hai ghi JPEG xong trước khi tranh khóa ghi.
    other = EvidenceRecorder(ViolationDatabase(recorder.db.db_path), recorder.saver, "cam")
    wait = Barrier(2, timeout=10)
    save = recorder.saver.save_evidence

    def together(*args, **kwargs):
        result = save(*args, **kwargs)
        wait.wait()
        return result

    monkeypatch.setattr(recorder.saver, "save_evidence", together)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(r.record, detection(1, box), FRAME)
                for r, box in [(recorder, BOX), (other, second)]]
        assert all(j.result(timeout=15) for j in jobs)
    assert recorder.saved_count + other.saved_count == expected
    assert recorder.duplicate_count + other.duplicate_count == 2 - expected
    assert_bundles(recorder, expected)


@pytest.mark.parametrize("after_commit", [False, True])
def test_database_error_at_commit_boundary(recorder, monkeypatch, after_commit):
    insert = recorder.db.insert_violation
    calls = []

    def unstable(**kw):
        calls.append(kw["full_image_path"])
        if len(calls) == 1:
            if after_commit:
                insert(**kw)
            raise sqlite3.OperationalError("simulated lost reply")
        return insert(**kw)

    monkeypatch.setattr(recorder.db, "insert_violation", unstable)
    assert recorder.record(detection(), FRAME)
    assert recorder.saved_count == 1 and recorder.duplicate_count == 0
    assert len(calls) == (1 if after_commit else 2) and len(set(calls)) == 1
    assert_bundles(recorder, 1)


def test_sqlite_trigger_cannot_fake_a_success(recorder):
    con = recorder.db.get_connection()
    try:
        con.execute("CREATE TRIGGER skip_insert BEFORE INSERT ON violations BEGIN SELECT RAISE(IGNORE); END")
        con.commit()
    finally:
        con.close()
    assert not recorder.record(detection(), FRAME)
    assert recorder.saved_count == recorder.duplicate_count == 0
    assert_bundles(recorder, 0)


def verifier():
    return TemporalVerifier(confirm_seconds=0, confirm_frames=1, require_stationary=False,
                            source_fps=8, cooldown_seconds=60)


def observe(v, t, *objects):
    return [item for item in v.process_frame(objects, ViolationChecker(), ROI, current_timestamp=t,
                                             defer_alerts=True) if item["is_new_alert"]]


def test_real_lock_then_retry_same_id_without_false_cooldown(recorder):
    v = verifier()
    candidate, = observe(v, 0, detection())
    assert not v.track_records[1]["alerted"] and not v.confirmed_locations
    lock = recorder.db.get_connection()
    try:
        lock.execute("BEGIN IMMEDIATE")
        assert not recorder.record(candidate, FRAME)
        v.finish_alert(1, False)
    finally:
        lock.rollback()
        lock.close()
    assert not v.track_records[1]["alerted"] and not v.confirmed_locations
    assert_bundles(recorder, 0)
    assert not observe(v, 0.5, detection())
    assert not observe(v, 1, dict(detection(), is_coasted=True))
    retry, = observe(v, 1.125, detection())
    assert recorder.record(retry, FRAME)
    v.finish_alert(1, True)
    assert v.track_records[1]["alerted"] and len(v.confirmed_locations) == 1
    assert not observe(v, 1.25, detection(), detection(2))
    assert recorder.saved_count == 1 and recorder.failed_count == 1
    assert_bundles(recorder, 1)


@pytest.mark.parametrize("end", ["reset", "gap", "expired"])
def test_reused_id_cannot_recover_an_old_failure(end):
    v = verifier()
    assert observe(v, 0, detection())
    v.finish_alert(1, False)
    if end == "reset":
        v.reset()
        now = 0
    elif end == "gap":
        now = v.max_observation_gap_seconds + 1
    else:
        v.max_missing_frames = 1
        observe(v, 0.125)
        observe(v, 0.25)
        assert 1 not in v.track_records
        now = 0.375
    assert observe(v, now, detection())
    v.finish_alert(1, True)
    assert v.unresolved_alerts == 1


@pytest.mark.parametrize("fault, expected_exit, saved, unresolved", [
    ("blocked", 1, 0, 2),
    ("partial", 1, 1, 1),
    ("transient", 0, 2, 0),
    ("healthy", 0, 2, 0),
])
def test_monitor_delivery_exit_and_summary(
        recorder, tmp_path, monkeypatch, capsys, fault, expected_exit, saved, unresolved):
    """Luồng giả lập 8 Hz, hai biển, dùng thật verifier, recorder, JPEG và SQLite."""
    import json
    import camera
    import main
    import utils

    roi = tmp_path / "roi.json"
    roi.write_text(json.dumps(dict(camera_id="cam", resolution=[200, 120], polygons=ROI)))
    reader = Mock(is_live_stream=True, fps=8, width=200, height=120, looped=False, discontinuity=False)
    tracker = Mock(model_path="models/best.onnx", imgsz=640, device="cpu", spatial_adaptive=False,
                   conf_threshold=0.25, activation_conf=0.22, retention_conf=0.08)
    tracker.track.return_value = [detection(1), detection(2, (120, 10, 155, 70))]
    ticks = iter(range(25))

    def read():
        reader.captured_at = next(ticks) / 8
        return True, FRAME.copy()

    reader.read.side_effect = read
    monkeypatch.setattr(camera, "StreamReader", lambda **kw: reader)
    monkeypatch.setattr(utils, "build_tracker_from_settings", lambda *a, **kw: tracker)
    monkeypatch.setattr(utils, "build_verifier_from_settings", lambda *a, **kw: verifier())
    monkeypatch.setattr(main, "build_evidence_from_settings", lambda cfg: recorder.saver)
    save = recorder.saver.save_evidence

    def save_with_fault(*args, track_id, **kwargs):
        if fault == "blocked" or (fault == "partial" and track_id == 1):
            return None
        if fault == "transient" and reader.captured_at < 3:
            return None
        return save(*args, track_id=track_id, **kwargs)

    monkeypatch.setattr(recorder.saver, "save_evidence", save_with_fault)
    args = ["--source", "0", "--config", str(roi), "--headless", "--max-frames", "25",
            "--skip-frames", "0", "--db", recorder.db.db_path]
    if expected_exit:
        with pytest.raises(SystemExit) as exc:
            main.main(args)
        assert exc.value.code == expected_exit
    else:
        main.main(args)
    out = capsys.readouterr().out
    assert f"Sự kiện chưa lưu được: {unresolved}" in out
    assert out.count("[CẢNH BÁO LƯU TRỮ]") == {
        "blocked": 6, "partial": 3, "transient": 4, "healthy": 0,
    }[fault]
    assert out.count("[LƯU TRỮ GIÁN ĐOẠN]") == int(fault != "healthy")
    assert out.count("[LƯU TRỮ PHỤC HỒI]") == int(fault == "transient")
    assert ("[LỖI THOÁT]" in out) == bool(expected_exit)
    assert reader.read.call_count == 25
    reader.release.assert_called_once()
    assert_bundles(recorder, saved)


def test_two_narrow_signs_survive_both_filters(recorder):
    v = verifier()
    objects = [detection(1, (10, 10, 18, 50)), detection(2, (22, 10, 30, 50)),
               detection(3, (11, 10, 19, 50))]
    alerts = observe(v, 0, *objects)
    assert [r["track_id"] for r in alerts] == [1, 2]
    for item in alerts:
        v.finish_alert(item["track_id"], recorder.record(item, FRAME))
    assert not observe(v, 0.125, *objects)
    assert_bundles(recorder, 2)
    v.reset()
    assert len(observe(v, 0, *objects)) == 2


def test_retry_delays_are_bounded_and_reset_is_clean():
    v = verifier()
    start = 0
    for delay in (1, 2, 4, 8, 8):
        assert len(observe(v, start, detection())) == 1
        v.finish_alert(1, False)
        for tick in range(1, delay * 8):
            assert not observe(v, start + tick / 8, detection())
        start += delay
    v.reset()
    assert observe(v, 0, detection())


def test_web_stream_survives_storage_error_and_counts_once(recorder, monkeypatch):
    from dashboard import web_app as web
    import utils

    name = "video test.mp4"
    cfg = utils.load_settings()
    cfg["performance"]["frame_skip"] = 0
    cfg["evidence"]["base_dir"] = recorder.saver.base_dir
    fake = Mock()
    fake.get.side_effect = lambda prop: 8 if prop == cv2.CAP_PROP_FPS else 10
    fake.read.side_effect = [(True, FRAME.copy()) for _ in range(10)] + [(False, None)] * 2
    monkeypatch.setattr(web.cv2, "VideoCapture", lambda _: fake)
    monkeypatch.setattr(web, "_ACTIVE_STREAM_TOKENS", {})
    monkeypatch.setattr(web, "_STREAM_TELEMETRY", {})
    monkeypatch.setattr(web, "get_roi_config", lambda _: {"config_path": "roi_video_test_version_b.json"})
    monkeypatch.setattr(web, "db", recorder.db)
    tracker = Mock()
    tracker.track.return_value = [detection()]
    checker = Mock()
    checker.check_multi.return_value = {"is_violation": True, "overlap_pct": 95}
    monkeypatch.setattr(utils, "build_checker_from_settings", lambda *_: checker)
    monkeypatch.setattr(utils, "build_tracker_from_settings", lambda *a, **kw: tracker)
    monkeypatch.setattr(utils, "build_verifier_from_settings", lambda *a, **kw: verifier())
    original = recorder.db.insert_violation
    calls = []

    def unavailable(**kwargs):
        calls.append(kwargs)
        if len(calls) <= 2:
            raise sqlite3.OperationalError("temporary error")
        return original(**kwargs)

    monkeypatch.setattr(recorder.db, "insert_violation", unavailable)
    handler = Mock()
    web.DashboardHandler.stream_ai_video(handler, name, "test", overlay=False, cfg=cfg)
    info = web._STREAM_TELEMETRY[name]
    assert info["status"] == "stopped" and info["current_frame"] == 10
    assert info["saved_new_count"] == 1 and info["dup_skipped_count"] == 0
    assert info["save_error_count"] == 1 and len(calls) == 3
    assert handler.wfile.write.call_count == 10
    fake.release.assert_called_once()
    assert_bundles(recorder, 1)

def test_unknown_commit_never_deletes_potentially_linked_images(recorder, monkeypatch, capsys):
    real = recorder.db.insert_violation
    v = verifier()

    def lost_reply(**kwargs):
        real(**kwargs)
        raise sqlite3.OperationalError("simulated disconnect")

    monkeypatch.setattr(recorder.db, "insert_violation", lost_reply)
    monkeypatch.setattr(recorder.db, "find_evidence_record", Mock(side_effect=sqlite3.OperationalError()))
    first, = observe(v, 0, detection())
    delivered = recorder.record(first, FRAME)
    assert not delivered
    v.finish_alert(1, delivered)
    assert v.unresolved_alerts == 1
    assert "giữ ảnh để đối chiếu" in capsys.readouterr().out
    assert recorder.saved_count == 0 and recorder.failed_count == 1
    assert_bundles(recorder, 1)
    retry, = observe(v, 1, detection())
    delivered = recorder.record(retry, FRAME)
    assert delivered
    v.finish_alert(1, delivered)
    assert v.unresolved_alerts == 0
    assert recorder.duplicate_count == 1
    assert_bundles(recorder, 1)
