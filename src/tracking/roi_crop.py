"""Đổi tọa độ hộp từ ảnh cắt về ảnh gốc trước khi ByteTrack cập nhật ID."""

from ultralytics.engine.results import Results


class RoiCrop:
    """Một callback cho mỗi phiên YOLO. Chỉ giữ ảnh trong lần gọi track đồng bộ."""

    def __init__(self, model):
        self._pending = None
        # Ultralytics đăng ký callback ByteTrack ở lần đầu gọi model.track().
        model.add_callback("on_predict_postprocess_end", self.restore)

    def track(self, model, bounds, *, source, **kwargs):
        x1, y1, x2, y2 = bounds
        self._pending = (source, bounds)
        try:
            results = model.track(source=source[y1:y2, x1:x2], **kwargs)
            if self._pending is not None:
                raise RuntimeError("YOLO chưa trả hộp về hệ tọa độ gốc")
            return results
        finally:
            self._pending = None

    def restore(self, predictor):
        if self._pending is None:
            return
        full_frame, (x1, y1, x2, y2) = self._pending
        result, = predictor.results
        if result.orig_shape != (y2 - y1, x2 - x1) or result.boxes.id is not None:
            raise RuntimeError("Kích thước ảnh cắt hoặc thứ tự callback ByteTrack không hợp lệ")
        # YOLO đã bỏ letterbox. Chỉ dịch gốc, giữ nguyên điểm tin cậy và lớp.
        boxes = result.boxes.data.clone()
        boxes[:, :4] += boxes.new_tensor([x1, y1, x1, y1])
        predictor.results[0] = Results(full_frame, path=result.path, names=result.names, boxes=boxes)
        self._pending = None
