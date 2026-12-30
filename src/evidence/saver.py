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
from uuid import uuid4
import cv2
import numpy as np


def _safe_imwrite(path: str, img: np.ndarray) -> bool:
    """Ghi ảnh an toàn hỗ trợ đường dẫn Unicode trên Windows và kiểm tra kết quả."""
    try:
        ok, buf = cv2.imencode(".jpg", img)
        if ok:
            buf.tofile(path)
            return os.path.getsize(path) == buf.nbytes and buf.nbytes > 0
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


def _remove_files(paths):
    for path in paths:
        if not path:
            continue
        try:
            os.remove(path)
        except FileNotFoundError:
            pass
        except OSError as exc:
            print(f"[CẢNH BÁO LƯU TRỮ] Không thể dọn ảnh {path}: {exc}")


def discard_evidence(bundle):
    """Chỉ gọi với bộ ảnh vừa tạo, chưa liên kết với bản ghi nào."""
    _remove_files(bundle[key] for key in ("raw_path", "crop_path", "full_path"))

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

    def save_evidence(
        self,
        frame: np.ndarray,
        box: tuple,
        track_id: int,
        camera_id: str = "cam_01",
        overlap_pct: float = 0.0,
        roi_frame: np.ndarray = None,
    ) -> dict | None:
        """Chỉ trả thành công khi mọi lớp ảnh đang bật đều đã ghi xong."""
        staged = {}
        published = []
        try:
            bundle = self._stage_images(staged, frame, box, int(track_id), camera_id, overlap_pct, roi_frame)
            for final, temp in staged.items():
                os.replace(temp, final)
                published.append(final)
            return bundle
        except (OSError, ValueError, cv2.error) as exc:
            print(f"[LỖI GHI ẢNH] Không lưu được bộ ảnh ID #{track_id}: {exc}")
            return None
        finally:
            if len(published) != len(staged):
                _remove_files([*staged.values(), *published])

    def _stage_images(self, staged, frame, box, track_id, camera_id, overlap_pct, roi_frame):
        def write(path, image):
            temp = path + ".part"
            staged[path] = temp
            if not _safe_imwrite(temp, image) or os.path.getsize(temp) == 0:
                raise OSError(f"Ghi JPEG thất bại: {path}")
            return temp

        if not any((self.save_crop, self.save_full, self.save_raw)):
            raise ValueError("Chưa bật lớp ảnh nào")
        now = datetime.datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        time_str = now.strftime("%H-%M-%S-%f") + "_" + uuid4().hex
        iso_timestamp = now.strftime("%Y-%m-%d %H:%M:%S")

        camera_clean_id = re.sub(r"[^a-zA-Z0-9_-]", "_", str(camera_id))
        full_dir = os.path.join(self.base_dir, "records", camera_clean_id, date_str)
        crop_dir = os.path.join(self.base_dir, "crops", camera_clean_id, date_str)
        raw_dir = os.path.join(self.base_dir, "raw", camera_clean_id, date_str)
        if self.save_full:
            os.makedirs(full_dir, exist_ok=True)
        if self.save_crop:
            os.makedirs(crop_dir, exist_ok=True)
        if self.save_raw:
            os.makedirs(raw_dir, exist_ok=True)

        h, w = frame.shape[:2]
        x1, y1, x2, y2 = [int(v) for v in box]
        x1_clamped, y1_clamped = max(0, x1), max(0, y1)
        x2_clamped, y2_clamped = min(w, x2), min(h, y2)

        if x1_clamped >= x2_clamped or y1_clamped >= y2_clamped:
            raise ValueError("Hộp không giao với khung hình")
        raw_hash = ""

        # 1. Lưu ảnh gốc nguyên bản (chưa vẽ bất kỳ lớp phủ nào)
        raw_path = ""
        if self.save_raw:
            raw_filename = f"raw_id{track_id}_{time_str}.jpg"
            raw_path = os.path.join(raw_dir, raw_filename)
            raw_hash = _file_sha256(write(raw_path, frame))
            if not raw_hash:
                raise OSError("Không tính được SHA-256 ảnh gốc")

        # 2. Lưu ảnh cận cảnh (Cropped Target Sign)
        crop_path = crop_hash = ""
        if self.save_crop:
            cropped_img = frame[y1_clamped:y2_clamped, x1_clamped:x2_clamped]
            crop_path = os.path.join(crop_dir, f"crop_id{track_id}_{time_str}.jpg")
            crop_hash = _file_sha256(write(crop_path, cropped_img))
            if not crop_hash:
                raise OSError("Không tính được SHA-256 ảnh cắt")

        # 3. Lưu ảnh toàn cảnh có khung đỏ + tem pháp lý
        full_path = ""
        sha256_hex = ""
        if self.save_full:
            stamped_frame = roi_frame.copy() if roi_frame is not None else frame.copy()
            font = cv2.FONT_HERSHEY_SIMPLEX
            cv2.rectangle(stamped_frame, (x1_clamped, y1_clamped), (x2_clamped, y2_clamped), (0, 0, 255), 2)
            box_label = f"CANH BAO ID:#{track_id} ({overlap_pct:.1f}%)"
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

            raw_hash_tag = f" | RawSHA:{raw_hash[:10]}" if raw_hash else ""
            stamp_text = (
                f"BANG CHUNG CCTV | Cam: {camera_id} | ID: #{track_id} | "
                f"Lan chiem: {overlap_pct:.1f}% | {iso_timestamp}{raw_hash_tag}"
            )
            (tw, th), _ = cv2.getTextSize(stamp_text, font, 0.52, 1)
            cv2.rectangle(stamped_frame, (10, h - th - 20), (20 + tw, h - 5), (0, 0, 0), -1)
            cv2.putText(stamped_frame, stamp_text, (15, h - 10), font, 0.52, (0, 255, 255), 1, cv2.LINE_AA)

            full_filename = f"violation_id{track_id}_{time_str}.jpg"
            full_path = os.path.join(full_dir, full_filename)
            sha256_hex = _file_sha256(write(full_path, stamped_frame))
            if not sha256_hex:
                raise OSError("Không tính được SHA-256 ảnh toàn cảnh")

        return {
            "full_path": full_path.replace("\\", "/"),
            "crop_path": crop_path.replace("\\", "/"),
            "raw_path": raw_path.replace("\\", "/"),
            "sha256": sha256_hex,
            "raw_sha256": raw_hash,
            "crop_sha256": crop_hash,
            "timestamp": iso_timestamp,
            "camera_id": camera_id,
            "track_id": track_id,
            "overlap_pct": overlap_pct,
        }
