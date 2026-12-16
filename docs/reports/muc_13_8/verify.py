"""Đối chiếu các cặp ghép với IoU của dự án và kiểm tra hai lượt val độc lập."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from math import isclose
from pathlib import Path
import sys

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
from evaluation.scoring import compute_box_iou

FILES = ("validation.json", "preds_640.json", "preds_960.json", "analysis.json",
         "targets.csv", "unmatched.csv", "small_misses.csv", "feet.csv")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def main(out, repeat):
    assert out.resolve() != repeat.resolve()
    hashes = {name: sha(out / name) for name in FILES}
    assert hashes == {name: sha(repeat / name) for name in FILES}
    meta = json.loads((out / "validation.json").read_text())
    assert sha(Path("models/best.pt")) == meta["model_sha256"]
    data = Path("data/datasets/v13_7/valid")
    result = json.loads((out / "analysis.json").read_text())
    rows = read_csv(out / "targets.csv")
    lookup = {(r["size"], r["image"], int(r["line"])): r for r in rows}
    assert len(lookup) == len(rows) == 1408
    for size in ("640", "960"):
        records = json.loads((out / f"preds_{size}.json").read_text())
        assert len(records) == 257
        errors = []
        checks = {key: Counter() for key in result["results"][size]["sweep"]}
        for name, sample in sorted(records.items()):
            with Image.open(data / "images" / name) as img:
                w, h = img.size
            assert [h, w] == sample["hw"]
            gt = {}
            path = data / "labels" / (Path(name).stem + ".txt")
            for i, line in enumerate(path.read_text().splitlines(), 1):
                c, x, y, a, b = map(float, line.split())
                assert c == 0
                gt[i] = ((x-a/2)*w, (y-b/2)*h, (x+a/2)*w, (y+b/2)*h)
            small = {i for i, (x, y, u, v) in gt.items() if (u-x)*(v-y) < (max(w, h)/20)**2}
            for key, counts in checks.items():
                available = dict(gt)
                for box in sorted(sample["preds"], key=lambda b: -b[4]):
                    if box[4] < float(key):
                        continue
                    i = max(available, key=lambda j: compute_box_iou(available[j], box), default=None)
                    if i is None or compute_box_iou(available[i], box) < 0.5:
                        counts["fp"] += 1
                        counts["empty_fp"] += int(not gt)
                        continue
                    actual = available.pop(i)
                    if key == "0.22":
                        row = lookup[size, name, i]
                        assert json.loads(row["candidate"]) == box[:4]
                        assert isclose(compute_box_iou(actual, box), float(row["iou"]))
                        assert isclose(box[3]-actual[3], float(row["dy_px"]), abs_tol=1e-8)
                        errors.append(abs(box[3]-actual[3]) / (actual[3]-actual[1]))
                counts.update(tp=len(gt)-len(available), fn=len(available), small_gt=len(small),
                              small_tp=len(small-available.keys()))
                if key in ("0.22", "0.001"):
                    field = "hit" if key == "0.22" else "hit_at_floor"
                    for i in gt:
                        assert lookup[size, name, i][field] == str(i not in available)
        for key, counts in checks.items():
            ref = result["results"][size]["sweep"][key]
            assert all(ref[k] == counts[k] for k in ("tp", "fp", "fn", "empty_fp", "small_tp", "small_gt"))
        assert sum(e <= 0.10 for e in errors) == result["results"][size]["groups"]["all"]["within_10pct"]
    receipt = dict(files_sha256=hashes, repeat_identical=True, checked_target_rows=len(rows),
                   checked_thresholds=list(checks), iou_function="src/evaluation/scoring.py::compute_box_iou")
    (out / "verification.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf8")
    print("OK", len(hashes), "files,", len(rows), "targets,", len(checks), "thresholds")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--repeat", type=Path, required=True)
    args = parser.parse_args()
    main(args.out, args.repeat)
