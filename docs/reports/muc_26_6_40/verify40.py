"""Independent cross-check using Python's standard library. Run from project root."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WORK = ROOT/"artifacts/runs/sweep_26_6_40"


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def table(p):
    with p.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def verify():
    if not __debug__ or Path.cwd() != ROOT:
        raise RuntimeError("Run at project root without -O")
    plan = read(HERE/"protocol.json")
    scenes = read(HERE.parent/"muc_26_6_37/inputs.json")["cases"]
    gt = read(ROOT/"configs/ground_truth/v1.1/labels.json")["ground_truth_items"]
    truth = {r["object_id"]: r for r in gt}
    tables = {name: table(HERE/(name+".csv")) for name in
              "summary events scores changes frames diagnostics timing continuity truck votes".split()}
    prior = table(HERE.parent/"muc_26_6_39/scores.csv")
    refs = table(HERE.parent/"muc_26_6_38/scores.csv")
    assert len(tables["summary"]) == 6 and len(tables["timing"]) == 78
    assert len(tables["frames"]) == 1500 and len(tables["diagnostics"]) == 30
    total = 0
    for mode in plan["modes"]:
        hashes = read(HERE/(mode+".json"))["files"]
        for rate in plan["rates"]:
            def group(key):
                return [r for r in tables[key] if r["mode"] == mode and int(r["hz"]) == rate]

            summary, = group("summary")
            results = group("scores")
            labeled = {r["object_id"]: r for r in results if r["row_type"] == "ground_truth"}
            assert set(labeled) == set(truth) and len(group("continuity")) == 43+16
            assert all(r["gt_label"] == truth[k]["ground_truth_label"] for k, r in labeled.items())
            counts = Counter(r["eval_result"] for r in results)
            tp, fp, fn, tn = [counts[k] for k in ("TP", "FP", "FN", "TN")]
            assert tp+fn == 43 and tn == 2
            keys = "true_positives false_positives false_negatives true_negatives".split()
            assert [int(summary[k]) for k in keys] == [tp, fp, fn, tn]
            for k, value in zip(["precision", "recall", "f1_score"],
                                [tp/(tp+fp), tp/43, 2*tp/(2*tp+fp+fn)]):
                assert abs(float(summary[k])-value) < 1e-12
            base = {r["object_id"]: r["eval_result"] for r in refs
                    if int(r["hz"]) == rate and r["mode"] == "roi640"}
            actual = {(k, base[k], r["eval_result"]) for k, r in labeled.items() if r["eval_result"] != base[k]}
            assert actual == {(r["ref"], r["installed"], r["current"]) for r in group("changes")
                              if r["ref"] in truth}
            assert all(b != "TP" for _, b, _ in actual)
            if mode == "installed":
                prior_row, = [r for r in prior if int(r["hz"]) == rate and r["mode"] == "roi640"]
                assert not actual and all(summary[k] == prior_row[k] for k in keys+["f1_score"])
            events = group("events")
            assert Counter((e["scene"], e["track"]) for e in events if e["role"] == "gt") == Counter(
                (r["video_id"], r["matched_track_id"]) for r in results if r["eval_result"] in ("TP", "FP"))
            reg = [e for e in events if e["role"] == "regression"]
            assert len(reg) == len({e["assigned"] for e in reg}) == int(summary["regression_hits"])
            assert all(e["kind"] == "hit" for e in reg)
            truck, = group("truck")
            assert truck["truck_alerts"] == "0" and truck["id_pre"] == truck["id_back"] != ""
            assert sum(e["assigned"] == "03.1" for e in reg) == 1
            runs = {}
            for scene in scenes:
                tag = f"{mode}/{rate}/{scene}.json"
                raw = (WORK/tag).read_bytes()
                assert hashlib.sha256(raw).hexdigest() == hashes[tag], tag
                x = runs[scene] = json.loads(raw)
                diag = x["diag"]
                assert Counter((a["frame"], a["track_id"]) for a in diag["alerts"]) == Counter(
                    (int(e["frame"]), int(e["track"])) for e in events if e["scene"] == scene)
                assert not diag["roi_recheck_failed"]
                attempts = [(f["f"], v["tid"], v["tid"] in f["extra"]["matched"], v["accepted"])
                            for f in x["trace"] for v in f["votes"]]
                assert attempts == [(int(v["frame"]), int(v["tid"]), v["matched"] == "True",
                                     v["accepted"] == "True") for v in group("votes") if v["scene"] == scene]
                total += 1
            for field, raw_key in [("cpu_sec", "process_cpu_sec"), ("wall_sec", "wall_sec"),
                                   ("steps", "inference_count"), ("rechecks", "roi_recheck_calls")]:
                assert abs(float(summary[field])-sum(x["diag"][raw_key] for x in runs.values())) < 1e-6
            for row in group("diagnostics"):
                key = row["object_id"]
                linked = labeled[key]
                assert row["track"] == linked["matched_track_id"] and row["outcome"] == linked["eval_result"]
                tid = row["track"]
                trace = runs[linked["video_id"]]["trace"]
                diary = [f for f in group("frames") if f["object_id"] == key]
                assert [int(r["frame"]) for r in diary] == [f["f"] for f in trace]
                live = [t for f in trace for t in f["tracks"] if str(t["id"]) == tid and not t["coast"]]
                attempts = [(f, v) for f in trace for v in f["votes"] if str(v["tid"]) == tid]
                assert len(live) == int(row["observed"]) and len(attempts) == int(row["attempt"])
                assert sum(v["tid"] in f["extra"]["matched"] for f, v in attempts) == int(row["matched"])
                assert sum(v["accepted"] for _, v in attempts) == int(row["accepted"])
                assert max((t["sec"] for t in live), default=None) == (float(row["max_seconds"]) if live else None)
                assert any(t["alert"] for t in live) == (row["outcome"] == "TP")
    assert total == 78
    print(f"OK: {total} traces, 6 score groups, 270 GT verdicts, {len(tables['events'])} alerts, "
          "30 diagnostic rows, 1500 samples. Reference 26.6.39 reproduced.")


if __name__ == "__main__":
    verify()