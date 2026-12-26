"""Launch the v15 demonstration with the study profile. No YAML changes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "src"))
os.environ.update(YOLO_OFFLINE="true", YOLO_AUTOINSTALL="false", MPLBACKEND="Agg")
from utils.config_loader import load_settings, with_overrides

OPTIONS = dict(skip_frames=11, imgsz=640, roi_recheck=True, roi_crop=False)
MODEL = Path("models/best.onnx")


def main():
    parser = argparse.ArgumentParser(description="Trình diễn YOLO11n v15")
    parser.add_argument("mode", nargs="?", choices=["dashboard", "monitor", "roi"], default="dashboard")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    cfg = with_overrides(load_settings(), **OPTIONS)
    if hashlib.sha256(MODEL.read_bytes()).hexdigest() != cfg["detector"]["release"]["onnx_sha256"]:
        raise SystemExit("Sai trọng số ONNX")
    multiscale = cfg["enhancements"]["zero_retraining"]["enable_multiscale_confirm"]
    if args.check:
        print(json.dumps(dict(mode=args.mode, **OPTIONS, multiscale=multiscale,
                              confirm_seconds=cfg["temporal"]["confirm_seconds"])))
        return 0
    start = [sys.executable, "-X", "utf8", "-B", "main.py", "--mode", args.mode,
             "--model", str(MODEL), "--onnx", "--imgsz", str(OPTIONS["imgsz"]),
             "--roi-recheck", "--no-roi-crop", "--skip-frames", str(OPTIONS["skip_frames"]),
             "--db", "artifacts/demo/demo.db", "--evidence-dir", "artifacts/demo/evidence"]
    if args.mode == "monitor":
        start += ["--source", "data/videos/video test.mp4", "--config", "configs/roi_video_test_version_b.json"]
        if args.headless:
            start.append("--headless")
    else:
        start += ["--demo-web", "--port", "0"]
    return subprocess.call(start)


if __name__ == "__main__":
    sys.exit(main())
