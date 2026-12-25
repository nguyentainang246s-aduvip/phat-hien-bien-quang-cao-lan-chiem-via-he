"""Spot checks with the production CLI on actual videos and separate SQLite databases."""
from sweep36 import *
from monitor34 import run_one,monitor26
import csv,tempfile

def table(name):
    with (HERE/(name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def tags():
    found={(n,k,str(h),"S03") for n in ("gap25","gap30") for k in MODELS
           for h in ([2] if n=="gap25" else RATES)}
    found.update((n,"B_11n","2","S03") for n in ("sec20","sec25","sec35","sec40","dense85","dense67","gap10"))
    official=table("official")
    key=lambda r:(r["model"],r["hz"],r["object_id"])
    base={key(r):r["eval_result"] for r in official if r["variant"]=="base"}
    for r in official:
        if base.get(key(r))!=r["eval_result"]:
            found.add((r["variant"],r["model"],r["hz"],r["video_id"]))
    return sorted(found)


def main():
    m=inputs()
    v.cv2.setNumThreads(1)
    v.torch.set_num_threads(1)
    v.torch.set_num_interop_threads(1)
    check(all(sha(HERE/f)==s for f,s in read(HERE/"proof.json")["files"].items()),"source changed")
    hist=json.loads(gzip.decompress((HERE/"history.json.gz").read_bytes()))
    events=table("events")
    cfg0=monitor26.app.load_settings
    process=v.TemporalVerifier.process_frame
    rows=[]
    all_runs={}
    work=ROOT/"artifacts/runs/sweep_26_6_34_3"
    work.mkdir(parents=True,exist_ok=True)
    keys=tags()
    for name,k,h,n in keys:
        tag=f"{k}/{h}/{n}"
        expected=[dict(track_id=int(e["track"]),frame=int(e["frame"]),box=json.loads(e["bbox"]))
                  for e in events if (e["variant"],e["model"],e["hz"],e["scene"])==(name,k,h,n)]
        observed=[]
        def settings():
            cfg=cfg0()
            cfg["temporal"].update(V[name])
            return cfg
        def watch(self,*args,**kw):
            check(all(getattr(self,f)==x for f,x in dict(PLAN["baseline"],**V[name]).items()),"overrides")
            items=process(self,*args,**kw)
            observed.append([[x["id"],x["sec"],x["state"],x["alert"],x["coast"],x["b"]]
                             for x in map(v.track_data,items)])
            return items
        folder=Path(tempfile.mkdtemp(dir=work,prefix=name+"_"))/"run"
        with patch.object(monitor26.app,"load_settings",settings),patch.object(v.TemporalVerifier,"process_frame",watch):
            r=run_one(folder,m["cases"][n],k,m["models"][k],int(h),expected,.4)
        check(observed==hist[name][tag],(name,tag,"monitor mismatch"))
        rows.append(dict(variant=name,tag=tag,steps=len(observed),alerts=len(expected),saved=len(r["records"]),
                         jpeg=len(r["records"])*3,db_sha=r["db_sha"]))
        all_runs[name+"/"+tag]=dict(r,folder=folder.relative_to(ROOT).as_posix())
        print(len(rows),len(keys),name,tag,len(expected),flush=True)
    check(inputs()==m,"drift")
    scoring.csv_write(HERE/"monitor.csv",rows)
    save(HERE/"monitor.json",dict(source=sha(HERE/"proof.json"),script=sha(Path(__file__)),app=sha(ROOT/"main.py"),
         runner=sha(PRIOR/"monitor34.py"),runs=all_runs))

if __name__=="__main__":
    main()