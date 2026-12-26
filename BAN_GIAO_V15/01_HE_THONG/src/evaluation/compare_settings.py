"""Đối chiếu từng tham số trên video mô phỏng. Không huấn luyện, sửa YAML hay lưu ảnh."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
from datetime import datetime
from importlib.metadata import version
import io
import json
import math
import os
from pathlib import Path
import platform
import sys
from statistics import median

import numpy as np
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evaluation.evaluate_videos import evaluate_single_video
from evaluation.observations import OBSERVATION_PROTOCOL
from evaluation.scoring import (MEDIAN_IOU_THRESHOLD, SCORING_PROTOCOL, compute_box_iou,
                                compute_metrics_from_ground_truth, export_metrics)
from utils.config_loader import load_settings, resolve_model_path, with_overrides
from frozen_gt import LABEL_FILE, VERSION, reference
from video_catalog import CATALOG, GROUND_TRUTH, LABELED, STRESS, sha256, verified_group

# Mỗi biến thể chỉ thay một lựa chọn. conf dùng đúng cơ chế đồng bộ của CLI.
PROFILES = {
    "default": {},
    "skip_5": {"skip_frames": 5},
    "overlap_40": {"overlap": 0.40},
    "single_scale": {"enable_multiscale_confirm": False},
    "avg_50": {"min_avg_conf": 0.50},
    "skip_11": {"skip_frames": 11},
    "activation_30": {"conf": 0.30},
    "skip_3": {"skip_frames": 3},
    "roi_crop": {"roi_crop": True},
}
ALERT_IOU = 0.50


def profile_settings(base, name):
    options = PROFILES[name].copy()
    multiscale = options.pop("enable_multiscale_confirm", None)
    cfg = with_overrides(base, **options)
    if multiscale is not None:
        cfg["enhancements"]["zero_retraining"]["enable_multiscale_confirm"] = multiscale
    return cfg


def compare_alerts(reference, candidate):
    """Ghép một-một vị trí cảnh báo so với mặc định, không coi mặc định là nhãn."""
    pairs = []
    if reference and candidate:
        overlap = np.array([[compute_box_iou(a["box"], b["box"]) for b in candidate]
                            for a in reference])
        # Ưu tiên số cặp đủ ngưỡng rồi tổng IoU, không dùng thứ tự track ID.
        weights = np.where(overlap >= ALERT_IOU, min(overlap.shape) + 1 + overlap, 0)
        rows, cols = linear_sum_assignment(-weights)
        pairs = [(int(i), int(j)) for i, j in zip(rows, cols) if weights[i, j] > 0]
    matched_a = {i for i, _ in pairs}
    matched_b = {j for _, j in pairs}
    return {
        "matched": len(pairs),
        "lost": [a for i, a in enumerate(reference) if i not in matched_a],
        "added": [b for j, b in enumerate(candidate) if j not in matched_b],
        "max_delay_frames": max((candidate[j]["frame"] - reference[i]["frame"]
                                 for i, j in pairs), default=None),
    }


def aggregate(clips):
    frames = sum(c["frames"] for c in clips)
    duration = sum(c["duration_sec"] for c in clips)
    wall = sum(c["wall_sec"] for c in clips)
    cpu = sum(c["process_cpu_sec"] for c in clips)
    sizes = Counter()
    for c in clips:
        sizes.update(c["tracker_imgsz_counts"])
    return {
        "frames": frames, "video_seconds": duration,
        "inferences": sum(c["inference_count"] for c in clips),
        "tracker_imgsz_counts": dict(sizes),
        "clahe_count": sum(c["clahe_count"] for c in clips),
        "wall_sec": round(wall, 5), "cpu_sec": round(cpu, 5),
        "cpu_sec_per_video_sec": round(cpu / duration, 5),
        "source_frames_per_wall_sec": round(frames / wall, 3),
        "worst_clip_tracker_p95_ms": max(c["tracker_p95_ms"] for c in clips),
        "alert_counts": {c["video_id"]: len(c["alerts"]) for c in clips},
    }


def run_profile(cfg, videos, *, legacy=False):
    clips, labeled = [], {}
    config = None
    for video in videos:
        vid = video["video_id"]
        diagnostics = {}
        with redirect_stdout(io.StringIO()):
            result = evaluate_single_video(video["video_path"], video["roi_path"], cfg=cfg,
                                           crop_dir=None, diagnostics=diagnostics)
        if not result:
            raise RuntimeError(f"Không xử lý được {vid}")
        config = result["configuration"]
        expected = math.ceil(result["total_frames"] / (config["frame_skip"] + 1))
        if diagnostics["inference_count"] != expected:
            raise RuntimeError(f"Số lượt suy luận không khớp ở {vid}")
        if config["enable_multiscale_confirm"] and not diagnostics["multiscale_active_at_end"]:
            raise RuntimeError(f"Tracker đã tự tắt đa tỉ lệ ở {vid}")
        if cfg["enhancements"]["roi_crop"]["enabled"] and diagnostics.get("roi_crop_count") != expected:
            raise RuntimeError(f"Không cắt ROI đủ {expected} lượt ở {vid}")
        clips.append({
            "video_id": vid, "purpose": video["purpose"], "frames": result["total_frames"],
            "duration_sec": result["duration_sec"],
            "tracker_p95_ms": result["latency_stats"]["tracker_p95_ms"], **diagnostics,
        })
        if not legacy or video["purpose"] == LABELED:
            labeled[vid] = result
    scores = export_metrics(compute_metrics_from_ground_truth(labeled, GROUND_TRUTH if legacy else LABEL_FILE))
    items = scores.pop("item_evaluations")
    scores["rows"] = [{k: row[k] for k in ("video_id", "object_id", "gt_label", "matched_track_id",
                                           "system_status", "eval_result", "total_detections",
                                           "avg_conf", "avg_overlap", "spatial_iou")} for row in items]
    return {
        "configuration": config, "metrics": scores, "clips": clips,
        "groups": {group: aggregate([c for c in clips if c["purpose"] == group])
                   for group in (LABELED, STRESS)},
        "combined_cost": aggregate(clips),
    }


def compare_runs(reference, candidate):
    def statuses(run):
        return {(r["video_id"], r["object_id"]): r["eval_result"] for r in run["metrics"]["rows"]
                if r["gt_label"] != "BACKGROUND"}

    old, new = statuses(reference), statuses(candidate)
    if old.keys() != new.keys():
        raise ValueError("Khác bộ nhãn")
    by_id = {c["video_id"]: c for c in reference["clips"]}
    if set(by_id) != {c["video_id"] for c in candidate["clips"]}:
        raise ValueError("Khác bộ video")
    changes = {}
    for c in candidate["clips"]:
        v = c["video_id"]
        if (c["frames"], c["duration_sec"]) != (by_id[v]["frames"], by_id[v]["duration_sec"]):
            raise ValueError(f"Khác thời lượng hoặc số khung ở {v}")
        changes[v] = compare_alerts(by_id[v]["alerts"], c["alerts"])
    return {
        "changed_labels": [{"video_id": v, "object_id": k, "before": old[v, k], "after": new[v, k]}
                           for v, k in old if old[v, k] != new[v, k]],
        "alert_comparison": changes,
    }


def summarize(trials):
    summary = {}
    for name in trials[0]:
        runs = [trial[name] for trial in trials]
        costs = [r["combined_cost"] for r in runs]
        summary[name] = {
            "median_cpu_sec": median(c["cpu_sec"] for c in costs),
            "median_wall_sec": median(c["wall_sec"] for c in costs),
            "median_throughput": median(c["source_frames_per_wall_sec"] for c in costs),
            "all_labels_unchanged": all(not r["vs_default"]["changed_labels"] for r in runs),
            "all_alerts_matched": all(not (d["lost"] or d["added"]) for r in runs
                                      for d in r["vs_default"]["alert_comparison"].values()),
        }
    for row in summary.values():
        row["cpu_reduction_pct"] = round(100 * (1 - row["median_cpu_sec"] / summary["default"]["median_cpu_sec"]), 2)
    return summary


def run(names, repeats, *, legacy=False):
    base = load_settings()
    if "roi_crop" in names and base["enhancements"]["roi_crop"]["enabled"]:
        raise ValueError("Cần tắt cắt ROI ở cấu hình gốc để so sánh với toàn khung")
    model = resolve_model_path(base)
    if not model.lower().endswith(".onnx") or base["detector"]["device"] != "cpu":
        raise ValueError("Phép so sánh này dùng ONNX trên CPU")
    # Keep the original two cost cohorts even when all six clips are scored.
    videos = verified_group(LABELED) + verified_group(STRESS) if legacy else reference()[0]
    gt_file = GROUND_TRUTH if legacy else LABEL_FILE
    files = [CATALOG, gt_file, "configs/settings.yaml", base["tracking"]["tracker_config"], model,
             "src/evaluation/scoring.py", "src/evaluation/evaluate_videos.py", "src/evaluation/compare_settings.py",
             "src/evaluation/observations.py", "src/roi/geometry.py", "src/tracking/roi_crop.py",
             "src/tracking/session_bytetrack.py", "src/violation/checker.py", "src/tracking/motion_filter.py",
             "src/tracking/tracker.py", "src/tracking/verifier.py", "src/utils/config_loader.py"]
    files.extend(v[key] for v in videos for key in ("video_path", "roi_path"))
    hashes = {f: sha256(f) for f in files}
    trials = []
    for i in range(repeats):
        trial = {}
        for name in names if i % 2 == 0 else reversed(names):
            print(f"Lượt {i+1}/{repeats} · {name}", flush=True)
            trial[name] = run_profile(profile_settings(base, name), videos, legacy=legacy)
            m = trial[name]["metrics"]
            cost = trial[name]["combined_cost"]
            print(f"  TP {m['true_positives']} FP {m['false_positives']} FN {m['false_negatives']} "
                  f"TN {m['true_negatives']} · CPU {cost['cpu_sec']} s · {cost['alert_counts']}", flush=True)
        for data in trial.values():
            data["vs_default"] = compare_runs(trial["default"], data)
        trials.append(trial)
    if any(sha256(f) != digest for f, digest in hashes.items()):
        raise RuntimeError("Đầu vào thay đổi trong lúc chạy")
    return {
        "metadata": {"generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                     "hardware": platform.processor(), "platform": platform.platform(),
                     "python": platform.python_version(), "logical_cpus": os.cpu_count(),
                     "packages": {p: version(p) for p in ("ultralytics", "scipy", "onnxruntime")},
                     "source_type": "AI_GENERATED", "field_recording": False,
                     "ground_truth_file": gt_file, "ground_truth_version": "legacy" if legacy else VERSION,
                     "alert_iou_threshold": ALERT_IOU, "scoring_protocol": SCORING_PROTOCOL,
                     "median_iou_threshold": MEDIAN_IOU_THRESHOLD,
                     "observation_protocol": OBSERVATION_PROTOCOL,
                     "profiles": {name: PROFILES[name] for name in names}, "sha256": hashes},
        "summary": summarize(trials), "trials": trials,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", action="store_true", help="Chỉ chấm 3 video với 16 nhãn cũ.")
    parser.add_argument("--profiles", nargs="+", choices=list(PROFILES),
                        default=[p for p in PROFILES if p != "roi_crop"],
                        help="Dùng --profiles roi_crop để so sánh toàn khung với cắt ROI trên mọi lượt.")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--output", type=Path, required=True, help="Đường dẫn JSON mới, không ghi đè")
    args = parser.parse_args()
    names = list(dict.fromkeys(["default", *args.profiles]))
    if args.repeats < 1 or args.output.suffix.lower() != ".json" or args.output.exists():
        parser.error("Cần số lượt dương và tên tệp JSON chưa tồn tại")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result = run(names, args.repeats, legacy=args.legacy)
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2, ensure_ascii=False, allow_nan=False)
        out.write("\n")
    print(f"Đã ghi {args.output}")


if __name__ == "__main__":
    main()
