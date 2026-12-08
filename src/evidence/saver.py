"""
==============================================================================
ĐỒ ÁN TỐT NGHIỆP: PHÁT HIỆN BIỂN HIỆU/BIỂN QUẢNG CÁO LẤN CHIẾM VỈA HÈ QUA CCTV
Chủ đề: Evidence Management, Privacy Protection & Cryptographic Integrity
TASK: 23 - Xây dựng Module src/evidence/saver.py
==============================================================================
"""

import datetime
import hashlib
import logging
import os
import re
import cv2
import numpy as np

logger = logging.getLogger(__name__)


def _safe_imwrite(path: str, img: np.ndarray) -> bool:
    """Ghi ảnh an toàn hỗ trợ đường dẫn Unicode trên Windows và kiểm tra kết quả."""
    try:
        ok, buf = cv2.imencode(".jpg", img)
        if ok:
            buf.tofile(path)
            return True
    except Exception as e:
        print(f"[LỖI GHI ẢNH] Không thể lưu {path}: {e}")
    return False


def _file_sha256(path: str) -> str:
    """Tính mã băm SHA-256 từ tệp ảnh đã ghi trên đĩa."""
    if not path or not os.path.isfile(path):
        return ""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


class EvidenceSaver:
    """
    Quản lý lưu trữ bằng chứng hình ảnh khi phát hiện vi phạm lấn chiếm vỉa hè.
    Lưu 3 cấp độ bằng chứng kèm mã băm toàn vẹn SHA-256 phục vụ phạt nguội:
      1. Ảnh Toàn Cảnh Đóng Dấu (Full Stamped Frame): Kèm thời gian, camera, ROI, SHA-256.
      2. Ảnh Cận Cảnh (Cropped Image): Phóng to riêng tấm biển hiệu.
      3. Ảnh Gốc Nguyên Bản (Raw Original Frame): Chưa vẽ đè để đối chứng pháp lý khi khiếu nại.
    Hỗ trợ bảo vệ quyền riêng tư bằng mô hình YuNet ONNX (cv2.FaceDetectorYN) siêu nhẹ trên CPU.
    """

    DEFAULT_YUNET_REL = os.path.join("models", "face_detection_yunet_2023mar.onnx")

    def __init__(
        self,
        base_dir: str = "artifacts/evidence",
        blur_faces: bool = False,
        save_crop: bool = True,
        save_full: bool = True,
        save_raw: bool = True,
        face_model_path: str = None,
    ):
        self.base_dir = base_dir
        self.blur_faces = blur_faces
        self.save_crop = save_crop
        self.save_full = save_full
        self.save_raw = save_raw
        self._face_detector = None
        self._face_cascade = None

        if self.blur_faces:
            self._init_face_detector(face_model_path)

        os.makedirs(self.base_dir, exist_ok=True)

    def _init_face_detector(self, face_model_path: str = None):
        """Khởi tạo bộ phát hiện khuôn mặt ưu tiên YuNet ONNX (OpenCV Zoo), fallback sang Haar Cascade."""
        repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        candidates = []
        if face_model_path:
            candidates.append(face_model_path)
        candidates.append(self.DEFAULT_YUNET_REL)
        candidates.append(os.path.join(repo_root, self.DEFAULT_YUNET_REL))

        if hasattr(cv2, "FaceDetectorYN"):
            for cand in candidates:
                if cand and os.path.isfile(cand):
                    try:
                        self._face_detector = cv2.FaceDetectorYN.create(
                            cand, "", (320, 320), 0.55, 0.3, 5000
                        )
                        return
                    except Exception as e:
                        logger.warning("[EVIDENCE] Không thể nạp YuNet ONNX tại %s: %s", cand, e)

        try:
            cascade_dir = getattr(cv2.data, "haarcascades", "")
            cascade_path = os.path.join(cascade_dir, "haarcascade_frontalface_default.xml")
            if os.path.isfile(cascade_path):
                self._face_cascade = cv2.CascadeClassifier(cascade_path)
            else:
                logger.warning(
                    "[EVIDENCE] Không tìm thấy model YuNet ONNX (%s) hoặc Haar XML (%s). Tính năng face blur bị tắt.",
                    self.DEFAULT_YUNET_REL,
                    cascade_path,
                )
        except Exception as e:
            logger.warning("[EVIDENCE] Lỗi khởi tạo bộ làm mờ mặt: %s", e)

    def _detect_faces(self, frame: np.ndarray) -> list:
        """Phát hiện danh sách hộp khuôn mặt [(x, y, w, h), ...] trên ảnh BGR."""
        h, w = frame.shape[:2]
        if h <= 0 or w <= 0:
            return []

        if self._face_detector is not None:
            max_side = 640
            scale = 1.0
            inp = frame
            if max(w, h) > max_side:
                scale = max_side / float(max(w, h))
                sw, sh = max(32, int(round(w * scale))), max(32, int(round(h * scale)))
                inp = cv2.resize(frame, (sw, sh), interpolation=cv2.INTER_LINEAR)
            else:
                sw, sh = w, h

            self._face_detector.setInputSize((sw, sh))
            _, faces = self._face_detector.detect(inp)
            boxes = []
            if faces is not None:
                inv = 1.0 / scale
                for row in faces:
                    fx = max(0, int(round(row[0] * inv)))
                    fy = max(0, int(round(row[1] * inv)))
                    fw = max(1, int(round(row[2] * inv)))
                    fh = max(1, int(round(row[3] * inv)))
                    boxes.append((fx, fy, min(w - fx, fw), min(h - fy, fh)))
            return boxes

        if self._face_cascade is not None:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            dets = self._face_cascade.detectMultiScale(
                gray, scaleFactor=1.2, minNeighbors=4, minSize=(30, 30)
            )
            return [(int(x), int(y), int(fw), int(fh)) for (x, y, fw, fh) in dets]

        return []

    def save_evidence(
        self,
        frame: np.ndarray,
        box: tuple,
        track_id: int,
        camera_id: str = "cam_01",
        overlap_pct: float = 0.0,
        roi_frame: np.ndarray = None,
    ) -> dict:
        """Lưu bộ ảnh bằng chứng (toàn cảnh + cận cảnh + nguyên bản) kèm mã băm SHA-256."""
        now = datetime.datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        time_str = now.strftime("%H-%M-%S-%f")
        iso_timestamp = now.strftime("%Y-%m-%d %H:%M:%S")

        camera_clean_id = re.sub(r"[^a-zA-Z0-9_-]", "_", str(camera_id))
        full_dir = os.path.join(self.base_dir, "records", camera_clean_id, date_str)
        crop_dir = os.path.join(self.base_dir, "crops", camera_clean_id, date_str)
        raw_dir = os.path.join(self.base_dir, "raw", camera_clean_id, date_str)
        os.makedirs(full_dir, exist_ok=True)
        if self.save_crop:
            os.makedirs(crop_dir, exist_ok=True)
        if self.save_raw:
            os.makedirs(raw_dir, exist_ok=True)

        h, w = frame.shape[:2]
        x1, y1, x2, y2 = [int(v) for v in box]
        x1_clamped, y1_clamped = max(0, x1), max(0, y1)
        x2_clamped, y2_clamped = min(w, x2), min(h, y2)

        stamped_frame = roi_frame.copy() if roi_frame is not None else frame.copy()
        clean_blurred_frame = frame.copy()
        privacy_blurred = False

        if self.blur_faces and (self._face_detector is not None or self._face_cascade is not None):
            try:
                faces = self._detect_faces(frame)
                for (fx, fy, fw_box, fh_box) in faces:
                    is_inside_sign = (
                        fx >= x1_clamped
                        and fx + fw_box <= x2_clamped
                        and fy >= y1_clamped
                        and fy + fh_box <= y2_clamped
                    )
                    if not is_inside_sign and fw_box > 0 and fh_box > 0:
                        k_w = max(15, (fw_box // 2) * 2 + 1)
                        k_h = max(15, (fh_box // 2) * 2 + 1)
                        f_roi = stamped_frame[fy : fy + fh_box, fx : fx + fw_box]
                        if f_roi.size > 0:
                            stamped_frame[fy : fy + fh_box, fx : fx + fw_box] = cv2.GaussianBlur(
                                f_roi, (k_w, k_h), 20
                            )
                        c_roi = clean_blurred_frame[fy : fy + fh_box, fx : fx + fw_box]
                        if c_roi.size > 0:
                            clean_blurred_frame[fy : fy + fh_box, fx : fx + fw_box] = cv2.GaussianBlur(
                                c_roi, (k_w, k_h), 20
                            )
                        privacy_blurred = True
            except Exception as e:
                logger.warning("[EVIDENCE] Lỗi khi làm mờ khuôn mặt: %s", e)

        # 1. Lưu ảnh gốc đã che mặt (chưa vẽ bất kỳ lớp phủ nào) để đối chứng nguyên bản
        raw_path = ""
        if self.save_raw:
            raw_filename = f"raw_id{track_id}_{time_str}.jpg"
            raw_candidate = os.path.join(raw_dir, raw_filename)
            if _safe_imwrite(raw_candidate, clean_blurred_frame):
                raw_path = raw_candidate

        # 2. Lưu ảnh cận cảnh (Cropped Target Sign)
        crop_path = ""
        if self.save_crop:
            cropped_img = clean_blurred_frame[y1_clamped:y2_clamped, x1_clamped:x2_clamped].copy()
            crop_filename = f"crop_id{track_id}_{time_str}.jpg"
            crop_candidate = os.path.join(crop_dir, crop_filename)
            if cropped_img.size > 0 and _safe_imwrite(crop_candidate, cropped_img):
                crop_path = crop_candidate

        # 3. Lưu ảnh toàn cảnh có khung đỏ + tem pháp lý
        full_path = ""
        sha256_hex = ""
        if self.save_full:
            font = cv2.FONT_HERSHEY_SIMPLEX
            cv2.rectangle(stamped_frame, (x1_clamped, y1_clamped), (x2_clamped, y2_clamped), (0, 0, 255), 2)
            box_label = f"VI PHAM ID:#{track_id} ({overlap_pct:.1f}%)"
            (bw, bh), _ = cv2.getTextSize(box_label, font, 0.55, 2)
            lbl_top = max(0, y1_clamped - bh - 8)
            cv2.rectangle(stamped_frame, (x1_clamped, lbl_top), (x1_clamped + bw + 10, y1_clamped), (0, 0, 255), -1)
            cv2.putText(
                stamped_frame,
                box_label,
                (x1_clamped + 5, max(15, y1_clamped - 4)),
                font,
                0.55,
                (255, 255, 255),
                2,
                cv2.LINE_AA,
            )

            raw_hash_tag = f" | RawSHA:{_file_sha256(raw_path)[:10]}" if raw_path else ""
            stamp_text = (
                f"BANG CHUNG CCTV | Cam: {camera_id} | ID: #{track_id} | "
                f"Lan chiem: {overlap_pct:.1f}% | {iso_timestamp}{raw_hash_tag}"
            )
            (tw, th), _ = cv2.getTextSize(stamp_text, font, 0.52, 1)
            cv2.rectangle(stamped_frame, (10, h - th - 20), (20 + tw, h - 5), (0, 0, 0), -1)
            cv2.putText(stamped_frame, stamp_text, (15, h - 10), font, 0.52, (0, 255, 255), 1, cv2.LINE_AA)

            full_filename = f"violation_id{track_id}_{time_str}.jpg"
            full_path = os.path.join(full_dir, full_filename)
            if not _safe_imwrite(full_path, stamped_frame):
                print(f"[CẢNH BÁO] Không thể lưu ảnh bằng chứng toàn cảnh: {full_path}")
                return None
            sha256_hex = _file_sha256(full_path)

        return {
            "full_path": full_path.replace("\\", "/"),
            "crop_path": crop_path.replace("\\", "/"),
            "raw_path": raw_path.replace("\\", "/"),
            "sha256": sha256_hex,
            "timestamp": iso_timestamp,
            "camera_id": camera_id,
            "track_id": track_id,
            "overlap_pct": overlap_pct,
            "privacy_blurred": privacy_blurred,
        }
