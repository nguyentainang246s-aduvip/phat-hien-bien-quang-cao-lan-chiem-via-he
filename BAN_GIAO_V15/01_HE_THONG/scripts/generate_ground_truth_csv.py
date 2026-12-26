"""Xuất các dòng đối chiếu của bộ video mô phỏng có nhãn từ JSON đánh giá."""

import json
import csv
import sys
from collections import Counter
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))
from video_catalog import LABELED, ORIGIN

JSON_PATH = ROOT_DIR / "artifacts/evaluation/gt_v1_1/verified/system_eval_results.json"
CSV_PATH = ROOT_DIR / "artifacts/evaluation/gt_v1_1/verified/ground_truth_events_simulated.csv"


def generate_gt_csv():
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    meta = data["metadata"]
    if meta.get("source_type") != ORIGIN or meta.get("purpose") != LABELED:
        raise ValueError("Cần kết quả từ nhóm clip mô phỏng có nhãn")
    sources = {v["video_id"]: v for v in data["videos"]}
    items = data["metrics_version_b_official"]["item_evaluations"]
    
    rows = []
    for it in items:
        vid = it["video_id"]
        source = sources[vid]
        if source["source_type"] != ORIGIN or source["purpose"] != LABELED:
            raise ValueError(f"Clip {vid} không thuộc bộ đánh giá có nhãn")

        oid = it["object_id"]
        tid = it.get("matched_track_id")
        gt_label = it["gt_label"]
        sys_status = it["system_status"]
        eval_res = it["eval_result"]
        overlap = it.get("avg_overlap", 0.0)
        conf = it.get("avg_conf", 0.0)
        desc = it["description"]
        kind = it.get("row_type", "unmatched_alert" if gt_label == "BACKGROUND" else "ground_truth")
        score = it.get("match_score", it.get("match_confidence") if tid is not None else None)

        rows.append({
            "Mã clip": vid,
            "Tệp video": source["video_path"],
            "Nguồn": "Mô phỏng CCTV bằng AI",
            "Nhóm": source["purpose"],
            "Loại dòng": kind,
            "Mã đối tượng (Object ID)": oid,
            "Track ID": tid if tid is not None else "N/A",
            "Mô tả trong clip": desc,
            "Nhãn đối chiếu (GT)": gt_label,
            "Thời lượng nhãn (s)": it.get("label_duration_sec"),
            "Ngưỡng xác nhận (s)": it.get("confirm_seconds"),
            "Giao thức chấm": meta.get("scoring_protocol", ""),
            "Điểm ghép": score,
            "IoU trung vị": it.get("spatial_iou") if score is not None else None,
            "Tỷ lệ đè vỉa hè (Overlap %)": f"{overlap:.1f}%" if tid is not None else "N/A",
            "Độ tin cậy AI (Conf)": f"{conf*100:.1f}%" if tid is not None else "N/A",
            "Hệ thống kết luận": sys_status,
            "Phân loại (TP/FP/FN/TN)": eval_res,
            "Ghi chú đối chiếu": it.get("justification", ""),
            "Lý do chấm": it.get("scoring_note", ""),
        })

    if not rows:
        raise ValueError("Thiếu dòng đối chiếu để xuất CSV")
    with open(CSV_PATH, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    counts = Counter(it["eval_result"] for it in items)
    print(f"[OK] {len(rows)} dòng đối chiếu mô phỏng -> {CSV_PATH}")
    print(", ".join(f"{counts[k]} {k}" for k in ("TP", "FP", "FN", "TN")))

if __name__ == "__main__":
    generate_gt_csv()
