"""Kiểm tra ZIP gốc mục 18 theo release.json, không giải nén hay đọc mã ứng dụng hiện tại."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs/reports/muc_18"))
from snapshot import HERE, MANIFEST, NAME, check_zip, read, sha


def verify(archive):
    release = read(HERE / "release.json")
    if release["file"] != NAME + ".zip":
        raise ValueError("Sai tên gói trong release.json.")
    if not archive.is_file():
        raise ValueError(f"Thiếu ZIP gốc tại {archive}. ZIP nằm ngoài Git. Dùng --zip để chỉ đường dẫn.")
    if archive.stat().st_size != release["bytes"]:
        raise ValueError("Dung lượng ZIP khác bản phát hành.")
    if sha(archive) != release["sha256"]:
        raise ValueError("SHA-256 của ZIP khác bản phát hành.")

    manifest = HERE / MANIFEST
    if sha(manifest) != release["manifest_sha256"]:
        raise ValueError("Sai SHA-256 của manifest.json trong kho mã.")
    data = read(manifest)
    files = data["sha256"]
    if data["version"] != NAME or not isinstance(files, dict) or not files:
        raise ValueError("Sai phiên bản hoặc danh mục tệp M18.")
    videos = sum(name.endswith(".mp4") for name in files)
    if len(files) != release["files_checked"] or videos != release["video_count"]:
        raise ValueError("Số tệp hoặc số video không khớp release.json.")
    with ZipFile(archive) as z:
        if sha256(z.read(f"{NAME}/{MANIFEST}")).hexdigest() != release["manifest_sha256"]:
            raise ValueError("Sai SHA-256 của manifest.json trong ZIP.")
    # Tái sử dụng phép kiểm danh sách, CRC và SHA-256 từng tệp của bản chốt.
    check_zip(archive, files)
    print(f"[OK] ZIP M18 khớp release.json. Đã kiểm {len(files)} tệp, gồm {videos} video.")
    print(f"SHA-256 ZIP  {release['sha256']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path, default=ROOT / "artifacts/releases" / (NAME + ".zip"),
                        help="Vị trí bản ZIP gốc nếu lưu ngoài artifacts/releases")
    args = parser.parse_args()
    try:
        verify(args.zip)
    except (OSError, BadZipFile, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"[LỖI M18] {exc}\n")
