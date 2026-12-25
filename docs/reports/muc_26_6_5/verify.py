"""Standalone checks using the standard library. Run from repo root, Python 3.11+."""
from collections import Counter
from pathlib import Path
import base64, csv, hashlib, io, json, math, re, sys, zipfile

D=Path(__file__).resolve().parent
W=D.parents[2]/"artifacts/runs/eval_26_6_5"
def check(ok,reason):
    if not ok:
        raise ValueError(reason)
def sha(data):
    return hashlib.sha256(data).hexdigest()
def rows(name):
    with (D/(name+".csv")).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))
def main():
    results=json.loads((D/"results.json").read_text("utf8"))
    files=results["trace_index"]["files"]
    check(len(files)==104,"Missing trace")
    archive=D/"traces.zip"
    if "--pack" in sys.argv:
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as out:
            for key in sorted([k+".json" for k in files]+["sessions.json","index.json","inputs.json"]):
                b=(W/key).read_bytes()
                if key[:-5] in files:
                    check(sha(b)==files[key[:-5]],key)
                out.writestr(zipfile.ZipInfo(key),b,compress_type=zipfile.ZIP_DEFLATED)
        archive.write_bytes(buf.getvalue())
    calls=Counter()
    with zipfile.ZipFile(archive) as z:
        check(z.testzip() is None and len(z.namelist())==107,"Archive")
        check(json.loads(z.read("index.json"))==results["trace_index"],"index")
        check(json.loads(z.read("inputs.json"))==results["meta"],"metadata")
        sessions=json.loads(z.read("sessions.json"))
        check(len(sessions)==8 and sum(len(s["records"]) for s in sessions)==31,"db")
        for k,h in files.items():
            raw=z.read(k+".json")
            check(sha(raw)==h,k)
            tr=json.loads(raw)
            mode,model,clip=k.split("/")
            check(tr["tag"]==k and tr["ort_calls"]==len(tr["trace"]),k)
            check(tr["diag"]["roi_crop_count"]==(len(tr["trace"]) if mode=="crop" else 0),k)
            calls[results["meta"]["cases"][clip]["role"]]+=tr["ort_calls"]
        check(calls==dict(gt=960,regression=1088),calls)
    check(len(rows("per_clip"))==48 and len(rows("scene_signs"))==232 and len(rows("truck_steps"))==160,"coverage")
    check(len(rows("video_B"))==len(results["video"])==len(rows("truck"))==8,"runs")
    for row in rows("video_B"):
        def select(name):
            return [x for x in rows(name) if (x["model"],x["mode"])==(row["model"],row["mode"])]
        obj=select("objects")
        c=Counter(r["result"].lower() for r in obj)
        tp,fp,fn,tn=[c[k] for k in ("tp","fp","fn","tn")]
        check(tp+fn==43 and tn==2 and len({r["ref"] for r in obj})==len(obj),row)
        for k in ("tp","fp","fn","tn"):
            check(c[k]==int(row[k])==sum(int(x[k]) for x in select("per_clip")),k)
        check(tp+fp==int(row["alerts"])==sum(bool(r["alert_s"]) for r in obj),"alerts")
        check(sum(r["result"]=="TP" and r["small"]=="True" for r in obj)==int(row["small_tp"]),"small")
        for key,v in dict(precision=tp/(tp+fp),recall=tp/43,f1=2*tp/(2*tp+fp+fn)).items():
            check(math.isclose(float(row[key]),v),key)
        check(fn==len(select("misses")),"misses")
        truck=select("truck")[0]
        check(int(truck["truck_boxes"])==sum(r["label"]=="truck" for r in select("truck_candidates")),"truck")
        check(int(truck["first_back"])==133 and all(int(truck[k])==0 for k in ("switches","duplicates","truck_confirmed")),"S03")
        check(len(select("scene_alerts"))==int(select("regression")[0]["inside_hit"]),"anchors")
    html=(D/"review.html").read_text("utf8")
    pics=re.findall('href="data:image/jpeg;base64,([^"]+)"',html)
    check(len(pics)==html.count("<article>")==22,"cards")
    for p in pics:
        b=base64.b64decode(p,validate=True)
        check(b[:2]==bytes([255,216]) and b[-2:]==bytes([255,217]),"JPEG")
    for x in re.findall(r'\]\(([^)]+)\)',(D/"README.md").read_text("utf8")):
        check((D/x.split("#")[0]).exists(),x)
    if "--pack" in sys.argv:
        paths=sorted(p for p in D.iterdir() if p.is_file() and p.name!="SHA256SUMS")
        (D/"SHA256SUMS").write_text("".join(sha(p.read_bytes())+"  "+p.name+"\n" for p in paths),"utf8")
    for line in (D/"SHA256SUMS").read_text("utf8").splitlines():
        h,name=line.split("  ")
        check(sha((D/name).read_bytes())==h,name)
    print("OK: 104 traces,",dict(calls),"8 scores, 31 records, 22 images, links and SHA-256")
if __name__=="__main__":
    main()
