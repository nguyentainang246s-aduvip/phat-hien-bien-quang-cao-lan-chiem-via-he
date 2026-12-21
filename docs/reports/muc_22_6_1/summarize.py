"""Recompute counts from raw object decisions and check the two measured rounds."""
from collections import Counter
import csv
from hashlib import sha256
import json
import sys
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = ROOT / "artifacts/evaluation/gt_v1_1"


def read(p):
    return json.loads(p.read_text("utf-8-sig"))


def save(p, rows):
    with p.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def hashes(inputs):
    for p, digest in inputs.items():
        check(sha256((ROOT / p).read_bytes()).hexdigest() == digest, p)


def main():
    sys.path.insert(0, str(ROOT/"scripts"))
    from compare_contact import replay_inputs
    labels = read(ROOT/"configs/ground_truth/v1.1/labels.json")
    objects = {r["object_id"]: (r["video_id"], r["ground_truth_label"]) for r in labels["ground_truth_items"]}
    report = read(DATA/"verified/system_eval_results.json")
    metadata = report["metadata"]
    check(metadata["ground_truth_version"] == "1.1" and metadata["reviewed_revision"] == 87, "GT")
    hashes(report["integrity_hashes"])
    official = report["metrics_version_b_official"]["item_evaluations"]
    fn = {r["object_id"] for r in official if r["eval_result"] == "FN"}
    check(fn == {"V1_OBJ_6","V3_OBJ_16","V3_OBJ_17"}, "Cases")
    for name, size in (("scale",4), ("bytetrack",6)):
        path = DATA/name
        meta = read(path/"summary.json")
        check(meta["scoring_protocol"] == "object_alert_v3", name)
        hashes(replay_inputs(meta["sha256"]))
        check(all(meta["sha256"].get(k) == v for k,v in report["integrity_hashes"].items()), name)
        a,b = [read(path/f"round_{i}.json") for i in (1,2)]
        check(len(a) == size and list(a) == list(reversed(b)), name)
        output = []
        for key, run in a.items():
            m = run["metrics"]
            rows = m["rows"]
            check(m == b[key]["metrics"], f"Metric drift {key}")
            check({r["object_id"]:(r["video_id"],r["gt_label"]) for r in rows
                   if r["gt_label"]!="BACKGROUND"} == objects, key)
            if key == "default":
                check(rows == [{k:r[k] for k in rows[0]} for r in official], "Default mismatch")
            for c,d in zip(run["clips"], b[key]["clips"], strict=True):
                check(c["video_id"] == d["video_id"] and c["alerts"] == d["alerts"]
                      and c["inference_count"] == d["inference_count"] == 80, key)
            counts = Counter(r["eval_result"] for r in rows)
            tp,fp,miss,tn = [counts[k] for k in ("TP","FP","FN","TN")]
            check(tp+miss == 43 and sum(len(c["alerts"]) for c in run["clips"]) == tp+fp, key)
            f1 = 2*tp/(2*tp+fp+miss)
            check(round(f1,4)==m["f1_score"],key)
            costs = [x[key]["combined_cost"] for x in (a,b)]
            cpu = [c["cpu_sec"] for c in costs]
            wall = [c["wall_sec"] for c in costs]
            steps = costs[0]["tracker_imgsz_counts"]
            check(steps == costs[1]["tracker_imgsz_counts"] and sum(steps.values()) == 480, key)
            output.append(dict(profile=key,TP=tp,FP=fp,FN=miss,TN=tn,F1=f1,
                alerts=tp+fp,seen_for_baseline_fn=sum(r["total_detections"] for r in rows if r["object_id"] in fn),
                steps640=steps.get("640",0),steps960=steps.get("960",0),
                cpu_1=cpu[0],cpu_2=cpu[1],cpu_median=median(cpu),
                wall_1=wall[0],wall_2=wall[1],wall_median=median(wall),inference_per_wall_sec=480/median(wall)))
            print(name,key,tp,fp,miss,tn,output[-1]["seen_for_baseline_fn"],median(cpu),median(wall))
        if name == "scale":
            old = read(ROOT/"configs/ground_truth/v1.0/labels.json")
            box = next(t["approx_box_xyxy"] for t in old["ground_truth_items"] if t["object_id"]=="V6_OBJ_13")
            check(box == [530,283,553,321], "Parent GT")
            for config,tid,region in [("fixed960",10,[531,286,551,315]), ("default",11,[802,317,823,353])]:
                clip = next(v for v in a[config]["clips"] if v["video_id"] == "videotest6")
                check(any(e["frame"]==73 and e["box"]==region and e["track_id"]==tid for e in clip["alerts"]),config)
        save(path/"summary.csv",output)
    sweep = read(HERE/"sweep.json")
    hashes(replay_inputs(sweep["hashes"]))
    check(len(sweep["profiles"]) == 16 and len(sweep["reference_overlap"]) == 45, "Sweep")
    check([{k:r[k] for k in rows[0]} for r in sweep["profiles"]["base"]["rows"]] ==
          [{k:r[k] for k in rows[0]} for r in official], "Replay mismatch")
    print("FN overlap", {k:sweep["reference_overlap"][k] for k in sorted(fn)})


if __name__ == "__main__":
    main()
