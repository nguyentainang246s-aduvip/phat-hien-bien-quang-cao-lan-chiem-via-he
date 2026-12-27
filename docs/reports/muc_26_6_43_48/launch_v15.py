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

# Accept only whole revisions. Preserve lock43 and the original scoring build.
REVIEW_DIGESTS = {
    **V4_DIGESTS,
    "main.py": "2b572cf10a92840fa09a6ae3a89cbeb911677b0f711b5f50414f9382145d106c",
    "src/dashboard/web_app.py": "572e0b7ab32d8f90f157113414c43c2d28f88f4d5838c10f1ce55aafeffac334",
    "src/evidence/recorder.py": "76533acd7de40f30c78c685b714cf3f222493ddcad5cb131941dd489146c7a8f",
    "src/tracking/tracker.py": "d6b35b260a199d0e821a0e32cadd8b702adad2ffd34102da170b31d97e2d0a10",
    "src/tracking/verifier.py": "4a26768beb1600abd8d7a5c38739b0a6fe62f502392d24c2bdf68029b1531188",
    "src/utils/visualizer.py": "9a51b3981a286fc78ba43d397e140b846d0218288dd8fbe8c824c7a6cf28520e",
}

CONFIDENCE_FIX_DIGESTS = {
    **REVIEW_DIGESTS,
    "src/tracking/verifier.py": "8ba1de6384bdea418ae39dc01b06025c347cf5cfc5224940a2f62b52843f3c9d",
}

def verify_version(original, actual):
    expected = {**original, **CONFIDENCE_FIX_DIGESTS}
    if actual in (original, {**original, **V4_DIGESTS}, {**original, **REVIEW_DIGESTS}, expected):
        return
    changed = [key for key in expected if expected[key] != actual.get(key)]
    raise SystemExit("Không khớp bản chạy v15 đã khóa · " + ", ".join(changed))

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
