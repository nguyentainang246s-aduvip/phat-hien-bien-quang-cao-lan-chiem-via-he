"""Điểm vào cho kiểm tra sau cài đặt, demo tệp và dịch vụ Pi 4."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
for folder in (ROOT, ROOT / "src"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

import cv2

from database.db import ViolationDatabase
from deploy.pi4.pi_runtime import cpu_model, cpu_providers, verify_records
from evidence.recorder import EvidenceRecorder
from roi.roi_manager import ROIManager
from roi.source import resolve_roi
from utils.config_loader import build_evidence_from_settings, build_tracker_from_settings, load_settings

CLIP = "data/videos/videotesst2.mp4"
ROI = "configs/roi_videotesst2.json"


def check_install(cfg):
    """Chạy suy luận thật và một sự kiện giả định độc lập trên SQLite tạm."""
    from dashboard.web_app import player_html
    from utils.config_loader import model_label

    path = cpu_model(cfg)
    label = model_label(cfg, path, require_match=Path(path) == Path("models/best.onnx"))

    if "reviewDialog" not in player_html(cfg):
        raise RuntimeError("Thiếu tài nguyên Dashboard")
    capture = cv2.VideoCapture(CLIP)
    try:
        ok, frame = capture.read()
        fps = capture.get(cv2.CAP_PROP_FPS)
    finally:
        capture.release()
    if not ok or frame is None or not fps > 0:
        raise RuntimeError(f"Không giải mã được {CLIP}")
    h, w = frame.shape[:2]
    roi = ROIManager(ROI)
    if not roi.validate_resolution(w, h) or not roi.polygons:
        raise ValueError("Thiếu đa giác ROI hợp lệ")
    tracker = build_tracker_from_settings(
        cfg, model_path=path, roi_polygons=roi.polygons,
        effective_fps=fps / (cfg["performance"]["pi4_frame_skip"] + 1),
    )
    tracks = tracker.track(frame)
    providers = cpu_providers(tracker)
    overlay = frame.copy()
    roi.draw_overlay(overlay, alpha=0.25)
    with tempfile.TemporaryDirectory(prefix="datn_check_") as directory:
        database = ViolationDatabase(str(Path(directory) / "check.db"))
        saver = build_evidence_from_settings(cfg, base_dir=directory)
        recorder = EvidenceRecorder(database, saver, "check")
        fixture = {"track_id": 1, "conf": 0.8, "box": [w//4, h//4, w//2, h//2],
                   "spatial_res": {"overlap_pct": 50.0}}
        if not recorder.record(fixture, frame, overlay):
            raise RuntimeError("Lỗi ghi hồ sơ thử")
        result = verify_records(database, 1)
    return {"model": label, "providers": providers, "tracks_on_frame": len(tracks),
            "roi_count": len(roi.polygons), "test_event": "synthetic", **result}


def read_camera(path):
    # URL chỉ được đọc trong tiến trình, không ghép vào unit hoặc tham số của hệ điều hành.
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        source, roi = data["source"], data["roi"]
        if not isinstance(source, str) or not isinstance(roi, str) or not roi:
            raise ValueError
        if any(ord(c) < 32 for c in source + roi):
            raise ValueError
        if not source.isdigit():
            parsed = urlsplit(source)
            if parsed.scheme not in {"rtsp", "http", "https"} or not parsed.hostname:
                raise ValueError
            if parsed.port == 0:
                raise ValueError
    except (OSError, ValueError, TypeError, KeyError):
        raise ValueError("Cần JSON có source là luồng trực tiếp hoặc chỉ số camera và roi là tệp cấu hình") from None
    manager = resolve_roi(source, roi, live=True)
    if not manager.polygons or not manager.orig_width or not manager.orig_height:
        raise ValueError("Cần vùng ROI hợp lệ kèm độ phân giải tham chiếu")
    return source, roi


def app_args(mode, cfg, camera_file=None, *, fixed640=False):
    model = cpu_model(cfg)
    common = ["--model", model, "--onnx", "--skip-frames", str(cfg["performance"]["pi4_frame_skip"])]
    if fixed640:
        common.extend(["--fixed-640", "--roi-recheck", "--no-roi-crop"])
    if mode == "dashboard":
        return ["--mode", "dashboard", "--port", "8501", *common]
    if mode == "demo":
        source, roi = (("data/videos/video test.mp4", "configs/roi_video_test_version_b.json")
                       if fixed640 else (CLIP, ROI))
        common.extend(["--db", "artifacts/pi4/demo.db", "--evidence-dir", "artifacts/pi4/demo_evidence"])
    elif mode == "monitor":
        source, roi = read_camera(camera_file)
    else:
        raise ValueError("Chế độ không hợp lệ")
    return ["--mode", "monitor", "--headless", "--sync-fps", "--source", source, "--config", roi, *common]


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "demo", "monitor", "dashboard"))
    parser.add_argument("--camera-file", type=Path, help="Tệp JSON cục bộ của monitor")
    parser.add_argument("--fixed-640", action="store_true", help="Nhánh A · 640 px cố định và xác minh ROI")
    args = parser.parse_args()
    if args.mode == "check" and args.fixed_640:
        parser.error("Dùng --fixed-640 với demo, monitor hoặc dashboard")
    os.chdir(ROOT)
    cfg = load_settings()
    if args.mode == "check":
        print(json.dumps(check_install(cfg), ensure_ascii=False))
        return
    camera_file = args.camera_file
    if args.mode == "monitor" and not camera_file:
        directory = os.environ.get("CREDENTIALS_DIRECTORY")
        if not directory:
            parser.error("Thiếu --camera-file hoặc thông tin camera do systemd cấp")
        camera_file = Path(directory) / "camera.json"
    from main import main

    main(app_args(args.mode, cfg, camera_file, fixed640=args.fixed_640))


if __name__ == "__main__":
    run()
