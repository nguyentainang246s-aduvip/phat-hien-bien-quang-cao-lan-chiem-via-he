"""Offline regression tests. No CUDA, downloads or training."""
import base64
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import nbformat
import numpy as np
import yaml
import build_notebook as build
import runner26 as runner
import scoring26 as score


class ColabTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.work = Path(cls.temp.name)
        cls.nb = nbformat.read(build.HERE/build.NAME, as_version=4)
        cls.ctx = dict(WORK=cls.work,base64=base64,hashlib=hashlib)
        for idx in (5,6,7):
            exec(cls.nb.cells[idx].source,cls.ctx)
        cls.previous = runner.HERE
        runner.HERE = cls.work
        cls.addClassCleanup(setattr,runner,"HERE",cls.previous)
        cls.meta,cls.p,cls.runs = runner.load()
        cls.data = cls.work/"dataset"
        runner.prepare(build.HERE.parents[2]/"data/datasets/v14_final.zip",cls.data,cls.p)
        cls.gt = score.truth(cls.data,cls.meta["sources"],cls.p)
        cls.m = cls.p["metrics"]
        cls.perfect = [dict(image_id=a["image_id"],bbox=a["bbox"],score=.95,category_id=1)
                       for a in cls.gt["annotations"]]

    def test_notebook(self):
        nbformat.validate(self.nb)
        self.assertEqual(json.loads((build.HERE/build.NAME).read_bytes()),build.build())
        for c in self.nb.cells:
            if c.cell_type=="code":
                compile(c.source,"cell","exec")
                self.assertFalse(c.outputs)
        for f in ("runner26.py","scoring26.py"):
            self.assertEqual((self.work/f).read_text("utf8"),(build.HERE/f).read_text("utf8"))

    def test_archive_and_split(self):
        cfg = yaml.safe_load((self.data/"fit.yaml").read_bytes())
        self.assertEqual(set(cfg),{"path","train","val","names"})
        self.assertFalse((self.data/"test").exists())
        self.assertEqual(len(self.gt["images"]),137)
        with self.assertRaisesRegex(ValueError,"SHA-256"):
            runner.prepare(self.work/"inputs.json",self.work/"bad",self.p)

    def test_four_recipes(self):
        for key,r in self.runs.items():
            for batch in (8,4):
                a=runner.arguments(self.p,r,self.data,self.work,batch)
                self.assertEqual((a["epochs"],a["imgsz"],a["nbs"],a["batch"],a["resume"]),(100,960,batch,batch,False))
                self.assertIs(a["nms"],False if key=="B_26n" else None)

    def test_oom(self):
        t=SimpleNamespace(_oom_retries=0)
        runner.guard(t)
        self.assertEqual(t._oom_retries,3)
        self.assertEqual(runner.batch_for(self.work),8)
        for n in (8,4):
            d=self.work/f"batch{n}"
            d.mkdir()
            (d/"OOM.json").touch()
            if n==8:
                self.assertEqual(runner.batch_for(self.work),4)
        with self.assertRaises(ValueError):
            runner.batch_for(self.work)

    def test_perfect(self):
        row=score.metrics(self.gt,self.perfect,self.m)
        self.assertEqual((row["tp"],row["fp"],row["fn"],row["negative_images"],row["small_tp"]),(395,0,0,9,89))
        self.assertAlmostEqual(row["ap"],1)
        self.assertAlmostEqual(row["small_recall"],1)

    def test_empty(self):
        row=score.metrics(self.gt,[],self.m)
        self.assertEqual((row["ap"],row["fn"],row["precision"],row["small_recall"]),(0,395,None,0))

    def test_fp_and_duplicates(self):
        pos={d["image_id"] for d in self.perfect}
        neg=next(i["id"] for i in self.gt["images"] if i["id"] not in pos)
        fp=dict(self.perfect[0],image_id=neg,score=.25)
        row=score.metrics(self.gt,self.perfect+[self.perfect[0],fp,fp,dict(fp,score=.249)],self.m)
        self.assertEqual((row["tp"],row["fp"],row["negative_fp_images"]),(395,3,1))

    def test_head_decode(self):
        x,meta=score.letterbox(np.zeros((200,400,3),dtype=np.uint8),640,114)
        self.assertEqual(x.shape,(1,3,640,640))
        im=dict(id=1,width=400,height=200)
        a=score.decode(np.array([[[320,320,160,160,.8]]],np.float32).transpose(0,2,1),False,meta,im,self.m)
        b=score.decode(np.array([[[240,240,400,400,.8,0]]],np.float32),True,meta,im,self.m)
        self.assertEqual(a,b)
        self.assertEqual(b[0]["bbox"],[150,50,100,100])

    def test_conversion(self):
        pair=dict(pt=dict(ap=.4,small_recall=.7),onnx=dict(ap=.404,small_recall=.71))
        self.assertTrue(score.compare(pair,self.p["export"])["passed"])
        pair["pt"]["small_recall"]=.65
        self.assertFalse(score.compare(pair,self.p["export"])["passed"])

    def test_paired(self):
        group=self.gt["images"][0]["source_id"]
        predictions=dict(a=self.perfect,b=self.perfect)
        gt,ds=score.grouped_sample(self.gt,predictions,[group,group])
        self.assertEqual(len(gt["images"]),2*sum(i["source_id"]==group for i in self.gt["images"]))
        self.assertEqual(len(gt["images"]),len({i["id"] for i in gt["images"]}))
        self.assertEqual(ds["a"],ds["b"])
        p=dict(self.p,metrics=dict(self.m,group_bootstrap_repetitions=2))
        score.bootstrap(self.gt,predictions,p,self.work)
        for row in runner.read(self.work/"bootstrap_640_onnx.json"):
            self.assertEqual(row["ci95"],[0,0])

    def test_interruption_and_skip(self):
        root=self.work/"drive"
        queue=[]
        env=dict(ROOT=root,KEYS=list(self.runs),job=lambda *args:queue.append(args))
        code=self.nb.cells[10].source.split("execute(MODE, MODEL)")[0]
        exec(code,env)
        a=root/"batch8/B_v8n"
        a.mkdir(parents=True)
        with self.assertRaises(RuntimeError):
            env["execute"]("HUAN_LUYEN","B_v8n")
        (a/"trained.json").touch()
        env["execute"]("HUAN_LUYEN","B_v8n")
        self.assertEqual(queue,[("eval","B_v8n"),("report",)])
        (a/"complete.json").touch()
        queue.clear()
        env["execute"]("HUAN_LUYEN","B_v8n")
        self.assertEqual(queue,[("report",)])
        with self.assertRaises(ValueError):
            env["execute"]("THU_LAI","ALL")


if __name__=="__main__":
    unittest.main()

