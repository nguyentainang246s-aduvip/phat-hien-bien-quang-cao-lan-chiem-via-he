import csv
import sys
from pathlib import Path

import hashlib
import json


def summarize_release():
    root = Path(__file__).resolve().parents[1]
    path = root / "docs/reports/muc_26_6_36/training.json"
    run = json.loads(path.read_text(encoding="utf8"))
    with (root / "models/best.pt").open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != run["checkpoint_sha256"]:
            sys.exit("Trọng số hiện tại khác tệp đã dùng để lập báo cáo.")
    best, total = run["best_epoch"], run["epochs"]
    curves = run["curves"]
    print(f"{run['model']} · {run['dataset']} · checkpoint {best}/{total}")
    print("Epoch   Train loss   Valid loss   mAP50-95 (log huấn luyện)")
    for epoch in sorted({1, best, total}):
        i = epoch - 1
        print(f"{epoch:5} {curves['train_loss'][i]:12.5f} {curves['val_loss'][i]:12.5f} {curves['ap'][i]:12.5f}")


if len(sys.argv) == 1:
    summarize_release()
    sys.exit(0)

# Có thể truyền đường dẫn results.csv để xem một lượt huấn luyện riêng.
csv_path = Path(sys.argv[1])
if not csv_path.exists():
    print(f"Error: {csv_path} not found")
    sys.exit(1)

with open(csv_path, mode="r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    reader.fieldnames = [k.strip() for k in reader.fieldnames]
    rows = list(reader)

print(f"Total epochs recorded in results.csv: {len(rows)}")
print("=" * 70)

for ep in sorted({1, len(rows)}) if rows else []:
    r = rows[ep - 1]
    p = float(r["metrics/precision(B)"])
    rc = float(r["metrics/recall(B)"])
    m50 = float(r["metrics/mAP50(B)"])
    m5095 = float(r["metrics/mAP50-95(B)"])
    print(f"Epoch {ep:2d}:")
    print(f"  Train Loss: box={float(r['train/box_loss']):.4f}, cls={float(r['train/cls_loss']):.4f}, dfl={float(r['train/dfl_loss']):.4f}")
    print(f"  Val Loss  : box={float(r['val/box_loss']):.4f}, cls={float(r['val/cls_loss']):.4f}, dfl={float(r['val/dfl_loss']):.4f}")
    print(f"  Precision : {p:.4f}")
    print(f"  Recall    : {rc:.4f}")
    print(f"  mAP@50    : {m50:.4f}")
    print(f"  mAP@50-95 : {m5095:.4f}")
    print("-" * 70)

if not rows:
    sys.exit("CSV không có dòng dữ liệu.")
peak = max(rows, key=lambda r: float(r["metrics/mAP50-95(B)"]))
print(f"Mức mAP50–95 cao nhất trong CSV tại epoch {peak['epoch']}")
