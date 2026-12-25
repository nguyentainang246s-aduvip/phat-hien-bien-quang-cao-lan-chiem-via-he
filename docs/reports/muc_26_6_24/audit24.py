"""Audit 26.6.23 outputs without loading model weights or extracting incoming ZIPs."""
import argparse
import csv
import hashlib
import io
import json
import math
import re
import statistics
import sys
import zipfile
from collections import Counter, defaultdict
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path

import yaml
from reference24 import P, SOURCES, GT_SHA, require, metrics, compare

RUNS = {r["id"]: r for r in P["runs"]}
SSD = "A_ssdlite"
MAP = "metrics/mAP50-95(B)"
TITLES = {"missing":"Chưa nhận","waiting":"Chưa lưu epoch","partial":"Chưa hoàn tất train",
          "export":"Chờ xuất / chấm","incomplete":"Thiếu tệp","invalid":"Lỗi đối chiếu",
          "duplicate":"Trùng lượt","review":"Cần kiểm tra","ok":"Đã đối chiếu"}


def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False)


def digest(f):
    with f.open("rb") as inp:
        h=hashlib.sha256()
        while chunk:=inp.read(1024*1024):
            h.update(chunk)
    require(h.digest()!=hashlib.sha256().digest(), f"Tệp rỗng {f.name}")
    return h.hexdigest()


def file(folder,name):
    f=folder/name
    if not f.is_file():
        raise FileNotFoundError(name)
    return f


def small_file(folder,name):
    with file(folder,name).open("rb") as stream:
        data=stream.read(32*1024*1024+1)
    require(len(data)<=32*1024*1024, "Tệp văn bản quá lớn "+name)
    return data.decode("utf-8-sig")


def unique(items):
    out=dict(items)
    require(len(items)==len(out),"Khóa JSON lặp")
    return out


def read(folder,name):
    obj=json.loads(small_file(folder,name),object_pairs_hook=unique)
    canonical(obj)  # rejects NaN and Infinity
    return obj


def tab(text):
    reader=csv.DictReader(io.StringIO(text))
    require(reader.fieldnames and len(set(reader.fieldnames))==len(reader.fieldnames),"Cột CSV trùng")
    return list(reader)


def specs(folder,r):
    meta=read(folder,"protocol.json")
    require(meta["config"]["dataset"]==P["dataset"],"Sai phiên bản hoặc SHA-256 dataset")
    require(meta["run"]==r,"Sai mô hình, trọng số COCO khai báo hoặc kích thước")
    require(meta["source"]==SOURCES,"Mã huấn luyện hoặc mã chấm khác ô 26.6.23")
    require(canonical(meta["config"])==canonical(P),"Sai giao thức 26.6.23")


def sessions(folder,r,history,complete):
    ids={0}|{row["epoch"]-1 for row in history if row["resumed"]}
    if not complete and (folder/f"session_{len(history):03d}.json").is_file():
        ids.add(len(history))
    gpus=[]
    for start in sorted(ids):
        name=f"session_{start:03d}.json"
        rec=read(folder,name)
        require(rec["resume_from"]==start and rec["gpu"] and rec["cuda"], "Sai phiên "+name)
        for tag in P["packages"][:3]:
            lib,v=tag.split("==")
            require(rec[lib].split("+")[0]==v,"Khác phiên bản "+lib+" tại "+name)
        gpus.append(rec["gpu"])
    if r["id"]!=SSD:
        args=yaml.safe_load(small_file(folder,"args.yaml"))
        expected={**P["train"],**P["recipes"][r["recipe"]],"imgsz":r["size"],"pretrained":True,
                  "task":"detect","mode":"train","fraction":1.0,"single_cls":False,"freeze":None}
        for key,val in expected.items():
            require(key in args and args[key]==val,f"args.yaml khác {key} dự kiến {val}")
        require(Path(args["data"]).as_posix().endswith("v15_1_final/data.yaml"),"Sai data.yaml")
        if args["resume"]:
            require(Path(args["resume"]).name=="last.pt" and Path(args["model"]).name=="last.pt",
                    "Sai checkpoint resume")
            require(len(ids)>1,"Thiếu phiên resume")
        else:
            require(len(ids)==1 and Path(args["model"]).name==r["weights"],"Sai model hoặc resume")
    return sorted(set(gpus))


def step_limits(r,resumes,count):
    """Upper bounds before AMP skips, following the pinned Ultralytics trainer."""
    t=P["train"]
    batches=P["dataset"]["batches"]
    factor=P["recipes"][r["recipe"]]["nbs"]/t["batch"]
    warm=round(min(t["warmup_epochs"],t["epochs"]-1)*batches)
    last=-1
    limits=[]
    for epoch in range(1,count+1):
        if epoch in resumes:
            last=-1
        allowed=0
        for idx in range((epoch-1)*batches,epoch*batches):
            acc=round(1+(factor-1)*idx/warm) if idx<warm else round(factor)
            if idx-last>=max(1,acc):
                allowed+=1
                last=idx
        limits.append(allowed)
    return limits


def check_history(folder,r,s):
    hist=s["history"]
    n=len(hist)
    require(0<n<=P["train"]["epochs"] and type(s["finished"]) is bool,"Sai số epoch hoặc trạng thái")
    table=tab(small_file(folder,"results.csv"))
    require(len(table)==n,"results.csv lệch state.json, kiểm tra đồng bộ Drive")
    ssd=r["id"]==SSD
    if not ssd:
        native=tab(s["native_csv"])
        require(len(native)==n,"Thiếu epoch trong native_csv")
    caps=step_limits(r,{v["epoch"] for v in hist if v["resumed"]},n)
    last=0
    for epoch,(row,rec) in enumerate(zip(hist,table),1):
        ctx=f"epoch {epoch}"
        require(row["epoch"]==epoch and type(row["epoch"]) is int,ctx+" bị thiếu hoặc trùng")
        require(row["phase"]==("odd" if epoch%2 else "even") and
                (row["images"],row["variants"],row["batches"])==(924,262,P["dataset"]["batches"]),
                ctx+" sai lịch ảnh hoặc batch")
        require(row["resumed"] in (0,1) and (epoch>1 or row["resumed"]==0),ctx+" sai resume")
        require(type(row["steps"]) is int and 0<row["steps"]-last<=caps[epoch-1],ctx+" sai steps")
        last=row["steps"]
        require(set(row)==set(rec)==set(hist[0]),ctx+" khác cột CSV")
        for k,v in row.items():
            if k=="phase":
                require(v==rec[k],ctx+" khác pha CSV")
                continue
            require(type(v) in (int,float) and math.isfinite(v) and float(rec[k])==v,
                    ctx+" sai results.csv tại "+k)
            if k.startswith("metrics/") or k=="ap_native":
                require(0<=v<=1,ctx+" sai miền "+k)
            if k.endswith("loss"):
                require(v>=0,ctx+" loss âm")
        if not ssd:
            vals={k.strip():float(v) for k,v in native[epoch-1].items()}
            expected={k:v for k,v in row.items() if k not in
                      {"phase","images","variants","batches","resumed","steps"}}
            require(vals==expected,ctx+" khác CSV gốc YOLO")
    ap=[v["ap_native" if ssd else MAP] for v in hist]
    best=s["best_epoch"]
    require(type(best) is int and 1<=best<=n and abs(ap[best-1]-max(ap))<=1e-6,"Sai epoch tốt nhất")
    if ssd:
        stop=ap.index(max(ap))+1
        require(best==stop,"SSDLite phải giữ epoch tốt nhất đầu tiên")
    else:
        stop=s["stop_epoch"]
        require(1<=stop<=best and abs(s["stop_fitness"]-max(ap))<=1e-6 and
                abs(ap[stop-1]-max(ap))<=1e-6,"Sai mốc early stopping YOLO")
    reason="Chưa kết thúc"
    if s["finished"]:
        reason="Đủ số epoch" if n==P["train"]["epochs"] else "Dừng sớm"
        require(n==P["train"]["epochs"] or n-stop==P["train"]["patience"],
                "Dừng sớm không khớp patience")
    else:
        require(n<P["train"]["epochs"] and n-stop<P["train"]["patience"],"Thiếu cờ kết thúc")
    return reason,sum(caps)


def trends(hist,ssd):
    ap=[v["ap_native" if ssd else MAP] for v in hist]
    train=[v["loss"] if ssd else sum(v["train/"+k+"_loss"] for k in ("box","cls","dfl")) for v in hist]
    val=[] if ssd else [sum(v["val/"+k+"_loss"] for k in ("box","cls","dfl")) for v in hist]
    tail=ap[-10:]
    obs=[]
    if len(hist)>=20:
        def ratio(series):
            return statistics.mean(series[-10:])/max(statistics.mean(series[-20:-10]),1e-12)
        delta=statistics.mean(tail)-statistics.mean(ap[-20:-10])
        if ratio(train)<0.97 and delta < -0.01:
            obs.append("Loss train giảm nhưng AP giảm, xem xét quá khớp")
        if statistics.mean(tail)<0.25 and abs(delta)<0.005 and 0.97<=ratio(train)<=1.03:
            obs.append("AP thấp và loss đi ngang, xem xét học chưa đủ hoặc lỗi dữ liệu")
        if val and ratio(val)>1.05:
            obs.append("Loss valid tăng trên 5%")
        if statistics.pstdev(tail)>0.02:
            obs.append("AP cuối dao động trên 0,02")
    return dict(ap=ap,train_loss=train,val_loss=val,tail_n=len(tail),mean=statistics.mean(tail),
                std=statistics.pstdev(tail),observations=obs)


def match(actual,expected,where):
    require(isinstance(actual,dict) and set(actual)==set(expected),where+" sai trường")
    for k,v in expected.items():
        a=actual[k]
        if isinstance(v,float):
            ok=type(a) in (float,int) and math.isclose(a,v,abs_tol=1e-9,rel_tol=0)
        else:
            ok=type(a) is type(v) and a==v
        require(ok,f"{where} khác {k} (lưu {a}, tính lại {v})")


def predictions(rows,gt):
    dims={i["id"]:(i["width"],i["height"]) for i in gt["images"]}
    counts=Counter()
    for d in rows:
        i=d["image_id"]
        require(type(i) is int and i in dims and d["category_id"]==1 and
                P["metrics"]["ap_min_score"]<=d["score"]<=1,"Sai ảnh, lớp hoặc điểm dự đoán")
        x,y,w,h=d["bbox"]
        require(min(x,y)>=0 and min(w,h)>0 and x+w<=dims[i][0]+1e-3 and y+h<=dims[i][1]+1e-3,
                f"Hộp ngoài ảnh {i}")
        counts[i]+=1
        require(counts[i]<=P["metrics"]["max_predictions"],f"Vượt số dự đoán ảnh {i}")


def replay(folder,r,state):
    done=read(folder,"complete.json")
    require(done["epochs"]==len(state["history"]) and done["best_epoch"]==state["best_epoch"],
            "complete.json khác state.json")
    names={"results.csv","metrics.json","valid_gt.json","best.pt","best.onnx"}
    names.update(f"valid_{size}_{fmt}.json" for size in r["eval"] for fmt in ("pt","onnx"))
    require(set(done["hashes"])==names,"Thiếu hoặc thừa tên tệp trong complete.json")
    for name in sorted(names):
        require(digest(file(folder,name))==done["hashes"][name],"Sai SHA-256 "+name)
    require(done["hashes"]["best.pt"]==state["best"]["sha256"],"best.pt khác checkpoint")
    gt=read(folder,"valid_gt.json")
    # SSDLite can call COCOeval before saving valid_gt. It adds transient
    # ignore flags in-place. Accept only the exact post-evaluation annotations.
    if r["id"]==SSD and any("_ignore" in ann for ann in gt["annotations"]):
        for ann in gt["annotations"]:
            large_filter=int(ann["area"]<96**2 or ann["area"]>100000**2)
            require(ann.pop("ignore")==0 and ann.pop("_ignore")==large_filter,"Sai cờ COCOeval")
    require(hashlib.sha256(canonical(gt).encode()).hexdigest()==GT_SHA,"Sai Ground Truth valid v15_1_final")
    doc=read(folder,"metrics.json")
    require(doc["split"]=="valid" and doc["model"]==r["id"] and
            set(doc["valid"])==set(map(str,r["eval"])),"Sai split, mã hoặc kích thước chấm")
    result={}
    for size in r["eval"]:
        saved=doc["valid"][str(size)]
        pair={}
        for fmt in ("pt","onnx"):
            name=f"valid_{size}_{fmt}.json"
            rows=read(folder,name)
            predictions(rows,gt)
            pair[fmt]=metrics(gt,rows,P["metrics"])
            match(saved[fmt],pair[fmt],name)
        pair["conversion"]=compare(pair,P["export"])
        match(saved["conversion"],pair["conversion"],f"Chuyển đổi {size}")
        result[str(size)]=pair
    passed=all(v["conversion"]["passed"] for v in result.values())
    require(done["conversion_passed"] is passed,"Sai cờ chuyển đổi")
    return result,passed,done["hashes"]


def inspect(folder,r,info):
    if (folder/"request.json").is_file() and not (folder/"protocol.json").is_file():
        raise ValueError("Cấu trúc lượt cũ có request.json, cần kết quả 26.6.23")
    specs(folder,r)
    if not (folder/"state.json").is_file():
        require(not any((folder/k).is_file() for k in ("results.csv","complete.json","best.pt")),
                "Có kết quả nhưng thiếu state.json")
        info.update(status="waiting",note="Chưa có checkpoint được xác nhận")
        return
    state=read(folder,"state.json")
    reason,limit=check_history(folder,r,state)
    hist=state["history"]
    n=len(hist)
    require(state["last"]["slot"]==(n-1)%2,"Sai vòng lưu last")
    for k in ("last","best"):
        item=state[k]
        require(item["slot"] in (0,1) and item["name"]==f"{k}_{item['slot']}.pt","Sai tên checkpoint "+k)
        require(digest(file(folder,item["name"]))==item["sha256"],"Sai SHA-256 "+item["name"])
    info.update(epochs=n,best_epoch=state["best_epoch"],steps=hist[-1]["steps"],step_limit=limit,stop=reason,
                resumes=[v["epoch"] for v in hist if v["resumed"]],
                curves=trends(hist,r["id"]==SSD),gpu=sessions(folder,r,hist,state["finished"]),
                checkpoint_sha256=state["best"]["sha256"])
    done=(folder/"complete.json").is_file()
    if not state["finished"]:
        require(not done,"complete.json có trước khi kết thúc train")
        info.update(status="partial",note="Chưa thấy dấu kết thúc. Kiểm tra phiên trước khi chạy lại")
    elif not done:
        info.update(status="export",note="Đã lưu epoch cuối, chưa có complete.json")
    else:
        results,ok,hashes=replay(folder,r,state)
        info.update(status="ok" if ok else "review",valid=results,hashes=hashes,
                    note="Đã tính lại PT và ONNX" if ok else "Sai lệch PT/ONNX vượt ngưỡng")


def find_runs(paths, stack):
    """Support nested Drive folders or ZIPs, including archives from separate accounts."""
    found=defaultdict(dict)
    issues=[]

    def add(key,source,folder):
        if key in RUNS:
            found[key][source]=folder

    def identify(folder,source):
        if (folder.name in RUNS and folder.parent.name==folder.name
                and (folder.parent/"request.json").is_file() and not (folder/"protocol.json").is_file()):
            return  # previous runners nested their native results under the same run id
        if folder.name in RUNS:
            add(folder.name,source,folder)
        else:
            try:
                k=read(folder,"protocol.json")["run"]["id"]
                require(k in RUNS,"Không thuộc sáu lượt 26.6.23")
                add(k,source,folder)
            except Exception as exc:
                issues.append(f"{source} · {exc}")

    def archive(path):
        z=stack.enter_context(zipfile.ZipFile(path))
        names=z.namelist()
        require(len(names)==len(set(names)),"ZIP có đường dẫn lặp")
        require(all("\\" not in n and not n.startswith("/") and ".." not in n.split("/")
                    for n in names),"Đường dẫn ZIP không hợp lệ")
        root=zipfile.Path(z)
        prefixes={n.rpartition("/")[0] for n in names
                  if n.rsplit("/",1)[-1] in {"protocol.json","state.json","results.csv","complete.json"}}
        before=sum(map(len,found.values()))
        for prefix in sorted(prefixes):
            folder=root/prefix if prefix else root
            label=str(path)+"!/"+prefix
            if folder.name in RUNS or (folder/"protocol.json").is_file():
                identify(folder,label)
        if sum(map(len,found.values()))==before:
            issues.append(f"{path.name} · Không tìm thấy thư mục kết quả mới")

    for path in dict.fromkeys(Path(p).resolve() for p in paths):
        if not path.exists():
            issues.append(f"Không có {path}")
            continue
        if path.is_dir():
            dirs=[path]+[f for f in path.rglob("*") if f.is_dir() and not f.is_symlink()]
            for f in dirs:
                if f.name in RUNS or (f/"protocol.json").is_file():
                    identify(f,str(f))
            archives=sorted(path.rglob("*.zip"))
        else:
            archives=[path]
        for z in archives:
            try:
                archive(z)
            except (ValueError, OSError, zipfile.BadZipFile, RuntimeError) as exc:
                issues.append(f"{z.name} · {exc}")
    return found,issues


def audit(paths):
    states={}
    with ExitStack() as stack:
        found,issues=find_runs(paths,stack)
        for k,r in RUNS.items():
            choices=found[k]
            info=states[k]=dict(status="missing",note="Chưa có dữ liệu",sources=list(choices))
            if len(choices)>1:
                info.update(status="duplicate",note="Nhiều bản cùng mã. Chọn một bản, không tự gộp")
            elif choices:
                try:
                    inspect(next(iter(choices.values())),r,info)
                except FileNotFoundError as exc:
                    info.update(status="incomplete",note=f"Thiếu {exc}")
                except ImportError as exc:
                    info.update(status="incomplete",note=f"Thiếu thư viện chấm trên máy kiểm tra · {exc}")
                except Exception as exc:
                    info.update(status="invalid",note=f"{type(exc).__name__} · {exc}")
    return dict(version="26.6.24",dataset=P["dataset"]["id"],fit_sha256=P["dataset"]["sha256"],
                gt_sha256=GT_SHA,issues=issues,runs=states,
                ready=not issues and all(x["status"]=="ok" for x in states.values()))


def score_rows(report):
    for key,item in report["runs"].items():
        if item["status"]!="ok":
            continue
        for size,pair in item["valid"].items():
            for fmt in ("pt","onnx"):
                yield dict(group=key[0],model=key,train_px=RUNS[key]["size"],eval_px=int(size),format=fmt,
                           **pair[fmt],**pair["conversion"])


def write_csv(path,headers,rows):
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(headers)
        for row in rows:
            writer.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@"))
                              else v for v in row])


def publish(report,out):
    from report24 import render
    out.mkdir(parents=True,exist_ok=False)
    (out/"audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),"utf8")
    fields=["group","model","train_px","eval_px","format","precision","recall","f1","ap50","ap",
            "tp","fp","fn","small_tp","small_gt","small_recall","negative_fp_images",
            "negative_images","delta_ap","delta_small_recall","passed"]
    scores=list(score_rows(report))
    write_csv(out/"valid.csv",fields,([row[k] for k in fields] for row in scores))
    summary=[]
    for k,a in report["runs"].items():
        stats=a.get("curves",{})
        summary.append([k,TITLES[a["status"]],a.get("epochs"),a.get("best_epoch"),a.get("steps"),a.get("step_limit"),
                        " ".join(map(str,a.get("resumes",[]))),a.get("stop"),stats.get("tail_n"),
                        stats.get("mean"),stats.get("std"),a["note"]," | ".join(stats.get("observations",[]))])
    write_csv(out/"training.csv",["model","status","epochs","best_epoch","steps","step_limit","resume_epochs",
              "stop","tail_n","mean_ap","std_ap","note","observations"],summary)
    (out/"report.html").write_text(render(report,scores,TITLES),"utf8")


def main():
    parser=argparse.ArgumentParser(description="Kiểm toán các lượt 26.6.23, chỉ đọc đầu vào")
    parser.add_argument("inputs",nargs="+",type=Path,help="ZIP hoặc thư mục chứa kết quả")
    parser.add_argument("--out",type=Path,default=Path("audit_24_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")))
    args=parser.parse_args()
    report=audit(args.inputs)
    publish(report,args.out)
    for k,v in report["runs"].items():
        print(k,TITLES[v["status"]],v["note"])
    for warning in report["issues"]:
        print(warning)
    print((args.out/"report.html").resolve())
    return 0 if report["ready"] else 2


if __name__=="__main__":
    sys.exit(main())
