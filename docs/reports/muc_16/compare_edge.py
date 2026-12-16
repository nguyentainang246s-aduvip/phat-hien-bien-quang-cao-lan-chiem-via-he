"""Đối chiếu các báo cáo đã lưu bằng thư viện chuẩn Python 3.11+."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from math import isclose
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "muc_15"
MODES = ("default", "full11", "edge")


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gates(long, clips):
    base, edge = long["default"], long["edge"]
    return dict(
        same_default=clips["same_default_alerts"],
        all_targets=clips["edge"]["tp"] == 16 and not clips["edge"]["missed"],
        no_other_events=not any(clips["edge"][k] for k in ("repeats", "fp", "review", "unmatched")),
        small_signs=clips["edge"]["confirmed"] * clips["default"]["eligible"] >=
                    clips["default"]["confirmed"] * clips["edge"]["eligible"] > 0,
        four_unique=edge["audit"]["expected_once"] and edge["new"] == 4 and
                    edge["duplicate"] == edge["failed"] == 0,
        red_sign=edge["signs"]["7"]["cycles_confirmed"] == 60 and
                 edge["signs"]["7"]["confirmed"] == edge["steps"] - 6,
        cpu_lower=edge["cpu_pct"] < base["cpu_pct"],
        source_fps=edge["fps"] >= base["fps"],
    )


def compare(out, base=BASE):
    folders = dict(default=base / "skip2", full11=base / "skip11", edge=out / "skip11")
    long = {}
    original = load(base / "skip2/run.json")
    for name, path in folders.items():
        run = load(path / "run.json")
        assert run["source_sha"] == original["source_sha"] == load(base / "input.json")["sha256"]
        assert run["logical_cpus"] == original["logical_cpus"]
        assert all(v == run["sha256"][k] for k, v in original["sha256"].items() if k != "main.py")
        assert digest(path / "samples.csv") == run["samples_sha256"]
        assert digest(path / "events.jsonl") == run["events_sha256"]
        p = long[name] = load(path / "summary.json")
        data = rows(path / "samples.csv")
        assert [int(r["frames"]) for r in data] == list(range(240, 14401, 240))
        assert run["skip"] == p["skip"] == (2 if name == "default" else 11)
        assert bool(run.get("crop_box")) == (name == "edge")
        assert ("--roi-crop" if name == "edge" else "--no-roi-crop") in run["args"]
        assert "--sync-fps" in run["args"] and "--onnx" in run["args"]
        def total(key):
            return sum(float(r[key]) for r in data)
        wall = total("interval_s")
        assert isclose(p["fps"], 14400 / wall) and isclose(p["ai_hz"], total("steps") / wall)
        assert isclose(p["cpu_pct"], 100 * total("cpu_s") / wall / run["logical_cpus"])
        assert p["rss"]["sample_max"] == max(float(r["rss_mib"]) for r in data)
        assert all(total(key) == p[key] for key in ("new", "failed", "duplicate", "steps"))
        assert p["steps"] == 14400 // (p["skip"] + 1)
        for i in "4567":
            assert p["signs"][i] == dict(live=total("live_" + i), confirmed=total("confirmed_" + i),
                cycles_confirmed=sum(int(r["confirmed_" + i]) > 0 for r in data))
        events = p["audit"]["events"]
        refs = Counter(e["ref"] for e in events if e["new"])
        assert p["audit"]["expected_once"] == (refs == Counter("01." + i for i in "4567"))
        assert p["audit"]["images"] == 3 * p["new"] == 3 * sum(refs.values())
    folder = out / "clips"
    index = load(folder / "monitor.json")
    metrics = load(folder / "metrics.json")
    assert index["source_type"] == "AI_GENERATED" and len(index["runs"]) == 21
    tables = {key: rows(folder / (key + ".csv")) for key in ("signs", "alerts", "evidence", "clips")}
    for name in MODES:
        signs, events, files, clips = [[r for r in tab if r["mode"] == name] for tab in tables.values()]
        assert len(signs) == len(set(r["ref"] for r in signs)) == 29
        assert [r["scene"] for r in clips] == [f"{i:02d}" for i in range(1, 8)]
        assert sum(int(c["frames"]) for c in clips) == 1632
        assert sum(int(c["steps"]) for c in clips) == (544 if name == "default" else 136)
        assert len(files) == len(set(r["path"] for r in files)) == 3 * len(events)
        m = metrics[name]
        assert len(events) == m["alerts"] == len(set(e["db_id"] for e in events))
        for event in events:
            assert sorted(r["layer"] for r in files if r["db_id"] == event["db_id"]
                          and r["ref"] == event["ref"]) == ["crops", "raw", "records"]
        assert m["groups"] == Counter(t["group"] for t in signs)
        for key in ("tp", "fp", "unmatched", "review", "repeats", "alerts"):
            assert sum(int(c[key]) for c in clips) == m[key]
        hits = Counter(e["ref"] for e in events)
        expected = {t["ref"] for t in signs if t["group"] == "inside"}
        assert sorted(expected - hits.keys()) == m["missed"]
        assert len(expected & hits.keys()) == m["tp"]
        small = [t for t in signs if t["small"] == "True"]
        assert [t["ref"] for t in small] == m["small"] == ["01.6", "01.7", "03.4"]
        for k in ("confirmed", "eligible", "drops", "absent"):
            assert sum(int(t[k]) for t in small) == m[k]
        assert all(int(t["confirmed"]) + int(t["absent"]) <= int(t["eligible"]) for t in signs)
    checks = gates(long, metrics)
    a, b, e = [long[name] for name in MODES]
    return dict(checks=checks, eligible=all(checks.values()),
                same_sources=load(out / "skip11/run.json")["sha256"] == original["sha256"],
                cpu_points_vs_default=e["cpu_pct"] - a["cpu_pct"],
                cpu_points_vs_full11=e["cpu_pct"] - b["cpu_pct"],
                rss_mib_vs_default=e["rss"]["sample_max"] - a["rss"]["sample_max"],
                rss_mib_vs_full11=e["rss"]["sample_max"] - b["rss"]["sample_max"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE)
    parser.add_argument("--base", type=Path, default=BASE)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Không chạy với -O")
    decision = compare(args.out, args.base)
    print(decision)
    (args.out / "decision.json").write_text(json.dumps(decision, indent=2) + "\n", encoding="utf8")
