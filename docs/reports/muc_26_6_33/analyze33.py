"""Join the verifier's actual decision with the archived spatial trace for each miss."""
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path
import zipfile
from probe33 import HERE,PRE,OUT,inputs,targets,key,check,sha,read,table
from score26 import references,measure

LABEL={
    "detector":"Không có hộp YOLO khớp",
    "byte":"Có hộp, thiếu track ByteTrack",
    "tracker":"Không còn track thật sau lọc",
    "roi":"Không đạt điều kiện ROI",
    "motion":"Bị đánh dấu di chuyển, chưa đủ 3 s",
    "duration":"Chưa tích lũy đủ 3 s",
    "density":"Thiếu mật độ quan sát",
    "stationary":"Chưa đủ thời gian đứng yên",
    "confidence":"Độ tin cậy trung bình dưới 0,40",
}
NAMES={"B_v8n":"YOLOv8n","B_11n":"YOLO11n","B_12n":"YOLO12n","B_26n":"YOLO26n"}


def write(path,rows):
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)


def one_step(r,f,obs,boxes):
    ref=r["ref"]
    def match(b):
        return measure.allocate(b,boxes)[0]==ref
    raw=[d[4] for d in f["raw"] if match(d[:4])]
    byte=[d for d in f["byte"] if match(d[:4])]
    rejected=[d for d in obs["rejected"] if match(d[1])]
    check(len(obs["samples"])==len(f["tracks"]),ref)
    held=False
    best=0.
    live=info={}
    for t,s in zip(f["tracks"],obs["samples"]):
        name,iou=measure.allocate(t["b"],boxes)
        if name!=ref:
            continue
        if t["coast"]:
            held=True
        elif t["id"]>0 and iou>best:
            live,info,best=t,s,iou
    check(not live.get("alert"),"Một track khác đã cảnh báo ngay tại vị trí này "+ref)
    reason=info.get("reason","")
    if not live:
        stage="held" if held else ("tracker" if byte else ("byte" if raw else "detector"))
    elif not live["spatial"]:
        stage="roi"
    elif live["moving"]:
        stage="motion"
    elif reason.startswith("CONF "):
        stage="confidence"
        check(info["avg"]<.4 and info["valid"]>=.75*info["span"] and live["sec"]>=3,"confidence")
    elif reason.startswith("CHO TINH"):
        stage="stationary"
    elif reason=="THIEU QUAN SAT":
        stage="density"
        check(info["valid"]<.75*info["span"] and live["sec"]>=3,"density")
    elif not reason and live["sec"]==3 and live["state"]=="SUSPECTED":
        exact,=[x for x in table(HERE/"boundary.csv") if int(x["frame"])==f["f"]]
        check((key(r),ref,live["id"])==("B_12n/2/S01","01.7",9) and
              float(exact["seconds"])<3<=float(exact["seconds"])+1e-9 and
              exact["passed"]=="False" and info["valid"]<.75*info["span"],"boundary")
        stage="boundary"
    else:
        check(live["state"]!="CONFIRMED" and not reason and live["sec"]<3,(key(r),ref,f["f"],live,info))
        stage="duration"
    return dict(model=r["model"],hz=int(r["hz"]),scene=r["scene"],ref=ref,frame=f["f"],time=f["t"],size=f["size"],
                raw=len(raw),raw_max=max(raw,default=None),byte=len(byte),rejected=len(rejected),
                live=int(bool(live)),held=int(held and not live),track=live.get("id"),iou=round(best,4),
                spatial=int(live.get("spatial",False)),moving=int(live.get("moving",False)),velocity=info.get("V"),
                sec=live.get("sec"),confidence=live.get("c"),avg=info.get("avg"),samples=info.get("count"),
                valid=info.get("valid"),window=info.get("span"),stage=stage,reason=reason)


def summarize(r,steps):
    n=Counter(x["stage"] for x in steps)
    for col in ("raw","byte","live","spatial","moving"):
        check(sum(bool(x[col]) for x in steps)==int(r[col]),(r["ref"],col))
    check(len(steps)==int(r["steps"]) and n["held"]==int(r["coast"])
          and max((x["sec"] or 0 for x in steps))==float(r["max_sec"]),r["ref"])
    check(int(r["emitted"])==0,r["ref"])
    if not int(r["raw"]):
        label="detector"
    elif not int(r["byte"]):
        label="byte"
    elif not int(r["live"]):
        label="tracker"
    elif not int(r["spatial"]):
        label="roi"
    else:
        label=next((k for k in ("confidence","stationary","density","motion") if n[k]),"duration")
    if label=="confidence":
        pivot=max((x for x in steps if x["stage"]==label),key=lambda x:x["avg"])
    elif label=="density":
        pivot=max((x for x in steps if x["stage"]==label),key=lambda x:x["valid"]/x["window"])
    elif label=="motion":
        pivot=max((x for x in steps if x["stage"]==label),key=lambda x:x["velocity"])
    else:
        pivot=max(steps,key=lambda x:(x["sec"] or 0,x["raw_max"] or 0))
    return dict(model=r["model"],hz=int(r["hz"]),role=r["role"],scene=r["scene"],ref=r["ref"],name=r["name"],
                short640=round(float(r["short640"]),2),matched=r["matched"],reason=label,description=LABEL[label],
                **{k:int(r[k]) for k in ("steps","raw","byte","live","spatial","coast","switches","moving")},
                raw_peak=max((x["raw_max"] or 0 for x in steps),default=0),
                no_byte=sum(x["raw"]>0 and x["byte"]==0 for x in steps),
                rejected=sum(bool(x["rejected"]) for x in steps),max_sec=float(r["max_sec"]),
                boundary=n["boundary"],density_block=n["density"],stationary_block=n["stationary"],conf_block=n["confidence"],
                best_blocked_avg=pivot["avg"] if label=="confidence" else None,
                frame=pivot["frame"],time=pivot["time"],track=pivot["track"],valid=pivot["valid"],window=pivot["window"],
                velocity=pivot["velocity"],verifier_reason=pivot["reason"],emitted=0)


def analyze():
    inputs()
    proof=read(HERE/"proof.json")
    check(proof["script"]==sha(HERE/"probe33.py") and proof["inputs"]==sha(PRE/"checksums.json")
          and proof["observations"]==sha(HERE/"observations.json.gz"),"provenance")
    runs=json.loads(gzip.decompress((HERE/"observations.json.gz").read_bytes()))
    check(set(runs)=={key(r) for r in targets()} and len(runs)==proof["runs"],"missing runs")
    issues,all_steps=[],[]
    with zipfile.ZipFile(PRE/"traces.zip") as z:
        for tag,run in runs.items():
            blob=z.read(tag+".json")
            check(run["head"]["source"]==hashlib.sha256(blob).hexdigest() and run["head"]["script"]==proof["script"],tag)
            trace=json.loads(blob)["trace"]
            check(len(trace)==len(run["observed"]),tag)
            for r in targets():
                if key(r)!=tag:
                    continue
                refs=references(r["scene"])
                steps=[]
                for f,obs in zip(trace,run["observed"]):
                    boxes={t["key"]:measure.position(t,f["f"]) for t in refs}
                    steps.append(one_step(r,f,obs,{k:b for k,b in boxes.items() if b is not None}))
                issues.append(summarize(r,steps))
                all_steps.extend(steps)
    check(len(issues)==proof["misses"]==55,"misses")
    counts=[]
    for hz in (2,8):
        for role in ("gt","regression"):
            for model in (*NAMES,"all"):
                chosen=[i for i in issues if i["hz"]==hz and i["role"]==role and model in ("all",i["model"])]
                n=Counter(i["reason"] for i in chosen)
                counts.append(dict(hz=hz,role=role,model=model,missed=len(chosen),**{k:n[k] for k in LABEL}))
    return issues,all_steps,counts


if __name__=="__main__":
    issues,steps,counts=analyze()
    for file,data in (("misses",issues),("steps",steps),("summary",counts)):
        write(HERE/(file+".csv"),data)
    print(len(issues),"cases",len(steps),"steps")
    for r in counts:
        if r["model"]=="all":
            print(r)
