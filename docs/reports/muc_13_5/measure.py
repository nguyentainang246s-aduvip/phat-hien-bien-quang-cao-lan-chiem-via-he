"""Đối chiếu từng vật thể, dùng kết quả do run_ab.py tạo."""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from run_ab import OUT, PREVIOUS, digest, read, save
from evaluation.scoring import compute_box_iou
from utils.config_loader import build_checker_from_settings, build_verifier_from_settings, load_settings

CFG = load_settings()
CHECKER = build_checker_from_settings(CFG)
REFS = json.loads(read(OUT / "references.json"))
ANCHORS = json.loads(read(PREVIOUS / "anchors.json"))
OLD = json.loads(read(PREVIOUS / "ket_qua.json"))
LIMIT = 0.30


def targets(scene):
    main = REFS["static"][scene]
    assert len(main) == len(ANCHORS[scene])
    for i, ((category, name, note), (old_name, box)) in enumerate(zip(main, ANCHORS[scene]), start=1):
        yield dict(key=f"{scene}.{i}", group=category, name=name, note=note, box=box, original=old_name)
    if scene == REFS["moving"]["scene"]:
        m = REFS["moving"]
        yield dict(key=scene+".M", group="moving", name=m["name"], note=m["note"], path=m["frames_xyxy"])
    for i, (_, category, name, box, note) in enumerate([e for e in REFS["extra"] if e[0] == scene], start=1):
        yield dict(key=f"{scene}.X{i}", group=category, name=name, note=note, box=box)


def position(target, frame):
    if "box" in target:
        return target["box"]
    path = np.array(target["path"])
    if frame < path[0,0] or frame > path[-1,0]:
        return None
    return [round(float(np.interp(frame, path[:,0], column))) for column in path[:,1:].T]


def allocate(box, boxes):
    # Một dự đoán được gán tối đa một vị trí, ưu tiên vị trí có IoU cao nhất.
    score, key = max((compute_box_iou(box, ref), name) for name, ref in boxes.items())
    return (key if score >= LIMIT else None), score


def summarize(samples):
    active = [sample["live"] for sample in samples if sample["live"]]
    ids = [x["id"] for x in active]
    return dict(
        steps=len(samples),
        raw=sum(bool(s["raw"]) for s in samples),
        raw_multi=sum(s["raw"] > 1 for s in samples),
        byte=sum(bool(s["byte"]) for s in samples),
        byte_multi=sum(s["byte"] > 1 for s in samples),
        byte_below_045=sum(s["byte"] and s["byte_max"] < 0.45 for s in samples),
        live=len(active),
        live50=sum(s["live_iou"] >= 0.50 for s in samples),
        coast=sum(s["held"] and not s["live"] for s in samples),
        ids=dict(Counter(ids)),
        switches=sum(a != b for a,b in zip(ids, ids[1:])),
        first=next((s["f"] for s in samples if s["live"]), None),
        last=next((s["f"] for s in reversed(samples) if s["live"]), None),
        moving=sum(t["moving"] for t in active),
        spatial=sum(t["spatial"] for t in active),
        max_overlap=round(100*max((t["ratio"] for t in active),default=0),1) if active else None,
        max_sec=max((t["sec"] for t in active), default=0),
        alerts=[s["f"] for s in samples if s["alert"]],
        outside_crop=sum(s["excluded"] for s in samples),
    )


def measure(scene, mode, frames, items):
    history = defaultdict(list)
    events, other = [], defaultdict(list)
    for f in frames:
        boxes = {t["key"]: position(t, f["f"]) for t in items}
        boxes = {key: box for key, box in boxes.items() if box is not None}
        step = {}
        for key, box in boxes.items():
            excluded = f["crop"] is not None and not compute_box_iou(box, f["crop"])
            step[key] = dict(f=f["f"],raw=0,byte=0,byte_max=0,live=None,live_iou=0,
                             held=False,alert=False,excluded=excluded)
        for layer in ("raw", "byte"):
            for det in f[layer]:
                key, score = allocate(det[:4], boxes)
                if key:
                    step[key][layer] += 1
                    if layer == "byte":
                        step[key]["byte_max"] = max(step[key]["byte_max"], det[5])
        for track in f["tracks"]:
            key, score = allocate(track["b"], boxes)
            if track["alert"]:
                events.append(dict(scene=scene,mode=mode,ref=key or "UNMATCHED",frame=f["f"],time=f["t"],
                                   track=track["id"],bbox=track["b"],iou=round(score,4),observed=track["sec"],
                                   roi_pct=round(track["ratio"]*100,1),confidence=track["c"]))
            if not key:
                if not track["coast"] and track["id"]>0:
                    other[track["id"]].append((f["f"], track["b"], track["alert"]))
                continue
            s = step[key]
            s["alert"] |= track["alert"]
            if track["coast"]:
                s["held"] = True
            elif track["id"] > 0 and score > s["live_iou"]:
                s.update(live=track, live_iou=score)
        for key, point in step.items():
            history[key].append(point)
    for item in items:
        key = item["key"]
        row = summarize(history[key])
        item[mode] = row
        if "original" in item:
            old = OLD["runs"][scene+"_"+mode]["anchors"][item["original"]]
            assert old == {"live":row["live"], "switches":row["switches"]}, (key, old, row)
    leftovers = [dict(scene=scene,mode=mode,track=tid,steps=len(seq),first=seq[0][0],
                      last=seq[-1][0],first_box=seq[0][1],alerts=sum(x[2] for x in seq))
                 for tid,seq in other.items()]
    return events, leftovers


def replay(case, frames, target, change=None):
    """Thử giả thuyết trong RAM. Theo dõi cả các sự kiện khác để so với bản gốc."""
    verifier = build_verifier_from_settings(CFG, source_fps=case["fps"] / (CFG["performance"]["frame_skip"]+1))
    polygons = json.loads(read(Path(case["roi"])))["polygons"]
    events = []
    edits = 0
    for frame in frames:
        detected = []
        for obj in frame["tracks"]:
            track = dict(box=obj["b"].copy(),track_id=obj["id"],conf=obj["c"],is_coasted=obj["coast"])
            if compute_box_iou(obj["b"], target) >= LIMIT:
                if change == "foot":
                    track["box"][3] = 343
                    edits += 1
                elif change == "id" and track["track_id"] == 7:
                    track["track_id"] = 5
                    edits += 1
            detected.append(track)
        assert len({o["track_id"] for o in detected}) == len(detected)
        checked = verifier.process_frame(detected, CHECKER, polygons, current_timestamp=frame["f"]/case["fps"])
        for entry in checked:
            if entry["is_new_alert"]:
                events.append(dict(frame=frame["f"],t=frame["t"],id=entry["track_id"],box=list(entry["box"])))
    if change is None:
        observed = [dict(frame=f["f"],t=f["t"],id=x["id"],box=x["b"]) for f in frames for x in f["tracks"] if x["alert"]]
        assert events == observed
    return dict(changes=edits, all_count=len(events),
                target_alerts=[e for e in events if compute_box_iou(e["box"],target)>=LIMIT])


def export_csv(filename, rows):
    with (OUT/filename).open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({
                key: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value
                for key, value in row.items()
            })


def main():
    summary = json.loads(read(OUT/"run_summary.json"))
    assert all(digest(f) == h for f,h in summary["sha256"].items())
    result = dict(iou=LIMIT,targets=[],events=[],unmatched_live=[],probes={})
    for case in summary["inputs"]:
        scene = f"{case['scene']:02d}"
        polygons = json.loads(read(Path(case["roi"])))["polygons"]
        items = list(targets(scene))
        for item in items:
            if "box" in item:
                check = CHECKER.check_multi(item["box"],polygons)
                item["ref_pct"] = check["overlap_pct"]
                item["ref_base"] = check["is_base_inside"]
                item["ref_spatial"] = check["is_violation"]
                if item["group"] in ("inside","outside"):
                    assert check["is_violation"] == (item["group"]=="inside"), item["key"]
        for mode in "AB":
            key = f"{scene}_{mode}"
            frames = json.loads(read(OUT/"runs"/(key+".json")))
            events, extra = measure(scene,mode,frames,items)
            result["events"].extend(events)
            result["unmatched_live"].extend(extra)
            assert len(events)==len(summary["runs"][key]["events"])
            if key in ("01_B","07_A"):
                target = items[0]["box"]
                change = "foot" if scene == "01" else "id"
                result["probes"][key] = {
                    "baseline":replay(case,frames,target),
                    "change":change, "simulation":replay(case,frames,target,change),
                }
            if key=="01_B":
                # Hộp quan sát thực và khi thay một tọa độ duy nhất.
                box = [913,281,949,323]
                assert any(row["b"]==box for f in frames for row in f["tracks"] if not row["coast"])
                result["probes"][key]["bottom_test"] = [
                    dict(y2=y,overlap=CHECKER.check_multi(box[:3]+[y],polygons)["overlap_pct"])
                    for y in [323,335,336,343]]
        result["targets"].extend(items)
    save(OUT/"ket_qua.json",result)
    export_csv("canh_bao.csv",result["events"])
    rows=[]
    for item in result["targets"]:
        for mode in "AB":
            rows.append({"ref":item["key"], "sign":item["name"], "group":item["group"],
                         "ref_overlap_pct":item.get("ref_pct"),"mode":mode,**item[mode], "note":item["note"]})
    export_csv("doi_chieu.csv",rows)
    print("Vị trí",len(result["targets"]), "cảnh báo",Counter(x["mode"] for x in result["events"]))
    print("Lượt bám ngoài vùng tham chiếu", result["unmatched_live"])
    print("Thử nghiệm phát lại", result["probes"])


if __name__ == "__main__":
    main()