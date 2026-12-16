"""Kiểm tra chéo kết quả đã xuất ở IoU 0,50 bằng thư viện chuẩn, không cần model."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path


def overlap(a, b):
    def area(box):
        return max(0,box[2]-box[0])*max(0,box[3]-box[1])
    intersection = area([max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])])
    return intersection/(area(a)+area(b)-intersection)


def verify(out):
    if not __debug__:
        raise RuntimeError("Không dùng python -O cho kiểm thử")
    def read(name):
        return json.loads((out/name).read_text(encoding="utf-8-sig"))
    def csv_rows(name):
        with (out/name).open(encoding="utf-8-sig",newline="") as f:
            return list(csv.DictReader(f))
    def digest(path):
        return sha256(path.read_bytes()).hexdigest()

    info = read("monitor.json")
    summary = read("summary.json")
    web = read("dashboard.json")
    events, files, signs = map(csv_rows,("alerts.csv","evidence.csv","signs.csv"))
    anchors = read("anchors.json") if (out/"anchors.json").exists() else json.loads(
        (Path(__file__).resolve().parent.parent/"muc_13_4/anchors.json").read_text(encoding="utf-8-sig"))
    assert len(files)==len({r["path"] for r in files})==96
    for r in files:
        path = (out/r["path"]).resolve()
        assert path.is_relative_to(out/r["mode"]/"evidence"/r["layer"]) and digest(path)==r["sha256"]
    result = {}
    for mode in "AB":
        selected = [r for r in events if r["mode"]==mode]
        refs = [r["ref"] for r in signs if r["mode"]==mode and r["group"]=="inside"]
        assert len(set(refs))==16 and Counter(refs)==Counter(r["ref"] for r in selected)
        assert len({r["db_id"] for r in selected})==16
        ious, frames, traces = [], 0, {}
        for case in info["inputs"]:
            key = f"{case['scene']:02}_{mode}"
            filename = "traces/"+key+".json"
            assert digest(out/filename)==info["runs"][key]["trace_sha256"]
            trace = read(filename)
            assert [t["f"] for t in trace] == list(range(1,case["frames"]+1,3))
            for t in trace:
                frames += 1
                for obj in t["tracks"]:
                    if obj["alert"]:
                        assert obj["state"]=="CONFIRMED" and not obj["coast"] and not obj["moving"]
                        identity = (key,t["f"],obj["id"])
                        assert identity not in traces
                        traces[identity] = obj["b"]
        for e in selected:
            key = e["scene"]+"_"+mode
            frame = int(e["frame"])
            assert (frame-1)/24 == float(e["time"])
            box = traces.pop((key,frame,int(e["track"])))
            assert box == json.loads(e["bbox"])
            matches = [(i,overlap(box,b)) for i,(_,b) in enumerate(anchors[e["scene"]],1) if overlap(box,b)>=0.50]
            (index,score), = matches
            assert e["ref"]==f"{e['scene']}.{index}" and round(score,4)==float(e["iou"])
            ious.append(score)
            assert sorted(r["layer"] for r in files if all(e[k]==r[k] for k in ("mode","db_id","ref","frame"))) == [
                "crops","raw","records"]
        assert not traces and frames==summary["modes"][mode]["steps"]==544
        result[mode] = dict(steps=frames, alerts_unique_iou50=len(ious), min_iou=min(ious))
    assert Counter(r["ref"] for r in web["web_records"]) == Counter(refs)
    trace03 = read("traces/03_B.json")
    result["occlusion_03_B"] = [
        {"frame":f["f"],"track4":[{k:t[k] for k in ("state","coast","sec","alert")} for t in f["tracks"] if t["id"]==4]}
        for f in trace03 if 73<=f["f"]<=133]
    result.update(images=len(files), unique_image_hashes=len({r["sha256"] for r in files}),
                  web_mjpeg_frames=sum(c["mjpeg_frames"] for c in web["clips"]),
                  web_alerts=len(web["web_records"]), html_sha256=digest(out/"Doi_chieu_14.html"))
    (out/"checks.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf8")
    print({k:v for k,v in result.items() if k!="occlusion_03_B"})


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    verify(parser.parse_args().out.resolve())
