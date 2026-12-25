"""Recompute raw sample quantiles and link scores from the same four ONNX exports."""
import csv, re
from collections import Counter
from datetime import datetime
from statistics import fmean, median, quantiles
from bench import ROOT, D, PREV, OUT, load, sha, require, read

M=load(OUT/"inputs.json")
INPUT=sha(OUT/"inputs.json")
NAMES=list(M["models"])
VALID=D.parent/"muc_26_6_3/ket_qua_B_20261222/onnx_cpu.csv"
def csvrows(path):
    return list(csv.DictReader(read(path).splitlines()))
def write_csv(name,rows):
    with (D/name).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
def p95(seq):
    return quantiles(seq,n=100,method="inclusive")[94]
def common(data,run):
    require(data["run"]==run and data["inputs_sha"]==INPUT and data["sha"]==M["models"][run]["sha"],run)
    require(datetime.fromisoformat(data["ended"])>=datetime.fromisoformat(data["started"]),run)
def stats(samples):
    row={}
    for i,stage in enumerate(("pre","onnx","post","total")):
        seq=[s[i]*1e-6 for s in samples]
        row.update({stage+"_ms_p50":median(seq),stage+"_ms_p95":p95(seq),stage+"_ms_mean":fmean(seq)})
    row.update(onnx_fps=1000/row["onnx_ms_mean"],detector_fps=1000/row["total_ms_mean"],
               rss_max_mib=max(s[5] for s in samples)/2**20)
    return row
def detector():
    scores={(x["run"],int(x["size"])):x for x in csvrows(VALID)}
    aggregate=[]
    trials=[]
    for size in (640,960):
        for run in NAMES:
            model=M["models"][run]
            d=load(OUT/f"{run}_{size}.json")
            common(d,run)
            require(d["size"]==size and d["threads"]==4 and d["warmup"]==20 and
                    d["providers"]==["CPUExecutionProvider"] and len(d["rounds"])==3,run)
            total=[]
            cpu=wall=0
            for i,r in enumerate(d["rounds"],1):
                samples=r["samples"]
                require(r["round"]==i and len(samples)==137 and all(
                     len(a)==6 and min(a[:3])>0 and sum(a[:3])==a[3] and 0<=a[4]<=300 and a[5]>0
                     for a in samples),run)
                require(r["wall_ns"]>=sum(s[3] for s in samples) and r["cpu_ns"]>0,run)
                total.extend(samples)
                cpu+=r["cpu_ns"]
                wall+=r["wall_ns"]
                trials.append(dict(run=run,size=size,trial=i,n=len(samples),**stats(samples),
                                  cpu_pc=100*r["cpu_ns"]/r["wall_ns"]/M["logical"]))
            v=scores[run,size]
            aggregate.append(dict(run=run,size=size,onnx_mib=model["bytes"]/2**20,n=len(total),
                    **stats(total),cpu_pc=100*cpu/wall/M["logical"],rss_before_mib=d["rss_before"]/2**20,
                    rss_warm_mib=d["rss_warm"]/2**20,ap_pct=100*float(v["ap"]),
                    small_tp=int(v["small_tp"]),small_n=int(v["small_gt"]),small_recall_pct=100*float(v["small_recall"])))
    return aggregate,trials
def pipeline():
    aggregate=[]
    trials=[]
    scores={(x["model"],x["mode"]):x for x in load(PREV/"results.json")["video"]}
    for mode in ("full","crop"):
        for run in NAMES:
            times=[]
            counts=Counter()
            group=[]
            for i in range(1,4):
                d=load(OUT/f"video_{run}_{mode}_{i}.json")
                common(d,run)
                r=d["report"]
                cfg=r["configuration"]
                require(d["mode"]==mode and d["rep"]==i and d["script_sha"]==sha(D/"video.py"),run)
                require(r["providers"]==["CPUExecutionProvider"] and all(
                    s["threads"]==4 and s["providers"]==r["providers"] for s in d["sessions"]),run)
                require(r["mode"]=="throughput" and r["frames_processed"]==240 and r["source_fps"]==24 and
                        r["inference_count"]==20 and r["frame_skip"]==11 and r["imgsz"]==640,run)
                require(cfg["roi_crop_enabled"]==(mode=="crop") and cfg["confirm_imgsz"]==960 and
                        cfg["device"]=="cpu" and cfg["confirm_seconds"]==3 and cfg["cooldown_seconds"]==60,run)
                require(r["journal_mode"].lower()=="wal" and r["save_failures"]==0 and
                        r["verified_records"]==r["confirmed_alerts_saved"]==r["decoded_images"]//3,run)
                sizes=Counter(str(max(s[2:])) for s in d["shapes"])
                require(sizes==r["sizes_used"] and sum(sizes.values())==20,run)
                counts.update(sizes)
                elapsed=r["elapsed_sec"]
                cold,*steady=d["latency_ms"]
                require(len(steady)==19 and min(steady)>0 and abs(p95(steady)-r["infer_latency_p95_ms"])<0.001,run)
                times.extend(steady)
                row=dict(run=run,mode=mode,trial=i,elapsed_s=elapsed,first_ms=cold,p50_ms=median(steady),
                        p95_ms=p95(steady),max_ms=max(steady),over500=sum(x>500 for x in steady),
                        ai_hz=20/elapsed,source_fps=240/elapsed,
                        cpu_s=d["process_cpu_ns"]/1e9,cpu_pc=100*d["process_cpu_ns"]/1e9/elapsed/M["logical"],
                        rss_max_mib=max(a[2] for a in d["rss_frame_call_bytes"])/2**20,
                        at640=sizes["640"],at960=sizes["960"],records=r["verified_records"],
                        duplicate=r["duplicate_alerts"],failures=r["save_failures"])
                group.append(row)
                trials.append(row)
            wall=sum(x["elapsed_s"] for x in group)
            prev=scores[run,mode]
            aggregate.append(dict(run=run,mode=mode,n=len(times),p50_ms=median(times),p95_ms=p95(times),
                    max_ms=max(times),worst_trial_p95_ms=max(a["p95_ms"] for a in group),
                    first_median_ms=median(x["first_ms"] for x in group),over500=sum(x>500 for x in times),
                    source_fps=720/wall,ai_hz=60/wall,
                    cpu_s_per_clip=sum(x["cpu_s"] for x in group)/len(group),
                    cpu_pc=sum(x["cpu_pc"]*x["elapsed_s"] for x in group)/wall,
                    rss_max_mib=max(x["rss_max_mib"] for x in group),
                    at640=counts["640"],at960=counts["960"],records=sum(x["records"] for x in group),
                    gt6_tp=prev["tp"],gt6_fp=prev["fp"],gt6_fn=prev["fn"],gt6_f1_pct=100*prev["f1"]))
    return aggregate,trials
def handoff(trials):
    # Only keep event IDs and run delimiters. No user profile paths from the runtime logs.
    path=ROOT/"artifacts/runs/bench_26_6_6/video.log"
    transcript=OUT/"events.txt"
    if not transcript.exists():
        lines=read(path).splitlines()
        kept=[line for line in lines if re.match(r"^(?:\[DEDUP\]|\[BẰNG CHỨNG #|B_\w+ (?:full|crop) \d )",line)]
        transcript.write_text("\n".join(kept)+"\n","utf8")
    saved=[]
    skipped=[]
    events={}
    for line in read(transcript).splitlines():
        if line.startswith("["):
            tid=int(re.search(r"ID #(\d+)",line)[1])
            (skipped if line.startswith("[DEDUP]") else saved).append(tid)
        else:
            run,mode,rep=line.split()[:3]
            events[run,mode,int(rep)]=(saved,skipped)
            saved,skipped=[],[]
    require(len(events)==24 and not saved and not skipped,"incomplete log")
    prior=csvrows(PREV/"objects.csv")
    rows=[]
    for x in trials:
        run,mode,i=x["run"],x["mode"],x["trial"]
        saved,skipped=events[run,mode,i]
        expected={int(r["track"]):r["result"] for r in prior if r["video"]=="videotesst2"
                  and r["model"]==run and r["mode"]==mode and r["alert_s"]}
        require(len(saved)==x["records"] and len(skipped)==x["duplicate"] and
                sorted(saved+skipped)==sorted(expected),(x,expected,saved,skipped))
        rows.append(dict(run=run,mode=mode,trial=i,alerts=len(expected),saved=len(saved),duplicate=len(skipped),
                    saved_ids=" ".join(map(str,saved)),dedup_ids=" ".join(map(str,skipped)),
                    dedup_prev_result=" ".join(expected[t] for t in skipped)))
    write_csv("handoff.csv",rows)
def main():
    require(len(M["images"])==137 and len(NAMES)==4,"inputs")
    a,b=detector()
    c,d=pipeline()
    handoff(d)
    for name,records in (("detector",a),("detector_trials",b),("pipeline",c),("pipeline_trials",d)):
        write_csv(name+".csv",records)
    print("OK 3288 images, 24 video runs, records",sum(x["records"] for x in c))
if __name__=="__main__":
    main()
