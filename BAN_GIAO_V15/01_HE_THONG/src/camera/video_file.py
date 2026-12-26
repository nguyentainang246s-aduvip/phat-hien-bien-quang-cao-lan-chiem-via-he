"""Thời gian và kiểm tra số khung của tệp cục bộ, độc lập với tốc độ xử lý."""
from contextlib import contextmanager
import math

import cv2


class VideoReadError(RuntimeError):
    """Không thể giải mã trọn lượt video đã yêu cầu."""


def _number(cap, prop):
    try:
        value = float(cap.get(prop))
    except (TypeError, ValueError, OverflowError, KeyError, cv2.error):
        return None
    return value if math.isfinite(value) and value >= 0 else None


def frame_count(cap):
    value = _number(cap, cv2.CAP_PROP_FRAME_COUNT)
    return int(value) if value and value.is_integer() else 0


class VideoFile:
    """Một lượt giải mã. Caller sở hữu cap và phải release cả khi có lỗi."""

    def __init__(self, cap):
        self.cap = cap
        fps = _number(cap, cv2.CAP_PROP_FPS)
        self.fps_estimated = not fps
        self.fps = fps or 24.0
        if self.fps_estimated:
            print("[CẢNH BÁO VIDEO] FPS nguồn không hợp lệ. Tạm ước lượng 24 FPS.")
        self.expected = frame_count(cap)
        self.width = int(_number(cap, cv2.CAP_PROP_FRAME_WIDTH) or 0)
        self.height = int(_number(cap, cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        self._reset()

    def _reset(self):
        self.ended = False
        self.decoded = 0
        self.timestamp = 0.0
        self._origin = None
        self._offset = 0.0
        self._use_pts = True

    @property
    def count_verified(self):
        return self.ended and self.decoded == self.expected

    def rewind(self):
        try:
            if not self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0):
                raise VideoReadError("Không thể tua về đầu video.")
        except (cv2.error, OSError) as exc:
            raise VideoReadError("Lỗi khi tua về đầu video.") from exc
        self._reset()

    def sampling_warning(self, skip, max_gap):
        interval = (skip + 1) / self.fps
        if interval > max_gap:
            return (f"Với {self.fps:g} FPS và skip={skip}, hai lượt AI cách nhau "
                    f"{interval:g} giây, vượt ngưỡng {max_gap:g} giây. "
                    "Hãy giảm số khung bỏ qua để giữ chuỗi quan sát.")
        return ""

    def _advance(self):
        # Cùng quy ước đánh số từ 1 như các lần đo trước. Với VFR, dùng
        # chênh lệch giữa các mốc trình chiếu, kể cả ở khung bỏ qua AI.
        nominal = self.decoded / self.fps
        if self._use_pts:
            pts = _number(self.cap, cv2.CAP_PROP_POS_MSEC)
            if self.decoded == 1:
                self._origin = pts
            if pts is not None and self._origin is not None:
                candidate = (pts - self._origin) / 1000 + 1 / self.fps
                if candidate > self.timestamp:
                    # Tránh sai số biểu diễn làm đổi kết quả tại biên 1,5 giây.
                    self.timestamp = nominal if abs(candidate - nominal) < 1e-9 else candidate
                    return
            # Backend không cấp mốc hoặc mốc đứng/lùi. Nối tiếp từ giờ cuối
            # bằng nhịp danh định, không cộng lại thời gian khi mốc phục hồi.
            self._use_pts = False
            self._offset = self.timestamp - (self.decoded - 1) / self.fps
        self.timestamp = nominal + self._offset

    def read(self):
        try:
            ok, frame = self.cap.read()
        except (cv2.error, OSError) as exc:
            raise VideoReadError(f"Lỗi giải mã sau {self.decoded} khung hình.") from exc
        if not ok or frame is None:
            if not self.decoded or self.decoded < self.expected:
                raise VideoReadError(
                    f"Đọc thiếu khung hình ({self.decoded}/{self.expected or '?'}). "
                    "Kiểm tra tệp video hoặc bộ giải mã."
                )
            self.ended = True
            if not self.count_verified:
                print(f"[CẢNH BÁO VIDEO] Đã đọc {self.decoded} khung, số khai báo "
                      f"{self.expected or 'không rõ'}. Chưa xác minh được độ đầy đủ.")
            return False, None
        self.decoded += 1
        self._advance()
        return True, frame

    def metadata(self):
        return {
            "source_fps": self.fps,
            "fps_estimated": self.fps_estimated,
            "time_basis": "pts" if self._use_pts else "fps_fallback",
            "declared_frames": self.expected or None,
            "decoded_frames": self.decoded,
            "frame_count_verified": self.count_verified,
        }


@contextmanager
def open_video(path):
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened():
            raise VideoReadError(f"Không mở được tệp video {path}.")
        yield VideoFile(cap)
    finally:
        cap.release()
