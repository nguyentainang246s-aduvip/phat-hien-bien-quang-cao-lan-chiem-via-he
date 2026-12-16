"""Tua lại kết quả theo dõi video 05 trong RAM, chỉ đổi gốc thời gian."""
from edge_eval import Path, argparse, digest, measure, read_json, save


def replay(case, frames, offset):
    fps = case["fps"]
    verifier = measure.build_verifier_from_settings(measure.CFG, source_fps=fps / 12)
    verifier.adapt_to_effective_fps(fps / 12)
    anchor = measure.ANCHORS["05"][1][1]
    points = []
    for f in frames:
        objects = [dict(box=t["b"], track_id=t["id"], conf=t["c"], is_coasted=t["coast"]) for t in f["tracks"]]
        ts = (f["f"] - offset) / fps
        result = verifier.process_frame(objects, measure.CHECKER, case["polygons"],
                                        current_timestamp=ts, defer_alerts=True)
        for t in result:
            if t["is_new_alert"]:
                verifier.finish_alert(t["track_id"], True)
        def matched(box):
            return measure.compute_box_iou(box[:4], anchor) >= measure.LIMIT
        target, = [t for t in result if matched(t["box"])]
        ref, = [t for t in f["tracks"] if matched(t["b"])]
        if offset == 0:
            assert target["temporal_status"] == ref["state"] and target["violation_seconds"] == ref["sec"]
            assert target["is_new_alert"] == ref["alert"]
        points.append(dict(frame=f["f"], ts=ts, raw_conf=[round(b[4], 4) for b in f["raw"] if matched(b)],
                           byte=sum(matched(b) for b in f["byte"]), coast=ref["coast"],
                           track=target["track_id"], observed=target["violation_seconds"],
                           state=target["temporal_status"], alert=target["is_new_alert"]))
    return points


def probe(out):
    info = read_json(out / "clips/monitor.json")
    path = out / "clips/edge/traces/05_B.json"
    assert digest(path) == info["runs"]["edge/05_B"]["trace_sha256"]
    case, frames = info["inputs"][4], read_json(path)
    assert case["scene"] == 5 and case["fps"] == 24
    results = {}
    for offset, key in enumerate(["monitor", "shifted"]):
        points = replay(case, frames, offset)
        t = {p["frame"]: p["ts"] for p in points}
        results[key] = dict(offset_frames=offset, gap_73_109=t[109]-t[73], gap_121_157=t[157]-t[121],
                            confirmed=sum(not p["coast"] and p["state"] == "CONFIRMED" for p in points),
                            alerts=[p["frame"] for p in points if p["alert"]], points=points)
        print(key, {k: v for k, v in results[key].items() if k != "points"})
    save(out / "clips/probe_05.json", results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    if not __debug__:
        parser.error("Không chạy với -O")
    probe(parser.parse_args().out.resolve())
