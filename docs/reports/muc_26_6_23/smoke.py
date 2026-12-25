"""Small CPU fixtures only. Never run a production training job."""
from pathlib import Path
from unittest.mock import patch
import os, sys, tempfile
import train23 as t

base = Path(sys.argv[1]).resolve()
data = base/"v15_1_final"
t.torch.set_num_threads(2)
os.chdir(base)
p = t.read(t.HERE/"protocol.json")
p["dataset"]["counts"]["valid"][0] = 8
p["dataset"]["batches"] = 1
p["train"].update(epochs=2, amp=False)
p["recipes"]["edge"].update(close_mosaic=1)
original = t.Trainer.build_dataset


def small(self,img_path,mode="train",batch=None):
    dataset = original(self,img_path,mode,batch)
    for ds in (dataset.datasets if mode=="train" else [dataset]):
        n = 8 if mode=="val" else p["dataset"]["batches"]*8
        ds.labels = ds.labels[:n]
        if hasattr(ds, "paths"):
            ds.paths = ds.paths[:n]
        else:
            ds.im_files = ds.im_files[:n]
            ds.ni = n
            ds.batch = ds.batch[:n] if hasattr(ds,"batch") else None
    if mode=="train":
        dataset.select(1)
    return dataset


class Paused(Exception):
    pass


class StopAfterOne(t.Store):
    def commit(self, *args, **kwargs):
        super().commit(*args, **kwargs)
        raise Paused


def smoke(r, fit):
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        root = Path(tmp)
        for i, cls in enumerate((StopAfterOne, t.Store)):
            work = root/str(i)
            work.mkdir()
            store = cls(root/"drive", work, r)
            try:
                fit(r,store)
                assert i == 1 and store.info["finished"]
            except Paused:
                assert i == 0 and not store.info["finished"]
        restored = t.Store(root/"drive", root, r)
        assert restored.start == 2 and restored.info["finished"]
        table = t.rows(root/"drive/results.csv")
        assert [a["phase"] for a in table] == ["odd","even"]
        assert [a["resumed"] for a in table] == ["0","1"]
        assert int(table[1]["steps"]) > int(table[0]["steps"])
        gt = t.read(data/"valid/instances.json")
        sources = {a["file"]:[a["group"],int(a["width"]),int(a["height"])]
                   for a in t.rows(data/"valid/manifest.csv")}
        gt = t.truth(data,sources,t.read(t.HERE/"protocol.json"))
        gt["images"] = gt["images"][:2]
        gt["annotations"] = [a for a in gt["annotations"] if a["image_id"] in {i["id"] for i in gt["images"]}]
        t.finish(restored, data, gt, r, p)
        assert t.read(root/"drive/complete.json")["epochs"] == 2
        assert set(t.read(root/"drive/metrics.json")["valid"]) == {str(k) for k in r["eval"]}
        print("PASS", r["id"], "pause, resume, final", flush=True)


if __name__ == "__main__":
    with patch.object(t.Trainer, "build_dataset", small):
        for r in [p["runs"][4],*p["runs"][:4]]:
            if r["size"] == 960:
                r["size"] = 96
                p["dataset"]["batches"] = 8
            smoke(r, lambda r,s: t.train_yolo(data,r,p,s,"cpu",r["weights"].replace(".pt",".yaml")))

    def toy(data, flip, ssd):
        ds = t.SquareData(data/"train/images",flip,ssd)
        ds.paths, ds.labels = ds.paths[:8], ds.labels[:8]
        return t.Rotation([ds,ds])
    p["dataset"]["batches"] = 1
    gt = t.read(data/"valid/instances.json")
    gt["images"] = gt["images"][:8]
    ids = {im["id"] for im in gt["images"]}
    gt["annotations"] = [a for a in gt["annotations"] if a["image_id"] in ids]
    with patch.object(t, "rotating", toy):
        smoke(p["runs"][5], lambda r,s: t.train_ssd(data,gt,p,s,"cpu",fixture=True))
