"""One independent evaluation per video, model and crop mode. Run from project root."""
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
import gc
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
WORK=ROOT/"artifacts/runs/eval_26_6_5"
os.environ.update(YOLO_OFFLINE="true",YOLO_AUTOINSTALL="false",YOLO_CONFIG_DIR=str(WORK/"settings"))
sys.path[:0]=[str(ROOT/"src"),str(HERE.parent/"muc_13_5"),str(ROOT)]
import cv2
import numpy as np
import onnxruntime as ort
from evaluation import evaluate_videos as ev
from frozen_gt import reference,LABEL_FILE
from run_ab import Observations,track_data
from tracking.verifier import TemporalVerifier

def read(f):
    return json.loads(Path(f).read_text("utf-8-sig"))

def save(f,data):
    def conv(x):
        if isinstance(x,np.generic):
            return x.item()
        raise TypeError(type(x))
    f.parent.mkdir(parents=True,exist_ok=True)
    tmp=f.with_suffix(".part")
    tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,default=conv),"utf8")
    tmp.replace(f)

def sha(f):
    with Path(f).open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

def check(ok,why):
    if not ok:
        raise ValueError(str(why))

def inputs():
    check(Path.cwd()==ROOT and __debug__,"Run from root, without -O")
    lock=read(HERE.parent/"muc_26_3/lock.json")["sha256"]
    for name,h in lock.items():
        check(sha(name)==h,name)
    videos,_=reference()
    src=read(LABEL_FILE)["video_sources"]
    cases={v["video_id"]:dict(video=v["video_path"],roi=v["roi_path"],sha=v["sha256"],
         roi_sha=src[v["video_id"]]["roi_sha256"],frames=src[v["video_id"]]["total_frames"],
         **{k:src[v["video_id"]][k] for k in ("width","height","fps")},role="gt") for v in videos}
    for c in read(HERE.parent/"muc_13_4/inputs.json")["cases"]:
        cases["S%02d"%c["scene"]]=dict(c,role="regression")
    check(len(cases)==13 and len(videos)==6,"Clip count")
    for name,c in cases.items():
        check(sha(c["video"])==c["sha"] and sha(c["roi"])==c["roi_sha"] and c["fps"]==24,name)
    models={}
    for s in read(HERE.parent/"muc_26_6_3/ket_qua_B_20261222/kiem_chung.json")["training"]:
        path=Path("artifacts/runs/check_B_20261222_162428/inbox")/s["path"]/s["directory"]/"best.onnx"
        check(s["status"]=="VERIFIED" and sha(path)==s["onnx_sha256"],s["run"])
        models[s["run"]]=dict(path=path.as_posix(),sha=sha(path))
    check(list(models)==["B_v8n","B_11n","B_12n","B_26n"],"Model count")
    for f in ("models/best.onnx","src/tracking/session_bytetrack.py","src/tracking/roi_crop.py",
              "src/tracking/verifier.py","src/tracking/motion_filter.py","src/violation/checker.py",
              "src/evaluation/evaluate_videos.py","src/utils/config_loader.py","src/roi/geometry.py",
              "docs/reports/muc_13_5/measure.py","docs/reports/muc_13_5/run_ab.py",
              "docs/reports/muc_13_5/references.json","docs/reports/muc_13_4/anchors.json","main.py"):
        lock[f]=sha(f)
    return dict(cases=cases,models=models,inputs=lock,script=sha(__file__),
                versions={name:version(name) for name in ("ultralytics","onnxruntime","torch","numpy","scipy")})

def clip(case,model,crop):
    cfg=ev.load_settings()
    cfg["performance"]["frame_skip"]=11
    cfg["enhancements"]["roi_crop"]["enabled"]=crop
    cfg["requested_model"]=model
    diag,trace,actual={},[],[]
    build=ev.build_tracker_from_settings
    process=TemporalVerifier.process_frame
    original_run=ort.InferenceSession.run
    def record_run(session,outputs,feed,*a,**kw):
        x=next(iter(feed.values()))
        check(session.get_providers()==["CPUExecutionProvider"],session.get_providers())
        actual.append(list(x.shape))
        return original_run(session,outputs,feed,*a,**kw)
    def observe(*a,**kw):
        nonlocal tracker,watch
        tracker=build(*a,**kw)
        watch=Observations(tracker.model)
        watch.shape=(case["height"],case["width"])
        return tracker
    def report(verifier,*a,**kw):
        objects=process(verifier,*a,**kw)
        check(watch.raw is not None and watch.byte is not None,"missing observations")
        shape=actual[-1]
        check(max(shape[-2:])==tracker.last_infer_imgsz,shape)
        trace.append(dict(f=1+12*len(trace),t=len(trace)/2,size=tracker.last_infer_imgsz,
            shape=shape,clahe=tracker.last_lowlight_applied,crop=tracker.last_roi_crop,
            raw=watch.raw,byte=watch.byte,tracks=[track_data(x) for x in objects]))
        watch.raw=watch.byte=None
        return objects
    tracker=watch=None
    with patch.object(ev,"build_tracker_from_settings",observe),patch.object(TemporalVerifier,"process_frame",report), \
         patch.object(ort.InferenceSession,"run",record_run):
        result=ev.evaluate_single_video(case["video"],case["roi"],cfg=cfg,model_path=model,
                                        crop_dir=None,diagnostics=diag)
    c=result["configuration"]
    expected=dict(model=model,frame_skip=11,device="cpu",imgsz=640,confirm_imgsz=960,activation_conf=.22,
                  retention_conf=.08,overlap_threshold=.30,ground_contact_rule=True,confirm_seconds=3.,
                  min_observation_ratio=.75,cooldown_seconds=60.,roi_crop_enabled=crop,roi_crop_padding_ratio=.08)
    check(all(c[k]==v for k,v in expected.items()),c)
    check(result["total_frames"]==case["frames"] and result["roi_sha256"]==case["roi_sha"],case)
    check(diag["multiscale_active_at_end"] and len(trace)==diag["inference_count"]==len(range(0,case["frames"],12)),diag)
    check(set(diag["tracker_imgsz_counts"])<={"640","960"} and diag["roi_crop_count"] in (0,len(trace)),diag)
    check(all(t["size"] in (640,960) for t in trace),"imgsz")
    return dict(result=result,diag=diag,trace=trace,ort_calls=len(actual))

def main():
    cv2.setNumThreads(1)
    meta=inputs()
    print(meta["versions"],flush=True)
    key=hashlib.sha256(json.dumps(meta,sort_keys=True).encode()).hexdigest()
    save(WORK/"inputs.json",meta)
    hashes={}
    for mode in ("full","crop"):
        for run,model in meta["models"].items():
            for name,case in meta["cases"].items():
                tag=f"{mode}/{run}/{name}"
                path=WORK/(tag+".json")
                if path.exists() and read(path).get("input_key")==key:
                    print("Reuse",tag)
                else:
                    with (WORK/"engine.log").open("a",encoding="utf8") as log,redirect_stdout(log):
                        data=clip(case,model["path"],mode=="crop")
                    save(path,dict(input_key=key,tag=tag,**data))
                    d=data["diag"]
                    print(tag,d["tracker_imgsz_counts"],"crop",d["roi_crop_count"],"alerts",len(d["alerts"]),flush=True)
                    gc.collect()
                hashes[tag]=sha(path)
    check(inputs()==meta and len(hashes)==104,"Input drift")
    save(WORK/"index.json",dict(input_key=key,files=hashes))
    print("OK",len(hashes))

if __name__=="__main__":
    main()
