"""Recompute counts, label changes, diagnostics and verify isolated monitor evidence."""
import json, gzip, hashlib, sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path
from page37 import HERE, table, analyze, V, render

ROOT=HERE.parents[2]
PRE=HERE.parent/"muc_26_6_30/group_b"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text("utf8"))


def check_score():
    from controls37 import run
    proof=read(HERE/"proof.json")
    assert proof["inputs"]==sha(PRE/"checksums.json")
    for base,data in ((HERE,proof["files"]),(HERE.parent/"muc_26_6_34_1",proof["prior"]),(ROOT,read(PRE/"inputs.json")["config"])):
        for f,h in data.items():
            assert sha(base/f)==h,f
    histories=json.loads(gzip.decompress((HERE/"history.json.gz").read_bytes()))
    assert set(histories)==set(V) and all(len(batch)==104 for batch in histories.values())
    assert proof["runs"]==1560
    assert sum(len(s) for batch in histories.values() for s in batch.values())==proof["steps"]==76800
    assert sum(int(x["coast"]) for x in table("credits"))==18855
    trials=run()
    assert len(trials)==2430 and table("controls")==[{k:str(v) if v is not None else "" for k,v in x.items()} for x in trials]
    rows,changes=analyze()
    assert table("summary")==rows and table("changes")==changes and len(changes)==2
    assert (HERE/"index.html").read_text("utf8")==render(rows,changes)
    assert len(rows)==120
    print("OK · 1560 replays, 76800 steps, 18855 held boxes, 2430 controls, 2 verdict changes")
    official=table("official")
    events=table("events")
    timeline=table("timeline")
    motion={}
    for entry in table("motion"):
        motion.setdefault((entry["variant"],entry["model"],entry["hz"],entry["ref"]),[]).append(entry)
    assert {(r["variant"],r["hz"],r["model"],r["object_id"],r["baseline"],r["result"]) for r in changes}=={
        ("off",h,"B_12n","V2_OBJ_7","FN","TP") for h in ("2","8")}
    example={x["frame"]:x for x in motion["base","B_12n","2","V2_OBJ_7"]}
    assert json.loads(example["49"]["box"])==[602,212,694,394] and example["49"]["seconds"]=="2.0"
    assert json.loads(example["61"]["box"])==[605,214,687,296] and example["61"]["seconds"]=="0.0"
    assert example["61"]["velocity"]=="48.09" and example["61"]["filter"]=="MOVING"
    for r in rows:
        k=r["variant"],r["model"],r["hz"]
        match=lambda x:(x["variant"],x["model"],x["hz"])==k
        assert r["carry_emitted"]==r["small_moving"]=="0"
        for ref,field in (("02.M","carry"),("V2_OBJ_7","rice"),("03.1","garage")):
            subset=motion.get((*k,ref),[])
            assert len(subset)==int(r[field+"_live"])
            assert sum(x["filter"]=="MOVING" for x in subset)==int(r[field+"_moving"])
            assert all(x["alert"]=="False" for x in subset if x["filter"]=="MOVING")
        counts=Counter(x["eval_result"] for x in official if match(x))
        tp,fp,fn=map(int,(r["tp"],r["fp"],r["fn"]))
        assert counts==Counter(TP=tp,FP=fp,FN=fn,TN=2) and tp+fn==43
        assert float(r["f1"])==2*tp/(2*tp+fn+fp)
        evt=Counter((x["role"],x["kind"]) for x in events if match(x))
        assert evt==Counter({("gt","hit"):int(r["hits"]),("gt","unmatched"):int(r["event_fp"]),("regression","hit"):int(r["reg_hits"])})
        assert r["hits"]==r["tp"] and int(r["alerts"])==tp+int(r["event_fp"])
        assert r["id_pre"]==r["id_back"]!="" and r["truck_alerts"]==r["reg_extra"]=="0"
        steps=[x for x in timeline if match(x)]
        assert len(steps)==10*int(k[2])
        alerts=[float(x["time"]) for x in steps if x["alert"]=="True"]
        assert alerts==json.loads(r["alert_s"]) and len(alerts)==1
        assert all(x["status"]=="live" or x["alert"]=="False" for x in steps)
        back=next(x for x in steps if int(x["frame"])>=133 and x["status"]=="live")
        assert back["frame"]=="133" and float(back["time"])==5.5
        conf=next((x["time"] for x in steps if int(x["frame"])>=133 and x["status"]=="live" and x["state"]=="CONFIRMED"),"")
        assert conf==r["confirmed_after_s"],(k,conf,r)
    print("variant Hz TP FP FN eventFP engineeringHits")
    for n in V:
        for h in ("2","8"):
            sample=[r for r in rows if r["variant"]==n and r["hz"]==h]
            totals=[sum(int(x[f]) for x in sample) for f in ("tp","fp","fn","event_fp","reg_hits")]
            assert totals==[149+int(n=="off"),1,23-int(n=="off"),1,59+int(h=="8")]
            print(n,h,*totals)


def check_db():
    records=steps=0
    for src in ("monitor",):
        proof=read(HERE/(src+".json"))
        assert proof["app"]==sha(ROOT/"main.py") and proof["script"]==sha(HERE/"monitor37.py")
        assert proof["source"]==sha(HERE/"proof.json")
        assert proof["runner"]==sha(HERE.parent/"muc_26_6_34_1/monitor34.py")
        rows=table(src)
        assert len(proof["runs"])==len(rows)==25
        for row in rows:
            run=proof["runs"][row["variant"]+"/"+row["tag"]]
            folder=(ROOT/run["folder"]).resolve()
            assert folder.is_relative_to(ROOT/"artifacts/runs/sweep_26_6_34_4")
            db=folder/"isolated.db"
            assert sha(db)==run["db_sha"]==row["db_sha"]
            with closing(sqlite3.connect(db.as_uri()+"?mode=ro&immutable=1",uri=True)) as conn:
                conn.row_factory=sqlite3.Row
                assert conn.execute("pragma integrity_check").fetchone()[0]=="ok"
                items=list(conn.execute("SELECT * FROM violations ORDER BY id"))
            assert len(items)==int(row["alerts"])==int(row["saved"])
            for rec,call,event in zip(items,run["calls"],run["alerts"],strict=True):
                assert rec["track_id"]==call["id"]==event["track_id"] and rec["status"]=="pending"
                assert call["box"]==event["box"]==[rec["bbox_"+s] for s in ("x1","y1","x2","y2")]
                for col,d in (("full_image_path","evidence_sha256"),("crop_image_path","crop_sha256"),("raw_image_path","raw_sha256")):
                    p=Path(rec[col]).resolve()
                    assert p.is_relative_to(folder) and sha(p)==rec[d]
            steps+=int(row["steps"])
            records+=len(items)
    assert records==54 and steps==1340
    print("OK · 25 isolated monitors, 1340 steps, 54 saved alerts, 162 verified JPEGs")


if __name__=="__main__":
    if not __debug__ or Path.cwd()!=ROOT:
        raise RuntimeError("Run at project root without -O")
    check_score()
    check_db()