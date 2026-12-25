"""CPU benchmark unit tests, without loading candidate weights or touching any live service."""
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace as Struct
from unittest.mock import patch

import bench as b
import prepare as prep


class TestBenchmark(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def test_percentiles_and_throughput(self):
        t=b.timing([4_000_000,1_000_000,3_000_000,2_000_000])
        self.assertEqual(t["fps"],400)
        self.assertEqual(t["p50_ms"],2.5)
        self.assertAlmostEqual(t["p95_ms"],3.85)
        self.assertAlmostEqual(t["p99_ms"],3.97)
        for x in ([],[0],[10,-1]):
            with self.assertRaises(ValueError):
                b.timing(x)

    def test_round_weighting(self):
        rows=[dict(pre_ns=10,ort_ns=60,post_ns=30,total_ns=100,rss_bytes=i*b.MIB) for i in (20,21)]
        rounds=[dict(n=1,wall_ns=1000,cpu_ns=1200,system_pct=40,p50_ms=1,rss_median_mib=20),
                dict(n=1,wall_ns=3000,cpu_ns=4000,system_pct=80,p50_ms=1.5,rss_median_mib=21)]
        m=b.summarize(rows,rounds)
        self.assertEqual(m["process_cpu_pct"],130)
        self.assertEqual(m["system_cpu_pct"],70)
        self.assertEqual(m["wall_fps"],500000)
        self.assertEqual(m["rss_round_change_mib"],1)
        self.assertEqual(m["p50_round_change_pct"],50)
        self.assertIsNone(b.summarize(rows[:1],rounds[:1])["p50_round_change_pct"])

    def test_contract(self):
        m={"models":prep.RUNS}
        self.assertEqual(len(b.plan(m)),10)
        self.assertEqual(set(b.plan(m)),{(k,size) for k,r in prep.RUNS.items() for size in r["eval"]})
        self.assertEqual(b.plan(m,["A_ssdlite"]),[("A_ssdlite",320)])
        self.assertEqual(b.E2E,{k for k,r in prep.RUNS.items() if r["nms"] is False})
        with self.assertRaises(ValueError):
            b.plan(m,["D_26n"])

    def test_session_shapes_and_cpu_only(self):
        inp=Struct(shape=[1,3,320,320],type="tensor(float)")
        s=Struct(get_providers=lambda:["CPUExecutionProvider"],get_inputs=lambda:[inp],get_outputs=lambda:[inp])
        b.check_model(s,"A_ssdlite",320)
        for k,size in [("A_ssdlite",640),("B_v8n",640)]:
            with self.assertRaises(ValueError):
                b.check_model(s,k,size)
        inp.shape=["batch",3,"height","width"]
        b.check_model(s,"B_26n",960)
        with self.assertRaises(ValueError):
            b.check_model(s,"A_ssdlite",320)
        s.get_providers=lambda:["CUDAExecutionProvider","CPUExecutionProvider"]
        with self.assertRaises(ValueError):
            b.check_model(s,"B_26n",960)

    def test_pi_gate_and_missing_readings(self):
        env={}
        exec(prep.runtime(),env)
        board="Raspberry Pi 4 Model B Rev 1.4"
        with patch("platform.system",return_value="Linux"),patch("platform.machine",return_value="aarch64"):
            self.assertTrue(env["is_raspberry_pi_host"](board))
            self.assertFalse(env["is_raspberry_pi_host"]("Raspberry Pi 5 Model B Rev 1.0"))
        with patch("platform.system",return_value="Windows"):
            self.assertFalse(env["is_raspberry_pi_host"](board))

    def test_decode_and_nms(self):
        import numpy as np
        env={}
        exec(prep.runtime(),env)
        x,pad=env["letterbox"](np.zeros((200,320,3),np.uint8),320,114)
        self.assertEqual(x.shape,(1,3,320,320))
        self.assertEqual(pad,(1.0,0,60))
        info=dict(id=1,width=320,height=200)
        def run(data,e2e):
            return env["decode"](np.asarray(data,dtype=np.float32),e2e,pad,info,prep.P["metrics"])
        boxes=run([[[50,50],[100,100],[20,20],[40,40],[.9,.7]]],False)
        self.assertEqual(len(boxes),1)
        self.assertEqual(boxes[0]["bbox"],[40,20,20,40])
        already=run([[[40,80,60,120,.9,0],[40,80,60,120,.7,0]]],True)
        self.assertEqual(len(already),2)
        self.assertEqual(already[0]["bbox"],boxes[0]["bbox"])
        with self.assertRaises(ValueError):
            run([[[40,80,60,120,float("nan"),0]]],True)

    def test_audit_zip_read_without_extraction(self):
        archive=self.root/"candidate.zip"
        with zipfile.ZipFile(archive,"w") as z:
            z.writestr("drive/B_26n/best.onnx",b"fixture")
            z.writestr("../../unused",b"unused")
        entry={"status":"ok","valid":{k:{"conversion":{"passed":True}} for k in ("640","960")},
               "hashes":{"best.onnx":b.hashlib.sha256(b"fixture").hexdigest()},
               "sources":[str(archive)+"!/drive/B_26n"]}
        report={"version":"26.6.24","dataset":prep.P["dataset"]["id"],
                "gt_sha256":prep.GT,"fit_sha256":prep.P["dataset"]["sha256"],
                "runs":{k:{"status":"missing"} for k in prep.RUNS}}
        report["runs"]["B_26n"]=entry
        path=self.root/"audit.json"
        b.save(path,report)
        chosen=prep.audited(path)
        self.assertEqual(list(chosen),["B_26n"])
        src,expected=chosen["B_26n"]
        out=self.root/"copied.onnx"
        self.assertEqual(prep.copy_weight(src,out,expected)["bytes"],7)
        with self.assertRaises(ValueError):
            prep.copy_weight(src,self.root/"wrong.onnx","0"*64)
        entry["valid"]["960"]["conversion"]["passed"]=False
        b.save(path,report)
        with self.assertRaises(ValueError):
            prep.audited(path)
        entry["status"]="review"
        b.save(path,report)
        with self.assertRaises(ValueError):
            prep.audited(path)

    def test_guard_overwrite(self):
        sentinel=self.root/"keep.txt"
        sentinel.write_text("keep")
        with self.assertRaises(FileExistsError):
            prep.assemble(self.root,{"B_26n":("unused",None)})
        self.assertEqual(sentinel.read_text(),"keep")

    def test_raw_log_tamper(self):
        with patch.object(b,"HERE",self.root):
            m=dict(models={"B_26n":{"sha256":"xyz"}},images={"A.jpg":"fake"})
            b.save(self.root/"manifest.json",m)
            b.save(self.root/"B_26n_640.json",dict(model="B_26n",size=640,config={},
                   model_sha256="xyz",manifest_sha256=b.sha(self.root/"manifest.json"),
                   providers=["CPUExecutionProvider"],samples_sha256="wrong"))
            (self.root/"B_26n_640.csv").write_text("invalid")
            with self.assertRaisesRegex(ValueError,"Sai nguồn"):
                b.verify_one(self.root,"B_26n",640,m,{})


if __name__=="__main__":
    unittest.main(verbosity=2)
