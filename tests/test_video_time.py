"""Mục 20.4. Đồng hồ tệp, kết thúc sớm và số khung thực sự giải mã."""
import re
from types import SimpleNamespace
from unittest.mock import Mock

import cv2
import numpy as np
import pytest

import camera
import main
import utils
from utils.fps_tracker import FPSTracker, session_rates
from camera.stream_reader import StreamReader
from camera.video_file import VideoFile, VideoReadError, open_video
from dashboard import web_app as web
from evaluation import benchmark, evaluate_videos as evaluation, stress_test_synthetic as stress


NAME = "video test.mp4"
SOURCE = "data/videos/" + NAME
ROI = "configs/roi_video_test_version_b.json"


def capture(frames, declared, fps=4, pts=None):
    cap = Mock()
    cap.isOpened.return_value = True
    frame = np.zeros((180, 320, 3), np.uint8)
    index = 0

    def get(prop):
        if prop == cv2.CAP_PROP_POS_MSEC:
            return pts[index - 1] if pts else 0
        return {cv2.CAP_PROP_FPS: fps, cv2.CAP_PROP_FRAME_COUNT: declared,
                cv2.CAP_PROP_FRAME_WIDTH: 320, cv2.CAP_PROP_FRAME_HEIGHT: 180}[prop]

    def read():
        nonlocal index
        if index >= frames:
            return False, None
        index += 1
        return True, frame.copy()

    def rewind(prop, pos):
        nonlocal index
        assert (prop, pos) == (cv2.CAP_PROP_POS_FRAMES, 0)
        index = 0
        return True

    cap.get.side_effect, cap.read.side_effect, cap.set.side_effect = get, read, rewind
    return cap


@pytest.mark.parametrize("fps", [4, 24, 30000 / 1001, 144])
def test_file_fps_preserved_even_outside_camera_range(fps):
    video = VideoFile(capture(6, 6, fps))
    assert video.fps == fps and not video.fps_estimated
    for i in range(1, 7):
        assert video.read()[0]
        assert video.timestamp == pytest.approx(i / fps)
    assert not video.count_verified
    assert not video.read()[0] and video.count_verified
    assert video.metadata()["time_basis"] == "fps_fallback"


@pytest.mark.parametrize("fps", [0, -1, float("nan"), float("inf"), None])
def test_invalid_rate_is_explicitly_estimated(fps, capsys):
    video = VideoFile(capture(2, 2, fps))
    assert video.fps == 24 and video.metadata()["fps_estimated"]
    assert "ước lượng 24 FPS" in capsys.readouterr().out


@pytest.mark.parametrize("bad_pts", [1150, 980, None, float("nan")])
def test_varying_pts_then_broken_clock_continues_from_last_good_time(bad_pts):
    video = VideoFile(capture(5, 5, pts=[500, 750, 1150, bad_pts, 5000]))
    for ts in (.25, .50, .90, 1.15, 1.40):
        assert video.read()[0] and video.timestamp == pytest.approx(ts)
    assert video.metadata()["time_basis"] == "fps_fallback"
    video.rewind()
    assert video.read()[0] and video.timestamp == .25 and video.decoded == 1
    assert video.metadata()["time_basis"] == "pts"


@pytest.mark.parametrize("declared", [0, -1, float("nan"), None, 1, 1.5])
def test_missing_or_underreported_count_is_unverified(declared, capsys):
    video = VideoFile(capture(2, declared))
    assert video.read()[0] and video.read()[0] and not video.read()[0]
    assert not video.metadata()["frame_count_verified"] and video.decoded == 2
    assert "Chưa xác minh" in capsys.readouterr().out


@pytest.mark.parametrize("frames,declared", [(0, 0), (0, 5), (2, 5)])
def test_premature_end_never_loops(monkeypatch, frames, declared):
    cap = capture(frames, declared)
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: cap)
    reader = StreamReader(SOURCE, loop=True)
    try:
        for _ in range(frames):
            assert reader.read()[0]
        assert not reader.read()[0] and not reader.read()[0]
        assert reader.status == "failed" and not reader.looped
        assert f"{frames}/{declared or '?'}" in reader.error_message
        assert cap.read.call_count == frames + 1
        cap.set.assert_not_called()
    finally:
        reader.release()
    cap.release.assert_called_once()


def test_complete_loop_resets_time_and_failed_rewind_stops(monkeypatch):
    cap = capture(2, 2)
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: cap)
    reader = StreamReader(SOURCE, loop=True)
    try:
        assert reader.read()[0] and reader.read()[0]
        assert reader.read()[0] and reader.looped and reader.captured_at == .25
        assert reader.read()[0] and not reader.looped
        cap.set.side_effect = lambda *_: False
        assert not reader.read()[0] and reader.status == "failed"
        assert "tua" in reader.error_message
    finally:
        reader.release()


@pytest.mark.parametrize("opened", [False, True])
def test_open_and_decode_errors_release_capture(monkeypatch, opened):
    cap = capture(2, 2)
    cap.isOpened.return_value = opened
    cap.read.side_effect = cv2.error("decoder")
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: cap)
    with pytest.raises(VideoReadError, match="giải mã" if opened else "mở được"):
        with open_video(SOURCE) as video:
            video.read()
    cap.release.assert_called_once()


@pytest.fixture
def observations(monkeypatch):
    times = []
    tracker = Mock(model_path="models/best.onnx", imgsz=640, device="cpu", spatial_adaptive=False,
                   conf_threshold=.25, activation_conf=.22, retention_conf=.08, enable_roi_crop=False)
    tracker.track.return_value = []
    build = utils.build_verifier_from_settings

    def instrument(*args, **kwargs):
        verifier = build(*args, **kwargs)
        process = verifier.process_frame

        def observe(*a, **kw):
            times.append(kw["current_timestamp"])
            return process(*a, **kw)

        verifier.process_frame = observe
        return verifier

    for module in (utils, benchmark, evaluation, stress):
        monkeypatch.setattr(module, "build_tracker_from_settings", lambda *a, **kw: tracker)
        monkeypatch.setattr(module, "build_verifier_from_settings", instrument)
        if module is not utils:
            monkeypatch.setattr(module, "pipeline_metadata", lambda *a, **kw: dict(runtime="stub", device="cpu"))
    return times


def assert_rates(row, frames, calls):
    assert row["frames_processed"] == frames and row["inference_count"] == calls
    assert row["elapsed_sec"] > 0
    assert row["processing_fps"] == pytest.approx(frames / row["elapsed_sec"])
    assert row["inference_hz"] == pytest.approx(calls / row["elapsed_sec"])


@pytest.mark.parametrize("elapsed", [0, -1, float("inf"), float("nan")])
def test_invalid_interval_does_not_invent_rates(elapsed):
    row = session_rates(1, 1, elapsed)
    assert row["processing_fps"] == row["inference_hz"] == row["elapsed_sec"] == 0


def test_smoothed_fps_does_not_replace_session_average(monkeypatch, observations, tmp_path, capsys):
    clock = SimpleNamespace(now=0.)
    timer = SimpleNamespace(perf_counter=lambda: clock.now)
    monkeypatch.setattr(main, "time", timer)
    monkeypatch.setattr(utils.fps_tracker, "time", timer)
    reader = Mock(is_live_stream=True, looped=False, fps=24, fps_estimated=False, discontinuity=False,
                  width=320, height=180, status="frame")
    times = iter((.05, .15, .25, 1.25))

    def read():
        clock.now = reader.captured_at = next(times)
        return True, np.zeros((180, 320, 3), np.uint8)

    reader.read.side_effect = read
    reader.release.side_effect = lambda: setattr(clock, "now", 50.)
    monkeypatch.setattr(camera, "StreamReader", lambda **kw: reader)
    main.main(["--mode", "monitor", "--headless", "--source", "0", "--config", ROI,
               "--skip-frames", "2", "--max-frames", "4", "--db", str(tmp_path / "cases.db"),
               "--evidence-dir", str(tmp_path / "ev")])
    output = capsys.readouterr().out
    assert observations == [.05, 1.25]
    assert "camera trực tiếp" in output.lower() and "ESC" not in output
    assert re.search(r"FPS nguồn gần nhất\s*: 24 FPS", output)
    assert re.search(r"Thời gian đo toàn phiên\s*: 1.250000 s", output)
    assert re.search(r"Tốc độ xử lý trung bình\s*: 3.200 FPS", output)
    assert re.search(r"Tần suất suy luận AI\s*: 1.600 Hz", output)
    hud = FPSTracker()
    for clock.now in (0., .1, .2, 1.2):
        ema = hud.update()
    assert ema == pytest.approx(8.65)
    assert session_rates(3, 1, 1.2)["processing_fps"] == 2.5


@pytest.mark.parametrize("sync", [False, True])
def test_cli_loop_keeps_totals_including_wait(monkeypatch, observations, tmp_path, capsys, sync):
    cap = capture(4, 4)
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: cap)
    clock = SimpleNamespace(now=0.)
    read = cap.read.side_effect

    def advance(seconds):
        clock.now += seconds

    def timed_read():
        advance(.01)
        return read()

    cap.read.side_effect = timed_read
    monkeypatch.setattr(main, "time", SimpleNamespace(perf_counter=lambda: clock.now, sleep=advance))
    main.main(["--mode", "monitor", "--source", SOURCE, "--headless", "--loop",
               "--sync-fps" if sync else "--no-sync", "--target-fps", "4",
               "--skip-frames", "2", "--max-frames", "6", "--db", str(tmp_path / "cases.db"),
               "--evidence-dir", str(tmp_path / "ev")])
    output = capsys.readouterr().out
    assert observations == [.25, 1, .25]  # khung 1, 4 rồi 1 ở lượt thứ hai
    assert ("Đồng bộ" if sync else "Không khóa nhịp") in output
    assert clock.now == pytest.approx(1.26 if sync else .07)
    assert f"{6/clock.now:.3f} FPS" in output and f"{3/clock.now:.3f} Hz" in output


def monitor(tmp_path, *args):
    main.main(["--mode", "monitor", "--source", SOURCE, "--headless", "--no-sync",
               "--db", str(tmp_path / "cases.db"), "--evidence-dir", str(tmp_path / "ev"), *args])


@pytest.mark.parametrize("declared,limit", [(8, 0), (0, 0), (18, 7)])
def test_cli_uses_source_time_and_distinguishes_frame_limit(monkeypatch, observations, capsys,
                                                         tmp_path, declared, limit):
    cap = capture(8, declared)
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: cap)
    monitor(tmp_path, "--skip-frames", "2", "--target-fps", "60", "--max-frames", str(limit))
    output = capsys.readouterr().out
    assert observations == [.25, 1, 1.75]
    assert "tệp video" in output.lower() and "24/7" not in output
    assert "ESC" not in output and "'q'" not in output
    assert ("Đã đọc hết tệp" in output) == (declared == 8)
    assert ("Chưa xác minh" in output) == (declared == 0)
    assert ("Đã đạt giới hạn" in output) == bool(limit)
    assert "Đọc thiếu" not in output
    cap.release.assert_called_once()


@pytest.mark.parametrize("key", [ord("q"), 27])
def test_quitting_player_early_is_not_a_decode_error(monkeypatch, observations, tmp_path, capsys, key):
    cap = capture(2, 9)
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: cap)
    for method in ("namedWindow", "resizeWindow", "imshow", "destroyAllWindows"):
        monkeypatch.setattr(cv2, method, Mock())
    monkeypatch.setattr(cv2, "waitKey", lambda _: key)
    main.main(["--mode", "monitor", "--source", SOURCE, "--no-sync", "--db", str(tmp_path / "cases.db"),
               "--evidence-dir", str(tmp_path / "ev")])
    output = capsys.readouterr().out
    assert observations == [.25] and "Đọc thiếu" not in output and "Đã đọc hết tệp" not in output
    assert "tệp video" in output.lower() and "24/7" not in output
    assert "'q'" in output and "ESC" in output
    cap.release.assert_called_once()


def test_cli_partial_file_fails_and_warns_on_sparse_samples(monkeypatch, observations, capsys, tmp_path):
    cap = capture(14, 20)
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: cap)
    with pytest.raises(SystemExit) as err:
        monitor(tmp_path, "--skip-frames", "11", "--loop")
    assert err.value.code == 1 and observations == [.25, 3.25]
    output = capsys.readouterr().out
    assert "14/20" in output and "Đã đọc hết tệp" not in output
    assert "3 giây, vượt ngưỡng 1.5 giây" in output
    cap.set.assert_not_called()


@pytest.mark.parametrize("declared", [9, 0])
def test_web_stops_with_diagnostic_instead_of_replaying(monkeypatch, observations, declared):
    cap = capture(4, declared)
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: cap)
    monkeypatch.setattr(web, "_STREAM_TELEMETRY", {})
    monkeypatch.setattr(web, "_ACTIVE_STREAM_TOKENS", {})
    monkeypatch.setattr(web.time, "sleep", Mock())
    handler = Mock()
    cfg = utils.load_settings()
    cfg["performance"]["frame_skip"] = 2
    web.DashboardHandler.stream_ai_video(handler, NAME, "test", overlay=False, cfg=cfg, save_evidence=False)
    status = web._STREAM_TELEMETRY[NAME]
    assert status["status"] == "stopped" and status["source_fps"] == 4
    assert status["current_frame"] == 4 and observations == [.25, 1]
    assert status["sync_playback"] and not status["fps_estimated"]
    assert_rates(status, 4, 2)
    if declared:
        assert "4/9" in status["video_error"]
    else:
        assert not status["video_error"] and "Chưa xác minh" in status["video_warning"]
    assert handler.wfile.write.call_count == 4
    handler.send_response.assert_called_once_with(200)
    cap.set.assert_not_called()
    cap.release.assert_called_once()


def test_web_counts_skipped_frames_and_rewind(monkeypatch, observations):
    cap = capture(4, 4, fps=0)
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: cap)
    monkeypatch.setattr(web, "_STREAM_TELEMETRY", {})
    monkeypatch.setattr(web, "_ACTIVE_STREAM_TOKENS", {})
    snapshots = []

    def after_frame(_delay):
        snapshots.append(web._STREAM_TELEMETRY[NAME].copy())
        if len(snapshots) == 6:
            raise VideoReadError("test stop")

    monkeypatch.setattr(web.time, "sleep", after_frame)
    cfg = utils.load_settings()
    cfg["performance"]["frame_skip"] = 2
    web.DashboardHandler.stream_ai_video(Mock(), NAME, "test", overlay=False, cfg=cfg, save_evidence=False)
    assert [s["current_frame"] for s in snapshots] == [1, 2, 3, 4, 1, 2]
    for i, calls in enumerate([1, 1, 1, 2, 3, 3]):
        assert snapshots[i]["fps_estimated"]
        assert_rates(snapshots[i], i + 1, calls)
    assert_rates(web._STREAM_TELEMETRY[NAME], 6, 3)


@pytest.mark.parametrize("actual", [2, 4])
def test_benchmark_detects_short_read_in_warmup_and_measurement(monkeypatch, observations, actual):
    cap = capture(actual, 6)
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: cap)
    with pytest.raises(VideoReadError, match=f"{actual}/6"):
        benchmark.SystemBenchmark(source=SOURCE, num_frames=6).run_benchmark(verbose=False)
    assert observations == ([] if actual < 3 else [.25, .50, .75, 1])
    cap.release.assert_called_once()


def test_coasted_boxes_cannot_extend_or_relocate_a_scored_track(monkeypatch, observations, tmp_path):
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: capture(4, 4))
    tracker = evaluation.build_tracker_from_settings()
    tracker.last_infer_imgsz = 640
    tracker.last_lowlight_applied = False
    tracker.last_roi_crop = None
    real = [90, 90, 130, 130]
    predicted = dict(track_id=3, conf=.99, box=[260, 80, 300, 120], is_coasted=True)
    tracker.track.side_effect = [
        [dict(track_id=3, conf=.75, box=real)], [predicted],
        [dict(track_id=3, conf=.5, box=real)], [predicted],
    ]
    diagnostics = {}
    result = evaluation.evaluate_single_video(SOURCE, ROI, frame_skip=0, crop_dir=str(tmp_path),
                                              diagnostics=diagnostics)
    track = result["tracks"][3]
    assert track["total_detections"] == 2
    assert track["coasted_boxes"] == 2
    assert result["inference_times"] == [.25, .5, .75, 1.]
    assert track["observed_steps"] == [0, 2]
    assert (track["first_frame"], track["last_frame"]) == (1, 3)
    assert track["conf_list"] == [.75, .5]
    assert track["overlap_list"] == pytest.approx([100, 100])
    assert track["is_spatial_viol_count"] == 2
    assert track["boxes"] == [real, real] and track["best_box"] == real
    assert track["best_conf"] == .75 and len(list(tmp_path.rglob("*.jpg"))) == 1
    assert diagnostics["observed_boxes"] == diagnostics["coasted_boxes"] == 2
    label = dict(object_id="late", approx_box_xyxy=real, appearance_time_range_sec=[.8, 1.1])
    assert evaluation.match_gt_to_tracks_robust(
        [label], result["tracks"], fps=4, inference_times=result["inference_times"]
    ) == {}


def test_coast_only_id_does_not_become_a_ground_truth_candidate(monkeypatch, observations):
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: capture(1, 1))
    tracker = evaluation.build_tracker_from_settings()
    tracker.track.return_value = [dict(track_id=7, box=[90, 90, 130, 130], conf=.6, is_coasted=True)]
    result = evaluation.evaluate_single_video(SOURCE, ROI, crop_dir=None)
    assert result["tracks"] == {}
    assert result["observed_boxes"] == 0 and result["coasted_boxes"] == 1
    assert result["observation_protocol"] == "observed_only_v1"


@pytest.mark.parametrize("include_real", [True, False])
def test_benchmark_excludes_coasts_from_spatial_denominator(monkeypatch, observations, include_real):
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: capture(4, 4))
    tracker = benchmark.build_tracker_from_settings()
    box = [90, 90, 130, 130]
    objects = [dict(track_id=1, box=box, conf=.65, is_coasted=True),
               dict(track_id=2, box=[260, 80, 300, 120], conf=.7, is_coasted=True)]
    if include_real:
        objects.append(dict(track_id=3, box=box, conf=.8))
    tracker.track.return_value = objects
    bench = benchmark.SystemBenchmark(source=SOURCE, config_path=ROI, num_frames=2)
    monkeypatch.setattr(bench, "get_hardware_info", lambda: {})
    counts = bench.run_benchmark(verbose=False)["ablation_study"]
    assert counts["raw_single_frame_alerts"] == (2 if include_real else 0)
    assert counts["coasted_spatial_hits"] == 2
    assert counts["temporal_verified_alerts"] == 0
    assert counts["observation_protocol"] == "observed_only_v1"
    if not include_real:
        assert bench._count_difference(counts).startswith("N/A")


@pytest.mark.parametrize("live", [False, True])
def test_benchmark_without_samples_after_warmup_releases_reader(monkeypatch, observations, live):
    reader = Mock(is_live_stream=live, width=320, height=180, fps=4, fps_estimated=False,
                  pending=False, status="failed" if live else "eof")
    frame = np.zeros((180, 320, 3), np.uint8)
    reader.read.side_effect = [(True, frame)] * 3 + [(False, None)]
    monkeypatch.setattr(benchmark, "StreamReader", lambda *a, **kw: reader)
    job = benchmark.SystemBenchmark(source="0" if live else SOURCE, config_path=ROI, num_frames=1)
    monkeypatch.setattr(job, "get_hardware_info", lambda: {})
    with pytest.raises(VideoReadError, match="khung"):
        job.run_benchmark(verbose=False)
    assert observations == []
    reader.release.assert_called_once()


def test_benchmark_limit_after_warmup_is_intentional(monkeypatch, observations):
    cap = capture(4, 8)
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: cap)
    job = benchmark.SystemBenchmark(source=SOURCE, num_frames=3)
    monkeypatch.setattr(job, "get_hardware_info", lambda: {})
    results = job.run_benchmark(verbose=False)
    assert results["source_info"]["frames_evaluated"] == 3
    rates = results["throughput_fps"]
    assert_rates(rates, 3, 3)  # loại 3 lượt khởi động
    assert not rates["sync_playback"] and rates["fps_average"] == round(rates["processing_fps"], 1)
    assert observations == [.25, .50, .75]
    cap.release.assert_called_once()


@pytest.mark.parametrize("declared", [0, 4, 9])
def test_evaluation_uses_pts_across_skipped_frames(monkeypatch, observations, declared):
    cap = capture(4, declared, pts=[500, 750, 1150, 1400])
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: cap)
    if declared == 9:
        with pytest.raises(VideoReadError, match="4/9"):
            evaluation.evaluate_single_video(SOURCE, ROI, frame_skip=2, crop_dir=None)
    else:
        result = evaluation.evaluate_single_video(SOURCE, ROI, frame_skip=2, crop_dir=None)
        assert result["total_frames"] == 4 and result["duration_sec"] == pytest.approx(1.15)
        assert result["video_timing"]["frame_count_verified"] == bool(declared)
        assert_rates(result, 4, 2)
        assert not result["sync_playback"] and result["processing_fps"] == result["avg_fps"]
    assert observations == pytest.approx([.25, 1.15])
    cap.release.assert_called_once()


@pytest.mark.parametrize("declared", [0, 2, 4, 9])
def test_stress_counts_only_decoded_frames_or_preserves_previous_report(
        monkeypatch, tmp_path, observations, declared):
    cap = capture(4, declared)
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: cap)
    item = dict(video_id="test", video_path=SOURCE, roi_path=ROI, scenario="test",
                source_type="AI_GENERATED", sha256="test")
    monkeypatch.setattr(stress, "verified_group", lambda _: [item])
    output = tmp_path / "test.json"
    output.write_text("old", encoding="utf-8")
    monkeypatch.setattr(stress, "JSON_OUTPUT", str(output))
    monkeypatch.setattr(stress, "REPORT_OUTPUT", str(tmp_path / "report.md"))
    report = Mock()
    monkeypatch.setattr(stress, "_export_markdown_report", report)
    # Suy luận khung 1 và 4, tổng thời gian đo giả lập là 2 giây.
    clock = Mock(side_effect=[0, .1, .2, .3, .4, .5, .6, 2])
    monkeypatch.setattr(stress, "time", SimpleNamespace(perf_counter=clock, strftime=lambda *_: "test"))
    if declared == 9:
        with pytest.raises(VideoReadError, match="4/9"):
            stress.run_synthetic_stress_test()
        assert output.read_text(encoding="utf-8") == "old"
        report.assert_not_called()
    else:
        data = stress.run_synthetic_stress_test()
        row, = data["videos"]
        assert row["total_frames"] == data["aggregate"]["total_frames"] == 4
        assert row["duration_sec"] == 1 and row["throughput_fps"] == 2
        assert_rates(row, 4, 2)
        assert not row["sync_playback"] and row["inference_hz"] == 1
        assert row["video_timing"]["frame_count_verified"] == (declared == 4)
    assert observations == [.25, 1]
    cap.release.assert_called_once()
