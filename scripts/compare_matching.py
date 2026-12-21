"""22.4.2.2. Capture each detector run once for paired, offline scoring."""
import argparse
import csv
from contextlib import redirect_stdout
import io
import json
from pathlib import Path

from compare_bytetrack import BASELINE, VARIANTS, make_profiles
from frozen_gt import LABEL_FILE, reference
from utils.config_loader import load_settings
from video_catalog import sha256
from evaluation.scoring import (
    SCORING_PROTOCOL, compute_metrics_from_ground_truth, export_metrics, match_gt_to_tracks_robust,
)
from evaluation.evaluate_videos import evaluate_single_video


def capture(folder):
    videos, _ = reference()
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    hashes = baseline["integrity_hashes"]
    if any(sha256(f) != digest for f, digest in hashes.items()):
        raise ValueError("Đầu vào khác mục 22.2")
    folder.mkdir(exist_ok=False, parents=True)
    profiles = make_profiles(load_settings(), folder)
    for name, cfg in profiles.items():
        print(name, flush=True)
        results = {}
        for video in videos:
            diag = {}
            with redirect_stdout(io.StringIO()):
                data = evaluate_single_video(video["video_path"], video["roi_path"], cfg=cfg,
                                             crop_dir=None, diagnostics=diag)
            if len(data["inference_times"]) != diag["inference_count"] or diag["roi_crop_count"]:
                raise ValueError("Sai số lượt suy luận hoặc bật cắt ROI")
            data["alerts"] = diag["alerts"]
            results[video["video_id"]] = data
        with (folder / f"{name}.json").open("x", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, allow_nan=False)
    if any(sha256(f) != digest for f, digest in hashes.items()):
        raise ValueError("Đầu vào thay đổi khi chạy")
    (folder / "inputs.json").write_text(json.dumps(hashes, indent=2), encoding="utf-8")


def interval_copy(data):
    """Đối chứng v2 trên cùng hộp, điểm và trạng thái, chỉ bỏ lịch sử lượt chạy AI."""
    legacy = {}
    for vid, video in data.items():
        clip = video.copy()
        del clip["inference_times"]
        clip["tracks"] = {tid: {k: v for k, v in t.items() if k != "observed_steps"}
                          for tid, t in video["tracks"].items()}
        legacy[vid] = clip
    return legacy


def compare(folder, out):
    hashes = json.loads((folder / "inputs.json").read_text("utf-8"))
    if any(sha256(f) != digest for f, digest in hashes.items()):
        raise ValueError("Đầu vào đã thay đổi")
    labels = json.loads(Path(LABEL_FILE).read_text("utf-8"))["ground_truth_items"]
    summary = {"before": "object_alert_v2", "after": SCORING_PROTOCOL,
               "source": "AI_GENERATED", "inputs": hashes, "profiles": {}}
    rows = []
    for profile in VARIANTS:
        path = folder / f"{profile}.json"
        data = json.loads(path.read_text("utf-8"))
        if set(data) != {item["video_id"] for item in labels}:
            raise ValueError("Thiếu video hoặc sai bộ video")
        for vid in data.values():
            vid["tracks"] = {int(k): v for k, v in vid["tracks"].items()}
        previous = interval_copy(data)
        info = {"capture_sha256": sha256(path), "alerts": sum(len(v["alerts"]) for v in data.values()),
                "changed_pairs": []}
        summary["profiles"][profile] = info
        for mode, source in (("v2", previous), ("v3", data)):
            metrics = export_metrics(compute_metrics_from_ground_truth(source, LABEL_FILE))
            for row in metrics.pop("item_evaluations"):
                rows.append(dict(profile=profile, protocol=mode, **{
                    key: row[key] for key in ("video_id", "object_id", "gt_label", "matched_track_id",
                                              "total_detections", "spatial_iou", "temporal_iou", "match_score",
                                              "system_status", "eval_result")
                }))
            info[mode] = metrics

        def selected(mode):
            return {(r["video_id"], r["object_id"]): r["matched_track_id"] for r in rows
                    if r["profile"] == profile and r["protocol"] == mode and r["gt_label"] != "BACKGROUND"}

        old, new = selected("v2"), selected("v3")
        for item in labels:
            vid, oid = item["video_id"], item["object_id"]
            a, b = old[vid, oid], new[vid, oid]
            if a == b:
                continue
            detail = {"video_id": vid, "object_id": oid, "before": a, "after": b, "candidates": []}
            info["changed_pairs"].append(detail)
            for tid in sorted({a, b} - {None}):
                t = data[vid]["tracks"][tid]
                candidate = {"id": tid, "observed_steps": t["observed_steps"], "status": t["final_status"]}
                for mode, video in (("v2", previous[vid]), ("v3", data[vid])):
                    match = match_gt_to_tracks_robust(
                        [item], {tid: video["tracks"][tid]}, video["total_frames"] / video["duration_sec"],
                        inference_times=video.get("inference_times")
                    ).get(oid, {})
                    candidate[mode] = {k: match.get(k) for k in ("spatial_iou", "temporal_iou", "match_score")}
                detail["candidates"].append(candidate)

    out.mkdir(exist_ok=False, parents=True)
    with (out / "summary.json").open("x", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False, allow_nan=False)
    with (out / "objects.csv").open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--reuse", action="store_true", help="Chấm lại kết quả đã thu, không chạy lại AI")
    args = parser.parse_args()
    if not args.reuse:
        capture(args.folder)
    compare(args.folder, args.report)
