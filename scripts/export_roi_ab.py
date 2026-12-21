"""Export paired GT v1.0 or v1.1 runs from a trials.json. Run from the project root."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from roi.geometry import inference_crop


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_table(path, records, fields=None):
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields or list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def check(test, message):
    if not test:
        raise ValueError(message)


def confusion(rows):
    counts = Counter(r["eval_result"] for r in rows)
    tp, fp, fn, tn = (counts[k] for k in ("TP", "FP", "FN", "TN"))
    check(tp + fp + fn + tn == len(rows), "Unknown classification")
    return dict(TP=tp, FP=fp, FN=fn, TN=tn, F1=round(2 * tp / (2 * tp + fp + fn), 5))


def export(folder):
    source = load(folder / "trials.json")
    meta, trials = source["metadata"], source["trials"]
    version = meta["ground_truth_version"]
    check(version in ("1.0", "1.1") and meta["profiles"] ==
          {"default": {}, "roi_crop": {"roi_crop": True}}, "Expected GT v1.0/v1.1, default vs roi_crop")
    labels = load(meta["ground_truth_file"])["ground_truth_items"]
    check(len(labels) == (45 if version == "1.1" else 46) and len(trials) >= 2, "Incomplete experiment")
    for path, digest in meta["sha256"].items():
        if path.endswith((".mp4", ".json", ".onnx", ".yaml")):
            check(hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest, f"Changed input: {path}")
    archive = "gt_v1_1/verified" if version == "1.1" else "gt_v1"
    baseline = load(f"artifacts/evaluation/{archive}/system_eval_results.json")
    check(meta["ground_truth_file"] == baseline["metadata"]["ground_truth_file"], "GT path mismatch")
    official = baseline["metrics_version_b_official"]["item_evaluations"]
    by_id = {v["video_id"]: v for v in baseline["videos"]}
    ids = {(r["video_id"], r["object_id"]) for r in labels}
    table, clips, extras, costs = [], [], [], []
    profiles = {"default": "full", "roi_crop": "crop"}
    for n, pair in enumerate(trials, 1):
        check(list(pair) == (list(profiles) if n % 2 else list(reversed(profiles))), "Unexpected run order")
        for name, mode in profiles.items():
            run = pair[name]
            cfg = run["configuration"]
            check(cfg == dict(baseline["configuration"], roi_crop_enabled=(mode == "crop")),
                  "Only roi_crop_enabled may differ")
            rows = run["metrics"]["rows"]
            cases = {(r["video_id"], r["object_id"]) for r in rows if r["gt_label"] != "BACKGROUND"}
            check(cases == ids and sum(r["gt_label"] != "BACKGROUND" for r in rows) == len(labels), "Different labels")
            if mode == "full":
                fields = ("video_id", "object_id", "matched_track_id", "eval_result", "system_status",
                          "total_detections", "avg_conf", "avg_overlap", "spatial_iou")
                def signature(items):
                    return sorted(tuple(r[k] for k in fields) for r in items)
                check(signature(rows) == signature(official), "Full frame differs from 22.2")
            check(rows == trials[0][name]["metrics"]["rows"], "Variable object outcomes. Inspect individual runs.")
            check(len(run["clips"]) == 6 and {c["video_id"] for c in run["clips"]} == set(by_id), "Clip mismatch")
            cost = run["combined_cost"]
            costs.append(dict(trial=n, order=list(pair).index(name)+1, mode=mode, **confusion(rows),
                              wall_s=cost["wall_sec"], cpu_s=cost["cpu_sec"],
                              frames_s=cost["source_frames_per_wall_sec"],
                              inference_hz=round(cost["inferences"]/cost["wall_sec"], 4),
                              tracker_p95_max_ms=cost["worst_clip_tracker_p95_ms"],
                              n640=cost["tracker_imgsz_counts"].get("640", 0),
                              n960=cost["tracker_imgsz_counts"].get("960", 0)))
            for c in run["clips"]:
                vid = c["video_id"]
                check(c["frames"] == 240 and c["inference_count"] == 80 and
                      c["roi_crop_count"] == (80 if mode == "crop" else 0), f"Partial crop {vid}")
                first = next(x for x in trials[0][name]["clips"] if x["video_id"] == vid)
                check(all(c[k] == first[k] for k in ("first_confirmed_frame", "alerts", "tracker_imgsz_counts")),
                      f"Unstable events {vid}")
    for vid, video in by_id.items():
        roi = load(video["roi_config_path"])
        w, h = (roi["resolution"][k] for k in ("width","height"))
        crop = inference_crop(roi["polygons"], w, h, baseline["configuration"]["roi_crop_padding_ratio"])
        check(crop is not None, f"No crop in {vid}")
        x, y, x2, y2 = crop
        mapped = {}
        for name, mode in profiles.items():
            runs = [next(c for c in pair[name]["clips"] if c["video_id"] == vid) for pair in trials]
            c = runs[0]
            items = [r for r in trials[0][name]["metrics"]["rows"] if r["video_id"] == vid]
            clips.append(dict(video=vid, mode=mode, width=x2-x if mode=="crop" else w,
                              height=y2-y if mode=="crop" else h, **confusion(items),
                              matched=sum(r["matched_track_id"] is not None and r["gt_label"]!="BACKGROUND" for r in items),
                              alerts=len(c["alerts"]), n960=c["tracker_imgsz_counts"].get("960", 0),
                              median_wall_s=round(median(r["wall_sec"] for r in runs),5),
                              median_cpu_s=round(median(r["process_cpu_sec"] for r in runs),5),
                              median_tracker_p95_ms=round(median(r["tracker_p95_ms"] for r in runs),3)))
            mapped[mode] = {}
            for r in items:
                tid = r["matched_track_id"]
                confirm = c["first_confirmed_frame"].get(str(tid))
                if r["gt_label"] == "BACKGROUND":
                    event = next((e for e in c["alerts"] if e["track_id"] == tid), None)
                    extras.append(dict(video=vid, mode=mode, track_id=tid, frame=confirm,
                                       alert_box=event["box"] if event else None, observations=r["total_detections"],
                                       avg_conf=r["avg_conf"]))
                else:
                    mapped[mode][r["object_id"]] = {**r, "confirmed_frame":confirm}
        for label in labels:
            if label["video_id"] != vid:
                continue
            oid = label["object_id"]
            row = dict(video=vid, object_id=oid, description=label["description"], gt=label["ground_truth_label"])
            for key in ("eval_result","system_status","matched_track_id","total_detections","avg_conf",
                        "avg_overlap","spatial_iou","confirmed_frame"):
                for mode, group in mapped.items():
                    row[f"{mode}_{key}"] = group[oid][key]
            table.append(row)
    write_table(folder/"per_object.csv", table)
    write_table(folder/"per_video.csv", clips)
    write_table(folder/"unmatched.csv", extras, ["video","mode","track_id","frame","alert_box","observations","avg_conf"])
    write_table(folder/"costs.csv", costs)
    print(f"Verified {len(trials)} pairs, {len(table)} labels, {len(extras)} unmatched rows across both modes")


if __name__ == "__main__":
    export(Path(sys.argv[1]))

