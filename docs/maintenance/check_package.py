"""Đối chiếu các tệp của bản giải nén với manifest.json bằng Python 3.12."""
import hashlib
import json
from pathlib import Path
import sys


def main():
    root = Path(__file__).resolve().parent
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf8"))
    files = manifest["files"]
    if not files or len(files) != manifest["file_count"]:
        raise ValueError("Số tệp không khớp manifest")
    errors = []
    for name, entry in files.items():
        path = root / name
        if not path.resolve().is_relative_to(root) or not path.is_file():
            errors.append(f"Thiếu tệp hoặc sai đường dẫn — {name}")
            continue
        with path.open("rb") as stream:
            if (path.stat().st_size != entry["bytes"] or
                    hashlib.file_digest(stream, "sha256").hexdigest() != entry["sha256"]):
                errors.append(f"Nội dung đã đổi — {name}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"[OK] {manifest['name']} · {len(files)} tệp khớp dung lượng và SHA-256")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit(f"Không thể đối chiếu gói — {exc}")
