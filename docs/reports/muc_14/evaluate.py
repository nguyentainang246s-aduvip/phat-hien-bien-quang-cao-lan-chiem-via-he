"""Chấm theo từng vị trí đã rà, nối cảnh báo với SQLite và ảnh thật do monitor ghi."""
import argparse
from collections import Counter
from contextlib import closing
import csv
import hashlib
import json
from pathlib import Path

from monitor import LAST, csv_file, cv2, digest, inputs, read_json, save, sources
import measure
from database.db import ViolationDatabase


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def counts(signs, events):
    groups = {t["ref"]: t["group"] for t in signs}
    assert len(groups) == len(signs)
    assert set(groups.values()) <= {"inside", "outside", "moving", "review"}
    expected = {k for k, g in groups.items() if g == "inside"}
    hits = Counter(e["ref"] for e in events)
    return dict(tp=len(expected.intersection(hits)), missed=sorted(expected.difference(hits)),
                fp=sum(n for k, n in hits.items() if groups.get(k) in {"outside", "moving"}),
                repeats=sum(n-1 for k, n in hits.items() if k in expected),
                review=sum(n for k, n in hits.items() if groups.get(k) == "review"),
                unmatched=sum(n for k, n in hits.items() if k not in groups))


def image_hash(image):
    ok, buf = cv2.imencode(".jpg", image)
    assert ok
    return hashlib.sha256(buf).hexdigest()


def check_evidence(out, mode, cases, events):
    folder = out / mode
    db_path = folder / "events.db"
    assert db_path.is_file()
    db = ViolationDatabase(str(db_path))
    with closing(db.get_connection()) as conn:
        assert [r[0] for r in conn.execute("PRAGMA integrity_check")] == ["ok"]
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        records = [dict(r) for r in conn.execute("SELECT * FROM violations")]
    assert len(records) == len(events)
    files, used = [], set()
    for case in cases:
        relevant = [e for e in events if int(e["scene"]) == case["scene"]]
        if not relevant:
            continue
        cap = cv2.VideoCapture(case["video"])
        try:
            i = 0
            for e in sorted(relevant, key=lambda x: x["frame"]):
                while i < e["frame"]:
                    ok, image = cap.read()
                    assert ok
                    i += 1
                match = [r for r in records if r["camera_id"] == case["camera"] and r["track_id"] == e["track"]
                         and [r["bbox_"+k] for k in ("x1","y1","x2","y2")] == e["bbox"]]
                assert len(match) == 1, e
                r, = match
                records.remove(r)
                assert r["status"] == "pending" and r["confidence"] == round(e["confidence"], 2)
                assert r["overlap_pct"] == e["roi_pct"]
                verify = db.verify_evidence_integrity(r["id"])
                assert verify["valid"] and verify["reason"] == "VERIFIED_INTACT"
                e["db_id"] = r["id"]
                h, w = image.shape[:2]
                x1, y1, x2, y2 = e["bbox"]
                crop = image[max(0,y1):min(h,y2), max(0,x1):min(w,x2)]
                for layer, key, expected, size in (
                    ("raw","raw",image_hash(image),image.shape),
                    ("crops","crop",image_hash(crop),crop.shape),
                    ("records","full",r["evidence_sha256"],image.shape),
                ):
                    path = Path(r[key+"_image_path"]).resolve()
                    assert path.is_relative_to(folder/"evidence"/layer/case["camera"]) and path not in used
                    used.add(path)
                    assert digest(path) == expected and cv2.imread(str(path)).shape == size, path
                    files.append(dict(mode=mode,ref=e["ref"],db_id=r["id"],frame=i,layer=layer,
                                      path=path.relative_to(out).as_posix(),sha256=expected,
                                      check="db_sha256" if key=="full" else "source_jpeg"))
        finally:
            cap.release()
    assert not records and used == {p.resolve() for p in (folder/"evidence").rglob("*") if p.is_file()}
    return files


def compare(signs, events):
    old = {(r["ref"],r["mode"]):r for r in rows(LAST/"doi_chieu.csv")}
    changes = []
    for item in signs:
        key = item["ref"], item["mode"]
        prior = old.pop(key)
        for field in ("raw","byte","live","switches","max_sec","alerts"):
            before = json.loads(prior[field+"_after"])
            if item[field] != before:
                changes.append([*key, field, before, item[field]])
    assert not old
    original = rows(LAST/"canh_bao.csv")
    columns = list(original[0])
    fmt = lambda r: tuple(str(r[k]) for k in columns)
    saved, current = Counter(map(fmt,original)), Counter(map(fmt,events))
    return dict(target_changes=changes, alerts_identical=sum((saved & current).values()),
                prior_only=list((saved-current).elements()), new_only=list((current-saved).elements()))


def evaluate(out):
    info = read_json(out/"monitor.json")
    cases = inputs()
    assert cases == info["inputs"] and info["sha256"] == sources()
    assert len(info["runs"]) == 14
    signs, alerts, other, files, metrics = [], [], [], [], {}
    for mode in "AB":
        events, table, timings = [], [], []
        for case in cases:
            scene = f"{case['scene']:02}"
            key = f"{scene}_{mode}"
            run = info["runs"][key]
            path = out/"traces"/(key+".json")
            assert digest(path) == run["trace_sha256"]
            trace = read_json(path)
            assert len(trace) == run["steps"] and run["frames"] == case["frames"]
            items = list(measure.targets(scene))
            for t in items:
                t.pop("original", None)  # So với 13.6 vì cách nối ID đã đổi sau 13.4.
                if t["group"] in ("inside","outside") and "box" in t:
                    result = measure.CHECKER.check_multi(t["box"], case["polygons"])
                    assert result["is_violation"] == (t["group"] == "inside"), t
            found, leftovers = measure.measure(scene,mode,trace,items)
            for event, delivery in zip(found,run["deliveries"],strict=True):
                assert delivery == dict(f=event["frame"],track=event["track"],delivered=True,saved=1,duplicate=0)
            per_sign = [dict(scene=scene,ref=t["key"],name=t["name"],group=t["group"],mode=mode,**t[mode])
                        for t in items]
            table.extend(per_sign)
            events.extend(found)
            other.extend(leftovers)
            timings.append(dict(scene=scene,**{k:v for k,v in run.items() if k!="deliveries"},
                                alerts=len(found),**counts(per_sign,found)))
        files.extend(check_evidence(out,mode,cases,events))
        signs.extend(table)
        alerts.extend(events)
        sums = {k:sum(r[k] for r in timings) for k in ("frames","steps","loop_s","total_s","at960","clahe")}
        metrics[mode] = dict(**counts(table,events), **sums, per_clip=timings, alerts=len(events),
                             groups=Counter(t["group"] for t in table),
                             fps=sums["frames"]/sums["loop_s"], ai_steps_s=sums["steps"]/sums["loop_s"],
                             fps_with_init=sums["frames"]/sums["total_s"],
                             iou50=sum(e["iou"] >= 0.50 for e in events),
                             live_refs=sum(t["live"]>0 for t in table),
                             live_steps=sum(t["live"] for t in table),
                             switches=sum(t["switches"] for t in table),
                             no_anchor_steps=sum(t["steps"] for t in other if t["mode"]==mode))
    comparison = compare(signs,alerts)
    for name, data in (("signs",signs),("alerts",alerts),("evidence",files)):
        csv_file(out/(name+".csv"), data)
    result = dict(source_type=info["source_type"], duration_s=sum(c["frames"]/c["fps"] for c in cases),
                  versions={k:info[k] for k in ("python","packages","opencv")},
                  sha256=info["sha256"], modes=metrics, compare_13_6=comparison,
                  unmatched_tracks=other, files=len(files), sqlite_integrity="ok", journal_mode="wal")
    save(out/"summary.json",result)
    print("Evidence", len(files), "13.6", str(comparison)[:500])
    for mode, data in metrics.items():
        print(mode, {k:v for k,v in data.items() if k!="per_clip"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    evaluate(parser.parse_args().out.resolve())
