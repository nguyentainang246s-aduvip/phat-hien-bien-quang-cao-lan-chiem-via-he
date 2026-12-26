"""Thu khung mới nhất từ camera, đọc tuần tự đối với tệp video."""

import math
import os
import threading
import time

import cv2

from utils.security import mask_source_url
from .video_file import VideoFile, VideoReadError


class StreamReader:
    """Một consumer. read() trả (ok, frame), pending phân biệt chờ với kết thúc.

    Trên nguồn trực tiếp, captured_at là giờ đơn điệu ngay sau khi giải mã.
    Với tệp, captured_at là thời gian video tính từ đầu lượt hiện tại.
    discontinuity yêu cầu bỏ trạng thái cũ trước khi xử lý khung vừa nhận.
    """

    WAIT_SECONDS = 0.15
    START_SECONDS = 3.0
    STALL_SECONDS = 5.0
    MAX_FRAME_AGE_SECONDS = 0.6  # Tuổi của ảnh đang chờ xử lý
    MAX_CAPTURE_GAP_SECONDS = 0.6  # Khoảng cách giữa hai lần giải mã thành công
    JOIN_SECONDS = 0.25

    def __init__(self, source, reconnect_delay: float = 2.0, max_retries: int = 10, loop: bool = False):
        self.source = int(source) if isinstance(source, str) and source.isdigit() else source
        self.is_live_stream = isinstance(self.source, int) or (
            isinstance(self.source, str) and self.source.lower().startswith(("rtsp://", "http://", "https://"))
        )
        self.reconnect_delay = reconnect_delay
        self.max_retries = max_retries
        self.loop = loop
        self.looped = False
        self.width, self.height, self.fps = 1280, 720, 24.0
        self.fps_estimated = True
        self.cap = None
        self.status = "waiting"
        self.video = None
        self.error_message = ""
        self.captured_at = None
        self.discontinuity = False
        self._previous_shape = None
        self._closed = threading.Event()
        self._ready = threading.Condition()
        self._stop_event = None
        self._workers = []
        self._lost = False
        self._latest_frame = None
        self._latest_ts = None
        self._frame_seq = 0
        self._last_consumed_seq = 0
        self._new_session = False
        self._capture_gap = False
        if isinstance(self.source, str) and self.source.lower().startswith("rtsp://"):
            os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", "rtsp_transport;tcp|timeout;2000000")
        if not self._connect():
            self.status = "reconnecting" if self.is_live_stream else "failed"
            if not self.is_live_stream:
                self.error_message = "Không mở được tệp video."

    @property
    def pending(self):
        """Chưa có khung. Caller có thể cập nhật giao diện rồi thử đọc tiếp."""
        return self.status in ("waiting", "reconnecting")

    @staticmethod
    def _live_metadata(cap):
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0) or 1280
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0) or 720
        fps = cap.get(cv2.CAP_PROP_FPS)
        valid = bool(fps and math.isfinite(fps) and 5 <= fps <= 120)
        return width, height, float(fps) if valid else 24.0, not valid

    def _connect(self):
        if self._closed.is_set():
            return False
        print(f"[CAMERA STREAM] Đang kết nối nguồn: {mask_source_url(self.source)}...")
        if not self.is_live_stream:
            if self.cap is not None:
                self.cap.release()
                self.cap = None
            if not os.path.isfile(self.source):
                return False
            self.cap = cv2.VideoCapture(self.source)
            if not self.cap.isOpened():
                return False
            self.video = VideoFile(self.cap)
            self.fps = self.video.fps
            self.fps_estimated = self.video.fps_estimated
            self.width = self.video.width or 1280
            self.height = self.video.height or 720
            return True

        self._stop_worker_thread()
        with self._ready:
            self._workers = [thread for thread in self._workers if thread.is_alive()]
            # Một phiên dự phòng nếu backend cũ kẹt trong mã native. Không sinh vô hạn.
            if self._closed.is_set() or len(self._workers) >= 2:
                return False
            stop = threading.Event()
            self._stop_event = stop
            self._lost = False
            self._latest_frame = self._latest_ts = None
            self._capture_gap = False
            self._new_session = True
            worker = threading.Thread(target=self._capture_worker, args=(stop,), daemon=True)
            self._workers.append(worker)
            worker.start()
            self._ready.wait_for(
                lambda: self._latest_frame is not None or self._lost or stop.is_set(),
                timeout=self.START_SECONDS,
            )
            if self._latest_frame is not None and not stop.is_set():
                return True
        # Không join trong khóa công bố khung.
        self._stop_worker_thread()
        return False

    def _stop_worker_thread(self):
        with self._ready:
            if self._stop_event is None:
                return
            self._stop_event.set()
            self._stop_event = None
            self.cap = None
            self._latest_frame = None
            worker = self._workers[-1]
            self._ready.notify_all()
        worker.join(timeout=self.JOIN_SECONDS)

    def _capture_worker(self, stop):
        """Chỉ worker của phiên này được mở, đọc và giải phóng cap của nó."""
        cap = None
        try:
            cap = cv2.VideoCapture(self.source)
            if not cap.isOpened():
                return
            metadata = self._live_metadata(cap)
            with self._ready:
                if stop.is_set():
                    return
                self.cap = cap
                self.width, self.height, self.fps, self.fps_estimated = metadata
            while not stop.is_set():
                ok, frame = cap.read()
                timestamp = time.monotonic()
                if not ok or frame is None:
                    break
                with self._ready:
                    if stop.is_set():
                        break
                    # Giữ dấu gián đoạn cho tới khi consumer nhận được một ảnh mới.
                    # Nhiều ảnh đến trong lúc AI bận không được xóa dấu này.
                    if self._latest_ts is not None and timestamp - self._latest_ts > self.MAX_CAPTURE_GAP_SECONDS:
                        self._capture_gap = True
                    self._frame_seq += 1
                    self._latest_frame = frame
                    self._latest_ts = timestamp
                    self._ready.notify_all()
        except (cv2.error, OSError, ValueError, OverflowError):
            print(f"[CẢNH BÁO] Lỗi đọc camera: {mask_source_url(self.source)}")
        finally:
            with self._ready:
                if not stop.is_set():
                    self.cap = None
                    self._lost = True
                    self._ready.notify_all()
            if cap is not None:
                cap.release()

    def _read_live(self):
        with self._ready:
            self._ready.wait_for(
                lambda: self._frame_seq > self._last_consumed_seq or self._lost or self._closed.is_set(),
                timeout=self.WAIT_SECONDS,
            )
            if self._closed.is_set():
                self.status = "closed"
                return False, None
            now = time.monotonic()
            ts = self._latest_ts
            if self._frame_seq > self._last_consumed_seq and self._latest_frame is not None:
                self._last_consumed_seq = self._frame_seq
                frame, self._latest_frame = self._latest_frame, None
                if now - ts <= self.MAX_FRAME_AGE_SECONDS:
                    shape = frame.shape[:2]
                    self.discontinuity = self.captured_at is not None and (
                        self._new_session or self._capture_gap or shape != self._previous_shape
                    )
                    self._new_session = self._capture_gap = False
                    self._previous_shape = shape
                    self.height, self.width = shape
                    self.captured_at = ts
                    self.status = "frame"
                    return True, frame.copy()
            if self._lost or ts is None or now - ts >= self.STALL_SECONDS:
                self.status = "reconnecting"
            else:
                self.status = "waiting"
            return False, None

    def read(self):
        """Chỉ trả True một lần cho mỗi số thứ tự, kể cả sau kết nối lại."""
        self.looped = self.discontinuity = False
        if self._closed.is_set() or self.status in ("failed", "eof"):
            return False, None
        if self.status == "reconnecting" and not self._reconnect():
            self.status = "closed" if self._closed.is_set() else "failed"
            return False, None
        if self.is_live_stream:
            return self._read_live()

        try:
            ok, frame = self.video.read()
            if not ok and self.loop:
                self.rewind()
                ok, frame = self.video.read()
                self.looped = True
        except VideoReadError as exc:
            self.error_message = str(exc)
            self.status = "failed"
            return False, None
        if not ok:
            self.status = "eof"
            return False, None
        self.captured_at = self.video.timestamp
        self.status = "frame"
        return True, frame

    def rewind(self):
        """Bắt đầu lại tệp, kể cả bộ đếm dùng sau lượt khởi động benchmark."""
        if self.video is None or self._closed.is_set() or self.status == "failed":
            raise VideoReadError(self.error_message or "Không thể tua nguồn này.")
        self.video.rewind()
        self.status = "waiting"
        self.captured_at = None

    def _reconnect(self):
        """Giữ giới hạn số lần thử và backoff. release() đánh thức cả khi đang chờ."""
        if not self.is_live_stream and not os.path.isfile(self.source):
            return False
        self._stop_worker_thread()
        retries = 0
        while not self.max_retries or retries < self.max_retries:
            delay = min(30.0, self.reconnect_delay * 1.5 ** min(retries, 8))
            retries += 1
            print(f"[RECONNECT #{retries}] Thử kết nối lại sau {delay:.1f}s...")
            if self._closed.wait(delay):
                return False
            if self._connect():
                print("[CAMERA STREAM] Đã kết nối lại.")
                return True
        return False

    def release(self):
        """Dừng vĩnh viễn. Backend live kẹt sẽ tự đóng khi lệnh native trả về."""
        self._closed.set()
        self.status = "closed"
        if self.is_live_stream:
            self._stop_worker_thread()
        elif self.cap is not None:
            self.cap.release()
            self.cap = None
