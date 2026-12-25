"""Independent tally and invariants. Run after capture38, experiment38, monitor38."""
from pathlib import Path
from collections import Counter,defaultdict
from statistics import mean
import csv,hashlib,json,math,sqlite3
from contextlib import closing

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PRE=HERE.parent/"muc_26_6_37"
WORK=ROOT/"artifacts/runs/sweep_26_6_38"

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()
def read(path):
    return json.loads(path.read_text("utf-8-sig"))
def table(name,folder=HERE):
    with (folder/(name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))
def write(name,rows):
    with (HERE/(name+".csv")).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
def event(row):
    return (row["hz"],row["mode"],row["scene"],row["frame"])
def run():
    if not __debug__ or ROOT!=Path.cwd():
        raise RuntimeError("Run from project root without -O")
    m=read(HERE/"primary.json")
    plan=read(HERE/"protocol.json")
    ref=read(PRE/"inputs.json")
    assert sha(HERE/"capture38.py")==m["capture"] and sha(HERE/"protocol.json")==m["protocol"]
    assert sha(PRE/"inputs.json")==m["source"]
    for f,h in ref["sources"].items():
        assert sha(Path(f))==h
    for item in ref["cases"].values():
        assert sha(Path(item["video"]))==item["sha"] and sha(Path(item["roi"]))==item["roi_sha"]
    for tag,digest in m["inputs"].items():
        assert sha(WORK/(tag+".json"))==digest
    summaries=table("summary")
    assert len(m["inputs"])==26 and len(summaries)==16
    t={name:table(name) for name in ["calls","scores","votes","timings","primary_cost","alerts","regression","truck"]}
    assert len(t["timings"])==10240 and len(t["primary_cost"])==1280
    modes={"base",*(f"conf{x:g}" for x in plan["thresholds"]),*plan["secondary"]}
    assert {(x["mode"],x["hz"]) for x in summaries}=={(k,str(h)) for h in plan["rates"] for k in modes}
    passed={}
    costs=[]
    diff=[]
    orig=table("scores",PRE)
    for s in summaries:
        hz,mode=s["hz"],s["mode"]
        def take(k):
            return [r for r in t[k] if r["hz"]==hz and r.get("mode",mode)==mode]
        baseline={r["object_id"]:r["eval_result"] for r in orig if r["hz"]==hz and r["view"]=="full"}
        vals=take("scores")
        outputs={r["object_id"]:r["eval_result"] for r in vals}
        assert len(outputs)==len(vals) and len(baseline)==45 and baseline.keys()<=outputs.keys()
        if mode=="base":
            assert outputs==baseline
        for k,v in outputs.items():
            if v!=baseline.get(k):
                diff.append(dict(hz=hz,mode=mode,object_id=k,before=baseline.get(k,"unlabelled"),after=v))
        tp,fp,fn,tn=(list(outputs.values()).count(k) for k in ("TP","FP","FN","TN"))
        assert (tp,fp,fn,tn)==tuple(int(s[k]) for k in ["true_positives","false_positives","false_negatives","true_negatives"])
        assert tp+fn==43 and math.isclose(float(s["f1_score"]),2*tp/(2*tp+fp+fn))
        reg=take("regression")
        base_reg={r["assigned"] for r in t["regression"] if r["hz"]==hz and r["mode"]=="base"}
        reg_set={r["assigned"] for r in reg if r["kind"]=="hit"}
        assert len(reg_set)==int(s["reg_hits"]) and len(reg)-len(reg_set)==int(s["reg_extra"])
        assert len(take("alerts"))==int(s["emitted"])==tp+fp+len(reg)
        assert all(float(r["seconds"])>=3 for r in take("alerts"))
        assert len(take("truck"))==1 and take("truck")[0]["truck_alerts"]==s["truck_alerts"]
        guard=not fp and fn<5 and all(outputs[k]=="TP" for k,v in baseline.items() if v=="TP")
        guard=guard and base_reg<=reg_set and len(reg_set)==len(reg) and s["truck_alerts"]=="0"
        passed[mode,hz]=guard
        primary=take("primary_cost")
        calls=take("calls")
        assert len(primary)==len(take("timings"))==128*int(hz)
        assert len({event(c) for c in calls})==len(calls)
        assert {event(c) for c in calls}=={event(r) for r in take("votes")}
        assert all(int(c["size"])==plan["secondary"][mode] for c in calls)
        cpu=sum(float(r["cpu_ms"]) for r in calls)
        cpu_base=sum(float(r["cpu_ms"]) for r in primary)
        wall=[float(r["wall_ms"]) for r in calls]
        costs.append(dict(hz=hz,mode=mode,guard=guard,primary_calls=len(primary),extra_calls=len(calls),
                  cpu_primary_ms=cpu_base,cpu_extra_ms=cpu,cpu_extra_pct=round(100*cpu/cpu_base,3),
                  mean_extra_call_ms=round(mean(wall),3) if wall else "",max_extra_call_ms=max(wall,default=""),
                  assisted=sum(r["assisted"]=="True" for r in take("alerts"))))
    histories=defaultdict(list)
    accepted=set()
    for r in t["votes"]:
        history=histories[(r["mode"],r["hz"],r["scene"],r["track"],r["start"])]
        frame=int(r["frame"])
        assert float(r["seconds"])+1e-9>=3 and float(r["avg"])<plan["base"]
        assert len(history)<3 and (not history or frame-history[-1][0]>=24)
        ok=bool(r["score"])
        if ok:
            assert float(r["score"])>=.4 and float(r["iou"])>=.5
        history.append((frame,ok))
        n=sum(g and frame-f<=60 for f,g in history)
        assert n==int(r["votes"]) and (r["accepted"]=="True")==(ok and n>=2)
        if ok and n>=2:
            accepted.add((event(r),r["track"]))
    assert accepted=={(event(r),r["track"]) for r in t["alerts"] if r["assisted"]=="True"}
    write("changes",diff)
    write("cost",costs)
    print("OK · 26 primary runs · 208 verifier runs · 10,240 steps ·",len(t["scores"]),"scores")
    print("Both rates:",sorted(k for k in modes if passed[k,"2"] and passed[k,"8"]))
    return t

def verify_monitor(t):
    runs=table("monitor")
    assert len(runs)==30 and len({r["path"] for r in runs})==30
    keys=lambda r:(r["mode"],r["hz"],r["scene"])
    assert {keys(r) for r in runs}=={(mode,hz,scene) for hz in ("2","8") for mode,names in (
        ("roi640",read(PRE/"inputs.json")["cases"]),("conf0.375",["video_test","videotest6"])) for scene in names}
    for row in runs:
        directory=ROOT/row["path"]
        db=directory/"isolated.db"
        assert db.resolve().is_relative_to(WORK) and sha(db)==row["db"]
        with closing(sqlite3.connect(db.as_uri()+"?mode=ro&immutable=1",uri=True)) as con:
            con.row_factory=sqlite3.Row
            items=con.execute("select * from violations order by id").fetchall()
        assert len(items)==int(row["saved"])==sum(keys(r)==keys(row) for r in t["alerts"])
        assert 3*len(items)==int(row["jpeg"])
        assert int(row["calls"])==sum(keys(r)==keys(row) for r in t["calls"])
        for r in items:
            assert r["status"]=="pending"
            for col,h in [("raw","raw"),("crop","crop"),("full","evidence")]:
                img=Path(r[col+"_image_path"])
                assert img.resolve().is_relative_to(directory.resolve()) and sha(img)==r[h+"_sha256"]
    for m in ["roi640","conf0.375"]:
        a=[r for r in runs if r["mode"]==m]
        print("Monitor",m,len(a),"runs",sum(int(r["saved"]) for r in a),"records",sum(int(r["jpeg"]) for r in a),"JPEGs")

if __name__=="__main__":
    verify_monitor(run())
