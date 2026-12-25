"""Score 26.6.40 from pinned traces. No detector, database or config writes."""
import csv
from collections import Counter, defaultdict

from capture40 import (HERE, PLAN, WORK, PRE, REF, SCENES, rows, GT, read,
                       setup, sha, ev, measure, score26, check)

METRICS = "true_positives false_positives false_negatives true_negatives precision recall f1_score".split()
FIELDS = "video_id object_id gt_label eval_result system_status matched_track_id avg_conf spatial_iou scoring_note".split()


def load_batch(mode, hz, files):
    batch = {}
    for scene, case in SCENES.items():
        tag = f"{mode}/{hz}/{scene}.json"
        check(sha(WORK/tag) == files[tag], tag)
        x = read(WORK/tag)
        r, d, trace = x["result"], x["diag"], x["trace"]
        cfg = r["configuration"]
        check(r["roi_sha256"] == case["roi_sha"] and cfg["device"] == "cpu"
              and cfg["model"] == "models/best.onnx" and cfg["roi_recheck_enabled"]
              and not cfg["roi_crop_enabled"] and cfg["frame_skip"] == 24//hz-1
              and cfg["imgsz"] == (960 if mode == "fixed960" else 640), tag)
        check([f["f"] for f in trace] == list(range(1, case["frames"]+1, 24//hz))
              and len(trace) == d["inference_count"] and not d["roi_recheck_failed"]
              and d["roi_recheck_calls"] == sum(bool(f["extra"]) for f in trace)
              and all(f["size"] in ([960] if mode == "fixed960" else [640, 960])
                      and bool(f["extra"]) == bool(f["votes"]) for f in trace), tag)
        r["tracks"] = {int(k): v for k, v in r["tracks"].items()}
        batch[scene] = x
    return batch


def focus(head, trace, items, labels, tables):
    boxes = {item["key"]: item["box"] for item in items}
    for key in [*PLAN["targets"], PLAN["control"], "V4_OBJ_4"]:
        if key not in boxes:
            continue
        tid = labels[key]["matched_track_id"]
        diary = []
        for f in trace:
            def own(b):
                return measure.allocate(b[:4], boxes)[0] == key

            debug = f["byte_debug"]
            raw = [r for r in f["raw"] if own(r)]
            byte = [b for b in f["byte"] if own(b)]
            gate = [g for g in f["gate"] if own(g["b"]) and g["accepted"]]
            live = [t for t in f["tracks"] if t["id"] > 0 and own(t["b"]) and not t["coast"]]
            # Track-level evidence is separate from box-level attribution to an approximate GT.
            linked = [t for t in f["tracks"] if t["id"] == tid]
            check(len(linked) <= 1, key)
            t = linked[0] if linked and not linked[0]["coast"] else {}
            costs = {stage: min((r["cost"] for r in debug.get(stage, []) if own(r["box"])), default=None)
                     for stage in ("pool", "new")}
            vote = next((v for v in f["votes"] if v["tid"] == tid), {})
            dets = f["extra"]["dets"] if vote else []
            if vote:
                check(bool(t), key)
            ious = [(measure.compute_box_iou(t["b"], b[:4]), b[4]) for b in dets]
            diary.append(dict(**head, object_id=key, frame=f["f"], time=f["t"], px=f["size"],
                raw=len(raw), peak=max((b[4] for b in raw), default=0),
                pool_min=costs["pool"], new_min=costs["new"],
                tentative=sum(own(b) for b in debug["tentative"]),
                byte=len(byte), byte_ids=" ".join(str(int(b[4])) for b in byte), gate=len(gate),
                live=len(live), near_ids=" ".join(str(b["id"]) for b in live),
                track=tid, observed=bool(t), held=bool(linked and not t), spatial=t.get("spatial"),
                inside=t.get("inside"), moving=t.get("moving"), conf=t.get("c"), sec=t.get("sec"),
                state=t.get("state"), reason=t.get("reason"), alert=t.get("alert", False),
                attempt=vote.get("n"), candidate_mean=vote.get("mean"),
                roi_peak_near=max((b[4] for b in dets if own(b)), default=None),
                roi_max_iou=max(ious)[0] if ious else None,
                roi_peak_iou50=max((c for i, c in ious if i >= 0.50), default=None),
                matched=tid in f["extra"]["matched"] if vote else None, accepted=vote.get("accepted")))
        tables["frames"].extend(diary)
        tables["diagnostics"].append(dict(**head, object_id=key, box=boxes[key],
            outcome=labels[key]["eval_result"], track=tid, samples=len(trace),
            **{k: sum(bool(r[k]) for r in diary) for k in (
                "raw", "tentative", "byte", "gate", "live", "observed", "held", "spatial", "inside",
                "moving", "attempt", "matched", "accepted")},
            peak=round(max(r["peak"] for r in diary), 4),
            above020=sum(r["peak"] >= 0.20 for r in diary),
            max_seconds=max((r["sec"] for r in diary if r["observed"]), default=None),
            avg_conf=labels[key]["avg_conf"] if tid is not None else None,
            conf_block=sum((r["reason"] or "").startswith("CONF ") for r in diary),
            ratio_block=sum(r["reason"] == "THIEU QUAN SAT" for r in diary),
            first_alert=next((r["frame"] for r in diary if r["alert"]), None)))


def score(head, batch, tables):
    gt = {s: x["result"] for s, x in batch.items() if SCENES[s]["role"] == "gt"}
    m = ev.compute_metrics_from_ground_truth(gt, str(GT))
    results = m["item_evaluations"]
    labels = {r["object_id"]: r for r in results if r["row_type"] == "ground_truth"}
    check(len(gt) == 6 and len(labels) == 45, "GT size")
    tables["scores"].extend(dict(**head, row_type=r["row_type"], **{k: r.get(k) for k in FIELDS})
                            for r in results)
    mode, hz = head["mode"], head["hz"]
    if mode == "installed":
        def reference(path):
            return [r for r in rows(path) if r["mode"] == "roi640" and int(r["hz"]) == hz]
        ref, = reference(PRE/"scores.csv")
        check(all(float(ref[k]) == m[k] for k in METRICS), "26.6.39")
        def outcomes(rr):
            return Counter((r["video_id"], r["object_id"], r["eval_result"]) for r in rr)
        check(outcomes(reference(REF/"scores.csv")) == outcomes(results), "26.6.38")
    events, timing, reg = [], [], set()
    for scene, x in batch.items():
        case = SCENES[scene]
        role = case["role"]
        items = score26.references(scene)
        diag, trace = x["diag"], x["trace"]
        evs, _ = measure.measure(scene, mode, trace, items)
        check([(e["frame"], e["track"], e["bbox"]) for e in evs] ==
              [(a["frame"], a["track_id"], a["box"]) for a in diag["alerts"]], scene)
        for item in items:
            if item["group"] in ("VIOLATION", "inside"):
                spatial = item[mode]
                tables["continuity"].append(dict(**head, role=role, scene=scene, ref=item["key"],
                    **{k: spatial[k] for k in ("live", "coast", "ids", "switches", "first", "last")}))
        if role == "gt":
            score26.classify(items, evs, [r for r in results if r["video_id"] == scene])
            focus(head, trace, items, labels, tables)
        else:
            check(role == "regression", scene)
            score26.classify(items, evs)
            reg.update(t["key"] for t in items if t["group"] == "inside")
        events.extend(dict(hz=hz, role=role, **e) for e in evs)
        by_id = {r["matched_track_id"]: r["object_id"] for r in results if r["video_id"] == scene}
        for f in trace:
            for vote in f["votes"]:
                tid = vote["tid"]
                track, = [t for t in f["tracks"] if t["id"] == tid and not t["coast"]]
                extra = f["extra"]
                tables["votes"].append(dict(**head, scene=scene, ref=by_id.get(tid), **vote,
                    bounds=extra["bounds"], track_box=track["b"], matched=tid in extra["matched"],
                    detections=len(extra["dets"]), alert=track["alert"]))
        timing.append(dict(**score26.timing(head, scene, case, x), rechecks=diag["roi_recheck_calls"]))
    tables["events"].extend(events)
    tables["timing"].extend(timing)
    truck = score26.truck(head, batch["S03"]["trace"], score26.references("S03"))[0]
    tables["truck"].append(truck)
    summary = dict(**head, **{k: m[k] for k in METRICS})
    for role in ("gt", "regression"):
        group = [e for e in events if e["role"] == role]
        hits = {e["assigned"] for e in group if e["kind"] == "hit"}
        summary[role+"_alerts"] = len(group)
        summary[role+"_hits"] = len(hits)
        summary[role+"_extra"] = len(group) - len(hits)
        summary[role+"_duplicates"] = sum(e["kind"] == "duplicate" for e in group)
        summary[role+"_spatial_repeats"] = sum(e["repeat_at_positive"] for e in group)
        if role == "regression":
            summary["reg_targets"] = len(reg)
            summary["reg_missed"] = " ".join(sorted(reg - hits))
    summary["truck_alerts"] = truck["truck_alerts"]
    for k in ("steps", "n640", "n960", "rechecks", "cpu_sec", "wall_sec"):
        summary[k] = round(sum(r[k] for r in timing), 6)
    tables["summary"].append(summary)
    print(mode, hz, *(m[k] for k in METRICS[:4]), summary["regression_hits"], len(reg), flush=True)


def compare(tables):
    for hz in PLAN["rates"]:
        def select(name, mode):
            return [r for r in tables[name] if r["hz"] == hz and r["mode"] == mode]
        def verdicts(mode):
            d = {(r["video_id"], r["object_id"]): r["eval_result"] for r in select("scores", mode)
                 if r["row_type"] == "ground_truth"}
            d.update({(r["video_id"], "extra:"+str(r["matched_track_id"])): r["eval_result"]
                      for r in select("scores", mode) if r["row_type"] != "ground_truth"})
            for r in select("events", mode):
                if r["role"] == "regression":
                    key = r["assigned"] if r["kind"] == "hit" else f'{r["assigned"]}@{r["frame"]}/{r["track"]}'
                    d[r["scene"], key] = r["kind"]
            return d
        base = verdicts("installed")
        for mode in PLAN["modes"]:
            other = verdicts(mode)
            for s, key in sorted(base.keys() | other.keys()):
                if base.get((s, key)) != other.get((s, key)):
                    tables["changes"].append(dict(hz=hz, mode=mode, scene=s, ref=key,
                        installed=base.get((s, key), "-"), current=other.get((s, key), "-")))


def timeline(tables):
    """Draw a 10-second strip per configuration. Use GT-linked observations and actual alerts."""
    from xml.etree import ElementTree as ET

    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", viewBox="0 0 1080 1176",
                     style="font:16px Arial,sans-serif;fill:#122732;background:white")
    def label(x, y, value, size=16, bold=False):
        node = ET.SubElement(svg, "text", x=str(x), y=str(y),
                             style=f"font-size:{size}px;font-weight:{700 if bold else 400}")
        node.text = value

    def rect(x, y, w, h, color):
        return ET.SubElement(svg, "rect", x=str(x), y=str(y), width=str(w), height=str(h), fill=color)

    palette = ["#e3e8eb", "#ebb55a", "#126762", "#182c43"]
    rect(0, 0, 1080, 1176, "white")
    label(24, 37, "Từ phát hiện đến cảnh báo  ·  YOLO11n", 26, True)
    label(24, 66, "Mỗi ô là một lượt suy luận. Đọc từ trái sang phải theo thời gian video.")
    for x, c, title in zip([24, 255, 528, 814], palette, [
            "Không có hộp gần", "Có hộp, thiếu quan sát ID", "Quan sát thật của ID", "Phát cảnh báo"]):
        rect(x, 84, 18, 16, c)
        label(x+26, 98, title)
    modes = {"installed": "Tham chiếu", "no_fusion": "Tắt fuse_score", "fixed960": "Cố định 960"}
    names = {"V2_OBJ_9": "Đỏ cạnh ô tô trắng", "V3_OBJ_17": "Cam sau Nghỉ trọ",
             "V6_OBJ_14": "Xanh xa bên trái", "V4_OBJ_4": "Trắng sau bảng bún",
             "V1_OBJ_6": "Xanh phía sau · đối chứng"}
    for i, (key, note) in enumerate(names.items()):
        y = 140 + i*200
        label(24, y, key+"   ·   "+note, 18, True)
        label(928, y, "Giây tối đa", 14)
        label(1022, y, "KQ", 14)
        data = [r for r in tables["diagnostics"] if r["object_id"] == key]
        for j, d in enumerate(data):
            yy = y + j*25 + 12
            label(24, yy+15, modes[d["mode"]])
            label(163, yy+15, f'{d["hz"]} Hz')
            points = [p for p in tables["frames"] if p["object_id"] == key and
                      p["mode"] == d["mode"] and p["hz"] == d["hz"]]
            check(len(points) == d["hz"]*10, key)
            width = 680 / len(points)
            for n, p in enumerate(points):
                level = 3 if p["alert"] else 2 if p["observed"] else 1 if p["raw"] else 0
                bar = rect(232+n*width, yy, width-1, 18, palette[level])
                ET.SubElement(bar, "title").text = (
                    f'Khung {p["frame"]} · {p["time"]:.3f} s · {p["px"]} px · '
                    f'Hộp gần {p["raw"]} · Quan sát {p["sec"] if p["observed"] else "—"} s')
            label(947, yy+15, str(d["max_seconds"]).replace(".", ",") if d["observed"] else "—")
            label(1022, yy+15, d["outcome"], 15, True)
    label(24, 1140, "Hộp gần theo IoU chẩn đoán ≥ 0,30. ID theo bộ chấm chính thức. Không tính khung chỉ dự đoán vị trí.", 15)
    label(24, 1163, "Mỗi hàng dài 10 giây. TP là đã xác nhận, FN là bỏ sót. Cả ba cấu hình đều bật xác minh ROI 640 px.", 15)
    ET.indent(svg)
    ET.ElementTree(svg).write(HERE/"timeline.svg", encoding="utf-8", xml_declaration=True)


def main():
    fingerprint = setup()
    tables = defaultdict(list)
    for mode in PLAN["modes"]:
        manifest = read(HERE/(mode+".json"))
        check(all(manifest[k] == v for k, v in fingerprint.items()), "source or environment: "+mode)
        files = manifest["files"]
        check(set(files) == {f"{mode}/{hz}/{s}.json" for hz in PLAN["rates"] for s in SCENES}, mode)
        for hz in PLAN["rates"]:
            score(dict(mode=mode, hz=hz), load_batch(mode, hz, files), tables)
    compare(tables)
    timeline(tables)
    for key, records in tables.items():
        with (HERE/(key+".csv")).open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)


if __name__ == "__main__":
    main()