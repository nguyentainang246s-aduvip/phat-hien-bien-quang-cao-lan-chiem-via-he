"""Replay spatial and temporal policies on a common capture of the six GT v1.1 clips.
Run from the project root with the application environment. No model or YAML edits.
"""
import json
import sys
from copy import deepcopy
from pathlib import Path
from statistics import median

from shapely.geometry import Polygon, box

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from compare_contact import (
    BASE, LABEL_FILE, SCORING_PROTOCOL, ViolationChecker, capture,
    compute_metrics_from_ground_truth, export_metrics, load_settings, reference, replay, replay_inputs, sha256,
)


def measure():
    videos, _ = reference()
    cfg = load_settings()
    previous = json.loads((BASE / "round_1.json").read_text("utf8"))["default"]
    hashes = json.loads((BASE / "summary.json").read_text("utf8"))["sha256"]
    hashes = replay_inputs({p: h for p, h in hashes.items() if not p.startswith("scripts/")})
    for p in ["scripts/compare_contact.py", "src/roi/geometry.py", "src/violation/checker.py",
              "docs/reports/muc_22_6_1/run_sweep.py", (BASE / "round_1.json").as_posix()]:
        hashes[p] = sha256(p)
    if any(sha256(p) != h for p, h in hashes.items()):
        raise ValueError("Data or source mismatch with the scale run")
    labels = json.loads(Path(LABEL_FILE).read_text("utf-8-sig"))["ground_truth_items"]
    assert len(labels) == 45 and len(videos) == 6
    assert all(r["appearance_time_range_sec"] == [0, 10] for r in labels)
    arms = {"base": (30, True, 3)}
    arms.update({f"o{x}": (x, True, 3) for x in [0, 10, 20, 40, 50, 70, 75]})
    arms.update({f"t{x}": (30, True, x) for x in [1, 2, 2.5, 3.5, 4, 5]})
    arms.update({f"nofoot{x}": (x, False, 3) for x in (0, 30)})
    by_arm = {name: {} for name in arms}
    alerts = {name: {} for name in arms}
    geo = {}
    for video in videos:
        vid = video["video_id"]
        print(vid, flush=True)
        result, sequence, polygons, actual = capture(video, cfg)
        old = next(v for v in previous["clips"] if v["video_id"] == vid)
        for gt in labels:
            if gt["video_id"] != vid:
                continue
            rect = box(*gt["approx_box_xyxy"])
            geo[gt["object_id"]] = max(Polygon(p).intersection(rect).area / rect.area for p in polygons)
        for name, (pct, foot, seconds) in arms.items():
            local = deepcopy(cfg)
            local["temporal"]["confirm_seconds"] = seconds
            checker = ViolationChecker(threshold=pct / 100, ground_contact_rule=foot)
            states, events = replay(deepcopy(sequence), result["inference_times"], polygons, checker, local)
            tracks = result["tracks"]
            assert states.keys() == tracks.keys()
            if name == "base":
                assert events == actual == old["alerts"], vid
                assert all(states[k] == v["final_status"] for k, v in tracks.items())
            by_arm[name][vid] = dict(result, configuration=dict(result["configuration"],
                confirm_seconds=seconds, overlap_threshold=pct/100, ground_contact_rule=foot),
                tracks={k: dict(v, final_status=states[k]) for k, v in tracks.items()})
            alerts[name][vid] = events

    out = dict(protocol=SCORING_PROTOCOL, hashes=hashes, reference_overlap=geo, profiles={})
    for name, results in by_arm.items():
        metrics = export_metrics(compute_metrics_from_ground_truth(results, LABEL_FILE))
        rows = metrics.pop("item_evaluations")
        keys = previous["metrics"]["rows"][0].keys()
        rows = [{k: row[k] for k in keys} for row in rows]
        if name == "base":
            assert rows == previous["metrics"]["rows"]
        events = alerts[name]
        for row in rows:
            if row["eval_result"] == "TP":
                first = min((e["frame"] for e in events[row["video_id"]]
                             if e["track_id"] == row["matched_track_id"]), default=None)
                row["first_alert_s"] = (first - 1) / 24 if first else None
        delays = [r["first_alert_s"] for r in rows if r.get("first_alert_s") is not None]
        assert len(delays) == metrics["true_positives"]
        pct, foot, seconds = arms[name]
        out["profiles"][name] = dict(overlap_pct=pct, foot=foot, seconds=seconds,
            median_first_tp_s=median(delays), metrics=metrics, rows=rows, alerts=events)
        print(name, [metrics[k] for k in ("true_positives","false_positives","false_negatives",
                                          "true_negatives","f1_score")], median(delays))
    assert len(geo) == 45 and all(sha256(p) == h for p, h in hashes.items())
    return out


if __name__ == "__main__":
    data = measure()
    (HERE / "sweep.json").write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)
                                     + "\n", encoding="utf8")
