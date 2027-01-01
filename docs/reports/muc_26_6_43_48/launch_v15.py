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

# New independent profile. The experimental lock and previous builds stay intact.
DEFENSE_DIGESTS = {
    **CONFIDENCE_FIX_DIGESTS,
    "main.py": "13f79e3b808a98f2a765b1786d530d587afe3cfcddcd8eb1a0d404e5c961eabf",
    "src/dashboard/web_app.py": "a3afb2a5fb23e1fcc3f0ba27e35639dd61566dac2fdbbf981be121cc72378928",
    "src/evaluation/evaluate_videos.py": "88fbac63e149346855115342ca8c6073c14c210bf33820c6478e61022768353d",
    "src/evaluation/gt14.py": "7d781b070bc13f6b4c8b79d53df16e6312bd05d69803ec789068b34c5b2cc8f3",
    "src/evidence/saver.py": "535a5285b34befdb353dab1b8efa579f8639e558888fee50ea2e286b899fa610",
    "src/roi_drawer.py": "022706630ff4e0ec9f17dfa620994a6090b617cff92bf11e57aecdbde2f4248f",
}

# Only accept the new web page together with its matching scripts and stylesheet.
DASHBOARD29_DIGESTS = {
    "src/dashboard/web_app.py": "15b454c5b92c392ac5a6bf5e8f64590f62bbadeeca2a3d063acc9802a8303beb",
    "src/dashboard/review.js": "d601149b87d8fed4cf7c101e66bf9e0d9604c2f27a3c50db6a5f1151a84bd040",
    "src/dashboard/dashboard.css": "6ff6221b17ec3b42dffb36ddf25a23ee643b161254dd6f2159b97df940b6b420",
    "src/dashboard/upload.js": "0c132a89fb6bd1507844a2eabe9da0399c615ba0728596302e22d35557b6e1e9",
}


# Dashboard 29 shared template with a separate loopback-only launcher.
PERSONAL29_DIGESTS = {
    **DASHBOARD29_DIGESTS,
    "src/dashboard/web_app.py": "9ed5ee900e02de6349ceced785ca85ff010274f37ddea986a2a17ead820b65b8",
    "src/dashboard/review.js": "80d4a7568229d20a7065b326e2b9a526fd4b363c864cf3733d4e8a3da267acef",
    "src/dashboard/upload.js": "19abc5e5162f674d68f1ffbb3b7c5fb5099191705714c5bc748d8d9090f045c0",
    "src/dashboard/personal.py": "7997ffa8aa76dc1cc1b5286536ed40242c9df21ab2d632341fec30a5ee006eac",
}


def verify_version(original, actual):
    expected = {**original, **DEFENSE_DIGESTS}
    if actual in (original, {**original, **V4_DIGESTS}, {**original, **REVIEW_DIGESTS},
                  {**original, **CONFIDENCE_FIX_DIGESTS}, expected):
        return
    if actual == {**expected, **DASHBOARD29_DIGESTS}:
        return
    expected = {**expected, **PERSONAL29_DIGESTS}
    if actual == expected:
        return
    changed = [key for key in sorted(expected.keys() | actual.keys())
               if expected.get(key) != actual.get(key)]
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
    actual = {path: hashlib.sha256((ROOT/path).read_bytes()).hexdigest() for path in runtime}
    for path in DEFENSE_DIGESTS.keys() - runtime.keys():
        if (ROOT/path).is_file():
            actual[path] = hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
    page = "src/dashboard/web_app.py"
    for profile in (DASHBOARD29_DIGESTS, PERSONAL29_DIGESTS):
        if actual.get(page) != profile[page]:
            continue
        for path in profile.keys() - actual.keys():
            if (ROOT/path).is_file():
                actual[path] = hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
    verify_version(runtime, actual)
    p=json.loads((HERE/"preset.json").read_text("utf8"))
    opt=p["options"]
    return mode+["--model",p["weights"],"--onnx","--skip-frames",str(opt["skip_frames"]),
                 "--imgsz",str(opt["imgsz"]),"--roi-recheck" if opt["roi_recheck"] else "--no-roi-recheck",
                 "--roi-crop" if opt["roi_crop"] else "--no-roi-crop"]

if __name__=="__main__":
    if Path.cwd()!=ROOT:
        raise SystemExit("Chạy từ thư mục gốc dự án")
    sys.exit(subprocess.call([sys.executable,"-B","main.py",*arguments(sys.argv[1:])],cwd=ROOT))
