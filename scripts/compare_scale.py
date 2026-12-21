"""22.4.3. Compare fixed and adaptive YOLO inputs on the six frozen AI clips."""
import argparse
from collections import Counter
from copy import deepcopy
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys
from unittest.mock import patch

import onnxruntime as ort

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from evaluation import compare_settings as comparison
from evaluation.scoring import SCORING_PROTOCOL
from frozen_gt import reference
from tracking.tracker import ObjectTracker
from utils.config_loader import load_settings, resolve_model_path
from video_catalog import sha256


def profiles(base):
    zr = base["enhancements"]["zero_retraining"]
    if (base["detector"]["imgsz"] != 640 or not zr["enable_multiscale_confirm"]
            or zr["confirm_imgsz"] != 960 or zr["multiscale_interval"] != 16
            or base["enhancements"]["roi_crop"]["enabled"] or base["performance"]["frame_skip"] != 2
            or base["detector"]["device"] != "cpu" or not resolve_model_path(base).endswith(".onnx")):
        raise ValueError("Cấu hình gốc khác mục 22.4.3")
    cases = {name: deepcopy(base) for name in ("default", "fixed640", "adaptive4", "fixed960")}
    for size in (640, 960):
        cfg = cases[f"fixed{size}"]
        cfg["detector"]["imgsz"] = size
        cfg["enhancements"]["zero_retraining"]["enable_multiscale_confirm"] = False
    cases["adaptive4"]["enhancements"]["zero_retraining"]["multiscale_interval"] = 4
    return cases


def checked_shapes(shapes, requested):
    if not requested or len(shapes) != len(requested):
        raise ValueError("Số lượt ONNX khác số lượt yêu cầu")
    counts = Counter()
    for shape, size in zip(shapes, requested):
        if len(shape) != 4 or shape[:2] != (1, 3) or max(shape[2:]) != size:
            raise ValueError(f"Yêu cầu {size} nhưng ONNX nhận {shape}")
        counts[f"{shape[2]}x{shape[3]}"] += 1
    return dict(counts)


def measure(cfg, videos):
    """Observe only inside the synchronous tracker call. No frames retained."""
    original_run = ort.InferenceSession.run
    original_track = ObjectTracker._track_view
    evaluate = comparison.evaluate_single_video
    shapes, requested = [], []

    def record_input(session, names, feed, *args, **kwargs):
        shapes.append(tuple(next(iter(feed.values())).shape))
        return original_run(session, names, feed, *args, **kwargs)

    def record_request(self, **kwargs):
        requested.append(kwargs["imgsz"])
        return original_track(self, **kwargs)

    def clip(*args, diagnostics, **kwargs):
        shapes.clear()
        requested.clear()
        result = evaluate(*args, diagnostics=diagnostics, **kwargs)
        if (not result or diagnostics["inference_count"] != len(requested)
                or result["total_frames"] != 240 or len(requested) != 80
                or diagnostics["roi_crop_count"] or result["configuration"]["device"] != "cpu"):
            raise ValueError("Sai thiết lập chạy trên clip")
        diagnostics["onnx_inputs_hxw"] = checked_shapes(shapes, requested)
        diagnostics["steps_960"] = [i for i, size in enumerate(requested, 1) if size == 960]
        if Counter(map(str, requested)) != diagnostics["tracker_imgsz_counts"]:
            raise ValueError("Thống kê độ phân giải không khớp")
        return result

    with patch.object(comparison, "evaluate_single_video", clip), \
            patch.object(ObjectTracker, "_track_view", record_request), \
            patch.object(ort.InferenceSession, "run", record_input):
        result = comparison.run_profile(cfg, videos)
    result["interval"] = cfg["enhancements"]["zero_retraining"]["multiscale_interval"]
    return result


def main(folder, repeats):
    if repeats < 1:
        raise ValueError("Cần ít nhất một lượt")
    videos, _ = reference()
    configs = profiles(load_settings())
    baseline = Path("artifacts/evaluation/gt_v1_1/verified/system_eval_results.json")
    inputs = json.loads(baseline.read_text("utf-8"))["integrity_hashes"]
    if len(videos) != 6 or any(sha256(f) != h for f, h in inputs.items()):
        raise ValueError("Đầu vào khác GT v1.1")
    files = [*inputs, baseline.as_posix(), "scripts/compare_scale.py", "src/tracking/tracker.py",
             "src/tracking/session_bytetrack.py", "src/tracking/motion_filter.py", "src/tracking/verifier.py",
             "src/incident.py", "src/evaluation/evaluate_videos.py", "src/evaluation/compare_settings.py",
             "src/evaluation/scoring.py", "src/utils/config_loader.py"]
    hashes = {f: sha256(f) for f in files}
    folder.mkdir(parents=True, exist_ok=False)
    trials = []
    for n in range(repeats):
        runs = {}
        for name in configs if n % 2 == 0 else reversed(configs):
            print(f"Lượt {n+1}/{repeats} · {name}", flush=True)
            run = runs[name] = measure(configs[name], videos)
            cost, scores = run["combined_cost"], run["metrics"]
            print(cost["tracker_imgsz_counts"], cost["cpu_sec"],
                  [scores[k] for k in ("true_positives", "false_positives", "false_negatives", "f1_score")],
                  flush=True)
        for r in runs.values():
            r["vs_default"] = comparison.compare_runs(runs["default"], r)
        trials.append(runs)
        with (folder / f"round_{n+1}.json").open("x", encoding="utf-8") as out:
            json.dump(runs, out, ensure_ascii=False, allow_nan=False)
    if any(sha256(f) != h for f, h in hashes.items()):
        raise ValueError("Đầu vào thay đổi giữa các lượt")
    report = dict(source="AI_GENERATED", scoring_protocol=SCORING_PROTOCOL, platform=platform.platform(),
                  cpu=platform.processor(), versions={k: version(k) for k in ("onnxruntime", "ultralytics")},
                  sha256=hashes, order=[list(t) for t in trials], summary=comparison.summarize(trials))
    with (folder / "summary.json").open("x", encoding="utf-8") as out:
        json.dump(report, out, ensure_ascii=False, indent=2, allow_nan=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--repeats", type=int, default=2)
    args = parser.parse_args()
    main(args.folder, args.repeats)
