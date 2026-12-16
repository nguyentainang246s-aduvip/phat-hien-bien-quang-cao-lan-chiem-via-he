"""Đánh giá mặc định và đối chứng cùng đầu phát hiện trên bản sao riêng của valid."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

os.environ.setdefault("YOLO_OFFLINE", "true")
os.environ.setdefault("YOLO_AUTOINSTALL", "false")
HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "muc_13_8"
sys.path.insert(0, str(PREV))
sys.path.insert(0, str(HERE.parents[2] / "src"))

import onnx
import onnxruntime as ort
import torch
import ultralytics
from ultralytics import YOLO
from ultralytics.models.yolo.detect.val import DetectionValidator
from ultralytics.utils.metrics import smooth
from utils.config_loader import load_settings, resolve_model_path
from validate import DATA, SIZES, inventory, save, sha

MODES = ("pt", "pt_e2e", "onnx")


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def paths():
    cfg = load_settings()
    pt = Path(cfg["detector"]["model_path"])
    graph = Path(resolve_model_path(cfg))
    assert graph.suffix == ".onnx" and pt.suffix == ".pt"
    return {"pt": pt, "pt_e2e": pt, "onnx": graph}


def manifest():
    files = inventory(DATA)
    digest = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
    weights = {k: sha(path) for k, path in paths().items()}
    prev = read(PREV / "validation.json")
    assert len(files) == 514 and digest == prev["valid_sha256"]
    assert weights["pt"] == prev["model_sha256"]
    return dict(valid_sha256=digest, models=weights, yaml=sha(DATA / "data.yaml"),
                settings=sha(Path("configs/settings.yaml")))


def inspect_graph(path):
    graph = onnx.load(str(path))
    onnx.checker.check_model(graph)
    session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    meta = session.get_modelmeta().custom_metadata_map
    x, = session.get_inputs()
    y, = session.get_outputs()
    assert x.type == y.type == "tensor(float)" and x.shape[1] == 3
    assert all(isinstance(d, str) for d in x.shape[2:]) and y.shape[1:] == [300, 6]
    assert meta["end2end"] == "True"
    return dict(input=[x.name, x.type, x.shape], output=[y.name, y.type, y.shape],
                metadata={k: meta[k] for k in ("task", "stride", "args", "names", "end2end", "version")},
                opsets={op.domain or "ai.onnx": op.version for op in graph.opset_import},
                nodes=len(graph.graph.node), nms_nodes=sum(n.op_type == "NonMaxSuppression" for n in graph.graph.node),
                providers=session.get_providers(), checker=True)


def evaluate(mode, model_path, size, dataset, out):
    records, shapes, info, images = {}, Counter(), {}, {}

    class Capture(DetectionValidator):
        def init_metrics(self, model):
            super().init_metrics(model)
            info.update(end2end=bool(self.end2end), nms=self.args.nms, backend=model.format,
                        classes=dict(self.names))
            assert self.end2end == (mode != "pt") and len(self.names) == 1

        def update_metrics(self, preds, batch):
            super().update_metrics(preds, batch)
            target = self._prepare_batch(0, batch)
            name = Path(target["im_file"]).name
            tensor = batch["img"].cpu().contiguous().numpy()
            dims = "x".join(map(str, tensor.shape[-2:]))
            images[name] = [dims, hashlib.sha256(tensor).hexdigest()]
            shapes[dims] += 1
            pred, = preds
            assert name not in records and (pred["cls"] == 0).all()
            boxes = self.scale_preds(pred, target)["bboxes"].cpu().tolist()
            records[name] = dict(hw=list(target["ori_shape"]), labels=len(target["cls"]),
                                 preds=[b + [s] for b, s in zip(boxes, pred["conf"].tolist())])

    flags = {"nms": False} if mode == "pt_e2e" else {}
    metrics = YOLO(str(model_path), task="detect").val(
        validator=Capture, data=str(dataset / "data.yaml"), split="val", device="cpu",
        imgsz=size, batch=1, workers=0, rect=True, augment=False, conf=0.001, iou=0.7,
        max_det=300, plots=False, save_json=False, save_txt=False, verbose=False,
        project=str(dataset.parent / "eval"), name=f"{mode}_{size}", **flags)
    assert len(records) == 257 and sum(r["labels"] for r in records.values()) == 704
    assert set(records) == {p.name for p in (dataset / "valid/images").glob("*.jpg")}
    p, r, ap50, ap = map(float, metrics.box.mean_results())
    idx = smooth(metrics.box.f1_curve.mean(0), 0.1).argmax()
    path = out / f"preds_{size}.json"
    save(path, records)
    info.update(images=len(records), labels=int(metrics.nt_per_class.sum()), shapes=dict(shapes),
                precision=p, recall=r, mAP50=ap50, mAP50_95=ap,
                confidence_at_smoothed_max_f1=float(metrics.box.px[idx]), predictions_sha256=sha(path),
                input_sha256=hashlib.sha256(json.dumps(images, sort_keys=True).encode()).hexdigest())
    print(mode, size, info, flush=True)
    return info


def main(out):
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    before = manifest()
    models = paths()
    results = {}
    document = dict(manifest=before, graph=inspect_graph(models["onnx"]), python=platform.python_version(),
                    torch=str(torch.__version__), ultralytics=ultralytics.__version__, onnx=onnx.__version__,
                    onnxruntime=ort.__version__, results=results)
    with tempfile.TemporaryDirectory(dir=out) as work:
        dataset = Path(work) / "v13_7"
        shutil.copytree(DATA / "valid", dataset / "valid")
        shutil.copyfile(DATA / "data.yaml", dataset / "data.yaml")
        assert inventory(DATA) == inventory(dataset)
        for mode in MODES:
            dest = out / mode
            dest.mkdir(exist_ok=True)
            results[mode] = {}
            for size in SIZES:
                item = evaluate(mode, models[mode], size, dataset, dest)
                results[mode][size] = item
                assert item["input_sha256"] == results["pt"][size]["input_sha256"]
            save(dest / "validation.json", dict(split="val", valid_sha256=before["valid_sha256"],
                 model_sha256=before["models"][mode], conf=0.001, iou=0.7, device="cpu",
                 batch=1, max_det=300, rect=True, augment=False, results=results[mode]))
            subprocess.run([sys.executable, "-B", str(PREV / "analyze.py"), "--out", str(dest)], check=True)
        assert inventory(DATA) == inventory(dataset)
    assert before == manifest()
    old = read(PREV / "verification.json")["files_sha256"]
    document["reproduced_13_8"] = {k: sha(out / "pt" / k) == v for k, v in old.items() if k != "validation.json"}
    save(out / "validation.json", document)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    main(parser.parse_args().out)
