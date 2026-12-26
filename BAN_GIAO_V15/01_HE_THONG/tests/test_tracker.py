"""Kiểm tra ONNX và ByteTrack bằng video kèm theo bản chạy."""
from pathlib import Path
import sys
import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tracking import ObjectTracker


def test_object_tracker():
    cap = cv2.VideoCapture(str(ROOT / "data/videos/video test.mp4"))
    try:
        assert cap.isOpened(), "Không mở được clip kiểm thử"
        ok, frame = cap.read()
        assert ok and frame is not None, "Không giải mã được khung đầu"
    finally:
        cap.release()
    tracker = ObjectTracker(model_path="models/best.onnx", conf_threshold=0.20)
    common = None
    for _ in range(3):
        tracks = tracker.track(frame.copy())
        assert tracks, "Thiếu phát hiện trên khung cố định"
        ids = {t["track_id"] for t in tracks}
        assert len(ids) == len(tracks)
        common = ids if common is None else common & ids
        for item in tracks:
            x1, y1, x2, y2 = item["box"]
            assert x1 < x2 and y1 < y2 and 0 <= item["conf"] <= 1
    assert common, "ByteTrack mất toàn bộ ID trên ảnh tĩnh"
