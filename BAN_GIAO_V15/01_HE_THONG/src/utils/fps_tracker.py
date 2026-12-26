"""Đếm tốc độ toàn phiên và làm mượt riêng số FPS hiển thị."""
import math
import time


def session_rates(frames: int, inferences: int, elapsed_sec: float) -> dict:
    """Cùng cửa sổ đo cho số khung nguồn thực đọc và số lần tracker.track trả về."""
    elapsed = elapsed_sec if math.isfinite(elapsed_sec) and elapsed_sec > 0 else 0.0
    return {
        "frames_processed": frames,
        "inference_count": inferences,
        "elapsed_sec": elapsed,
        "processing_fps": frames / elapsed if elapsed else 0.0,
        "inference_hz": inferences / elapsed if elapsed else 0.0,
    }


class FPSTracker:
    """EMA của tốc độ giữa hai lần nhận khung, chỉ dùng trên lớp phủ trực tiếp."""

    def __init__(self, alpha: float = 0.15):
        self.alpha = alpha
        self.prev_time = None
        self.smoothed_fps = 0.0

    def update(self) -> float:
        curr_time = time.perf_counter()
        if self.prev_time is None:
            self.prev_time = curr_time
            return 0.0

        delta_t = curr_time - self.prev_time
        self.prev_time = curr_time

        if delta_t > 0:
            instant_fps = 1.0 / delta_t
            if self.smoothed_fps == 0.0:
                self.smoothed_fps = instant_fps
            else:
                self.smoothed_fps = self.alpha * instant_fps + (1.0 - self.alpha) * self.smoothed_fps
        return self.smoothed_fps
