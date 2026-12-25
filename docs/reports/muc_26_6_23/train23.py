"""26.6.23 · v15_1_final, one independent training run per Colab cell."""
import csv
import gc
import hashlib
import io
import json
import os
import random
import shutil
import sys
import time
import zipfile
from pathlib import Path

import onnx
import onnxruntime as ort
import torch
import torchvision
import ultralytics
import numpy as np
from ultralytics import YOLO
from ultralytics.models.yolo.detect import DetectionTrainer
from ultralytics.utils.downloads import attempt_download_asset
from torch.utils.data import Dataset, DataLoader
from pairdata import (SquareData, build_ssd, coco_ssd, transfer, collate, export_ssd,
                      valid_ap, learning_rate, save_checkpoint)
from scoring26 import require, write, evaluate, truth

HERE = Path(__file__).resolve().parent


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text("utf8"))


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def publish(src, dst):
    temp = dst.with_name(dst.name + ".part")
    shutil.copyfile(src, temp)
    digest = sha(src)
    require(sha(temp) == digest, f"Lỗi sao chép {dst.name}")
    temp.replace(dst)
    return digest


def setup(archive, work, p):
    local = work/"fit.zip"
    require(publish(archive, local) == p["dataset"]["sha256"], "Sai ZIP v15_1_final_fit")
    with zipfile.ZipFile(local) as z:
        z.extractall(work)  # only the pinned fit archive
    data = work/p["dataset"]["id"]
    sources = {r["file"]: [r["group"], int(r["width"]), int(r["height"])]
               for r in rows(data/"valid/manifest.csv")}
    gt = truth(data, sources, p)
    return data, gt


def phases(data):
    schedule = rows(data/"train/rotation.csv")
    images = data/"train/images"
    phases = [[r[k] for r in schedule] for k in ("odd", "even")]
    for names in phases:
        require(len(names) == len(set(names)) == 924 and sum(n.startswith("B") for n in names) == 262,
                "Sai lịch A/B")
        require(all(n[1:] == f"{int(r['a_id']):05d}.jpg" for n,r in zip(names,schedule)), "Sai cặp ảnh")
    require(set().union(*phases) == {f.name for f in images.glob("*.jpg")} and
            len(set(phases[0]) & set(phases[1])) == 400, "Thiếu ảnh hoặc trùng pha")
    return phases


class Rotation(Dataset):
    """Keep Mosaic, its transforms and its image buffer private to each phase."""
    rect = False
    collate_fn = staticmethod(SquareData.collate_fn)

    def __init__(self, datasets):
        self.datasets = datasets
        self.select(1)

    def select(self, epoch):
        self.current = self.datasets[(epoch-1) % 2]
        self.labels = self.current.labels
        self.visits = []

    def __len__(self):
        return len(self.current)

    def __getitem__(self, i):
        self.visits.append(i)
        return self.current[i]

    def close_mosaic(self, hyp):
        for dataset in self.datasets:
            dataset.close_mosaic(hyp=hyp)

    def audit(self):
        require(sorted(self.visits) == list(range(len(self))), "Ảnh chính bị thiếu hoặc lặp")


def rotating(data, flip, ssd=False, build=None):
    images = data/"train/images"
    datasets = []
    for index, names in enumerate(phases(data)):
        if build:
            listing = data/f"phase{index}.txt"
            listing.write_text("\n".join(str(images/n) for n in names), "utf8")
            ds = build(str(listing))
        else:
            ds = SquareData(images, flip, ssd)
            pick = {p.name:i for i,p in enumerate(ds.paths)}
            ds.paths = [images/n for n in sorted(names)]
            ds.labels = [ds.labels[pick[n]] for n in sorted(names)]
        counts = [len(a["cls"]) for a in ds.labels]
        require(len(ds) == 924 and sum(counts) == 2786 and counts.count(0) == 81 and
                {Path(a["im_file"]).name for a in ds.labels} == set(names), "Sai pha nạp ảnh")
        datasets.append(ds)
    return Rotation(datasets)


class Trainer(DetectionTrainer):
    def check_resume(self, overrides):
        super().check_resume(overrides)
        # Paths in a Colab VM change on reconnect. Never write into the old run.
        if self.resume:
            self.args.data = overrides["data"]
            self.args.project = overrides["project"]
            self.args.save_dir = str(Path(self.args.project)/overrides["name"])

    def build_dataset(self, img_path, mode="train", batch=None):
        square = self.args.imgsz == 320
        if mode != "train":
            return SquareData(img_path) if square else super().build_dataset(img_path, mode, batch)
        native = super().build_dataset
        return rotating(Path(self.args.data).parent, self.args.fliplr,
                        build=None if square else lambda path: native(path, mode, batch))

    def final_eval(self):
        # Common PT/ONNX validation follows. Never strip restart state here.
        pass


class Store:
    """Commit the checkpoint first. The state file references complete slots only."""
    def __init__(self, out, work, spec):
        self.out, self.work = out, work
        out.mkdir(parents=True, exist_ok=True)
        self.state = out/"state.json"
        if (out/"protocol.json").exists():
            require(read(out/"protocol.json") == spec, "Khác phiên bản, giữ nguyên lượt cũ")
        else:
            require(not self.state.exists(), "Thiếu giao thức")
            write(out/"protocol.json", spec)
        self.info = read(self.state) if self.state.exists() else dict(history=[], finished=False)
        self.history = self.info["history"]
        self.start = len(self.history)
        if self.start:
            require([r["epoch"] for r in self.history] == list(range(1,self.start+1)), "Sai mốc lưu")
            for key in ("last","best"):
                record = self.info[key]
                require(publish(out/record["name"], work/(key+".pt")) == record["sha256"],
                        "Checkpoint không khớp, dừng để bảo toàn kết quả")
            self.table()
        else:
            require(not (out/"results.csv").exists(), "Có kết quả cũ nhưng thiếu state.json")

    def table(self):
        f = io.StringIO()
        w = csv.DictWriter(f, fieldnames=list(self.history[0]))
        w.writeheader()
        w.writerows(self.history)
        table = self.work/"table.csv"
        table.write_text(f.getvalue(), encoding="utf8", newline="")
        publish(table, self.out/"results.csv")

    def slot(self, key, src):
        number = 1 - self.info.get(key, {}).get("slot", 1)
        name = f"{key}_{number}.pt"
        digest = publish(src, self.out/name)
        self.info[key] = dict(name=name, slot=number, sha256=digest)

    def commit(self, row, last, best, finished, **extra):
        epoch = len(self.history)+1
        require(row["epoch"] == epoch, "Sai thứ tự epoch")
        row.update(phase="odd" if epoch%2 else "even", images=924, variants=262,
                   batches=116, resumed=int(epoch==self.start+1 and self.start>0))
        self.slot("last", last)
        if best is not None:
            self.slot("best", best)
            self.info["best_epoch"] = epoch
        require("best" in self.info, "Chưa có trọng số tốt nhất")
        self.history.append(row)
        self.info.update(finished=bool(finished), **extra)
        write(self.state, self.info)
        self.table()


def train_yolo(data, r, p, store, device="0", fixture=None):
    work = store.work
    resume = store.start > 0
    run = work/"run"
    prior_steps = store.history[-1]["steps"] if resume else 0
    if resume:
        initial = work/"last.pt"
        ck = torch.load(initial, map_location="cpu", weights_only=False)
        require(ck["epoch"]+1 == store.start and ck["optimizer"] is not None, "Không thể resume")
        del ck
        (run/"weights").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(work/"best.pt", run/"weights/best.pt")
        (run/"results.csv").write_text(store.info["native_csv"], "utf8")
    elif fixture:
        require(device == "cpu", "Fixture chỉ dùng trên CPU")
        initial = fixture
    else:
        initial = work/r["weights"]
        attempt_download_asset(str(initial), release="v8.4.0")
        require(sha(initial) == r["sha256"], "Sai trọng số COCO " + initial.name)

    opts = dict(p["train"], **p["recipes"][r["recipe"]])
    opts.update(model=str(initial), device=device, data=str(data/"data.yaml"), imgsz=r["size"],
                project=str(work), name="run", resume=str(initial) if resume else False)
    trainer = Trainer(overrides=opts)
    steps = [prior_steps]

    def on_start(t):
        require(t.start_epoch == store.start and t.save_dir.resolve() == run.resolve(), "Sai thư mục hoặc epoch")
        require(len(t.test_loader.dataset) == p["dataset"]["counts"]["valid"][0] and t.train_loader.num_workers == 0, "Sai valid hoặc workers")
        if resume:
            t.stopper.best_epoch = store.info["stop_epoch"]
            t.stopper.best_fitness = store.info["stop_fitness"]
        def count(*args):
            steps[0] += 1
        t.optimizer.register_step_post_hook(count)
        publish(run/"args.yaml", store.out/"args.yaml")

    def phase(t):
        require(t.batch_size == 8 and len(t.train_loader) == p["dataset"]["batches"] and t.epoch == len(store.history),
                "Batch hoặc epoch đã đổi, dừng để bảo toàn đối chứng")
        t.train_loader.dataset.select(t.epoch+1)

    def saved(t):
        t.train_loader.dataset.audit()
        row = {k.strip():float(v) for k,v in rows(t.csv)[-1].items()}
        row.update(epoch=t.epoch+1, steps=steps[0])
        require(steps[0] > prior_steps and all(np.isfinite(v) for v in row.values()), "Lỗi bước tối ưu")
        store.commit(row, t.last, t.best if t.best_fitness == t.fitness else None,
                     t.stop or t.epoch+1 == t.epochs, native_csv=t.csv.read_text("utf8"),
                     stop_epoch=int(t.stopper.best_epoch), stop_fitness=float(t.stopper.best_fitness))

    trainer.add_callback("on_train_start", on_start)
    trainer.add_callback("on_train_epoch_start", phase)
    trainer.add_callback("on_model_save", saved)
    trainer.train()
    require(store.info["finished"], "Chưa lưu xong epoch cuối")

def train_ssd(data, gt, p, store, device="cuda:0", fixture=False):
    t = p["train"]
    work = store.work
    seed = t["seed"]
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True, warn_only=True)
    torch.backends.cudnn.benchmark = False
    model = build_ssd(p)
    if not store.start:
        if fixture:
            require(device=="cpu", "Fixture chỉ dùng trên CPU")
        else:
            transfer(model, coco_ssd()[0])
    model.to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=t["lr0"], weight_decay=t["weight_decay"],
                            betas=(t["momentum"],p["ssdlite"]["beta2"]))
    amp = t["amp"] and device.startswith("cuda")
    scaler = torch.amp.GradScaler("cuda", enabled=amp)
    steps = [0]
    def count(*args):
        steps[0] += 1
    opt.register_step_post_hook(count)
    best = -1.
    if store.start:
        ck = torch.load(work/"last.pt", map_location="cpu", weights_only=True)
        require(ck["epoch"] == store.start, "Sai epoch SSDLite")
        model.load_state_dict(ck["state_dict"])
        opt.load_state_dict(ck["optimizer"])
        scaler.load_state_dict(ck["scaler"])
        steps[0], best = ck["steps"], ck["best"]
        del ck
    ds = rotating(data, t["fliplr"], ssd=True)
    for epoch in range(store.start+1, t["epochs"]+1):
        started = time.monotonic()
        ds.select(epoch)
        torch.manual_seed(seed+epoch)
        loader = DataLoader(ds, batch_size=t["batch"], shuffle=True, drop_last=False, num_workers=0,
                            generator=torch.Generator().manual_seed(seed+epoch), collate_fn=collate)
        require(len(loader) == p["dataset"]["batches"], "Sai số batch SSDLite")
        model.train()
        total = 0.
        before = steps[0]
        for i, (images,targets) in enumerate(loader):
            lr = learning_rate(t, (epoch-1)*len(loader)+i, len(loader))
            opt.param_groups[0]["lr"] = lr
            images = [im.to(device) for im in images]
            targets = [{k:v.to(device) for k,v in row.items()} for row in targets]
            opt.zero_grad(set_to_none=True)
            with torch.autocast(device_type="cuda", enabled=amp):
                loss = sum(model(images,targets).values())
            require(torch.isfinite(loss).item(), f"Lỗi loss SSDLite {epoch}/{i}")
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            total += loss.item()
        ds.audit()
        score = valid_ap(model, gt, data, p["metrics"], device)
        require(0 <= score <= 1 and steps[0] > before, "Lỗi AP hoặc bước tối ưu SSDLite")
        row = dict(epoch=epoch, loss=total/len(loader), ap_native=score, lr=lr,
                   steps=steps[0], epoch_s=time.monotonic()-started)
        better = score > best
        if better:
            best = score
            save_checkpoint(work/"best.pt", model, epoch, best)
        torch.save(dict(state_dict=model.state_dict(), epoch=epoch, optimizer=opt.state_dict(),
                        scaler=scaler.state_dict(), steps=steps[0], best=best), work/"last.pt")
        stop = epoch == t["epochs"] or (not better and epoch-store.info["best_epoch"] >= t["patience"])
        store.commit(row, work/"last.pt", work/"best.pt" if better else None, stop)


def session_for(file):
    onnx.checker.check_model(str(file))
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = min(4, os.cpu_count() or 1)
    session = ort.InferenceSession(str(file), opts, providers=["CPUExecutionProvider"])
    inp = session.get_inputs()[0]
    require(inp.type == "tensor(float)" and all(isinstance(x,str) or x is None for x in inp.shape[2:]),
            f"Expected dynamic FP32 {inp.shape}")
    return session


def export(best,r,p):
    file = Path(YOLO(str(best)).export(format="onnx", imgsz=r["size"], batch=1,
                dynamic=True, quantize=32, simplify=False, device="cpu", nms=r["nms"], opset=18))
    session = session_for(file)
    y = YOLO(str(best))
    require(y.names == {0:p["dataset"]["names"][0]}, "Wrong class")
    model = y.model.cpu().float().eval()
    model.end2end = r["nms"] is False
    if r["nms"] is False:
        require(model.end2end, "YOLO26 missing end-to-end head")
    model.fuse(verbose=False)
    return file, model, session



def finish(store, data, gt, r, p):
    out, work = store.out, store.work
    require(store.info["finished"], "Chưa kết thúc train")
    best = work/"best.pt"
    require(sha(best) == store.info["best"]["sha256"], "Sai best.pt")
    if r["id"] == "A_ssdlite":
        net = build_ssd(p)
        net.load_state_dict(torch.load(best, weights_only=True, map_location="cpu")["state_dict"])
        file = work/"best.onnx"
        model, session = export_ssd(net, file)
    else:
        file, model, session = export(best, r, p)
    target = work/"valid"
    target.mkdir()
    result = evaluate(data, gt, target, r, p, model, session)
    write(target/"metrics.json", dict(split="valid", model=r["id"], valid=result))
    hashes = {f.name:publish(f, out/f.name) for f in [best, file, *target.iterdir()]}
    hashes["results.csv"] = sha(out/"results.csv")
    ok = all(z["conversion"]["passed"] for z in result.values())
    write(out/"complete.json", dict(epochs=store.start, best_epoch=store.info["best_epoch"],
                                   conversion_passed=ok, hashes=hashes))


def main(model, archive, out):
    p = read(HERE/"protocol.json")
    r = next(item for item in p["runs"] if item["id"] == model)
    torch.set_num_threads(2)
    inputs = {k:sha(HERE/k) for k in ("train23.py","pairdata.py","scoring26.py")}
    spec = dict(config=p, run=r, source=inputs)
    store = Store(out, HERE, spec)
    if (out/"complete.json").exists():
        require(store.info["finished"], "Thiếu trạng thái kết thúc")
        for name,digest in read(out/"complete.json")["hashes"].items():
            require(sha(out/name) == digest, "Sai tệp đã hoàn thành "+name)
        return
    data, gt = setup(archive, HERE, p)
    if not store.info["finished"]:
        require(torch.cuda.is_available(), "Cần chọn GPU T4 trong Colab")
        write(out/f"session_{store.start:03d}.json",dict(torch=torch.__version__,
              torchvision=torchvision.__version__,ultralytics=ultralytics.__version__,
              python=sys.version, cuda=torch.version.cuda, gpu=torch.cuda.get_device_name(0),
              resume_from=store.start))
        if model == "A_ssdlite":
            train_ssd(data, gt, p, store)
        else:
            train_yolo(data, r, p, store)
        gc.collect()
        torch.cuda.empty_cache()
        store = Store(out, HERE, spec)
    finish(store, data, gt, r, p)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]))
