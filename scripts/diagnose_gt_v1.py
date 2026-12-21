"""Replay the 22.2 reference and trace the five disputed alerts without tuning."""
import csv
import json
import sys
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from evaluation import evaluate_videos as ev
from tracking.session_bytetrack import SessionByteTracker
from tracking.tracker import ObjectTracker
from tracking.verifier import TemporalVerifier
from tracking.motion_filter import MotionFilter

BASE = Path("artifacts/evaluation/gt_v1")
# Context only. Video 6 coordinates from the pre-review editor draft,
# artifacts/runs/ground_truth/draft.json. Never used as a scoring label.
EXCLUDED = {
    "V6_OBJ_6": [781, 353, 828, 400], "V6_OBJ_10": [140, 493, 188, 538],
    "V6_OBJ_15": [880, 423, 989, 492], "V6_OBJ_16": [936, 0, 1056, 331],
    "V6_OBJ_17": [243, 253, 327, 343],
}
# Probe only. T11 box at the first alert in the initial diagnostic replay.
T11_PROBE = [802, 317, 823, 353]


def check(condition, note):
    if not condition:
        raise ValueError(note)


def load(path):
    return Path(path).read_text(encoding="utf-8-sig")


def replay(video, targets):
    """Observe a single CLI process. All patches delegate to the original method."""
    steps = []
    check(video["total_frames"] == 240 and video["inference_count"] == 80, "Expected skip 2")
    track, byte = ObjectTracker.track, SessionByteTracker.update
    process, motion = TemporalVerifier.process_frame, MotionFilter.update
    active = {}
    associate = SessionByteTracker._first_association
    candidate = ObjectTracker._candidate

    def inspect_association(self, pool, detections, *args, **kwargs):
        # Read-only copy of the first assignment costs before ByteTrack updates the pool.
        costs = self.get_dists(pool, detections)
        active["costs"] = {(t.track_id, int(det.idx)): float(costs[i, j])
                           for i, t in enumerate(pool) for j, det in enumerate(detections)}
        active["states"] = {t.track_id: int(t.state) for t in pool}
        return associate(self, pool, detections, *args, **kwargs)

    def inspect_candidate(self, raw_id, *args, **kwargs):
        result = candidate(self, raw_id, *args, **kwargs)
        active["accepted"][raw_id] = result is not None
        return result

    def before_byte(self, results, *args, **kwargs):
        boxes = results.xyxy.tolist()
        active["det"] = list(zip(boxes, results.conf.tolist()))
        output = byte(self, results, *args, **kwargs)
        active["byte"] = {int(r[-1]): int(r[4]) for r in output}
        return output

    def after_tracker(self, *args, **kwargs):
        active.clear()
        active["accepted"] = {}
        result = track(self, *args, **kwargs)
        active["size"] = self.last_infer_imgsz
        active["raw"] = {k: rec["raw_id"] for k, rec in self.track_memory.items() if not rec["miss"]}
        active["motion"] = {}
        return result

    def after_motion(self, tid, *args, **kwargs):
        result = motion(self, tid, *args, **kwargs)
        active["motion"][tid] = result.copy()
        return result

    def after_verifier(self, *args, **kwargs):
        result = process(self, *args, **kwargs)
        ts = kwargs["current_timestamp"]
        frame = 1 + (self.current_frame_index - 1) * 3
        check(abs(ts - frame / 24) < 1e-6, "Unexpected timestamp")
        for case, ref in targets:
            tid = case["matched_track_id"]
            near = [(ev.compute_box_iou(ref, box), j, score)
                    for j, (box, score) in enumerate(active["det"])]
            iou, index, score = max(near, default=(0, None, None))
            # This diagnostic match is separate from the official scoring assignment.
            hit = iou >= 0.30
            # Attribute the best nearby box by its original detection index.
            # Nearby candidates can include an adjacent sign.
            if not hit:
                stage = "no_local_box"
            elif index not in active["byte"]:
                stage = "no_byte_output"
            elif active["byte"][index] != active["raw"].get(tid):
                stage = "not_on_target"
            else:
                stage = "on_target"
            source_id = active["byte"].get(index) if hit else None
            if source_id is not None and active["accepted"].get(source_id) is False:
                stage = "candidate_rejected"
            obj = next((o for o in result if o["track_id"] == tid), None)
            observed = obj is not None and not obj.get("is_coasted", False)
            rec = self.track_records.get(tid, {})
            row = dict(object_id=case["object_id"], track=tid, frame=frame, t=round(ts, 6),
                       imgsz=active["size"], stage=stage, pre_iou=round(iou, 4),
                       pre_conf=round(score, 5) if hit else None,
                       byte_id=source_id, local_index=index if hit else None,
                       raw_id=active["raw"].get(tid) if observed else None,
                       kind="seen" if observed else "coast" if obj else "missing",
                       seconds=round(rec.get("observed_seconds", 0), 6),
                       valid=None, span=None, density=None, stationary_s=None, moving=None,
                       box=None, conf=None, overlap=None, base=None, spatial=None,
                       avg=None, status=None, alert=False, gate=None)
            if observed:
                check(row["raw_id"] in active["byte"].values(), "Unknown tracker ID")
                spatial = obj["spatial_res"]
                mot = active["motion"][tid]
                span = min(self.observation_window, self.current_frame_index - rec.get("first_step", self.current_frame_index) + 1)
                valid = len(rec["valid_steps"])
                confs = [c for _, c in rec["viol_confs"]]
                avg = sum(confs) / len(confs) if confs else 0
                if not spatial["is_violation"]:
                    gate = "roi"
                elif mot["is_moving"]:
                    gate = "moving"
                elif rec["observed_seconds"] + 1e-9 < self.confirm_seconds:
                    gate = "time"
                elif valid < span * self.min_observation_ratio:
                    gate = "density"
                elif not mot["is_stationary"]:
                    gate = "stationary"
                elif avg < self.min_avg_confidence:
                    gate = "confidence"
                else:
                    gate = "pass"
                check((gate == "pass") == (obj["temporal_status"] == "CONFIRMED"), row)
                row.update(valid=valid, span=span, density=round(valid / span, 4),
                           stationary_s=round(mot["stationary_duration"], 6), moving=bool(mot["is_moving"]),
                           box=list(map(int, obj["box"])), conf=float(obj["conf"]),
                           overlap=spatial["overlap_ratio"], base=bool(spatial["is_base_inside"]),
                           spatial=bool(spatial["is_violation"]), avg=round(avg, 6),
                           status=obj["temporal_status"], alert=bool(obj["is_new_alert"]), gate=gate)
            row["_lookup"] = (active["costs"], active["states"])
            steps.append(row)
        return result

    with ExitStack() as stack:
        if targets:
            for cls, method, wrapper in [(SessionByteTracker, "update", before_byte),
                                         (SessionByteTracker, "_first_association", inspect_association),
                                         (ObjectTracker, "_candidate", inspect_candidate),
                                         (ObjectTracker, "track", after_tracker),
                                         (MotionFilter, "update", after_motion),
                                         (TemporalVerifier, "process_frame", after_verifier)]:
                stack.enter_context(patch.object(cls, method, wrapper))
        data = ev.run_single_video_eval_named(Path(video["video_path"]).name, crop_dir=None)
    check("error" not in data, data.get("error"))
    check(data["results"]["frames_processed"] == video["total_frames"] == 240
          and data["results"]["inference_count"] == video["inference_count"] == 80
          and data["results"]["configuration"]["frame_skip"] == 2, "Sampling changed")
    for case, _ in targets:
        trace = [r for r in steps if r["object_id"] == case["object_id"]]
        ids = {r["raw_id"] for r in trace if r["kind"] == "seen"}
        check(len(ids) == 1, "Changed raw IDs, examine assignment manually")
        raw_id = ids.pop()
        for row in trace:
            costs, states = row.pop("_lookup")
            row["byte_state_before"] = states.get(raw_id)
            row["first_cost"] = costs.get((raw_id, row.pop("local_index")))
    return steps, data


def summarize(rows):
    seen = [r for r in rows if r["kind"] == "seen"]
    check(len(rows) == 80 and seen, "Incomplete trace")
    return dict(observed=len(seen), coast=sum(r["kind"] == "coast" for r in rows),
                missing_steps=dict(Counter(r["stage"] for r in rows if r["kind"] != "seen")),
                high_cost_without_byte=sum(r["kind"] != "seen" and r["stage"] == "no_byte_output"
                                           and r["first_cost"] is not None and r["first_cost"] > 0.80 for r in rows),
                weak_without_byte=sum(r["kind"] != "seen" and r["stage"]=="no_byte_output" and r["pre_conf"] < 0.20 for r in rows),
                moving=sum(r["moving"] for r in seen), spatial=sum(r["spatial"] for r in seen),
                raw_ids=sorted({r["raw_id"] for r in seen}),
                max_s=max(r["seconds"] for r in seen), max_stationary=max(r["stationary_s"] for r in seen),
                gate_counts=dict(Counter(r["gate"] for r in seen)),
                first_alert=next((r["frame"] for r in seen if r["alert"]), None),
                sizes={size: dict(steps=len(group), pre=sum(r["pre_conf"] is not None for r in group),
                                  byte=sum(r["byte_id"] is not None for r in group),
                                  observed=sum(r["kind"]=="seen" for r in group))
                       for size in (640, 960) if (group := [r for r in rows if r["imgsz"]==size])})


def main(folder):
    check(not folder.exists(), f"Directory already exists: {folder}")
    check(Path.cwd() == ROOT, "Run from the repository root")
    check((BASE / "COMPLETE").is_file(), "Missing baseline")
    baseline = json.loads(load(BASE / "system_eval_results.json"))
    for path, sha in baseline["integrity_hashes"].items():
        check(ev.compute_file_sha256(path) == sha, f"Input has changed: {path}")
    gt = json.loads(load(ev.GROUND_TRUTH_FILE))
    check(set(EXCLUDED) <= set(gt["metadata"]["excluded_object_ids"]), "Unexpected exclusion list")
    draft = Path("artifacts/runs/ground_truth/draft.json")
    if draft.exists():
        removed = {t["id"]: t["box"] for c in json.loads(load(draft))["clips"]
                   if c["key"] == "videotest6" for t in c["items"] if t["removed"]}
        check(removed == EXCLUDED, "Different editor draft")
    refs = {r["object_id"]: r["approx_box_xyxy"] for r in gt["ground_truth_items"]}
    key = "metrics_version_b_official"
    cases = baseline[key]["item_evaluations"]
    fp = "UNMATCHED_videotest6_T11"
    check([c["object_id"] for c in cases if c["eval_result"] == "FP"] == [fp], "Unexpected FP")
    refs[fp] = T11_PROBE
    traces, summaries = [], {}
    for v in baseline["videos"]:
        items = [r for r in cases if r["video_id"] == v["video_id"]]
        targets = [(c, refs[c["object_id"]]) for c in items if c["eval_result"] in ("FN", "FP")]
        rows, data = replay(v, targets)
        fields = ("object_id", "matched_track_id", "eval_result", "system_status", "total_detections", "avg_conf", "avg_overlap")
        def signature(cases):
            return sorted(tuple(r[k] for k in fields) for r in cases)
        check(signature(items) == signature(data["gt_eval"]["items"]), f"Replay differs: {v['video_id']}")
        traces.extend(rows)
        for case, ref in targets:
            oid = case["object_id"]
            trace = [row for row in rows if row["object_id"] == oid]
            result = summarize(trace)
            check(result["observed"] == case["total_detections"], oid)
            result["ref_box"] = ref
            if oid == fp:
                result["excluded_max_iou"] = {
                    obj_id: max(ev.compute_box_iou(box, r["box"]) for r in trace if r["kind"] == "seen")
                    for obj_id, box in EXCLUDED.items()
                }
                result["eligible_gt_ids"] = [
                    t["object_id"] for t in gt["ground_truth_items"] if t["video_id"] == v["video_id"]
                    and ev.match_gt_to_tracks_robust(
                        [t], {11: data["results"]["tracks"][11]}, fps=24,
                        inference_times=data["results"]["inference_times"])]
            summaries[oid] = result
    check(len(cases) == 47 and len(traces) == 400 and len(summaries) == 5, "Unexpected sample")
    folder.mkdir(parents=True, exist_ok=False)
    with (folder / "trace.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(traces[0]))
        writer.writeheader()
        writer.writerows(traces)
    report = dict(baseline_sha256=ev.compute_file_sha256(BASE / "system_eval_results.json"),
                  matched_rows=len(cases), draft_checked=draft.exists(), cases=summaries)
    (folder / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Verified 47 rows, traced 5 cases in", folder)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python scripts/diagnose_gt_v1.py NEW_OUTPUT_DIRECTORY")
    main(Path(sys.argv[1]))

