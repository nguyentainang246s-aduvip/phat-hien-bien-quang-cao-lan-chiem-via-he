"""Check the same reference bundle as the evaluation pipeline."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from frozen_gt import BUNDLE, ROOT, validate, verify


if __name__ == "__main__":
    try:
        clips, total, yes, no = verify()
    except (ValueError, OSError, KeyError) as exc:
        sys.exit(f"GT v1.1 · {exc}")
    print(f"GT v1.1 OK | {clips} videos | {total} objects | {yes} VIOLATION | {no} NORMAL")

