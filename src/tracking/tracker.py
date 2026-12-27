"""
==============================================================================
ĐỒ ÁN TỐT NGHIỆP: PHÁT HIỆN BIỂN HIỆU/BIỂN QUẢNG CÁO LẤN CHIẾM VỈA HÈ QUA CCTV
Chủ đề: Object Tracking & Multi-Object Association
TASK: 21 - Module tracking/tracker.py tích hợp ByteTrack & Bộ giải pháp chống chớp tắt:
  (1) Hysteresis Thresholding (Ngưỡng trễ kép kích hoạt & duy trì bám vết).
  (2) Track Coasting / Visual Persistence (Duy trì hiển thị box khi bị che khuất ngắn, chống chớp tắt).
  (3) Spatial Static Stitching (Khóa vị trí biển tĩnh, hàn gắn lại ID cũ khi xuất hiện lại).
  (4) Spatial Adaptive Thresholding (Ngưỡng tự thích ứng không gian theo ROI).
==============================================================================
"""

import logging
import os
import cv2
import math
from functools import cached_property
from ultralytics import YOLO

if __package__ == "src.tracking":
    from ..roi.geometry import inference_crop, normalized_box, touches_any_region
else:
    from roi.geometry import inference_crop, normalized_box, touches_any_region
from .roi_crop import RoiCrop
from .session_bytetrack import start_session_tracker


class ObjectTracker:
    """
    Bộ bám vết vật thể (Multi-Object Tracker) tích hợp ByteTrack chuyên dụng cho CCTV vỉa hè:
      1. Hysteresis Thresholding: Ngưỡng kích hoạt cao (activation_conf), ngưỡng duy trì thấp (retention_conf).
      2. Visual Coasting: Duy trì bounding box trên màn hình trong K frames khi bị người/xe che khuất chớp nhoáng.
      3. Spatial Static Stitching: Hàn gắn lại ID cũ cho biển hiệu tĩnh khi xuất hiện lại sau che khuất dài.
      4. Spatial Adaptive Thresholding: Nhạy hơn trong vỉa hè (tối đa Recall), khắt khe ngoài vỉa hè (tối đa Precision).
    """
    def __init__(
        self,
        model_path: str = "models/best.pt",
        conf_threshold: float = 0.20,
        tracker_type: str = None,
        imgsz: int = 640,
        allowed_classes: list = None,
        iou: float = 0.50,
        device: str = None,
        track_low_thresh: float = 0.08,
        activation_conf: float = None,
        retention_conf: float = None,
        spatial_adaptive: bool = True,
        conf_inside_roi: float = 0.20,
        conf_outside_roi: float = 0.45,
        roi_polygons: list = None,
        enable_coasting: bool = True,
        max_coast_frames: int = 16,
        enable_stitching: bool = True,
        stitch_memory_frames: int = 180,
        enable_box_smoothing: bool = True,
        box_ema_alpha: float = 0.45,
        enable_lowlight_clahe: bool = True,
        lowlight_luma_threshold: float = 65.0,
        enable_multiscale_confirm: bool = True,
        confirm_imgsz: int = 960,
        multiscale_interval: int = 16,
        multiscale_low_conf: float = 0.42,
        base_margin: float = 15.0,
        enable_roi_crop: bool = False,
        roi_crop_padding_ratio: float = 0.08,
        enable_roi_recheck: bool = False,
    ):
        self.model_path = model_path
        self.conf_threshold = conf_threshold
        self.track_low_thresh = track_low_thresh
        self.activation_conf = activation_conf if activation_conf is not None else conf_threshold
        self.retention_conf = retention_conf if retention_conf is not None else track_low_thresh
        self.spatial_adaptive = spatial_adaptive
        self.conf_inside_roi = conf_inside_roi
        self.conf_outside_roi = conf_outside_roi
        self.base_margin = base_margin
        self.roi_crop_padding_ratio = roi_crop_padding_ratio
        self.last_roi_crop = None
        self.set_roi_polygons(roi_polygons)

        # Cơ chế chống chớp tắt & hàn gắn ID
        self.enable_coasting = enable_coasting
        self._base_coast_frames = max_coast_frames
        self.max_coast_frames = max_coast_frames
        self.enable_stitching = enable_stitching
        self._base_stitch_frames = stitch_memory_frames
        self.stitch_memory_frames = stitch_memory_frames
        self.effective_fps = None

        # Combo Zero-Retraining: EMA Box Smoothing, Conditional Low-Light CLAHE, Adaptive Multi-Scale 640->960
        self.enable_box_smoothing = enable_box_smoothing
        self.box_ema_alpha = max(0.1, min(1.0, float(box_ema_alpha)))
        self.enable_lowlight_clahe = enable_lowlight_clahe
        self.lowlight_luma_threshold = float(lowlight_luma_threshold)
        self._clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)) if enable_lowlight_clahe else None
        self.enable_multiscale_confirm = enable_multiscale_confirm
        self.confirm_imgsz = int(confirm_imgsz)
        self.multiscale_interval = max(1, int(multiscale_interval))
        self.multiscale_low_conf = float(multiscale_low_conf)
        self._recovery_interval = self.multiscale_interval
        self._last_high_res_frame = None
        self.last_lowlight_applied = False
        self.last_infer_imgsz = imgsz

        # Bộ nhớ theo dõi biển hiệu tĩnh:
        # Chỉ giữ một ID nguồn hiện hành cho mỗi biển, kể cả sau nhiều lần đổi ID.
        self._last_id = 0
        self.track_memory = {}
        # Ánh xạ ID tạm thời từ ByteTrack sang ID chuẩn hóa: byte_id -> canonical_id
        self.id_mapping = {}
        self.frame_idx = 0

        if tracker_type is None:
            custom_cfg = "configs/bytetrack_custom.yaml"
            self.tracker_type = custom_cfg if os.path.exists(custom_cfg) else "bytetrack.yaml"
        else:
            self.tracker_type = tracker_type

        self.imgsz = imgsz
        self.allowed_classes = allowed_classes
        self.iou = iou
        self.device = device
        
        if not os.path.exists(model_path) and not model_path.endswith(("yolo26n.pt", "yolov8n.pt")):
            raise FileNotFoundError(f"Không tìm thấy file trọng số mô hình: {model_path}")
            
        print(f"[OBJECT TRACKER] Nạp mô hình: {model_path} | Thuật toán: {self.tracker_type}")
        print(f"  • Hysteresis: Activation={self.activation_conf:.2f} | Retention={self.retention_conf:.2f}")
        print(f"  • Anti-Flicker: Coasting={self.enable_coasting} ({self.max_coast_frames}f) | Stitching={self.enable_stitching} ({self.stitch_memory_frames}f)")
        if self.spatial_adaptive:
            print(f"  • Spatial Adaptive: Inside={self.conf_inside_roi:.2f} | Outside={self.conf_outside_roi:.2f}")
        self.model = YOLO(model_path)
        if hasattr(self.model, "add_callback"):
            self.model.add_callback("on_predict_start", start_session_tracker)
        self.enable_roi_crop = enable_roi_crop and hasattr(self.model, "add_callback")
        self._roi_crop = RoiCrop(self.model) if self.enable_roi_crop else None
        self.enable_roi_recheck = enable_roi_recheck and not enable_roi_crop
        self.roi_recheck_calls = 0
        self.roi_recheck_failed = False
        self._recheck_model = None

    def match_roi(self, frame, items, checker, polygons):
        """Return matched IDs in original coordinates. Never invoke ByteTrack twice."""
        if not self.enable_roi_recheck:
            return set()
        height, width = frame.shape[:2]
        bounds = inference_crop(polygons, width, height, self.roi_crop_padding_ratio)
        if bounds is None:
            return set()
        left, top, right, bottom = bounds
        try:
            if self._recheck_model is None:
                self._recheck_model = YOLO(self.model_path, task="detect")
            crop = self.preprocess_lowlight(frame)[top:bottom, left:right]
            self.roi_recheck_calls += 1
            result, = self._recheck_model.predict(
                source=crop, imgsz=640, conf=self.retention_conf, iou=self.iou,
                device=self.device or "cpu", verbose=False,
            )
            detections = result.boxes.data.cpu().tolist()
        except Exception:
            # Disable this optional pass once per stream. Primary inference stays live.
            logging.getLogger(__name__).exception("Tắt xác minh ROI cho phiên này do lỗi suy luận phụ")
            self._recheck_model = None
            self.enable_roi_recheck = False
            self.roi_recheck_failed = True
            return set()

        choices = []
        for j, (x1, y1, x2, y2, score, cls) in enumerate(detections):
            if not all(map(math.isfinite, (x1, y1, x2, y2, score, cls))) or score < 0.40:
                continue
            box = x1 + left, y1 + top, x2 + left, y2 + top
            if not checker.check_multi(tuple(map(int, box)), polygons)["is_violation"]:
                continue
            for item in items:
                tid = item["track_id"]
                if tid <= 0 or item.get("is_coasted") or cls != item["class_id"]:
                    continue
                iou = self.calc_iou(item["box"], box)
                if iou >= 0.50:
                    choices.append((iou, score, tid, j))
        # Include strong neighbours in matching so their detections cannot vote twice.
        matched, used = set(), set()
        for _, _, tid, j in sorted(choices, reverse=True):
            if tid not in matched and j not in used:
                matched.add(tid)
                used.add(j)
        return matched

    @cached_property
    def class_names(self):
        # Đợi track() tạo predictor. Đọc names sớm khiến Ultralytics mở thêm phiên ONNX tạm.
        return self.model.names

    def set_roi_polygons(self, polygons: list):
        """Cập nhật danh sách đa giác ROI vỉa hè phục vụ Spatial Adaptive Thresholding."""
        self.roi_polygons = polygons if polygons is not None else []

    def adapt_to_effective_fps(self, effective_fps: float, reference_hz: float = 8.0):
        """Quy đổi số frame coasting và stitching theo tần suất suy luận thực tế (chống giãn thời gian ở skip lớn)."""
        if effective_fps and effective_fps > 0 and reference_hz > 0:
            self.effective_fps = float(effective_fps)
            scale = self.effective_fps / float(reference_hz)
            # Giới hạn quét phục hồi cho cả camera theo nhịp AI (16 lượt ở 8 Hz = 4 lượt ở 2 Hz).
            self._recovery_interval = max(1, round(self.multiscale_interval * scale))
            self.max_coast_frames = min(self._base_coast_frames, max(1, round(self._base_coast_frames * scale)))
            self.stitch_memory_frames = (max(1, round(self._base_stitch_frames * scale))
                                         if self._base_stitch_frames else 0)

    @staticmethod
    def is_box_in_roi(box: tuple, polygons: list, margin: float = 15.0) -> bool:
        """Tiếp xúc đáy dùng để chọn ngưỡng. Checker còn xét diện tích giao."""
        return touches_any_region(box, polygons, margin)

    @staticmethod
    def calc_iou(b1: tuple, b2: tuple) -> float:
        """Tính chỉ số Intersection over Union (IoU) giữa 2 bounding box."""
        x1 = max(b1[0], b2[0])
        y1 = max(b1[1], b2[1])
        x2 = min(b1[2], b2[2])
        y2 = min(b1[3], b2[3])
        inter = max(0, x2 - x1) * max(0, y2 - y1)
        a1 = (b1[2] - b1[0]) * (b1[3] - b1[1])
        a2 = (b2[2] - b2[0]) * (b2[3] - b2[1])
        union = a1 + a2 - inter
        return (inter / union) if union > 0 else 0.0

    @staticmethod
    def calc_ios(b1: tuple, b2: tuple) -> float:
        """Tính tỷ lệ phần trăm diện tích hộp nhỏ hơn bị bao phủ bởi hộp lớn hơn (Intersection over Smaller)."""
        x1 = max(b1[0], b2[0])
        y1 = max(b1[1], b2[1])
        x2 = min(b1[2], b2[2])
        y2 = min(b1[3], b2[3])
        inter = max(0, x2 - x1) * max(0, y2 - y1)
        a1 = (b1[2] - b1[0]) * (b1[3] - b1[1])
        a2 = (b2[2] - b2[0]) * (b2[3] - b2[1])
        min_area = min(a1, a2)
        return (inter / min_area) if min_area > 0 else 0.0

    def preprocess_lowlight(self, frame):
        """
        Tự động cân bằng tương phản CLAHE trên kênh L (không gian LAB) CHỈ KHI
        độ sáng trung bình khung hình thấp hơn ngưỡng (chiều muộn / ban đêm / bóng râm).
        Ban ngày bỏ qua hoàn toàn (0 ms chi phí, giữ nguyên bản ảnh gốc).
        """
        self.last_lowlight_applied = False
        if not self.enable_lowlight_clahe or self._clahe is None or frame is None or frame.size == 0:
            return frame
        small = frame[::4, ::4]
        gray_small = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        if float(gray_small.mean()) >= self.lowlight_luma_threshold:
            return frame
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l_ch, a_ch, b_ch = cv2.split(lab)
        l_eq = self._clahe.apply(l_ch)
        self.last_lowlight_applied = True
        return cv2.cvtColor(cv2.merge((l_eq, a_ch, b_ch)), cv2.COLOR_LAB2BGR)

    def _select_infer_imgsz(self, base_imgsz: int) -> int:
        """
        Chọn độ phân giải suy luận thích ứng: giữ 640px mặc định để đảm bảo tốc độ biên,
        và định kỳ nâng lên confirm_imgsz (960px) khi có biển nghi vấn độ tin cậy thấp
        trong ROI hoặc đến chu kỳ quét vét biển nhỏ hậu cảnh.
        """
        if not self.enable_multiscale_confirm or base_imgsz >= self.confirm_imgsz:
            return base_imgsz
        has_low_conf_roi = any(
            rec["miss"] == 0 and rec["in_roi"] and rec["conf"] < self.multiscale_low_conf
            for rec in self.track_memory.values()
        )
        if has_low_conf_roi and (self.frame_idx % self.multiscale_interval == 0):
            return self.confirm_imgsz
        if self.frame_idx % (self.multiscale_interval * 2) == 0:
            return self.confirm_imgsz
        # Khi mất một mẫu trong vùng cắt thiếu sáng, dùng lượt suy luận kế tiếp để tìm lại.
        # Chỉ dùng điểm cũ để chọn kích thước ảnh. ByteTrack vẫn cần phát hiện mới để cập nhật.
        if (self.last_roi_crop is not None and self.last_lowlight_applied
                and (self._last_high_res_frame is None
                     or self.frame_idx - self._last_high_res_frame >= self._recovery_interval)
                and any(rec["miss"] == 1 and rec["hits"] >= 2 and rec["in_roi"]
                        and rec["conf"] >= self.activation_conf for rec in self.track_memory.values())):
            return self.confirm_imgsz
        return base_imgsz

    def _candidate(self, raw_id, box, score, cls_id, polygons, activation):
        """Chỉ một ID đã chấp nhận, cùng lớp và còn khớp vị trí mới được hạ ngưỡng."""
        matched = self.id_mapping.get(raw_id)
        rec = self.track_memory.get(matched)
        if rec is not None:
            min_iou = 0.35 if rec["miss"] else 0.15
            iou = self.calc_iou(box, rec["box"])
            if (rec["class_id"] != cls_id or rec["miss"] > self.stitch_memory_frames
                    or iou < min_iou):
                matched = rec = None
            elif iou < 0.50 and self.enable_stitching and any(
                other["class_id"] == cls_id and other["hits"] >= 2 and not other["miss"]
                and self.calc_iou(box, other["box"]) >= max(0.50, iou + 0.10)
                for other in self.track_memory.values()
            ):
                # Hai ID nguồn có thể đổi chỗ ở hai biển sát nhau.
                matched = rec = None

        # Dùng đúng hộp sẽ chuyển cho checker khi xét chân biển sát mép ROI.
        smooth = tuple(map(float, box))
        if rec and self.enable_box_smoothing and not rec["miss"]:
            prev = rec["smooth_box"]
            dx = (box[0] + box[2] - prev[0] - prev[2]) / 2
            dy = (box[1] + box[3] - prev[1] - prev[3]) / 2
            if math.hypot(dx, dy) <= 20:
                a = self.box_ema_alpha
                smooth = tuple(a * v + (1 - a) * p for v, p in zip(box, prev))
                box = tuple(round(v) for v in smooth)

        in_roi = self.is_box_in_roi(box, polygons, self.base_margin)
        required = self.retention_conf if rec else activation
        if self.spatial_adaptive and polygons:
            if not in_roi:
                required = max(required, self.conf_outside_roi)
            elif not rec:
                required = max(required, self.conf_inside_roi)
        if score < required:
            return None
        return dict(raw_id=raw_id, matched=matched, box=box, smooth_box=smooth,
                    conf=score, class_id=cls_id, in_roi=in_roi)

    def _assign_ids(self, detections, suppressed):
        """Giữ ID đang thấy trước, sau đó nối một-một theo IoU giữa các biển cùng lớp."""
        single_hit_iou = 0.80
        claimed = {d["matched"] for d in detections if d["matched"] is not None}
        pending = [d for d in detections if d["raw_id"] > 0 and d["matched"] is None]
        if self.enable_stitching and self.stitch_memory_frames:
            choices = {}
            for d in pending:
                scores = []
                for oid, rec in self.track_memory.items():
                    if (oid in claimed or rec["class_id"] != d["class_id"]
                            or rec["miss"] > self.stitch_memory_frames):
                        continue
                    iou = self.calc_iou(d["box"], rec["box"])
                    if rec["hits"] < 2:
                        # ID mới thấy một lần chỉ được nối khi chính nó vẫn xuất hiện
                        # ở lượt kế tiếp nhưng thua hộp gần trùng do đảo điểm tin cậy.
                        # Hộp thắng phải khớp chặt cả vị trí cũ và hộp vừa bị loại.
                        if (rec["miss"] or oid not in suppressed or iou < single_hit_iou
                                or self.calc_iou(d["box"], suppressed[oid]) < single_hit_iou):
                            continue
                    if iou > 0:
                        scores.append((iou, oid))
                scores.sort(reverse=True)
                # Hai ứng viên gần như ngang nhau: mở vết mới, tránh kế thừa thời gian sai.
                if not scores or scores[0][0] < 0.35:
                    continue
                if len(scores) > 1 and scores[0][0] - scores[1][0] < 0.10:
                    continue
                iou, oid = scores[0]
                choices.setdefault(oid, []).append((iou, d))
            for oid, matches in choices.items():
                matches.sort(key=lambda pair: pair[0], reverse=True)
                if len(matches) == 1 or matches[0][0] - matches[1][0] >= 0.10:
                    matches[0][1]["matched"] = oid
            if self.effective_fps and 1.5 <= self.effective_fps <= 3:
                self._link_motion(detections)

        # Không tái sử dụng ID chuẩn đã cấp khi ByteTrack trả lại ID cũ ở nơi khác.
        for d in sorted(pending, key=lambda d: d["raw_id"]):
            if d["matched"] is None:
                self._last_id = max(self._last_id + 1, d["raw_id"])
                d["matched"] = self._last_id

    def _link_motion(self, detections):
        """Nhịp thưa, trượt đúng một lượt. Chỉ nối khi cả hai phía đều duy nhất."""
        claimed = {d["matched"] for d in detections}
        options = {}
        for oid, rec in self.track_memory.items():
            step = rec.get("motion_step")
            if oid in claimed or rec["miss"] != 1 or step is None:
                continue
            dx, dy = step
            a, b, c, e = rec["measured_box"]
            prediction = (a + 2*dx, b + 2*dy, c + 2*dx, e + 2*dy)
            candidates = []
            for d in detections:
                if d["class_id"] != rec["class_id"]:
                    continue
                box = d["measured_box"]
                if self.calc_iou(prediction, box) >= .40:
                    candidates.append(d)
            if len(candidates) == 1:
                d = candidates[0]
                if d["matched"] is None and d["raw_id"] > 0:
                    options.setdefault(d["raw_id"], []).append((oid, d))

        for matches in options.values():
            if len(matches) != 1:
                continue
            oid, d = matches[0]
            rec = self.track_memory[oid]
            x, y, u, v = d["measured_box"]
            a, b, c, e = rec["measured_box"]
            dx, dy = rec["motion_step"]
            rx, ry = (x + u - a - c)/2, (y + v - b - e)/2
            # Vận tốc, hướng và kích thước phải phù hợp. Không phá quyết định
            # từ chối một cặp IoU mơ hồ ở bước ghép tĩnh.
            length = math.hypot(rx, ry)
            speed = math.hypot(dx, dy)
            if (not speed <= length <= 3.5*speed or rx*dx + ry*dy < .90*length*speed
                    or not .7 <= (u-x)/(c-a) <= 1.4 or not .7 <= (v-y)/(e-b) <= 1.4):
                continue
            if any(r["class_id"] == d["class_id"] and self.calc_iou(d["box"], r["box"]) >= .35
                   for r in self.track_memory.values()):
                continue
            d["matched"] = oid
            d["motion_linked"] = True

    @staticmethod
    def _motion_step(prev, det):
        """Ước lượng từ hai hộp thật trước EMA. Không khởi tạo từ một vết tĩnh lâu."""
        if not prev or (prev["hits"] > 1 and not prev.get("motion_step")):
            return None
        if prev["miss"] and not det.get("motion_linked"):
            return None
        x, y, u, v = det["measured_box"]
        a, b, c, e = prev["measured_box"]
        if u <= x or v <= y or c <= a or e <= b:
            return None
        dt = 2 * (1 + prev["miss"])
        dx, dy = (x + u - a - c)/dt, (y + v - b - e)/dt
        diagonal = math.hypot(u-x, v-y)
        if max(8, .12*diagonal) <= math.hypot(dx, dy) <= .55*diagonal:
            return dx, dy
        return None

    def _track_view(self, **kwargs):
        if self.last_roi_crop is not None:
            return self._roi_crop.track(self.model, self.last_roi_crop, **kwargs)
        return self.model.track(**kwargs)

    def track(self, frame, conf: float = None, imgsz: int = None, roi_polygons: list = None) -> list:
        """
        Thực hiện phát hiện và bám vết đối tượng kết hợp đầy đủ:
          - Hysteresis Thresholding
          - Spatial Adaptive Thresholding
          - Spatial Static Stitching (Hàn gắn ID)
          - Visual Coasting (Duy trì box chống chớp tắt)
          - Conditional Low-Light CLAHE, Multi-Scale 640->960 & Temporal EMA Box Smoothing
        """
        self.frame_idx += 1
        target_conf = conf if conf is not None else self.activation_conf
        base_imgsz = imgsz if imgsz is not None else self.imgsz
        effective_polygons = roi_polygons if roi_polygons is not None else self.roi_polygons
        infer_frame = self.preprocess_lowlight(frame)
        self.last_roi_crop = None
        if self.enable_roi_crop:
            height, width = infer_frame.shape[:2]
            self.last_roi_crop = inference_crop(effective_polygons, width, height, self.roi_crop_padding_ratio)
        target_imgsz = self._select_infer_imgsz(base_imgsz)
        self.last_infer_imgsz = target_imgsz
        if target_imgsz > base_imgsz:
            self._last_high_res_frame = self.frame_idx

        # Hạ infer_conf xuống mức thấp nhất để ByteTrack nhận đủ box vòng 2
        lowest_thresh = min(target_conf, self.retention_conf)

        track_kwargs = {
            "source": infer_frame,
            "persist": True,
            "tracker": self.tracker_type,
            "conf": lowest_thresh,
            "imgsz": target_imgsz,
            "iou": self.iou,
            "verbose": False
        }
        if self.device:
            track_kwargs["device"] = self.device
        if self.allowed_classes is not None and all(isinstance(c, int) for c in self.allowed_classes):
            track_kwargs["classes"] = self.allowed_classes

        try:
            results = self._track_view(**track_kwargs)
        except Exception:
            if target_imgsz != base_imgsz:
                # Fallback an toàn nếu trọng số ONNX xuất fixed-shape không hỗ trợ đổi imgsz động
                self.enable_multiscale_confirm = False
                track_kwargs["imgsz"] = base_imgsz
                self.last_infer_imgsz = base_imgsz
                results = self._track_view(**track_kwargs)
            else:
                raise

        current_active_ids = set()
        current_frame_detections = []

        if len(results) > 0 and results[0].boxes is not None:
            boxes = results[0].boxes
            sessions = getattr(getattr(self.model, "predictor", None), "trackers", None)
            measured = getattr(sessions[0], "measured_boxes", {}) if sessions else {}
            for box in boxes:
                cls_id = int(box.cls[0].cpu().numpy())
                cls_name = self.class_names.get(cls_id, f"class_{cls_id}")
                if self.allowed_classes is not None:
                    if cls_id not in self.allowed_classes and cls_name not in self.allowed_classes:
                        continue

                coords = normalized_box(box.xyxy[0].cpu().numpy())
                conf_val = float(box.conf[0].cpu().numpy())
                if coords is None or not math.isfinite(conf_val):
                    continue
                box_tuple = tuple(map(int, coords))
                if box_tuple[0] == box_tuple[2] or box_tuple[1] == box_tuple[3]:
                    continue
                raw_tid = int(box.id[0].cpu().numpy()) if box.id is not None else -1
                det = self._candidate(raw_tid, box_tuple, conf_val, cls_id, effective_polygons, target_conf)
                if det is not None:
                    det["class_name"] = cls_name
                    # Tọa độ trước EMA, ưu tiên số đo trước cả Kalman nếu có.
                    det["measured_box"] = measured.get(raw_tid, box_tuple)
                    current_frame_detections.append(det)
        # Các hộp khác lớp không loại nhau. Một ID nguồn chỉ xuất hiện một lần.
        current_frame_detections.sort(key=lambda d: (-d["conf"], d["raw_id"]))
        unique_detections = []
        suppressed = {}
        seen_raw = set()
        for det in current_frame_detections:
            if det["raw_id"] > 0 and det["raw_id"] in seen_raw:
                continue
            if any(det["class_id"] == kept["class_id"] and (
                    self.calc_iou(det["box"], kept["box"]) >= 0.50
                    or self.calc_ios(det["box"], kept["box"]) >= 0.75)
                    for kept in unique_detections):
                if det["matched"] is not None:
                    suppressed[det["matched"]] = det["box"]
                continue
            unique_detections.append(det)
            seen_raw.add(det["raw_id"])

        self._assign_ids(unique_detections, suppressed)
        final_tracked = []
        for det in unique_detections:
            canonical_id = det.pop("matched") or -1
            raw_id = det.pop("raw_id")
            smooth_box = det.pop("smooth_box")
            if canonical_id > 0:
                current_active_ids.add(canonical_id)
                prev = self.track_memory.get(canonical_id, {})
                old_raw = prev.get("raw_id")
                if self.id_mapping.get(old_raw) == canonical_id:
                    del self.id_mapping[old_raw]
                self.id_mapping[raw_id] = canonical_id
                self.track_memory[canonical_id] = dict(
                    det, raw_id=raw_id, smooth_box=smooth_box, hits=prev.get("hits", 0) + 1,
                    miss=0, last_seen=self.frame_idx, motion_step=self._motion_step(prev, det),
                )
            final_tracked.append(dict(det, track_id=canonical_id, conf=round(det["conf"], 4),
                                      is_coasted=False))

        # 4. Coasting chỉ giữ vết nội bộ khi mất quan sát, không hiển thị như số đo.
        for old_id, rec in self.track_memory.items():
            if old_id not in current_active_ids and old_id > 0:
                rec["miss"] += 1
                rec["conf"] = round(rec["conf"] * 0.94, 4)
                if (
                    self.enable_coasting
                    and rec["hits"] >= 2
                    and rec["miss"] <= min(self.max_coast_frames, self.stitch_memory_frames)
                    and rec["conf"] >= self.retention_conf
                ):
                    # Tránh vẽ box coast đè lên một đối tượng active đang hiện diện tại vị trí đó
                    is_occupied = any(
                        self.calc_iou(rec["box"], d["box"]) >= 0.40 or self.calc_ios(rec["box"], d["box"]) >= 0.65
                        for d in final_tracked
                    )
                    if not is_occupied:
                        final_tracked.append({
                            "track_id": old_id,
                            "box": rec["box"],
                            "conf": rec["conf"],
                            "class_id": rec["class_id"],
                            "class_name": rec["class_name"],
                            "in_roi": rec["in_roi"],
                            "is_coasted": True
                        })

        # 5. Dọn rác bộ nhớ 24/7 (Garbage Collection tránh rò rỉ RAM & suy giảm FPS theo thời gian)
        expired_ids = {
            oid for oid, rec in self.track_memory.items()
            if rec["miss"] > self.stitch_memory_frames
        }
        for oid in expired_ids:
            raw_id = self.track_memory.pop(oid)["raw_id"]
            if self.id_mapping.get(raw_id) == oid:
                del self.id_mapping[raw_id]

        return final_tracked

    def reset(self):
        """Reset toàn bộ bộ nhớ trạng thái tracker."""
        self.track_memory.clear()
        self.id_mapping.clear()
        self.last_roi_crop = None
        self._last_high_res_frame = None
        self.frame_idx = 0
        self._last_id = 0
        predictor = getattr(self.model, "predictor", None)
        for tracker in getattr(predictor, "trackers", None) or ():
            tracker.reset()
