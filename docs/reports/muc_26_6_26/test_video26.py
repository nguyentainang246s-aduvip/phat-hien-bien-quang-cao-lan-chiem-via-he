"""Regression tests for 26.6.26. Run as a script from the project root."""
import csv
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import score26 as s
import verify26 as v
from video26 import HERE, ROOT, cases, read, sha, save, check


def rows(folder,name):
    with (folder/(name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


class Scoring(unittest.TestCase):
    def test_one_to_one(self):
        items=[dict(key="a",group="VIOLATION"),dict(key="b",group="NORMAL")]
        official=[dict(row_type="ground_truth",object_id=k,matched_track_id=i)
                  for i,k in enumerate(("a","b"),1)]
        events=[dict(ref=k,track=i) for k,i in (("a",1),("a",1),("a",3),("b",2))]
        hits=s.classify(items,events,official)
        self.assertEqual([e["kind"] for e in events],["hit","duplicate","unmatched","NORMAL"])
        self.assertEqual(hits["a"],2)
        self.assertEqual(sum(e["repeat_at_positive"] for e in events),2)

    def test_no_positive_no_metrics(self):
        result=s.tot({},[],[],dict(true_positives=0,false_positives=0,false_negatives=0,
                                   true_negatives=0,precision=None,recall=None,f1_score=None))
        self.assertIsNone(result["event_f1"])
        self.assertIsNone(result["event_precision"])

    def test_technical_refs(self):
        items=[dict(key=k,group=k) for k in ("inside","moving","outside","review")]
        events=[dict(ref=k) for k in ("inside","inside","moving","outside","review","lost")]
        s.classify(items,events)
        self.assertEqual([x["kind"] for x in events],
                         ["hit","duplicate","moving","outside","review","unmatched"])

    def test_scale(self):
        c=dict(width=1280,height=720)
        self.assertEqual(s.short_edge(dict(box=[0,0,32,70]),c),16)
        self.assertIsNone(s.short_edge(dict(path=[]),c))

    def test_truck_gate(self):
        self.assertEqual(s.truck_region(1,[650,500,760,600]),"truck")
        self.assertEqual(s.truck_region(100,[650,500,760,600]),"unassigned")
        self.assertEqual(s.truck_region(1,[10,10,110,100]),"unassigned")

    def test_missing_reacquisition(self):
        summary,_,_=s.truck({},[],s.references("S03"))
        self.assertIsNone(summary["id_back"])
        self.assertIsNone(summary["between_live_s"])


class Trace(unittest.TestCase):
    folder=HERE/"trial_local"

    def test_counts(self):
        pool=cases()
        for role,n,m,k in (("gt",45,43,9),("regression",29,16,3)):
            data=[(t,c) for name,c in pool.items() if c["role"]==role for t in s.references(name)]
            pos=[(t,c) for t,c in data if t["group"] in ("VIOLATION","inside")]
            self.assertEqual((len(data),len(pos),sum(s.short_edge(t,c)<16 for t,c in pos)),(n,m,k))

    def test_both_trials(self):
        for folder,count,records in ((self.folder,26,113),(HERE/"trial_six",12,60)):
            m=read(folder/"checksums.json")
            self.assertEqual(sha(HERE/"report26.py"),m["report_script"])
            for name,h in m["files"].items():
                if name=="traces.zip" and not (folder/name).exists():
                    continue  # Local archives are excluded from source control.
                self.assertEqual(sha(folder/name),h,name)
            meta=read(folder/"inputs.json")
            self.assertEqual(meta["mode"],"trial")
            self.assertEqual(len(read(folder/"index.json")),count)
            writes=rows(folder,"writes")
            self.assertEqual(len(writes),count)
            self.assertEqual(sum(int(r["saved"]) for r in writes),records)
            self.assertEqual(sum(int(r["jpeg_verified"]) for r in writes),3*records)
            self.assertTrue(all(int(r["emitted"])==int(r["saved"])+int(r["dedup"]) for r in writes))

    def test_baselines(self):
        for r in rows(self.folder,"gt"):
            base=next(x for x in rows(HERE.parent/"muc_26_6_11","video")
                      if list(x.values())[:3]==["skip2" if r["hz"]=="8" else "skip11","full","demo"])
            self.assertEqual(list(base.values())[3:7],[r[k] for k in ("tp","fp","fn","tn")])
            self.assertEqual((r["small_tp"],r["small_n"]),("8","9"))
        for r in rows(self.folder,"regression"):
            base=next(x for x in rows(HERE.parent/"muc_26_6_19","summary")
                      if x["hz"]==r["hz"] and x["model"]=="demo")
            for k,l in (("hits","inside_hit"),("small_hits","small_hit"),("alerts","alerts"),("live","live")):
                self.assertEqual(r[k],base[l])
        for r in rows(self.folder,"truck"):
            old=next(x for x in rows(HERE.parent/"muc_26_6_19","truck")
                     if x["hz"]==r["hz"] and x["model"]=="demo")
            for k in ("id_pre","id_back","first_back","last_live","held","absent","truck_alerts","raw_truck_boxes"):
                self.assertEqual(r[k],old[k])

    def test_small_target(self):
        samples=[r for r in rows(self.folder,"small_s01") if r["hz"]=="2"]
        self.assertEqual(len(samples),20)
        self.assertEqual({r["track"] for r in samples},{"4"})
        self.assertAlmostEqual(max(float(r["segment_mean"]) for r in samples if float(r["seconds"])>=3),.39448)
        self.assertTrue(all(r["status"]=="SUSPECTED" for r in samples))

    def test_bad_index_and_corruption(self):
        with tempfile.TemporaryDirectory(dir=ROOT/"artifacts/runs") as tmp:
            path=Path(tmp)
            case={"test":dict(role="gt")}
            save(path/"inputs.json",dict(mode="trial",cases=case,models={"B_26n":{}},rates=[2],config={}))
            with patch.object(v,"cases",return_value=case):
                for index in ({},{"B_26n/2/test.json":"0"*64}):
                    save(path/"index.json",index)
                    save(path/"B_26n/2/test.json",{})
                    save(path/"capture.json",dict(inputs=sha(path/"inputs.json"),index=sha(path/"index.json")))
                    with self.assertRaises(ValueError):
                        v.verify(path)

    def test_replay_archive(self):
        for folder in (self.folder,HERE/"trial_six"):
            archive=folder/"traces.zip"
            if not archive.exists():
                self.skipTest("Cần traces.zip cục bộ")
            with tempfile.TemporaryDirectory(dir=ROOT/"artifacts/runs") as tmp,zipfile.ZipFile(archive) as z:
                path=Path(tmp)
                for name in [*read(folder/"index.json"),"capture.json","index.json","inputs.json"]:
                    f=path/name
                    check(f.resolve().is_relative_to(path.resolve()),name)
                    f.parent.mkdir(exist_ok=True,parents=True)
                    f.write_bytes(z.read(name))
                s.score(path)
                for name in read(folder/"provenance.json")["files"]:
                    self.assertEqual(sha(path/"scores"/(name+".csv")),sha(folder/(name+".csv")),name)
                tag=next(iter(read(path/"index.json")))
                (path/tag).write_bytes(b"{}")
                with self.assertRaises(ValueError):
                    v.verify(path)


if __name__=="__main__":
    unittest.main(verbosity=2)
