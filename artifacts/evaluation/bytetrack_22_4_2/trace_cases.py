"""Replay diagnostic cases offline, outside the timing measurements."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch
import json
import sys
import yaml

sys.path.insert(0, str(Path("src").resolve()))
from evaluation import evaluate_videos as ev
from tracking.verifier import TemporalVerifier

folder = Path(sys.argv[1])
first = json.loads((folder / "round_1.json").read_text("utf-8"))
labels = json.loads(Path(ev.GROUND_TRUTH_FILE).read_text("utf-8"))["ground_truth_items"]
gt4 = next(i for i in labels if i["object_id"] == "V4_OBJ_4")
videos = {x["video_id"]:x for x in ev.reference()[0]}
original = TemporalVerifier.process_frame


def analyze(cfg, vid, expected):
    timeline = []

    def collect(self, *args, **kwargs):
        results = original(self, *args, **kwargs)
        for o in results:
            if o["track_id"] <= 0 or not ev.is_observation(o):
                continue
            tid = o["track_id"]
            rec = self.track_records[tid]
            scores = [s for _,s in rec["viol_confs"]]
            reason = o["suspect_reason"].split()
            timeline.append(dict(track=tid, frame=1+3*(self.current_frame_index-1),
                                 seconds=round(rec["observed_seconds"],5), valid=len(rec["valid_steps"]),
                                 reason=reason[0] if reason else o["temporal_status"],
                                 avg=round(sum(scores)/len(scores),5) if scores else None))
        return results

    with patch.object(TemporalVerifier, "process_frame", collect), redirect_stdout(StringIO()):
        data = ev.run_single_video_eval_named(Path(videos[vid]["video_path"]).name, cfg=cfg, crop_dir=None)
    rows = data["gt_eval"]["items"]
    if [{k:r[k] for k in expected[0]} for r in rows] != expected:
        raise ValueError(f"Diagnostic run differs for {vid}")
    if vid == "videotest4":
        matches = []
        for tid, track in data["results"]["tracks"].items():
            candidate = ev.match_gt_to_tracks_robust(
                [gt4], {tid:track}, fps=24, inference_times=data["results"]["inference_times"])
            if candidate:
                m = candidate[gt4["object_id"]]
                frames = [t["frame"] for t in timeline if t["track"]==tid]
                matches.append(dict(id=tid, observations=len(frames), first=min(frames), last=max(frames),
                                    status=track["final_status"], spatial=m["spatial_iou"],
                                    temporal=m["temporal_iou"], affinity=m["match_score"],
                                    selected=any(r["object_id"]=="V4_OBJ_4" and r["matched_track_id"]==tid for r in rows)))
        return {"V4_OBJ_4":matches}
    out = {}
    for r in rows:
        if r["eval_result"] != "FN":
            continue
        obs = [t for t in timeline if t["track"] == r["matched_track_id"]]
        if not obs:
            raise ValueError("No observations for " + r["object_id"])
        confirm = [t["avg"] for t in obs if t["reason"]=="CONF"]
        out[r["object_id"]] = dict(observations=len(obs), peak_seconds=max(t["seconds"] for t in obs),
                                   max_gap_s=max((b["frame"]-a["frame"])/24 for a,b in zip(obs,obs[1:])),
                                   reasons=dict(Counter(t["reason"] for t in obs)),
                                   peak_at_conf_gate=max(confirm,default=None))
    return out


report = {}
for name in ("default","match85","high12_no_fuse","match90","no_fuse"):
    cfg = ev.load_settings()
    if name != "default":
        path = folder / f"{name}.yaml"
        cfg["tracking"].update(yaml.safe_load(path.read_bytes()),tracker_config=path.as_posix())
    report[name] = {}
    vids = ["videotest4"] if name in ("match90","no_fuse") else ["video_test","video_test3","videotest4","videotest6"]
    for vid in vids:
        expected = [x for x in first[name]["metrics"]["rows"] if x["video_id"]==vid]
        report[name].update(analyze(cfg,vid,expected))
    print(name,report[name],flush=True)
with (folder/"diagnostics.json").open("x",encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)
