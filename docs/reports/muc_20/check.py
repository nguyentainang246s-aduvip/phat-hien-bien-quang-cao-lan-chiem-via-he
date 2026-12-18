"""Mục 20. Kiểm tra độc lập trong thư mục tạm, không mở camera hay cổng mạng."""
import argparse
import contextlib
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
NAME = "gemini_generated_video_144e1ad8"


def run_clip(temp, case, roi, *, blocked=False, alias=False, edge=True, changed=False):
    """Chạy cùng video 01. Thay đúng một yếu tố trong mỗi cặp đối chứng."""
    folder = temp / case
    folder.mkdir()
    db, ev = folder / "cases.db", folder / "ev"
    if blocked:
        ev.write_text("file instead of directory", encoding="ascii")
    src = ROOT / "data/videos" / (NAME + ".mp4")
    if alias:
        src = Path(shutil.copyfile(src, folder / "renamed_scene_01.mp4"))
    if changed:
        src = Path(shutil.copyfile(src, folder / src.name))
        with src.open("ab") as stream:
            stream.write(b"changed")
    cmd = [sys.executable, "main.py", "--mode", "monitor", "--source", str(src),
           "--db", str(db), "--evidence-dir", str(ev), "--headless", "--no-sync"]
    if roi:
        cmd.extend(["--config", "configs/roi_" + roi + ".json"])
    cmd.extend(["--edge-roi"] if edge else ["--onnx", "--skip-frames", "11"])
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, encoding="utf8",
                          errors="replace", timeout=240)
    output = proc.stdout + proc.stderr
    missing = re.search(r"Sự kiện chưa lưu được: (\d+)", output)
    storage_exit = blocked and proc.returncode == 1 and missing and int(missing[1]) > 0
    if proc.returncode and not storage_exit and (proc.returncode != 2 or "Lỗi cấu hình" not in output):
        raise RuntimeError(output[-900:])
    rows = []
    if db.exists():
        with contextlib.closing(sqlite3.connect(db)) as conn:
            rows = conn.execute("SELECT camera_id, status, full_image_path, evidence_sha256 "
                                "FROM violations ORDER BY id").fetchall()
    return dict(exit_code=proc.returncode, edge_roi=edge, renamed=alias, roi_argument=roi,
                db_created=db.exists(), changed=changed,
                roi_rejected=proc.returncode == 2 and "cần ROI đúng nguồn" in output,
                unresolved_alerts=int(missing[1]) if missing else None,
                blocked=blocked, roi_auto_scaled="[ROI AUTO-SCALE]" in output,
                fallback_used="roi_camera1.json" in output, storage_errors=output.count("[CẢNH BÁO LƯU TRỮ]"),
                records=len(rows), pending=sum(r[1] == "pending" for r in rows),
                cameras=sorted({r[0] for r in rows}), jpegs=len(list(folder.rglob("*.jpg"))),
                hashes_verified=sum(hashlib.sha256(Path(r[2]).read_bytes()).hexdigest() == r[3]
                                    for r in rows))


def clips(temp):
    checks = {}
    for name, options in [
        ("control_edge", dict(roi=NAME)),
        ("blocked_storage", dict(roi=NAME, blocked=True)),
        ("wrong_roi", dict(roi="gemini_generated_video_1b48ceb7")),
        ("control_full", dict(roi=NAME, edge=False, alias=True)),
        ("implicit_roi", dict(roi=None, edge=False, alias=True)),
        ("edge_missing_roi", dict(roi=None, alias=True)),
    ]:
        checks[name] = run_clip(temp, name, **options)
        print(name, checks[name], flush=True)
    return checks


def review(web, db):
    """Gọi handler bằng dữ liệu giả lập của một cán bộ đã xác thực. Không mở HTTP."""
    handler = MagicMock()
    handler.path = "/api/violations/1/status"
    handler.client_address = ("127.0.0.1", 0)
    handler._is_local_request.return_value = True
    handler._require_roles.return_value = dict(username="demo", full_name="Demo", role="officer")
    handler._read_json_body.return_value = (dict(status="confirmed", expected_status="pending"), True)
    with patch.object(web, "db", db):
        web.DashboardHandler.do_POST(handler)
    return handler.send_response.call_args.args[0]


def evidence(temp, web, fault):
    import numpy as np
    from database import ViolationDatabase
    from evidence.recorder import EvidenceRecorder
    from evidence.saver import EvidenceSaver

    folder = temp / fault
    db = ViolationDatabase(str(folder / "db.sqlite"))
    recorder = EvidenceRecorder(db, EvidenceSaver(str(folder / "ev")), "demo")
    frame = np.full((240, 320, 3), 122, np.uint8)
    item = dict(track_id=7, conf=0.93, box=(55, 40, 145, 180), spatial_res=dict(overlap_pct=72))
    if not recorder.record(item, frame, frame.copy()):
        raise RuntimeError("Không tạo được đối chứng")
    row = db.get_violation_by_id(1)
    before = db.verify_evidence_integrity(1)["reason"]
    if fault.endswith(("_missing", "_changed")):
        layer, kind = fault.split("_")
        img = Path(row[layer + "_image_path"]).resolve()
        if not img.is_relative_to(folder.resolve()):
            raise RuntimeError("Đường dẫn ngoài thư mục thử")
        if kind == "missing":
            img.rename(img.with_suffix(".off"))
        else:
            img.write_bytes(img.read_bytes() + b"x")
    elif fault == "audit_failure":
        with contextlib.closing(db.get_connection()) as conn:
            conn.execute("CREATE TRIGGER fail_test BEFORE INSERT ON audit_logs "
                         "BEGIN SELECT RAISE(ABORT, 'audit write test'); END")
            conn.commit()
    again = recorder.record({**item, "track_id": 12}, frame, frame.copy())
    check = db.verify_evidence_integrity(1)
    replacement = db.get_violation_by_id(2)
    code = review(web, db)
    status = db.get_violation_by_id(1)["status"]
    retry = review(web, db)
    with contextlib.closing(db.get_connection()) as conn:
        logs = conn.execute("SELECT COUNT(*) FROM audit_logs WHERE action='STATUS_UPDATE'").fetchone()[0]
    return dict(before=before, after=check["reason"], failed_layer=check.get("layer"),
                supplements_id=replacement.get("supplements_id") if replacement else None,
                new_bundle_valid=db.verify_evidence_integrity(2)["valid"] if replacement else None,
                delivered_again=again, saved=recorder.saved_count,
                duplicates=recorder.duplicate_count, review_code=code, status_after_review=status,
                retry_code=retry, status_logs=logs)


def studio(temp, web):
    from roi import ROIManager
    from roi.source import resolve_roi

    folder = temp / "studio"
    (folder / "data/videos").mkdir(parents=True)
    (folder / "configs").mkdir()
    movie = folder / "data/videos/demo.mp4"
    shutil.copyfile(ROOT / "data/videos" / (NAME + ".mp4"), movie)
    original = Path("configs") / ("roi_" + NAME + ".json")
    shutil.copyfile(ROOT / original, folder / original)
    with contextlib.chdir(folder):
        opened = web.get_roi_config(movie.name)
        args = dict(video=movie.name, resolution=dict(width=1280, height=720),
                    revision=opened["revision"], source_sha256=opened["source_sha256"])
        triangle = [[1, 1], [200, 1], [200, 200]]
        good = web.save_roi_config(dict(**args, polygons=[triangle]))
        if not good["ok"]:
            raise RuntimeError(good)
        path = Path("configs") / good["config_filename"]
        initial = len(ROIManager(str(path)).polygons)
        before = path.read_bytes()
        stale = web.save_roi_config(dict(**args, polygons=[triangle]))
        args["revision"] = good["revision"]
        line = [[1, 1], [4, 4], [9, 9]]
        rejected = {}
        for name, polygons in dict(collinear=[line], empty=[], mixed=[triangle, line],
                                   crossed=[[[1, 1], [20, 20], [20, 1], [1, 20]]],
                                   outside=[[[1, 1], [1281, 1], [100, 30]]]).items():
            bad = web.save_roi_config(dict(**args, polygons=polygons))
            rejected[name] = not bad["ok"] and not bad.get("conflict") and not bad.get("storage_error")
            if path.read_bytes() != before:
                raise RuntimeError("Mất bản ROI đã lưu")
        return dict(initial_loaded=initial, response_ok=not rejected["collinear"],
                    rejected=rejected, reloaded=len(ROIManager(str(path)).polygons),
                    preserved=path.read_bytes() == before, stale_rejected=stale.get("conflict", False),
                    cli_reads_edit=resolve_roi(movie).polygons == [triangle],
                    reference_preserved=original.read_bytes() == (ROOT / original).read_bytes())


def sample_pairs():
    pairs = {}
    for item in json.loads((ROOT / "configs/video_catalog.json").read_text(encoding="utf8"))["videos"]:
        pairs[item["video_path"]] = item["roi_path"]
    for item in json.loads((ROOT / "docs/reports/muc_18/preset/monitor.json").read_text(encoding="utf8"))["inputs"]:
        pairs[item["video"]] = item["roi"]
    return pairs


def roi_checks(temp):
    from dashboard import web_app as web
    from roi.source import resolve_roi

    pairs = sample_pairs()
    matched = {}
    for path, target in pairs.items():
        mgr = resolve_roi(path)
        info = web.get_roi_config(Path(path).name)
        matched[Path(path).name] = (Path(mgr.config_path) == Path(target)
                                    and info["polygons"] == mgr.polygons and info["camera_id"] == mgr.camera_id)
    if len(matched) != 13 or not all(matched.values()):
        raise RuntimeError(matched)
    checks = {}
    wrong = "gemini_generated_video_1b48ceb7"
    for name, options, expected in [
        ("control_edge", dict(roi=NAME), 0),
        ("wrong_roi", dict(roi=wrong), 2),
        ("wrong_full", dict(roi=wrong, edge=False), 2),
        ("control_full", dict(roi=NAME, edge=False, alias=True), 0),
        ("implicit_roi", dict(roi=None, edge=False, alias=True), 0),
        ("implicit_edge", dict(roi=None, alias=True), 0),
        ("changed_same_name", dict(roi=None, edge=False, changed=True), 2),
    ]:
        result = checks[name] = run_clip(temp, name, **options)
        print(name, result, flush=True)
        if result["exit_code"] != expected or result["fallback_used"]:
            raise RuntimeError(result)
        if expected and (not result["roi_rejected"] or result["db_created"] or result["jpegs"]):
            raise RuntimeError(result)
        if not expected and (not result["records"] or result["records"] != result["hashes_verified"]
                             or result["jpegs"] != 3 * result["records"] or result["cameras"] != [NAME]):
            raise RuntimeError(result)
    for control, auto in [("control_full", "implicit_roi"), ("control_edge", "implicit_edge")]:
        if checks[control]["records"] != checks[auto]["records"]:
            raise RuntimeError("Đổi tên làm đổi số hồ sơ")
    result = studio(temp, web)
    if not (all(result["rejected"].values()) and result["preserved"] and result["stale_rejected"]
            and result["reloaded"] == 1 and result["cli_reads_edit"] and result["reference_preserved"]):
        raise RuntimeError(result)
    return dict(source_matches=matched, clips=checks, studio=result)


def stream_init(web, cfg):
    name = NAME + ".mp4"
    handler, cap = MagicMock(), MagicMock()
    cap.get.return_value = 24.0
    tokens, telemetry = {}, {}
    with patch.object(web, "_ACTIVE_STREAM_TOKENS", tokens), \
            patch.object(web, "_STREAM_TELEMETRY", telemetry), \
            patch.object(web.cv2, "VideoCapture", return_value=cap), \
            patch("utils.build_tracker_from_settings", side_effect=RuntimeError("test_init")):
        try:
            web.DashboardHandler.stream_ai_video(handler, name, "demo", cfg=cfg, save_evidence=False)
        except RuntimeError as exc:
            if str(exc) != "test_init":
                raise
        response = handler.send_error.call_args or handler.send_response.call_args
        return dict(http=response.args[0], released=cap.release.called,
                    tokens_left=len(tokens), status=telemetry.get(name, {}).get("status"))


def step(verifier, checker, tid, x, seconds):
    item = dict(track_id=tid, conf=0.96, box=(x, 30, x + 100, 175))
    polygons = [[[0, 0], [639, 0], [639, 239], [0, 239]]]
    return verifier.process_frame([item], checker, polygons, current_timestamp=seconds)[0]


def low_rate(temp, cfg, fps, *, skip=None):
    import cv2
    import numpy as np
    from camera.stream_reader import StreamReader
    from utils import build_checker_from_settings, build_verifier_from_settings

    path = str(temp / f"rate{fps}.avi")
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"MJPG"), fps, (640, 240))
    try:
        if not writer.isOpened():
            raise RuntimeError("Không ghi được MJPG")
        for _ in range(6 * fps):
            writer.write(np.full((240, 640, 3), 120, np.uint8))
    finally:
        writer.release()
    reader = StreamReader(path, max_retries=1)
    try:
        decoder_fps = reader.cap.get(cv2.CAP_PROP_FPS)
        stride = (cfg["performance"]["frame_skip"] if skip is None else skip) + 1
        verifier = build_verifier_from_settings(cfg, source_fps=reader.fps / stride)
        checker = build_checker_from_settings(cfg)
        total = alerts = 0
        first = first_alert = None
        while reader.read()[0]:
            total += 1
            if (total - 1) % stride == 0:
                if first is None:
                    first = reader.captured_at
                result = step(verifier, checker, 7, 50, reader.captured_at)
                if result["is_new_alert"] and first_alert is None:
                    first_alert = reader.captured_at - first
                alerts += int(result["is_new_alert"])
        if reader.status != "eof" or total != 6 * fps or decoder_fps != fps:
            raise RuntimeError("Tệp thử sai metadata hoặc số khung")
        return dict(frames=total, decoder_fps=decoder_fps, reader_fps=reader.fps, stride=stride,
                    clock_end=reader.captured_at, credited=result["violation_seconds"],
                    first_alert_elapsed=first_alert, timing=reader.video.metadata(),
                    warning=reader.video.sampling_warning(stride - 1, verifier.max_observation_gap_seconds),
                    last_state=result["temporal_status"], alerts=alerts)
    finally:
        reader.release()


def relocate(cfg, change_id):
    from utils import build_checker_from_settings, build_verifier_from_settings

    verifier = build_verifier_from_settings(cfg, source_fps=8)
    checker = build_checker_from_settings(cfg)
    alerts = []
    moving = 0
    for i in range(641):
        x = 50 + 12 * min(25, max(0, i - 48))
        tid = 8 if change_id and i > 73 else 7
        result = step(verifier, checker, tid, x, i / 8)
        moving += int(result["is_moving"])
        if result["is_new_alert"]:
            alerts.append(dict(t=i / 8, x=x, tid=tid))
    return dict(alerts=alerts, moving_steps=moving, last_state=result["temporal_status"],
                last_time=i / 8, last_x=x, cooldown=verifier.cooldown_seconds)


def rate_meter():
    from utils import FPSTracker

    times = (0.0, 0.1, 0.2, 1.2)
    meter = FPSTracker(alpha=0.15)
    with patch("utils.fps_tracker.time.perf_counter", side_effect=times):
        for _ in times:
            last = meter.update()
    return dict(timestamps=times, ewma=round(last, 3), intervals_per_second=3 / 1.2)


def local_checks(temp):
    from dashboard import web_app as web
    from utils import load_settings

    cfg = load_settings()
    return dict(evidence={f: evidence(temp, web, f) for f in
                          ("control", "audit_failure", "full_missing", "raw_missing")},
                studio=studio(temp, web), stream_init=stream_init(web, cfg),
                rates=[low_rate(temp, cfg, fps) for fps in (24, 4)],
                same_id=relocate(cfg, False), new_id=relocate(cfg, True), fps=rate_meter())


def early_end(temp):
    """Chỉ tạo bản sao thiếu đuôi của AVI xám do low_rate sinh trong lần chạy này."""
    import cv2
    from evaluation.evaluate_videos import evaluate_single_video

    data = (temp / "rate24.avi").read_bytes()
    short = temp / "partial.avi"
    short.write_bytes(data[:len(data) // 2])
    cap = cv2.VideoCapture(str(short))
    try:
        expected = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        actual = 0
        while cap.read()[0]:
            actual += 1
    finally:
        cap.release()
    if not 0 < actual < expected:
        return dict(reproduced=False, decoded=actual, expected=expected)
    from roi.storage import write_roi
    roi = str(temp / "partial_roi.json")
    write_roi(roi, [[[0, 0], [639, 0], [639, 239], [0, 239]]], 640, 240,
              "partial", source_sha256=hashlib.sha256(short.read_bytes()).hexdigest())
    cmd = [sys.executable, "main.py", "--mode", "monitor", "--source", str(short),
           "--config", roi, "--headless", "--no-sync", "--onnx", "--skip-frames", "11",
           "--db", str(temp / "partial.db"), "--evidence-dir", str(temp / "ev")]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, encoding="utf8",
                          errors="replace", timeout=240)
    rejected = False
    try:
        evaluate_single_video(str(short), roi, frame_skip=11, crop_dir=None)
    except RuntimeError as exc:
        if "Đọc thiếu khung hình" not in str(exc):
            raise
        rejected = True
    return dict(reproduced=True, expected=expected, decoded=actual, cli_code=proc.returncode,
                cli_incomplete=f"Đọc thiếu khung hình ({actual}/{expected})" in proc.stdout,
                cli_eof="Đã đọc hết tệp video" in proc.stdout, evaluator_rejected=rejected)


def manifest():
    folder = ROOT / "docs/reports/muc_18"
    items = json.loads((folder / "manifest.json").read_text(encoding="utf-8-sig"))["sha256"]
    differences = []
    for key, digest in items.items():
        path = ROOT / key if (ROOT / key).is_file() else folder / key
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            differences.append(key)
    return dict(total=len(items), differences=differences)


def profile():
    from deploy.pi4.run_pi4 import app_args
    from utils import load_settings

    cfg = load_settings()
    args = app_args("demo", cfg)
    return dict(config_crop=cfg["enhancements"]["roi_crop"]["enabled"],
                demo_args=args, source_device=cfg["detector"]["device"])


def review_checks(temp):
    from dashboard import web_app as web
    from database import ViolationDatabase

    clip = run_clip(temp, "control_edge", NAME)
    db = ViolationDatabase(str(temp / "control_edge/cases.db"))
    checked = [db.verify_evidence_integrity(r["id"]) for r in db.get_violations()]
    clip["verified_layers"] = {k: sum(c["layers"][k]["valid"] for c in checked)
                               for k in ("full", "crop", "raw")}
    faults = ["control", "audit_failure", "full_missing", "raw_missing", "crop_missing",
              "full_changed", "raw_changed", "crop_changed"]
    return dict(control_edge=clip, evidence={f: evidence(temp, web, f) for f in faults})


def video_checks(temp):
    """Đối chiếu đồng hồ với tệp nguồn, tách biệt với thời gian xử lý trên máy."""
    from camera.stream_reader import StreamReader
    from evaluation import stress_test_synthetic as stress
    from utils import load_settings

    cfg = load_settings()
    rates = [low_rate(temp, cfg, fps) for fps in (24, 4)]
    sparse = low_rate(temp, cfg, 4, skip=11)
    short = early_end(temp)
    if any(r["clock_end"] != 6 or r["alerts"] != 1 or r["first_alert_elapsed"] != 3
           or not r["timing"]["frame_count_verified"] for r in rates):
        raise RuntimeError(rates)
    if sparse["alerts"] or not sparse["warning"]:
        raise RuntimeError(sparse)
    if not (short["reproduced"] and short["cli_code"] == 1 and short["cli_incomplete"]
            and not short["cli_eof"] and short["evaluator_rejected"]):
        raise RuntimeError(short)

    files = {}
    for path in sample_pairs():
        reader = StreamReader(path)
        try:
            delta = 0.0
            while reader.read()[0]:
                delta = max(delta, abs(reader.captured_at - reader.video.decoded / reader.fps))
            if reader.status != "eof" or not reader.video.count_verified:
                raise RuntimeError((path, reader.error_message))
            files[Path(path).name] = dict(**reader.video.metadata(), duration_s=reader.captured_at,
                                          max_delta_from_cfr_s=delta)
        finally:
            reader.release()
    if len(files) != 13:
        raise RuntimeError("Thiếu clip đối chứng")

    control = run_clip(temp, "control_edge", NAME)
    if (control["records"], control["pending"], control["jpegs"], control["hashes_verified"]) != (4, 4, 12, 4):
        raise RuntimeError(control)
    with patch.object(stress, "JSON_OUTPUT", str(temp / "stress.json")), \
            patch.object(stress, "REPORT_OUTPUT", str(temp / "stress.md")):
        result = stress.run_synthetic_stress_test()
    stress_rows = [{k: row[k] for k in ("video_id", "total_frames", "duration_sec", "video_timing",
                                       "unique_new_alerts_after_spatial_cooldown")}
                   for row in result["videos"]]
    if len(stress_rows) != 3 or not all(row["video_timing"]["frame_count_verified"] for row in stress_rows):
        raise RuntimeError(stress_rows)
    return dict(rates=rates, sparse=sparse, early_end=short, files=files, control_edge=control,
                stress=stress_rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Ghi JSON vào tệp mới, mặc định in ra stdout")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--review-only", action="store_true", help="Chỉ chạy đối chứng mục 20.2")
    modes.add_argument("--roi-only", action="store_true", help="Chỉ chạy đối chứng mục 20.3")
    modes.add_argument("--video-only", action="store_true", help="Chỉ chạy đối chứng mục 20.4")
    args = parser.parse_args()
    out = args.out
    if out and out.exists():
        parser.error("Tệp đã có, hãy chọn tên mới")
    with tempfile.TemporaryDirectory(prefix="datn20_") as d, contextlib.chdir(ROOT):
        temp = Path(d).resolve()
        env = dict(YOLO_CONFIG_DIR=str(temp / "yolo"), YOLO_AUTOINSTALL="false",
                   YOLO_OFFLINE="true", PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8",
                   OMP_NUM_THREADS="2", MKL_NUM_THREADS="2", OPENBLAS_NUM_THREADS="1")
        with patch.dict(os.environ, env), contextlib.redirect_stdout(sys.stderr):
            rev = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
            meta = dict(commit=rev.stdout.strip() or None, python=sys.version.split()[0],
                        platform=sys.platform, packages={k: version(k) for k in ("numpy", "ultralytics", "onnxruntime")},
                        scene=NAME, m18=manifest())
            if args.video_only:
                data = dict(metadata=meta, **video_checks(temp))
            elif args.roi_only:
                data = dict(metadata=meta, **roi_checks(temp))
            elif args.review_only:
                data = dict(metadata=meta, **review_checks(temp))
            else:
                data = dict(metadata=meta, clips=clips(temp), probes=local_checks(temp),
                            early_end=early_end(temp), pi4_config_only=profile())
    payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if out:
        with out.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
    else:
        sys.stdout.write(payload)


if __name__ == "__main__":
    main()
