"""Đối chiếu các tệp đo trước và sau, độc lập với mô hình."""
import csv
import json
from pathlib import Path
from statistics import median

import pytest

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "muc_16"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def test_same_sources_excluding_three_modified_modules():
    before = load(OLD / "preset/monitor.json")
    after = load(HERE / "clips/monitor.json")
    assert before["inputs"] == after["inputs"] and len(after["inputs"]) == 7
    assert set(before["sha256"]) == set(after["sha256"])
    assert {k for k, v in before["sha256"].items() if after["sha256"][k] != v} == {
        "src/tracking/tracker.py", "src/tracking/verifier.py", "src/tracking/motion_filter.py"}
    assert load(OLD / "clips/metrics.json") == load(HERE / "clips/metrics.json")
    assert rows(OLD / "clips/alerts.csv") == rows(HERE / "clips/alerts.csv")


@pytest.mark.parametrize("mode", ["default", "full11", "edge"])
def test_saved_evidence_and_sign_counts(mode):
    def group(path, stem):
        return [r for r in rows(path / "clips" / (stem + ".csv")) if r["mode"] == mode]
    signs = group(HERE, "signs")
    assert len(signs) == len(set(s["ref"] for s in signs)) == 29
    events = group(HERE, "alerts")
    assert len(events) == len(set(e["ref"] for e in events)) == (15 if mode == "full11" else 16)
    assert {e["ref"] for e in events} <= {s["ref"] for s in signs if s["group"] == "inside"}
    images = group(HERE, "evidence")
    assert len(images) == 3 * len(events)
    for e in events:
        files = [r for r in images if e["db_id"] == r["db_id"] and e["ref"] == r["ref"]]
        assert sorted(r["layer"] for r in files) == ["crops", "raw", "records"]
    def original_hashes(path):
        return {(r["ref"], r["layer"]): r["sha256"] for r in group(path, "evidence") if r["layer"] != "records"}
    assert original_hashes(HERE) == original_hashes(OLD)


def test_sync_and_unlocked_match():
    raw, sync = [load(HERE / name / "monitor.json") for name in ("clips", "preset")]
    assert len(raw["runs"]) == 21 and len(sync["runs"]) == 7
    assert raw["sha256"] == sync["sha256"] and raw["inputs"] == sync["inputs"]
    for k, record in sync["runs"].items():
        for field in ("steps", "frames", "trace_sha256", "deliveries", "crop"):
            assert record[field] == raw["runs"][k][field]
    assert load(HERE / "preset/check.json") == dict(changed_sources=[], equal_traces=7, alerts=16, images=48)


def test_night_recovery_and_controls():
    experiment = load(HERE / "night.json")
    for key, count in [("before", 3), ("time_only", 3), ("recovery", 10)]:
        run = experiment[key]
        points = run["points"]
        assert [p["frame"] for p in points] == list(range(1, 241, 12))
        assert [p["frame"] for p in points if p["alert"]] == [73]
        assert sum(not p["coast"] and p["state"] == "CONFIRMED" for p in points[6:]) == count
        assert run["confirmed"] == count and run["eligible"] == 14
        assert all(not p["alert"] for p in points if p["coast"])
        if key != "before":
            assert len(run["repeats"]) == 6
            assert all(t["scans"] == ([97, 145] if key == "recovery" else []) for t in run["repeats"])
            for field in ("wall_ms", "cpu_ms"):
                assert median(t[field] for t in run["repeats"]) == run["median_" + field]
    assert experiment["before"]["points"][9]["observed"] == 0
    assert experiment["time_only"]["points"][9]["observed"] == 3
    assert experiment["recovery"]["points"][9]["observed"] == 3.5
