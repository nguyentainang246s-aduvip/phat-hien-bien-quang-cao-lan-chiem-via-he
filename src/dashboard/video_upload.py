"""Nhận từng MP4 cục bộ vào thư mục riêng, giữ nguyên bộ video đối chứng."""
from pathlib import Path
import os
import re
import shutil
from tempfile import NamedTemporaryFile
from threading import Lock
import unicodedata

import cv2

VIDEO_DIR = Path("data/videos")
UPLOAD_DIR = VIDEO_DIR / "uploads"
MAX_MIB = 512
_upload_lock = Lock()


class UploadError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def _validate(name, length):
    if (not name or len(name.encode("utf8")) > 200 or name != name.strip()
            or name.startswith(".") or any(c in '<>:"/\\|?*' or ord(c) < 32 for c in name)
            or re.fullmatch(r"(?i:con|prn|aux|nul|com[1-9]|lpt[1-9])", name.split(".")[0].strip())):
        raise UploadError(400, "Tên video không hợp lệ. Hãy đổi tên tệp rồi thử lại.")
    if Path(name).suffix.lower() != ".mp4":
        raise UploadError(415, "Chọn video có đuôi .mp4.")
    if not length or not re.fullmatch(r"[0-9]{1,18}", length) or int(length) < 1:
        raise UploadError(400, "Video trống hoặc không xác định được dung lượng.")
    if int(length) > MAX_MIB * 1024 * 1024:
        raise UploadError(413, f"Video vượt quá {MAX_MIB} MiB.")
    return int(length)


def _probe(path):
    with path.open("rb") as f:
        if f.read(12)[4:8] != b"ftyp":
            raise UploadError(422, "Tệp không có định dạng MP4.")
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened() or not cap.read()[0]:
            raise UploadError(422, "Không đọc được khung hình đầu tiên. Hãy thử MP4 H.264.")
    except cv2.error as exc:
        raise UploadError(422, "Không giải mã được video. Hãy thử MP4 H.264.") from exc
    finally:
        cap.release()


def receive_video(stream, name, length, *, audit):
    name = unicodedata.normalize("NFC", name)
    size = _validate(name, length)
    if not _upload_lock.acquire(blocking=False):
        raise UploadError(409, "Đang nhận video khác. Hãy thử lại sau.")
    temp = None
    try:
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        if UPLOAD_DIR.resolve().parent != VIDEO_DIR.resolve():
            raise UploadError(500, "Thư mục lưu video không hợp lệ.")
        if any(p.name.casefold() == name.casefold() for d in (VIDEO_DIR, UPLOAD_DIR) for p in d.iterdir()):
            raise UploadError(409, "Tên video đã tồn tại. Hãy đổi tên tệp trước khi thêm.")
        if shutil.disk_usage(UPLOAD_DIR).free < size + 64 * 1024 * 1024:
            raise UploadError(507, "Không đủ chỗ trống để lưu video.")
        with NamedTemporaryFile(dir=UPLOAD_DIR, prefix=".upload-", suffix=".part", delete=False) as f:
            temp = Path(f.name)
            remaining = size
            while remaining:
                chunk = stream.read(min(1024 * 1024, remaining))
                if not chunk:
                    raise UploadError(400, "Quá trình truyền bị gián đoạn. Hãy chọn lại tệp.")
                f.write(chunk)
                remaining -= len(chunk)
        _probe(temp)
        target = UPLOAD_DIR / name
        try:
            os.link(temp, target)  # Công bố tệp đã hoàn tất, không ghi đè nếu trùng tên.
        except FileExistsError as exc:
            raise UploadError(409, "Tên video đã tồn tại. Hãy đổi tên tệp.") from exc
        try:
            audit(name, size)
        except Exception:
            target.unlink()
            raise
        return name
    finally:
        try:
            if temp is not None:
                temp.unlink(missing_ok=True)
        finally:
            _upload_lock.release()
