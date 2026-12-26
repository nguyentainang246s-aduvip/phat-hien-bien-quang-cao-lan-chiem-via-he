"""Tạo dữ liệu demo bằng chính luồng monitor, không mở DB lúc import."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

VIDEOS = ("video test", "videotesst2", "video test3")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Tạo hồ sơ từ ba video mẫu của dự án")
    parser.add_argument("--db", help="Chọn SQLite riêng cho buổi demo")
    parser.add_argument("--evidence-dir", help="Chọn thư mục ảnh riêng cho buổi demo")
    args = parser.parse_args(argv)
    from main import main as run_pipeline

    options = ["--mode", "monitor", "--headless", "--no-sync"]
    if args.db is not None:
        options.extend(["--db", args.db])
    if args.evidence_dir is not None:
        options.extend(["--evidence-dir", args.evidence_dir])
    for name in VIDEOS:
        source = Path("data/videos") / f"{name}.mp4"
        roi = Path("configs") / f"roi_{name.replace(' ', '_')}.json"
        if not source.is_file():
            print(f"Bỏ qua tệp không có sẵn {source}")
            continue
        run_pipeline([*options, "--source", str(source), "--config", str(roi)])


if __name__ == "__main__":
    main()
