"""26.6.26 · Offline evaluation of 26.6.25 ONNX packs. Run at the project root."""
import argparse
import gc
import hashlib
import json
import os
import platform
import sys
from collections import defaultdict
from contextlib import ExitStack, redirect_stdout
from importlib.metadata import version
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
REPORTS=HERE.parent
GT=Path("configs/ground_truth/v1.1/labels.json")
REG=REPORTS/"muc_13_4/inputs.json"
RATES={8:2,2:11}
os.environ.update(YOLO_OFFLINE="true",YOLO_AUTOINSTALL="false",MPLBACKEND="Agg")
os.environ.setdefault("YOLO_CONFIG_DIR",str(ROOT/"artifacts/runs/video26_settings"))
sys.path[:0]=[str(ROOT/"src"),str(ROOT),str(REPORTS/"muc_13_5"),str(REPORTS/"muc_26_6_25")]
import cv2
import numpy as np
import onnxruntime as ort
import torch
from ultralytics.engine.results import Results
from ultralytics.trackers.track import on_predict_postprocess_end
from evaluation import evaluate_videos as ev
from tracking import tracker as tracking
from tracking.verifier import TemporalVerifier
from run_ab import Observations,track_data
import bench
import prepare
from bench import check,sha,read

# Only load the preprocessing code generated from trusted local 26.6.23 sources.
runtime={}
exec(prepare.runtime(),runtime)
letterbox=runtime["letterbox"]


def save(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    def convert(x):
        if isinstance(x,np.generic):
            return x.item()
        raise TypeError(type(x))
    tmp=path.with_suffix(".part")
    tmp.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,default=convert),"utf8")
    tmp.replace(path)


def cases():
    locked={GT:"5f63d014a9e773bb29325ff4a2d9a3cff3e1118df728d1029e761f90f0abf50a",
            REG:"f71ef56d4176d0d0c92cb378b9e204f3946f323ea6e3dc811080a90b2d64ffa9",
            REG.parent/"anchors.json":"1a4fb6ac2215f9628b086f4fc9129fcf561157898f14fc92a90799d50a8ac94d",
            REPORTS/"muc_13_5/references.json":"3032f4f1452612c49ace7bb821fd4950a0a7385c07bd1250b797a4b015538c2d"}
    for f,digest in locked.items():
        check(sha(f)==digest,"Tham chiếu đã thay đổi "+str(f))
    gt=read(GT)
    data={k:dict(role="gt",video=v["path"],sha=v["sha256"],roi=v["roi_path"],roi_sha=v["roi_sha256"],
                 frames=v["total_frames"],fps=v["fps"],width=v["width"],height=v["height"])
          for k,v in gt["video_sources"].items()}
    check(len(data)==6 and len(gt["ground_truth_items"])==45,"Cần GT v1.1 đủ 6 clip")
    for item in read(REG)["cases"]:
        data[f"S{item['scene']:02}"]=dict(item,role="regression")
    check(len(data)==13 and len({c["sha"] for c in data.values()})==13,"Trùng hoặc thiếu video")
    for k,v in data.items():
        check(v["fps"]==24 and sha(Path(v["video"]))==v["sha"] and sha(Path(v["roi"]))==v["roi_sha"],
              "Video hoặc ROI khác tham chiếu "+k)
    return data


class SquareDetector:
    """Evaluation adapter for both 320 models. Keep the project's session ByteTrack."""
    names={0:"bien-quang-cao"}

    def __init__(self,path,key):
        self.callbacks=defaultdict(list)
        options=ort.SessionOptions()
        options.intra_op_num_threads=4
        options.inter_op_num_threads=1
        self.session=ort.InferenceSession(str(path),options,providers=["CPUExecutionProvider"])
        self.input=bench.check_model(self.session,key,320)
        self.predictor=SimpleNamespace(dataset=SimpleNamespace(bs=1,mode="image"),save_dir=Path("."))
        self.path=path

    def add_callback(self,name,fn):
        self.callbacks[name].append(fn)

    def fire(self,name):
        for fn in self.callbacks[name]:
            fn(self.predictor)

    def track(self,source,tracker,imgsz,conf,device,persist,**kw):
        check(persist and device=="cpu" and imgsz==320 and kw.get("classes") in (None,[0]),"Sai cấu hình 320")
        p=self.predictor
        p.args=SimpleNamespace(tracker=tracker,task="detect")
        self.fire("on_predict_start")
        x,(scale,left,top)=letterbox(source,320,114)
        y,=self.session.run(None,{self.input.name:x})
        check(y.ndim==3 and y.shape[0]==1 and y.shape[2]==6 and np.isfinite(y).all()
              and (y[0,:,5]==0).all(),"Cần đầu ra [1,N,6] một lớp")
        boxes=y[0,y[0,:,4]>conf].copy()
        h,w=source.shape[:2]
        boxes[:,[0,2]]=np.clip((boxes[:,[0,2]]-left)/scale,0,w)
        boxes[:,[1,3]]=np.clip((boxes[:,[1,3]]-top)/scale,0,h)
        boxes=boxes[(boxes[:,0]<boxes[:,2]) & (boxes[:,1]<boxes[:,3])]
        p.results=[Results(source,path="frame.jpg",names=self.names,boxes=torch.from_numpy(boxes))]
        self.fire("on_predict_postprocess_end")
        on_predict_postprocess_end(p,persist=True)
        self.fire("on_predict_end")
        return p.results


def capture(case,key,model,hz):
    cfg=ev.load_settings()
    cfg["performance"]["frame_skip"]=RATES[hz]
    cfg["enhancements"]["roi_crop"]["enabled"]=False
    cfg["requested_model"]=model
    square=key.startswith("A_")
    if square:
        cfg["detector"]["imgsz"]=320
        cfg["enhancements"]["zero_retraining"].update(enable_multiscale_confirm=False,confirm_imgsz=320)
    trace,diag,shapes=[],{},[]
    original=ort.InferenceSession.run
    build=ev.build_tracker_from_settings
    process=TemporalVerifier.process_frame
    tracker=watch=None

    def record(session,outputs,feed,*args,**kwargs):
        check(session.get_providers()==["CPUExecutionProvider"],"Sai provider")
        shapes.append(list(next(iter(feed.values())).shape))
        return original(session,outputs,feed,*args,**kwargs)

    def observe(*args,**kwargs):
        nonlocal tracker,watch
        tracker=build(*args,**kwargs)
        watch=Observations(tracker.model)
        watch.shape=(case["height"],case["width"])
        return tracker

    def frame(verifier,*args,**kwargs):
        items=process(verifier,*args,**kwargs)
        check(watch.raw is not None and watch.byte is not None,"Thiếu quan sát")
        idx=len(trace)*(RATES[hz]+1)
        trace.append(dict(f=idx+1,t=idx/case["fps"],size=tracker.last_infer_imgsz,shape=shapes[-1],
                      clahe=tracker.last_lowlight_applied,crop=tracker.last_roi_crop,raw=watch.raw,
                      byte=watch.byte,tracks=[track_data(t) for t in items]))
        watch.raw=watch.byte=None
        return items

    with ExitStack() as stack:
        if square:
            stack.enter_context(patch.object(tracking,"YOLO",lambda path:SquareDetector(path,key)))
        stack.enter_context(patch.object(ev,"build_tracker_from_settings",observe))
        stack.enter_context(patch.object(TemporalVerifier,"process_frame",frame))
        stack.enter_context(patch.object(ort.InferenceSession,"run",record))
        result=ev.evaluate_single_video(case["video"],case["roi"],model_path=model,cfg=cfg,
                                        crop_dir=None,diagnostics=diag)
    return dict(result=result,diag=diag,trace=trace,ort_calls=len(shapes))


def validate(x,c,key,path,hz):
    frames,diag,result=x["trace"],x["diag"],x["result"]
    cfg=result["configuration"]
    size=320 if key.startswith("A_") else 640
    check(cfg["model"]==path and cfg["imgsz"]==size and cfg["device"]=="cpu" and
          cfg["frame_skip"]==RATES[hz] and cfg["confirm_seconds"]==3 and
          cfg["retention_conf"]==.08 and cfg["activation_conf"]==.22 and
          cfg["overlap_threshold"]==.3 and cfg["ground_contact_rule"] and
          not cfg["roi_crop_enabled"] and diag["roi_crop_count"]==0 and
          diag["multiscale_active_at_end"]==(size==640),"Cấu hình chạy không khớp")
    check(result["roi_sha256"]==c["roi_sha"] and result["total_frames"]==c["frames"] and
          result["video_path"]==c["video"],"Sai video hoặc ROI")
    check([f["f"] for f in frames]==list(range(1,c["frames"]+1,RATES[hz]+1))
          and x["ort_calls"]==len(frames)==diag["inference_count"],"Sai số bước suy luận")
    for f in frames:
        check(f["size"] in bench.PROFILES[key] and f["shape"][:2]==[1,3] and
              max(f["shape"][2:])==f["size"] and f["t"]==(f["f"]-1)/c["fps"],"Sai tensor hoặc PTS")
        check(not any(t["alert"] and (t["coast"] or t["id"]<=0) for t in f["tracks"]),
              "Cảnh báo từ hộp dự đoán")
    check([dict(frame=f["f"],track_id=t["id"],box=t["b"]) for f in frames
           for t in f["tracks"] if t["alert"]]==diag["alerts"],"Sai lịch cảnh báo")
    result["tracks"]={int(k):v for k,v in result["tracks"].items()}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--pack",type=Path,required=True)
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--only",nargs="+",choices=bench.PROFILES)
    cli.add_argument("--hz",nargs="+",type=int,choices=RATES,default=[8,2])
    cli.add_argument("--clips",nargs="+")
    cli.add_argument("--capture-only",action="store_true")
    cli.add_argument("--resume",action="store_true")
    args=cli.parse_args()
    check(Path.cwd()==ROOT and __debug__,"Chạy tại gốc dự án, không dùng -O")
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    all_cases=cases()
    m=bench.verify_package(args.pack)
    names=list(dict.fromkeys(args.only or m["models"]))
    check(set(names)<=set(m["models"]),"Thiếu ONNX")
    ids=list(dict.fromkeys(args.clips or all_cases))
    check(set(ids)<=set(all_cases),"Mã video lạ")
    sources=[Path("configs/settings.yaml"),Path("configs/bytetrack_custom.yaml"),GT,REG,
             REG.parent/"anchors.json",REPORTS/"muc_13_5/references.json",HERE/"video26.py",
             REPORTS/"muc_13_5/run_ab.py",REPORTS/"muc_13_5/measure.py",
             REPORTS/"muc_26_6_25/prepare.py",REPORTS/"muc_26_6_25/bench.py",
             *sorted(Path("src").rglob("*.py"))]
    meta=dict(mode=m["mode"],pack_sha=sha(args.pack/"manifest.json"),audit_sha=m["audit_sha256"],
              cases={i:all_cases[i] for i in ids},models={k:dict(path=str(args.pack/"models"/(k+".onnx")),
              sha=m["models"][k]["sha256"]) for k in names},rates=list(dict.fromkeys(args.hz)),
              config={str(p.relative_to(ROOT) if p.is_absolute() else p):sha(p) for p in sources},
              versions={k:version(k) for k in ("torch","torchvision","ultralytics","onnxruntime","numpy")},
              platform=platform.platform(),cv2=cv2.__version__)
    out=args.out
    manifest=out/"inputs.json"
    if args.resume:
        check(read(manifest)==meta,"Đầu vào đã thay đổi, chọn thư mục mới")
    else:
        out.mkdir(parents=True,exist_ok=False)
        save(manifest,meta)
    index=out/"index.json"
    stamps=read(index) if index.exists() else {}
    with (out/"engine.log").open("a",encoding="utf8") as log:
        for key,model in meta["models"].items():
            for hz in meta["rates"]:
                for name,c in meta["cases"].items():
                    tag=f"{key}/{hz}/{name}.json"
                    p=out/tag
                    if tag in stamps:
                        check(sha(p)==stamps[tag],tag+" đã bị thay đổi")
                        continue
                    with redirect_stdout(log):
                        x=capture(c,key,model["path"],hz)
                    validate(x,c,key,model["path"],hz)
                    save(p,x)
                    stamps[tag]=sha(p)
                    save(index,stamps)
                    print(tag,len(x["trace"]),"steps",len(x["diag"]["alerts"]),"alerts",flush=True)
                    del x
                    gc.collect()
    check(all(sha(Path(p))==v for p,v in meta["config"].items()) and cases()==all_cases
          and bench.verify_package(args.pack)==m,"Nguồn thay đổi trong lúc chạy")
    save(out/"capture.json",dict(inputs=sha(manifest),index=sha(index)))
    if not args.capture_only:
        from score26 import score
        score(out)


if __name__=="__main__":
    sys.modules["video26"]=sys.modules[__name__]
    main()
