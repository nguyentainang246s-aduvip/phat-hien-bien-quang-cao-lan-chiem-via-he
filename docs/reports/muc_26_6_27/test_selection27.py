"""Tests only. All fabricated fixtures stay in a temporary folder and are discarded."""
import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

import decision27 as d
import evidence27 as e
from select27 import report, write


def save(path, value):
    path.write_text(json.dumps(value,allow_nan=False),"utf8")


def fake_hash(s):
    return sha256(("unit-test-"+s).encode()).hexdigest()


def fake_row(k):
    return dict(model=k,px=320 if k.startswith("A_") else 640,hz=2,tp=35,fp=1,fn=8,
                small_tp=90,ap=.5,truck_alerts=0,saved_gt_hits=35)


def fake_pair():
    metric=dict(ap=.50,ap50=.65,tp=400,fp=2,fn=198,small_tp=90,small_gt=127,negative_images=17,
                negative_fp_images=1,small_recall=90/127,f1=800/1000)
    return dict(pt=metric.copy(),onnx=metric.copy(),conversion=dict(passed=True,delta_ap=0,delta_small_recall=0))


class Rules(unittest.TestCase):
    def setUp(self):
        self.rows={k:fake_row(k) for k in d.RUNS}
        self.rows["A_26n"].update(tp=43,fn=0,fp=0)

    def test_locked(self):
        d.verify_policy()

    def test_ssd_can_lead(self):
        self.rows["A_ssdlite"].update(fp=0,small_tp=0,ap=.01)
        self.assertEqual(d.rank(list(self.rows.values()))["shortlist"],["A_ssdlite"])

    def test_small_then_ap(self):
        self.rows["B_v8n"].update(small_tp=91,ap=.1)
        self.rows["B_11n"].update(ap=.99)
        self.assertEqual(d.rank(list(self.rows.values()))["shortlist"],["B_v8n"])
        self.rows["B_11n"].update(small_tp=91)
        self.assertEqual(d.rank(list(self.rows.values()))["shortlist"],["B_11n"])

    def test_tied_no_laptop_tiebreak(self):
        self.rows["B_12n"].update(total_p95_ms=.01)
        result=d.rank(list(reversed(self.rows.values())))
        self.assertEqual(set(result["shortlist"]),d.CANDIDATES)
        self.assertIsNone(result["pi4_selection"])

    def test_no_candidates(self):
        for k in d.CANDIDATES:
            self.rows[k]["truck_alerts"]=1
        self.assertEqual(d.rank(list(self.rows.values()))["shortlist"],[])

    def test_no_actual_alerts(self):
        self.rows["B_12n"].update(tp=43,fn=0,fp=0,saved_gt_hits=0)
        result=d.rank(list(self.rows.values()))
        self.assertNotIn("B_12n",result["shortlist"])
        self.assertEqual(self.rows["B_12n"]["status"],"NO_SAVED_HIT")

    def test_missing_or_duplicate(self):
        rows=list(self.rows.values())
        for bad in (rows[1:],rows+[rows[0]],rows[:-1]+[rows[0]]):
            with self.assertRaises(ValueError):
                d.rank(bad)

    def test_wrong_rate_wrong_size_and_nan(self):
        for delta in ({"px":960},{"hz":8},{"ap":float("nan")},{"tp":-1}):
            with self.assertRaises(ValueError):
                d.rank([{**r,**delta} for r in self.rows.values()])

    def test_conversion_forged_pass(self):
        pair=fake_pair()
        pair["onnx"]["ap"]=.52
        pair["conversion"]["delta_ap"]=.02
        with self.assertRaises(ValueError):
            d.valid_pair(pair)

    def test_trial_rejected(self):
        with self.assertRaisesRegex(ValueError,"TRIAL"):
            e.cpu(d.REPORTS/"muc_26_6_25/trial_local","",{})
        for name in ("trial_local","trial_six"):
            with self.assertRaisesRegex(ValueError,"TRIAL"):
                e.video_source(e.VIDEO/name,"",{},"")

    def test_gt_recount(self):
        rows=[r for r in e.cpu25.table(e.VIDEO/"trial_local/official.csv") if r["hz"]=="2"]
        c,by=e.official(rows)
        self.assertEqual((c["tp"],c["fp"],c["fn"],c["tn"]),(40,1,3,2))
        self.assertEqual(by["videotest6"]["fp"],1)
        self.assertAlmostEqual(e.f1(c),80/84)
        with self.assertRaises(ValueError):
            e.official(rows+[rows[0]])


def fixture_audit(path):
    hashes={k:fake_hash(k) for k in d.RUNS}
    runs={k:dict(status="ok",sources=["UNIT_TEST"],hashes={"best.onnx":h},
                 valid={str(px):fake_pair() for px in d.SIZES[k]}) for k,h in hashes.items()}
    save(path,dict(ready=True,version="26.6.24",dataset="v15_1_final",issues=[],runs=runs,
                   fit_sha256=d.prepare.P["dataset"]["sha256"],gt_sha256=d.prepare.GT))
    return hashes


def fixture_cpu(root,audit_sha,hashes):
    root.mkdir()
    m=dict(mode="audited",version="26.6.25",metrics=d.prepare.P["metrics"],audit_sha256=audit_sha,
           fit_sha256=d.prepare.P["dataset"]["sha256"],models={k:dict(sha256=h) for k,h in hashes.items()},
           images={str(n):fake_hash(str(n)) for n in range(198)})
    save(root/"inputs.json",m)
    stamp=d.sha(root/"inputs.json")
    cfg=dict(threads=4,images=198,rounds=3,warmup=20,seconds=0,require_pi4=False)
    mode="AUDITED_VALID"
    plan=d.bench.plan(m)
    save(root/"run.json",dict(mode=mode,manifest_sha256=stamp,config=cfg,profiles=plan))
    summary=[]
    for k,px in plan:
        key=f"{k}_{px}"
        raw=[dict(image=n,pre_ns=1000000,ort_ns=2000000,post_ns=1000000,total_ns=4000000,rss_bytes=2**20)
             for n in sorted(m["images"])]*3
        write(root/(key+".csv"),raw)
        save(root/(key+".json"),dict(model=k,size=px,config=cfg,host={"device":"UNIT_TEST"},
             manifest_sha256=stamp,model_sha256=hashes[k],providers=["CPUExecutionProvider"],
             samples_sha256=d.sha(root/(key+".csv")),rounds=[dict(cpu_ns=10**9,wall_ns=10**9)]*3))
        row=dict(model=k,px=px,threads=4,rounds=3,samples=594,mode=mode,rss_peak_mib=1,cpu_process_pct=100,wall_fps=198)
        for stage,ms in (("ort",2),("total",4)):
            row.update({stage+"_"+a:ms for a in ("mean_ms","p50_ms","p95_ms","p99_ms")})
            row[stage+"_fps"]=1000/ms
        summary.append(row)
    write(root/"summary.csv",summary)
    save(root/"complete.json",dict(mode=mode,profiles=10,files={p.name:d.sha(p) for p in root.iterdir()}))
    return stamp


def fixture_video(root,audit_sha,hashes,manifest):
    root.mkdir()
    base=d.read(e.VIDEO/"trial_local/inputs.json")
    save(root/"inputs.json",dict(mode="audited",cases=base["cases"],config=base["config"],rates=[8,2],
         audit_sha=audit_sha,pack_sha=manifest,models={k:dict(sha=h) for k,h in hashes.items()}))
    tables={n:[] for n in ("gt","regression","truck","official","timing","writes","events")}
    runs={}
    for k,h in sorted(e.GRID):
        head=dict(mode="audited",model=k,hz=h)
        # 1 FP-free true alert per model and rate. None in the regression scenes.
        first=next(obj for obj,label in e.LABELS.items() if label=="VIOLATION")
        for (vid,obj),label in e.LABELS.items():
            result="TP" if (vid,obj)==first else ("FN" if label=="VIOLATION" else "TN")
            tables["official"].append(dict(**head,video_id=vid,object_id=obj,gt_label=label,
                                     eval_result=result,row_type="ground_truth"))
        tables["gt"].append(dict(**head,clips=6,targets=43,small_n=9,small_tp=0,tp=1,fp=0,fn=42,tn=2,
                                 f1=2/44,hits=1,event_fp=0,event_fn=42,alerts=1))
        tables["regression"].append(dict(**head,clips=7,targets=16,small_n=3,alerts=0,hits=0,moving=0,
                                         outside=0,unmatched=0,review=0,duplicates=0,switches=0))
        tables["truck"].append(dict(**head,truck_alerts=0,raw_truck_boxes=0,id_pre="",id_back=""))
        for n,c in base["cases"].items():
            tag=f"{k}/{h}/{n}"
            hit=int(n==first[0])
            common=dict(**head,scene=n,role=c["role"],frames=c["frames"])
            steps=c["frames"]*h//24
            tables["timing"].append(dict(**common,steps=steps,alerts=hit,n320=steps if k[0]=="A" else 0,
                                         n640=steps if k[0]=="B" else 0,n960=0))
            tables["writes"].append(dict(**common,emitted=hit,saved=hit,dedup=0,db_sha=fake_hash(tag),jpeg_verified=3*hit))
            if hit:
                tables["events"].append(dict(**common,track=1,kind="hit",assigned=first[1]))
            runs[tag]=dict(calls=[dict(id=1,ok=True,saved=1,duplicate=0)]*hit,records=[{}]*hit,db_sha=fake_hash(tag))
    for name,rows in tables.items():
        write(root/(name+".csv"),rows)
    save(root/"index.json",{t+".json":fake_hash(t) for t in runs})
    save(root/"capture.json",dict(inputs=d.sha(root/"inputs.json"),index=d.sha(root/"index.json")))
    cap=d.sha(root/"capture.json")
    save(root/"monitor.json",dict(app=d.sha(d.ROOT/"main.py"),monitor=d.sha(e.VIDEO/"monitor26.py"),capture=cap,runs=runs))
    save(root/"provenance.json",dict(mode="audited",capture=cap,verify=d.sha(e.VIDEO/"verify26.py"),
         score=d.sha(e.VIDEO/"score26.py"),files={n:d.sha(root/(n+".csv")) for n in tables if n!="writes"}))
    save(root/"checksums.json",dict(report_script=d.sha(e.VIDEO/"report26.py"),
                                    files={p.name:d.sha(p) for p in root.iterdir()}))


class Integration(unittest.TestCase):
    def test_complete_pipeline_on_temporary_fixtures(self):
        with tempfile.TemporaryDirectory(dir=d.ROOT/"artifacts/runs") as tmp:
            base=Path(tmp)
            a,c,v,out=[base/k for k in ("audit.json","cpu","video","results")]
            ids=fixture_audit(a)
            manifest=fixture_cpu(c,d.sha(a),ids)
            fixture_video(v,d.sha(a),ids,manifest)
            result=report(a,c,v,out)
            self.assertEqual(set(result["shortlist"]),d.CANDIDATES)
            self.assertIsNone(result["pi4_selection"])
            for n,length in (("images",10),("priority",6),("videos",12),("sensitivity",6)):
                self.assertEqual(len(e.cpu25.table(out/(n+".csv"))),length)
            with self.assertRaises(FileExistsError):
                report(a,c,v,out)
            with self.assertRaises(ValueError):
                e.video_source(v,"wrong",ids,manifest)
            (v/"gt.csv").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                report(a,c,v,base/"bad")
            self.assertFalse((base/"bad").exists())
            (c/"summary.csv").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                e.cpu(c,d.sha(a),ids)


if __name__=="__main__":
    unittest.main(verbosity=2)
