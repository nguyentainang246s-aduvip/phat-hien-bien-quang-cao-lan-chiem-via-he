"""Independent numerical checks. No inference, training or edits during verification."""
from pathlib import Path
from datetime import datetime
from collections import Counter
import csv, hashlib, json, math, re, sys
import xml.etree.ElementTree as ET
import numpy as np
D=Path(__file__).resolve().parent
W=D/"raw"
def load(p):
    return json.loads(p.read_text("utf-8-sig"))
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def check(ok,msg):
    if not ok:
        raise ValueError(str(msg))
def eq(a,b):
    check(math.isclose(float(a),float(b),abs_tol=1e-7,rel_tol=1e-8),(a,b))
def table(name):
    with (D/name).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))
def check_detector(x,samples,wall,cpu):
    a=np.array(samples,dtype=np.float64)
    check(np.all(a[:,:3].sum(axis=1)==a[:,3]),"stage sum")
    eq(len(a),x["n"])
    for j,k in enumerate(["pre","onnx","post","total"]):
        ms=a[:,j]/1e6
        eq(np.mean(ms),x[k+"_ms_mean"])
        for p in [50,95]:
            eq(np.percentile(ms,p),x[k+"_ms_p"+str(p)])
    eq(len(a)*1e9/sum(a[:,1]),x["onnx_fps"])
    eq(len(a)*1e9/sum(a[:,3]),x["detector_fps"])
    eq(a[:,5].max()/1048576,x["rss_max_mib"])
    eq(cpu/wall*100/meta["logical"],x["cpu_pc"])
def check_video(x,raw):
    times=[s for r in raw for s in r["latency_ms"][1:]]
    wall=sum(r["report"]["elapsed_sec"] for r in raw)
    saved=sum(r["report"]["verified_records"] for r in raw)
    eq(sum(r["process_cpu_ns"] for r in raw)/1e9/len(raw),x["cpu_s_per_clip" if len(raw)==3 else "cpu_s"])
    eq(100*sum(r["process_cpu_ns"] for r in raw)/(1e9*meta["logical"]*wall),x["cpu_pc"])
    eq(max(a[2] for r in raw for a in r["rss_frame_call_bytes"])/1048576,x["rss_max_mib"])
    eq(20*len(raw)/wall,x["ai_hz"])
    eq(240*len(raw)/wall,x["source_fps"])
    eq(saved,x["records"])
    eq(np.median(times),x["p50_ms"])
    eq(np.percentile(times,95),x["p95_ms"])
    eq(max(times),x["max_ms"])
    eq(sum(t>500 for t in times),x["over500"])
    sizes=Counter(max(v[-2:]) for r in raw for v in r["shapes"])
    for k in (640,960):
        eq(sizes[k],x["at"+str(k)])
    if len(raw)==3:
        eq(max(np.percentile(r["latency_ms"][1:],95) for r in raw),x["worst_trial_p95_ms"])
        eq(np.median([r["latency_ms"][0] for r in raw]),x["first_median_ms"])
        eq(len(times),x["n"])
    else:
        eq(raw[0]["latency_ms"][0],x["first_ms"])
        eq(wall,x["elapsed_s"])
def run():
    reports=list(W.glob("B*.json"))+list(W.glob("video_*.json"))
    check(len(reports)==32,"Expected 8 image and 24 pipeline runs")
    periods=[]
    for p in reports:
        r=load(p)
        periods.append(tuple(datetime.fromisoformat(r[k]) for k in ("started","ended")))
        check(r["inputs_sha"]==sha(W/"inputs.json") and r["sha"]==meta["models"][r["run"]]["sha"],p)
        if "sessions" in r:
            check(r["script_sha"]==sha(D/"video.py") and len(r["shapes"])==len(r["latency_ms"])==20,p)
            check(all(s["providers"]==["CPUExecutionProvider"] and s["threads"]==4 for s in r["sessions"]),p)
            q=r["report"]
            check(q["decoded_images"]==3*q["verified_records"]>0 and q["save_failures"]==0,p)
        else:
            check(r["threads"]==4 and r["providers"]==["CPUExecutionProvider"] and r["warmup"]==20,p)
    periods.sort()
    check(all(a[1]<=b[0] for a,b in zip(periods,periods[1:])),"Concurrent runs or clock shift")
    runs=set(meta["models"])
    for t in (False,True):
        tag="_trials" if t else ""
        rows=table("detector"+tag+".csv")
        videos=table("pipeline"+tag+".csv")
        reps=["1","2","3"] if t else [""]
        for col,values,group in (("size",["640","960"],rows),("mode",["full","crop"],videos)):
            expected={(a,v,r) for a in runs for v in values for r in reps}
            check(len(group)==len(expected) and {(x["run"],x[col],x.get("trial","")) for x in group}==expected,col)
        for x in rows:
            d=load(W/(x["run"]+"_"+x["size"]+".json"))
            rounds=d["rounds"]
            check([len(a["samples"]) for a in rounds]==[137]*3,d["run"])
            if t:
                rounds=[rounds[int(x["trial"])-1]]
            else:
                eq(meta["models"][x["run"]]["bytes"]/1048576,x["onnx_mib"])
            check_detector(x,[s for a in rounds for s in a["samples"]],sum(a["wall_ns"] for a in rounds),
                           sum(a["cpu_ns"] for a in rounds))
        for x in videos:
            check_video(x,[load(W/("video_"+x["run"]+"_"+x["mode"]+"_"+i+".json"))
                           for i in ([x["trial"]] if t else ["1","2","3"])])
    print("OK 32 isolated runs, 3288 detector samples, 480 pipeline calls, 64 CSV rows")
    if "--numbers" in sys.argv:
        return
    from report import report
    check((D/"README.md").read_text("utf8")==report(),"README and CSV differ")
    xml=ET.parse(D/"latency.svg")
    labels=[node.text for node in xml.iter() if node.tag.endswith("}text")]
    for x in table("detector.csv"):
        for col in ("total_ms_p50","total_ms_p95"):
            check(("%.1f"%float(x[col])).replace(".",",") in labels,"Chart value absent")
    # Keep verification possible on a checkout that does not contain private video files.
    for path in ("docs/reports/muc_26_6_6/bench.py","docs/reports/muc_26_6_5/results.json",
                 "docs/reports/muc_26_6_3/ket_qua_B_20261222/onnx_cpu.csv"):
        check(sha(D.parents[2]/path)==meta["files"][path],path)
    scores=table("../muc_26_6_3/ket_qua_B_20261222/onnx_cpu.csv")
    for x in table("detector.csv"):
        src=next(t for t in scores if (t["run"],t["size"])==(x["run"],x["size"]))
        eq(x["ap_pct"],100*float(src["ap"]))
        eq(x["small_tp"],src["small_tp"])
        eq(x["small_n"],src["small_gt"])
    prev=load(D.parent/"muc_26_6_5/results.json")
    for x in table("pipeline.csv"):
        src=next(t for t in prev["video"] if (t["model"],t["mode"])==(x["run"],x["mode"]))
        eq(x["gt6_f1_pct"],100*src["f1"])
        for k in ("tp","fp","fn"):
            eq(x["gt6_"+k],src[k])
        check(meta["models"][x["run"]]["sha"]==prev["meta"]["models"][x["run"]]["sha"],"model")
    handoff=table("handoff.csv")
    check(len(handoff)==24,"handoff size")
    for row in handoff:
        eq(int(row["saved"])+int(row["duplicate"]),row["alerts"])
        q=load(W/("video_"+row["run"]+"_"+row["mode"]+"_"+row["trial"]+".json"))["report"]
        eq(q["duplicate_alerts"],row["duplicate"])
        eq(q["verified_records"],row["saved"])
    per=table("../muc_26_6_5/per_clip.csv")
    for x in table("pipeline_trials.csv"):
        src=next(t for t in per if t["video"]=="videotesst2" and
                 (t["model"],t["mode"])==(x["run"],x["mode"]))
        eq(int(x["records"])+int(x["duplicate"]),src["alerts"])
        eq(x["at640"],src["size640"])
        eq(x["at960"],src["size960"])
    text=(D/"README.md").read_text("utf8")
    for link in re.findall(r'\]\(([^)]+)\)',text):
        check((D/link.split("#")[0]).is_file(),link)
    paths=sorted([p for p in D.iterdir() if p.is_file() and p.name!="SHA256SUMS"]+list(W.glob("*.json")))
    if "--seal" in sys.argv:
        (D/"SHA256SUMS").write_text("".join(sha(p)+"  "+p.relative_to(D).as_posix()+"\n" for p in paths),"utf8")
    lines=(D/"SHA256SUMS").read_text("utf8").splitlines()
    check(len(paths)==len(lines),"manifest size")
    for line in lines:
        h,name=line.split("  ")
        check(sha(D/name)==h,name)
    print("OK SVG, report links and",len(lines),"hashes")
meta=load(W/"inputs.json")
if __name__=="__main__":
    run()
