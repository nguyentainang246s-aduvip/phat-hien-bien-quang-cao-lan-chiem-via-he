"""CPU integration test with tiny synthetic data, new paths and real Ultralytics checkpoints."""
from unittest.mock import patch
import contextlib
import csv
import os
from pathlib import Path
import sys
import tempfile
import unittest

from verify_cells import code, MODELS, unpack


class Interrupted(Exception):
    pass


class ResumeTest(unittest.TestCase):
    def test_restart(self):
        import cv2
        import numpy as np
        import torch
        torch.set_num_threads(2)
        with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp):
            root=Path(tmp)
            os.environ.update(YOLO_OFFLINE="true",YOLO_CONFIG_DIR=str(root/"settings"))
            text=code(MODELS["A_ssdlite"])
            unpack(text[text.index('(WORK/"protocol.yaml")'):text.index("def job(")],root)
            sys.path.insert(0,tmp)
            self.addCleanup(sys.path.remove,tmp)
            import resume_a as recovery
            import control as c
            import pairdata as pair
            _,p,runs=c.load()
            p["train"].update(epochs=3,workers=0,amp=False)
            p["runtime"]["device"]="cpu"
            p["metrics"]["group_bootstrap_repetitions"]=2
            data=root/"synthetic"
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
            def config():
                (data/"fit.yaml").write_text(c.yaml.safe_dump(dict(path=data.as_posix(),
                    train="train/images",val="valid/images",names=p["dataset"]["names"])))
            config()
            gt=c.truth(data,sources,p)
            group=root/"simulation/batch2"
            for key,r in runs.items():
                folder=group/key
                folder.mkdir(parents=True)
                c.write(folder/"run.json",dict(files=c.code_id(),batch=2,run=key,
                        split="valid",dataset=p["dataset"]["sha256"]))
                with contextlib.chdir(folder):
                    if key=="A_ssdlite":
                        net=pair.ssdlite320_mobilenet_v3_large(weights=None,weights_backbone=None)
                        initial=folder/"fixture.pth"
                        torch.save(net.state_dict(),initial)
                        del net
                        def cut(t,step,batches):
                            if step==4:
                                raise Interrupted()
                            return pair.learning_rate(t,step,batches)
                        with patch.object(recovery,"learning_rate",cut),self.assertRaises(Interrupted):
                            recovery.train_ssd(data,folder,p,r,2,gt,device="cpu",initial=initial)
                    else:
                        initial=folder/"fixture.pt"
                        c.YOLO("yolo26n.yaml").save(str(initial))
                        net=c.YOLO(str(initial))
                        def cut(t):
                            if t.epoch==2:
                                raise Interrupted()
                        net.add_callback("on_train_batch_end",cut)
                        with self.assertRaises(Interrupted):
                            recovery.train(net,initial,p,r,data,folder,2)
                    self.assertFalse((folder/"trained.json").exists())
                    rows=c.read(folder/"epochs.json")
                    self.assertEqual([row["steps"] for row in rows],[2,4])
                    data=data.rename(root/(key+"_new"))
                    config()
                    with self.assertRaisesRegex(ValueError,"batch"):
                        recovery.restore(p,r,data,folder,4,gt,device="cpu")
                    latest=folder/"resume/slot0.pt"
                    self.assertEqual(recovery.pick(folder,key,3)[0],2)
                    latest.write_bytes(b"torn")
                    self.assertEqual(recovery.pick(folder,key,3)[0],1)
                    prior=folder/"resume/slot1.pt"
                    previous=prior.read_bytes()
                    prior.write_bytes(b"bad")
                    with self.assertRaisesRegex(ValueError,"bản lưu hợp lệ"):
                        recovery.restore(p,r,data,folder,2,gt,device="cpu")
                    self.assertFalse((folder/"trained.json").exists())
                    prior.write_bytes(previous)
                    del previous
                    if key=="A_ssdlite":
                        slot=(folder/"resume").rename(folder/"backup")
                        with self.assertRaisesRegex(ValueError,"THU_LAI"):
                            recovery.pick(folder,key,3)
                        slot.rename(folder/"resume")
                    else:
                        slot=(folder/"resume").rename(folder/"backup")
                        self.assertEqual(recovery.pick(folder,key,3)[0],2)
                        slot.rename(folder/"resume")
                        latest.write_bytes((folder/key/"weights/last.pt").read_bytes())
                    (folder/key/"weights/last.pt").write_bytes(b"torn")
                    (folder/key/"results.csv").write_bytes(b"invalid")
                    recovery.restore(p,r,data,folder,2,gt,device="cpu")
                    self.assertEqual(c.read(folder/"resume_log.json")[-1]["next_epoch"],
                                     2 if key=="A_ssdlite" else 3)
                    after=c.read(folder/"epochs.json")
                    self.assertEqual([row["steps"] for row in after],[2,4,6])
                    if key=="A_ssdlite":
                        self.assertAlmostEqual(after[1]["loss"],rows[1]["loss"],places=5)
                    trained=c.read(folder/"trained.json")
                    self.assertEqual((trained["steps"],trained["epochs"]),(6,3))
                    (folder/"trained.json").unlink()
                    recovery.restore(p,r,data,folder,2,gt,device="cpu")
                    self.assertIsNone(c.read(folder/"resume_log.json")[-1]["next_epoch"])
                    c.measure(data,gt,r,p,folder)
                    print("SYNTHETIC CPU",key,"3 epochs, 6 steps, valid PT + ORT")
            c.report(group,runs,p,intervals=True)
            c.report(group,runs,p,timing_data=data)
            with (group/"valid.csv").open(encoding="utf-8-sig") as f:
                self.assertEqual(len(list(csv.DictReader(f))),4)
            self.assertTrue((group/"bootstrap_320_onnx.json").exists())
            timing=c.read(next(group.glob("timing_320_*.json")))
            self.assertEqual([stat["n"] for stat in timing["stats"].values()],[4,4])
            self.assertEqual(timing["warmup"],10)


if __name__=="__main__":
    unittest.main(verbosity=2)
