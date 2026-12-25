"""CPU integration test with tiny synthetic data, new paths and real Ultralytics checkpoints."""
import base64
import contextlib
import csv
import hashlib
import json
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
        import yaml
        torch.set_num_threads(2)
        with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp):
            root=Path(tmp)
            os.environ.update(YOLO_OFFLINE="true",YOLO_CONFIG_DIR=str(root/"settings"))
            text=code("YOLOv8n")
            unpack(text[text.index('(WORK/"protocol.yaml")'):text.index("def job(")],root)
            self.assertTrue((root/"resume26.py").exists(),"Cell must carry the recovery worker")
            sys.path.insert(0,tmp)
            self.addCleanup(sys.path.remove,tmp)
            import resume26 as recovery
            import runner26 as runner
            _,p,runs=runner.load()
            p["train"].update(epochs=3,workers=0,amp=False,plots=False)
            p["runtime"]["device"]="cpu"
            p["augment"]["edge"]["close_mosaic"]=0
            for split in ("train","valid"):
                p["dataset"]["counts"][split][0]=4
            for key in MODELS:
                run=runs[key]
                run["size"]=64
                folder=root/"batch2"/key
                folder.mkdir(parents=True)
                runner.write(folder/"run.json",dict(run=key,batch=2,split="valid",
                             files=runner.code_id(),dataset=p["dataset"]["sha256"]))
                data=root/(key+"_original")
                for split in ("train","valid"):
                    for part in ("images","labels"):
                        (data/split/part).mkdir(parents=True)
                    for i in range(4):
                        im=np.zeros((64,64,3),np.uint8)
                        cv2.rectangle(im,(16,16),(48,48),(100,180,240),-1)
                        cv2.imwrite(str(data/split/"images"/f"{i}.jpg"),im)
                        (data/split/"labels"/f"{i}.txt").write_text("0 .5 .5 .5 .5")
                def config(data):
                    (data/"fit.yaml").write_text(yaml.safe_dump(dict(path=data.as_posix(),
                        train="train/images",val="valid/images",names=p["dataset"]["names"])))
                config(data)
                net=runner.YOLO(run["weights"].replace(".pt",".yaml"))
                initial=root/run["weights"]
                net.save(str(initial))
                net=runner.YOLO(str(initial))
                def cut(t):
                    if t.epoch==2:
                        raise Interrupted()
                net.add_callback("on_train_batch_end",cut)
                with self.assertRaises(Interrupted):
                    recovery.train(net,initial,p,run,data,folder,2)
                self.assertFalse((folder/"trained.json").exists())
                self.assertEqual(len(runner.read(folder/"epochs.json")),2)
                new=root/(key+"_new")
                data.rename(new)
                config(new)
                import shutil
                if key=="B_11n":
                    # Simulate a run from the previous release without the rotating backup.
                    shutil.rmtree(folder/"resume")
                elif key=="B_12n":
                    (folder/"resume/slot0.pt").write_bytes(b"torn")
                    (folder/key/"weights/last.pt").write_bytes(b"torn")
                elif key=="B_26n":
                    (folder/key/"results.csv").open("a").close()
                    with (folder/key/"results.csv").open("a") as f:
                        f.write("3,partial")
                with self.assertRaises(ValueError):
                    recovery.restore(p,run,new,folder,4)
                recovery.restore(p,run,new,folder,2)
                rows=runner.read(folder/"epochs.json")
                self.assertEqual([r["epoch"] for r in rows],[1,2,3])
                self.assertEqual([r["steps"] for r in rows],[2,4,6])
                self.assertEqual([r["ema_updates"] for r in rows],[2,4,6])
                with (folder/key/"results.csv").open() as f:
                    self.assertEqual([int(row[0]) for row in list(csv.reader(f))[1:]],[1,2,3])
                index=runner.read(folder/"trained.json")
                self.assertEqual(index["epochs"],3)
                self.assertEqual(index["best_sha256"],runner.sha(folder/key/"weights/best.pt"))
                ledger=runner.read(folder/"resume_log.json")
                self.assertEqual(ledger[-1]["next_epoch"],2 if key=="B_12n" else 3)
                print("VERIFIED",key,ledger[-1]["source"],ledger[-1]["next_epoch"],[a["steps"] for a in rows])
                # Interrupt after the final snapshot but before publishing trained.json.
                (folder/"trained.json").unlink()
                recovery.restore(p,run,new,folder,2)
                self.assertEqual(runner.read(folder/"trained.json")["steps"],6)


if __name__=="__main__":
    unittest.main(verbosity=2)

