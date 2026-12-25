"""Observe the unchanged production verifier on clips with missed targets."""
import argparse
import csv
import gc
import gzip
import hashlib
import json
from pathlib import Path
import sys
from contextlib import redirect_stdout
from unittest.mock import patch
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PRE=HERE.parent/"muc_26_6_30/group_b"
OUT=ROOT/"artifacts/runs/audit_26_6_33"
PACK=ROOT/"artifacts/runs/audit_26_6_29/pack_b"
sys.path.insert(0,str(HERE.parent/"muc_26_6_26"))
import video26 as v
from video26 import check,read,sha,save
from verify_report import table


def targets():
    return [r for r in table(PRE/"items.csv") if r["verdict"]=="FN" or
            (r["group"]=="inside" and int(r["emitted"])==0)]


def key(r):
    return f'{r["model"]}/{r["hz"]}/{r["scene"]}'


def inputs():
    stamp=read(PRE/"checksums.json")["files"]
    for n,digest in stamp.items():
        check(Path(n).name==n and sha(PRE/n)==digest,n)
    m=read(PRE/"inputs.json")
    check(v.cases()==m["cases"] and m["rates"]==[2,8] and len(m["models"])==4,"cases")
    check(all(sha(Path(n))==h for n,h in m["config"].items()),"code changed")
    check(sha(PACK/"manifest.json")==m["pack_sha"] and all(sha(Path(p["path"]))==p["sha"]
          for p in m["models"].values()),"models")
    return m


def rerun(m,tag):
    model,h,scene=tag.split("/")
    hz=int(h)
    case=m["cases"][scene]
    path=m["models"][model]["path"]
    original=v.TemporalVerifier.process_frame
    candidate=v.tracking.ObjectTracker._candidate
    observed=[]
    rejected=[]
    def observe_candidate(self,raw_id,box,score,*args,**kwargs):
        item=candidate(self,raw_id,box,score,*args,**kwargs)
        if item is None:
            rejected.append([int(raw_id),list(map(int,box)),float(score)])
        return item

    def observe(self,*args,**kwargs):
        result=original(self,*args,**kwargs)
        check(self.min_avg_confidence==0.4 and self.confirm_seconds==3 and
              self.min_observation_ratio==0.75 and self.source_fps==hz,"thresholds")
        samples=[]
        for obj in result:
            rec=self.track_records.get(obj["track_id"],{})
            conf=[c for _,c in rec.get("viol_confs",())]
            span=min(self.observation_window,self.current_frame_index-rec["first_step"]+1) if conf else 0
            samples.append(dict(reason=obj["suspect_reason"],avg=sum(conf)/len(conf) if conf else None,
                count=len(conf),valid=len(rec.get("valid_steps",())),span=span,
                V=obj.get("velocity_px_s"),suppressed=bool(rec.get("suppressed"))))
        observed.append(dict(samples=samples,rejected=list(rejected)))
        rejected.clear()
        return result
    with patch.object(v.TemporalVerifier,"process_frame",observe),patch.object(v.tracking.ObjectTracker,"_candidate",observe_candidate):
        x=v.capture(case,model,path,hz)
    v.validate(x,case,model,path,hz)
    check(len(observed)==len(x["trace"]),tag)
    return x["trace"],observed


def run():
    v.cv2.setNumThreads(1)
    v.torch.set_num_threads(1)
    v.torch.set_num_interop_threads(1)
    m=inputs()
    tags=sorted({key(r) for r in targets()})
    index=read(PRE/"index.json")
    OUT.mkdir(exist_ok=True,parents=True)
    print(len(tags),"runs",len(targets()),"missed",flush=True)
    records={}
    with zipfile.ZipFile(PRE/"traces.zip") as z,(OUT/"engine.log").open("a",encoding="utf8") as log:
        for n,tag in enumerate(tags,1):
            ref=z.read(tag+".json")
            check(hashlib.sha256(ref).hexdigest()==index[tag+".json"],tag)
            cache=OUT/(tag+".json")
            head=dict(source=index[tag+".json"],script=sha(Path(__file__)))
            if not cache.exists() or read(cache)["head"]!=head:
                with redirect_stdout(log):
                    trace,observed=rerun(m,tag)
                expected=json.loads(ref)["trace"]
                check(len(expected)==len(trace),tag)
                for x,y in zip(trace,expected):
                    for field in y:
                        check(x[field]==y[field],(tag,x["f"],field,str(x[field])[:90],str(y[field])[:90]))
                save(cache,dict(head=head,observed=observed))
                gc.collect()
            records[tag]=read(cache)
            print(n,tag,len(records[tag]["observed"]),"OK",flush=True)
    check(inputs()==m,"changed")
    payload=json.dumps(records,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()
    (HERE/"observations.json.gz").write_bytes(gzip.compress(payload,mtime=0))
    save(HERE/"proof.json",dict(runs=len(tags),misses=len(targets()),steps=sum(len(x["observed"]) for x in records.values()),
        observations=sha(HERE/"observations.json.gz"),inputs=sha(PRE/"checksums.json"),script=sha(Path(__file__))))
    print("OK",len(tags),"reproduced")


if __name__=="__main__":
    run()
