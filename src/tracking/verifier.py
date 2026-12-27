"""
==============================================================================
ĐỒ ÁN TỐT NGHIỆP: PHÁT HIỆN BIỂN HIỆU/BIỂN QUẢNG CÁO LẤN CHIẾM VỈA HÈ QUA CCTV
Chủ đề: Temporal Reasoning & False Positive Elimination
TASK: 22 - Xây dựng Module tracking/verifier.py (Bộ lọc xác nhận theo thời gian)
Tích hợp:
  (2) Motion Filter (Bộ lọc chuyển động và vận tốc dịch chuyển)
  - Phân loại rõ ràng biển tĩnh với xe cộ/người đi bộ (TrackState.MOVING).
  - Perspective-Adaptive Scale theo đường chéo Bounding Box.
==============================================================================
"""

import math
import time
from collections import deque
from .motion_filter import MotionFilter, exceeds_gap

if __package__ == "src.tracking":
    from ..incident import same_sign_box
else:
    from incident import same_sign_box


class TrackState:
    """Các trạng thái vòng đời của một vật thể biển hiệu được theo dõi."""
    NORMAL = "NORMAL"          # Biển hợp lệ, không lấn chiếm vỉa hè
    SUSPECTED = "SUSPECTED"    # Nghi vấn vi phạm (< N giây liên tiếp, chưa phạt)
    CONFIRMED = "CONFIRMED"    # ĐÃ XÁC NHẬN VI PHẠM (>= N giây liên tiếp)
    MOVING = "MOVING"          # Đối tượng đang di chuyển (xe cộ, người bê biển - loại trừ)


class TemporalVerifier:
    """
    Bộ lọc xác nhận vi phạm theo chuỗi thời gian (Temporal Verification).

    Nguyên lý: Chỉ kết luận và phát cảnh báo vi phạm khi một đối tượng (track_id)
    duy trì hành vi lấn chiếm vỉa hè liên tục trong tối thiểu N GIÂY THỰC và ở trạng thái TĨNH.

    Cơ chế sàng lọc:
      - Loại bỏ phương tiện giao thông gắn quảng cáo và người bưng bê biển (Motion Filter).
      - Xe cộ vô tình che khuất chớp nhoáng (Flickering) với tolerance_frames.
      - Cảnh báo trùng lặp (Spam Alert) nhờ cơ chế Cooldown Timer & Spatial Radius.
    """

    def __init__(
        self,
        confirm_frames: int = 20,
        confirm_seconds: float = 3.0,
        cooldown_seconds: float = 60.0,
        max_missing_frames: int = 45,
        tolerance_frames: int = 4,
        source_fps: float = None,
        min_avg_confidence: float = 0.40,
        require_stationary: bool = True,
        max_displacement_pixels: float = 40.0,
        max_velocity_pixels_per_sec: float = 35.0,
        stationary_window_seconds: float = 1.0,
        spatial_cooldown_radius: float = 50.0,
        adaptive_perspective_scale: bool = True,
        min_stationary_seconds: float = None,
        adaptive_spatial_cooldown: bool = True,
        spatial_cooldown_width_ratio: float = 0.45,
        min_spatial_cooldown_radius: float = 18.0,
        max_observation_gap_seconds: float = 1.5,
        min_observation_ratio: float = 0.75,
    ):
        """
        Args:
            confirm_frames:            Số mẫu thật nếu chọn chế độ đếm (confirm_seconds=0).
            confirm_seconds:           Thời gian quan sát hợp lệ cần tích lũy.
            max_observation_gap_seconds: Mất dấu lâu hơn mức này thì bắt đầu chuỗi mới.
            min_observation_ratio:     Tỷ lệ mẫu hợp lệ tối thiểu trong các lượt suy luận gần nhất.
            cooldown_seconds:          Thời gian chờ (giây) chống gửi cảnh báo trùng lặp.
            max_missing_frames:        Xóa track khỏi RAM nếu mất dấu quá số frame này.
            tolerance_frames:          Dung sai frame rung lắc/flicker trước khi reset bộ đếm.
            source_fps:                FPS của nguồn video (dùng để quy đổi giây <-> frame).
            min_avg_confidence:        Ngưỡng confidence TB tối thiểu để CONFIRMED.
            require_stationary:        Bật/tắt bộ lọc yêu cầu vật thể đứng yên.
            max_displacement_pixels:   Độ dời tối đa (trần) trong cửa sổ để coi là đứng yên.
            max_velocity_pixels_per_sec: Vận tốc di chuyển tối đa (px/s) để coi là đứng yên.
            stationary_window_seconds: Độ rộng cửa sổ trượt kiểm tra đứng yên (mặc định 1.0s).
            spatial_cooldown_radius:   Bán kính không gian (pixels) khử trùng lặp khi nhảy ID.
            adaptive_perspective_scale: Tự động co ngưỡng dịch chuyển theo kích thước BBox ở xa.
            min_stationary_seconds:    Thời gian đứng yên liên tục tối thiểu (giây) để CONFIRMED.
        """
        self.confirm_frames = confirm_frames
        self.confirm_seconds = confirm_seconds
        self.cooldown_seconds = cooldown_seconds
        self._base_missing_frames = max_missing_frames
        self.max_missing_frames = max_missing_frames
        self.tolerance_frames = tolerance_frames
        self.source_fps = source_fps
        self.min_avg_confidence = min_avg_confidence
        self.max_observation_gap_seconds = max_observation_gap_seconds
        self.min_observation_ratio = min_observation_ratio

        # --- Motion Filter config ---
        self.require_stationary = require_stationary
        self.max_displacement_pixels = max_displacement_pixels
        self.max_velocity_pixels_per_sec = max_velocity_pixels_per_sec
        self.stationary_window_seconds = stationary_window_seconds
        self.adaptive_perspective_scale = adaptive_perspective_scale
        self.min_stationary_seconds = min_stationary_seconds if min_stationary_seconds is not None else min(2.0, self.confirm_seconds)

        # Khởi tạo bộ lọc chuyển động độc lập (MotionFilter)
        self.motion_filter = MotionFilter(
            max_displacement_pixels=self.max_displacement_pixels,
            max_velocity_pixels_per_sec=self.max_velocity_pixels_per_sec,
            window_seconds=self.stationary_window_seconds,
            min_stationary_seconds=self.min_stationary_seconds,
            adaptive_perspective_scale=self.adaptive_perspective_scale,
            max_observation_gap_seconds=self.max_observation_gap_seconds,
        )

        # Spatial deduplication khi track_id bị đổi
        self.spatial_cooldown_radius = spatial_cooldown_radius
        self.adaptive_spatial_cooldown = adaptive_spatial_cooldown
        self.spatial_cooldown_width_ratio = float(spatial_cooldown_width_ratio)
        self.min_spatial_cooldown_radius = float(min_spatial_cooldown_radius)
        self.confirmed_locations: list = []     # [{cx, cy, time, track_id}, ...]

        self.track_records: dict = {}
        self.current_frame_index = 0
        self._last_time = None
        # Tổng sự kiện chưa giao trong phiên, kể cả khi track đã mất hoặc ID bị dùng lại.
        # Chỉ giữ bộ đếm, không giữ ảnh hay lịch sử của các track đã bị dọn.
        self.unresolved_alerts = 0
        # Bộ đếm cả phiên, kể cả khi video tua lại. Mỗi chuỗi chỉ tính lần yêu cầu đầu.
        self.alert_count = 0
        self.suppressed_count = 0

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------

    def adapt_to_effective_fps(self, effective_fps: float, reference_hz: float = 8.0):
        """Đồng bộ source_fps và quy đổi max_missing_frames theo tần suất suy luận thực tế."""
        if effective_fps and effective_fps > 0:
            self.source_fps = float(effective_fps)
            if reference_hz > 0:
                scale = self.source_fps / float(reference_hz)
                self.max_missing_frames = max(6, int(round(self._base_missing_frames * scale)))

    @property
    def observation_window(self):
        """Số lượt suy luận dùng để kiểm tra mật độ, tính cả mẫu ở t=0."""
        if self.confirm_seconds > 0 and self.source_fps:
            return math.ceil(self.confirm_seconds * self.source_fps) + 1
        return self.confirm_frames

    @staticmethod
    def _clear_candidate(record):
        record.pop("relocation_anchor", None)
        record.pop("candidate_anchor", None)
        record.pop("roi_confirmed", None)
        record.pop("roi_attempts", None)
        record.pop("roi_last_attempt", None)
        record.pop("roi_last_vote", None)
        record.pop("suppressed", None)
        record.pop("pending_alert", None)
        record.pop("retry_after", None)
        record.pop("retry_delay", None)
        record["viol_confs"].clear()
        record["valid_steps"].clear()
        record.update(count=0, observed_seconds=0.0, last_viol_timestamp=None,
                      last_viol_frame=None, non_viol_streak=0, status=TrackState.NORMAL)

    def _credit(self, previous_frame, previous_time, now):
        # Không tính cả khoảng bị che và khoảng nối qua lần tái xuất.
        if previous_frame != self.current_frame_index - 1 or previous_time is None:
            return 0.0
        dt = now - previous_time
        if dt <= 0 or exceeds_gap(now, previous_time, self.max_observation_gap_seconds):
            return 0.0
        # Một cặp quan sát chỉ chứng minh tối đa một chu kỳ suy luận.
        return min(dt, 1.0 / self.source_fps) if self.source_fps else dt

    def _confirm_threshold_reached(self, record):
        if self.confirm_seconds > 0:
            if record["observed_seconds"] + 1e-9 < self.confirm_seconds:
                return False
        elif record["count"] < self.confirm_frames:
            return False
        # Đếm theo số lượt AI thực sự chạy, không phạt CPU vì khung đã bỏ có chủ đích.
        span = min(self.observation_window, self.current_frame_index - record["first_step"] + 1)
        return len(record["valid_steps"]) >= self.min_observation_ratio * span

    # ------------------------------------------------------------------
    # public API
    # ------------------------------------------------------------------

    def _radius(self, width, other_width):
        if not self.adaptive_spatial_cooldown:
            return self.spatial_cooldown_radius
        return max(self.min_spatial_cooldown_radius,
                   min(self.spatial_cooldown_radius, self.spatial_cooldown_width_ratio * max(width, other_width)))

    def _check_relocation(self, record, box, cx, cy):
        """Sau chuyển động, chỉ mở chuỗi mới khi biển dừng rõ ràng ở vị trí khác."""
        old = record["last_alert_box"]
        radius = self._radius(box[2] - box[0], old[2] - old[0])
        distance = math.hypot(cx - (old[0] + old[2]) / 2, cy - (old[1] + old[3]) / 2)
        if distance <= radius or same_sign_box(box, old):
            # Quay về chỗ cũ hoặc chỉ thay đổi kích thước hộp. Giữ khóa kể cả khi hết cooldown.
            self._clear_candidate(record)
            record["alerted"] = True
            return
        anchor = record["relocation_anchor"]
        if anchor is None or not same_sign_box(box, anchor):
            # Không chuyển thời gian đã tích ở một điểm dừng sang điểm khác.
            self._clear_candidate(record)
            record["relocation_anchor"] = tuple(box)
            record["alerted"] = False

    def _in_cooldown(self, location, locations):
        for old in locations:
            if location["time"] - old["time"] >= self.cooldown_seconds:
                continue
            if not same_sign_box(location["box"], old["box"]):
                continue
            radius = self._radius(location["width"], old["width"])
            if math.hypot(location["cx"] - old["cx"], location["cy"] - old["cy"]) <= radius:
                return True
        return False

    def finish_alert(self, track_id, delivered):
        """Kết thúc một yêu cầu lưu đồng bộ trước khung tiếp theo. Lỗi không tiêu hao cooldown."""
        rec = self.track_records.get(track_id)
        if rec is None or "pending_alert" not in rec:
            return
        location = rec.pop("pending_alert")
        # retry_after chỉ tồn tại trong cùng chuỗi xác nhận. Khi chuỗi kết thúc,
        # lần ghi của sự kiện mới không thể bù cho hồ sơ cũ đã mất.
        retry = "retry_after" in rec
        if not delivered:
            if not retry:
                self.unresolved_alerts += 1
            # Giãn lần thử theo thời gian nguồn. Chỉ một quan sát CONFIRMED mới được thử lại.
            delay = min(8.0, rec.get("retry_delay", 0.5) * 2)
            rec.update(retry_delay=delay, retry_after=location["time"] + delay)
            return
        if retry:
            self.unresolved_alerts -= 1
        rec.pop("retry_delay", None)
        rec.pop("retry_after", None)
        rec.pop("relocation_anchor", None)
        rec.update(alerted=True, last_alert_time=location["time"], last_alert_box=location["box"])
        self.confirmed_locations.append(location)

    def _roi_confirm(self, record, now, matches):
        """Two independent observations, one second apart. State dies with the candidate."""
        if not self.require_stationary or matches is None:
            return False
        if record.get("roi_confirmed"):
            return True
        if record["alerted"] or record.get("roi_attempts", 0) >= 3:
            return False
        if now - record.get("roi_last_attempt", -math.inf) + 1e-9 < 1.0:
            return False
        record["roi_last_attempt"] = now
        record["roi_attempts"] = record.get("roi_attempts", 0) + 1
        if record["track_id"] not in matches():
            return False
        if now - record.get("roi_last_vote", -math.inf) <= 2.5 + 1e-9:
            record["roi_confirmed"] = True
            return True
        record["roi_last_vote"] = now
        return False

    def process_frame(
        self,
        tracked_objects: list,
        checker,
        polygons: list,
        current_timestamp: float = None,
        precomputed_spatial: list = None,
        defer_alerts: bool = False,
        roi_recheck=None,
    ) -> list:
        """
        Phân tích chuỗi thời gian cho danh sách đối tượng trong khung hình hiện tại.

        Args:
            tracked_objects:     Danh sách đối tượng từ ObjectTracker (box, conf, track_id)
            checker:             ViolationChecker để kiểm tra hình học không gian
            polygons:            Danh sách đa giác vỉa hè (Multi-ROI)
            current_timestamp:   Mốc nhận ảnh hoặc thời gian video, mặc định dùng đồng hồ đơn điệu.
            precomputed_spatial: Kết quả spatial đã tính trước (tránh tính 2 lần trong benchmark)
            roi_recheck: Hàm đối chiếu ảnh gốc, chỉ gọi khi mức tin cậy thấp.
            defer_alerts: Chờ finish_alert khi lưu. Đánh giá chỉ đếm cảnh báo nên chốt ngay.
        """
        if current_timestamp is None:
            current_timestamp = time.monotonic()
        if not math.isfinite(current_timestamp):
            raise ValueError("Mốc thời gian phải hữu hạn")
        if self._last_time is not None and current_timestamp < self._last_time:
            self.reset()
        if current_timestamp != self._last_time:
            self.current_frame_index += 1
            self._last_time = current_timestamp

        self.confirmed_locations = [
            loc for loc in self.confirmed_locations
            if current_timestamp - loc["time"] < self.cooldown_seconds
        ]
        reserved = []
        for tid, rec in self.track_records.items():
            last = rec["last_viol_timestamp"]
            if last is not None and exceeds_gap(current_timestamp, last, self.max_observation_gap_seconds):
                self._clear_candidate(rec)
                rec["alerted"] = False
                rec.pop("last_alert_box", None)
            if exceeds_gap(current_timestamp, rec["last_seen_time"], self.max_observation_gap_seconds):
                self.motion_filter.reset(tid)
        enriched_results: list = []
        matched_ids = None

        def matches():
            nonlocal matched_ids
            if matched_ids is None:
                matched_ids = roi_recheck(tracked_objects, checker, polygons)
            return matched_ids

        for idx, obj in enumerate(tracked_objects):
            track_id = obj.get("track_id", -1)
            box = obj["box"]
            conf = obj["conf"]
            is_coasted = bool(obj.get("is_coasted", False))

            # 1. Kiểm tra hình học không gian
            if precomputed_spatial is not None and idx < len(precomputed_spatial):
                spatial_res = precomputed_spatial[idx]
            else:
                spatial_res = checker.check_multi(box, polygons)
            is_spatial_viol = spatial_res["is_violation"]

            # Chặn hộp ảo Visual Coasting bơm thời gian đứng yên giả hoặc kích hoạt CONFIRMED trên vỉa hè trống
            rec_existing = self.track_records.get(track_id)
            repeated = rec_existing is not None and rec_existing["last_seen"] == self.current_frame_index
            if is_coasted or repeated:
                hold_status = rec_existing["status"] if rec_existing else TrackState.NORMAL
                hold_count = rec_existing["count"] if rec_existing else 0
                hold_sec = round(rec_existing["observed_seconds"], 2) if rec_existing else 0.0
                hold_reason = "TAM CHE KHUAT" if is_coasted and hold_status == TrackState.SUSPECTED else ""
                enriched_results.append({
                    "track_id": track_id,
                    "box": box,
                    "conf": conf,
                    "spatial_res": spatial_res,
                    "temporal_status": hold_status,
                    "suspect_reason": hold_reason,
                    "is_moving": False,
                    "is_coasted": is_coasted,
                    "violation_frames": hold_count,
                    "violation_seconds": hold_sec,
                    "velocity_px_s": 0.0,
                    "is_new_alert": False,
                })
                continue

            # Tính tọa độ tâm và đường chéo hộp giới hạn
            cx = (box[0] + box[2]) / 2.0
            cy = (box[1] + box[3]) / 2.0

            # Cập nhật và đánh giá chuyển động qua MotionFilter
            # Một ID có thể được dùng lại ngay tại biển kế bên. Kiểm tra hộp đo
            # trước khi cộng mẫu, kể cả mẫu vừa chạm ngưỡng xác nhận. Sau khi
            # đã báo, cơ chế khóa vị trí và kiểm tra di dời tiếp tục quản lý ID.
            measured = obj.get("measured_box", box)
            anchor = rec_existing.get("candidate_anchor") if rec_existing else None
            changed_site = (is_spatial_viol and anchor is not None and not rec_existing["alerted"]
                            and (obj.get("motion_linked", False) or not same_sign_box(measured, anchor)))
            if changed_site:
                self._clear_candidate(rec_existing)
                if "last_alert_box" in rec_existing:
                    rec_existing["relocation_anchor"] = None

            if track_id > 0 and self.require_stationary:
                observed_dt = self._credit(rec_existing["last_seen"], rec_existing["last_seen_time"],
                                           current_timestamp) if rec_existing else 0.0
                motion_res = self.motion_filter.update(
                    track_id, box, current_timestamp, observed_dt=observed_dt, restart_stationary=changed_site
                )
                is_moving = motion_res["is_moving"]
                is_stationary_long_enough = motion_res["is_stationary"]
                velocity = motion_res["velocity_px_s"]
                stationary_dur = motion_res["stationary_duration"]
            else:
                is_moving = False
                is_stationary_long_enough = True
                velocity = 0.0
                stationary_dur = 0.0

            # Vật thể chưa có track_id hợp lệ (frame đầu tiên xuất hiện)
            if track_id <= 0:
                initial_status = TrackState.SUSPECTED if is_spatial_viol else TrackState.NORMAL
                enriched_results.append({
                    "track_id": track_id,
                    "box": box,
                    "conf": conf,
                    "spatial_res": spatial_res,
                    "temporal_status": initial_status,
                    "suspect_reason": "",
                    "violation_frames": 1 if is_spatial_viol else 0,
                    "violation_seconds": 0.0,
                    "velocity_px_s": 0.0,
                    "is_new_alert": False,
                })
                continue

            if rec_existing is None:
                rec_existing = {
                    "track_id": track_id, "alerted": False, "last_alert_time": None,
                    "viol_confs": deque(maxlen=200), "valid_steps": deque(),
                }
                self._clear_candidate(rec_existing)
                self.track_records[track_id] = rec_existing
            record = rec_existing
            record["last_seen"] = self.current_frame_index
            record["last_seen_time"] = current_timestamp

            # 3. Cập nhật bộ đếm thời gian & phân tích trạng thái
            is_new_alert = False
            suspect_reason = ""

            if is_spatial_viol:
                if is_moving:
                    # KỸ THUẬT 2: ĐỐI TƯỢNG ĐANG DI CHUYỂN TRÊN VỈA HÈ (Xe buýt, người bê biển)
                    # Giữ ở diện nghi vấn SUSPECTED với lý do DI CHUYEN, loại trừ hoàn toàn khỏi CONFIRMED
                    self._clear_candidate(record)
                    if "last_alert_box" in record:
                        # Chỉ mẫu thật qua MotionFilter mới được mở phép xét đổi vị trí.
                        record["relocation_anchor"] = None
                        record["alerted"] = True
                    record["status"] = TrackState.SUSPECTED
                    suspect_reason = f"DI CHUYEN ({velocity:.0f}px/s)"

                else:
                    # Đối tượng đang ở vị trí vi phạm và TĨNH (không di chuyển nhanh)
                    if "relocation_anchor" in record:
                        self._check_relocation(record, box, cx, cy)
                    if not record["count"]:
                        record["first_step"] = self.current_frame_index
                        record["candidate_anchor"] = tuple(measured)
                    record["observed_seconds"] += self._credit(
                        record["last_viol_frame"], record["last_viol_timestamp"], current_timestamp
                    )
                    record["last_viol_frame"] = self.current_frame_index
                    record["last_viol_timestamp"] = current_timestamp
                    record["viol_confs"].append((current_timestamp, conf))
                    record["count"] += 1
                    record["non_viol_streak"] = 0
                    steps = record["valid_steps"]
                    steps.append(self.current_frame_index)
                    cutoff = self.current_frame_index - self.observation_window
                    while steps and steps[0] <= cutoff:
                        steps.popleft()

                    # Hạn chế sai số cộng dồn trên tối đa 200 quan sát.
                    confs = [c for _, c in record["viol_confs"]]
                    avg_conf = math.fsum(confs) / len(confs)
                    # Tổng và phép chia có thể lệch vài bước biểu diễn (2.8 / 7 < 0.40).
                    below_conf = self.min_avg_confidence - avg_conf > 2 * math.ulp(self.min_avg_confidence)

                    # Kiểm tra đã đạt ngưỡng thời gian/frame chưa
                    if self._confirm_threshold_reached(record):
                        if not is_stationary_long_enough and self.require_stationary:
                            # Vừa mới dừng lại, chưa đủ thời gian đứng yên tối thiểu
                            record["status"] = TrackState.SUSPECTED
                            suspect_reason = f"CHO TINH ({stationary_dur:.1f}s<{self.min_stationary_seconds:.1f}s)"
                        elif (below_conf
                              and not self._roi_confirm(record, current_timestamp, matches if roi_recheck else None)):
                            record["status"] = TrackState.SUSPECTED
                            suspect_reason = f"CONF {int(avg_conf * 100)}%<{int(self.min_avg_confidence * 100)}%"
                        else:
                            record["status"] = TrackState.CONFIRMED
                            suspect_reason = ""

                        if (record["status"] == TrackState.CONFIRMED and not record["alerted"]
                                and current_timestamp >= record.get("retry_after", current_timestamp)):
                            location = {
                                "cx": cx, "cy": cy, "width": box[2] - box[0], "box": tuple(box),
                                "time": current_timestamp, "track_id": track_id,
                            }
                            if (not self._in_cooldown(location, self.confirmed_locations)
                                    and not self._in_cooldown(location, reserved)):
                                if "retry_after" not in record:
                                    self.alert_count += 1
                                record["pending_alert"] = location
                                is_new_alert = True
                                if defer_alerts:
                                    reserved.append(location)
                                else:
                                    self.finish_alert(track_id, delivered=True)
                            elif not record.get("suppressed"):
                                # Một chuỗi có thể bị chặn qua nhiều khung liên tiếp.
                                self.suppressed_count += 1
                                record["suppressed"] = True
                    else:
                        record["status"] = TrackState.SUSPECTED
                        if self.confirm_seconds > 0 and record["observed_seconds"] >= self.confirm_seconds:
                            suspect_reason = "THIEU QUAN SAT"

            else:
                # Không vi phạm ở khung hình này (hợp lệ hoặc nằm ngoài vỉa hè)
                record["non_viol_streak"] += 1
                if (record["non_viol_streak"] > self.tolerance_frames
                        or record["non_viol_streak"] >= record["count"]):
                    self._clear_candidate(record)
                    record["alerted"] = False
                    record.pop("last_alert_box", None)
                else:
                    record["status"] = TrackState.SUSPECTED

            enriched_results.append({
                "track_id": track_id,
                "box": box,
                "conf": conf,
                "spatial_res": spatial_res,
                "temporal_status": record["status"],
                "roi_confirmed": bool(record.get("roi_confirmed")) and record["status"] == TrackState.CONFIRMED,
                "suspect_reason": suspect_reason,
                "is_moving": is_moving,
                "violation_frames": record["count"],
                "violation_seconds": round(record["observed_seconds"], 2),
                "velocity_px_s": round(velocity, 1),
                "is_new_alert": is_new_alert,
            })

        # Che ngắn giữ nguyên thời lượng. Khoảng ngắt dài đã được xử lý trước khi ghép ID.
        # Dọn các ID cũ kể cả khi chỉ có hộp dự đoán.
        stale_ids = [
            tid for tid, r in self.track_records.items()
            if (self.current_frame_index - r["last_seen"]) > self.max_missing_frames
        ]
        for tid in stale_ids:
            del self.track_records[tid]
            self.motion_filter.reset(tid)

        return enriched_results

    def reset(self):
        """Đặt lại theo vết, giữ các bộ đếm sự kiện để tổng kết cả phiên."""
        self.track_records.clear()
        self.confirmed_locations.clear()
        self.current_frame_index = 0
        self._last_time = None
        if hasattr(self, 'motion_filter'):
            self.motion_filter.reset()
