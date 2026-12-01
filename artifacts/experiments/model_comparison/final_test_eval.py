"""
ĐÁNH GIÁ ĐỘC LẬP CUỐI CÙNG TRÊN TẬP TEST (267 ảnh, 718 hộp).
CHỈ CHẠY ĐÚNG 1 LẦN sau khi đã chốt mô hình, cải tiến và ngưỡng từ tập VALIDATION và
benchmark trên thiết bị triển khai mục tiêu.
"""

import argparse
import json
from pathlib import Path
from ultralytics import YOLO


def main():
    parser = argparse.ArgumentParser(description="Final locked test evaluation (run once after val selection)")
    parser.add_argument("--model", type=str, required=True, help="Đường dẫn weights .pt hoặc .onnx cần đánh giá cuối")
    parser.add_argument("--data", type=str, default="data/datasets/v13_clean/data.yaml")
    parser.add_argument("--imgsz", type=int, default=960)
    parser.add_argument("--nms-free", action="store_true", help="Bật nms=False cho YOLO26 đầu E2E NMS-Free")
    parser.add_argument("--name", type=str, default="final_winner_test")
    args = parser.parse_args()

    out_dir = Path("artifacts/experiments/model_comparison/final_test_results")
    out_dir.mkdir(parents=True, exist_ok=True)

    m = YOLO(args.model)
    val_kwargs = {
        "data": args.data,
        "split": "test",
        "imgsz": args.imgsz,
        "device": "cpu",
        "plots": True,
        "save_json": True,
        "project": str(out_dir),
        "name": args.name,
        "exist_ok": True,
    }
    if args.nms_free:
        val_kwargs["nms"] = False

    res = m.val(**val_kwargs)
    rd = res.results_dict
    summary = {
        "model": args.model,
        "split": "test",
        "imgsz": args.imgsz,
        "nms_free": args.nms_free,
        "precision": round(float(rd.get("metrics/precision(B)", 0.0)), 4),
        "recall": round(float(rd.get("metrics/recall(B)", 0.0)), 4),
        "map50": round(float(rd.get("metrics/mAP50(B)", 0.0)), 4),
        "map50_95": round(float(rd.get("metrics/mAP50-95(B)", 0.0)), 4),
    }

    out_json = out_dir / f"{args.name}_summary.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

