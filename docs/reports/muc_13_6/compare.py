"""Chạy từ gốc dự án. Tái sử dụng phép đo 13.5, ghi riêng kết quả sau sửa."""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "muc_13_5"
sys.path.insert(0, str(BASE))

import run_ab as ab
from measure import measure


def write_rows(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    parser.add_argument("--logs", action="store_true", help="Lưu cả kết quả theo khung vào runs/")
    args = parser.parse_args()
    folder = args.output
    folder.mkdir(parents=True, exist_ok=True)
    if args.logs:
        (folder / "runs").mkdir(exist_ok=True)
    ab.cv2.setNumThreads(1)
    source = json.loads(ab.read(BASE / "run_summary.json"))
    baseline = json.loads(ab.read(BASE / "ket_qua.json"))
    previous = {t["key"]: t for t in baseline["targets"]}
    hashes = {path: ab.digest(path) for path in source["sha256"]}
    for path, value in hashes.items():
        if path not in ("src/tracking/tracker.py", "src/dashboard/web_app.py"):
            assert value == source["sha256"][path], path
    for case in source["inputs"]:
        assert ab.digest(case["video"]) == case["sha"]
        assert ab.digest(case["roi"]) == case["roi_sha"]

    runs, changes, rows, events, extra = {}, {}, [], [], []
    for mode in "AB":
        cfg = ab.with_overrides(ab.load_settings(), roi_crop=(mode == "B"))
        tracker = ab.build_tracker_from_settings(cfg, effective_fps=8)
        observer = ab.Observations(tracker.model)
        for case in source["inputs"]:
            scene = f"{case['scene']:02d}"
            key = scene + "_" + mode
            ref = source["runs"][key]
            frames, alerts, meta = ab.run_clip(case, cfg, tracker, observer)
            assert len(frames) == ref["steps"]
            assert all((list(f["crop"]) if f["crop"] else None) == ref["crop"] for f in frames)
            assert {k: v for k, v in meta.items() if k != "runtime"} == {
                k: v for k, v in ref["config"].items() if k != "runtime"
            }
            if args.logs:
                ab.save(folder / "runs" / (key + ".json"), frames)
            # Giữ nguyên tọa độ tham chiếu. So sánh với 13.5 thay cho ràng buộc 13.4.
            items = [{k: v for k, v in t.items() if k in ("key", "box", "path")}
                     for t in previous.values() if t["key"].startswith(scene + ".")]
            matches, leftovers = measure(scene, mode, frames, items)
            assert len(matches) == len(alerts)
            events.extend(matches)
            extra.extend(leftovers)
            runs[key] = dict(steps=len(frames), before=len(ref["events"]), after=len(alerts))
            for item in items:
                code = item["key"]
                target = previous[code]
                before, after = target[mode], item[mode]
                # Khóa ID đọc từ JSON là chuỗi, Counter trong bộ nhớ dùng số nguyên.
                after["ids"] = {str(tid): count for tid, count in after["ids"].items()}
                if before != after:
                    changes[code + "_" + mode] = {"before": before, "after": after}
                row = dict(ref=code, name=target["name"], group=target["group"], mode=mode)
                for field in ("raw", "byte", "live", "switches", "max_sec", "alerts"):
                    row[field + "_before"] = before[field]
                    row[field + "_after"] = after[field]
                rows.append(row)
            print(key, runs[key], flush=True)
    assert all(ab.digest(p) == h for p, h in hashes.items())
    write_rows(folder / "doi_chieu.csv", rows)
    write_rows(folder / "canh_bao.csv", events)
    old = Counter((e["mode"], e["ref"], e["frame"]) for e in baseline["events"])
    new = Counter((e["mode"], e["ref"], e["frame"]) for e in events)
    result = dict(baseline=ab.digest(BASE / "ket_qua.json"), sha256=hashes, runtime=meta["runtime"],
                  runs=runs, changes=changes, added=list((new - old).elements()),
                  removed=list((old - new).elements()), unmatched_live=extra)
    ab.save(folder / "ket_qua.json", result)
    print("Thay đổi", list(changes), "Thêm", result["added"], "Mất", result["removed"])


if __name__ == "__main__":
    main()
