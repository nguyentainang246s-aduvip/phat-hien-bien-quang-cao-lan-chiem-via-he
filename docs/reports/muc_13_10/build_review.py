"""Ghép số liệu từng ca và ảnh validation thành trang HTML ngoại tuyến."""
import argparse
from base64 import b64encode
import json
from pathlib import Path

from audit_cases import HERE, a, references


def build(out):
    cases = a.read(out / "cases.json")
    refs, _ = references()
    images = {}
    assert {r["ref"] for r in cases} == set(refs.values())
    for case in cases:
        name = case["image"]
        assert refs[name, case["line"]] == case["ref"]
        if name not in images:
            file = a.ROOT / "valid/images" / name
            images[name] = b64encode(file.read_bytes()).decode("ascii")
    payload = json.dumps(dict(cases=cases, images=images), separators=(",", ":")).replace("<", "\\u003c")
    template = (HERE / "review.html").read_text(encoding="utf8")
    assert template.count("/*DATA*/null") == 1
    (out / "Doi_chieu_13_10.html").write_text(template.replace("/*DATA*/null", payload), encoding="utf8")
    print(len(cases), "cases,", len(images), "photos")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    build(parser.parse_args().out)
