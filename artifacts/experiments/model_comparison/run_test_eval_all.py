"""
Đánh giá độc lập 4 mô hình YOLO trên tập Test (split='test', 267 ảnh, 146 base stems)
tại imgsz=960 và imgsz=640 trên CPU.
"""

import os
import sys
import json
import time
from pathlib import Path
from ultralytics import YOLO

data_yaml = "data/datasets/v13_clean/data.yaml"

models = [
    {
        "key": "yolov8n_retrain_960",
        "name": "YOLOv8n (Retrain)",
        "pt": "artifacts/experiments/model_comparison/results/yolov8n_retrain_960/weights/best.pt",
    },
    {
        "key": "yolo11n_960",
        "name": "YOLO11n",
        "pt": "artifacts/experiments/model_comparison/results/yolo11n_960/weights/best.pt",
    },
    {
        "key": "yolo26n_960",
        "name": "YOLO26n",
        "pt": "artifacts/experiments/model_comparison/results/yolo26n_960/weights/best.pt",
    },
    {
        "key": "yolo12n_960",
        "name": "YOLO12n",
        "pt": "artifacts/experiments/model_comparison/results/yolo12n_960/weights/best.pt",
    },
]

results = {}

for imgsz in [960, 640]:
    results[f"imgsz_{imgsz}"] = {}
    print(f"\n=======================================================")
    print(f"BẮT ĐẦU ĐÁNH GIÁ TẬP TEST Ở IMGSZ = {imgsz}")
    print(f"=======================================================")
    for m_cfg in models:
        key = m_cfg["key"]
        print(f"\n[*] Đang đánh giá {m_cfg['name']} ở imgsz={imgsz} trên split='test'...")
        t0 = time.time()
        m = YOLO(m_cfg["pt"])
        val_res = m.val(
            data=data_yaml,
            split="test",
            imgsz=imgsz,
            batch=16,
            device="cpu",
            plots=False,
            verbose=False,
        )
        elapsed = round(time.time() - t0, 2)
        rd = val_res.results_dict
        
        p = round(float(rd.get("metrics/precision(B)", 0.0)), 4)
        r = round(float(rd.get("metrics/recall(B)", 0.0)), 4)
        map50 = round(float(rd.get("metrics/mAP50(B)", 0.0)), 4)
        map50_95 = round(float(rd.get("metrics/mAP50-95(B)", 0.0)), 4)
        f1 = round(2 * p * r / (p + r) if (p + r) > 0 else 0.0, 4)
        
        res_item = {
            "model_name": m_cfg["name"],
            "imgsz": imgsz,
            "split": "test",
            "images": 267,
            "unique_base_stems": 146,
            "instances": int(val_res.nt_per_class[0]) if len(val_res.nt_per_class) > 0 else 718,
            "precision": p,
            "recall": r,
            "f1": f1,
            "map50": map50,
            "map50_95": map50_95,
            "eval_time_sec": elapsed,
        }
        results[f"imgsz_{imgsz}"][key] = res_item
        print(f"    -> P: {p} | R: {r} | F1: {f1} | mAP50: {map50} | mAP50-95: {map50_95} ({elapsed}s)")

out_path = Path("artifacts/experiments/model_comparison/results/all_models_test_direct.json")
out_path.parent.mkdir(parents=True, exist_ok=True)
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)

print(f"\n[✓] Đã lưu thành công kết quả Test Split vào: {out_path.resolve()}")
