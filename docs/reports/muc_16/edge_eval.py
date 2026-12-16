"""Đo ba cấu hình monitor trên cùng bảy clip AI, với DB riêng từng cấu hình."""
import argparse
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "muc_14"))
from monitor import ROOT, csv_file, cv2, digest, inputs, read_json, run, save, sources, utils
from evaluate import check_evidence, counts, measure, rows

MODES = {"default": ("A", 2), "full11": ("A", 11), "edge": ("B", 11)}


def observe(out, preset=False):
    cases, hashes = inputs(), sources()
    cfg = utils.load_settings()
    assert cfg["performance"]["frame_skip"] == 2 and cfg["performance"]["pi4_frame_skip"] == 11
    assert not cfg["enhancements"]["roi_crop"]["enabled"] and cfg["temporal"]["confirm_seconds"] == 3
    cv2.setNumThreads(1)
    modes = {"edge": MODES["edge"]} if preset else MODES
    out.mkdir(parents=True, exist_ok=False)
    info = dict(source_type="AI_GENERATED", inputs=cases, sha256=hashes, preset=preset, runs={})
    for name, (mode, skip) in modes.items():
        folder = out / name
        (folder / mode).mkdir(parents=True)
        (folder / "traces").mkdir()
        for case in cases:
            key = f"{case['scene']:02d}_{mode}"
            result = run(case, mode, folder, skip=skip, monitor_args=["--edge-roi"] if preset else None)
            info["runs"][name + "/" + key] = result
            save(out / "monitor.json", info)
            print("RESULT", name, key, result["steps"], len(result["deliveries"]), flush=True)
    assert inputs() == cases and sources() == hashes


def persistence(states):
    """Cửa sổ từ 3 giây gồm cả lúc rớt bám. None là vắng hoặc chỉ có hộp dự đoán."""
    confirmed = [state == "CONFIRMED" for state in states]
    return dict(eligible=len(states), confirmed=sum(confirmed), absent=states.count(None),
                drops=sum(a and not b for a, b in zip(confirmed, confirmed[1:])))


def states_by_ref(trace, items):
    history = {t["key"]: [] for t in items}
    for frame in trace:
        boxes = {t["key"]: b for t in items if (b := measure.position(t, frame["f"])) is not None}
        best = {}
        for track in frame["tracks"]:
            if track["coast"] or track["id"] <= 0:
                continue
            key, score = measure.allocate(track["b"], boxes)
            if key and (key not in best or score > best[key][0]):
                best[key] = score, track["state"]
        for key in boxes:
            history[key].append((frame["t"], best[key][1] if key in best else None))
    return history


def score_clip(case, name, trace, result):
    scene = f"{case['scene']:02d}"
    items = list(measure.targets(scene))
    for t in items:
        t.pop("original", None)
        if t["group"] in ("inside", "outside"):
            actual = measure.CHECKER.check_multi(t["box"], case["polygons"])
            assert actual["is_violation"] == (t["group"] == "inside")
    found, _ = measure.measure(scene, name, trace, items)
    for event, delivery in zip(found, result["deliveries"], strict=True):
        assert delivery == dict(f=event["frame"], track=event["track"], delivered=True, saved=1, duplicate=0)
    states = states_by_ref(trace, items)
    signs = []
    for t in items:
        key, row = t["key"], t[name]
        series = states[key]
        assert len(series) == row["steps"] and sum(s is not None for _, s in series) == row["live"]
        short = None
        if "box" in t:
            x, y, u, v = t["box"]
            short = min(u-x, v-y)
        signs.append(dict(scene=scene, ref=key, name=t["name"], group=t["group"], mode=name,
                          short_px=short, small=t["group"] == "inside" and short < 32,
                          steps=row["steps"], raw=row["raw"], live=row["live"], coast=row["coast"],
                          switches=row["switches"], alerts=row["alerts"],
                          first_s=next((e["time"] for e in found if e["ref"] == key), None),
                          **persistence([s for ts, s in series if ts >= 3])))
    return signs, found


def evaluate(out):
    info = read_json(out / "monitor.json")
    cases = inputs()
    assert cases == info["inputs"] and sources() == info["sha256"]
    assert len(info["runs"]) == len(cases) * len(MODES) and not info["preset"]
    signs, alerts, files, clips = [], [], [], []
    metrics = {}
    for name, (mode, skip) in MODES.items():
        folder = out / name
        table, events = [], []
        for case in cases:
            key = f"{case['scene']:02d}_{mode}"
            result = info["runs"][name + "/" + key]
            path = folder / "traces" / (key + ".json")
            assert digest(path) == result["trace_sha256"]
            trace = read_json(path)
            assert len(trace) == result["steps"] and case["frames"] == result["frames"]
            assert [f["f"] for f in trace] == list(range(1, case["frames"]+1, skip+1))
            entries, found = score_clip(case, name, trace, result)
            table.extend(entries)
            events.extend(found)
            clips.append(dict(scene=key[:2], mode=name, skip=skip, crop=result["crop"],
                              frames=result["frames"], steps=result["steps"], alerts=len(found),
                              expected=sum(t["group"] == "inside" for t in entries), **counts(entries, found)))
        evidence = check_evidence(folder, mode, cases, events)
        for f in evidence:
            f.update(mode=name, path=name + "/" + f["path"])
        files.extend(evidence)
        signs.extend(table)
        alerts.extend(events)
        groups = Counter(t["group"] for t in table)
        assert groups == dict(inside=16, outside=7, moving=1, review=5)
        small = [t for t in table if t["small"]]
        metrics[name] = dict(groups=groups, alerts=len(events), images=len(evidence),
                             small=[t["ref"] for t in small], **counts(table, events),
                             **{k: sum(t[k] for t in small) for k in ("confirmed", "eligible", "absent", "drops")})
    prior = [r for r in rows(HERE.parent / "muc_14/alerts.csv") if r["mode"] == "A"]
    current = [e for e in alerts if e["mode"] == "default"]
    def signature(e):
        return e["ref"], int(e["frame"]), str(e["bbox"]), int(e["track"])
    metrics["same_default_alerts"] = Counter(map(signature, prior)) == Counter(map(signature, current))
    for stem, data in [("signs", signs), ("alerts", alerts), ("evidence", files), ("clips", clips)]:
        csv_file(out / (stem + ".csv"), data)
    save(out / "metrics.json", metrics)
    print(metrics)


def compare_preset(root):
    expected = read_json(root / "clips/monitor.json")
    actual = read_json(root / "preset/monitor.json")
    assert expected["inputs"] == actual["inputs"] == inputs()
    assert actual["preset"] and len(actual["runs"]) == 7
    changes = sorted(k for k, v in expected["sha256"].items() if actual["sha256"][k] != v)
    assert set(changes) <= {"main.py"}
    events = []
    for case in actual["inputs"]:
        key = f"{case['scene']:02d}_B"
        before, after = [data["runs"]["edge/" + key] for data in (expected, actual)]
        path = root / "preset/edge/traces" / (key + ".json")
        assert digest(path) == before["trace_sha256"] == after["trace_sha256"]
        assert after["deliveries"] == before["deliveries"]
        events.extend(score_clip(case, "edge", read_json(path), after)[1])
    evidence = check_evidence(root / "preset/edge", "B", actual["inputs"], events)
    save(root / "preset/check.json", dict(changed_sources=changes, equal_traces=7,
                                          alerts=len(events), images=len(evidence)))
    print("Khớp 7 chuỗi quan sát, số ảnh kiểm tra", len(evidence))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--score-only", action="store_true")
    choice.add_argument("--preset", action="store_true")
    args = parser.parse_args()
    if not __debug__ or Path.cwd().resolve() != ROOT:
        parser.error("Chạy Python từ gốc dự án và bỏ tùy chọn -O")
    root = args.out.resolve()
    if args.preset:
        observe(root / "preset", preset=True)
        compare_preset(root)
    else:
        if not args.score_only:
            observe(root / "clips")
        evaluate(root / "clips")
