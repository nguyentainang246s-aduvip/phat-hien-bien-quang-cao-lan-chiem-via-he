"""
==============================================================================
ĐỒ ÁN TỐT NGHIỆP: PHÁT HIỆN BIỂN HIỆU/BIỂN QUẢNG CÁO LẤN CHIẾM VỈA HÈ QUA CCTV
Module: tracking/motion_filter.py
Mục đích: Kỹ thuật 2 - Bộ lọc chuyển động và vận tốc dịch chuyển (Motion Filter)
==============================================================================
Chỉ cập nhật lịch sử bằng quan sát thật. Thời lượng đứng yên không tăng khi
đọc lại kết quả cũ hoặc khi giữa hai mẫu có khoảng không quan sát được.
"""

import math
import time
from collections import deque
from itertools import combinations


def exceeds_gap(now: float, previous: float, limit: float) -> bool:
    """Chỉ bỏ qua sai số biểu diễn tại biên, ví dụ 109/24 - 73/24."""
    gap = now - previous
    if gap <= limit:
        return False
    # Một bước biểu diễn số thực tại mốc thời gian có độ chính xác thấp nhất.
    return not math.isfinite(gap) or gap - limit > max(math.ulp(now), math.ulp(previous), math.ulp(limit))


class MotionFilter:
    """
    Bộ lọc chuyển động dựa trên phân tích quỹ đạo không gian và vận tốc tức thời.
    """
    def __init__(
        self,
        max_displacement_pixels: float = 40.0,
        max_velocity_pixels_per_sec: float = 35.0,
        window_seconds: float = 1.0,
        min_stationary_seconds: float = 2.0,
        adaptive_perspective_scale: bool = True,
        max_history_len: int = 200,
        max_observation_gap_seconds: float = 1.5,
    ):
        """
        Khởi tạo MotionFilter.

        Args:
            max_displacement_pixels: Độ dời tối đa (pixels) trong cửa sổ trượt để coi là tĩnh.
            max_velocity_pixels_per_sec: Vận tốc di chuyển tối đa (px/s) để coi là tĩnh.
            window_seconds: Độ rộng cửa sổ trượt quan sát (mặc định 1.0 giây).
            min_stationary_seconds: Thời gian đứng yên liên tục tối thiểu để xác nhận là biển tĩnh.
            adaptive_perspective_scale: Tự động thu nhỏ ngưỡng với vật thể ở xa (hộp nhỏ).
            max_history_len: Số điểm lưu tối đa trong hàng đợi deque.
            max_observation_gap_seconds: Khoảng ngắt tối đa cho phép giữ quỹ đạo.
        """
        self.max_displacement_pixels = max_displacement_pixels
        self.max_velocity_pixels_per_sec = max_velocity_pixels_per_sec
        self.window_seconds = window_seconds
        self.min_stationary_seconds = min_stationary_seconds
        self.adaptive_perspective_scale = adaptive_perspective_scale
        self.max_history_len = max_history_len
        self.max_observation_gap_seconds = max_observation_gap_seconds
        self.tracks = {}

    def update(self, track_id: int, box: tuple, timestamp: float = None, *, observed_dt=None, restart_stationary=False) -> dict:
        """
        Cập nhật tọa độ mới cho một track_id và đánh giá ngay trạng thái chuyển động.

        Args:
            track_id: Mã định danh đối tượng bám vết.
            box: Tọa độ Bounding Box (x1, y1, x2, y2).
            timestamp: Mốc thời gian thực hoặc mốc thời gian giả lập từ video clip.
            observed_dt: Phần thời gian thực sự được quan sát giữa hai mẫu, 0 sau che khuất.
            restart_stationary: Bắt đầu lại thời gian tĩnh, giữ quỹ đạo để vẫn nhận ra chuyển động.
        Returns:
            dict: Kết quả đánh giá chuyển động:
                  {
                      "track_id": int,
                      "is_moving": bool,
                      "is_stationary": bool,
                      "velocity_px_s": float,
                      "displacement_px": float,
                      "stationary_duration": float,
                      "effective_threshold": float,
                      "status": "STATIONARY" | "MOVING" | "UNKNOWN"
                  }
        """
        if timestamp is None:
            timestamp = time.monotonic()
        if not math.isfinite(timestamp):
            raise ValueError("Mốc thời gian phải hữu hạn")
        rec = self.tracks.get(track_id)
        dt = timestamp - rec["last_timestamp"] if rec else 0.0
        if rec and dt == 0:
            return self.estimate_motion(track_id, timestamp)
        if rec is None or dt < 0 or exceeds_gap(timestamp, rec["last_timestamp"], self.max_observation_gap_seconds):
            rec = self.tracks[track_id] = {
                "pos_window": deque(maxlen=self.max_history_len),
                "stationary_duration": 0.0,
                "last_timestamp": timestamp,
                "moving": False,
            }
            dt = 0.0
        rec["last_timestamp"] = timestamp
        # Tính tâm hộp và độ dài đường chéo (diagonal)
        x1, y1, x2, y2 = box
        cx = (x1 + x2) / 2.0
        cy = (y1 + y2) / 2.0
        box_diag = math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)

        window = rec["pos_window"]
        window.append((timestamp, cx, cy, box_diag))
        # Giữ cặp cuối để đo cả ở nhịp thấp khi hai mẫu cách nhau hơn cửa sổ.
        while len(window) > 2 and window[0][0] < timestamp - self.window_seconds:
            window.popleft()
        if len(window) < 2:
            return self._unknown(track_id)

        max_d = max(
            math.hypot(a[1] - b[1], a[2] - b[2])
            for a, b in combinations(window, 2)
        )
        velocity = max_d / max(0.001, timestamp - window[0][0])

        # Chuẩn hóa ngưỡng dịch chuyển theo phối cảnh camera (Perspective Scaling)
        effective_threshold = self.max_displacement_pixels
        if self.adaptive_perspective_scale:
            avg_diag = sum(p[3] for p in window) / len(window)
            if avg_diag > 0:
                # Ngưỡng co lại tỉ lệ với 50% đường chéo, tối thiểu 15px, trần max_displacement_pixels
                effective_threshold = min(
                    self.max_displacement_pixels,
                    max(15.0, avg_diag * 0.50)
                )

        # Tiêu chí phân loại đối tượng di chuyển:
        # Vận tốc vượt ngưỡng HOẶC độ dời trong cửa sổ vượt ngưỡng dịch chuyển
        is_moving = (velocity > self.max_velocity_pixels_per_sec) or (max_d > effective_threshold)

        if is_moving or restart_stationary:
            rec["stationary_duration"] = 0.0
        elif not rec["moving"]:
            rec["stationary_duration"] += dt if observed_dt is None else min(dt, max(0.0, observed_dt))
        rec["moving"] = is_moving
        stationary_duration = rec["stationary_duration"]
        is_stationary = not is_moving and stationary_duration >= self.min_stationary_seconds
        status = "MOVING" if is_moving else ("STATIONARY" if is_stationary else "UNKNOWN")
        rec["result"] = {
            "track_id": track_id,
            "is_moving": is_moving,
            "is_stationary": is_stationary,
            "velocity_px_s": round(velocity, 2),
            "displacement_px": round(max_d, 2),
            "stationary_duration": round(stationary_duration, 2),
            "effective_threshold": round(effective_threshold, 2),
            "status": status,
        }
        return rec["result"].copy()

    def _unknown(self, track_id):
        return dict(track_id=track_id, is_moving=False, is_stationary=False, velocity_px_s=0.0,
                    displacement_px=0.0, stationary_duration=0.0,
                    effective_threshold=self.max_displacement_pixels, status="UNKNOWN")

    def estimate_motion(self, track_id: int, timestamp: float = None) -> dict:
        """Chỉ đọc kết quả, không cộng thời gian cho một vị trí đã cũ."""
        rec = self.tracks.get(track_id)
        if rec is None or "result" not in rec:
            return self._unknown(track_id)
        if timestamp is not None and (timestamp < rec["last_timestamp"] or
                                      exceeds_gap(timestamp, rec["last_timestamp"], self.max_observation_gap_seconds)):
            return self._unknown(track_id)
        return rec["result"].copy()

    def reset(self, track_id: int = None):
        """Reset bộ nhớ trạng thái theo dõi chuyển động."""
        if track_id is not None:
            self.tracks.pop(track_id, None)
        else:
            self.tracks.clear()
