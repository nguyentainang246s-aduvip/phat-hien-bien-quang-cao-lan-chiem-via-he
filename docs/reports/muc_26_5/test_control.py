"""Offline verification of exactly the code shipped in the notebook. No real training data used for fitting."""
import base64
import csv
import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import nbformat
import build_notebook as b

ROOT=b.HERE.parents[2]
os.environ.update(YOLO_OFFLINE="true",MPLBACKEND="Agg")


class TestPair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.work=Path(cls.tmp.name)
        cls.nb=nbformat.read(b.HERE/b.NAME,as_version=4)
        ctx=dict(WORK=cls.work,base64=base64,hashlib=hashlib)
        for idx in (5,6,7,8):
            exec(cls.nb.cells[idx].source,ctx)
        sys.path.insert(0,str(cls.work))
        cls.addClassCleanup(sys.path.remove,str(cls.work))
        os.environ["YOLO_CONFIG_DIR"]=str(cls.work/"cfg")
        global c, pair, score, torch
        import control as c
        import pairdata as pair
        import scoring26 as score
        import torch
        torch.set_num_threads(2)
        cls.meta,cls.p,cls.runs=c.load()
        cls.data=cls.work/"dataset"
        c.prepare(ROOT/"data/datasets/v14_final.zip",cls.data,cls.p)
        cls.gt=c.truth(cls.data,cls.meta["sources"],cls.p)

    def test_notebook(self):
        nbformat.validate(self.nb)
        self.assertEqual(json.loads((b.HERE/b.NAME).read_bytes()),b.build())
        for cell in self.nb.cells:
            if cell.cell_type=="code":
                compile(cell.source,"cell","exec")
                self.assertFalse(cell.outputs)
        for name in ("pairdata.py","control.py"):
            self.assertEqual((self.work/name).read_text("utf8"),(b.HERE/name).read_text("utf8"))
        self.assertEqual(c.HERE,self.work)
        self.assertEqual((self.work/"scoring26.py").read_text("utf8").replace("bootstrap_320_","bootstrap_640_"),
                         (b.HERE.parent/"muc_26_4/scoring26.py").read_text("utf8"))

    def test_isolation(self):
        self.assertFalse((self.data/"test").exists())
        cfg=c.yaml.safe_load((self.data/"fit.yaml").read_bytes())
        self.assertEqual(set(cfg),{"path","train","val","names"})
        self.assertEqual(len(self.gt["images"]),137)
        self.assertEqual(len({im["source_id"] for im in self.gt["images"]}),73)
        with self.assertRaisesRegex(ValueError,"SHA-256"):
            c.prepare(self.work/"inputs.json",self.work/"bad",self.p)

    def test_pair_inputs(self):
        c.check_geometry(self.data)
        s=pair.SquareData(self.data/"valid/images",ssd=True)
        y=pair.SquareData(self.data/"valid/images")
        empty=n=0
        for i in range(len(s)):
            image,t=s[i]
            a=y[i]
            self.assertTrue(torch.equal(image,a["img"].float()/255))
            self.assertEqual(tuple(image.shape),(3,320,320))
            boxes=a["bboxes"]*320
            xy,wh=boxes[:,:2],boxes[:,2:]/2
            self.assertTrue(torch.allclose(torch.cat((xy-wh,xy+wh),1).clamp(0,320),t["boxes"],atol=1e-4))
            n+=len(boxes)
            if not len(boxes):
                self.assertEqual(tuple(t["boxes"].shape),(0,4))
                self.assertEqual(tuple(t["labels"].shape),(0,))
                empty+=1
        self.assertEqual((n,empty),(395,9))

    def test_flip(self):
        folder=self.data/"valid/images"
        dataset=pair.SquareData(folder,ssd=True)
        idx=next(i for i,x in enumerate(dataset.labels) if len(x["cls"]))
        x,a=dataset[idx]
        y,d=pair.SquareData(folder,1,True)[idx]
        self.assertTrue(torch.equal(x.flip(2),y))
        self.assertTrue(torch.allclose(320-a["boxes"][:,[2,0]],d["boxes"][:,[0,2]],atol=.0001))

    def test_transfer(self):
        s=pair.build_ssd(self.p)
        src=pair.ssdlite320_mobilenet_v3_large(weights=None,weights_backbone=None).state_dict()
        head=s.head.classification_head
        original={k:v.clone() for k,v in head.state_dict().items()}
        self.assertGreater(pair.transfer(s,src),0)
        for k,v in head.state_dict().items():
            self.assertTrue(torch.equal(v,original[k]))
        del src[next(k for k in src if k.startswith("backbone."))]
        with self.assertRaises(ValueError):
            pair.transfer(s,src)

    def test_limits_and_lr(self):
        s=pair.build_ssd(self.p)
        self.assertEqual((s.score_thresh,s.nms_thresh,s.detections_per_img,s.topk_candidates),(.001,.5,300,300))
        t=self.p["train"]
        self.assertEqual(pair.learning_rate(t,0,129),0)
        self.assertEqual(pair.learning_rate(t,3*129,129),.002)
        self.assertAlmostEqual(pair.learning_rate(t,100*129-1,129),.00002)
        for batch in (4,8):
            args=c.arguments(self.p,self.runs["A_26n"],self.data,self.work,batch)
            self.assertEqual((args["imgsz"],args["batch"],args["nbs"],args["nms"]),(320,batch,batch,False))
            self.assertFalse(any(args[k] for k in self.p["augment"]["control"]))

    def test_no_double_nms(self):
        out=torch.tensor([[[10.,5.,40.,35.,.9,0.],[10.,5.,40.,35.,.8,0.]]])
        rows=score.decode(out,True,(1.,0,0),dict(id=1,width=320,height=320),self.p["metrics"])
        self.assertEqual(len(rows),2)

    def test_metrics(self):
        ds=[dict(image_id=a["image_id"],bbox=a["bbox"],score=.95,category_id=1)
            for a in self.gt["annotations"]]
        r=score.metrics(self.gt,ds,self.p["metrics"])
        self.assertEqual((r["tp"],r["small_tp"],r["negative_images"]),(395,89,9))
        self.assertAlmostEqual(r["ap"],1)
        self.assertIsNone(score.metrics(self.gt,[],self.p["metrics"])["precision"])
        r2=dict(r,small_recall=.97)
        self.assertFalse(score.compare(dict(pt=r,onnx=r2),self.p["export"])["passed"])

    def test_oom(self):
        root=self.work/"oom"
        t=SimpleNamespace(_oom_retries=0)
        c.guard(t)
        self.assertEqual(t._oom_retries,3)
        for batch in (8,4):
            self.assertEqual(c.batch_for(root),batch)
            d=root/f"batch{batch}"
            d.mkdir(parents=True)
            (d/"OOM.json").touch()
        with self.assertRaises(ValueError):
            c.batch_for(root)

    def test_recovery(self):
        root=self.work/"drive"
        calls=[]
        env=dict(ROOT=root,KEYS=list(self.runs),job=lambda *args:calls.append(args))
        cell=next(x for x in self.nb.cells if x.source.startswith("def execute("))
        exec(cell.source.split("execute(MODE, MODEL)")[0],env)
        run=env["execute"]
        run("KIEM_TRA","ALL")
        self.assertEqual(calls,[("probe","A_ssdlite"),("probe","A_26n")])
        a=root/"batch8/A_ssdlite"
        a.mkdir(parents=True)
        with self.assertRaises(RuntimeError):
            run("HUAN_LUYEN","ALL")
        with self.assertRaises(ValueError):
            run("THU_LAI","ALL")
        (a/"trained.json").touch()
        calls.clear()
        run("HUAN_LUYEN","A_ssdlite")
        self.assertEqual(calls,[("eval","A_ssdlite"),("report",)])
        (a/"complete.json").touch()
        calls.clear()
        run("HUAN_LUYEN","A_ssdlite")
        run("DO_TRE","ALL")
        self.assertEqual(calls,[("report",),("timing",)])

    def test_synthetic_end_to_end(self):
        """One offline CPU epoch per architecture with random initialization and synthetic labels."""
        import copy
        import contextlib
        import cv2
        import numpy as np
        p=copy.deepcopy(self.p)
        p["train"].update(epochs=1,workers=0,amp=False)
        p["runtime"]["device"]="cpu"
        p["metrics"]["group_bootstrap_repetitions"]=2
        data=self.work/"synthetic"
        sources={}
        for split in ("train","valid"):
            for kind in ("images","labels"):
                (data/split/kind).mkdir(parents=True)
            for i in range(4):
                image=np.zeros((200,400,3),np.uint8)
                if i:
                    cv2.rectangle(image,(196,60),(204,140),(0,255,255),-1)
                cv2.imwrite(str(data/split/"images"/f"{i}.png"),image)
                (data/split/"labels"/f"{i}.txt").write_text("0 0.5 0.5 0.02 0.4" if i else "")
                sources[f"{i}.png"]=[str(i),400,200]
            p["dataset"]["counts"][split]=[4,3,1,4,3]
        (data/"fit.yaml").write_text(c.yaml.safe_dump(dict(path=data.as_posix(),train="train/images",
            val="valid/images",names=["bien-quang-cao"])))
        gt=c.truth(data,sources,p)
        group=self.work/"simulation/batch2"
        for key,r in self.runs.items():
            folder=group/key
            folder.mkdir(parents=True)
            c.write(folder/"run.json",dict(files=c.code_id(),batch=2,run=key))
            with contextlib.chdir(folder):
                if key=="A_ssdlite":
                    net=pair.ssdlite320_mobilenet_v3_large(weights=None,weights_backbone=None)
                    initial=folder/"fixture.pth"
                    torch.save(net.state_dict(),initial)
                    c.train_ssd(data,folder,p,r,2,gt,device="cpu",initial=initial)
                else:
                    initial=folder/"fixture.pt"
                    c.YOLO("yolo26n.yaml").save(str(initial))
                    c.fit_yolo_model(c.YOLO(str(initial)),initial,p,r,data,folder,2)
                trained=c.read(folder/"trained.json")
                self.assertEqual((trained["steps"],trained["epochs"]),(2,1))
                c.measure(data,gt,r,p,folder)
                print("SYNTHETIC CPU",key,"1 epoch, 2 steps, valid PT + ORT")
        c.report(group,self.runs,p,intervals=True)
        c.report(group,self.runs,p,timing_data=data)
        with (group/"valid.csv").open(encoding="utf-8-sig") as f:
            self.assertEqual(len(list(csv.DictReader(f))),4)
        self.assertTrue((group/"bootstrap_320_onnx.json").exists())
        timing=c.read(next(group.glob("timing_320_*.json")))
        self.assertEqual([stat["n"] for stat in timing["stats"].values()],[4,4])
        self.assertEqual(timing["warmup"],10)
        marker=group/"A_26n"/"run.json"
        row=c.read(marker)
        c.write(marker,dict(row,batch=4))
        with self.assertRaisesRegex(ValueError,"batch"):
            c.report(group,self.runs,p)
        c.write(marker,row)
        (group/"A_26n/A_26n/weights/best.pt").write_bytes(b"test corruption")
        with self.assertRaisesRegex(ValueError,"checkpoint"):
            c.report(group,self.runs,p)


if __name__=="__main__":
    unittest.main(verbosity=2)

