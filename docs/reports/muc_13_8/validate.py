"""Chạy model.val trên một bản sao chỉ chứa valid. Ghi hộp để phân tích ngoại tuyến."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile

os.environ.setdefault("YOLO_OFFLINE", "true")
os.environ.setdefault("YOLO_AUTOINSTALL", "false")

import torch
import ultralytics
from ultralytics import YOLO
from ultralytics.models.yolo.detect.val import DetectionValidator
from ultralytics.utils.metrics import smooth
import yaml

DATA = Path("data/datasets/v13_7")
MODEL = Path("models/best.pt")
SIZES = (640, 960)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(root):
    return {p.relative_to(root).as_posix(): sha(p)
            for p in sorted(root.glob("valid/*/*")) if p.suffix.lower() in (".jpg", ".txt")}


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf8")


def validate(size, dataset, output):
    records = {}
    shapes = Counter()

    class RecordBoxes(DetectionValidator):
        def update_metrics(self, preds, batch):
            super().update_metrics(preds, batch)
            for i, pred in enumerate(preds):
                sample = self._prepare_batch(i, batch)
                name = Path(sample["im_file"]).name
                assert name not in records and (pred["cls"] == 0).all()
                boxes = self.scale_preds(pred, sample)["bboxes"].cpu().tolist()
                shapes["x".join(map(str, sample["imgsz"]))] += 1
                records[name] = {
                    "hw": list(sample["ori_shape"]), "labels": len(sample["cls"]),
                    "preds": [box + [float(score)] for box, score in zip(boxes, pred["conf"].tolist())],
                }

    model = YOLO(str(MODEL))
    metrics = model.val(
        validator=RecordBoxes, data=str(dataset / "data.yaml"), split="val", imgsz=size,
        batch=1, device="cpu", workers=0, rect=True, augment=False, conf=0.001, iou=0.7,
        max_det=300, plots=False, save_json=False, save_txt=False, verbose=False,
        project=str(dataset.parent / "eval"), name=f"val{size}",
    )
    assert len(records) == 257 and sum(r["labels"] for r in records.values()) == 704
    assert set(records) == {p.name for p in (dataset / "valid/images").glob("*.jpg")}
    idx = smooth(metrics.box.f1_curve.mean(0), 0.1).argmax()
    p, r, ap50, ap = map(float, metrics.box.mean_results())
    stats = dict(images=len(records), labels=int(metrics.nt_per_class.sum()), shapes=dict(shapes),
                 precision=p, recall=r, mAP50=ap50, mAP50_95=ap,
                 confidence_at_smoothed_max_f1=float(metrics.box.px[idx]))
    assert stats["labels"] == 704
    save(output / f"preds_{size}.json", records)
    print(size, stats, flush=True)
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    before = inventory(DATA)
    assert len(before) == 514
    weights = sha(MODEL)
    cfg = yaml.safe_load((DATA / "data.yaml").read_text(encoding="utf8"))
    assert cfg["val"] == "valid/images" and cfg["nc"] == 1
    info = dict(model=str(MODEL), model_sha256=weights, python=platform.python_version(),
                torch=str(torch.__version__), ultralytics=ultralytics.__version__,
                valid_sha256=hashlib.sha256(json.dumps(before, sort_keys=True).encode()).hexdigest(),
                split="val", conf=0.001, iou=0.7, device="cpu", batch=1,
                max_det=300, rect=True, augment=False, results={})
    # Bộ nhớ đệm nhãn của Ultralytics nằm trong bản sao tạm.
    with tempfile.TemporaryDirectory(dir=output) as scratch:
        dataset = Path(scratch) / "v13_7"
        shutil.copytree(DATA / "valid", dataset / "valid")
        shutil.copyfile(DATA / "data.yaml", dataset / "data.yaml")
        assert inventory(dataset) == before
        for size in SIZES:
            info["results"][size] = validate(size, dataset, output)
            save(output / "validation.json", info)
        assert inventory(dataset) == before
    assert inventory(DATA) == before and sha(MODEL) == weights


if __name__ == "__main__":
    main()
