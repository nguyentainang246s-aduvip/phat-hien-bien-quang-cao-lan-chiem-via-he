"""Compare actual tracker construction and first track on CPU. Run from project root."""
from pathlib import Path
import sys, subprocess, os, time, traceback, weakref
from unittest.mock import patch
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/"muc_26_6_6"))
from bench import OUT, ROOT, setup, sha, load, save, require, now

TRACKER="src/tracking/tracker.py"
META=load(OUT/"inputs.json")
def inputs():
    for name,h in META["files"].items():
        if name!=TRACKER:
            require(sha(name)==h,name)
    for k in ("video","roi"):
        require(sha(META["video"][k])==META["video"]["sha" if k=="video" else "roi_sha"],k)
    return {k:sha(k) for k in [TRACKER,"docs/reports/muc_26_6_7/measure.py",
                              "docs/reports/muc_26_6_6/raw/inputs.json","src/evidence/recorder.py",
                              "src/database/db.py","src/evidence/saver.py"]}
def one(stage,key,mode,rep):
    setup()
    import cv2, psutil, onnxruntime as ort
    from deploy.pi4 import benchmark_pi4 as bp
    from tracking.tracker import ObjectTracker
    from tracking.verifier import TemporalVerifier
    config=bp.load_settings()
    crop=mode=="crop"
    config["enhancements"]["roi_crop"]["enabled"]=crop
    config["performance"]["frame_skip"]=11
    model=META["models"][key]
    require(sha(model["path"])==model["sha"],key)
    config["detector"]["onnx_path"]=model["path"]
    clip=META["video"]
    p=psutil.Process()
    rss=lambda:p.memory_info().rss/2**20
    clock=time.perf_counter_ns
    sessions=[]
    refs=[]
    trace=[]
    times={}
    phase="init"
    init=ort.InferenceSession.__init__
    run=ort.InferenceSession.run
    build=bp.build_tracker_from_settings
    track=ObjectTracker.track
    process=TemporalVerifier.process_frame
    def create(self,path,sess_options=None,*a,**kw):
        opts=sess_options if sess_options is not None else ort.SessionOptions()
        opts.intra_op_num_threads=4
        opts.inter_op_num_threads=1
        stack=[f"{Path(x.filename).name}:{x.lineno} {x.name}" for x in traceback.extract_stack(limit=18)[:-1]]
        before=rss()
        t=clock()
        init(self,path,opts,*a,**kw)
        ms=(clock()-t)/1e6
        after=rss()
        require(os.path.samefile(path,model["path"]) and self.get_providers()==["CPUExecutionProvider"],path)
        refs.append(weakref.ref(self))
        sessions.append(dict(phase=phase,stack=stack,init_ms=ms,rss_before=before,rss_after=after,
                             calls=0,threads=self.get_session_options().intra_op_num_threads,
                             providers=self.get_providers()))
    def invoke(self,*a,**kw):
        idx=next(i for i,ref in enumerate(refs) if ref() is self)
        sessions[idx]["calls"]+=1
        return run(self,*a,**kw)
    def construct(*args,**kwargs):
        nonlocal phase
        phase="build"
        times["rss_before"]=rss()
        t=clock()
        tracker=build(*args,**kwargs)
        times["build_ms"]=(clock()-t)/1e6
        times["rss_built"]=rss()
        phase="waiting"
        return tracker
    def observe(self,*args,**kwargs):
        nonlocal phase
        phase="track"
        t=clock()
        objects=track(self,*args,**kwargs)
        ms=(clock()-t)/1e6
        if not trace:
            times["first_track_ms"]=ms
        trace.append(dict(ms=ms,rss=rss(),size=self.last_infer_imgsz,objects=[
           [int(o["track_id"]),list(map(int,o["box"])),float(o["conf"]),int(o["class_id"]),
            o["class_name"],bool(o.get("is_coasted",False))] for o in objects]))
        phase="frame"
        return objects
    def verify(self,*args,**kwargs):
        items=process(self,*args,**kwargs)
        trace[-1]["verified"]=[[int(o["track_id"]),str(o["temporal_status"]),float(o["violation_seconds"]),
                                bool(o["is_new_alert"])] for o in items]
        return items
    data=dict(stage=stage,run=key,mode=mode,trial=rep,files=inputs(),model_sha=model["sha"],
              started=now(),pid=p.pid,providers=["CPUExecutionProvider"],ort=ort.__version__)
    with patch.object(ort.InferenceSession,"__init__",create),patch.object(ort.InferenceSession,"run",invoke), \
         patch.object(bp,"build_tracker_from_settings",construct),patch.object(ObjectTracker,"track",observe), \
         patch.object(TemporalVerifier,"process_frame",verify):
        report=bp.benchmark_profile(clip["video"],clip["roi"],model["path"],config,"local",640,11,
                                    max_frames=240,duration=None,pi4=False)
    require(len(trace)==20 and report["frames_processed"]==240 and report["save_failures"]==0,report)
    require(report["verified_records"]==report["confirmed_alerts_saved"]>0,report)
    times["startup_ms"]=times["build_ms"]+times["first_track_ms"]
    data.update(ended=now(),sessions=sessions,times=times,trace=trace,report=report)
    save(D/"raw"/stage/f"{key}_{mode}_{rep}.json",data)
    print(stage,key,mode,rep,[s["calls"] for s in sessions],round(times["startup_ms"],1),flush=True)

def launch(stage):
    files=inputs()
    require((stage=="before")==(files[TRACKER]==META["files"][TRACKER]),"wrong version")
    entries=list(META["models"])
    for rep in (1,2,3):
        for k in entries[rep-1:]+entries[:rep-1]:
            for mode in (("full","crop") if rep==1 else ("full",)):
                dest=D/"raw"/stage/f"{k}_{mode}_{rep}.json"
                if dest.exists():
                    require(load(dest)["files"]==files,dest)
                    continue
                subprocess.run([sys.executable,"-B","-X","utf8",__file__,stage,k,mode,str(rep)],check=True)
    require(files==inputs(),"changed inputs")
if __name__=="__main__":
    stage=sys.argv[1]
    require(stage in ("before","after"),stage)
    if len(sys.argv)==2:
        launch(stage)
    else:
        one(stage,sys.argv[2],sys.argv[3],int(sys.argv[4]))
