"""Recompute counts, label changes, diagnostics and verify isolated monitor evidence."""
import json, gzip, hashlib, sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path
import yaml
from page35 import HERE, table, analyze, V, render

ROOT=HERE.parents[2]
PRE=HERE.parent/"muc_26_6_30/group_b"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text("utf8"))


def check_score():
    proof=read(HERE/"proof.json")
    assert proof["inputs"]==sha(PRE/"checksums.json")
    assert proof["capture"]==sha(HERE.parent/"muc_26_6_34_1/capture.json")
    for name,h in proof["outputs"].items():
        assert sha(HERE/name)==h,name
    for name,h in read(PRE/"inputs.json")["config"].items():
        assert sha(Path(name))==h,name
    orig=yaml.safe_load(Path("configs/bytetrack_custom.yaml").read_text("utf8"))
    for name,mods in V.items():
        if name!="base":
            assert len(mods)==1 and yaml.safe_load((HERE/(name+".yaml")).read_text("utf8"))==dict(orig,**mods)
    snaps=json.loads(gzip.decompress((HERE/"tracks.json.gz").read_bytes()))
    assert set(snaps)==set(V) and all(len(rows)==104 for rows in snaps.values())
    assert sum(len(s["history"]) for rows in snaps.values() for s in rows.values())==30720
    assert sum(len(s["changed"]) for rows in snaps.values() for s in rows.values())==56
    rows,changes=analyze()
    for name,values in (("summary",rows),("changes",changes)):
        assert table(name)==[{k:str(v) for k,v in r.items()} for r in values]
    assert (HERE/"index.html").read_text("utf8")==render(rows)
    official=table("official")
    events=table("events")
    expected={}
    for r in rows:
        key=r["variant"],r["model"],r["hz"]
        matches=lambda x:(x["variant"],x["model"],x["hz"])==key
        result={x["object_id"]:x["eval_result"] for x in official if matches(x)}
        if r["variant"]=="base":
            expected[key[1:]]=result
        elif key==("match85","B_11n","2"):
            assert result==dict(expected[key[1:]],V3_OBJ_16="FN",UNMATCHED_video_test3_T7="FP")
        else:
            assert result==expected[key[1:]]
        c=Counter(result.values())
        tp,fp,fn=c["TP"],c["FP"],c["FN"]
        assert tp+fn==43 and c["TN"]==2 and float(r["f1"])==2*tp/(2*tp+fn+fp)
        assert (tp,fp,fn)==tuple(int(r[f]) for f in ("tp","fp","fn"))
        assert int(r["same_id"]) and not any(int(r[f]) for f in ("truck","duplicates","reg_extra"))
        assert int(r["reg_hits"])==(14 if key[1:]==("B_26n","2") else 15)
        hits=Counter((x["role"],x["kind"]) for x in events if matches(x))
        assert hits==Counter({("gt","hit"):tp,("gt","unmatched"):fp,("regression","hit"):int(r["reg_hits"])})
    assert len(rows)==48 and len(changes)==319
    print("OK · 624 video replays, 30720 steps, 56 scale changes, 48 model-rate-setting rows")
    for n in V:
        for h in ("2","8"):
            sample=[r for r in rows if r["variant"]==n and r["hz"]==h]
            print(n,h,"Hz · TP FP FN live switches",*[sum(int(x[f]) for x in sample) for f in ("tp","fp","fn","live","switches")])
    diag=table("diagnostics")
    assert len(diag)==360
    for ref,variant,count,peak in [("V5_OBJ_3","match90",17,.3205538461538462),("V6_OBJ_8","iou",11,.2967875)]:
        part=[r for r in diag if r["variant"]==variant and r["ref"]==ref]
        assert len(part)==20 and sum(bool(x["track"]) for x in part)==count
        assert max(float(x["mean"]) for x in part if x["reason"].startswith("CONF"))==peak
    print("OK · 360 diagnostic rows, official assignments, engineering hits, S03, HTML")


def check_db():
    records=steps=0
    for src in ("monitor","extra8"):
        proof=read(HERE/(src+".json"))
        assert proof["app"]==sha(ROOT/"main.py") and proof["wrapper"]==sha(HERE/"monitor35.py")
        assert proof["source"]==sha(HERE/"proof.json")
        if src=="extra8":
            assert proof["selection"]==sha(HERE/"spot35.py")
        rows=table(src)
        assert len(proof["runs"])==len(rows)==(23 if src=="monitor" else 3)
        for row in rows:
            run=proof["runs"][row["variant"]+"/"+row["tag"]]
            folder=(ROOT/run["folder"]).resolve()
            assert folder.is_relative_to(ROOT/"artifacts/runs/sweep_26_6_34_2")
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
    assert records==147 and steps==700
    print("OK · 26 isolated monitors, 700 steps, 147 saved alerts, 441 verified JPEGs")


if __name__=="__main__":
    if not __debug__ or Path.cwd()!=ROOT:
        raise RuntimeError("Run at project root without -O")
    check_score()
    check_db()