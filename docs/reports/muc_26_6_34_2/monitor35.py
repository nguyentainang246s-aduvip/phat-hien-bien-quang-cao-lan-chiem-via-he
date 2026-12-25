"""Check selected association replays with real ONNX, main.py and isolated evidence writes."""
from run35 import *
import tempfile, csv
from monitor34 import run_one,monitor26


def tags(snaps):
    # Re-run the three diagnostic clips for each experimental setting at 2 Hz.
    rows=set()
    for variant in list(VAR)[1:]:
        for tag in ("B_11n/2/video_test3","B_26n/2/videotest5","B_26n/2/videotest6"):
            rows.add((variant,tag))
    for k in MODELS:
        rows.add(("match90",k+"/2/S03"))
    for k in MODELS:
        # Independent check of a changed 640/960 schedule for each model if present.
        pool=[(n,tag) for n in list(VAR)[1:] for tag,s in snaps[n].items()
              if tag.startswith(k+"/") and s["changed"]]
        if pool:
            rows.add(min(pool,key=lambda x: (x[1].split("/")[1],x[0],x[1])))
    return sorted(rows)


def main():
    m=inputs()
    v.cv2.setNumThreads(1)
    v.torch.set_num_threads(1)
    v.torch.set_num_interop_threads(1)
    with (HERE/"events.csv").open(encoding="utf-8-sig",newline="") as f:
        events=list(csv.DictReader(f))
    p=read(HERE/"proof.json")
    check(all(sha(HERE/n)==h for n,h in p["outputs"].items()),"inputs")
    snaps=json.loads(gzip.decompress((HERE/"tracks.json.gz").read_bytes()))
    load_cfg=monitor26.app.load_settings
    original=v.TemporalVerifier.process_frame
    total=tags(snaps)
    rows=[]
    data={}
    WORK.mkdir(exist_ok=True,parents=True)
    for n,tag in total:
        k,h,scene=tag.split("/")
        snap=snaps[n][tag]
        expected=[dict(track_id=int(e["track"]),frame=int(e["frame"]),box=json.loads(e["bbox"]))
                  for e in events if (e["variant"],e["model"],e["hz"],e["scene"])==(n,k,h,scene)]
        observed=[]
        def settings():
            cfg=load_cfg()
            cfg["tracking"]["tracker_config"]=config(n)
            return cfg
        def watch(self,*args,**kw):
            items=original(self,*args,**kw)
            tracks=[v.track_data(t) for t in items]
            observed.append([[x["id"],x["b"],x["c"],x["coast"],x["state"],x["sec"],x["alert"]] for x in tracks])
            return items
        folder=Path(tempfile.mkdtemp(dir=WORK,prefix=n+"_"))/"run"
        with patch.object(monitor26.app,"load_settings",settings),patch.object(v.TemporalVerifier,"process_frame",watch):
            row=run_one(folder,m["cases"][scene],k,m["models"][k],int(h),expected,.4)
        check(observed==snap["history"],(n,tag,"history"))
        data[n+"/"+tag]=dict(row,folder=folder.relative_to(ROOT).as_posix())
        rows.append(dict(variant=n,tag=tag,steps=len(observed),changed=snap["changed"],alerts=len(expected),
                         saved=len(row["records"]),jpeg=3*len(row["records"]),db_sha=row["db_sha"]))
        print(len(rows),len(total),n,tag,len(expected),flush=True)
    check(inputs()==m,"source changed")
    scoring.csv_write(HERE/"monitor.csv",rows)
    save(HERE/"monitor.json",dict(source=sha(HERE/"proof.json"),app=sha(ROOT/"main.py"),
        wrapper=sha(Path(__file__)),runs=data))


if __name__=="__main__":
    main()