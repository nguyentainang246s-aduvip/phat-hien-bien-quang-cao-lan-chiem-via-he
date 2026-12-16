"""Chạy monitor đồng bộ bằng cờ Edge thực tế, tái sử dụng bộ đo mục 15–16."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "muc_16"))
from edge_soak import check, read, run, summarize


def main(out, origin):
    out.mkdir(exist_ok=True, parents=True)
    reference = json.loads(read(HERE.parent / "muc_16/skip11/run.json"))
    inputs = json.loads(read(origin / "input.json"))
    check(inputs["sha256"] == reference["source_sha"], "Video khác mục 16")
    crop = reference["crop_box"]
    run(out, 11, expected_crop=crop, source_dir=origin, edge_profile=True)
    summarize(out, origin, crop)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    args = parser.parse_args()
    main(args.out.resolve(), args.input.resolve())
