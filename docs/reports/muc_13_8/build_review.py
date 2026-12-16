"""Tạo trang đối chiếu cục bộ, nhúng ảnh valid gốc để xem khi ngoại tuyến."""
import argparse
from base64 import b64encode
from collections import defaultdict
import csv
import json
from pathlib import Path


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def build(out):
    groups = {k: [] for k in ("edited", "miss", "gain", "lost")}
    rows = defaultdict(dict)
    photos = {}
    for r in read_csv(out / "targets.csv"):
        rows[r["image"], r["line"]][r["size"]] = r
    missing = {(r["image"], r["line"]): r for r in read_csv(out / "small_misses.csv")}
    for key, pair in rows.items():
        a, b = pair["640"], pair["960"]
        reason = ""
        if a["ref"]:
            group, ref = "edited", a["ref"]
        elif key in missing:
            group, ref = "miss", missing[key]["ref"]
            reason = missing[key]["reason"]
        elif a["group"] == "small" and a["hit"] != b["hit"]:
            group = "gain" if b["hit"] == "True" else "lost"
            ref = ("G" if group == "gain" else "L") + f"{len(groups[group])+1:02d}"
        else:
            continue
        name, line = key
        if name not in photos:
            path = Path("data/datasets/v13_7/valid/images") / name
            photos[name] = b64encode(path.read_bytes()).decode("ascii")
        objects = []
        for row in (a, b):
            objects.append(dict(hit=row["hit"] == "True", box=json.loads(row["candidate"] or "null"),
                                conf=float(row["confidence"] or 0), iou=float(row["iou"]),
                                dy=float(row["dy_px"] or 0), pct=float(row["dy_pct"] or 0)))
        groups[group].append(dict(ref=ref, name=name, line=line, gt=json.loads(a["gt"]),
                                  items=objects, reason=reason))
    groups["edited"].sort(key=lambda case: case["ref"])
    template = Path(__file__).with_name("review.html").read_text(encoding="utf8")
    encoded = json.dumps(dict(groups=groups, photos=photos), separators=(",", ":")).replace("<", "\\u003c")
    page = template.replace("/*DATA*/null", encoded)
    assert page != template
    (out / "Doi_chieu_13_8.html").write_text(page, encoding="utf8")
    print({k: len(v) for k, v in groups.items()}, len(photos), "images")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    build(parser.parse_args().out)
