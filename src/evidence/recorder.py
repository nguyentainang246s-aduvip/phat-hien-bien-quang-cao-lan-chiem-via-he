"""Ghi hồ sơ cho CLI và Web. Chỉ tính lần ghi mới sau khi SQLite xác nhận."""

from .saver import discard_evidence


class EvidenceRecorder:
    def __init__(self, db, saver, camera_id, force_save=False):
        self.db = db
        self.saver = saver
        self.camera_id = camera_id
        self.force_save = force_save
        self.saved_count = 0
        self.duplicate_count = 0
        self.failed_count = 0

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
