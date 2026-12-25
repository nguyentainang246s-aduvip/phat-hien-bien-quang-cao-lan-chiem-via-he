"""Source screening on validation images only, without consulting model scores."""
import csv
import hashlib
import sys
import zipfile
from collections import Counter,defaultdict
import cv2
import numpy as np
from infer32 import HERE,ROOT,REPORTS,PACK,SPLIT,HISTORY,prepare,read,sha,table,check,save
sys.path.insert(0,str(HISTORY))
from scan import family,norm


def write_csv(path,rows):
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def pin(root,stamp,files):
    hashes={name:digest for digest,name in (s.split("  ",1) for s in (root/stamp).read_text("utf8").splitlines())}
    for f in files:
        check(sha(root/f)==hashes[f],f)


def gray(data):
    pic=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_COLOR)
    return cv2.resize(cv2.cvtColor(pic,cv2.COLOR_BGR2GRAY),(256,160),interpolation=cv2.INTER_AREA)


def screen():
    pin(HISTORY,"SHA256SUMS",["inventory.csv","scan.py","training.csv","archives.json"])
    pin(SPLIT,"REPORT_SHA256",["manifest.csv","assignment.csv"])
    ref=read(HISTORY/"archives.json")["v13_clean"]["sha256"]
    archive=prepare.FIT.parent/"v13_clean.zip"
    check(sha(archive)==ref and sha(prepare.FIT)==prepare.P["dataset"]["sha256"],"ZIP")
    inv=[r for r in table(HISTORY/"inventory.csv") if r["version"]=="v13_clean"]
    tr=[r for r in inv if r["split"]=="train"]
    old={r["name"]:r for r in inv}
    mf={r["id"]:r for r in table(REPORTS/"kiem_toan_v13_7/manifest.csv")}
    plan={r["a_id"]:r for r in table(SPLIT/"assignment.csv") if r["split"]=="valid"}
    vm=table(SPLIT/"manifest.csv")
    valid=[r for r in vm if r["subset"]=="valid"]
    new_train=[r for r in vm if r["subset"]=="train"]
    check(len(valid)==len(plan)==198 and len(tr)==2140 and len(new_train)==1448,"counts")
    for key in ("group","image_sha256"):
        check(not {r[key] for r in new_train}&{r[key] for r in valid},"v15_1_final "+key)
    # Build lookup by stable source ID, earlier extended family and file hash.
    by=defaultdict(list)
    grays=[]
    with zipfile.ZipFile(archive) as z:
        check(sorted(p for p in z.namelist() if p.startswith("train/images/") and p.endswith(".jpg"))==
              sorted("train/images/"+r["name"] for r in tr),"train list")
        for i,r in enumerate(tr):
            data=z.read("train/images/"+r["name"])
            check(hashlib.sha256(data).hexdigest()==r["sha"],r["name"])
            grays.append(gray(data))
            for key,value in (("exact",r["sha"]),("source",r["source"]),
                              ("extended",r["extended_group"]),("family",family(r["name"]))):
                if value:
                    by[key,value].append(i)
    target=[]
    with zipfile.ZipFile(prepare.FIT) as z:
        for r in valid:
            m=mf[r["a_id"]]
            f=r["file"]
            check((r["source_file"],r["image_sha256"],plan[r["a_id"]]["source"],r["old"],r["group"])==
                  (m["filename"],m["image_sha256"],m["source_id"],m["split"],plan[r["a_id"]]["group"]),f)
            data=z.read("v15_1_final/valid/images/"+f)
            label=z.read("v15_1_final/valid/labels/"+f[:-4]+".txt")
            check(hashlib.sha256(data).hexdigest()==r["image_sha256"]==sha(PACK/"images"/f)
                  and hashlib.sha256(label).hexdigest()==r["label_sha256"],f)
            target.append(gray(data))
    # Apply the historical NCC cutoff to every pair, also horizontally flipped.
    x,y=norm(np.stack(target)),np.stack(grays)
    direct=x@norm(y).T
    mirrored=x@norm(y[:,:,::-1]).T
    scores=np.maximum(direct,mirrored)
    groups=defaultdict(set)
    records=[]
    for i,r in enumerate(valid):
        refname=r["source_file"]
        src=plan[r["a_id"]]["source"]
        group=r["group"]
        best=int(scores[i].argmax())
        evidence={}
        for key,val in (("exact",r["image_sha256"]),("source",src),
                        ("extended",old.get(refname,{}).get("extended_group")),("family",family(refname))):
            if val and by.get((key,val)):
                evidence[key]=by[key,val][0]
        if scores[i,best]>=.85:
            evidence["ncc"]=best
        if evidence:
            groups[group].add(r["file"])
        records.append(dict(file=r["file"],original=refname,prior_split=r["old"],source=src,group=group,
                            sha256=r["image_sha256"],boxes=int(r["boxes"]),exact=int("exact" in evidence),
                            evidence=" ".join(evidence),train_example=tr[next(iter(evidence.values()))]["name"] if evidence else "",
                            max_ncc=round(float(scores[i,best]),6),flip=int(mirrored[i,best]>direct[i,best]),
                            ncc_example=tr[best]["name"]))
    for r in records:
        links=sorted(groups[r["group"]])
        r["linked_via"]="" if r["evidence"] or not links else links[0]
        r["stratum"]="exact" if r["exact"] else ("related" if links else "unlinked")
    write_csv(HERE/"lineage.csv",records)
    stats={}
    for key in ("exact","related","unlinked"):
        batch=[r for r in records if r["stratum"]==key]
        stats[key]=dict(images=len(batch),groups=len({r["group"] for r in batch}),boxes=sum(r["boxes"] for r in batch),
                        prior=dict(Counter(r["prior_split"] for r in batch)))
    save(HERE/"screen.json",dict(archive_sha256=ref,fit_sha256=sha(prepare.FIT),
         train=len(tr),valid=len(valid),ncc_pairs=scores.size,ncc_threshold=.85,mirror=True,
         inventory=sha(HISTORY/"inventory.csv"),manifest=sha(SPLIT/"manifest.csv"),plan=sha(SPLIT/"assignment.csv"),
         legacy_manifest=sha(REPORTS/"kiem_toan_v13_7/manifest.csv"),lineage=sha(HERE/"lineage.csv"),stats=stats))
    print(stats)


if __name__=="__main__":
    cv2.setNumThreads(1)
    screen()
