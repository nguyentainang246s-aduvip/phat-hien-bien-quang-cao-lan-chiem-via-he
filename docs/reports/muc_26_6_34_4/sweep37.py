"""Single-factor motion sweep with exact input timestamps and independent credit checks."""
import sys, json, gzip
from pathlib import Path
from collections import defaultdict,Counter
from contextlib import redirect_stdout,nullcontext
from io import StringIO
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/"muc_26_6_34_1"
sys.path.insert(0,str(PRIOR))
from replay34 import load,FrameClock,v,check,read,sha,scoring,MODELS,RATES,PRE
from sweep34 import assert_baseline
from capture34 import inputs,save,ROOT
PLAN=read(HERE/"plan.json")
V=PLAN["variants"]
HIST=defaultdict(dict)

def check_motion(verifier,name):
    actual=dict(PLAN["baseline"],**V[name])
    mf=verifier.motion_filter
    for k,val in actual.items():
        if k=="enabled":
            check(verifier.require_stationary==val,k)
        else:
            check(getattr(mf,"window_seconds" if k=="stationary_window_seconds" else k)==val,k)
    check(verifier.confirm_seconds==3 and verifier.max_observation_gap_seconds==1.5
          and verifier.min_observation_ratio==.75,"temporal drift")


def detail(verifier,refs,tracks,frame,head,out):
    measure=scoring.measure
    boxes={r["key"]:measure.position(r,frame["f"]) for r in refs}
    boxes={k:b for k,b in boxes.items() if b is not None}
    active={}
    for t in tracks:
        if t["coast"] or t["id"]<=0:
            continue
        ref,score=measure.allocate(t["b"],boxes)
        if ref and score>active.get(ref,(0,))[0]:
            active[ref]=(score,t)
    for ref,(score,t) in active.items():
        mf=verifier.motion_filter
        m=mf.estimate_motion(t["id"])
        check(m["is_moving"]==t["moving"],"moving")
        if t["moving"] and t["spatial"]:
            check(not t["alert"] and t["sec"]==0,"moving alarm")
        if t["alert"]:
            check(not verifier.require_stationary or m["is_stationary"],"not stationary")
        if ref not in ("02.M","V2_OBJ_7","03.1","07.X1") and not t["moving"]:
            continue
        out.append(dict(**head,ref=ref,frame=frame["f"],time=frame["t"],track=t["id"],box=t["b"],
            spatial=t["spatial"],filter=m["status"] if verifier.require_stationary else "OFF",
            velocity=m["velocity_px_s"],distance=m["displacement_px"],limit=m["effective_threshold"],
            stationary=m["stationary_duration"],seconds=t["sec"],state=t["state"],alert=t["alert"]))


def replay(m, key, hz, name, variant, samples, base):
    case, path = m["cases"][name], m["models"][key]["path"]
    ev = v.ev
    cfg = ev.load_settings()
    check(cfg["temporal"]["min_avg_confidence"] == .40, "production gate changed")
    cfg["performance"]["frame_skip"] = v.RATES[hz]
    cfg["enhancements"]["roi_crop"]["enabled"] = False
    cfg["requested_model"] = path
    motion=cfg["enhancements"]["motion_filter"]
    check(all(motion[f]==x for f,x in PLAN["baseline"].items()),"baseline")
    motion.update(V[variant])
    refs=scoring.references(name)
    motion_rows=[]
    stats=Counter()
    history=[]
    clock = FrameClock(case, base["trace"], samples, base["result"])
    trace, diag, averages = [], {}, {}
    process = v.TemporalVerifier.process_frame

    def track(self, frame):
        f = base["trace"][len(trace)]
        check(f["f"] == frame, "frame skip")
        self.last_infer_imgsz = f["size"]
        self.last_lowlight_applied = f["clahe"]
        self.last_roi_crop = f["crop"]
        return samples[len(trace)][1]

    def verify(self, objects, checker, polygons, current_timestamp):
        step = len(trace)
        f = base["trace"][step]
        check(self.min_avg_confidence == .4 and self.source_fps == hz
              and current_timestamp == samples[step][0], "replay clock")
        check_motion(self,variant)
        prev={i:(r["observed_seconds"],r["count"],r["last_viol_frame"]) for i,r in self.track_records.items()}
        verified = process(self, objects, checker, polygons, current_timestamp=current_timestamp)
        tracks = [v.track_data(t) for t in verified]
        for t, old in zip(tracks, f["tracks"], strict=True):
            check(all(t[k] == old[k] for k in ("id","c","coast","b","ratio","spatial","inside")), "input drift")
            tid=t["id"]
            rec=self.track_records.get(tid,{})
            if t["coast"]:
                stats["coast"]+=1
                check(not t["alert"] and rec.get("observed_seconds",0)<=prev.get(tid,(0,))[0]
                      and rec.get("count",0)<=prev.get(tid,(0,0))[1],"coast credit")
            if t["alert"]:
                check(rec["observed_seconds"]+1e-9>=self.confirm_seconds and self._confirm_threshold_reached(rec),
                      "premature")
            if t["alert"]:
                values = [c for _,c in self.track_records[t["id"]]["viol_confs"]]
                avg = sum(values)/len(values)
                check(avg >= .40 and not t["coast"] and t["id"] > 0, "invalid alert")
                averages[name,f["f"],t["id"]] = (avg, len(values), current_timestamp)
        for tid,rec in self.track_records.items():
            sec,count,last=prev.get(tid,(0,0,None))
            if rec["last_viol_frame"]!=self.current_frame_index:
                check(rec["observed_seconds"]<=sec,"unseen credit")
            elif last!=self.current_frame_index-1:
                if last is not None:
                    stats["returns"]+=1
                    stats["kept" if rec["observed_seconds"]>0 else "restarted"]+=1
                check(rec["observed_seconds"]<=sec,"gap credit")
            else:
                check(rec["observed_seconds"]<=sec+1/hz+1e-9,"excess credit")
        detail(self,refs,tracks,f,dict(model=key,hz=hz,scene=name),motion_rows)
        history.append([[x["id"],x["sec"],x["state"],x["alert"],x["coast"],x["b"],x["moving"]] for x in tracks])
        trace.append(dict(f, tracks=tracks))
        return verified

    with patch.object(ev, "open_video", lambda _: nullcontext(clock)), \
         patch.object(v.tracking, "YOLO", lambda _: object()), \
         patch.object(v.tracking.ObjectTracker, "track", track), \
         patch.object(v.TemporalVerifier, "process_frame", verify), redirect_stdout(StringIO()):
        result = ev.evaluate_single_video(case["video"], case["roi"], model_path=path,
                                          cfg=cfg, crop_dir=None, diagnostics=diag)
    check(result["configuration"] == dict(base["result"]["configuration"], **{("require_stationary" if k=="enabled" else k):x for k,x in V[variant].items() if k in ("enabled","max_displacement_pixels","stationary_window_seconds")}),
          "more than one setting changed")
    check(len(trace) == len(samples) and len(averages) == len(diag["alerts"]), "step count")
    if variant == "base":
        check(trace == base["trace"], (key,hz,name,"status"))
        for field in ("alerts","first_confirmed_frame","observed_boxes","coasted_boxes","tracker_imgsz_counts"):
            check(json.loads(json.dumps(diag[field])) == base["diag"][field], (name,field))
        for field in ("tracks","inference_times","confirmed_count","suspected_count","normal_count"):
            check(json.loads(json.dumps(result[field])) == base["result"][field], (name,field))
    # Timing statistics from replay never leave this script.
    return dict(result=result, diag=diag, trace=trace,stats=stats,history=history,motion=motion_rows), averages


def evaluate(m, key, hz, variant, samples, bases):
    runs, averages, tables = {}, {}, defaultdict(list)
    for name in m["cases"]:
        tag = f"{key}/{hz}/{name}"
        runs[name], details = replay(m, key, hz, name, variant, samples[tag], bases[tag])
        averages.update(details)
    with patch.object(scoring, "load_run", lambda out,meta,k,r,n: runs[n]):
        scoring.evaluate(None, m, key, hz, tables)
    for r in tables["events"]:
        avg, count, pts = averages[r["scene"],r["frame"],r["track"]]
        r.update(mean_at_alert=avg, samples_at_alert=count, verifier_time=pts)
    for name,x in runs.items():
        tables["motion"].extend(x["motion"])
        tables["credits"].append(dict(model=key,hz=hz,scene=name,
            **{f:x["stats"][f] for f in ("coast","returns","kept","restarted")}))
        HIST[variant][f"{key}/{hz}/{name}"]=x["history"]
    return {k:[dict(variant=variant, **x) for x in tables[k]]
            for k in ("gt","regression","official","items","events","truck","credits","timeline","motion")}

def run():
    v.cv2.setNumThreads(1)
    m,samples,bases=load()
    check(all(len(x)==1 for n,x in V.items() if n!="base"),"not isolated")
    out=defaultdict(list)
    for name in V:
        batch=defaultdict(list)
        for key in MODELS:
            for hz in RATES:
                for label,rows in evaluate(m,key,hz,name,samples,bases).items():
                    batch[label].extend(rows)
        for label,rows in batch.items():
            if name=="base" and label not in ("credits","motion"):
                assert_baseline(label,rows)
            out[label].extend(rows)
        if name==list(V)[-1]:
            for label in out:
                scoring.csv_write(HERE/(label+".csv"),out[label])
        print(name,[(r["tp"],r["fp"]) for r in batch["gt"]],
            [r["confirmed_after_s"] for r in batch["truck"]],flush=True)
    check(inputs()==m,"source changed")
    hist=HERE/"history.json.gz"
    hist.write_bytes(gzip.compress(json.dumps(HIST,separators=(",",":")).encode(),mtime=0))
    save(HERE/"proof.json",dict(runs=len(V)*104,steps=len(V)*5120,inputs=sha(PRE/"checksums.json"),
        prior={n:sha(PRIOR/n) for n in ("capture.json","tracker_inputs.json.gz","replay34.py","sweep34.py","capture34.py")},
        files={p.name:sha(p) for p in [hist,HERE/"plan.json",Path(__file__),*(HERE/(k+".csv") for k in out)]}))


if __name__=="__main__":
    run()