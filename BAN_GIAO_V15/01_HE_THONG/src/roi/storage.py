"""Kiểm tra toàn bộ vùng trước khi thay thế tệp ROI trên đĩa."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import sqlite3
import time
from contextlib import closing, contextmanager, nullcontext

from .geometry import region
from .roi_manager import ROIManager


class ROIError(ValueError):
    """Nguồn, cấu hình hoặc hình học không đủ điều kiện để giám sát."""


class ROIConflict(ROIError):
    """Video hoặc bản ROI đã thay đổi trong lúc vẽ."""


@contextmanager
def roi_write_lock(path):
    """Khóa theo tệp đích, dùng chung cho Web, OpenCV và đối soát nhật ký.

    SQLite giữ khóa ghi trên một tệp riêng, không phụ thuộc DB của từng
    Dashboard. Không xóa tệp khóa vì tiến trình khác có thể đang chờ trên nó.
    Đóng kết nối hoặc kết thúc tiến trình sẽ nhả khóa, kể cả khi gặp lỗi.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    guard = path.with_name(f".{path.name}.roi.lock")
    try:
        conn = sqlite3.connect(guard, timeout=5.0)
    except sqlite3.Error as exc:
        raise OSError("Không mở được khóa lưu ROI.") from exc
    with closing(conn):
        try:
            conn.execute("BEGIN IMMEDIATE")
        except sqlite3.Error as exc:
            if getattr(exc, "sqlite_errorcode", None) in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise ROIConflict("ROI đang được lưu ở phiên khác. Hãy mở lại video.") from exc
            raise OSError("Không khóa được tệp ROI.") from exc
        yield


def checked_polygons(polygons, width, height):
    if not all(type(n) is int and 0 < n <= 2**31 - 1 for n in (width, height)):
        raise ROIError("Chiều rộng và chiều cao ROI phải là số nguyên dương.")
    if not isinstance(polygons, list) or not polygons:
        raise ROIError("Cần ít nhất một vùng vỉa hè.")
    result = []
    for index, item in enumerate(polygons, 1):
        points = item.get("points") if isinstance(item, dict) else item
        if not isinstance(points, list) or len(points) < 3:
            raise ROIError(f"Vùng {index} chưa đủ ba đỉnh.")
        for point in points:
            # Canvas và inference_crop cho phép đỉnh trên đường biên phải/dưới.
            if (not isinstance(point, list) or len(point) != 2
                    or any(type(n) is not int for n in point)
                    or not (0 <= point[0] <= width and 0 <= point[1] <= height)):
                raise ROIError(f"Vùng {index} có tọa độ không nguyên hoặc nằm ngoài khung hình.")
        if len(set(map(tuple, points))) != len(points) or region(points) is None:
            raise ROIError(f"Vùng {index} có đỉnh trùng, tự cắt hoặc diện tích bằng 0.")
        result.append(points)
    return result


def parse_config(raw):
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (ValueError, RecursionError) as exc:
        raise ROIError("Không đọc được JSON cấu hình ROI.") from exc
    if not isinstance(data, dict):
        raise ROIError("Cấu hình ROI phải là một đối tượng JSON.")
    res = data.get("resolution")
    if isinstance(res, dict):
        res = [res.get("width"), res.get("height")]
    if not isinstance(res, list) or len(res) != 2:
        raise ROIError("ROI cần có resolution hợp lệ.")
    polygons = data.get("polygons", [data.get("polygon_points")])
    data["polygons"] = checked_polygons(polygons, *res)
    if "camera_id" in data and (not isinstance(data["camera_id"], str) or not data["camera_id"].strip()):
        raise ROIError("Mã camera không hợp lệ.")
    return data


def revision(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else ""


def write_roi(path, polygons, width, height, camera_id, *, source_sha256=None,
              expected_revision=None, audit=None):
    """Chỉ công bố tệp sau khi ROIManager nạp lại đúng toàn bộ vùng."""
    path = Path(path)
    polygons = checked_polygons(polygons, width, height)
    document = dict(
        camera_id=camera_id, description="Vùng vỉa hè cố định",
        resolution=dict(width=width, height=height),
        total_regions=len(polygons), total_points=sum(map(len, polygons)),
        polygons=polygons, polygon_points=polygons[0],
        created_at=time.strftime("%Y-%m-%d %H:%M:%S"),
    )
    if source_sha256 is not None:
        document["source_sha256"] = source_sha256
    if audit is not None or expected_revision is not None:
        # Cả OpenCV và Web đều tiêu thụ phiên bản cũ khi lưu lại cùng tọa độ.
        document["operation_id"] = audit.operation_id if audit else secrets.token_hex(16)
    raw = (json.dumps(document, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
    new_revision = hashlib.sha256(raw).hexdigest()
    with roi_write_lock(path):
        if expected_revision is not None and revision(path) != expected_revision:
            raise ROIConflict("ROI đã thay đổi. Hãy mở lại video trước khi lưu.")
        # Chỉ tệp tạm riêng của đích này có thể còn lại sau khi tiến trình chết.
        temp = path.with_name(f".{path.name}.roi.pending.tmp")
        temp.unlink(missing_ok=True)
        fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            manager = ROIManager(str(temp))
            if (manager.polygons != polygons or manager.camera_id != camera_id
                    or (manager.orig_width, manager.orig_height) != (width, height)
                    or parse_config(temp.read_bytes()) != document):
                raise ROIError("Dữ liệu đọc lại khác bản vừa vẽ. Đã giữ tệp cũ.")
            with audit.publishing(document, expected_revision, new_revision) if audit else nullcontext():
                os.replace(temp, path)
                temp = None
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)
    return {**document, "revision": new_revision}
