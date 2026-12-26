"""Kiểm tra tọa độ ảnh gốc ngay tại đầu vào ByteTrack và sau lọc."""

from io import BytesIO
import json
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest
import torch
from ultralytics.engine.results import Results

import main
from roi.geometry import inference_crop
from utils.config_loader import (
    build_checker_from_settings, build_tracker_from_settings, build_verifier_from_settings,
    load_settings, pipeline_metadata, with_overrides,
)


ROI = [[100, 60], [160, 60], [160, 140], [100, 140]]
OTHER = [[20, 20], [35, 20], [35, 100], [20, 100]]
FRAME = np.full((200, 400, 3), 127, dtype=np.uint8)


@pytest.mark.parametrize("polygons", [
    None, [], [[]], [ROI, [[20, 20], [22, 22], [25, 25]]],
    [[[0, 0], [399, 0], [399, 199], [0, 199]]],
    [[[10, 5], [410, 40], [12, 52]]],
    [[[10, 5], [-1, 40], [12, 52]]],
    [[[10, 5], [40, float("nan")], [12, 52]]],
    [[[0, 0], [10, 10], [10, 0], [0, 10]]],
])
def test_full_frame_when_crop_is_unsafe_or_unnecessary(polygons):
    assert inference_crop(polygons, 400, 200, 0.08) is None


def test_multi_region_padding_and_pixel_boundaries():
    assert inference_crop([ROI], 400, 200, 0.08) == (68, 44, 193, 157)
    assert inference_crop([ROI, OTHER], 400, 200, 0.08) == (0, 4, 193, 157)
    assert inference_crop([OTHER, ROI], 400, 200, 0) == (20, 20, 161, 141)


class Detector:
    """Mô phỏng bước chuyển kết quả YOLO sang ByteTrack, không nạp trọng số."""

    names = {0: "sign"}
    predictor = None

    def __init__(self, path):
        self.callbacks = []
        self.inputs = []
        self.boxes = [[42, 26, 72, 76, 0.95, 0]]
        self.reject_size = None

    def add_callback(self, event, fn):
        if event == "on_predict_postprocess_end":
            self.callbacks.append(fn)

    def track(self, source, imgsz, **kwargs):
        self.inputs.append((source, imgsz))
        if imgsz == self.reject_size:
            raise RuntimeError("fixed shape")
        raw = torch.tensor(self.boxes, dtype=torch.float32).reshape(-1, 6)
        result = Results(source, path="frame", names=self.names, boxes=raw)
        predictor = SimpleNamespace(results=[result])
        for callback in self.callbacks:
            callback(predictor)
        self.before_byte = predictor.results[0]
        b = self.before_byte.boxes.data
        tracked = torch.cat([b[:, :4], torch.ones_like(b[:, :1]), b[:, 4:]], dim=1)
        return [Results(self.before_byte.orig_img, path="frame", names=self.names, boxes=tracked)]


@pytest.fixture
def tracker(monkeypatch):
    monkeypatch.setattr("tracking.tracker.YOLO", Detector)
    cfg = with_overrides(load_settings(), roi_crop=True)
    return build_tracker_from_settings(cfg, roi_polygons=[ROI])


def test_restore_before_association_and_check_original_polygon(tracker):
    original = FRAME.copy()
    for _ in range(3):
        det, = tracker.track(FRAME)
        assert det["box"] == (110, 70, 140, 120) and det["track_id"] == 1
        assert det["in_roi"] and not det["is_coasted"]
    assert len(tracker.model.callbacks) == 1
    assert tracker.model.inputs[0][0].shape == (113, 125, 3)
    assert tracker.model.before_byte.orig_img is FRAME
    assert tracker.model.before_byte.boxes.xyxy.tolist() == [[110, 70, 140, 120]]
    assert build_checker_from_settings(load_settings()).check_multi(det["box"], [ROI])["is_violation"]
    assert np.array_equal(original, FRAME)


def test_no_stale_offset_after_empty_detections_or_resolution_change(tracker):
    tracker.model.boxes = []
    assert tracker.track(FRAME) == []
    assert tracker.model.before_byte.orig_shape == FRAME.shape[:2]
    tracker.track(FRAME, roi_polygons=[])
    assert tracker.model.inputs[-1][0] is FRAME and tracker.last_roi_crop is None
    tracker.track(FRAME, roi_polygons=[ROI, OTHER])
    assert tracker.last_roi_crop == (0, 4, 193, 157)
    tracker.reset()
    assert tracker.last_roi_crop is None
    scaled = [[x * 2, y * 2] for x, y in ROI]
    tracker.set_roi_polygons([scaled])
    tracker.track(np.zeros((400, 800, 3), dtype=np.uint8))
    assert tracker.last_roi_crop == (136, 88, 385, 313)
    tracker.track(FRAME)
    assert tracker.last_roi_crop is None  # ROI vượt biên ảnh


def test_dark_crop_recovers_at_next_step_with_one_call_and_a_shared_budget(tracker):
    tracker.adapt_to_effective_fps(2)
    dark = np.full_like(FRAME, 10)
    boxes = tracker.model.boxes
    for present in (True, True, False, True, False, True, False, True):
        tracker.model.boxes = boxes if present else []
        obj, = tracker.track(dark)
        assert obj["is_coasted"] is (not present)
        assert obj["track_id"] == 1
    assert [size for _, size in tracker.model.inputs] == [640, 640, 640, 960, 640, 640, 640, 960]
    tracker.reset()
    assert tracker._last_high_res_frame is None


@pytest.mark.parametrize("reason", ["bright", "uncropped", "single", "outside", "weak", "disabled"])
def test_no_recovery_scan_without_a_reliable_dark_crop(tracker, reason):
    dark = np.full_like(FRAME, 10)
    tracker.track(dark)
    if reason != "single":
        tracker.track(dark)
    tracker.model.boxes = []
    tracker.track(dark)
    rec = tracker.track_memory[1]
    if reason == "weak":
        rec["conf"] = tracker.activation_conf - 0.01
    if reason == "outside":
        rec["in_roi"] = False
    if reason == "disabled":
        tracker.enable_multiscale_confirm = False
    if reason == "uncropped":
        tracker.set_roi_polygons([])
    assert not any(not item["is_coasted"] for item in tracker.track(FRAME if reason == "bright" else dark))
    assert tracker.last_infer_imgsz == 640


def test_dark_recovery_does_not_create_a_real_observation_when_still_hidden(tracker):
    dark = np.full_like(FRAME, 10)
    tracker.track(dark)
    tracker.track(dark)
    tracker.model.boxes = []
    for _ in range(3):
        obj, = tracker.track(dark)
        assert obj["is_coasted"]
    assert [size for _, size in tracker.model.inputs] == [640, 640, 640, 960, 640]


def test_fallback_multiscale_and_no_leaked_frame(tracker):
    tracker.frame_idx = 2 * tracker.multiscale_interval - 1
    tracker.model.reject_size = 960
    det, = tracker.track(FRAME)
    assert det["box"] == (110, 70, 140, 120)
    assert [s for _, s in tracker.model.inputs] == [960, 640]
    assert not tracker.enable_multiscale_confirm
    tracker.model.reject_size = 640
    with pytest.raises(RuntimeError, match="fixed shape"):
        tracker.track(FRAME)
    assert tracker._roi_crop._pending is None
    tracker.model.reject_size = None
    tracker.model.callbacks.clear()
    with pytest.raises(RuntimeError, match="tọa độ gốc"):
        tracker.track(FRAME)


def test_full_frame_clahe_before_crop(tracker):
    dark = np.full_like(FRAME, 10)
    dark[44:157, 68:193] = 120
    original = dark.copy()
    processed = tracker.preprocess_lowlight(dark)
    tracker.track(dark)
    assert tracker.last_lowlight_applied
    assert np.array_equal(tracker.model.inputs[-1][0], processed[44:157, 68:193])
    assert np.array_equal(dark, original)


def test_edge_roi_stops_before_saving_when_crop_covers_full_frame(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr("tracking.tracker.YOLO", Detector)
    monkeypatch.setattr(main.cv2, "imread", lambda path: FRAME.copy())
    source, config = tmp_path / "frame.jpg", tmp_path / "roi.json"
    source.touch()
    config.write_text(json.dumps({"resolution": [400, 200],
                                  "polygons": [[[0, 0], [399, 0], [399, 199], [0, 199]]]}), encoding="utf8")
    with pytest.raises(SystemExit) as exc:
        main.main(["--edge-roi", "--headless", "--source", str(source), "--config", str(config),
                   "--db", str(tmp_path / "case.db"), "--evidence-dir", str(tmp_path / "ev")])
    assert exc.value.code == 2 and "không cắt được ảnh" in capsys.readouterr().err
    assert not list((tmp_path / "ev").rglob("*.jpg"))


def test_yaml_legacy_cli_override_and_guard(monkeypatch, tmp_path):
    path = tmp_path / "legacy.yaml"
    path.write_text("detector: {imgsz: 640}", encoding="utf8")
    cfg = load_settings(path)
    assert cfg["enhancements"]["roi_crop"] == {"enabled": False, "padding_ratio": 0.08}
    monkeypatch.setattr("tracking.tracker.YOLO", Detector)
    monkeypatch.setattr(main, "load_settings", lambda: cfg)
    results = []
    monkeypatch.setattr(main, "run_monitor_mode", lambda args: results.append(main.settings_for_cli(args)))
    main.main(["--roi-crop"])
    assert results[-1]["enhancements"]["roi_crop"]["enabled"]
    assert not cfg["enhancements"]["roi_crop"]["enabled"]
    cfg["enhancements"]["roi_crop"].update(enabled=True, padding_ratio=0.1)
    main.main(["--no-roi-crop"])
    assert not results[-1]["enhancements"]["roi_crop"]["enabled"]
    for allowed in (True, False):
        tr = build_tracker_from_settings(cfg, roi_polygons=[ROI], allow_roi_crop=allowed)
        tr.track(FRAME)
        meta = pipeline_metadata(tr, build_checker_from_settings(cfg), build_verifier_from_settings(cfg), 2)
        assert meta["roi_crop_enabled"] is allowed and meta["roi_crop_padding_ratio"] == 0.1
        assert tr.last_roi_crop == ((60, 40, 201, 161) if allowed else None)


@pytest.mark.parametrize("requested,has_roi,active", [
    (False, True, False), (True, True, True), (True, False, False),
])
def test_dashboard_reports_actual_crop_per_tab(tmp_path, monkeypatch, requested, has_roi, active):
    from dashboard import web_app as web

    cfg = with_overrides(load_settings(), roi_crop=requested)
    monkeypatch.chdir(tmp_path)
    for directory in ("configs", "models", "data/videos"):
        (tmp_path / directory).mkdir(parents=True)
    (tmp_path / "data/videos/clip.mp4").touch()
    (tmp_path / "models/best.onnx").touch()
    if has_roi:
        from roi.source import FileROI
        from roi.storage import write_roi
        clip = FileROI.open("data/videos/clip.mp4")
        write_roi(clip.local, [ROI], 400, 200, "clip", source_sha256=clip.digest)
    monkeypatch.setattr("tracking.tracker.YOLO", Detector)
    capture = Mock()
    capture.get.return_value = 24
    capture.read.side_effect = [(True, FRAME.copy()), (False, None), (False, None)]
    monkeypatch.setattr(web.cv2, "VideoCapture", lambda _: capture)
    monkeypatch.setattr(web, "_ACTIVE_STREAM_TOKENS", {})
    monkeypatch.setattr(web, "_STREAM_TELEMETRY", {})
    seen = []

    def inspect_frame(_chunk):
        # Một tab khác vừa cập nhật số liệu của cùng video.
        web._STREAM_TELEMETRY["clip.mp4"] = {"token": 2, "video": "clip.mp4"}
        poll = Mock(path="/api/stream/telemetry?video=clip.mp4&sid=first", wfile=BytesIO())
        web.DashboardHandler.do_GET(poll)
        seen.append(json.loads(poll.wfile.getvalue()))

    handler = Mock()
    handler.wfile.write.side_effect = inspect_frame
    web.DashboardHandler.stream_ai_video(handler, "clip.mp4", 1, session_id="first", cfg=cfg,
                                         overlay=False, save_evidence=False)
    assert len(seen) == 1 and seen[0]["token"] == 1
    assert seen[0]["roi_crop_active"] is active
    assert set(web._STREAM_TELEMETRY) == {"clip.mp4"}
    assert not web._ACTIVE_STREAM_TOKENS
