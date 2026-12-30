"""Kiểm tra vết GT14 và S02, tùy chọn suy luận lại cả hai cấu hình."""
import argparse
import csv
import json
import os
from datetime import datetime
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from evaluation import gt14
from violation.checker import ViolationChecker


def s02_counts():
    path = ROOT / gt14.EXPERIMENT / "du_lieu/tinh_huong/doi_chieu.json"
    gt14._check(path, "7316261d665d97cc933bf64e69407d2e1a4056be72abd4fc77811a9fbb336f61", "S02")
    data = json.loads(path.read_text(encoding="utf-8-sig"))["scenes"]["S02"]
    roi = ROOT / data["source"]["roi"]
    gt14._check(roi, data["source"]["roi_sha"], "S02")
    polygons = json.loads(roi.read_text(encoding="utf-8-sig"))["polygons"]
    checker = ViolationChecker(threshold=0.30, ground_contact_rule=True, base_margin=15)
    rows = []
    for mode in ("demo", "monitor"):
        seen = [o for o in data[mode]["objects"] if not o["coast"]]
        immediate = {o["id"] for o in seen if o["conf"] >= .25 and
                     checker.check_multi(o["box"], polygons)["is_violation"]}
        confirmed = {o["id"] for o in seen if o["event"]}
        rows.append([mode, len(immediate), len(confirmed), sorted(immediate), sorted(confirmed)])
    return rows


def summary(name, report):
    for group in ("metrics_gt14", "sensitivity_h01_h11"):
        m = report[group]
        yield [name, "GT14" if group == "metrics_gt14" else "H01-H11",
               *[m[k] for k in ("true_positives", "false_positives", "false_negatives",
                                 "true_negatives", "unmatched_tn_count", "unmatched_confirmed_count",
                                 "precision", "recall", "f1_score")]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rerun", action="store_true", help="Cần đủ 14 video và 14 ROI")
    args = parser.parse_args()
    os.chdir(ROOT)
    archived = gt14.reference()
    rows = list(summary("archive", archived))
    scenes = s02_counts()
    if args.rerun:
        import cv2
        import torch
        cv2.setNumThreads(1)
        torch.set_num_threads(1)
        torch.set_num_interop_threads(1)
        out = Path("artifacts/runs") / datetime.now().strftime("gt14_%Y%m%d_%H%M%S_%f")
        out.mkdir(parents=True, exist_ok=False)
        for mode in ("full", "crop"):
            report = gt14.run(folder=out/mode, crop=mode == "crop")
            rows.extend(summary(mode, report))
        with (out / "gt14.csv").open("w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerows([["source", "group", "TP", "FP", "FN", "TN", "TN_no_track",
                                      "FP_unmatched", "precision", "recall", "F1"], *rows])
        with (out / "s02.csv").open("w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerows([["mode", "immediate", "confirmed", "ids", "alerts"], *scenes])
        print(out.resolve())
        if rows[0][1:] != rows[2][1:] or rows[1][1:] != rows[3][1:]:
            raise SystemExit("Kết quả toàn khung khác vết đã chốt. Giữ cả hai để đối chiếu.")
        (out / "COMPLETE").touch(exist_ok=False)
    for row in rows:
        print(*row[:6], f"F1={row[-1]:.2%}")
    for mode, now, final, ids, events in scenes:
        print(f"S02 {mode} · báo ngay {now} {ids} · xác nhận {final} {events}")


if __name__ == "__main__":
    main()
