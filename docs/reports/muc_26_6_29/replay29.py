"""Independently run the audited B models on valid only. Do not deserialize any .pt."""
import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"muc_26_6_25"))
import prepare,bench
from bench import check,read,sha,save


def run(pack,audit,out):
    import onnxruntime as ort
    import cv2
    import torch
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    m=bench.verify_package(pack)
    check(m["mode"]=="audited" and m["audit_sha256"]==sha(audit) and
          m["fit_sha256"]==prepare.P["dataset"]["sha256"] and m["metrics"]==prepare.P["metrics"],"Pack")
    keys=[k for k in prepare.RUNS if k.startswith("B_")]
    check(set(m["models"])==set(keys),"Cần đúng 4 lượt B")
    runtime={}
    exec(prepare.runtime(),runtime)
    info=read(audit)
    out.mkdir(parents=True,exist_ok=False)
    result=dict(audit=sha(audit),manifest=sha(pack/"manifest.json"),ort=ort.__version__,
                torch=torch.__version__,cv2=cv2.__version__,models={},files={})
    opt=ort.SessionOptions()
    opt.intra_op_num_threads=4
    opt.inter_op_num_threads=1
    for k in keys:
        model=pack/"models"/(k+".onnx")
        spec=info["runs"][k]
        check(sha(model)==spec["hashes"]["best.onnx"] and spec["status"]=="ok",k)
        source,=spec["sources"]
        archive,prefix=source.split("!/")
        with zipfile.ZipFile(archive) as z:
            check(z.testzip() is None,"CRC "+k)
            gt=z.read(prefix+"/valid_gt.json")
            check(hashlib.sha256(gt).hexdigest()==spec["hashes"]["valid_gt.json"],k)
        if not (out/"gt.json").exists():
            (out/"gt.json").write_bytes(gt)
        check(gt==(out/"gt.json").read_bytes(),k+" GT khác nhau")
        images=json.loads(gt)["images"]
        check(len(images)==198 and {i["file_name"] for i in images}==set(m["images"]),k)
        result["models"][k]=dict(onnx=sha(model),zip_sha=sha(Path(archive)),crc=True)
        session=ort.InferenceSession(str(model),opt,providers=["CPUExecutionProvider"])
        for px in prepare.RUNS[k]["eval"]:
            inp=bench.check_model(session,k,px)
            preds=[]
            for im in images:
                image=cv2.imread(str(pack/"images"/im["file_name"]))
                check(image is not None and image.shape[:2]==(im["height"],im["width"]),im["file_name"])
                x,meta=runtime["letterbox"](image,px,m["metrics"]["letterbox_pad"])
                raw,=session.run(None,{inp.name:x})
                preds.extend(runtime["decode"](raw,prepare.RUNS[k]["nms"] is False,meta,im,m["metrics"]))
            file=out/f"{k}_{px}.json"
            save(file,preds)
            result["files"][file.name]=sha(file)
            print(k,px,len(images),"images",len(preds),"predictions",flush=True)
        del session
    check(bench.verify_package(pack)==m,"Pack đổi khi chạy")
    result["files"]["gt.json"]=sha(out/"gt.json")
    save(out/"complete.json",result)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("pack","audit","out"):
        p.add_argument(name,type=Path)
    run(**vars(p.parse_args()))
