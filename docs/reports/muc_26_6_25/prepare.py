"""Assemble a portable, validation-only CPU benchmark from 26.6.24 or explicit trial weights."""
import argparse
import ast
import csv
import hashlib
import io
import json
import re
import shutil
import zipfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
TRAIN=HERE.parent/"muc_26_6_23"
FIT=ROOT/"data/datasets/v15_1_final_fit.zip"
P=json.loads((TRAIN/"protocol.json").read_text("utf8"))
RUNS={r["id"]:r for r in P["runs"]}
GT="9bb224172db34b61f78fd65384020b221ea7075273c02a348a312f3edfd406b9"


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def normalized(path):
    return path.read_text("utf8").rstrip()+"\n"


def runtime():
    """Package the exact scoring and Pi probes, without importing the training stack."""
    score=normalized(TRAIN/"scoring26.py")
    check(hashlib.sha256(score.encode()).hexdigest()=="e103c27de94b04868705578a942bd27e1ee9ac9e6c3997e45ceb00b34abd978b",
          "scoring26.py khác bản phát hành")
    pi=normalized(ROOT/"deploy/pi4/pi_runtime.py")
    result="import math, platform, re, struct, subprocess\nfrom pathlib import Path\n"
    result+="import cv2, numpy as np, torch\nfrom torchvision.ops import nms\n"
    for src,names in [(score,["require","letterbox","decode"]),
                      (pi,["read_board_model","is_raspberry_pi_host","vcgencmd","read_soc_temp_c","read_throttled_hex"])]:
        funcs={n.name:ast.get_source_segment(src,n) for n in ast.parse(src).body if isinstance(n,ast.FunctionDef)}
        result+="\n\n"+"\n\n".join(funcs[n] for n in names)+"\n"
    compile(result,"runtime25.py","exec")
    return result


def extract_valid(out):
    check(sha(FIT)==P["dataset"]["sha256"],"Sai SHA-256 ZIP fit")
    images={}
    with zipfile.ZipFile(FIT) as z:
        prefix="v15_1_final/valid/"
        manifest=csv.DictReader(io.StringIO(z.read(prefix+"manifest.csv").decode("utf8")))
        for row in manifest:
            name=row["file"]
            check(row["subset"]=="valid" and re.fullmatch(r"A\d{5}\.jpg",name) and name not in images,name)
            data=z.read(prefix+"images/"+name)
            check(hashlib.sha256(data).hexdigest()==row["image_sha256"],"Sai ảnh "+name)
            (out/name).write_bytes(data)
            images[name]=row["image_sha256"]
    check(len(images)==198,"Thiếu ảnh valid")
    return dict(sorted(images.items()))


def audited(path,models=None):
    a=json.loads(path.read_text("utf-8-sig"))
    check(a["version"]=="26.6.24" and a["dataset"]==P["dataset"]["id"] and
          a["fit_sha256"]==P["dataset"]["sha256"] and a["gt_sha256"]==GT,"Sai phiên bản audit")
    chosen={}
    for k,r in RUNS.items():
        entry=a["runs"][k]
        if entry["status"]!="ok":
            continue
        check(set(entry["valid"])==set(map(str,r["eval"])) and
              all(d["conversion"]["passed"] is True for d in entry["valid"].values()),k+" chưa đạt ONNX")
        if models:
            src=str(models/k/"best.onnx")
        else:
            source,=entry["sources"]
            src=source.rstrip("/")+"/best.onnx"
        digest=entry["hashes"]["best.onnx"]
        check(re.fullmatch("[0-9a-f]{64}",digest),k+" thiếu SHA")
        chosen[k]=(src,digest)
    check(chosen,"Không có lượt đạt đối chiếu 26.6.24")
    return chosen


def copy_weight(src,target,expected):
    if "!/" in src:
        archive,entry=src.split("!/",1)
        with zipfile.ZipFile(archive) as z:
            check(z.namelist().count(entry)==1 and entry.endswith(".onnx"),"Sai đường dẫn ONNX trong ZIP")
            with z.open(entry) as inp,target.open("xb") as out:
                shutil.copyfileobj(inp,out)
    else:
        path=Path(src)
        check(path.is_file() and path.suffix.lower()==".onnx","Thiếu tệp ONNX "+str(src))
        shutil.copyfile(path,target)
    digest=sha(target)
    check(target.stat().st_size>0 and (expected is None or digest==expected),"Sai SHA-256 "+target.name)
    return dict(sha256=digest,bytes=target.stat().st_size)


def assemble(out,chosen,audit=None):
    check(hashlib.sha256(normalized(TRAIN/"protocol.json").encode()).hexdigest()==
          "90ce6178420a0201a99ccb003abac0db772d04dc2f79a8db0e976bf52f00adef","Sai protocol 26.6.23")
    check(chosen and set(chosen)<=set(RUNS),"Sai nhóm mô hình")
    out.mkdir(parents=True,exist_ok=False)
    (out/"models").mkdir()
    (out/"images").mkdir()
    models={}
    for k,(source,expected) in chosen.items():
        check(not audit or expected is not None,"Thiếu mã băm từ audit")
        models[k]=copy_weight(source,out/"models"/(k+".onnx"),expected)
    images=extract_valid(out/"images")
    (out/"runtime25.py").write_text(runtime(),"utf8",newline="\n")
    shutil.copyfile(HERE/"bench.py",out/"bench.py")
    files={n:sha(out/n) for n in ("bench.py","runtime25.py")}
    stamp=dict(version="26.6.25",mode="audited" if audit else "trial",
               audit_sha256=sha(audit) if audit else None,fit_sha256=P["dataset"]["sha256"],
               files=files,models=models,images=images,metrics=P["metrics"])
    (out/"manifest.json").write_text(json.dumps(stamp,indent=2),"utf8")
    print("Gói",out.resolve(),stamp["mode"],list(models),len(images),"ảnh valid")


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    mode=cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--audit",type=Path,help="audit.json từ 26.6.24")
    mode.add_argument("--trial",action="append",metavar="ID=FILE",help="Mô hình thử, có thể lặp lại")
    cli.add_argument("--models",type=Path,help="Thư mục gốc chứa ID/best.onnx thay cho đường dẫn trong audit")
    cli.add_argument("--out",type=Path,required=True)
    args=cli.parse_args()
    if args.audit:
        chosen=audited(args.audit,args.models)
    else:
        check(not args.models,"--models đi cùng --audit")
        chosen={}
        for item in args.trial:
            k,src=item.split("=",1)
            check(k in RUNS and k not in chosen,"Sai hoặc trùng mã "+k)
            chosen[k]=(src,None)
    assemble(args.out,chosen,args.audit)


if __name__=="__main__":
    main()
