"""
Bộ kiểm thử hồi quy (Regression Test Suite) cho toàn bộ các lỗ hổng kỹ thuật
(CRITICAL / HIGH / MEDIUM) đã được khắc phục trong đợt Audit hệ thống v2.0.

Mọi tệp tạm và CSDL SQLite đều dùng fixture `tmp_path` cô lập, tuyệt đối không
chạm vào `data/surveillance.db` hay `artifacts/evidence/`.
"""

import io
import json
import os
import numpy as np
import pytest

import tracking.tracker as tracker_mod
from tracking.tracker import ObjectTracker
from tracking.verifier import TemporalVerifier, TrackState
from violation.checker import ViolationChecker
from roi.roi_manager import ROIManager
from evidence.saver import EvidenceSaver
from database.db import ViolationDatabase
from camera.stream_reader import StreamReader
from utils.config_loader import (
    load_settings,
    resolve_model_path,
    build_tracker_from_settings,
    build_checker_from_settings,
    build_verifier_from_settings,
)


class _FakeTensor:
    def __init__(self, val):
        self._arr = np.asarray(val)

    def cpu(self):
        return self

    def numpy(self):
        return self._arr


class _FakeBox:
    def __init__(self, xyxy, conf: float, tid: int, cls_id: int = 0):
        self.xyxy = [_FakeTensor(xyxy)]
        self.conf = [_FakeTensor(conf)]
        self.id = [_FakeTensor(tid)] if tid is not None else None
        self.cls = [_FakeTensor(cls_id)]


class _FakeResult:
    def __init__(self, boxes_list):
        self.boxes = boxes_list


class _StubYOLO:
    """Stub YOLO nhẹ phục vụ kiểm thử logic máy trạng thái & bộ nhớ ObjectTracker."""

    def __init__(self, model_path: str):
        self.model_path = model_path
        self.names = {0: "signboard"}
        self.next_boxes = []
        self.predictor = None

    def track(self, **kwargs):
        return [_FakeResult(list(self.next_boxes))]


@pytest.mark.parametrize("effective_hz", [8.0, 2.0])
def test_coasted_boxes_never_trigger_false_confirmed(effective_hz: float):
    """
    [CRITICAL #1] Đối tượng xuất hiện thoáng qua 1.0s (< confirm_seconds=3.0s) rồi rời đi,
    nhưng ObjectTracker tiếp tục phát 16 hộp ảo Visual Coasting (is_coasted=True,
    tương đương 2.0s ở 8Hz và 8.0s ở 2Hz). TemporalVerifier tuyệt đối không được
    cộng hộp ảo vào thời gian vi phạm hay chốt CONFIRMED trên vỉa hè trống.
    """
    checker = ViolationChecker(threshold=0.30)
    verifier = TemporalVerifier(
        confirm_frames=6,
        confirm_seconds=3.0,
        cooldown_seconds=30.0,
        max_missing_frames=45,
        source_fps=effective_hz,
        require_stationary=True,
    )
    verifier.adapt_to_effective_fps(effective_hz)

    roi_polys = [[[100, 100], [500, 100], [500, 500], [100, 500]]]
    box_in_roi = (200, 200, 320, 420)
    dt = 1.0 / effective_hz

    # Giai đoạn 1: Xuất hiện thật trong 1.0s (chưa đủ 3.0s)
    real_frames = max(2, int(round(1.0 * effective_hz)))
    t = 0.0
    last_real_count = 0
    for _ in range(real_frames):
        res = verifier.process_frame(
            [{"track_id": 7, "box": box_in_roi, "conf": 0.85, "is_coasted": False}],
            checker,
            roi_polys,
            current_timestamp=t,
        )[0]
        assert res["temporal_status"] != TrackState.CONFIRMED
        assert res["is_new_alert"] is False
        last_real_count = res["violation_frames"]
        t += dt

    # Giai đoạn 2: 16 frame coasting ảo liên tiếp (ở 2Hz kéo dài tới +8.0s > 3.0s)
    # Số frame vi phạm tuyệt đối không được tăng lên, mà còn phải suy giảm dần về 0 qua Occlusion Decay
    prev_frames = last_real_count
    for _ in range(16):
        res = verifier.process_frame(
            [{"track_id": 7, "box": box_in_roi, "conf": 0.65, "is_coasted": True}],
            checker,
            roi_polys,
            current_timestamp=t,
        )[0]
        assert res["is_coasted"] is True
        assert res["temporal_status"] != TrackState.CONFIRMED
        assert res["is_new_alert"] is False
        assert res["violation_frames"] <= prev_frames
        prev_frames = res["violation_frames"]
        t += dt
    assert prev_frames == 0


def test_tracker_24_7_garbage_collection_and_coast_decay(monkeypatch):
    """
    [CRITICAL #2] Kiểm tra ObjectTracker:
      1. Khi mất dấu, độ tin cậy hộp coasting suy giảm 0.94x mỗi frame và tự tắt
         khi vượt max_coast_frames hoặc tụt dưới retention_conf.
      2. Khi chạy liên tục nhiều trăm ID vãng lai, Garbage Collection phải thu hồi
         cả track_memory lẫn id_mapping, không để phình RAM vô hạn.
    """
    stub_holder = {}

    def _make_stub(model_path):
        inst = _StubYOLO(model_path)
        stub_holder["yolo"] = inst
        return inst

    monkeypatch.setattr(tracker_mod, "YOLO", _make_stub)

    tracker = ObjectTracker(
        model_path="yolo26n.pt",
        conf_threshold=0.25,
        activation_conf=0.22,
        retention_conf=0.20,
        enable_coasting=True,
        max_coast_frames=4,
        enable_stitching=True,
        stitch_memory_frames=12,
        spatial_adaptive=False,
    )
    stub = stub_holder["yolo"]
    dummy_frame = np.zeros((480, 640, 3), dtype=np.uint8)

    # Xuất hiện 2 frame với conf=0.25 để đủ hits >= 2 kích hoạt coasting
    for _ in range(2):
        stub.next_boxes = [_FakeBox([100, 100, 200, 250], conf=0.25, tid=1)]
        out = tracker.track(dummy_frame)
        assert len(out) == 1 and out[0]["is_coasted"] is False

    # Mất dấu: frame miss #1 -> 0.25*0.94 = 0.235 (>= 0.20, còn coast)
    stub.next_boxes = []
    out_m1 = tracker.track(dummy_frame)
    assert len(out_m1) == 1 and out_m1[0]["is_coasted"] is True
    assert out_m1[0]["conf"] == pytest.approx(0.235, abs=1e-3)

    # Mất dấu tiếp tới khi conf < retention_conf=0.20 -> phải ngừng bơm hộp ảo
    coasted_seen = []
    for _ in range(5):
        coasted_seen.append(len(tracker.track(dummy_frame)))
    assert coasted_seen[-1] == 0

    # Bơm 300 ID vãng lai nối tiếp nhau qua 350 frames -> RAM phải bị giới hạn chặt
    for step in range(1, 301):
        x_off = (step * 37) % 500
        y_off = (step * 23) % 350
        stub.next_boxes = [_FakeBox([x_off, y_off, x_off + 60, y_off + 80], conf=0.80, tid=step + 10)]
        tracker.track(dummy_frame)

    # Thêm 20 frame rỗng để các ID cuối vượt ngưỡng stitch_memory_frames=12
    stub.next_boxes = []
    for _ in range(20):
        tracker.track(dummy_frame)

    assert len(tracker.track_memory) == 0
    assert len(tracker.id_mapping) == 0


def test_effective_fps_scaling_for_low_rate_edge_inference(monkeypatch):
    """
    [HIGH #11] Khi chạy --skip-frames 11 (2.0 Hz thay vì chuẩn 8.0 Hz),
    max_coast_frames, stitch_memory_frames và max_missing_frames phải tự động
    thu nhỏ tương ứng để không kéo giãn thời gian nhớ gấp 4 lần.
    """
    monkeypatch.setattr(tracker_mod, "YOLO", _StubYOLO)
    tracker = ObjectTracker(
        model_path="yolo26n.pt",
        max_coast_frames=16,
        stitch_memory_frames=180,
    )
    tracker.adapt_to_effective_fps(2.0, reference_hz=8.0)
    assert tracker.max_coast_frames == 4
    assert tracker.stitch_memory_frames == 45

    verifier = TemporalVerifier(max_missing_frames=45)
    verifier.adapt_to_effective_fps(2.0, reference_hz=8.0)
    assert verifier.max_missing_frames == 11


def test_unified_config_loader_consistency(monkeypatch):
    """
    [CRITICAL #4] Kiểm tra Single Source of Truth `config_loader` nạp đúng toàn bộ
    khối `enhancements`, `spatial`, `temporal` từ `configs/settings.yaml`.
    """
    monkeypatch.setattr(tracker_mod, "YOLO", _StubYOLO)
    cfg = load_settings("configs/settings.yaml")
    assert cfg, "configs/settings.yaml không được rỗng"

    model_resolved = resolve_model_path(cfg)
    assert model_resolved.replace("\\", "/").endswith("models/best.onnx")

    roi_sample = [[[10, 10], [200, 10], [200, 200], [10, 200]]]
    tracker = build_tracker_from_settings(cfg, roi_polygons=roi_sample, effective_fps=8.0)
    checker = build_checker_from_settings(cfg)
    verifier = build_verifier_from_settings(cfg, source_fps=8.0)

    assert tracker.spatial_adaptive is True
    assert tracker.conf_inside_roi == pytest.approx(0.20)
    assert tracker.conf_outside_roi == pytest.approx(0.45)
    assert tracker.roi_polygons == roi_sample
    assert tracker.enable_coasting is True

    assert checker.threshold == pytest.approx(0.30)
    assert checker.ground_contact_rule is True

    assert verifier.confirm_seconds == pytest.approx(3.0)
    assert verifier.max_displacement_pixels == pytest.approx(40.0)
    assert verifier.max_velocity_pixels_per_sec == pytest.approx(35.0)
    assert verifier.motion_filter.max_displacement_pixels == pytest.approx(40.0)
    assert verifier.motion_filter.max_velocity_pixels_per_sec == pytest.approx(35.0)


def test_roi_resolution_scaling_updates_shared_polygon_reference(tmp_path, monkeypatch):
    """
    [HIGH #6] Khi cấu hình ROI gốc 1280x720 chạy trên luồng 1920x1080,
    validate_resolution() phải cập nhật tọa độ đã nhân tỷ lệ 1.5x ngay trên
    tham chiếu danh sách polygons mà ObjectTracker đang nắm giữ.
    """
    monkeypatch.setattr(tracker_mod, "YOLO", _StubYOLO)
    roi_file = tmp_path / "roi_720p.json"
    roi_file.write_text(
        json.dumps({
            "camera_id": "cam_scale_test",
            "resolution": {"width": 1280, "height": 720},
            "polygons": [[[200, 300], [600, 300], [600, 600], [200, 600]]],
        }),
        encoding="utf-8",
    )

    roi_mgr = ROIManager(str(roi_file))
    tracker = ObjectTracker(
        model_path="yolo26n.pt",
        spatial_adaptive=True,
        roi_polygons=roi_mgr.polygons,
    )

    # Box ở góc (800, 800) nằm ngoài vùng 720p cũ nhưng nằm TRONG vùng đã scale lên 1080p ([300..900, 450..900])
    box_1080p = (700, 650, 850, 880)
    assert ObjectTracker.is_box_in_roi(box_1080p, tracker.roi_polygons) is False

    ok = roi_mgr.validate_resolution(1920, 1080)
    assert ok is True
    assert tracker.roi_polygons == [[[300, 450], [900, 450], [900, 900], [300, 900]]]
    assert ObjectTracker.is_box_in_roi(box_1080p, tracker.roi_polygons) is True


def test_evidence_yunet_raw_frame_and_sha256_integrity_verification(tmp_path):
    """
    [CRITICAL #3 & HIGH #9] Kiểm tra:
      1. EvidenceSaver nạp thành công mô hình YuNet ONNX trên OpenCV 5.0 (không phụ thuộc Haar XML).
      2. Lưu đủ 3 tệp: ảnh toàn cảnh đóng dấu (full), ảnh cận cảnh (crop), ảnh nguyên bản (raw) + SHA-256.
      3. ViolationDatabase.verify_evidence_integrity phát hiện chính xác ảnh nguyên vẹn,
         ảnh bị sửa 1 byte (HASH_MISMATCH_TAMPERED) và ảnh bị xóa (FILE_MISSING).
    """
    ev_dir = tmp_path / "evidence"
    db_file = tmp_path / "integrity.db"

    saver = EvidenceSaver(base_dir=str(ev_dir), blur_faces=True, save_crop=True, save_full=True, save_raw=True)
    assert saver._face_detector is not None, "YuNet ONNX phải được nạp thành công khi blur_faces=True"

    raw_frame = np.full((360, 640, 3), 128, dtype=np.uint8)
    ev = saver.save_evidence(
        frame=raw_frame,
        box=(180, 100, 340, 300),
        track_id=12,
        camera_id="cam_audit",
        overlap_pct=76.4,
    )

    assert os.path.isfile(ev["full_path"])
    assert os.path.isfile(ev["crop_path"])
    assert os.path.isfile(ev["raw_path"])
    assert len(ev["sha256"]) == 64

    db = ViolationDatabase(db_path=str(db_file))
    vid = db.insert_violation(
        camera_id="cam_audit",
        track_id=12,
        timestamp=ev["timestamp"],
        confidence=0.91,
        overlap_pct=76.4,
        full_image_path=ev["full_path"],
        crop_image_path=ev["crop_path"],
        bbox=(180, 100, 340, 300),
        raw_image_path=ev["raw_path"],
        evidence_sha256=ev["sha256"],
    )

    check_ok = db.verify_evidence_integrity(vid)
    assert check_ok["valid"] is True
    assert check_ok["reason"] == "VERIFIED_INTACT"

    # Giả lập can thiệp sửa 1 byte cuối file bằng chứng
    with open(ev["full_path"], "r+b") as f:
        f.seek(-1, os.SEEK_END)
        last_b = f.read(1)
        f.seek(-1, os.SEEK_END)
        f.write(bytes([last_b[0] ^ 0xFF]))

    check_tampered = db.verify_evidence_integrity(vid)
    assert check_tampered["valid"] is False
    assert check_tampered["reason"] == "HASH_MISMATCH_TAMPERED"

    # Giả lập xóa mất file bằng chứng
    os.remove(ev["full_path"])
    check_missing = db.verify_evidence_integrity(vid)
    assert check_missing["valid"] is False
    assert check_missing["reason"] == "FILE_MISSING"


def test_database_dedup_across_midnight_and_stream_exponential_backoff(tmp_path, monkeypatch):
    """
    [MEDIUM #13 & HIGH #10]
      1. Hồ sơ `pending` hoặc `confirmed` từ hôm trước không được tự đẻ bản ghi trùng
         sau thời điểm 00:00 nửa đêm; khi chuyển sang `resolved` mới cho phép ghi nhận vụ mới.
      2. StreamReader._reconnect áp dụng đúng dãy Exponential Backoff trần 30.0s.
    """
    db = ViolationDatabase(db_path=str(tmp_path / "dedup_midnight.db"))
    bbox = (150, 220, 290, 460)

    vid = db.insert_violation(
        camera_id="cam_night",
        track_id=3,
        timestamp="2025-12-31 23:58:59",
        confidence=0.87,
        overlap_pct=82.0,
        full_image_path="dummy.jpg",
        bbox=bbox,
    )
    assert db.is_duplicate_violation("cam_night", bbox) is True

    db.update_violation_status(vid, "confirmed", reviewed_by="CanBo_Test")
    assert db.is_duplicate_violation("cam_night", bbox) is True

    db.update_violation_status(vid, "resolved", reviewed_by="CanBo_Test")
    assert db.is_duplicate_violation("cam_night", bbox) is False

    # Kiểm tra dãy thời gian chờ Exponential Backoff của StreamReader._reconnect
    import threading
    slept_delays = []
    monkeypatch.setattr("camera.stream_reader.time.sleep", lambda s: slept_delays.append(round(s, 2)))

    reader = StreamReader.__new__(StreamReader)
    reader.is_live_stream = True
    reader.source = "rtsp://127.0.0.1:8554/nonexistent"
    reader.reconnect_delay = 2.0
    reader.max_retries = 8
    reader.cap = None
    reader._stop_event = threading.Event()
    reader._thread = None
    reader._lock = threading.Lock()
    reader._connect = lambda: False

    assert reader._reconnect() is False
    assert len(slept_delays) == 8
    assert slept_delays[0] == pytest.approx(2.0)
    assert slept_delays[1] == pytest.approx(3.0)
    assert slept_delays[2] == pytest.approx(4.5)
    assert max(slept_delays) <= 30.0
    assert slept_delays[-1] == pytest.approx(30.0)


def test_webapp_json_body_guard_blocks_oversized_and_invalid_payloads():
    """
    [HIGH #9] DashboardHandler._read_json_body phải từ chối ngay lập tức
    Content-Length > 1 MB với mã HTTP 413 mà không gọi rfile.read() gây tràn RAM.
    """
    from dashboard.web_app import DashboardHandler

    class _DummyHandler:
        _read_json_body = DashboardHandler._read_json_body

        def __init__(self, headers: dict, body: bytes = b""):
            self.headers = headers
            self.rfile = io.BytesIO(body)
            self.wfile = io.BytesIO()
            self.status_code = None
            self.read_called = False
            orig_read = self.rfile.read

            def _tracked_read(n=-1):
                self.read_called = True
                return orig_read(n)

            self.rfile.read = _tracked_read

        def send_response(self, code):
            self.status_code = code

        def send_header(self, k, v):
            pass

        def end_headers(self):
            pass

    # 1. Payload 50 MB -> chặn ngay bằng HTTP 413, tuyệt đối không đọc socket
    h_big = _DummyHandler({"Content-Length": str(50 * 1024 * 1024)})
    data_big, ok_big = h_big._read_json_body()
    assert ok_big is False and data_big is None
    assert h_big.status_code == 413
    assert h_big.read_called is False

    # 2. Content-Length âm -> HTTP 400
    h_neg = _DummyHandler({"Content-Length": "-10"})
    _, ok_neg = h_neg._read_json_body()
    assert ok_neg is False and h_neg.status_code == 400

    # 3. Payload JSON hợp lệ -> parse thành công
    raw = json.dumps({"status": "confirmed"}).encode("utf-8")
    h_ok = _DummyHandler({"Content-Length": str(len(raw))}, body=raw)
    data_ok, ok_valid = h_ok._read_json_body()
    assert ok_valid is True
    assert data_ok == {"status": "confirmed"}


def test_webapp_officer_pin_guard(monkeypatch):
    """
    Kiểm tra cơ chế xác thực mã PIN cán bộ (DASHBOARD_OFFICER_PIN):
      - Khi không thiết lập biến môi trường -> cho phép chế độ demo nội bộ.
      - Khi thiết lập DASHBOARD_OFFICER_PIN -> từ chối HTTP 401 nếu thiếu/sai PIN,
        chấp nhận khi khớp X-Officer-Pin.
    """
    from dashboard.web_app import DashboardHandler

    class _PinHandler:
        _check_officer_pin = DashboardHandler._check_officer_pin

        def __init__(self, headers: dict):
            self.headers = headers
            self.wfile = io.BytesIO()
            self.status_code = None

        def send_response(self, code):
            self.status_code = code

        def send_header(self, k, v):
            pass

        def end_headers(self):
            pass

    monkeypatch.delenv("DASHBOARD_OFFICER_PIN", raising=False)
    assert _PinHandler({})._check_officer_pin() is True

    monkeypatch.setenv("DASHBOARD_OFFICER_PIN", "TTDT-2026")
    h_missing = _PinHandler({})
    assert h_missing._check_officer_pin() is False
    assert h_missing.status_code == 401

    h_wrong = _PinHandler({"X-Officer-Pin": "WRONG"})
    assert h_wrong._check_officer_pin() is False
    assert h_wrong.status_code == 401

    h_right = _PinHandler({"X-Officer-Pin": "TTDT-2026"})
    assert h_right._check_officer_pin() is True

