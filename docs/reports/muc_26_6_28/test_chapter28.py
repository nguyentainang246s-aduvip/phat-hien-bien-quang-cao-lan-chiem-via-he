"""No training and no test split. Temporary integration inputs are not experimental data."""
import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import chapter28 as c
import test_selection27 as fixture
from verify28 import verify


def write(path,rows):
    with path.open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def example(base):
    a,cpu,v=base/"audit.json",base/"cpu",base/"video"
    hashes=fixture.fixture_audit(a)
    runs=c.read(a)
    for r in runs["runs"].values():
        r.update(epochs=10,best_epoch=7,steps=400,resumes=[])
    fixture.save(a,runs)
    manifest=fixture.fixture_cpu(cpu,c.sha(a),hashes)
    summary=c.table(cpu/"summary.csv")
    for row in summary:
        row.update(pre_mean_ms=1,post_mean_ms=1)
        name=cpu/(row["model"]+"_"+row["px"]+".json")
        log=c.read(name)
        log["host"].update(cpu="UNIT TEST",board="")
        fixture.save(name,log)
    write(cpu/"summary.csv",summary)
    for folder,stamp in [(cpu,"complete.json")]:
        check=c.read(folder/stamp)
        check["files"]={p.name:c.sha(p) for p in folder.iterdir() if p.name!=stamp}
        fixture.save(folder/stamp,check)
    fixture.fixture_video(v,c.sha(a),hashes,manifest)
    for name,values in dict(gt=dict(precision=1,recall=1/43),regression=dict(small_hits=0),
            truck=dict(between_live_s=""),official=dict(matched_track_id=""),writes=dict(wall_sec=10)).items():
        p=v/(name+".csv")
        rows=c.table(p)
        for r in rows:
            r.update(values)
        write(p,rows)
    rows=[dict(model=k,hz=h,group="VIOLATION",small=True,scene="video_test",verdict="FN")
          for k in hashes for h in (2,8) for _ in range(9)]
    write(v/"items.csv",rows)
    write(v/"timeline.csv",[dict(model=k,hz=h,time=i/h,status="absent")
                  for k in hashes for h in (2,8) for i in range(10*h)])
    pr=c.read(v/"provenance.json")
    pr["files"]={n:c.sha(v/(n+".csv")) for n in pr["files"]}
    fixture.save(v/"provenance.json",pr)
    checks=c.read(v/"checksums.json")
    checks["files"]={p.name:c.sha(p) for p in v.iterdir() if p.name!="checksums.json"}
    fixture.save(v/"checksums.json",checks)
    return a,cpu,v


def build_mock(base):
    args=example(base)
    out=base/"fake"
    build_data=c.build_data
    def watermark(*a,**kw):
        data=build_data(*a,**kw)
        data["label"]="DỮ LIỆU GIẢ LẬP   /   KIỂM THỬ"
        data["stem"]="ONLY_TEST"
        return data
    with patch.object(c,"build_data",watermark):
        c.build(out,False,*args)
    return out


class TestChapter(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(dir=c.ev.ROOT/"artifacts/runs")
        self.addCleanup(temp.cleanup)
        self.base=Path(temp.name)

    def test_trial(self):
        out=self.base/"trial"
        c.build(out,True)
        data=c.read(out/"tables.json")
        self.assertTrue(data["trial"])
        self.assertEqual(data["pages"][1]["tables"][0]["rows"][0][2:6],["40","1","3","2"])
        self.assertEqual(data["pages"][2]["tables"][0]["rows"][-1][2],1)
        self.assertEqual(data["pages"][4]["tables"][1]["rows"][0][3],56)
        self.assertFalse((out/"selection").exists())
        with self.assertRaises(ValueError):
            c.build(out,True)
        (out/"png/Hinh_4_01.png").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            verify(out)

    def test_full_mock(self):
        out=build_mock(self.base)
        data=c.read(out/"tables.json")
        self.assertEqual(len(data["pages"]),7)
        self.assertEqual([t["number"] for p in data["pages"] for t in p["tables"]],list(range(1,15)))
        self.assertEqual(len(data["pages"][0]["tables"][1]["rows"]),10)
        self.assertIsNone(c.read(out/"selection/decision.json")["pi4_selection"])

    def test_refuse_mixed_mode(self):
        with self.assertRaises(ValueError):
            c.build(self.base/"bad",True,video=c.VIDEO)
        with self.assertRaises(ValueError):
            c.build(self.base/"bad",False,cpu=c.CPU)
        self.assertFalse((self.base/"bad").exists())

    def test_tampered_input(self):
        a,cpu,v=example(self.base)
        (v/"gt.csv").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            c.build(self.base/"bad",False,a,cpu,v)
        self.assertFalse((self.base/"bad").exists())


if __name__=="__main__":
    unittest.main(verbosity=2)
