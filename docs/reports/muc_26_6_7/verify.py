"""Recompute the pairwise comparison and match new trace hashes to the frozen archive."""
from compare import analyze
from measure import D, META, ROOT, load, sha, require
from pathlib import Path
from statistics import median
import csv,hashlib,json,sys,zipfile,re

def verify():
    rows=analyze()
    with (D/"comparison.csv").open(encoding="utf-8-sig") as f:
        require(list(csv.DictReader(f))==[{k:str(v) for k,v in x.items()} for x in rows],"CSV mismatch")
    for name in META["models"]:
        full=[r for r in rows if r["model"]==name and r["mode"]=="full"]
        a,b=[median(r[phase+"_startup_ms"] for r in full) for phase in ("before","after")]
        print(name,"%.2f -> %.2f ms, %.2f%%"%(a,b,100*(a-b)/a))
    print("Matched pairs",len(rows),"steps",20*len(rows),"alerts",sum(r["alerts"] for r in rows),
          "records",sum(r["records"] for r in rows),"dedup",sum(r["dedup"] for r in rows))
    base=D.parent/"muc_26_6_5"
    data=load(D/"replay.json")
    sources=data["inputs"]
    require(sources==dict(tracker=sha(ROOT/"src/tracking/tracker.py"),driver=sha(D/"replay.py"),
            reference=sha(base/"results.json"),archive=sha(base/"traces.zip")),"replay inputs")
    index=load(base/"results.json")["trace_index"]["files"]
    require(len(index)==104 and set(data["runs"])==set(index),"replay coverage")
    steps=alerts=0
    with zipfile.ZipFile(base/"traces.zip") as z:
        for tag,h in index.items():
            payload=z.read(tag+".json")
            require(hashlib.sha256(payload).hexdigest()==h,tag)
            old=json.loads(payload)
            signature=hashlib.sha256(json.dumps(old["trace"],sort_keys=True,allow_nan=False).encode()).hexdigest()
            row=data["runs"][tag]
            require(signature==row["trace_sha"]==row["reference_trace_sha"],tag)
            require(row["sessions"]==1 and row["steps"]==len(old["trace"]) and
                    row["alerts"]==len(old["diag"]["alerts"]),tag)
            steps+=row["steps"]
            alerts+=row["alerts"]
    require(steps==2048,steps)
    print("Matched 104 runs,",steps,"steps,",alerts,"alerts")
    if "--numbers" in sys.argv:
        return
    for x in re.findall(r'\]\(([^)]+)\)',(D/"README.md").read_text("utf8")):
        require((D/x.split("#")[0]).exists(),x)
    paths=sorted(p for p in D.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.name!="SHA256SUMS")
    paths.append(ROOT/"tests/test_tracker_startup.py")
    def entry(p):
        name=p.relative_to(D).as_posix() if p.is_relative_to(D) else "../../../"+p.relative_to(ROOT).as_posix()
        return sha(p)+"  "+name
    lines=[entry(p) for p in paths]
    manifest=D/"SHA256SUMS"
    if sys.argv[1:]==["--seal"]:
        require(not manifest.exists(),"already sealed")
        manifest.write_text("\n".join(lines)+"\n","utf8")
    require(lines==manifest.read_text("utf8").splitlines(),"changed report files")
    print("OK",len(paths),"file hashes, links and source revision")
if __name__=="__main__":
    verify()
