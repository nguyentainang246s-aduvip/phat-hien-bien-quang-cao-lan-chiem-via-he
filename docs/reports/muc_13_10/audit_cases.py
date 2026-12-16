"""Phân loại các nhãn trượt ở cả hai cỡ và đo cả lợi ích lẫn tổn thất trên valid."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "muc_13_9"
sys.path.insert(0, str(PREV.parent / "muc_13_8"))
import analyze as a

SOURCES = ("base640", "base960", "sharp960", "large1280", "tiles640")
BASE = SOURCES[:2]
# Thử các ngưỡng trên cùng hộp thô ở 960. Sàn 0,08 chỉ để chẩn đoán.
TRIALS = {**{k: (k, 0.22) for k in SOURCES},
          **{f"conf{t:02d}": ("base960", t/100) for t in (20, 16, 8)}}


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def references():
    # Giữ thứ tự N01–N05 của trang đối chiếu 13.9.
    refs, n = {}, 0
    for r in read_csv(PREV / "small.csv"):
        if r["runtime_onnx"] == "miss":
            n += int(not r["ref_13_8"])
            refs[r["image"], int(r["line"])] = r["ref_13_8"] or f"N{n:02d}"
    notes = {}
    for r in read_csv(HERE / "observations.csv"):
        assert None not in r
        for ref in r["refs"].split():
            assert ref not in notes
            notes[ref] = r["observation"]
    assert len(refs) == 39 and set(refs.values()) == set(notes)
    return refs, notes


def candidate(matrix, preds, i, matched):
    """Ưu tiên hộp đã ghép, rồi hộp đủ IoU có điểm cao nhất, cuối cùng là hộp giao nhiều nhất."""
    if i in matched:
        j = matched[i]
    else:
        eligible = [j for j in range(len(preds)) if matrix[i, j] >= 0.50]
        if eligible:
            j = max(eligible, key=lambda j: preds[j][4])
        elif preds and matrix[i].max() > 0:
            j = int(matrix[i].argmax())
        else:
            return dict(hit=False, iou=0.0, conf=None, box=None)
    b = preds[j]
    return dict(hit=i in matched, iou=float(matrix[i, j]), conf=b[4], box=b[:4])


def reason(pair):
    """Điều kiện cản ghép ở cả hai lượt. Không dùng để suy ra nguyên nhân huấn luyện."""
    assert len(pair) == 2 and not any(q["hit"] for q in pair)
    best = max((q["conf"] for q in pair if q["iou"] >= 0.50), default=None)
    if best is None:
        return "low_iou" if any(q["iou"] > 0 for q in pair) else "no_overlap"
    if best >= 0.22:
        return "assigned"
    return "weak" if best >= 0.08 else "very_weak"


def evaluate(data, level, refs):
    hit, small, info = set(), set(), {}
    extras = repeats = empty_fp = good = small_good = total = 0
    for name, sample in data.items():
        labels = list(a.truth(name, sample["hw"]))
        boxes = sample["preds"]
        mat = a.ious([l[0] for l in labels], boxes)
        match, fp = a.match(mat, boxes, level)
        extras += len(fp)
        repeats += sum(any(mat[i, j] >= 0.50 for i in match) for j in fp)
        if not labels:
            empty_fp += len(fp)
        total += len(labels)
        for i, (gt, area) in enumerate(labels):
            key = name, i+1
            if a.group(area) == "small":
                small.add(key)
            if i in match:
                hit.add(key)
                if abs(boxes[match[i]][3] - gt[3]) <= 0.1 * (gt[3]-gt[1]):
                    good += 1
                    small_good += int(key in small)
            if key in refs:
                info[key] = dict(gt=gt, area640=area, **candidate(mat, boxes, i, match))
    assert total == 704 and len(small) == 264 and refs.keys() <= small
    result = dict(tp=len(hit), fp=extras, fn=total-len(hit), precision=len(hit)/(len(hit)+extras),
                  recall=len(hit)/total, small_tp=len(small & hit), small_recall=len(small & hit)/len(small),
                  fp_on_used_gt=repeats, fp_empty_images=empty_fp, bottom10=good, small_bottom10=small_good,
                  recovered_39=sorted(refs[k] for k in hit & refs.keys()))
    return result, hit, small, info


def main(out):
    refs, notes = references()
    meta = a.read(out / "measurements.json")
    meta["runs"]["tiles640"] = a.read(out / "tiles_timing.json")["tiles640"]
    assert meta["manifest"] == a.read(PREV / "runtime.json")["manifest"] and meta["floor"] == 0.001
    files = {p.relative_to(a.ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in (a.ROOT/"valid").glob("*/*") if p.suffix.lower() in (".jpg", ".txt")}
    assert hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest() == meta["manifest"]["valid_sha256"]
    images = {p.name for p in (a.ROOT / "valid/images").glob("*.jpg")}
    records, scores, hits, samples = {}, {}, {}, {}
    for mode in SOURCES:
        path = out / f"{mode}.json"
        assert hashlib.sha256(path.read_bytes()).hexdigest() == meta["runs"][mode]["sha256"]
        records[mode] = a.read(path)
        assert set(records[mode]) == images and len(images) == 257
    for mode, (source, threshold) in TRIALS.items():
        scores[mode], hits[mode], small, samples[mode] = evaluate(records[source], threshold, refs)
    base_union = hits["base640"] | hits["base960"]
    assert small - base_union == set(refs)
    prior = a.read(PREV / "comparison.json")["runtime"]
    for mode in BASE:
        ref = prior[mode[4:]]["scores"]["onnx"]
        assert all(scores[mode][k] == ref[k] for k in ("tp", "fp", "fn", "fp_on_used_gt"))
    for mode, found in hits.items():
        reference = hits["base960"]
        scores[mode].update(gain_vs_960=len(found-reference), lost_vs_960=len(reference-found),
                            gained_small=len((found-reference) & small), lost_small=len((reference-found) & small),
                            lost_small_if_replacing_960=len((base_union-found-hits["base640"]) & small))
    rows, detailed = [], []
    for k, ref in sorted(refs.items(), key=lambda p: p[1]):
        b = samples["base640"][k]
        x, y, u, v = b["gt"]
        case = dict(ref=ref, image=k[0], line=k[1], reason=reason([samples[m][k] for m in BASE]),
                    width_px=round(u-x, 2), height_px=round(v-y, 2), area640=round(b["area640"], 2),
                    clahe=records["base640"][k[0]]["clahe"], observation=notes[ref])
        details = {mode: samples[mode][k] for mode in SOURCES}
        detailed.append(dict(**case, details=details))
        for mode, d in details.items():
            case[mode+"_conf"] = d["conf"]
            case[mode+"_iou"] = d["iou"]
        case["recovered_by"] = " ".join(m for m in TRIALS if k in hits[m])
        rows.append(case)
    a.to_csv(out / "cases.csv", rows)
    report = dict(images_with_misses=len({k[0] for k in refs}), reasons=Counter(r["reason"] for r in rows),
                  scores=scores, small_keys=len(small), all_39=len(rows),
                  distinct_names_before_rf=len({k[0].split(".rf.")[0] for k in refs}),
                  recovered_by_image_changes=sorted(refs[k] for k in
                      (hits["sharp960"] | hits["large1280"] | hits["tiles640"]) & refs.keys()))
    for name, value in (("cases", detailed), ("summary", report)):
        (out / f"{name}.json").write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2)+"\n",
                                          encoding="utf8")
    print(report["reasons"])
    for mode, r in scores.items():
        print(mode, r["tp"], r["fp"], r["small_tp"], r["gained_small"], r["lost_small"], r["recovered_39"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    main(parser.parse_args().out)
