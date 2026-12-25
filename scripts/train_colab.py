#@title B_11n · v15_1_final · chỉ chạy ô này
MODEL = "B_11n"
FOLDER = "DATN26"
import json, os, subprocess, sys, tempfile, venv
from pathlib import Path
from google.colab import drive

def run_colab():
    drive.mount("/content/drive")
    root = Path("/content/drive/MyDrive")/FOLDER
    archive = root/"v15_1_final_fit.zip"
    out = root/"26_6_23"/MODEL
    if not archive.is_file():
        raise FileNotFoundError(f"Đặt nguyên tệp ZIP tại {archive}")
    if sys.version_info < (3,11):
        raise RuntimeError("Cần Python 3.11 trở lên")
    py = Path("/content/datn_26623_env/bin/python")
    log = Path("/content")/f"datn_{MODEL}.log"
    # Colab's inline backend belongs to the notebook, not the isolated trainer.
    env = dict(os.environ, MPLBACKEND="Agg", YOLO_AUTOINSTALL="false", YOLO_VERBOSE="false", WANDB_MODE="disabled",
               PYTHONUNBUFFERED="1", OMP_NUM_THREADS="2", MKL_NUM_THREADS="2")
    for k in ("ULTRALYTICS_API_KEY","PYTHONPATH","PYTHONHOME"):
        env.pop(k, None)
    with tempfile.TemporaryDirectory(prefix="datn23_",dir="/content") as wd:
        work = Path(wd)
        env["YOLO_CONFIG_DIR"] = str(work/"settings")
        for filename, source in SOURCES.items():
            (work/filename).write_text(source, encoding="utf8")
        packages = json.loads(SOURCES["protocol.json"])["packages"]
        def quiet(*args):
            with log.open("ab") as stream:
                subprocess.run([str(a) for a in args], cwd=work, env=env, check=True,
                               stdout=stream, stderr=subprocess.STDOUT)
        log.write_text("")
        try:
            if not py.exists() or subprocess.call([str(py),"-m","pip","--version"],env=env,
                    stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL):
                try:
                    venv.EnvBuilder(with_pip=True).create(py.parents[1])
                except (OSError,subprocess.CalledProcessError):
                    quiet(sys.executable,"-m","pip","install","-q","virtualenv")
                    quiet(sys.executable,"-m","virtualenv",py.parents[1])
            quiet(py,"-m","pip","install","--disable-pip-version-check","-q",*packages)
            quiet(py,"-B",work/"train23.py",MODEL,archive,out)
        except subprocess.CalledProcessError:
            with log.open("rb") as f:
                f.seek(max(0, log.stat().st_size-3500))
                reason = f.read().decode("utf8",errors="replace").strip()
            raise RuntimeError(f"{MODEL} đã dừng. Xem {log}\n{reason}") from None
    summary = json.loads((out/"complete.json").read_text("utf8"))
    print(f"{MODEL} · Đã hoàn tất {summary['epochs']} epoch · tốt nhất ở epoch {summary['best_epoch']}")
    print(out/"results.csv", out/"metrics.json", sep="\n")
    if not summary["conversion_passed"]:
        print("Cảnh báo sai lệch PT và ONNX vượt ngưỡng. Xem metrics.json.")

# Mã nguồn độc lập của ô. Chỉ cần sao chép nguyên ô và chạy.
SOURCES = {
'protocol.json': r'''{
  "version": "26.6.23",
  "dataset": {
    "id": "v15_1_final",
    "sha256": "ce12c99c7c5c73386a2fa2f186c37010a40763873f5653f17f78090159e356f4",
    "names": [
      "bien-quang-cao"
    ],
    "counts": {
      "valid": [
        198,
        598,
        17,
        108,
        127
      ]
    },
    "batches": 116
  },
  "packages": [
    "torch==2.14.0",
    "torchvision==0.29.0",
    "ultralytics==8.4.152",
    "onnxruntime==1.30.0",
    "onnx==1.24.0",
    "pycocotools==2.0.11"
  ],
  "runs": [
    {
      "id": "B_v8n",
      "weights": "yolov8n.pt",
      "sha256": "f59b3d833e2ff32e194b5bb8e08d211dc7c5bdf144b90d2c8412c47ccfc83b36",
      "size": 960,
      "recipe": "edge",
      "eval": [
        640,
        960
      ],
      "nms": null
    },
    {
      "id": "B_11n",
      "weights": "yolo11n.pt",
      "sha256": "0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1",
      "size": 960,
      "recipe": "edge",
      "eval": [
        640,
        960
      ],
      "nms": null
    },
    {
      "id": "B_12n",
      "weights": "yolo12n.pt",
      "sha256": "419ff3dca37d69bacc93a50fa0c186a1c6f9fe62fae0f108b0872829689e9ca6",
      "size": 960,
      "recipe": "edge",
      "eval": [
        640,
        960
      ],
      "nms": null
    },
    {
      "id": "B_26n",
      "weights": "yolo26n.pt",
      "sha256": "9b09cc8bf347f0fc8a5f7657480587f25db09b34bf33b0652110fb03a8ad4fef",
      "size": 960,
      "recipe": "edge",
      "eval": [
        640,
        960
      ],
      "nms": false
    },
    {
      "id": "A_26n",
      "weights": "yolo26n.pt",
      "sha256": "9b09cc8bf347f0fc8a5f7657480587f25db09b34bf33b0652110fb03a8ad4fef",
      "size": 320,
      "recipe": "control",
      "eval": [
        320
      ],
      "nms": false
    },
    {
      "id": "A_ssdlite",
      "weights": "SSDLite320_MobileNet_V3_Large_Weights.COCO_V1",
      "sha256": "a79551df90c79834bcd3bb3845ef9d966b5449a3a9b2833ae8404778ca5d65d2",
      "size": 320,
      "recipe": "control",
      "eval": [
        320
      ],
      "nms": false
    }
  ],
  "train": {
    "epochs": 100,
    "batch": 8,
    "patience": 25,
    "workers": 0,
    "cache": false,
    "amp": true,
    "optimizer": "AdamW",
    "lr0": 0.002,
    "lrf": 0.01,
    "momentum": 0.937,
    "weight_decay": 0.0005,
    "seed": 42,
    "warmup_epochs": 3,
    "fliplr": 0.5,
    "deterministic": true,
    "plots": false,
    "verbose": false,
    "exist_ok": true,
    "val": true,
    "save": true,
    "rect": false,
    "multi_scale": 0,
    "augmentations": []
  },
  "recipes": {
    "edge": {
      "nbs": 64,
      "warmup_bias_lr": 0.1,
      "mosaic": 1,
      "close_mosaic": 10,
      "hsv_h": 0.015,
      "hsv_s": 0.7,
      "hsv_v": 0.4,
      "translate": 0.1,
      "scale": 0.5
    },
    "control": {
      "nbs": 8,
      "warmup_bias_lr": 0,
      "mosaic": 0,
      "close_mosaic": 0,
      "hsv_h": 0,
      "hsv_s": 0,
      "hsv_v": 0,
      "translate": 0,
      "scale": 0
    }
  },
  "ssdlite": {
    "num_classes": 2,
    "topk_candidates": 300,
    "beta2": 0.999
  },
  "metrics": {
    "max_dets": [
      1,
      10,
      100
    ],
    "ap_min_score": 0.001,
    "nms_iou": 0.5,
    "max_predictions": 300,
    "operating_score": 0.25,
    "match_iou": 0.5,
    "small_side_lt_px": 16,
    "small_reference_size": 640,
    "letterbox_pad": 114
  },
  "export": {
    "max_abs_delta_ap": 0.005,
    "max_abs_delta_small_recall": 0.02
  }
}
''',
'train23.py': r'''"""26.6.23 · v15_1_final, one independent training run per Colab cell."""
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
''',
'pairdata.py': r'''"""One image transform for both detectors. Torchvision class 1 is YOLO class 0."""
from pathlib import Path
from urllib.parse import urlparse

import cv2
import numpy as np
import torch
from torch.utils.data import Dataset, DataLoader
from torchvision.models.detection import (ssdlite320_mobilenet_v3_large,
                                           SSDLite320_MobileNet_V3_Large_Weights)
from ultralytics.data.dataset import YOLODataset
from scoring26 import letterbox, decode, ap, require, write
import hashlib


class SquareData(Dataset):
    collate_fn = staticmethod(YOLODataset.collate_fn)
    rect = False

    def __init__(self, images, flip=0., ssd=False):
        self.paths = sorted(Path(images).iterdir())
        self.flip, self.ssd = flip, ssd
        self.labels = []
        for path in self.paths:
            label = (path.parent.parent/"labels"/path.name).with_suffix(".txt")
            rows = np.array([line.split() for line in label.read_text().splitlines()],
                            dtype=np.float32).reshape(-1,5)
            require(np.isfinite(rows).all() and (rows[:,0]==0).all() and (rows[:,3:]>0).all(), label)
            self.labels.append(dict(cls=rows[:,:1],bboxes=rows[:,1:],im_file=str(path)))

    def __len__(self):
        return len(self.paths)

    def __getitem__(self, i):
        path = self.paths[i]
        im = cv2.imread(str(path))
        require(im is not None, path)
        h,w = im.shape[:2]
        arr,(g,l,t) = letterbox(im,320,114)
        x = torch.from_numpy(arr[0])
        boxes = torch.from_numpy(self.labels[i]["bboxes"])*torch.tensor([w,h,w,h])*g
        boxes[:,:2] += torch.tensor([l,t])
        if self.flip and torch.rand(()).item() < self.flip:
            x = x.flip(2)
            boxes[:,0] = 320-boxes[:,0]
        if self.ssd:
            center,half = boxes[:,:2],boxes[:,2:]/2
            xyxy = torch.cat([center-half,center+half],dim=1).clamp_(0,320)
            require((xyxy[:,2:]>xyxy[:,:2]).all(),path)
            return x,dict(boxes=xyxy,labels=torch.ones(len(boxes),dtype=torch.int64))
        return dict(img=(x*255).round().byte(),im_file=str(path),ori_shape=(h,w),
                    ratio_pad=((g,g),(l,t)),resized_shape=(320,320),cls=torch.zeros(len(boxes),1),
                    bboxes=boxes/320,batch_idx=torch.zeros(len(boxes)))


def build_ssd(p):
    s,m = p["ssdlite"],p["metrics"]
    model = ssdlite320_mobilenet_v3_large(weights=None,weights_backbone=None,
            num_classes=s["num_classes"], topk_candidates=s["topk_candidates"],
            detections_per_img=m["max_predictions"], score_thresh=m["ap_min_score"],
            nms_thresh=m["nms_iou"])
    require(all(t.requires_grad for t in model.backbone.parameters()),"Frozen SSD backbone")
    return model


def coco_ssd():
    weights=SSDLite320_MobileNet_V3_Large_Weights.COCO_V1
    state=weights.get_state_dict(progress=True,check_hash=True,weights_only=True)
    path=Path(torch.hub.get_dir())/"checkpoints"/Path(urlparse(weights.url).path).name
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    require(digest=="a79551df90c79834bcd3bb3845ef9d966b5449a3a9b2833ae8404778ca5d65d2",
            "Sai SHA-256 SSDLite COCO_V1")
    print("COCO SSD",digest)
    return state,path


def transfer(model,state):
    prefix = "head.classification_head."
    own = model.state_dict()
    keep = {k:v for k,v in state.items() if not k.startswith(prefix)}
    require(set(keep)=={k for k in own if not k.startswith(prefix)},"Unexpected COCO state")
    missing,extra = model.load_state_dict(keep,strict=False)
    expected = {k for k in own if k.startswith(prefix) and not k.endswith("num_batches_tracked")}
    require(set(missing)==expected and not extra,"Unexpected missing SSD keys")
    return len(keep)


class SSDOutput(torch.nn.Module):
    """Fixed batch of one. Torchvision already applied NMS. Convert foreground 1 to 0."""
    def __init__(self,model):
        super().__init__()
        self.detector=model

    def forward(self,x):
        y=self.detector([x[0]])[0]
        return torch.cat((y["boxes"],y["scores"][:,None],(y["labels"][:,None]-1).float()),1)[None]


def export_ssd(model, path):
    import onnx
    import onnxruntime as ort
    wrapper=SSDOutput(model.cpu().float()).eval()
    example=torch.rand(1,3,320,320)
    with torch.no_grad():
        torch.onnx.export(wrapper,example,str(path),opset_version=18,dynamo=False,
                          input_names=["images"],output_names=["detections"],
                          dynamic_axes={"detections":{1:"detections_count"}})
    onnx.checker.check_model(str(path))
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=2
    sess=ort.InferenceSession(str(path),opts,providers=["CPUExecutionProvider"])
    inp=sess.get_inputs()[0]
    require(inp.type=="tensor(float)" and inp.shape==[1,3,320,320],"SSD input")
    for x in (example,torch.zeros_like(example)):
        y=sess.run(None,{"images":x.numpy()})[0]
        require(y.ndim==3 and y.shape[0]==1 and y.shape[2]==6 and np.isfinite(y).all()
                and (y[:,:,5]==0).all(),"SSD output")
    return wrapper,sess


def collate(batch):
    images,targets=zip(*batch)
    return list(images),list(targets)


@torch.inference_mode()
def valid_ap(model,gt,data,metrics,device):
    model.eval()
    rows=[]
    for im in gt["images"]:
        arr,meta=letterbox(cv2.imread(str(data/"valid/images"/im["file_name"])),320,114)
        d=model([torch.from_numpy(arr[0]).to(device)])[0]
        out=torch.cat([d["boxes"],d["scores"][:,None],(d["labels"][:,None]-1).float()],1)
        rows.extend(decode(out[None].cpu(),True,meta,im,metrics))
    return ap(gt,rows,metrics)[0]


def learning_rate(t, step, batches):
    warm=round(t["warmup_epochs"]*batches)
    if step<warm:
        return t["lr0"]*step/warm
    progress=(step-warm)/max(1,t["epochs"]*batches-warm-1)
    return t["lr0"]*(1+(t["lrf"]-1)*progress)


def save_checkpoint(path,model,epoch,score):
    temp=path.with_suffix(".partial")
    torch.save(dict(state_dict=model.state_dict(),epoch=epoch,ap=score),temp)
    temp.replace(path)
''',
'scoring26.py': r'''"""Validation only. COCOeval and project-specific fixed operating point (26.3)."""
import io
import contextlib
import json
from collections import defaultdict

import cv2
import numpy as np
import torch
from torchvision.ops import nms
from pycocotools.coco import COCO
from pycocotools.cocoeval import COCOeval


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def write(path, obj):
    temp = path.with_suffix(path.suffix + ".part")
    temp.write_text(json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2), "utf8")
    temp.replace(path)


def truth(data, sources, p):
    images, anns = [], []
    m = p["metrics"]
    for i, (name, (group, w, h)) in enumerate(sorted(sources.items()), 1):
        images.append(dict(id=i, file_name=name, width=w, height=h, source_id=group))
        label = (data / "valid/images" / name).with_suffix(".txt")
        for line in (data / "valid/labels" / label.name).read_text().splitlines():
            c, x, y, bw, bh = map(float, line.split())
            require(c == 0 and bw > 0 and bh > 0, name)
            box = [(x-bw/2)*w, (y-bh/2)*h, bw*w, bh*h]
            small = min(box[2:])*m["small_reference_size"]/max(w,h) < m["small_side_lt_px"]
            anns.append(dict(id=len(anns)+1, image_id=i, category_id=1, bbox=box,
                             area=box[2]*box[3], iscrowd=0, small=small))
    counts = [len(images), len(anns), len(images)-len({a["image_id"] for a in anns}),
              len({im["source_id"] for im in images}), sum(a["small"] for a in anns)]
    require(counts == p["dataset"]["counts"]["valid"], f"valid counts {counts}")
    return dict(images=images, annotations=anns, categories=[dict(id=1, name=p["dataset"]["names"][0])])


def ap(gt, predictions, m):
    with contextlib.redirect_stdout(io.StringIO()):
        base = COCO()
        base.dataset = gt
        base.createIndex()
        if predictions:
            dt = base.loadRes([dict(d) for d in predictions])
        else:
            dt = COCO()
            dt.dataset = dict(gt, annotations=[])
            dt.createIndex()
        ev = COCOeval(base, dt, "bbox")
        ev.params.maxDets = m["max_dets"]
        ev.evaluate()
        ev.accumulate()
        ev.summarize()
        return float(ev.stats[0]), float(ev.stats[1])


def iou(a, b):
    def overlap(i):
        return max(0, min(a[i]+a[i+2], b[i]+b[i+2])-max(a[i], b[i]))
    area = overlap(0)*overlap(1)
    return area/(a[2]*a[3]+b[2]*b[3]-area)


def ratio(n, d):
    return n/d if d else None


def metrics(gt, predictions, m):
    labels, detections = defaultdict(list), defaultdict(list)
    for a in gt["annotations"]:
        labels[a["image_id"]].append(a)
    for d in predictions:
        if d["score"] >= m["operating_score"]:
            detections[d["image_id"]].append(d)
    tp = fp = fn = small_tp = small = negatives = alarms = 0
    for image in gt["images"]:
        key = image["id"]
        remaining = labels[key][:]
        small += sum(a["small"] for a in remaining)
        ds = sorted(detections[key], key=lambda d: -d["score"])[:m["max_predictions"]]
        if not remaining:
            negatives += 1
            alarms += bool(ds)
        for d in ds:
            overlaps = [iou(d["bbox"], a["bbox"]) for a in remaining]
            if overlaps and max(overlaps) >= m["match_iou"]:
                small_tp += remaining.pop(overlaps.index(max(overlaps)))["small"]
                tp += 1
            else:
                fp += 1
        fn += len(remaining)
    ap95, ap50 = ap(gt, predictions, m)
    return dict(ap=ap95, ap50=ap50, tp=tp, fp=fp, fn=fn, precision=ratio(tp,tp+fp),
                recall=ratio(tp,tp+fn), f1=ratio(2*tp,2*tp+fp+fn), small_tp=small_tp,
                small_gt=small, small_recall=ratio(small_tp,small), negative_fp_images=alarms,
                negative_images=negatives)


def letterbox(image, size, pad):
    h, w = image.shape[:2]
    gain = size/max(h,w)
    rw, rh = round(w*gain), round(h*gain)
    left, top = (size-rw)//2, (size-rh)//2
    canvas = np.full((size,size,3), pad, dtype=np.uint8)
    canvas[top:top+rh,left:left+rw] = cv2.resize(image,(rw,rh), interpolation=cv2.INTER_LINEAR)
    return np.ascontiguousarray(canvas[None,:,:,::-1].transpose(0,3,1,2), dtype=np.float32)/255, (gain,left,top)


def decode(output, e2e, meta, im, m):
    a = torch.as_tensor(output, device="cpu")
    require(a.ndim == 3 and a.shape[0] == 1 and torch.isfinite(a).all().item(), "output invalid")
    a = a[0]
    if e2e:
        require(a.shape[1] == 6 and (a[:,5] == 0).all(), "YOLO26 requires [1,N,6]")
        rows = a[a[:,4] >= m["ap_min_score"], :5]
    else:
        require(a.shape[0] == 5, "Raw head requires [1,5,N]")
        rows = a.T[a[4] >= m["ap_min_score"]].clone()
        rows[:,:2] -= rows[:,2:4]/2
        rows[:,2:4] += rows[:,:2]
        rows = rows[nms(rows[:,:4], rows[:,4], m["nms_iou"])]
    rows = rows[torch.argsort(rows[:,4], descending=True, stable=True)[:m["max_predictions"]]]
    gain, left, top = meta
    rows[:,[0,2]] = ((rows[:,[0,2]]-left)/gain).clamp(0,im["width"])
    rows[:,[1,3]] = ((rows[:,[1,3]]-top)/gain).clamp(0,im["height"])
    return [dict(image_id=im["id"], category_id=1, score=s, bbox=[x,y,r-x,b-y])
            for x,y,r,b,s in rows.tolist() if r > x and b > y]


def compare(pair, limits):
    da = abs(pair["pt"]["ap"]-pair["onnx"]["ap"])
    dr = abs(pair["pt"]["small_recall"]-pair["onnx"]["small_recall"])
    return dict(delta_ap=da, delta_small_recall=dr,
                passed=da <= limits["max_abs_delta_ap"] and dr <= limits["max_abs_delta_small_recall"])


@torch.inference_mode()
def evaluate(data, gt, out, run, p, model, session):
    m = p["metrics"]
    write(out/"valid_gt.json", gt)
    results = {}
    for size in run["eval"]:
        predictions = {"pt": [], "onnx": []}
        for im in gt["images"]:
            image = cv2.imread(str(data/"valid/images"/im["file_name"]))
            require(image is not None and image.shape[:2] == (im["height"],im["width"]), im["file_name"])
            x, meta = letterbox(image, size, m["letterbox_pad"])
            pt = model(torch.from_numpy(x))
            outputs = {"pt": pt[0] if isinstance(pt, tuple) else pt,
                       "onnx": session.run(None, {session.get_inputs()[0].name:x})[0]}
            for name, raw in outputs.items():
                predictions[name].extend(decode(raw, run["nms"] is False, meta, im, m))
        pair = {}
        for name, rows in predictions.items():
            write(out/f"valid_{size}_{name}.json", rows)
            pair[name] = metrics(gt, rows, m)
        pair["conversion"] = compare(pair, p["export"])
        results[str(size)] = pair
        print(run["id"], size, pair)
    return results
''',
}
run_colab()
