"""Cách ly bộ đếm ID cho từng predictor ByteTrack (mỗi ObjectTracker đọc một luồng)."""

from itertools import count

from ultralytics.trackers.byte_tracker import BYTETracker
from ultralytics.utils import IterableSimpleNamespace, YAML
from ultralytics.utils.checks import check_yaml


class SessionByteTracker(BYTETracker):
    def reset_id(self):
        # Cả __init__ và reset của BYTETracker đều gọi hàm này.
        self._ids = count(1)
        self.measured_boxes = {}

    def update(self, results, *args, **kwargs):
        """Giữ hộp YOLO trước Kalman của riêng lượt này, theo ID ByteTrack."""
        tracks = super().update(results, *args, **kwargs)
        # Với hộp xyxy, hai cột cần dùng là ID và chỉ số trong tập phát hiện gốc.
        boxes = results.xyxy
        self.measured_boxes = {
            int(row[4]): tuple(map(float, boxes[int(row[-1])])) for row in tracks
        }
        return tracks

    def init_track(self, *args, **kwargs):
        tracks = super().init_track(*args, **kwargs)
        for track in tracks:
            # activate và re_activate gọi self.next_id(). Chỉ gắn vào từng đối tượng.
            track.next_id = self._ids.__next__
        return tracks


def start_session_tracker(predictor):
    """Chạy trước callback mặc định. Với persist=True Ultralytics dùng lại tracker đã tạo."""
    if hasattr(predictor, "trackers"):
        return
    cfg = IterableSimpleNamespace(**YAML.load(check_yaml(predictor.args.tracker)))
    if cfg.tracker_type != "bytetrack":
        return
    predictor.trackers = [SessionByteTracker(args=cfg)]
    predictor.vid_path = [None] * predictor.dataset.bs
