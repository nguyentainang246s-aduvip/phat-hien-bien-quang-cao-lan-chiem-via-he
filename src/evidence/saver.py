"""
==============================================================================
ĐỒ ÁN TỐT NGHIỆP: PHÁT HIỆN BIỂN HIỆU/BIỂN QUẢNG CÁO LẤN CHIẾM VỈA HÈ QUA CCTV
Chủ đề: Evidence Management & Cryptographic Integrity (SHA-256)
==============================================================================
"""

import datetime
import hashlib
import os
import re
import cv2
import numpy as np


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
    Lưu 3 cấp độ bằng chứng kèm mã băm toàn vẹn SHA-256 phục vụ đối chiếu xử lý:
      1. Ảnh Toàn Cảnh Đóng Dấu (Full Stamped Frame): Kèm thời gian, camera, ROI, RawSHA.
      2. Ảnh Cận Cảnh (Cropped Image): Phóng to riêng tấm biển hiệu.
      3. Ảnh Gốc Nguyên Bản (Raw Original Frame): Chưa vẽ đè để đối chứng nguyên bản.
    """

    def __init__(
        self,
        base_dir: str = "artifacts/evidence",
        save_crop: bool = True,
        save_full: bool = True,
        save_raw: bool = True,
    ):
        self.base_dir = base_dir
        self.save_crop = save_crop
        self.save_full = save_full
        self.save_raw = save_raw
        os.makedirs(self.base_dir, exist_ok=True)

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
        clean_frame = frame.copy()

        # 1. Lưu ảnh gốc nguyên bản (chưa vẽ bất kỳ lớp phủ nào)
        raw_path = ""
        if self.save_raw:
            raw_filename = f"raw_id{track_id}_{time_str}.jpg"
            raw_candidate = os.path.join(raw_dir, raw_filename)
            if _safe_imwrite(raw_candidate, clean_frame):
                raw_path = raw_candidate

        # 2. Lưu ảnh cận cảnh (Cropped Target Sign)
        crop_path = ""
        if self.save_crop:
            cropped_img = clean_frame[y1_clamped:y2_clamped, x1_clamped:x2_clamped].copy()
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
        }
