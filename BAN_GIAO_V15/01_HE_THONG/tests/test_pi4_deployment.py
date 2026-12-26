"""Hồi quy Pi 4 trên máy phát triển. Không cần camera, systemd, mạng hay quyền root."""
from types import SimpleNamespace
from unittest.mock import Mock
import json
from pathlib import Path
import subprocess

import cv2
import numpy as np
import pytest

from deploy.pi4 import benchmark_pi4 as bench, pi_runtime as runtime, run_pi4 as entry
from deploy.pi4.prepare_loop import prepare
from utils.config_loader import load_settings


@pytest.mark.parametrize("model,arch,bits,expected", [
    ("Raspberry Pi 4 Model B Rev 1.5", "aarch64", 8, True),
    ("Raspberry Pi 4 Model B", "arm64", 8, True),
    ("Raspberry Pi 5 Model B Rev 1.0", "aarch64", 8, False),
    ("Raspberry Pi 400 Rev 1.0", "arm64", 8, False),
    ("Raspberry Pi 4 Model B Rev 1.1", "aarch64", 4, False),
    ("Raspberry Pi 4 Model B", "x86_64", 8, False),
    ("", "aarch64", 8, False),
])
def test_host(monkeypatch, model, arch, bits, expected):
    monkeypatch.setattr(runtime.platform, "system", lambda: "Linux")
    monkeypatch.setattr(runtime.platform, "machine", lambda: arch)
    monkeypatch.setattr(runtime.struct, "calcsize", lambda _: bits)
    assert runtime.is_raspberry_pi_host(model) is expected


def test_non_pi_has_no_fake_temperature_or_flags(monkeypatch):
    monkeypatch.setattr(runtime, "vcgencmd", Mock(side_effect=AssertionError))
    log = runtime.ResourceLog(False)
    log.take(2, 20, 4)
    log.take(5, 50, 10)
    log.take(6, 60, 12, final=True)
    stats = log.summary()
    assert stats["throttled_nonzero"] is None and stats["soc_temp_peak_c"] is None
    assert len(stats["samples"]) == 3


def test_midrun_throttling_and_temperature_are_not_lost(monkeypatch):
    flags = iter(["0x0", "0x50005", "0x0"])
    temps = iter([None, 79.5, 62.0])
    monkeypatch.setattr(runtime, "read_throttled_hex", lambda: next(flags))
    monkeypatch.setattr(runtime, "read_soc_temp_c", lambda: next(temps))
    log = runtime.ResourceLog(True)
    log.take(6, 140, 11)
    log.take(7, 164, 13, final=True)
    report = log.summary()
    assert report["throttled_nonzero"] is True
    assert report["soc_temp_peak_c"] == 79.5 and report["throttled_after"] == "0x0"


def test_missing_command_is_unknown(monkeypatch):
    monkeypatch.setattr(runtime.subprocess, "run", Mock(side_effect=subprocess.TimeoutExpired("cmd", 1)))
    assert runtime.read_throttled_hex() is None
    monkeypatch.setattr(runtime, "vcgencmd", lambda _: "throttled=not_a_hex")
    assert runtime.read_throttled_hex() is None


def test_rate_uses_observed_hz_source_fps_p95_and_warmup():
    report = bench.rate_metrics(300, 30, 12, 30, 9, [900] + [10]*29, False)
    assert report["target_infer_hz"] == 3 and report["actual_infer_hz"] == 2.5
    assert report["inferred_frames_measured"] == 29
    assert report["first_infer_ms"] == 900 and report["infer_latency_p95_ms"] == 10
    assert not report["meets_file_rate"]
    spikes = bench.rate_metrics(300, 30, 10, 30, 9, [10]*26 + [600]*4, False)
    assert spikes["infer_latency_mean_ms"] < spikes["budget_ms_per_infer"]
    assert not spikes["meets_file_rate"]
    assert bench.rate_metrics(1, 1, .1, 24, 11, [50], False)["meets_file_rate"] is None


def test_no_fallback_to_pt_and_no_other_provider(tmp_path):
    cfg = load_settings()
    cfg["detector"]["onnx_path"] = str(tmp_path / "no.onnx")
    with pytest.raises(ValueError):
        runtime.cpu_model(cfg)
    tracker = Mock()
    tracker.model.predictor.model.backend.session.get_providers.return_value = ["TestProvider"]
    with pytest.raises(RuntimeError):
        runtime.cpu_providers(tracker)


def test_units_use_yaml_without_fixed_pin_or_camera():
    cfg = load_settings()
    cfg["performance"]["pi4_frame_skip"] = 7
    for mode in ("monitor", "dashboard"):
        unit = Path(f"deploy/pi4/surveillance-{mode}.service").read_text(encoding="utf-8")
        assert "DASHBOARD_OFFICER_PIN" not in unit and "rtsp://" not in unit
        assert "Restart=on-failure" in unit and "--skip-frames" not in unit
        assert f"run_pi4.py {mode}" in unit
        if mode == "monitor":
            assert "LoadCredential=camera.json:" in unit
            assert "StartLimitIntervalSec" in unit.split("[Service]")[0]
    for mode in ("demo", "dashboard"):
        argv = entry.app_args(mode, cfg)
        assert argv[argv.index("--skip-frames")+1] == "7"
        assert argv[argv.index("--model")+1] == cfg["detector"]["onnx_path"]


def test_live_camera_file_preserves_reserved_characters_and_rejects_demo(tmp_path):
    path = tmp_path / "source.json"
    uri = "rtsp://user:demo%26demo@localhost:8554/a?x=1&b=2"
    path.write_text(json.dumps({"source": uri, "roi": entry.ROI}))
    args = entry.app_args("monitor", load_settings(), path)
    assert args[args.index("--source")+1] == uri
    path.write_text(json.dumps({"source": entry.CLIP, "roi": entry.ROI}))
    with pytest.raises(ValueError):
        entry.read_camera(path)


def test_validation_detects_missing_evidence(tmp_path):
    db = entry.ViolationDatabase(str(tmp_path / "case.db"))
    saver = entry.build_evidence_from_settings(load_settings(), base_dir=str(tmp_path))
    recorder = entry.EvidenceRecorder(db, saver, "test")
    item = {"track_id": 3, "box": [2, 2, 52, 50], "conf": .8, "spatial_res": {"overlap_pct": 55}}
    assert recorder.record(item, np.zeros((60, 60, 3), dtype=np.uint8))
    assert runtime.verify_records(db, 1)["decoded_images"] == 3
    path = Path(db.get_violations()[0]["crop_image_path"])
    path.write_bytes(b"broken")
    with pytest.raises(RuntimeError, match="không đọc"):
        runtime.verify_records(db, 1)


@pytest.mark.parametrize("args", [["--duration", "0"], ["--duration", "2", "--max-frames", "1"],
                                  ["--max-frames", "-1"]])
def test_invalid_limits_rejected(args):
    with pytest.raises(SystemExit) as exc:
        bench.main(args)
    assert exc.value.code == 2


def test_does_not_replace_existing_output(tmp_path, monkeypatch):
    monkeypatch.chdir(bench.ROOT)
    report = tmp_path / "pi4_hardware_benchmark.json"
    report.write_text("previous")
    with pytest.raises(SystemExit):
        bench.main(["--out-dir", str(tmp_path)])
    assert report.read_text() == "previous"
    with pytest.raises(FileExistsError):
        prepare(Path(entry.CLIP), report, 5, "ffmpeg")


def test_duration_rewinds_without_using_real_clock(monkeypatch):
    cfg = load_settings()
    clock = SimpleNamespace(value=0.0)
    monkeypatch.setattr(bench.time, "perf_counter", lambda: clock.value)
    monkeypatch.setattr(bench.time, "sleep", lambda delay: setattr(clock, "value", clock.value + delay))
    cap = Mock()
    cap.get.side_effect = {cv2.CAP_PROP_FPS: 2, cv2.CAP_PROP_FRAME_COUNT: 2,
                           cv2.CAP_PROP_FRAME_WIDTH: 1280, cv2.CAP_PROP_FRAME_HEIGHT: 720}.get
    cap.read.return_value = (True, np.zeros((720, 1280, 3), dtype=np.uint8))
    monkeypatch.setattr(bench.cv2, "VideoCapture", lambda _: cap)
    tracker = Mock(last_infer_imgsz=640)
    tracker.track.return_value = []
    monkeypatch.setattr(bench, "build_tracker_from_settings", lambda *a, **kw: tracker)
    monkeypatch.setattr(bench, "pipeline_metadata", lambda *a: {})
    monkeypatch.setattr(bench, "cpu_providers", lambda *a: ["CPUExecutionProvider"])
    report = bench.benchmark_profile(entry.CLIP, entry.ROI, "model.onnx", cfg, "test", 640, 1, duration=3)
    assert report["frames_processed"] == 6 and report["inference_count"] == 3
    assert report["elapsed_sec"] == 3 and report["rewinds"] == 2
    cap.release.assert_called_once()


def test_camera_needs_roi_resolution(tmp_path):
    config = tmp_path / "roi.json"
    config.write_text(json.dumps({"polygons": [[[1, 1], [80, 10], [20, 80]]]}))
    camera = tmp_path / "camera.json"
    camera.write_text(json.dumps({"source": "0", "roi": str(config)}))
    with pytest.raises(ValueError, match="ROI"):
        entry.read_camera(camera)


def test_service_templates_render_without_credentials(tmp_path):
    script = Path("deploy/pi4/install_services.sh").read_text(encoding="utf-8")
    renderer = script.split("<<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
    uri = "rtsp://sample:demo%26demo@localhost/video?stream=1&channel=0"
    camera = tmp_path / "camera.json"
    camera.write_text(json.dumps({"source": uri, "roi": entry.ROI}))
    import sys
    subprocess.run([sys.executable, "-B", "-", str(tmp_path), "operator", str(camera)],
                   input=renderer, text=True, encoding="utf-8", check=True)
    for mode in ("monitor", "dashboard"):
        text = (tmp_path / f"surveillance-{mode}.service").read_text(encoding="utf-8")
        assert uri not in text and 'demo%26demo' not in text
        assert "User=operator" in text and "__WORKDIR__" not in text and "__USER__" not in text
        assert 'deploy/pi4/run_pi4.py ' + mode in text
