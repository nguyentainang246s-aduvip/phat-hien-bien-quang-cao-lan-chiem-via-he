"""Chấm lại từng tổ hợp bằng IoU của ứng dụng và đối chiếu danh sách cũ."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from audit_cases import PREV, TRIALS, a, references
sys.path.insert(0, str(PREV.parents[2]/"src"))
from evaluation.scoring import compute_box_iou


def recount(data, threshold):
    found = set()
    extras = small_hits = small_feet = 0
    for name, frame in data.items():
        remaining = dict(enumerate(a.truth(name, frame["hw"]), 1))
        for box in sorted(frame["preds"], key=lambda p: -p[-1]):
            if box[4] < threshold:
                break
            line = max(remaining, key=lambda j: compute_box_iou(box, remaining[j][0]), default=None)
            if not line or compute_box_iou(box, remaining[line][0]) < 0.50:
                extras += 1
                continue
            gt, area = remaining.pop(line)
            found.add((name, line))
            if area < 1024:
                small_hits += 1
                small_feet += int(abs(box[3]-gt[3]) <= 0.1*(gt[3]-gt[1]))
    return found, extras, small_hits, small_feet


def main(out):
    report = a.read(out / "summary.json")
    refs, _ = references()
    cases = a.read(out / "cases.json")
    assert len(cases) == 39 and {r["ref"] for r in cases} == set(refs.values())
    assert Counter(c["reason"] for c in cases) == report["reasons"]
    repeated = recount(a.read(out / "control960.json"), 0.22)
    for k, (data, threshold) in TRIALS.items():
        actual = recount(a.read(out / (data+".json")), threshold)
        found, fp, small, feet = actual
        r = report["scores"][k]
        assert (len(found), fp, small, feet) == (r["tp"], r["fp"], r["small_tp"], r["small_bottom10"])
        assert sorted(refs[j] for j in found & refs.keys()) == r["recovered_39"]
        if k == "base960":
            assert actual == repeated
        if data == k:
            for case in cases:
                d = case["details"][k]
                assert d["hit"] == ((case["image"], case["line"]) in found)
                if d["box"]:
                    assert abs(compute_box_iou(d["box"], d["gt"])-d["iou"]) < 1e-8
    check = dict(settings=len(TRIALS), labels_per_setting=704, baseline960_reproduced=True,
                 box_cases=len(cases), iou="src/evaluation/scoring.py::compute_box_iou")
    (out / "checks.json").write_text(json.dumps(check, indent=2)+"\n", encoding="utf8")
    print(check)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    main(parser.parse_args().out)
