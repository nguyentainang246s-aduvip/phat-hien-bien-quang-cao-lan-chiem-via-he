"""Synthesize the 26.6.8 development snapshot. Run from project root, never select on test."""
from pathlib import Path
from statistics import median
import sys, csv, json, hashlib, math, io
import yaml

D=Path(__file__).resolve().parent
ROOT=D.parents[2]
P=D.parent/"muc_26_3"
B=D.parent/"muc_26_6_3/ket_qua_B_20261222"
CI,V,C,T=(D.parent/f"muc_26_6_{n}" for n in range(4,8))
sys.path.insert(0,str(P))
def check(ok,msg):
    if not ok:
        raise ValueError(str(msg))
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    return p.read_text("utf-8-sig")
def load(p):
    return json.loads(read(p))
def rows(p):
    return list(csv.DictReader(io.StringIO(read(p))))
def close(a,b):
    check(math.isclose(float(a),float(b),abs_tol=1e-10,rel_tol=1e-10),(a,b))
def js(x):
    return json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
def csvtext(data):
    s=io.StringIO()
    w=csv.DictWriter(s,list(data[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(data)
    return "\ufeff"+s.getvalue()
def one(items,**filters):
    selected=[r for r in items if all(r[k]==v for k,v in filters.items())]
    check(len(selected)==1,filters)
    return selected[0]
def compile_results():
    lock=load(P/"lock.json")["sha256"]
    revision=load(T/"revision.json")
    paths={}
    def bind(p,h):
        check(sha(p)==h,p)
        paths[p.resolve().relative_to(ROOT).as_posix()]=h
    bind(P/"lock.json",revision["lock_sha256"])
    for k,h in lock.items():
        if k=="src/tracking/tracker.py":
            check(h==revision["original"],h)
            h=revision["updated"]
        bind(ROOT/k,h)
    for folder,file,key in [(B,"kiem_chung.json","hashes"),(CI,"manifest.json","sha256")]:
        bind(folder/file,sha(folder/file))
        for name,h in load(folder/file)[key].items():
            bind(folder/name,h)
    for folder in (V,C,T):
        bind(folder/"SHA256SUMS",sha(folder/"SHA256SUMS"))
        for line in read(folder/"SHA256SUMS").splitlines():
            h,name=line.split("  ")
            bind(folder/name,h)
    import decision
    p=yaml.safe_load(read(P/"protocol.yaml"))
    ids=[r["id"] for r in p["runs"] if r["id"].startswith("B_")]
    check(len(ids)==4 and not p["video"]["primary_roi_crop"],ids)
    cpu=load(C/"raw/inputs.json")
    bind(ROOT/"models/best.onnx",cpu["files"]["models/best.onnx"])
    video=load(V/"results.json")
    rep=load(T/"replay.json")
    check(rep["inputs"]["tracker"]==revision["updated"] and len(rep["runs"])==104,"replay")
    runs=rows(B/"runs_B.csv")
    imgs=rows(B/"onnx_cpu.csv")
    export=rows(B/"valid_B.csv")
    scores=rows(V/"video_B.csv")
    details=rows(V/"objects.csv")
    det=rows(C/"detector.csv")
    pipe=rows(C/"pipeline.csv")
    comp=rows(T/"comparison.csv")
    training=load(B/"kiem_chung.json")["training"]
    boot=load(CI/"manifest.json")["data"]
    stat=rows(CI/"ci95_B.csv")
    check(len(stat)==12 and all(int(x["valid_samples"])==2000 for x in stat),"bootstrap")
    summaries={"A_ssdlite":dict(status="unavailable",reason="Chưa có kết quả nhóm A, tích hợp video hoặc phép đo Pi 4 trong bộ dữ liệu đã kiểm tra.")}
    evidence={}
    flat=[]
    for k in ids:
        train=one(runs,run=k)
        path=ROOT/cpu["models"][k]["path"]
        h=train["onnx_sha256"]
        bind(path,h)
        check(h==one(training,run=k)["onnx_sha256"]==boot[k]["onnx_sha256"]==
              video["meta"]["models"][k]["sha"]==cpu["models"][k]["sha"] and train["status"]=="VERIFIED",k)
        im,dt,vi,pi,reg,tr={},{},{},{},{},{}
        da,dr=[],[]
        for size in ("640","960"):
            a=im[size]=one(imgs,run=k,size=size)
            b=dt[size]=one(det,run=k,size=size)
            pt=one(export,run=k,size=size,backend="pt")
            on=one(export,run=k,size=size,backend="onnx")
            check(on["passed"]=="True" and int(a["small_gt"])==89 and int(b["n"])==411,k)
            close(b["onnx_mib"],path.stat().st_size/2**20)
            close(b["ap_pct"],100*float(a["ap"]))
            close(a["small_recall"],int(a["small_tp"])/89)
            for metric,target in (("ap",da),("small_recall",dr)):
                diff=abs(float(pt[metric])-float(on[metric]))
                close(diff,on["delta_"+metric])
                target.append(diff)
            check(int(a["tp"])+int(a["fn"])==395,k)
        for mode in ("full","crop"):
            a=vi[mode]=one(scores,model=k,mode=mode)
            b=pi[mode]=one(pipe,run=k,mode=mode)
            reg[mode]=one(rows(V/"regression.csv"),model=k,mode=mode)
            tr[mode]=one(rows(V/"truck.csv"),model=k,mode=mode)
            sub=[r for r in details if r["model"]==k and r["mode"]==mode]
            clips={t["video"] for t in sub}
            check(len(clips)==6,k)
            for clip in clips:
                replay=rep["runs"][f"{mode}/{k}/{clip}"]
                check(replay["steps"]==20 and replay["sessions"]==1 and replay["trace_sha"]==replay["reference_trace_sha"],clip)
            for val in ("tp","fp","fn","tn"):
                check(sum(x["result"]==val.upper() for x in sub)==int(a[val]),(k,val))
            tp,fp,fn=[int(a[v]) for v in ("tp","fp","fn")]
            check(tp+fn==43 and int(a["tn"])==2,k)
            close(a["f1"],2*tp/(2*tp+fp+fn))
            close(b["gt6_f1_pct"],100*float(a["f1"]))
        bench=[r for r in comp if r["model"]==k and r["mode"]=="full"]
        check(len(bench)==3 and all(r["before_sessions"]=="2" and r["after_sessions"]=="1" for r in bench),k)
        times={tag:median(float(r[tag+"_startup_ms"]) for r in bench) for tag in ("before","after")}
        # Development evidence exists. No machine runs can be substituted for missing Pi runs.
        summaries[k]=dict(status="measured",split="valid",integrated=True,six_clips_checked=True,
            valid_ap=float(im["640"]["ap"]),valid_small_recall=float(im["640"]["small_recall"]),
            video_f1=float(vi["full"]["f1"]),truck_fp=max(int(r["truck_confirmed"]) for r in tr.values()),
            max_abs_delta_ap=max(da),max_abs_delta_small_recall=max(dr),pi_runs=[])
        check(max(da)<=p["export"]["max_abs_delta_ap"] and max(dr)<=p["export"]["max_abs_delta_small_recall"],k)
        evidence[k]=dict(train=train,images=im,detector=dt,video=vi,pipeline=pi,regression=reg,truck=tr,startup_ms=times)
        for size in im:
            flat.append(dict(run=k,onnx_sha256=h,size=size,epochs=train["epochs"],best=train["best"],train_min=train["minutes"],
                **{j:im[size][j] for j in ("ap","ap50","precision","recall","f1","small_tp","small_gt","small_recall","negative_fp_images")},
                **{j:dt[size][j] for j in ("onnx_mib","onnx_ms_p50","total_ms_p50","total_ms_p95","detector_fps","cpu_pc","rss_max_mib")}))
    pair=[]
    for k in ids:
        for j in ids[ids.index(k)+1:]:
            def hit(run):
                return {r["ref"] for r in details if r["model"]==run and r["mode"]=="full" and r["result"]=="TP"}
            a,b=hit(k),hit(j)
            pair.append(dict(left=k,right=j,both=len(a&b),only_left=" ".join(sorted(a-b)),only_right=" ".join(sorted(b-a)),neither=43-len(a|b)))
    rank=sorted(ids,key=lambda k:tuple(-summaries[k][v] for v in ("video_f1","valid_small_recall","valid_ap")))
    choice=decision.choose(p,summaries)
    check(choice is None and not any(decision.eligible(p,v) for v in summaries.values()),"unexpected decision")
    check(rank==["B_12n","B_v8n","B_11n","B_26n"],"review interpretation")
    selection=dict(scope="development_snapshot_26.6.8",control_only={"A_26n":"Chưa có số liệu đối chứng 320."},
        development_order_before_pi=rank,selected_for_deployment=choice,
        eligible={k:decision.eligible(p,summaries[k]) for k in p["selection"]["deployable_runs"]},
        summaries=summaries,ranking=p["selection"]["ranking"],edge=p["edge"])
    return {"sources.json":js(paths),"selection.json":js(selection),"images.csv":csvtext(flat),
            "paired_video.csv":csvtext(pair),"evidence.json":js(dict(models=evidence,ci=stat))}

if __name__=="__main__":
    for name,s in compile_results().items():
        path=D/name
        if sys.argv[1:]==["--check"]:
            check(path.read_bytes()==s.encode("utf8"),name)
        else:
            path.write_bytes(s.encode("utf8"))
        print("OK",name)
