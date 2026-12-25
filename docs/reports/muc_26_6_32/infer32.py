"""Reproduce the detector pass from 26.6.29 on the historical ONNX, validation only."""
import gzip
import hashlib
import json
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
REPORTS=HERE.parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(REPORTS/"muc_26_6_25"))
import bench,prepare
from bench import sha,read,check,save
from verify_report import table

PACK=ROOT/"artifacts/runs/audit_26_6_29/pack_b"
REPLAY=PACK.parent/"onnx2"
SOURCE=REPORTS/"muc_26_6_29/group_b"
SPLIT=REPORTS/"muc_26_6_22_2"
HISTORY=REPORTS/"muc_26_6_13"
OLD=ROOT/"models/best.onnx"
MODEL="old_26n"
LABELS={"B_v8n":"YOLOv8n","B_11n":"YOLO11n","B_12n":"YOLO12n","B_26n":"YOLO26n mới",MODEL:"YOLO26n cũ"}
PRED=HERE/"predictions"


def capture():
    import cv2
    import torch
    import onnxruntime as ort
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    m=bench.verify_package(PACK)
    stamp=read(REPLAY/"complete.json")
    ref=read(SOURCE/"replay.json")
    check(all(ref[key]==v for key,v in stamp.items()) and stamp["audit"]==sha(SOURCE/"audit.json")
          and stamp["manifest"]==sha(PACK/"manifest.json") and m["metrics"]==prepare.P["metrics"],"replay")
    check((ort.__version__,torch.__version__,cv2.__version__)==(ref["ort"],ref["torch"],ref["cv2"]),"runtime")
    check(sha(OLD)==read(REPORTS/"muc_26_6_31/baseline/inputs.json")["models"]["B_26n"]["sha256"]
          ==next(r["demo"] for r in table(HISTORY/"training.csv") if r["parameter"]=="onnx"),"old ONNX")
    gt=read(REPLAY/"gt.json")
    images=gt["images"]
    check(len(images)==198 and {i["file_name"] for i in images}==set(m["images"]) and
          hashlib.sha256(json.dumps(gt,sort_keys=True,separators=(",",":")).encode()).hexdigest()==prepare.GT,"valid")
    rt={}
    exec(prepare.runtime(),rt)
    op=ort.SessionOptions()
    op.intra_op_num_threads=4
    op.inter_op_num_threads=1
    session=ort.InferenceSession(str(OLD),op,providers=["CPUExecutionProvider"])
    PRED.mkdir(exist_ok=False)
    result=dict(onnx=sha(OLD),inputs=stamp["manifest"],runtime=m["files"]["runtime25.py"],
                ort=ort.__version__,cv2=cv2.__version__,torch=torch.__version__,provider=session.get_providers(),
                images=len(images),metrics=m["metrics"],files={})
    for name,digest in stamp["files"].items():
        check(sha(REPLAY/name)==digest,name)
        (PRED/(name+".gz")).write_bytes(gzip.compress((REPLAY/name).read_bytes(),mtime=0))
        result["files"][name]=digest
    for px in (640,960):
        inp=bench.check_model(session,"B_26n",px)
        all_boxes=[]
        for im in images:
            pic=cv2.imread(str(PACK/"images"/im["file_name"]))
            check(pic.shape[:2]==(im["height"],im["width"]),im)
            x,geo=rt["letterbox"](pic,px,m["metrics"]["letterbox_pad"])
            y,=session.run(None,{inp.name:x})
            all_boxes.extend(rt["decode"](y,True,geo,im,m["metrics"]))
        name=f"{MODEL}_{px}.json"
        raw=json.dumps(all_boxes,allow_nan=False,separators=(",",":")).encode()
        (PRED/(name+".gz")).write_bytes(gzip.compress(raw,mtime=0))
        result["files"][name]=hashlib.sha256(raw).hexdigest()
        print(MODEL,px,len(images),len(all_boxes),flush=True)
    check(sha(OLD)==result["onnx"] and bench.verify_package(PACK)==m,"changed inputs")
    save(PRED/"capture.json",result)


if __name__=="__main__":
    capture()
