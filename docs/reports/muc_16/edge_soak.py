"""Đo đồng bộ 10 phút trên video đã kiểm định ở mục 15, dùng DB riêng."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "muc_15"))
from prepare import HERE, VIDEO, check, read, save, sha, source
from analyze import audit, profile, samples
from soak import run


def summarize(out, origin, crop):
    folder = out / "skip11"
    info = json.loads(read(folder / "run.json"))
    check(info["skip"] == 11 and info["crop_box"] == crop, "Sai cấu hình Edge")
    check(info["source_sha"] == sha(origin / VIDEO), "Sai nguồn")
    for name, key in [("events.jsonl", "events_sha256"), ("samples.csv", "samples_sha256")]:
        check(sha(folder / name) == info[key], "Dữ liệu đo đã thay đổi")
    rows = samples(folder / "samples.csv")
    summary = profile(rows, info)
    events = [json.loads(s) for s in read(folder / "events.jsonl").splitlines()]
    check(len(events) == info["submitted"], "Sai tổng sự kiện")
    for cycle, row in enumerate(rows):
        batch = [e for e in events if (e["frame"] - 1) // 240 == cycle]
        for field in ("new", "duplicate", "failed"):
            check(sum(e[field] for e in batch) == row[field], "Sai khoảng ghi hồ sơ")
    summary["audit"] = audit(folder, source(), events)
    summary["crop_box"] = crop
    save(folder / "summary.json", summary)
    print(summary["fps"], summary["cpu_pct"], summary["signs"]["7"], summary["audit"]["expected_once"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    out, origin = args.out.resolve(), args.input.resolve()
    out.mkdir(parents=True, exist_ok=True)
    crop = json.loads(read(HERE / "skip11/diag_crop.json"))["crop_box"]
    check(crop == [563, 3, 1280, 720], "Khác vùng cắt ở mục 15")
    if not args.audit_only:
        run(out, 11, expected_crop=crop, source_dir=origin)
    summarize(out, origin, crop)
