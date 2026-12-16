"""Đo trên hộp của chính lượt val, ghép một-một trong từng ảnh ở ngưỡng cố định."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path("data/datasets/v13_7")
REPORT = Path(__file__).resolve().parent
SIZES = (640, 960)
CONF = 0.22
LEVELS = (0.001, 0.08, CONF, 0.25, 0.45)


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def to_csv(path, rows, fields=None):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields or list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def group(area):
    return "small" if area < 1024 else "medium" if area < 9216 else "large"


def truth(name, hw):
    h, w = hw
    labels = ROOT / "valid/labels" / (Path(name).stem + ".txt")
    for line in labels.read_text(encoding="utf8").splitlines():
        cls, x, y, bw, bh = map(float, line.split())
        assert cls == 0 and bw > 0 and bh > 0
        area = bw * w * bh * h * (640 / max(w, h)) ** 2
        yield [(x-bw/2)*w, (y-bh/2)*h, (x+bw/2)*w, (y+bh/2)*h], area


def ious(gt, predictions):
    a = np.asarray(gt, float).reshape(-1, 1, 4)
    b = np.asarray(predictions, float).reshape(1, -1, 5)
    overlap = np.minimum(a[..., 2:], b[..., 2:4]) - np.maximum(a[..., :2], b[..., :2])
    inter = np.maximum(overlap, 0).prod(axis=-1)
    union = (a[..., 2:] - a[..., :2]).prod(axis=-1) + (b[..., 2:4] - b[..., :2]).prod(axis=-1) - inter
    return inter / np.maximum(union, 1e-10)


def match(iou, preds, threshold):
    """Xét điểm giảm dần, mỗi hộp lấy nhãn chưa dùng có IoU cao nhất nếu đạt 0,50."""
    available = np.ones(iou.shape[0], dtype=bool)
    pairs, false = {}, []
    for j in sorted(range(len(preds)), key=lambda k: -preds[k][4]):
        if preds[j][4] < threshold:
            break
        valid = np.flatnonzero(available & (iou[:, j] >= 0.5))
        if len(valid):
            i = int(valid[np.argmax(iou[valid, j])])
            pairs[i] = j
            available[i] = False
        else:
            false.append(j)
    return pairs, false


def summary(rows):
    hits = [r for r in rows if r["hit"]]
    px = np.array([r["dy_px"] for r in hits])
    rel = np.array([r["dy_pct"] for r in hits])
    return dict(n=len(rows), hit=len(hits), missed=len(rows)-len(hits), recall=len(hits)/len(rows),
                within_15px=int((abs(px) <= 15).sum()), within_10pct=int((abs(rel) <= 10).sum()),
                short_over_10pct=int((rel < -10).sum()), long_over_10pct=int((rel > 10).sum()),
                median_abs_px=float(np.median(abs(px))) if hits else None,
                p90_abs_px=float(np.percentile(abs(px), 90)) if hits else None,
                median_signed_pct=float(np.median(rel)) if hits else None,
                median_abs_pct=float(np.median(abs(rel))) if hits else None)


def detail(gt, area, preds, iou, i, index):
    hit = index is not None
    if not hit and preds and iou[i].max() > 0:
        index = int(iou[i].argmax())
    pred = None if index is None else preds[index]
    dy = pred[3] - gt[3] if pred else None
    best = max((preds[j][4] for j in np.flatnonzero(iou[i] >= 0.5)), default=None)
    return dict(group=group(area), area640=area, hit=hit, gt=gt, candidate=pred[:4] if pred else None,
                max_conf_iou50=best,
                confidence=pred[4] if pred else None, iou=float(iou[i, index]) if pred else 0,
                dy_px=dy, dy_pct=100*dy/(gt[3]-gt[1]) if pred else None)


def small_misses(rows):
    """Phân biệt hộp thiếu điểm, lệch vị trí, không giao và xung đột ghép."""
    output = []
    for key, a in rows[640].items():
        b = rows[960][key]
        if a["group"] != "small" or a["hit"] or b["hit"]:
            continue
        best = max(a["max_conf_iou50"] or 0, b["max_conf_iou50"] or 0)
        if best >= CONF:
            reason = "assignment"
        elif best:
            reason = "low_conf"
        elif max(a["iou"], b["iou"]) > 0:
            reason = "low_iou"
        else:
            reason = "no_overlap"
        output.append(dict(ref=f"M{len(output)+1:02d}", image=key[0], line=key[1],
                           area640=a["area640"], reason=reason,
                           max_iou_640=a["iou"], max_iou_960=b["iou"],
                           max_conf_iou50_640=a["max_conf_iou50"],
                           max_conf_iou50_960=b["max_conf_iou50"]))
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    folder = parser.parse_args().out
    native = read(folder / "validation.json")
    assert native["split"] == "val" and native["conf"] == LEVELS[0]
    assert all(size in native["results"] for size in map(str, SIZES))
    config = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in (ROOT / "valid").glob("*/*") if p.suffix.lower() in (".jpg", ".txt")}
    assert hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest() == native["valid_sha256"]
    with (REPORT.parent / "muc_13_7/decisions.csv").open(encoding="utf-8-sig") as f:
        changed = {(r["image"], int(r["line"])): r["ref"] for r in csv.DictReader(f)
                   if r["split"] == "valid" and r["decision"] == "adjust"}
    assert len(changed) == 8
    results, rows, extras = {}, {}, []
    for size in SIZES:
        observations = read(folder / f"preds_{size}.json")
        assert set(observations) == {p.name for p in (ROOT / "valid/images").glob("*.jpg")}
        sweep = {level: Counter() for level in LEVELS}
        by_target = {}
        for name, image in sorted(observations.items()):
            targets = list(truth(name, image["hw"]))
            assert image["labels"] == len(targets)
            preds = image["preds"]
            matrix = ious([t[0] for t in targets], preds)
            small = {i for i, t in enumerate(targets) if group(t[1]) == "small"}
            for level in LEVELS:
                found, fp = match(matrix, preds, level)
                sweep[level].update(tp=len(found), fp=len(fp), fn=len(targets)-len(found),
                                    small_tp=len(small.intersection(found)), small_gt=len(small),
                                    empty_fp=len(fp) if not targets else 0)
                if level == CONF:
                    fixed = found
                    extras.extend(dict(size=size, image=name, confidence=preds[j][4], box=preds[j][:4])
                                  for j in fp)
                if level == 0.001:
                    loose = found
            for i, (gt, area) in enumerate(targets):
                key = (name, i+1)
                by_target[key] = dict(size=size, image=name, line=i+1, ref=changed.get(key, ""),
                                      hit_at_floor=i in loose,
                                      **detail(gt, area, preds, matrix, i, fixed.get(i)))
        records = list(by_target.values())
        assert len(records) == 704 and sum(bool(r["ref"]) for r in records) == 8
        groups = {g: summary([r for r in records if r["group"] == g])
                  for g in ("small", "medium", "large")}
        groups["all"] = summary(records)
        groups["edited"] = summary([r for r in records if r["ref"]])
        for s in sweep.values():
            s["precision"] = s["tp"]/(s["tp"] + s["fp"])
            s["recall"] = s["tp"]/(s["tp"] + s["fn"])
        results[size] = dict(groups=groups, sweep=sweep)
        rows[size] = by_target

    assert rows[640].keys() == rows[960].keys()
    paired = {}
    for g in ("all", "small", "medium", "large"):
        pairs = [(r, rows[960][k]) for k, r in rows[640].items() if g == "all" or r["group"] == g]
        assert all(a["gt"] == b["gt"] for a, b in pairs)
        paired[g] = dict(both=sum(a["hit"] and b["hit"] for a,b in pairs),
                         only640=sum(a["hit"] and not b["hit"] for a,b in pairs),
                         only960=sum(not a["hit"] and b["hit"] for a,b in pairs),
                         neither=sum(not a["hit"] and not b["hit"] for a,b in pairs),
                         neither_at_floor=sum(not a["hit_at_floor"] and not b["hit_at_floor"]
                                              for a,b in pairs))
    all_rows = [r for size in SIZES for r in rows[size].values()]
    to_csv(folder / "targets.csv", all_rows)
    to_csv(folder / "unmatched.csv", extras, ("size", "image", "confidence", "box"))
    to_csv(folder / "feet.csv", sorted([r for r in all_rows if r["ref"]], key=lambda r: (r["ref"], r["size"])))
    misses = small_misses(rows)
    assert len(misses) == paired["small"]["neither"]
    to_csv(folder / "small_misses.csv", misses,
           ("ref", "image", "line", "area640", "reason", "max_iou_640", "max_iou_960",
            "max_conf_iou50_640", "max_conf_iou50_960"))
    result = dict(threshold=CONF, iou=0.5, results=results, paired=paired,
                  miss_reasons=Counter(r["reason"] for r in misses))
    (folder / "analysis.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n", encoding="utf8")
    print(paired)


if __name__ == "__main__":
    main()
