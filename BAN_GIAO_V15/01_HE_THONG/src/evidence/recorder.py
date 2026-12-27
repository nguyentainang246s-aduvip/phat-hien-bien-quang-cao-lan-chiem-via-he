"""Ghi hồ sơ cho CLI và Web. Chỉ tính lần ghi mới sau khi SQLite xác nhận."""

import cv2
import numpy as np

if __package__ == "src.evidence":
    from ..incident import same_sign_box
else:
    from incident import same_sign_box

from .saver import discard_evidence


class ReferenceViews:
    """Một ảnh nhỏ cho mỗi vết đang chờ xác nhận, tối đa 16 × 160 × 160 × 3 byte."""

    def __init__(self):
        self.best = {}
        self.ready = {}

    def observe(self, items, frame, now):
        self.ready.clear()
        h, w = frame.shape[:2]
        current = {}
        for item in items:
            tid = item["track_id"]
            alert = item.get("is_new_alert")
            if (tid <= 0 or item.get("is_coasted") or item.get("is_moving")
                    or not item["spatial_res"].get("is_violation")
                    or not (alert or item["temporal_status"] == "SUSPECTED")):
                continue
            box = tuple(map(int, item["box"]))
            x, y, u, v = box
            if not (0 <= x < u <= w and 0 <= y < v <= h):
                continue
            old = self.best.get(tid)
            if old and (not 0 < now - old[0] <= 4 or not same_sign_box(box, old[1])):
                old = None
            if (alert and not old) or (not alert and len(current) >= 16):
                continue
            image = frame[y:v, x:u]
            scale = 160 / max(image.shape[:2])
            if scale < 1:
                size = (max(1, round((u-x)*scale)), max(1, round((v-y)*scale)))
                image = cv2.resize(image, size, interpolation=cv2.INTER_AREA)
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            sharpness = cv2.Laplacian(gray, cv2.CV_32F).var()
            # Chỉ xếp ảnh tham chiếu. Giới hạn phần thưởng độ nét để giảm ảnh hưởng của nhiễu.
            quality = item["conf"] * (1 + .25 * sharpness / (sharpness + 100))
            if alert:
                if old[2] > 1.12 * quality:
                    self.ready[tid] = (now - old[0], old[3])
            elif old and old[2] >= quality:
                current[tid] = old
            else:
                current[tid] = (now, box, quality, image.copy())
        self.best = current

    def append_to(self, tid, image):
        """Thêm dải riêng dưới ảnh chú giải, không che điểm ảnh của khung xác nhận."""
        reference = self.ready.pop(tid, None)
        if reference is None or image.shape[1] < 384:
            return image
        age, crop = reference
        h, w = crop.shape[:2]
        band = np.full((max(76, h + 16), image.shape[1], 3), 32, np.uint8)
        band[8:8+h, 8:8+w] = crop
        for j, text in enumerate((f"THAM CHIEU ID {tid}", f"Truoc xac nhan {age:.2f} s")):
            cv2.putText(band, text, (w + 20, 28 + 26*j), cv2.FONT_HERSHEY_SIMPLEX,
                        .48, (255, 255, 255), 1, cv2.LINE_AA)
        return cv2.vconcat([image, band])


class EvidenceRecorder:
    def __init__(self, db, saver, camera_id, force_save=False):
        self.db = db
        self.saver = saver
        self.camera_id = camera_id
        self.force_save = force_save
        self.saved_count = 0
        self.duplicate_count = 0
        self.failed_count = 0
        self.reset_views()

    def reset_views(self):
        self.views = ReferenceViews()

    def observe(self, items, frame, now):
        if self.saver.save_full:
            try:
                self.views.observe(items, frame, now)
            except cv2.error:
                # Không để lỗi ảnh phụ cản trở việc lưu các ảnh xác nhận.
                self.reset_views()

    def _duplicate(self, tid):
        self.duplicate_count += 1
        print(f"[DEDUP] Đã có hồ sơ hiệu lực cho ID #{tid} ({self.camera_id})")
        return True

    def record(self, item, frame, roi_frame=None):
        """True nếu hồ sơ đã có hoặc đã ghi. False để verifier cho phép thử lại."""
        tid, box = item["track_id"], item["box"]
        spatial = item["spatial_res"]
        overlap = spatial["overlap_pct"]
        try:
            height, width = frame.shape[:2]
            frame_size = (width, height)
            # Bỏ qua mã hóa JPEG nếu đã có hồ sơ. Kiểm tra lại trong giao dịch khi ghi.
            if not self.force_save and self.db.is_duplicate_violation(self.camera_id, box, frame_size=frame_size):
                return self._duplicate(tid)
            if tid in self.views.ready:
                try:
                    roi_frame = self.views.append_to(tid, frame if roi_frame is None else roi_frame)
                except cv2.error:
                    self.reset_views()
            for _ in range(2):
                bundle = self.saver.save_evidence(
                    frame, box, track_id=tid, camera_id=self.camera_id,
                    overlap_pct=overlap, roi_frame=roi_frame,
                )
                if bundle:
                    break
            if not bundle:
                raise OSError("Không lưu đủ các lớp ảnh đã bật")
            rec_id = self._insert(item, bundle, frame_size)
        except Exception as exc:
            self.failed_count += 1
            print(f"[CẢNH BÁO LƯU TRỮ] Chưa ghi được hồ sơ ID #{tid}: {exc}")
            return False

        if rec_id is None:
            # Phiên khác đã ghi trước khi phiên này lấy được khóa.
            discard_evidence(bundle)
            return self._duplicate(tid)

        self.saved_count += 1
        print(f"[BẰNG CHỨNG #{self.saved_count}] ID #{tid} -> DB record #{rec_id}")
        return True

    def _insert(self, item, bundle, frame_size):
        spatial = item["spatial_res"]
        for attempt in range(2):
            try:
                return self.db.insert_violation(
                    camera_id=self.camera_id, track_id=item["track_id"], timestamp=bundle["timestamp"],
                    confidence=item["conf"], overlap_pct=spatial["overlap_pct"], bbox=item["box"],
                    frame_size=frame_size,
                    sidewalk_index=spatial.get("sidewalk_index", 1), full_image_path=bundle["full_path"],
                    crop_image_path=bundle["crop_path"], raw_image_path=bundle["raw_path"],
                    evidence_sha256=bundle["sha256"], raw_sha256=bundle["raw_sha256"],
                    crop_sha256=bundle["crop_sha256"], deduplicate=not self.force_save,
                )
            except Exception:
                # Có thể đã commit nhưng mất phản hồi. Không xóa ảnh khi chưa đối chiếu được.
                path = bundle["full_path"] or bundle["raw_path"] or bundle["crop_path"]
                try:
                    rec_id = self.db.find_evidence_record(self.camera_id, path)
                except Exception as exc:
                    raise RuntimeError(f"Không xác minh được commit, giữ ảnh để đối chiếu: {path}") from exc
                if rec_id is not None:
                    return rec_id
                if attempt == 0:
                    # Dùng lại đúng bộ ảnh trong lần thử thứ hai, kể cả ở khung cuối.
                    continue
                discard_evidence(bundle)
                raise
