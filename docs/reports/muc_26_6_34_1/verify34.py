"""Cross-check the recorded inputs, CSV joins, thresholds and optional SQLite files."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import zipfile

from analyze34 import HERE, MODELS, PLAN, RATES, GRID, sha, table, index, analyze
from evidence34 import ROOT, audit
from sensitivity34 import sensitivity
from page34 import render

PRE = HERE.parent/"muc_26_6_30/group_b"


def match(name, rows):
    rendered = [{k:"" if x is None else str(x) for k,x in row.items()} for row in rows]
    assert table(name)==rendered, name


def check_source():
    proof = json.loads((HERE/"sweep.json").read_text("utf8"))
    capture = json.loads((HERE/"capture.json").read_text("utf8"))
    assert sha(PRE/"checksums.json")==proof["source"]==PLAN["checksums_sha256"]==capture["inputs"]
    assert sha(HERE/"capture.json")==proof["capture"]
    for name,digest in proof["scripts"].items():
        assert sha(HERE/name)==digest
    assert sha(HERE/"capture34.py")==capture["script"]
    assert sha(HERE.parent/"muc_26_6_33/probe33.py")==capture["probe"]
    assert sha(HERE.parent/"muc_26_6_26/score26.py")==proof["scoring"]
    for name,digest in json.loads((PRE/"checksums.json").read_text("utf8"))["files"].items():
        assert sha(PRE/name)==digest,name
    meta = json.loads((PRE/"inputs.json").read_text("utf8"))
    for n,d in meta["config"].items():
        assert sha(Path(n))==d, n
    for m in meta["models"].values():
        assert sha(Path(m["path"]))==m["sha"]
    for c in meta["cases"].values():
        assert sha(Path(c["video"]))==c["sha"] and sha(Path(c["roi"]))==c["roi_sha"]
    assert capture["sha256"]==sha(HERE/"tracker_inputs.json.gz")
    samples = json.loads(gzip.decompress((HERE/"tracker_inputs.json.gz").read_bytes()))["records"]
    assert len(samples)==104 and sum(map(len,samples.values()))==5120
    with zipfile.ZipFile(PRE/"traces.zip") as z:
        for tag,s in samples.items():
            base=json.loads(z.read(tag+".json"))
            assert [p[0] for p in s]==base["result"]["inference_times"]
            for (_,objs),frame in zip(s,base["trace"],strict=True):
                for t,old in zip(objs,frame["tracks"],strict=True):
                    assert t["box"]==old["b"] and t["track_id"]==old["id"] and t["conf"]==old["c"]
                    assert t["is_coasted"]==old["coast"] and (t["is_coasted"] or len(t["measured_box"])==4)
    assert proof["steps"]==56320 and proof["runs"]==1144
    for name,n in proof["baseline_rows"].items():
        rows=[r for r in table(name) if float(r["threshold"])==.4]
        refs=table(name,PRE)
        assert len(rows)==len(refs)==n
        for x,y in zip(rows,refs,strict=True):
            assert all(x[k]==v for k,v in y.items()), name
    print("OK · SHA-256 sources, 104 baseline traces, 5120 PTS sequences/steps, 6 baseline tables including 419 alerts")


def check_scores():
    groups=index()
    summary,changes,options,selected=analyze()
    match("summary",summary)
    match("changes",changes)
    match("options",options)
    match("sensitivity",sensitivity())
    assert selected==37 and [r["pct"] for r in options if r["eligible"]]==[40,39,38,37,36]
    for row in summary:
        p,k,h=row["pct"],row["model"],row["hz"]
        g=groups[p,k,h]
        counts=Counter(r["eval_result"] for r in g["official"])
        tp,fp,fn,tn=[counts[x] for x in ("TP","FP","FN","TN")]
        assert [tp,fp,fn,tn]==[row[x] for x in ("tp","fp","fn","tn")]
        assert tp+fn==43 and tn==2 and sum(r["row_type"]=="ground_truth" for r in g["official"])==45
        assert row["f1"]==2*tp/(2*tp+fp+fn)
        assert row["precision"]==tp/(tp+fp) and row["recall"]==tp/43
        assert row["small_tp"]==sum(r["small"]=="True" and r["verdict"]=="TP" for r in g["items"])
        assert [sum(r["group"]==x for r in g["items"]) for x in
                ("VIOLATION","NORMAL","inside","outside","moving","review")]==[43,2,16,7,1,5]
        gt={(r["video_id"],r["matched_track_id"],r["object_id"]) for r in g["official"] if r["eval_result"]=="TP"}
        hit={(r["scene"],r["track"],r["assigned"]) for r in g["events"] if r["role"]=="gt" and r["kind"]=="hit"}
        assert gt==hit and len(gt)==row["hits"]==tp
        assert sum(e["role"]=="gt" and e["kind"]!="hit" for e in g["events"])==row["event_fp"]==fp
        assert sum(e["role"]=="regression" for e in g["events"])==row["reg_hits"]
        assert all(e["kind"]=="hit" for e in g["events"] if e["role"]=="regression")
        assert not any(row[f] for f in ("truck","reg_extra","duplicates","spatial_repeats"))
        assert all(float(e["mean_at_alert"])>=p/100 and int(e["track"])>0 and
                   int(e["frame"])%(24//h)==1 and float(e["observed"])>=3 for e in g["events"])
        t,=g["truck"]
        assert t["id_pre"]==t["id_back"] and len(json.loads(t["alert_s"]))==1
    assert len(changes)==129 and len(table("events"))==4733
    for h in RATES:
        assert [(int(groups[37,k,h]["gt"][0]["tp"]),int(groups[37,k,h]["gt"][0]["fp"])) for k in MODELS]==[
            (38,0),(39,0),(38,0),(37,1)]
        assert {(r["model"],r["ref"]) for r in changes if r["pct"]==37 and r["hz"]==h and r["old"]=="FN"}=={
           ("B_11n","V1_OBJ_6"),("B_12n","V4_OBJ_5"),("B_26n","V6_OBJ_14")}
        assert [int(groups[33,"B_v8n",h]["gt"][0][f]) for f in ("tp","fp","fn","small_tp")]==[40,0,3,8]
    print("OK · 11 thresholds × 4 models × 2 rates · 3996 verdict rows · 4733 events · 129 changes · 56 sensitivity rows")


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--with-db",action="store_true")
    args=cli.parse_args()
    if not __debug__ or Path.cwd()!=ROOT:
        raise ValueError("Run from project root without -O")
    check_source()
    check_scores()
    for r in table("examples"):
        assert sha(HERE/r["path"])==r["sha256"]
    assert (HERE/"index.html").read_text("utf8")==render()
    print("OK · HTML and nine evidence files")
    if args.with_db:
        match("examples",audit())


if __name__=="__main__":
    main()