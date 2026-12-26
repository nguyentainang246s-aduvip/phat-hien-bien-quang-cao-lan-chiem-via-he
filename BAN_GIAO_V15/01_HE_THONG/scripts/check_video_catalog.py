"""Kiểm kê clip mô phỏng v2.0 từ thư mục gốc. Không chạy AI, không sửa dữ liệu."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from video_catalog import LABELED, STRESS, intake_status, verified_group


def main():
    groups = {name: verified_group(name) for name in (LABELED, STRESS)}
    videos = groups[LABELED] + groups[STRESS]
    print(json.dumps({
        "verified_files": len(videos), "declared_field_recordings": 0,
        "groups": {k: [v["video_id"] for v in group] for k, group in groups.items()},
        "intake": list(intake_status(videos)),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
