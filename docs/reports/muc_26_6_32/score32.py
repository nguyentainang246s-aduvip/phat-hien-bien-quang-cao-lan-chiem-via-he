"""COCO and fixed-score evaluation on the exact same image IDs for five detectors."""
from collections import Counter,defaultdict
import gzip
import hashlib
import json
import math
import sys
from importlib.metadata import version
import numpy as np
from infer32 import (HERE,REPORTS,MODEL,LABELS,OLD,SOURCE,PRED,read,save,table,check,sha)
from screen32 import pin,write_csv
sys.path.insert(0,str(REPORTS/"muc_26_6_29"))
from audit29 import verify_policy,original as audit
import reference24 as scorer

SPLITS=("all","exact","related","no_exact","unlinked","prior_holdout")
M=scorer.P["metrics"]


def select(row,name):
    s=row["stratum"]
    return name=="all" or name==s or (name=="no_exact" and s!="exact") or (
        name=="prior_holdout" and s=="unlinked" and row["prior_split"]=="test")


def load_all():
    verify_policy()
    pin(SOURCE.parent,"SHA256SUMS",["group_b/replay.json","group_b/audit.json"])
    screen=read(HERE/"screen.json")
    check(screen["lineage"]==sha(HERE/"lineage.csv"),"Sai nguồn")
    lineage={r["file"]:r for r in table(HERE/"lineage.csv")}
    meta=read(PRED/"capture.json")
    archived=read(SOURCE/"replay.json")
    check(meta["onnx"]==sha(OLD) and meta["metrics"]==M and meta["inputs"]==archived["manifest"]
          and meta["provider"]==["CPUExecutionProvider"] and len(meta["files"])==11,"Sai ONNX")
    check(all(meta["files"][k]==digest for k,digest in archived["files"].items()),"Sai nguồn dự đoán B")
    def get(name):
        data=gzip.decompress((PRED/(name+".gz")).read_bytes())
        check(hashlib.sha256(data).hexdigest()==meta["files"][name],name)
        return json.loads(data)
    gt=get("gt.json")
    check(hashlib.sha256(audit.canonical(gt).encode()).hexdigest()==audit.GT_SHA,"GT")
    check({i["file_name"] for i in gt["images"]}==set(lineage),"Ảnh valid")
    counts=Counter(a["image_id"] for a in gt["annotations"])
    for i in gt["images"]:
        r=lineage[i["file_name"]]
        check(i["source_id"]==r["group"] and counts[i["id"]]==int(r["boxes"]),r["file"])
    preds={}
    for k in LABELS:
        for px in (640,960):
            rows=get(f"{k}_{px}.json")
            audit.predictions(rows,gt)
            preds[k,px]=rows
    return gt,lineage,preds


def fixed(gt,pred,lin,k,px):
    anns,ds=defaultdict(list),defaultdict(list)
    for a in gt["annotations"]:
        anns[a["image_id"]].append(a)
    for d in pred:
        if d["score"]>=M["operating_score"]:
            ds[d["image_id"]].append(d)
    for im in gt["images"]:
        i=im["id"]
        row=lin[im["file_name"]]
        rem=anns[i][:]
        tp=fp=small_tp=0
        for d in sorted(ds[i],key=lambda d:-d["score"])[:M["max_predictions"]]:
            ious=[scorer.iou(d["bbox"],a["bbox"]) for a in rem]
            if ious and max(ious)>=M["match_iou"]:
                tp+=1
                small_tp+=int(rem.pop(ious.index(max(ious)))["small"])
            else:
                fp+=1
        yield dict(model=k,px=px,file=row["file"],group=row["group"],stratum=row["stratum"],
                   tp=tp,fp=fp,fn=len(rem),small_tp=small_tp,small_gt=sum(a["small"] for a in anns[i]),
                   negative_images=int(not anns[i]),negative_fp_images=int(not anns[i] and fp>0))


def paired(rows):
    # Sample complete source groups, using the same draws for the five models.
    out=[]
    for px in (640,960):
        sub=[r for r in rows if r["px"]==px and r["stratum"]=="unlinked"]
        ids=sorted({r["group"] for r in sub})
        n=len(ids)
        rng=np.random.default_rng(42)
        draw=rng.integers(n,size=(10000,n))
        f={}
        for k in LABELS:
            counts=np.array([[sum(r[a] for r in sub if r["model"]==k and r["group"]==g)
                              for a in ("tp","fp","fn")] for g in ids])
            tp,fp,fn=counts[draw].sum(axis=1).T
            denom=2*tp+fp+fn
            f[k]=np.divide(2*tp,denom,out=np.full(len(tp),np.nan),where=denom>0)
        for k in LABELS:
            if k==MODEL:
                continue
            diff=(f[MODEL]-f[k])*100
            diff=diff[np.isfinite(diff)]
            lo,hi=np.percentile(diff,[2.5,97.5])
            out.append(dict(px=px,comparison="old_minus_"+k,groups=n,draws=len(diff),seed=42,
                            low_pp=float(lo),high_pp=float(hi)))
    return out


def evaluate():
    gt,lin,preds=load_all()
    detailed=[r for (k,px),p in preds.items() for r in fixed(gt,p,lin,k,px)]
    replay={(x["model"],x["px"]):x["metrics"] for x in read(SOURCE/"replay.json")["comparisons"]}
    rows=[]
    for part in SPLITS:
        ims=[i for i in gt["images"] if select(lin[i["file_name"]],part)]
        ids={i["id"] for i in ims}
        ann=[a for a in gt["annotations"] if a["image_id"] in ids]
        groups=len({i["source_id"] for i in ims})
        check(len(ids)>0 and len(ann)>0,part)
        for px in (640,960):
            for k in LABELS:
                truth=dict(images=ims,annotations=[dict(a) for a in ann],categories=gt["categories"])
                detections=[d for d in preds[k,px] if d["image_id"] in ids]
                metrics=scorer.metrics(truth,detections,M)
                if part=="all" and k!=MODEL:
                    check(all(math.isclose(val,replay[k,px][name],abs_tol=1e-10)
                              for name,val in metrics.items()),(k,px,"replay"))
                batch=[r for r in detailed if r["model"]==k and r["px"]==px and select(lin[r["file"]],part)]
                for field in ("tp","fp","fn","small_tp","small_gt","negative_images","negative_fp_images"):
                    check(sum(r[field] for r in batch)==metrics[field],(k,px,part,field))
                rows.append(dict(subset=part,model=k,px=px,images=len(ids),groups=groups,boxes=len(ann),**metrics))
        print(part,len(ids),groups,len(ann),rows[-1]["small_gt"],flush=True)
    write_csv(HERE/"scores.csv",rows)
    write_csv(HERE/"per_image.csv",detailed)
    write_csv(HERE/"bootstrap.csv",paired(detailed))
    save(HERE/"scoring.json",dict(gt=audit.GT_SHA,metrics=M,scorer=sha(REPORTS/"muc_26_6_24/reference24.py"),
         pycocotools=version("pycocotools"),numpy=np.__version__,inputs=sha(PRED/"capture.json"),
         files={name:sha(HERE/name) for name in ("scores.csv","per_image.csv","bootstrap.csv","lineage.csv","screen.json")}))
    print("OK · 8/8 điểm CPU mới khớp replay · 5 ONNX × 2 kích thước × 6 tập")


if __name__=="__main__":
    evaluate()
