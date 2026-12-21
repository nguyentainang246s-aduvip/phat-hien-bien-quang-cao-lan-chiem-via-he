"""Paired sign stress tests. Supply detector boxes, use real ByteTrack, stitching and verifier."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import torch
import yaml
from ultralytics.engine.results import Boxes

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tracking.session_bytetrack import start_session_tracker
from utils.config_loader import (build_checker_from_settings, build_tracker_from_settings,
                                 build_verifier_from_settings, load_settings)

ROI = [[[0, 0], [199, 0], [199, 99], [0, 99]]]
FRAME = np.full((100, 200, 3), 128, dtype=np.uint8)


def exercise(cfg, sequence):
    """Map each output back to its originating input detection via ByteTrack's index."""
    predictor = SimpleNamespace(args=SimpleNamespace(tracker=cfg["tracking"]["tracker_config"]),
                                dataset=SimpleNamespace(bs=1))
    start_session_tracker(predictor)
    byte = predictor.trackers[0]
    with patch("tracking.tracker.YOLO", return_value=SimpleNamespace(names={0: "sign"}, predictor=predictor)), redirect_stdout(StringIO()):
        tracker = build_tracker_from_settings(cfg, roi_polygons=ROI, effective_fps=8)
        verifier = build_verifier_from_settings(cfg, source_fps=8)
        checker = build_checker_from_settings(cfg)
    steps, alerts = [], []
    owners = defaultdict(set)
    counts = Counter()
    for step, entries in enumerate(sequence, 1):
        # Synthetic sign rectangles are 24 x 40 px. Only model inference is bypassed.
        detections = np.array([[x, 15, x+24, 55, score, 0] for _, x, score in entries],
                              dtype=np.float32).reshape(-1, 6)
        out = byte.update(Boxes(detections, FRAME.shape[:2]), FRAME)
        origin = {int(t[4]): entries[int(t[-1])][0] for t in out}
        if len(out):
            values = torch.tensor(out[:, :-1], dtype=torch.float32)
        else:
            # Mirrors Ultralytics when it returns detections without a track ID.
            values = torch.from_numpy(detections)
        boxes = Boxes(values, FRAME.shape[:2])
        tracker.model.track = lambda **kwargs: [SimpleNamespace(boxes=boxes)]
        observed = tracker.track(FRAME)
        verified = verifier.process_frame(observed, checker, ROI, current_timestamp=step / 8)
        seen = {}
        for item in verified:
            tid = item["track_id"]
            if tid < 1 or item.get("is_coasted"):
                continue
            source = origin[tracker.track_memory[tid]["raw_id"]]
            if source in seen:
                raise ValueError("Duplicate sign in a single step")
            seen[source] = tid
            owners[tid].add(source)
            counts[source] += 1
            if item["is_new_alert"]:
                alerts.append(dict(step=step, sign=source, track_id=tid))
        steps.append(dict(step=step, seen=seen))
    return dict(observations=dict(counts), id_reuse=sorted(i for i, signs in owners.items() if len(signs)>1),
                alerts=alerts, steps=steps)


def scenarios(cfg):
    # A is hidden for 8 steps, reappears weak for 8 and then becomes strong again.
    records = []
    for gap in (12, 14, 16, 18, 20, 24, 28):
        for kind in ("both", "weak_return", "replacement"):
            seq = []
            for i in range(1, 35 if kind == "replacement" else 65):
                a = ("A", 50, 0.90 if i % 2 else 0.75)
                b = ("B", 50 + gap, 0.75 if i % 2 else 0.90)
                if kind == "replacement":
                    entries = [a] if i <= 22 else [b]
                elif kind == "weak_return" and 13 <= i <= 20:
                    entries = [b]
                else:
                    if kind == "weak_return" and 21 <= i <= 28:
                        a = ("A", 50, 0.15)
                    entries = [a,b] if i % 2 else [b,a]
                seq.append(entries)
            result = exercise(cfg, seq)
            steps = result.pop("steps")
            result["id_count"] = {s:len({x["seen"][s] for x in steps if s in x["seen"]}) for s in ("A", "B")}
            if kind == "weak_return":
                initial = steps[0]["seen"].get("A")
                result["weak_recovered"] = sum("A" in x["seen"] and x["seen"]["A"] == initial for x in steps[20:28])
            records.append(dict(case=kind, offset=gap, **result))
    return records


def main(folder):
    summary = json.loads((folder / "summary.json").read_text("utf-8"))
    report = {}
    for name, params in summary["parameters"].items():
        cfg = load_settings()
        if name != "default":
            cfg["tracking"]["tracker_config"] = str(folder / f"{name}.yaml")
        source = Path(cfg["tracking"]["tracker_config"])
        if yaml.safe_load(source.read_bytes()) != params:
            raise ValueError(f"Parameters changed for {name}")
        cfg["tracking"].update(params)
        report[name] = scenarios(cfg)
    with (folder / "pairs.json").open("x", encoding="utf-8") as out:
        json.dump(report, out, indent=2)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
