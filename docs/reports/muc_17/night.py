"""Tách tác động của bản vá thời gian và quét phục hồi trên video AI 05."""
import argparse
from pathlib import Path
from statistics import median
import sys
from time import perf_counter, process_time
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "muc_16"
sys.path.insert(0, str(PREVIOUS))
from edge_eval import cv2, inputs, read_json, save, utils
from probe_05 import replay
from run_ab import Observations, run_clip, with_overrides


def point_stats(points):
    eligible = [p for p in points if p["frame"] >= 73]
    confirmed = [not p["coast"] and p["state"] == "CONFIRMED" for p in eligible]
    longest = streak = 0
    for ok in confirmed:
        streak = 0 if ok else streak + 1
        longest = max(longest, streak)
    return dict(live=sum(not p["coast"] for p in points), confirmed=sum(confirmed), eligible=len(eligible),
                drops=sum(a and not b for a, b in zip(confirmed, confirmed[1:])),
                longest_without_confirmation=longest, alerts=[p["frame"] for p in points if p["alert"]])


def trial(case, cfg, tracker, observer, enabled):
    tracker.enable_multiscale_confirm = enabled
    original_track = tracker.track
    elapsed, cpu = [], []

    def timed(frame):
        start, proc = perf_counter(), process_time()
        result = original_track(frame)
        cpu.append((process_time() - proc) * 1000)
        elapsed.append((perf_counter() - start) * 1000)
        return result

    with patch.object(tracker, "track", timed):
        frames, events, _ = run_clip(case, cfg, tracker, observer)
    assert len(frames) == len(elapsed) == 20
    assert all(f["clahe"] and f["crop"] for f in frames)
    scanned = [f["f"] for f in frames if f["size"] == 960]
    assert scanned == ([97, 145] if enabled else [])
    points = replay(case, frames, 0)
    shifted = replay(case, frames, 1)
    def signature(seq):
        return [{k: v for k, v in p.items() if k != "ts"} for p in seq]
    assert signature(points) == signature(shifted)
    assert [e["frame"] for e in events] == [73]
    return points, dict(scans=scanned, wall_ms=sum(elapsed), cpu_ms=sum(cpu), max_track_ms=max(elapsed))


def main(out):
    cv2.setNumThreads(1)
    case = inputs()[4]
    cfg = with_overrides(utils.load_settings(), skip_frames=11, roi_crop=True)
    tracker = utils.build_tracker_from_settings(cfg, roi_polygons=case["polygons"])
    observer = Observations(tracker.model)
    previous = read_json(PREVIOUS / "clips/probe_05.json")["monitor"]["points"]
    final = replay(case, read_json(out / "clips/edge/traces/05_B.json"), 0)
    results = dict(before=dict(points=previous, **point_stats(previous)))
    for enabled in (False, True):
        label = "recovery" if enabled else "time_only"
        points, _ = trial(case, cfg, tracker, observer, enabled)
        baseline = final if enabled else previous
        for a, b in zip(points, baseline, strict=True):
            fields = a.keys() if enabled else ("frame", "raw_conf", "byte", "coast", "track")
            assert all(a[k] == b[k] for k in fields), (label, a, b)
        results[label] = dict(points=points, **point_stats(points), repeats=[])
    for i in range(6):
        for enabled in ((False, True) if i % 2 == 0 else (True, False)):
            label = "recovery" if enabled else "time_only"
            points, sample = trial(case, cfg, tracker, observer, enabled)
            assert points == results[label]["points"]
            results[label]["repeats"].append(sample)
            print(label, i+1, round(sample["wall_ms"], 1), flush=True)
    for key in ("time_only", "recovery"):
        result = results[key]
        for field in ("wall_ms", "cpu_ms"):
            result["median_" + field] = median(t[field] for t in result["repeats"])
        print(key, result["confirmed"], result["median_wall_ms"], result["median_cpu_ms"])
    save(out / "night.json", results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    if not __debug__:
        parser.error("Chạy Python không kèm -O")
    main(parser.parse_args().out.resolve())
