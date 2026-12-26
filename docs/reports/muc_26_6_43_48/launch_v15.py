"""Portable CLI for the experimental preset. No audit cache or videos required."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]

# Only the portable launcher accepts the complete v4 build. The original
# inference and scoring experiments still require the unmodified lock43.
V4_DIGESTS = {
    "src/dashboard/web_app.py": "a898a758bc64063f55cab422f529500fd44f3f65f37833acb3d48b22455b0802",
    "src/evaluation/compare_settings.py": "f8cd6222dbfc35591a0f715bec57c9818a00e6279a5ef11cefdb42427906cd2b",
    "src/evaluation/evaluate_videos.py": "e5102c845f0e6a185105638013a676cb1628515a11a13ebbe26e02f271a4dc3e",
    "src/evaluation/scoring.py": "30bfc26884de502391fbf7b76950c09e8328a5e6bad6edb7ea1b9d4babc2428c",
}

def verify_version(original, actual):
    if actual == original or actual == {**original, **V4_DIGESTS}:
        return
    changed = [key for key in original if original[key] != actual.get(key)]
    raise SystemExit("Không khớp trọn bộ 26.6.43 hoặc IoU v4 · " + ", ".join(changed))

def arguments(argv):
    if argv == ["dashboard"]:
        mode = ["--mode", "dashboard", "--port", "8501"]
    elif len(argv)==3 and argv[0]=="monitor":
        mode = ["--mode", "monitor", "--source", argv[1], "--config", argv[2], "--headless"]
    else:
        raise SystemExit("dashboard | monitor VIDEO ROI")
    pins=json.loads((HERE/"lock43.json").read_text("utf8"))
    runtime = {path: digest for path, digest in pins.items()
               if path.startswith(("src/","models/","configs/")) or path=="main.py" or path.endswith("/preset.json")}
    verify_version(runtime, {path: hashlib.sha256((ROOT/path).read_bytes()).hexdigest() for path in runtime})
    p=json.loads((HERE/"preset.json").read_text("utf8"))
    opt=p["options"]
    return mode+["--model",p["weights"],"--onnx","--skip-frames",str(opt["skip_frames"]),
                 "--imgsz",str(opt["imgsz"]),"--roi-recheck" if opt["roi_recheck"] else "--no-roi-recheck",
                 "--roi-crop" if opt["roi_crop"] else "--no-roi-crop"]

if __name__=="__main__":
    if Path.cwd()!=ROOT:
        raise SystemExit("Chạy từ thư mục gốc dự án")
    sys.exit(subprocess.call([sys.executable,"-B","main.py",*arguments(sys.argv[1:])],cwd=ROOT))
