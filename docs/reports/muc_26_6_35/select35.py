"""Choose within audited group B only. Does not change deployment or the six-run selector."""
from collections import Counter
from fractions import Fraction
import csv, hashlib, json, math, sys, zipfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def stage(n):
    return HERE.parent/f"muc_26_6_{n}"

sys.path.insert(0,str(stage(27)))
from decision27 import verify_policy, valid_pair, POLICY

AUDIT=stage(29)/"group_b"
VIDEO=stage(30)/"group_b"
CPU=stage(31)
MODELS=("B_v8n","B_11n","B_12n","B_26n")
# Project decision after evaluating laptop trade-offs. Never used in rankkey().
PROJECT_MODEL="B_11n"
SOURCES={}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def source(f):
    data=f.read_bytes()
    SOURCES[f.relative_to(ROOT).as_posix()]=digest(data)
    return data


def read(f):
    return json.loads(source(f))


def rows(f):
    return list(csv.DictReader(source(f).decode("utf-8-sig").splitlines()))


def write(name,records):
    with (HERE/name).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=records[0].keys())
        w.writeheader()
        w.writerows(records)


def select(data,k,h):
    return [x for x in data if x["model"]==k and int(x["hz"])==h]


def f1(tp,fp,fn):
    return Fraction(2*tp,2*tp+fp+fn)


def rankkey(row,omit=None):
    tp,fp,fn=[row[f]-int(omit[f] if omit else 0) for f in ("tp","fp","fn")]
    return f1(tp,fp,fn),Fraction(row["small_tp"],127),row["ap"]


def collect():
    verify_policy()
    assert read(stage(27)/"protocol.json")==POLICY
    assert set(MODELS)=={x for x in POLICY["candidates"] if x.startswith("B_")}
    assert POLICY["primary_hz"]==2 and POLICY["base_px"]["B"]==640
    audit=read(AUDIT/"audit.json")
    replay=read(AUDIT/"replay.json")
    assert replay["audit"]==digest((AUDIT/"audit.json").read_bytes())
    assert audit["dataset"]==POLICY["dataset"] and not audit["issues"]
    assert not audit["ready"] and {k for k,r in audit["runs"].items() if r["status"]=="missing"}=={"A_26n","A_ssdlite"}
    inputs=read(VIDEO/"inputs.json")
    assert inputs["mode"]=="audited" and set(inputs["models"])==set(MODELS)
    for f,h in inputs["config"].items():
        assert digest(source(ROOT/f))==h,f
    for f,h in read(VIDEO/"checksums.json")["files"].items():
        assert digest(source(VIDEO/f))==h,f
    gt=rows(VIDEO/"official.csv")
    summaries=rows(stage(30)/"summary.csv")
    clips=rows(stage(30)/"per_clip.csv")
    cpu=rows(CPU/"comparison.csv")
    valid=rows(AUDIT/"valid.csv")
    watches=rows(VIDEO/"writes.csv")
    assert len(watches)==104
    lineage=rows(stage(32)/"lineage.csv")
    assert len(lineage)==198 and sum(int(x["exact"]) for x in lineage)==149
    records=[]
    images=[]
    weights={}
    for k in MODELS:
        r=audit["runs"][k]
        assert r["status"]=="ok" and set(r["valid"])=={"640","960"}
        file,prefix=r["sources"][0].split("!/")
        archive=Path(file)
        assert digest(archive.read_bytes())==replay["models"][k]["zip_sha"]
        with zipfile.ZipFile(archive) as z:
            weights[k]={f:z.read(prefix+"/"+f) for f in ("best.pt","best.onnx")}
        for f,data in weights[k].items():
            assert digest(data)==r["hashes"][f]
        sha=digest(weights[k]["best.onnx"])
        path=ROOT/inputs["models"][k]["path"]
        assert digest(source(path))==sha==inputs["models"][k]["sha"]==replay["models"][k]["onnx"]
        for px in ("640","960"):
            v=valid_pair(r["valid"][px])
            valid_row,=[x for x in valid if x["model"]==k and x["eval_px"]==px and x["format"]=="onnx"]
            c,=[x for x in cpu if x["source"]=="group_b" and x["model"]==k and x["px"]==px]
            assert c["sha256"]==sha and float(c["model_mib"])==path.stat().st_size/2**20
            raw=rows(CPU/"group_b"/f"{k}_{px}.csv")
            assert len(raw)==594 and all(len({x["image"] for x in raw if x["trial"]==str(i)})==198 for i in range(1,4))
            ns=sorted(int(x["total_ns"]) for x in raw)
            at=.95*(len(ns)-1)
            p95=(ns[int(at)]+(ns[int(at)+1]-ns[int(at)])*(at-int(at)))/1e6
            measured=dict(total_fps=len(ns)*1e9/sum(ns),total_p95_ms=p95,rss_peak_mib=max(int(x["rss_bytes"]) for x in raw)/2**20)
            assert all(math.isclose(float(c[f]),val,rel_tol=1e-10) for f,val in measured.items())
            metrics={f:v[f] for f in ("precision","recall","f1","ap50","ap","small_tp","small_gt","small_recall")}
            assert all(float(valid_row[f])==val for f,val in metrics.items())
            images.append(dict(model=k,label=c["label"],px=px,**metrics,**measured,model_mib=float(c["model_mib"]),onnx_sha256=sha))
        rates={}
        for h in (2,8):
            s,=select(summaries,k,h)
            byclip=select(clips,k,h)
            watches_k=select(watches,k,h)
            assert len(byclip)==len(watches_k)==13
            assert sum(int(w["saved"]) for w in watches_k)==int(s["saved"]) and all(int(w["jpeg_verified"])==3*int(w["saved"]) for w in watches_k)
            labels=select(gt,k,h)
            for clip in byclip:
                if clip["role"]=="gt":
                    counts=Counter(x["eval_result"].lower() for x in labels if x["video_id"]==clip["scene"])
                    assert all(counts[f]==int(clip[f]) for f in ("tp","fp","fn","tn"))
            tp,fp,fn=[int(s[f]) for f in ("tp","fp","fn")]
            assert tp+fn==43 and math.isclose(float(f1(tp,fp,fn)),float(s["f1"]))
            assert int(s["truck_alerts"])<=POLICY["max_s03_truck_alerts"] and int(s["gt_saved_hits"])>=POLICY["min_saved_gt_hits"]
            rates[h]=s
        s=rates[2]
        im=images[-2]
        records.append(dict(model=k,label=im["label"],**{f:int(s[f]) for f in ("tp","fp","fn","gt_saved_hits","reg_hits","truck_alerts")},
                            video_f1=float(s["f1"]),video_f1_8hz=float(rates[8]["f1"]),reg_hits_8hz=int(rates[8]["reg_hits"]),
                            small_tp=im["small_tp"],small_recall=im["small_recall"],ap=im["ap"],onnx_sha256=sha))
    assert len(set(x["onnx_sha256"] for x in records))==4
    records.sort(key=rankkey,reverse=True)
    assert rankkey(records[0])>rankkey(records[1])
    sensitivity=[]
    scenes=sorted({x["scene"] for x in clips if x["role"]=="gt"})
    assert len(scenes)==6
    for scene in scenes:
        scores={}
        for r in records:
            omit,=[x for x in select(clips,r["model"],2) if x["scene"]==scene]
            scores[r["model"]]=rankkey(r,omit)
        leaders=sorted(k for k,v in scores.items() if v==max(scores.values()))
        sensitivity.append(dict(omit=scene,**{k:float(v[0]) for k,v in scores.items()},leader=",".join(leaders)))
    return records,images,sensitivity,weights,audit


def main():
    if not __debug__ or Path.cwd()!=ROOT:
        raise RuntimeError("Run from project root without -O")
    ranked,images,sensitivity,weights,audit=collect()
    write("ranking.csv",ranked)
    write("detectors.csv",images)
    write("sensitivity.csv",sensitivity)
    k=PROJECT_MODEL
    chosen,=[row for row in ranked if row["model"]==k]
    leader=ranked[0]
    assert leader["model"]=="B_v8n" and chosen["video_f1"]==leader["video_f1"]
    assert chosen["video_f1_8hz"]==leader["video_f1_8hz"]
    for px in ("640","960"):
        by_model={row["model"]:row for row in images if row["px"]==px}
        assert by_model[k]["total_p95_ms"]<by_model[leader["model"]]["total_p95_ms"]
        assert by_model[k]["model_mib"]<by_model[leader["model"]]["model_mib"]
        assert by_model[k]["rss_peak_mib"]>by_model[leader["model"]]["rss_peak_mib"]
    src=audit["runs"][k]
    decision=dict(scope="project_model_group_B_only",dataset=audit["dataset"],selected=k,ranked=[r['model'] for r in ranked],
                  full_six_run_protocol_complete=False,missing=["A_26n","A_ssdlite"],pi4_verified=False,
                  test_used_for_selection=False,default_files_replaced=False,train_px=960,base_px=640,confirm_px=960,
                  best_epoch=src["best_epoch"],zip=Path(src["sources"][0].split("!")[0]).name,
                  fit_sha256=audit["fit_sha256"],sha256={f:digest(b) for f,b in weights[k].items()},
                  ranking_leader=leader["model"],ranking_policy=POLICY["ranking"],
                  selection_basis="post_experiment_engineering_choice",
                  rationale="Equal video F1, lower laptop P95 and smaller ONNX, higher peak RSS.",
                  pi4_selection=None,pi4_comparison_required=[k,leader["model"]],
                  summary=chosen,sensitivity=sensitivity)
    manifest=(json.dumps(decision,indent=2,ensure_ascii=False)+"\n").encode()
    (HERE/"selection.json").write_bytes(manifest)
    (HERE/"sources.json").write_bytes((json.dumps(SOURCES,indent=2,sort_keys=True)+"\n").encode())
    bundle=HERE/(k+"_v15_1_final.zip")
    content=dict(weights[k],selection=manifest)
    content["selection.json"]=content.pop("selection")
    with zipfile.ZipFile(bundle,"w") as z:
        for f,data in content.items():
            z.writestr(zipfile.ZipInfo(f),data,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(bundle) as z:
        assert z.testzip() is None and set(z.namelist())==set(content)
        for f,data in content.items():
            assert z.read(f)==data
    print("OK",k,"ordered candidates",[(x["model"],x["video_f1"],x["small_tp"]) for x in ranked])
    print("OK leave one clip out",[(r["omit"],r["leader"]) for r in sensitivity])
    print("OK ZIP",digest(bundle.read_bytes()),"ONNX",decision["sha256"]["best.onnx"])


if __name__=="__main__":
    main()
