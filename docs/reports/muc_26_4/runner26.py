"""Group B only. Run each job in a fresh subprocess from the generated notebook."""
import csv
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import traceback
import uuid
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

os.environ.pop("ULTRALYTICS_API_KEY", None)
os.environ.update(YOLO_AUTOINSTALL="false", WANDB_MODE="disabled", MPLBACKEND="Agg")
import cv2
import numpy as np
import onnx
import onnxruntime as ort
import torch
import torchvision
import ultralytics
import yaml
from ultralytics import YOLO, settings
from ultralytics.cfg import get_cfg

from scoring26 import require, write, evaluate, truth, decode
HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text("utf8"))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def load():
    meta = read(HERE/"inputs.json")
    file = HERE/"protocol.yaml"
    require(sha(file) == meta["protocol_sha256"], "Sai giao thức 26.3")
    p = yaml.safe_load(file.read_bytes())
    versions = dict(torch=torch.__version__, torchvision=torchvision.__version__,
                    ultralytics=ultralytics.__version__, onnxruntime_reference=ort.__version__)
    for k,v in versions.items():
        require(v.split("+")[0] == p["runtime"][k], f"{k} {v} khác phiên bản 26.3")
    runs = {r["id"]:r for r in p["runs"] if r["id"].startswith("B_")}
    require(list(runs) == ["B_v8n","B_11n","B_12n","B_26n"], "Sai nhóm B")
    return meta,p,runs


def prepare(archive, data, p):
    d = p["dataset"]
    require(sha(archive) == d["sha256"], "Sai SHA-256 của v14_final.zip")
    data.mkdir(parents=True, exist_ok=False)
    with ZipFile(archive) as z:
        for split in ("train","valid"):
            for kind in ("images","labels"):
                folder = data/split/kind
                folder.mkdir(parents=True)
                prefix = f"{split}/{kind}/"
                for path in z.namelist():
                    if path.startswith(prefix) and not path.endswith("/"):
                        name = path[len(prefix):]
                        require(name not in (".","..") and "/" not in name and "\\" not in name, path)
                        with (folder/name).open("xb") as target:
                            target.write(z.read(path))
            images = list((data/split/"images").iterdir())
            labels = list((data/split/"labels").iterdir())
            require(len(images) == len(labels) == d["counts"][split][0], split)
            require({f.stem for f in images} == {f.stem for f in labels}, split)
            lines = [f.read_text().splitlines() for f in labels]
            require(sum(map(len,lines)) == d["counts"][split][1] and
                    lines.count([]) == d["counts"][split][2], split)
    config = dict(path=data.resolve().as_posix(), train="train/images", val="valid/images", names=d["names"])
    (data/"fit.yaml").write_text(yaml.safe_dump(config), "utf8")


def arguments(p,r,data,project,batch):
    m = p["metrics"]
    args = {**p["train"], **p["augment"][r["recipe"]]}
    args.update(data=str(data/"fit.yaml"), project=str(project.resolve()), name=r["id"],
                batch=batch, nbs=batch, device=p["runtime"]["device"], imgsz=r["size"],
                conf=m["ap_min_score"], iou=m["nms_iou"], nms=r["nms"],
                max_det=m["max_predictions"], resume=False)
    get_cfg(overrides=args)
    return args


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


def probe(r,p,folder):
    # Test the real exporter with random, single-class weights. No dataset or COCO download.
    from ultralytics.nn.tasks import yaml_model_load
    from ultralytics.utils import YAML
    folder.mkdir(parents=True)
    config = folder/r["weights"].replace(".pt",".yaml")
    arch = yaml_model_load(config.name)
    arch["nc"] = 1
    YAML.save(config, arch)
    y = YOLO(str(config))
    y.model.names = {0:p["dataset"]["names"][0]}
    best = folder/"probe.pt"
    y.save(str(best))
    _,model,sess = export(best,r,p)
    with torch.inference_mode():
        for size in r["eval"]:
            x = np.zeros((1,3,size,size),np.float32)
            ref = model(torch.from_numpy(x))[0].numpy()
            out = sess.run(None, {sess.get_inputs()[0].name:x})[0]
            require(ref.shape == out.shape and np.isfinite(ref).all(), "Shape mismatch")
            decode(out,r["nms"] is False,(1,0,0),dict(id=1,width=size,height=size),p["metrics"])
            print("PROBE",r["id"], size, out.shape, flush=True)


def environment():
    return dict(python=sys.version, system=platform.platform(), cuda=torch.version.cuda,
                gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
                packages=subprocess.check_output([sys.executable,"-m","pip","freeze"], text=True).splitlines())


def guard(t):
    # 8.4.152 retries on OOM inside the first epoch. Propagate instead.
    require(hasattr(t, "_oom_retries"), "Ultralytics OOM API changed")
    t._oom_retries = 3


def fit(p,r,data,folder,batch):
    require(torch.cuda.is_available(), "Cần GPU CUDA")
    initial = Path.cwd()/r["weights"]
    require(not initial.exists(), "Thư mục tải COCO phải trống")
    model = YOLO(r["weights"])
    require(initial.is_file() and len(model.names) == 80, "Missing COCO checkpoint")
    args = arguments(p,r,data,folder,batch)
    write(folder/"request.json", dict(args=args, weights=r["weights"], sha256=sha(initial)))
    history = []
    steps = [0]

    def step(*args):
        steps[0] += 1

    def start(t):
        require(t.batch_size == batch and t.args.nbs == batch and t.amp, "Sai batch, nbs hoặc AMP")
        require(t.args.nms is r["nms"] and t.args.imgsz == r["size"], "Sai đầu phát hiện hoặc kích thước")
        require(len(t.train_loader.dataset) == p["dataset"]["counts"]["train"][0] and
                len(t.test_loader.dataset) == p["dataset"]["counts"]["valid"][0], "Loader bỏ ảnh")
        t.optimizer.register_step_post_hook(step)

    def saved(t):
        require(t.batch_size == batch and t.ema and np.isfinite(t.fitness), "Invalid epoch")
        history.append(dict(epoch=t.epoch+1, ap_native=float(t.fitness), steps=steps[0],
                            ema_updates=t.ema.updates, elapsed_s=time.monotonic()-begin))
        write(folder/"epochs.json",history)

    model.add_callback("on_train_start", start)
    model.add_callback("on_train_epoch_start", guard)
    model.add_callback("on_model_save", saved)
    begin = time.monotonic()
    model.train(**args)
    trained = folder/r["id"]
    require(history and len(history) == model.trainer.epoch+1 and steps[0] > 0, "Thiếu nhật ký epoch")
    best_row = max(history,key=lambda row:(row["ap_native"],row["epoch"]))
    result = dict(best=best_row, epochs=len(history), steps=steps[0],
                  elapsed_gpu_session_s=time.monotonic()-begin, peak_cuda_bytes=torch.cuda.max_memory_allocated(),
                  best_sha256=sha(trained/"weights/best.pt"), last_sha256=sha(trained/"weights/last.pt"),
                  results_sha256=sha(trained/"results.csv"))
    write(folder/"trained.json",result)


def measure(data,gt,r,p,folder):
    training = read(folder/"trained.json")
    src = folder/r["id"]/"weights/best.pt"
    require(sha(src) == training["best_sha256"], "Sai best.pt")
    out = folder/("eval_"+uuid.uuid4().hex[:10])
    out.mkdir()
    best = Path.cwd()/"best.pt"
    shutil.copyfile(src,best)
    file,model,sess = export(best,r,p)
    dest = out/"best.onnx"
    shutil.copyfile(file,dest)
    require(sha(file) == sha(dest), "Sai file ONNX trên Drive")
    results = evaluate(data,gt,out,r,p,model,sess)
    summary = dict(split="valid", run=r["id"], best_sha256=sha(src),
                   opsets={op.domain:op.version for op in onnx.load(str(file)).opset_import},
                   provider=sess.get_providers(), valid=results, environment=environment(),
                   hashes={f.name:sha(f) for f in out.iterdir() if f.is_file()})
    write(out/"metrics.json",summary)
    write(folder/"complete.json",dict(directory=out.name, sha256=sha(out/"metrics.json")))
    if not all(row["conversion"]["passed"] for row in results.values()):
        print("CẢNH BÁO • Sai lệch ONNX vượt ngưỡng, chưa được xét triển khai.")


def code_id():
    return {f:sha(HERE/f) for f in ("runner26.py","scoring26.py","inputs.json","protocol.yaml")}


def batch_for(root):
    require(not (root/"batch4"/"OOM.json").exists(),"Batch 4 đã hết VRAM. Dừng nhóm và báo cáo lỗi.")
    return 4 if (root/"batch8"/"OOM.json").exists() else 8


def report(group, runs, p, intervals=False):
    from scoring26 import bootstrap
    predictions, hashes = {}, {}
    gt = None
    rows = []
    for key in runs:
        folder = group/key
        if not (folder/"complete.json").is_file():
            print(key,"chưa có kết quả đầy đủ")
            continue
        require(read(folder/"run.json")["files"] == code_id(), "Khác phiên bản notebook")
        link = read(folder/"complete.json")
        out = folder/link["directory"]
        require(sha(out/"metrics.json") == link["sha256"],"Sai metrics")
        summary = read(out/"metrics.json")
        require(summary["split"]=="valid" and summary["run"]==key,"Sai kết quả")
        require(sha(folder/key/"weights/best.pt")==summary["best_sha256"],"Sai checkpoint")
        for name,value in summary["hashes"].items():
            require(sha(out/name)==value, name)
        if intervals:
            target = read(out/"valid_gt.json")
            require(gt is None or gt == target, "GT khác giữa hai mô hình")
            gt = target
            hashes[key] = link["sha256"]
            predictions[key] = read(out/"valid_640_onnx.json")
        for size,pair in summary["valid"].items():
            for backend in ("pt","onnx"):
                rows.append(dict(run=key, size=size, backend=backend, **pair[backend], **pair["conversion"]))
    if rows:
        with (group/"valid.csv").open("w",newline="",encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(group/"valid.csv", len(rows),"/16 dòng. Chưa xếp hạng triển khai.")

    if intervals:
        require(len(predictions) == len(runs), "Cần đủ bốn kết quả valid")
        stamp = group/"bootstrap_inputs.json"
        if stamp.exists():
            require(read(stamp)==hashes, "Nguồn bootstrap đã thay đổi")
        else:
            require(not (group/"bootstrap_samples.json").exists(), "Thiếu nguồn bootstrap")
            write(stamp,hashes)
        bootstrap(gt,predictions,p,group)


def main(action, key, work, root):
    settings.update({k:False for k in ("wandb","comet","mlflow","clearml","hub","neptune","raytune","dvc")
                     if k in settings})
    torch.set_num_threads(min(4,os.cpu_count() or 1))
    meta,p,runs = load()
    batch = batch_for(root)
    group = root/f"batch{batch}"
    data = work/"dataset"
    if action == "prepare":
        prepare(root.parent/"v14_final.zip",data,p)
        truth(data,meta["sources"],p)
        for r in runs.values():
            arguments(p,r,data,work,batch)
        print("Đã kiểm tra ZIP, 1030 train, 137 valid và 4 cấu hình. Batch",batch)
        print("GPU", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "Chưa có CUDA")
        return
    if action in ("report","bootstrap"):
        return report(group,runs,p,action=="bootstrap")
    r = runs[key]
    if action == "probe":
        return probe(r,p,Path.cwd()/"probe"/key)
    require(action in ("train","eval","retry"), action)
    folder = group/key
    if (folder/"complete.json").is_file():
        print("Đã hoàn tất", key)
        return
    if action == "retry":
        require(torch.cuda.is_available(),"Bật GPU CUDA trước khi thử lại")
        require(folder.exists() and not (folder/"trained.json").exists(), "Chỉ thử lại lượt bị ngắt trước khi fit xong")
        folder.rename(group/(key+"_incomplete_"+uuid.uuid4().hex[:10]))
        action = "train"
    if action == "train":
        require(torch.cuda.is_available(),"Bật GPU CUDA trước khi train")
        for sibling in runs:
            index = group/sibling/"run.json"
            if index.exists():
                require(read(index)["files"] == code_id(), "Khác phiên bản notebook trong nhóm")
        folder.mkdir(parents=True,exist_ok=False)
        write(folder/"run.json",dict(files=code_id(), batch=batch, run=key, environment=environment(),
              started=datetime.now(timezone.utc).isoformat(), dataset=p["dataset"]["sha256"], split="valid"))
        for name in code_id():
            shutil.copyfile(HERE/name,folder/name)
    else:
        require(read(folder/"run.json")["files"] == code_id(), "Khác phiên bản notebook")
    try:
        if action == "train":
            fit(p,r,data,folder,batch)
        else:
            measure(data,truth(data,meta["sources"],p),r,p,folder)
    except BaseException as e:
        record = dict(run=key, batch=batch, action=action, reason=traceback.format_exc())
        write(folder/("failure_"+uuid.uuid4().hex[:10]+".json"),record)
        if action == "train" and (isinstance(e,torch.cuda.OutOfMemoryError) or
                any(s in str(e).lower() for s in ("out of memory","cublas_status_alloc_failed"))):
            write(group/"OOM.json",record)
            print("Hết bộ nhớ. Dừng cả nhóm. Không ghép các batch.")
        raise


if __name__ == "__main__":
    main(sys.argv[1],sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4]))

