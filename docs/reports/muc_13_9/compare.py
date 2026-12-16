"""Ghép hộp theo nhãn ở điểm cố định, kiểm tra hai đầu end-to-end và so với mốc 13.8."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import linear_sum_assignment

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "muc_13_8"
sys.path.insert(0, str(PREV))
sys.path.insert(0, str(HERE.parents[2] / "src"))
import analyze as a
from evaluation.scoring import compute_box_iou

MODES = ("pt", "pt_e2e", "onnx")
SIZES = ("640", "960")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def key(r):
    return r["image"], int(r["line"])


def compare_boxes(left, right, conf):
    """So cả dự đoán không có nhãn. Tối đa số cặp IoU ≥ 0,50 rồi tối đa tổng IoU."""
    joined, nl, nr = [], 0, 0
    for name, sample in left.items():
        assert sample["hw"] == right[name]["hw"]
        x = [b for b in sample["preds"] if b[-1] >= conf]
        y = [b for b in right[name]["preds"] if b[-1] >= conf]
        nl += len(x)
        nr += len(y)
        mat = a.ious([b[:4] for b in x], y)
        value = np.where(mat >= 0.5, mat + min(mat.shape) + 1, 0)
        for i, j in zip(*linear_sum_assignment(value, maximize=True)):
            if value[i, j]:
                joined.append(np.abs(np.subtract(x[i], y[j])))
    diff = np.array(joined)
    return dict(matched=len(joined), only_pt_e2e=nl-len(joined), only_onnx=nr-len(joined),
                max_xyxy_px=float(diff[:, :4].max()) if joined else None,
                max_bottom_px=float(diff[:, 3].max()) if joined else None,
                max_conf=float(diff[:, 4].max()) if joined else None)


def score(records, refs):
    """Chấm độc lập bằng IoU vô hướng của dự án. Chỉ xét ngưỡng 0,22."""
    detail, fp, repeated = {}, 0, 0
    for name, item in sorted(records.items()):
        labels = list(a.truth(name, item["hw"]))
        available = dict(enumerate(labels, 1))
        paired = {}
        for b in sorted(item["preds"], key=lambda x: -x[4]):
            if b[4] < 0.22:
                break
            i = max(available, key=lambda j: compute_box_iou(available[j][0], b), default=None)
            if i is not None and compute_box_iou(available[i][0], b) >= 0.50:
                paired[i] = b
                del available[i]
            else:
                fp += 1
                # Một hộp có IoU đủ lớn nhưng nhãn tương ứng đã ghép trước đó.
                repeated += int(any(compute_box_iou(labels[j-1][0], b) >= 0.50 for j in paired))
        for i, (gt, area) in enumerate(labels, 1):
            k = (name, i)
            box = paired.get(i)
            dy = box[3]-gt[3] if box else None
            detail[k] = dict(image=name, line=i, group=a.group(area), ref=refs.get(k, ""),
                             hit=box is not None, box=box, confidence=box[4] if box else None,
                             dy_px=dy, dy_pct=100*dy/(gt[3]-gt[1]) if box else None)
    values = list(detail.values())
    assert len(values) == 704 and sum(r["group"] == "small" for r in values) == 264
    groups = dict(all=a.summary(values), small=a.summary([r for r in values if r["group"] == "small"]),
                  edited=a.summary([r for r in values if r["ref"]]))
    tp = groups["all"]["hit"]
    return dict(tp=tp, fp=fp, fp_on_used_gt=repeated, fn=704-tp, precision=tp/(tp+fp),
                recall=tp/704, groups=groups), detail


def compare_targets(left, right, small=False):
    assert left.keys() == right.keys()
    keys = {k for k in left if not small or left[k]["group"] == "small"}
    x, y = ({k for k in keys if d[k]["hit"]} for d in (left, right))
    delta = [abs(left[k]["dy_px"]-right[k]["dy_px"]) for k in x & y]
    return dict(both=len(delta), only_left=len(x-y), only_right=len(y-x), neither=len(keys-(x | y)),
                median_abs_bottom_px=float(np.median(delta)) if delta else None,
                max_abs_bottom_px=max(delta, default=None), above_15px=sum(d > 15 for d in delta))


def main(out):
    val, runtime = (a.read(out / f"{k}.json") for k in ("validation", "runtime"))
    assert val["manifest"] == runtime["manifest"]
    refs = {key(r): r["ref"] for r in rows(PREV / "feet.csv")}
    old = {key(r): r["ref"] for r in rows(PREV / "small_misses.csv")}
    assert len(refs) == 8 and len(old) == 37
    summary, details, csv_rows = {}, {}, []
    expected = {p.name for p in (a.ROOT / "valid/images").glob("*.jpg")}
    for route in ("val", "runtime"):
        results, details[route] = {}, {}
        for size in SIZES:
            data, scores, targets = {}, {}, {}
            assert len({val["results"][k][size]["input_sha256"] for k in MODES}) == 1
            for mode in MODES:
                if route == "val":
                    path = out / mode / f"preds_{size}.json"
                    assert sha(path) == val["results"][mode][size]["predictions_sha256"]
                else:
                    path = out / "runtime" / f"{mode}_{size}.json"
                    assert sha(path) == runtime["results"][size]["files"][mode]
                data[mode] = a.read(path)
                assert set(data[mode]) == expected
                scores[mode], targets[mode] = score(data[mode], refs)
                if route == "val":
                    baseline = a.read(out / mode / "analysis.json")["results"][size]
                    assert scores[mode]["fp"] == baseline["sweep"]["0.22"]["fp"]
                    assert all(scores[mode]["groups"][k] == baseline["groups"][k] for k in ("small", "edited", "all"))
                    for row in rows(out / mode / "targets.csv"):
                        if row["size"] == size:
                            r = targets[mode][key(row)]
                            assert str(r["hit"]) == row["hit"]
                            if r["hit"]:
                                assert r["box"][:4] == json.loads(row["candidate"])
            if route == "runtime":
                for name in expected:
                    assert len({data[k][name]["tensor_sha256"] for k in MODES}) == 1
            details[route][size] = targets
            pairs = {m: {group: compare_targets(targets[m], targets["onnx"], group == "small")
                         for group in ("all", "small")} for m in ("pt", "pt_e2e")}
            parity = {str(c): compare_boxes(data["pt_e2e"], data["onnx"], c) for c in (0.08, 0.22, 0.45)}
            results[size] = dict(scores=scores, versus_onnx=pairs, export=parity)
            for k, r in targets["pt"].items():
                row = dict(route=route, size=size, image=k[0], line=k[1], group=r["group"],
                           ref=r["ref"], missed_13_8=old.get(k, ""))
                for m in MODES:
                    for field in ("hit", "confidence", "dy_px", "dy_pct"):
                        row[m+"_"+field] = targets[m][k][field]
                csv_rows.append(row)
        summary[route] = results

    crosswalk = {k: dict(image=k[0], line=k[1], ref_13_8=old.get(k, ""))
                 for k, r in details["val"]["640"]["pt"].items() if r["group"] == "small"}
    for route, sizes in details.items():
        for mode in ("pt", "onnx"):
            for k, row in crosswalk.items():
                hits = [s for s in SIZES if sizes[s][mode][k]["hit"]]
                row[route+"_"+mode] = "+".join(hits) or "miss"
            missed = {k for k, r in crosswalk.items() if r[route+"_"+mode] == "miss"}
            summary[route][mode+"_misses"] = dict(total=len(missed), also_13_8=len(missed & old.keys()),
                                                 recovered_from_13_8=len(old.keys()-missed))
            if (route, mode) == ("val", "pt"):
                assert missed == old.keys()
    summary["onnx_val_vs_runtime"] = {
        s: compare_targets(details["val"][s]["onnx"], details["runtime"][s]["onnx"]) for s in SIZES}
    a.to_csv(out / "paired.csv", csv_rows)
    a.to_csv(out / "feet.csv", [r for r in csv_rows if r["ref"]])
    a.to_csv(out / "small.csv", list(crosswalk.values()))
    (out / "comparison.json").write_text(json.dumps(summary, allow_nan=False, indent=2)+"\n", encoding="utf8")
    print("OK", len(csv_rows), "pairs of target observations,", len(crosswalk), "small labels")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    main(parser.parse_args().out)
