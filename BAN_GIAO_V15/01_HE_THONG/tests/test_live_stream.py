"""Luồng giả lập có điều khiển. Không mở camera hay kết nối mạng."""
from queue import Queue
from threading import Event, Thread, get_ident
from types import SimpleNamespace
from unittest.mock import Mock

import cv2
import numpy as np
import pytest

import camera
import camera.stream_reader as streams
import main
import utils
from camera import StreamReader


def frame(value=1, size=(24, 32)):
    return np.full((*size, 3), value, dtype=np.uint8)


class Capture:
    """Mỗi phần tử trong hàng đợi tương ứng một lần read thật của backend."""

    def __init__(self, *frames, fps=24.0, opened=True):
        self.queue = Queue()
        for item in frames:
            self.queue.put(item)
        self.opened = opened
        self.fps = fps
        self.released = Event()
        self.read_thread = self.release_thread = None
        self.release_count = 0
        self.reading = self.closed_during_read = False

    def isOpened(self):
        return self.opened

    def get(self, prop):
        return {cv2.CAP_PROP_FRAME_WIDTH: 32, cv2.CAP_PROP_FRAME_HEIGHT: 24,
                cv2.CAP_PROP_FPS: self.fps}[prop]

    def read(self):
        self.read_thread = get_ident()
        self.reading = True
        try:
            item = self.queue.get(timeout=5)
            if isinstance(item, Exception):
                raise item
            return item is not None, item
        finally:
            self.reading = False

    def release(self):
        self.closed_during_read |= self.reading
        self.release_count += 1
        self.release_thread = get_ident()
        self.released.set()


@pytest.fixture
def live(monkeypatch):
    readers, backends = [], []
    clock = SimpleNamespace(now=100.0)
    monkeypatch.setattr(streams, "time", SimpleNamespace(monotonic=lambda: clock.now))
    monkeypatch.setattr(StreamReader, "JOIN_SECONDS", 0.02)
    monkeypatch.setattr(StreamReader, "WAIT_SECONDS", 0.005)

    def connect(*caps, source=0, delay=0.0, retries=1):
        backends.extend(caps)
        factory = Mock(side_effect=caps)
        monkeypatch.setattr(cv2, "VideoCapture", factory)
        reader = StreamReader(source, reconnect_delay=delay, max_retries=retries)
        readers.append(reader)
        return reader, clock, factory

    yield connect
    for cap in backends:
        cap.queue.put(None)
    for reader in readers:
        reader.release()
        for worker in reader._workers:
            worker.join(timeout=1)
            assert not worker.is_alive()


@pytest.mark.parametrize("source", [0, "0", "rtsp://local.invalid/live"])
def test_one_sequence_never_replayed(live, source):
    reader, clock, factory = live(Capture(frame()), source=source)
    assert reader.is_live_stream and reader.read()[0]
    assert reader.captured_at == 100.0
    for _ in range(21):
        clock.now += 0.17
        assert reader.read() == (False, None)
        assert reader.status == "waiting" and reader.pending
    assert reader.captured_at == 100.0
    factory.assert_called_once()


@pytest.mark.parametrize("reported,estimated", [(24., False), (0., True), (float("nan"), True)])
def test_live_distinguishes_nominal_fps_from_fallback(live, reported, estimated):
    reader, _, _ = live(Capture(frame(), fps=reported))
    assert reader.read()[0] and reader.fps == 24.
    assert reader.fps_estimated is estimated


def test_identical_pixels_are_valid_new_observations(live):
    image = frame()
    cap = Capture(image)
    reader, clock, _ = live(cap)
    assert reader.read()[0]
    clock.now += 0.125
    cap.queue.put(image.copy())
    with reader._ready:
        assert reader._ready.wait_for(lambda: reader._frame_seq == 2, timeout=1)
    clock.now += 0.2  # Dữ liệu chờ consumer. Mốc được lấy lúc đọc, trước khi xử lý.
    assert np.array_equal(reader.read()[1], image)
    assert reader.captured_at == 100.125 and not reader.discontinuity


def test_drop_old_unconsumed_frame_then_deliver_latest(live):
    cap = Capture(frame(1))
    reader, clock, _ = live(cap)
    clock.now += 0.8
    assert reader.read() == (False, None) and reader.pending
    cap.queue.put(frame(2))
    cap.queue.put(frame(3))
    with reader._ready:
        assert reader._ready.wait_for(lambda: reader._frame_seq == 3, timeout=1)
    assert reader.read()[1][0, 0, 0] == 3
    assert reader.read() == (False, None)


@pytest.mark.parametrize("delay,size", [(3.1, (24, 32)), (0.1, (48, 64))])
def test_gap_or_resolution_change_breaks_continuity_without_reconnect(live, delay, size):
    cap = Capture(frame())
    reader, clock, factory = live(cap)
    assert reader.read()[0]
    clock.now += delay
    cap.queue.put(frame(size=size))
    with reader._ready:
        assert reader._ready.wait_for(lambda: reader._frame_seq == 2, timeout=1)
    assert reader.read()[0] and reader.discontinuity
    assert (reader.height, reader.width) == size
    factory.assert_called_once()


def test_stuck_worker_cannot_publish_after_new_session(live):
    old, new = Capture(frame(1)), Capture(frame(2), fps=30)
    reader, clock, factory = live(old, new)
    assert reader.read()[0]
    clock.now += reader.STALL_SECONDS
    assert reader.read() == (False, None) and reader.status == "reconnecting"
    assert reader.read()[1][0, 0, 0] == 2
    assert reader.discontinuity and reader.fps == 30
    assert not old.released.is_set()
    old.queue.put(frame(9))
    assert old.released.wait(1)
    assert old.read_thread == old.release_thread and not old.closed_during_read
    assert not new.released.is_set()
    assert reader.read() == (False, None) and reader.status == "waiting"
    assert factory.call_count == 2


@pytest.mark.parametrize("failure", [None, cv2.error("capture failed")])
def test_short_reconnect_resets_even_when_frame_interval_is_small(live, failure):
    old, new = Capture(frame(1), failure), Capture(frame(2))
    reader, clock, _ = live(old, new)
    assert old.released.wait(1)
    assert reader.read()[0]
    clock.now += 0.01
    assert reader.read() == (False, None) and reader.status == "reconnecting"
    assert reader.read()[1][0, 0, 0] == 2
    assert reader.discontinuity and reader.captured_at == clock.now
    assert reader.read() == (False, None) and not reader.discontinuity


def test_two_stuck_backends_bound_workers_and_fail_closed(live, monkeypatch):
    monkeypatch.setattr(StreamReader, "START_SECONDS", 0.05)
    first, second = Capture(), Capture()
    reader, _, factory = live(first, second, retries=4)
    assert reader.read() == (False, None) and reader.status == "failed"
    assert reader.read() == (False, None) and not reader.pending
    assert factory.call_count == 2
    assert not first.released.is_set() and not second.released.is_set()


def test_release_during_read_is_idempotent(live):
    cap = Capture(frame())
    reader, _, _ = live(cap)
    assert reader.read()[0]
    reader.release()
    reader.release()
    assert not cap.released.is_set()
    cap.queue.put(frame(4))
    assert cap.released.wait(1)
    assert cap.release_count == 1 and not cap.closed_during_read
    assert reader.read() == (False, None) and not reader.pending


def test_retries_end_after_configured_count(live):
    caps = [Capture(opened=False) for _ in range(3)]
    reader, _, factory = live(*caps, retries=2)
    assert reader.read() == (False, None) and reader.status == "failed"
    assert reader.read() == (False, None)
    assert factory.call_count == 3
    assert all(c.released.wait(1) and c.release_count == 1 for c in caps)


def test_release_cancels_infinite_backoff(live, monkeypatch):
    reader, _, factory = live(Capture(opened=False), delay=30, retries=0)
    waiting = Event()
    wait = reader._closed.wait

    def signal_and_wait(delay):
        waiting.set()
        return wait(delay)

    monkeypatch.setattr(reader._closed, "wait", signal_and_wait)
    consumer = Thread(target=reader.read, daemon=True)
    consumer.start()
    assert waiting.wait(1)
    reader.release()
    consumer.join(1)
    assert not consumer.is_alive() and reader.status == "closed"
    factory.assert_called_once()


def test_monitor_wait_and_reset_before_next_inference(monkeypatch, tmp_path):
    events = iter([(100.0, False), (None, False), (100.1, False),
                   (100.2, True), (100.3, False), (100.4, False), (100.5, False)])
    reader = Mock(is_live_stream=True, looped=False, fps=24, width=1280, height=720)

    def read():
        ts, reader.discontinuity = next(events)
        reader.pending = ts is None
        reader.status = "waiting" if reader.pending else "frame"
        if reader.pending:
            return False, None
        reader.captured_at = ts
        if reader.discontinuity:
            reader.fps = 30
        return True, frame(size=(720, 1280))

    reader.read.side_effect = read
    tracker = Mock(model_path="models/best.onnx", imgsz=640, device="cpu", spatial_adaptive=False,
                   conf_threshold=0.25, activation_conf=0.22, retention_conf=0.08)
    verifier = Mock(confirm_seconds=3.0, cooldown_seconds=60.0, confirm_frames=20, unresolved_alerts=0)
    tracker.track.return_value = verifier.process_frame.return_value = []
    monkeypatch.setattr(camera, "StreamReader", lambda **kw: reader)
    monkeypatch.setattr(utils, "build_tracker_from_settings", lambda *a, **kw: tracker)
    monkeypatch.setattr(utils, "build_verifier_from_settings", lambda *a, **kw: verifier)
    main.main(["--source", "0", "--config", "configs/roi_video_test.json", "--headless",
               "--max-frames", "6", "--skip-frames", "2", "--db", str(tmp_path / "case.db"),
               "--evidence-dir", str(tmp_path / "images")])
    calls = verifier.process_frame.call_args_list
    assert [c.kwargs["current_timestamp"] for c in calls] == [100.0, 100.2, 100.5]
    assert reader.read.call_count == 7 and tracker.track.call_count == 3
    tracker.reset.assert_called_once()
    verifier.reset.assert_called_once()
    assert [c.args[0] for c in verifier.adapt_to_effective_fps.call_args_list] == [8, 10]
    assert [c[0] for c in verifier.method_calls] == [
        "adapt_to_effective_fps", "process_frame", "reset", "adapt_to_effective_fps",
        "process_frame", "process_frame",
    ]
    reader.release.assert_called_once()


def test_static_scene_can_confirm_from_distinct_captures(live):
    cfg = main.load_settings()
    verifier = utils.build_verifier_from_settings(cfg, source_fps=8)
    checker = utils.build_checker_from_settings(cfg)
    cap = Capture(frame())
    reader, clock, _ = live(cap)
    polygon = [[(0, 0), (500, 0), (500, 500), (0, 500)]]
    detections = [{"track_id": 1, "box": [100, 100, 200, 250], "conf": 0.9}]
    alerts = []
    for i in range(26):
        if i:
            clock.now += 0.125
            cap.queue.put(frame())
            with reader._ready:
                assert reader._ready.wait_for(lambda: reader._frame_seq == i + 1, timeout=1)
        assert reader.read()[0] and not reader.discontinuity
        result = verifier.process_frame(detections, checker, polygon, current_timestamp=reader.captured_at)
        if result[0]["is_new_alert"]:
            alerts.append((i, result[0]["violation_seconds"]))
    assert alerts == [(24, 3.0)]


def test_local_video_loop_is_still_sequential(monkeypatch):
    cap = Capture(frame(1), frame(2), None, frame(1))
    cap.set = Mock()
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: cap)
    reader = StreamReader("data/videos/video test.mp4", loop=True)
    try:
        assert not reader.is_live_stream
        assert [reader.read()[1][0, 0, 0] for _ in range(2)] == [1, 2]
        assert not reader.looped
        assert reader.read()[1][0, 0, 0] == 1 and reader.looped
        cap.set.assert_called_once_with(cv2.CAP_PROP_POS_FRAMES, 0)
    finally:
        reader.release()
    assert cap.release_count == 1


def test_benchmark_uses_capture_time_and_ignores_waits(monkeypatch):
    from evaluation import benchmark
    from tracking import tracker as tracker_module

    reader = Mock(is_live_stream=True, fps=24, width=1280, height=720)
    events = iter([10, 11, 12, 13, None, 14])

    def read():
        ts = next(events)
        reader.pending = ts is None
        reader.discontinuity = ts == 14
        reader.captured_at = ts
        return (False, None) if reader.pending else (True, frame(size=(720, 1280)))

    reader.read.side_effect = read
    monkeypatch.setattr(benchmark, "StreamReader", lambda *a, **kw: reader)
    model = SimpleNamespace(names={0: "sign"}, predictor=None)
    monkeypatch.setattr(tracker_module, "YOLO", lambda path: model)
    cfg = main.load_settings()
    tracker = utils.build_tracker_from_settings(cfg)
    tracker.track = Mock(return_value=[])
    verifier = utils.build_verifier_from_settings(cfg)
    verifier.process_frame = Mock(wraps=verifier.process_frame)
    verifier.reset = Mock(wraps=verifier.reset)
    monkeypatch.setattr(benchmark, "build_tracker_from_settings", lambda *a, **kw: tracker)
    monkeypatch.setattr(benchmark, "build_verifier_from_settings", lambda *a, **kw: verifier)
    bench = benchmark.SystemBenchmark(source="0", config_path="configs/roi_video_test.json", num_frames=2)
    result = bench.run_benchmark(verbose=False)
    assert result["source_info"]["frames_evaluated"] == 2
    assert [c.kwargs["current_timestamp"] for c in verifier.process_frame.call_args_list] == [13, 14]
    assert verifier.reset.call_count >= 2
    reader.release.assert_called_once()


def _publish(reader, cap, clock, tick):
    clock.now = 100.0 + tick / 24.0
    with reader._ready:
        seq = reader._frame_seq
        cap.queue.put(frame(tick % 256))
        assert reader._ready.wait_for(lambda: reader._frame_seq > seq, timeout=1)


@pytest.mark.parametrize("busy_frames", [16, 18, 21])
def test_busy_consumer_does_not_break_healthy_capture(live, busy_frames):
    # 24 FPS, AI hoặc ghi JPEG chiếm 0,667–0,875 s giữa hai lần đọc.
    cap = Capture(frame())
    reader, clock, factory = live(cap)
    assert reader.read()[0]
    for tick in range(1, busy_frames + 1):
        _publish(reader, cap, clock, tick)
    assert reader.read()[1][0, 0, 0] == busy_frames
    assert not reader.discontinuity
    assert reader.read() == (False, None)
    factory.assert_called_once()


def test_capture_gap_survives_overwritten_frames_and_is_consumed_once(live):
    cap = Capture(frame())
    reader, clock, _ = live(cap)
    assert reader.read()[0]
    # Camera thực sự mất 0,75 s, rồi cấp nhanh ba ảnh trước khi AI đọc lại.
    for tick in (18, 19, 20, 21):
        _publish(reader, cap, clock, tick)
    assert reader.read()[1][0, 0, 0] == 21 and reader.discontinuity
    _publish(reader, cap, clock, 22)
    assert reader.read()[0] and not reader.discontinuity

@pytest.mark.parametrize("tick_count", [16, 21])
def test_edge_stride_survives_slow_inference_and_evidence_writes(live, tick_count):
    # Mỗi vòng suy luận mô phỏng chi phí xử lý, sau đó bỏ qua 11 ảnh đã nhận.
    cap = Capture(frame())
    reader, clock, _ = live(cap)
    cfg = main.load_settings()
    v = utils.build_verifier_from_settings(cfg, source_fps=2)
    checker = utils.build_checker_from_settings(cfg)
    detections = [{"track_id": 1, "box": (100, 100, 200, 250), "conf": 0.9}]
    roi = [[(0, 0), (500, 0), (500, 500), (0, 500)]]
    tick = 0
    alerts = []
    for step in range(12 * 8 + 1):
        if step:
            cost = tick_count if (step - 1) % 12 == 0 else 1
            for _ in range(cost):
                tick += 1
                _publish(reader, cap, clock, tick)
        assert reader.read()[0] and not reader.discontinuity
        if step % 12 == 0:
            obj = v.process_frame(detections, checker, roi, current_timestamp=reader.captured_at)[0]
            if obj["is_new_alert"]:
                alerts.append((step, obj["violation_seconds"]))
    assert alerts == [(72, 3.0)]
