"""Replay the misses across profiles outside the timed scale comparison."""
import argparse
from collections import Counter, defaultdict
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
from unittest.mock import patch

from compare_scale import profiles, load_settings, reference, sha256
from evaluation.evaluate_videos import run_single_video_eval_named
from tracking.verifier import TemporalVerifier


def trace(cfg, path, expected, targets):
    steps = defaultdict(list)
    process = TemporalVerifier.process_frame

    def inspect(self, *args, **kwargs):
        results = process(self, *args, **kwargs)
        for obj in results:
            tid = obj["track_id"]
            if tid <= 0 or obj.get("is_coasted"):
                continue
            rec = self.track_records[tid]
            scores = [v for _, v in rec["viol_confs"]]
            reason = obj["suspect_reason"]
            if obj["temporal_status"] == "CONFIRMED":
                gate = "confirmed"
            elif not obj["spatial_res"]["is_violation"]:
                gate = "outside"
            elif obj["is_moving"]:
                gate = "moving"
            elif reason.startswith("CONF "):
                gate = "confidence"
            elif reason == "THIEU QUAN SAT":
                gate = "density"
            elif reason.startswith("CHO TINH"):
                gate = "stationary"
            else:
                gate = "time"
            steps[tid].append((rec["observed_seconds"], gate, sum(scores)/len(scores) if scores else 0))
        return results

    with patch.object(TemporalVerifier, "process_frame", inspect), redirect_stdout(io.StringIO()):
        data = run_single_video_eval_named(Path(path).name, cfg=cfg)
    rows = data["gt_eval"]["items"]
    if [{k: r[k] for k in expected[0]} for r in rows] != expected:
        raise ValueError(f"Đối chiếu khác lượt đo tại {path}")
    output = {}
    for r in rows:
        if r["object_id"] not in targets:
            continue
        seq = steps[r["matched_track_id"]]
        if len(seq) != r["total_detections"]:
            raise ValueError("Số mẫu thật không khớp")
        gate_scores = [conf for _, gate, conf in seq if gate in ("confidence", "confirmed")]
        output[r["object_id"]] = dict(track=r["matched_track_id"], observed=len(seq),
                                      max_seconds=round(max((t for t, _, _ in seq), default=0), 5),
                                      gates=dict(Counter(gate for _, gate, _ in seq)),
                                      max_avg_at_gate=round(max(gate_scores), 5) if gate_scores else None,
                                      outcome=r["eval_result"])
    return output


def main(folder):
    report = json.loads((folder/"summary.json").read_text("utf-8"))
    from compare_contact import replay_inputs
    if any(sha256(f) != h for f, h in replay_inputs(report["sha256"]).items()):
        raise ValueError("Đầu vào không còn khớp phép đo")
    baseline = json.loads((folder/"round_1.json").read_text("utf-8"))
    targets = {r["object_id"] for run in baseline.values() for r in run["metrics"]["rows"]
               if r["eval_result"] == "FN"}
    videos = reference()[0]
    output = {}
    for name, cfg in profiles(load_settings()).items():
        output[name] = {}
        for video in videos:
            expected = [r for r in baseline[name]["metrics"]["rows"] if r["video_id"] == video["video_id"]]
            if any(r["object_id"] in targets for r in expected):
                output[name].update(trace(cfg, video["video_path"], expected, targets))
        print(name, output[name], flush=True)
    with (folder/"diagnostics.json").open("x", encoding="utf-8") as out:
        json.dump(output, out, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    main(parser.parse_args().folder)
