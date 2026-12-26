"""Replay the 11 reviewed clips with the production scorer, without inference or tuning."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
from evaluation.scoring import (
    SCORING_PROTOCOL, MEDIAN_IOU_THRESHOLD, compute_box_iou, compute_metrics_from_ground_truth,
)

ORIGINAL = HERE.parent / "muc_26_6_50"
PROOF = ORIGINAL / "results"
LABELS = {"A": HERE.parent / "muc_26_6_43_48/reviewed_6/labels.json", "B": ORIGINAL / "labels_B.json"}
KEYS = ("true_positives", "false_positives", "false_negatives", "true_negatives")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, entries):
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(entries[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(entries)


def summarize(name, records, counts):
    tp, fp, fn, tn = counts
    return dict(scene=name, clips=len(records), seconds=sum(r["duration_sec"] for r in records),
                tp=tp, fp=fp, fn=fn, tn=tn, precision=tp/(tp+fp) if tp+fp else None,
                recall=tp/(tp+fn) if tp+fn else None, f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None)


def inspect_miss(item, result):
    """Diagnostic only. A nearby track can belong to another sign."""
    box = item["approx_box_xyxy"]
    start, end = item["appearance_time_range_sec"]
    times = result["inference_times"]
    candidates = []
    for tid, track in result["tracks"].items():
        values = [compute_box_iou(box, b)
                  for step, b in zip(track["observed_steps"], track["boxes"], strict=True)
                  if start <= times[step] <= end]
        if values and max(values) > 0:
            candidates.append((median(values), max(values), tid, len(values),
                               sum(v >= MEDIAN_IOU_THRESHOLD for v in values)))
    med, peak, tid, n, hits = max(candidates, default=(0, 0, None, 0, 0))
    return dict(object_id=item["object_id"], description=item.get("description", ""),
                height_px=box[3]-box[1], candidate_id=tid, median_iou=med,
                candidate_peak_iou=peak, observations=n, hits_at_050=hits,
                candidate_status=result["tracks"][tid]["final_status"] if tid is not None else "",
                max_iou_any_track=max((v[1] for v in candidates), default=0))


def main(out):
    if SCORING_PROTOCOL != "object_alert_v4" or MEDIAN_IOU_THRESHOLD != .5:
        raise ValueError("Cần đúng giao thức object_alert_v4")
    pins = {**read(ORIGINAL/"lock50.json"), **read(PROOF/"checksums.json")}
    used = {}
    def checked(path):
        key = path.relative_to(ROOT).as_posix()
        used[key] = digest(path)
        if pins[key] != used[key]:
            raise ValueError(f"Dữ liệu đã thay đổi tại {path}")
        return read(path)

    clips, totals, objects, captures, misses = [], [], [], {}, []
    for batch, path in LABELS.items():
        gt = checked(path)
        results = {}
        for scene, source in gt["video_sources"].items():
            raw = checked(PROOF/"proof"/f"{scene}.json")
            r = raw["result"]
            if (scene in captures or r["video_path"] != source["path"]
                    or r["roi_sha256"] != source["roi_sha256"]
                    or r["observation_protocol"] != "observed_only_v1"
                    or r["inference_count"] != len(r["inference_times"])):
                raise ValueError(scene)
            r["tracks"] = {int(k): v for k,v in r["tracks"].items()}
            results[scene] = captures[scene] = r
            m = compute_metrics_from_ground_truth({scene:r}, path)
            if m["true_positives"] + m["false_positives"] != len(raw["diag"]["alerts"]):
                raise ValueError(f"Cần rà lại số cảnh báo ở {scene}")
            clips.append(summarize(scene, [r], [m[k] for k in KEYS]))
            objects.extend(m["item_evaluations"])
            missed = {row["object_id"] for row in m["item_evaluations"] if row["eval_result"] == "FN"}
            misses.extend(inspect_miss(item, r) for item in gt["ground_truth_items"]
                          if item["video_id"] == scene and item["object_id"] in missed)
        m = compute_metrics_from_ground_truth(results, path)
        totals.append(summarize(batch, results.values(), [m[k] for k in KEYS]))
    count_keys = ("tp","fp","fn","tn")
    counts = [sum(row[k] for row in clips) for k in count_keys]
    if counts != [sum(row[k] for row in totals) for k in count_keys]:
        raise ValueError("Tổng theo đợt không khớp")
    total = summarize("TOTAL", captures.values(), counts)
    # Reference only. Archived strict results never participate in matching.
    with (PROOF/"scores.csv").open(encoding="utf-8-sig") as f:
        historical = {r["scene"]:r for r in csv.DictReader(f) if r["gate"]=="0.5"}
    for row in clips + totals + [total]:
        if any(row[k] != int(historical[row["scene"]][k]) for k in count_keys):
            raise ValueError(f"Khác số đếm đối chứng tại {row['scene']}")
    with (PROOF/"objects.csv").open(encoding="utf-8-sig") as f:
        expected = {r["object_id"]:(r["track_id"],r["outcome"]) for r in csv.DictReader(f) if r["gate"]=="0.5"}
    observed = {r["object_id"]:(str(r["matched_track_id"] or ""),r["eval_result"])
                for r in objects if r["row_type"]=="ground_truth"}
    if expected != observed or len(observed)!=62 or len(captures)!=11:
        raise ValueError("Kiểm tra lại các cặp ghép")
    out.mkdir(parents=True,exist_ok=False)
    save(out/"scores.csv", clips + totals + [total])
    save(out/"objects.csv", objects)
    save(out/"misses.csv", misses)
    info = dict(scoring_protocol=SCORING_PROTOCOL,median_iou_threshold=MEDIAN_IOU_THRESHOLD,
                source_type="AI_GENERATED", inference_replayed=True,
                matched=sum(bool(tid) for tid,_ in observed.values()),
                scorer_sha256=digest(ROOT/"src/evaluation/scoring.py"), inputs=used, total=total)
    (out/"summary.json").write_text(json.dumps(info,indent=2,allow_nan=False)+"\n",encoding="utf8")
    print(total, "matched", info["matched"],"rows", len(objects))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path,help="Thư mục kết quả mới")
    main(parser.parse_args().out)
