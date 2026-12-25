"""Offline inspection of matched labels and selected original frames. No inference."""
import base64
import json
import zipfile

import cv2

from compare30 import (HERE, ROOT, GROUP, AUDIT, OLD, MODELS, RATES, read, sha, check,
                       ev, table, collect, write_csv)

FRAMES = [1, 13, 61, 73, 85, 97, 109, 121, 133, 145, 169, 205, 229]


def images(meta):
    out = {}
    for n, c in meta["cases"].items():
        if c["role"] != "gt" and n != "S03":
            continue
        frames = FRAMES if n == "S03" else [73]
        path = ROOT / c["video"]
        check(sha(path) == c["sha"], n)
        cap = cv2.VideoCapture(str(path))
        try:
            for i in range(1,max(frames)+1):
                check(cap.grab(), n)
                if i in frames:
                    ok, pic = cap.retrieve()
                    check(ok and pic.shape[:2] == (720,1280), n)
                    ok, jpeg = cv2.imencode(".jpg",pic,[cv2.IMWRITE_JPEG_QUALITY,84])
                    check(ok, n)
                    out[f"{n}/{i}"] = base64.b64encode(jpeg).decode()
        finally:
            cap.release()
    return out


def render():
    totals, clips, events, tables = collect()
    meta = read(GROUP/"inputs.json")
    valid = {r["model"]:int(r["small_tp"]) for r in table(AUDIT.parent/"valid.csv")
             if r["format"] == "onnx" and r["eval_px"] == "640"}
    check(set(valid) == set(MODELS), "Thiếu valid")
    previous = {r["hz"]:r for r in table(OLD/"gt.csv")}
    old_reg = {r["hz"]:r for r in table(OLD/"regression.csv")}
    refs = {r["object_id"]:r["approx_box_xyxy"] for r in ev.GT["ground_truth_items"]}
    items = [{j:r[j] for j in ("model","hz","scene","ref","name","verdict","raw","live","max_sec","steps","small")}
             for r in tables["items"] if r["role"]=="gt"]
    fps = [e for e in events if e["role"]=="gt" and e["kind"]!="hit"]
    trace = {}
    with zipfile.ZipFile(GROUP/"traces.zip") as z:
        for k in MODELS:
            for h in RATES:
                key = f"{k}/{h}"
                trace[key] = {r["f"]:r for r in json.loads(z.read(key+"/S03.json"))["trace"] if r["f"] in FRAMES}
                check(sorted(trace[key]) == FRAMES, key)
    payload = dict(names=MODELS,summary=totals,valid=valid,previous=previous,oldreg=old_reg,items=items,
                   refs=refs,fps=fps,frames=FRAMES,pics=images(meta),traces=trace,truck=tables["truck"],
                   timeline=tables["timeline"],reg=tables["regression"],cases={k:c["video"].split("/")[-1]
                   for k,c in meta["cases"].items()},clips=clips)
    source = (HERE/"template.html").read_text("utf8")
    data = json.dumps(payload,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    (HERE/"index.html").write_text(source.replace("/*DATA*/", data),"utf8")
    print("HTML",len(payload["pics"]),"khung ·",len(items),"lượt nhãn")


if __name__ == "__main__":
    render()
