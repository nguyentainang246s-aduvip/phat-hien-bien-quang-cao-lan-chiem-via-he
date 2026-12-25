"""Recompute counts, label changes, diagnostics and verify isolated monitor evidence."""
import json, gzip, hashlib, sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path
from page36 import HERE, table, analyze, V, render

ROOT=HERE.parents[2]
PRE=HERE.parent/"muc_26_6_30/group_b"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text("utf8"))


def check_score():
    from controls36 import run
    proof=read(HERE/"proof.json")
    assert proof["inputs"]==sha(PRE/"checksums.json")
    for base,data in ((HERE,proof["files"]),(HERE.parent/"muc_26_6_34_1",proof["prior"]),(ROOT,read(PRE/"inputs.json")["config"])):
        for f,h in data.items():
            assert sha(base/f)==h,f
    histories=json.loads(gzip.decompress((HERE/"history.json.gz").read_bytes()))
    assert set(histories)==set(V) and all(len(batch)==104 for batch in histories.values())
    assert proof["runs"]==1144
    assert sum(len(s) for batch in histories.values() for s in batch.values())==proof["steps"]==56320
    assert sum(int(x["coast"]) for x in table("credits"))==13827
    from boundary36 import compare
    checks=compare()
    assert checks==table("boundary") and len(checks)==30
    assert all((x["result"],x["line"])==(("fail","44") if x["variant"]=="gap30" else ("pass","")) for x in checks)
    print("Boundary · 24 pass, 6 incompatible gap30 cases (test_observation_time.py:44)")
    trials=run()
    assert len(trials)==572 and table("controls")==[{k:str(v) if v is not None else "" for k,v in x.items()} for x in trials]
    rows,changes=analyze()
    assert table("summary")==rows and table("changes")==changes and len(changes)==15
    assert (HERE/"index.html").read_text("utf8")==render(rows,changes)
    assert len(rows)==88
    print("OK · 1144 replays, 56320 steps, 13827 held boxes, 572 controls, 15 verdict changes")
    official=table("official")
    events=table("events")
    timeline=table("timeline")
    for r in rows:
        k=r["variant"],r["model"],r["hz"]
        match=lambda x:(x["variant"],x["model"],x["hz"])==k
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
        assert alerts==json.loads(r["alert_s"]) and len(alerts)==int(k!=("sec40","B_v8n","8"))
        assert all(x["status"]=="live" or x["alert"]=="False" for x in steps)
        back=next(x for x in steps if int(x["frame"])>=133 and x["status"]=="live")
        assert back["frame"]=="133" and float(back["time"])==5.5
        conf=next((x["time"] for x in steps if int(x["frame"])>=133 and x["status"]=="live" and x["state"]=="CONFIRMED"),"")
        assert conf==r["confirmed_after_s"],(k,conf,r)
    print("variant Hz TP FP FN eventFP engineeringHits")
    for n in V:
        for h in ("2","8"):
            sample=[r for r in rows if r["variant"]==n and r["hz"]==h]
            print(n,h,*[sum(int(x[f]) for x in sample) for f in ("tp","fp","fn","event_fp","reg_hits")])


def check_db():
    records=steps=0
    for src in ("monitor",):
        proof=read(HERE/(src+".json"))
        assert proof["app"]==sha(ROOT/"main.py") and proof["script"]==sha(HERE/"monitor36.py")
        assert proof["source"]==sha(HERE/"proof.json")
        assert proof["runner"]==sha(HERE.parent/"muc_26_6_34_1/monitor34.py")
        rows=table(src)
        assert len(proof["runs"])==len(rows)==34
        for row in rows:
            run=proof["runs"][row["variant"]+"/"+row["tag"]]
            folder=(ROOT/run["folder"]).resolve()
            assert folder.is_relative_to(ROOT/"artifacts/runs/sweep_26_6_34_3")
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
    assert records==175 and steps==1280
    print("OK · 34 isolated monitors, 1280 steps, 175 saved alerts, 525 verified JPEGs")


if __name__=="__main__":
    if not __debug__ or Path.cwd()!=ROOT:
        raise RuntimeError("Run at project root without -O")
    check_score()
    check_db()