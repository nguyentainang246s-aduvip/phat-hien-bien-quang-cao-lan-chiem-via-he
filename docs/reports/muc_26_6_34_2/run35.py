"""26.6.34.2 · Replay detections through real ByteTrack, tracker and evaluator."""
import sys, json, gzip
from pathlib import Path
from collections import defaultdict
from contextlib import nullcontext, redirect_stdout
from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"muc_26_6_34_1"))
from replay34 import v, load, FrameClock, scoring, MODELS, RATES, PRE, check, read, sha
from sweep34 import assert_baseline
from capture34 import inputs, save, ROOT
import yaml
from ultralytics.trackers import byte_tracker
from ultralytics.trackers.utils import matching

PLAN=read(HERE/"plan.json")
VAR=PLAN["variants"]
CFG=Path("configs/bytetrack_custom.yaml")
WORK=ROOT/"artifacts/runs/sweep_26_6_34_2"
real_yolo=v.tracking.YOLO
models={}
extra={}


def config(name):
    return str(CFG if name=="base" else (HERE/(name+".yaml")).relative_to(ROOT))


def alternate(case,path,idx,size,kwargs,tracker):
    # A new association can change the 640/960 schedule. Never reuse a wrong-size detection.
    key=f'{path}/{case["video"]}/{idx}/{size}'
    if key not in extra:
        if path not in models:
            models[path]=real_yolo(path)
        with original_open(case["video"]) as video:
            for _ in range(idx):
                ok,frame=video.read()
                check(ok,key)
        src=original_light(tracker,frame)
        pred=models[path].predict(source=src,batch=1,mode="predict",**kwargs)[0]
        extra[key]=pred.boxes.data.cpu().tolist()
    return extra[key]


original_open=v.ev.open_video
original_light=v.tracking.ObjectTracker.preprocess_lowlight


def run(case,path,key,hz,base,samples,name):
    ev=v.ev
    cfg=ev.load_settings()
    cfg["performance"]["frame_skip"]=v.RATES[hz]
    cfg["enhancements"]["roi_crop"]["enabled"]=False
    cfg["requested_model"]=path
    cfg["tracking"]["tracker_config"]=config(name)
    trace,diag=[],{}
    clock=FrameClock(case,base["trace"],samples,base["result"])
    process=v.TemporalVerifier.process_frame
    frame=v.np.zeros((case["height"],case["width"],3),dtype=v.np.uint8)
    p=SimpleNamespace(dataset=SimpleNamespace(bs=1,mode="image"),save_dir=Path("."),
                      args=SimpleNamespace(task="detect",tracker=config(name)))
    fake=SimpleNamespace(predictor=p,names={0:"bien-quang-cao"})
    changed=[]
    history=[]
    def preprocess(self,idx):
        self.last_lowlight_applied=base["trace"][len(trace)]["clahe"]
        return idx

    def track(self,source,persist,tracker,**kw):
        f=base["trace"][len(trace)]
        check(f["f"]==source and persist and kw["conf"]==.08 and tracker==config(name),"schedule")
        if f["size"]!=kw["imgsz"]:
            changed.append(source)
            raw=alternate(case,path,source,kw["imgsz"],kw,self)
        else:
            raw=f["raw"]
        v.tracking.start_session_tracker(p)
        boxes=v.torch.tensor(raw,dtype=v.torch.float32).reshape(-1,6)
        p.results=[v.Results(frame,path="frame.jpg",names=fake.names,boxes=boxes)]
        v.on_predict_postprocess_end(p,persist=True)
        res=p.results[0].boxes
        byte=res.data.cpu().tolist() if res.id is not None else []
        trace.append(dict(f,raw=raw,byte=byte,size=kw["imgsz"],shape=None,tracks=[]))
        if name=="base":
            check(byte==f["byte"],(key,source,"byte"))
        return p.results

    def verify(self,objs,checker,polygons,**kw):
        i=len(trace)-1
        if name=="base":
            check(json.loads(json.dumps(objs))==samples[i][1],(key,hz,i,"tracker"))
        results=process(self,objs,checker,polygons,**kw)
        tracks=[v.track_data(t) for t in results]
        trace[-1]["tracks"]=tracks
        if name=="base":
            check(tracks==base["trace"][i]["tracks"],(key,hz,i,"verifier"))
        history.append([[x["id"],x["b"],x["c"],x["coast"],x["state"],x["sec"],x["alert"]] for x in tracks])
        return results

    with patch.object(ev,"open_video",lambda _:nullcontext(clock)), \
         patch.object(v.tracking,"YOLO",lambda _:fake), \
         patch.object(v.tracking.ObjectTracker,"preprocess_lowlight",preprocess), \
         patch.object(v.tracking.ObjectTracker,"_track_view",track), \
         patch.object(v.TemporalVerifier,"process_frame",verify), redirect_stdout(StringIO()):
        r=ev.evaluate_single_video(case["video"],case["roi"],model_path=path,cfg=cfg,crop_dir=None,diagnostics=diag)
    check(r["configuration"]==dict(base["result"]["configuration"],tracker_config=config(name))
          and r["configuration"]["min_avg_confidence"]==.4 and len(trace)==len(samples),"config")
    return dict(result=r,trace=trace,diag=diag),dict(history=history,changed=changed)


def main():
    v.cv2.setNumThreads(1)
    v.torch.set_num_threads(1)
    m,samples,bases=load()
    orig=yaml.safe_load(CFG.read_text("utf8"))
    for name,mods in VAR.items():
        if name!="base":
            check(len(mods)==1 and set(mods)<=set(orig),name)
            Path(config(name)).write_text(yaml.safe_dump(dict(orig,**mods),sort_keys=False),"utf8")
    out=defaultdict(list)
    snapshots={}
    for name in VAR:
        batch=defaultdict(list)
        snapshots[name]={}
        for key in MODELS:
            for hz in RATES:
                runs={}
                for n,case in m["cases"].items():
                    tag=f"{key}/{hz}/{n}"
                    runs[n],snap=run(case,m["models"][key]["path"],key,hz,bases[tag],samples[tag],name)
                    snapshots[name][tag]=snap
                with patch.object(scoring,"load_run",lambda *args:runs[args[-1]]):
                    scoring.evaluate(None,m,key,hz,batch)
        for label in ("gt","regression","truck","events","official","items"):
            if name=="base":
                assert_baseline(label,batch[label])
            out[label].extend(dict(variant=name,**r) for r in batch[label])
        print(name,[(r["tp"],r["fp"],r["live"],r["switches"]) for r in batch["gt"]],
              "scale changes",sum(len(r["changed"]) for r in snapshots[name].values()),flush=True)
        for label,rows in out.items():
            scoring.csv_write(HERE/(label+".csv"),rows)
    check(inputs()==m,"source drift")
    save(HERE/"alternate.json",extra)
    dst=HERE/"tracks.json.gz"
    dst.write_bytes(gzip.compress(json.dumps(snapshots,separators=(",",":")).encode(),mtime=0))
    save(HERE/"proof.json",dict(variants=len(VAR),runs=len(VAR)*len(bases),steps=len(VAR)*5120,
         inputs=sha(PRE/"checksums.json"),capture=sha(HERE.parent/"muc_26_6_34_1/capture.json"),
         modules={x.__name__:sha(Path(x.__file__)) for x in (byte_tracker,matching,scoring,v)},
         outputs={p.name:sha(p) for p in [HERE/"run35.py",HERE/"plan.json",dst,HERE/"alternate.json",
                  *(Path(config(n)) for n in VAR if n!="base"),*(HERE/(k+".csv") for k in out)]}))


if __name__=="__main__":
    main()