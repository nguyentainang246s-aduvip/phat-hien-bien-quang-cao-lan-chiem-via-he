"""22.4.2 • Compare ByteTrack association settings without touching the deployed YAML."""
import argparse
from copy import deepcopy
from datetime import datetime
from importlib.metadata import version
import json
import platform
from pathlib import Path
import sys
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from evaluation.compare_settings import compare_runs, run_profile, summarize
from evaluation.scoring import SCORING_PROTOCOL
from frozen_gt import LABEL_FILE, reference
from tracking.session_bytetrack import SessionByteTracker
from utils.config_loader import load_settings
from video_catalog import sha256

VARIANTS = {
    "default": {},
    "match85": {"match_thresh": 0.85},
    "match90": {"match_thresh": 0.90},
    "no_fuse": {"fuse_score": False},
    "high12": {"track_high_thresh": 0.12},
    # This last pair isolates high-threshold effects with fusion off.
    "high12_no_fuse": {"track_high_thresh": 0.12, "fuse_score": False},
}
BASELINE = Path("artifacts/evaluation/gt_v1_1/verified/system_eval_results.json")


def make_profiles(base, folder):
    if base["enhancements"]["roi_crop"]["enabled"]:
        raise ValueError("Cần tắt cắt ROI trước khi đối chứng ByteTrack")
    source = Path(base["tracking"]["tracker_config"])
    data = yaml.safe_load(source.read_bytes())
    profiles = {}
    for name, changes in VARIANTS.items():
        cfg = deepcopy(base)
        if changes:
            path = folder / f"{name}.yaml"
            with path.open("x", encoding="utf-8") as out:
                yaml.safe_dump(dict(data, **changes), out, sort_keys=False)
            cfg["tracking"].update(changes, tracker_config=path.as_posix())
        profiles[name] = cfg
    return profiles


def label_map(rows, official):
    def index(items):
        result = {}
        for r in items:
            if r["gt_label"] == "BACKGROUND":
                continue
            key = (r["video_id"], r["object_id"])
            if key in result:
                raise ValueError(f"Trùng nhãn {key}")
            result[key] = r
        return result
    actual, expected = index(rows), index(official)
    if actual.keys() != expected.keys() or any(actual[k]["gt_label"] != expected[k]["gt_label"] for k in actual):
        raise ValueError("Khác bộ nhãn của mục 22.2")
    return {k: r["eval_result"] for k, r in actual.items()}


def measure(cfg, videos, expected, official):
    # Inspect the actual constructor before the timed loop. Do not change association.
    constructor = SessionByteTracker.__init__
    sessions = []

    def observe(tracker, *args, **kwargs):
        constructor(tracker, *args, **kwargs)
        if any(getattr(tracker.args, key) != value for key, value in expected.items()):
            raise ValueError("ByteTrack không nhận đúng tham số")
        sessions.append(tracker.max_frames_lost)

    with patch.object(SessionByteTracker, "__init__", observe):
        result = run_profile(cfg, videos)
    if len(sessions) != 6 or any(c["roi_crop_count"] or c["frames"] != 240 or c["inference_count"] != 80
                                 for c in result["clips"]):
        raise ValueError("Thiếu phiên hoặc sai số lượt đánh giá toàn khung")
    result["max_frames_lost"] = sessions
    rows = result["metrics"]["rows"]
    label_map(rows, official)
    return result


def run(folder, repeats):
    if repeats < 1:
        raise ValueError("Số lượt phải dương")
    videos = reference()[0]
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    official = baseline["metrics_version_b_official"]["item_evaluations"]
    base = load_settings()
    for path, digest in baseline["integrity_hashes"].items():
        if sha256(path) != digest:
            raise ValueError(f"Khác đầu vào mục 22.2: {path}")
    folder.mkdir(parents=True, exist_ok=False)
    configs = make_profiles(base, folder)
    files = [*baseline["integrity_hashes"], str(BASELINE), "scripts/compare_bytetrack.py",
             "src/evaluation/compare_settings.py", "src/evaluation/evaluate_videos.py",
             "src/evaluation/scoring.py", "src/utils/config_loader.py", "src/tracking/session_bytetrack.py",
             "src/tracking/verifier.py", "src/tracking/tracker.py", "src/tracking/motion_filter.py",
             *[c["tracking"]["tracker_config"] for c in configs.values()]]
    hashes = {path: sha256(path) for path in files}
    params = {name: yaml.safe_load(Path(cfg["tracking"]["tracker_config"]).read_bytes())
              for name, cfg in configs.items()}
    trials = []
    for n in range(repeats):
        trial = {}
        for name in configs if n % 2 == 0 else reversed(configs):
            print(f"Lượt {n+1}/{repeats} · {name}", flush=True)
            data = measure(configs[name], videos, params[name], official)
            observed = data["configuration"].copy()
            observed["tracker_config"] = base["tracking"]["tracker_config"]
            if observed != baseline["configuration"]:
                raise ValueError("Thay đổi cấu hình ngoài ByteTrack")
            m = data["metrics"]
            if name == "default":
                keys = tuple(m["rows"][0])
                if sorted(tuple(r[k] for k in keys) for r in m["rows"]) != sorted(
                        tuple(r[k] for k in keys) for r in official):
                    raise ValueError("Đối chứng toàn khung không khớp 22.2")
            trial[name] = data
            print(name, [m[k] for k in ("true_positives", "false_positives", "false_negatives",
                                         "true_negatives", "matched_gt_count", "f1_score")],
                  data["combined_cost"]["wall_sec"], flush=True)
        for entry in trial.values():
            entry["vs_default"] = compare_runs(trial["default"], entry)
        trials.append(trial)
        with (folder / f"round_{n+1}.json").open("x", encoding="utf-8") as out:
            json.dump(trial, out, ensure_ascii=False, allow_nan=False)
    if any(sha256(f) != h for f, h in hashes.items()):
        raise ValueError("Đầu vào thay đổi trong khi chạy")
    report = dict(generated_at=datetime.now().astimezone().isoformat(timespec="seconds"),
                  platform=platform.platform(), cpu=platform.processor(), python=platform.python_version(),
                  packages={p: version(p) for p in ("ultralytics", "onnxruntime", "scipy")},
                  gt=LABEL_FILE, scoring_protocol=SCORING_PROTOCOL, source="AI_GENERATED", sha256=hashes, parameters=params,
                  order=[list(t) for t in trials], summary=summarize(trials))
    with (folder / "summary.json").open("x", encoding="utf-8") as out:
        json.dump(report, out, ensure_ascii=False, allow_nan=False, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("--repeats", type=int, default=2)
    args = parser.parse_args()
    run(args.out_dir, args.repeats)
