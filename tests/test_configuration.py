"""Thứ tự ưu tiên cấu hình, kiểm tra độc lập với huấn luyện và phần cứng."""
from pathlib import Path
from unittest.mock import Mock
import runpy

import pytest
import yaml

import main
from evaluation.benchmark import SystemBenchmark
from utils.config_loader import (
    ConfigError, build_checker_from_settings, build_evidence_from_settings,
    build_tracker_from_settings, build_verifier_from_settings,
    load_settings, pipeline_metadata, resolve_model_path, with_overrides,
)


def cli_config(monkeypatch, *flags):
    result = {}
    monkeypatch.setattr(main, "run_monitor_mode", lambda args: result.update(main.settings_for_cli(args)))
    main.main(["--mode", "monitor", *flags])
    return result


def test_cli_only_overrides_provided_values(monkeypatch, tmp_path):
    cfg = with_overrides(load_settings(), imgsz=512, skip_frames=5, sync_playback=False,
                         conf=0.31, db=str(tmp_path / "custom.sqlite"), evidence_dir=str(tmp_path / "img"))
    cfg["performance"]["use_onnx"] = False
    monkeypatch.setattr(main, "load_settings", lambda: cfg)
    normal = cli_config(monkeypatch)
    assert normal == cfg
    assert resolve_model_path(normal) == "models/best.pt"
    edge = cli_config(monkeypatch, "--edge")
    assert resolve_model_path(edge) == "models/best.onnx"
    assert edge["performance"]["frame_skip"] == 5
    assert edge["detector"]["imgsz"] == 512
    assert edge["performance"]["sync_playback"] is True
    cli = cli_config(monkeypatch, "--edge", "--model", "models/best.pt", "--skip-frames", "0",
                     "--no-sync", "--db", "other.db", "--evidence-dir", "private", "--conf", "0",
                     "--overlap", "0", "--cooldown", "0", "--min-avg-conf", "0", "--allow-moving")
    assert resolve_model_path(cli) == "models/best.pt"
    assert cli["performance"]["frame_skip"] == 0 and not cli["performance"]["sync_playback"]
    assert cli["detector"]["conf_threshold"] == cli["spatial"]["overlap_threshold"] == 0
    assert cli["temporal"]["cooldown_seconds"] == cli["temporal"]["min_avg_confidence"] == 0
    assert not cli["enhancements"]["motion_filter"]["enabled"]
    assert cli["database"]["db_path"] == "other.db" and cli["evidence"]["base_dir"] == "private"
    assert cfg["performance"]["frame_skip"] == 5 and not cfg["performance"]["use_onnx"]


def test_edge_roi_is_opt_in_and_uses_pi4_stride(monkeypatch):
    cfg = with_overrides(load_settings(), skip_frames=4, sync_playback=False)
    cfg["performance"].update(use_onnx=False, pi4_frame_skip=7)
    monkeypatch.setattr(main, "load_settings", lambda: cfg)
    profile = cli_config(monkeypatch, "--edge-roi")
    manual = cli_config(monkeypatch, "--edge", "--roi-crop", "--skip-frames", "7")
    assert profile == manual
    assert profile["enhancements"]["roi_crop"]["enabled"]
    assert profile["performance"]["frame_skip"] == 7 and profile["performance"]["sync_playback"]
    assert resolve_model_path(profile) == cfg["detector"]["onnx_path"]
    explicit = cli_config(monkeypatch, "--edge-roi", "--no-sync", "--skip-frames", "0")
    assert explicit["performance"]["frame_skip"] == 0 and not explicit["performance"]["sync_playback"]
    assert not cfg["enhancements"]["roi_crop"]["enabled"] and cfg["performance"]["frame_skip"] == 4
    assert cli_config(monkeypatch) == cfg


@pytest.mark.parametrize("options", [
    ["--no-roi-crop"], ["--mode", "dashboard"], ["--mode", "benchmark"], ["--mode", "roi"],
    ["--model", "models/best.pt"],
])
def test_edge_roi_rejects_incompatible_options(monkeypatch, options):
    with pytest.raises(SystemExit) as exc:
        cli_config(monkeypatch, "--edge-roi", *options)
    assert exc.value.code == 2


def test_edge_roi_missing_onnx_does_not_fall_back_to_pt(monkeypatch, tmp_path):
    cfg = load_settings()
    cfg["detector"]["onnx_path"] = str(tmp_path / "missing.onnx")
    monkeypatch.setattr(main, "load_settings", lambda: cfg)
    with pytest.raises(SystemExit) as exc:
        cli_config(monkeypatch, "--edge-roi")
    assert exc.value.code == 2


@pytest.mark.parametrize("use_fallback", [True, False])
def test_edge_roi_requires_source_roi_and_resolution(tmp_path, use_fallback, capsys):
    video = tmp_path / "unrelated_file.mp4"
    video.touch()
    roi = tmp_path / "no_resolution.json"
    roi.write_text('{"polygons": [[[1,2],[10,2],[5,10]]]}', encoding="utf8")
    options = [] if use_fallback else ["--config", str(roi)]
    db = tmp_path / "case.db"
    with pytest.raises(SystemExit) as exc:
        main.main(["--edge-roi", "--headless", "--db", str(db), "--source", str(video), *options])
    assert exc.value.code == 2 and not db.exists()
    assert "--edge-roi" in capsys.readouterr().err


def test_model_selection_and_local_fallback(tmp_path):
    cfg = load_settings()
    pt, onnx = tmp_path / "choice.pt", tmp_path / "choice.onnx"
    pt.touch()
    cfg["detector"].update(model_path=str(pt), onnx_path=str(onnx))
    assert resolve_model_path(cfg) == str(pt)
    with pytest.raises(ConfigError):
        resolve_model_path(cfg, str(onnx))
    onnx.touch()
    assert resolve_model_path(cfg) == str(onnx)
    assert resolve_model_path(cfg, str(pt), prefer_onnx=True) == str(pt)
    assert SystemBenchmark(cfg=cfg).model_path == str(onnx)
    assert SystemBenchmark(cfg=cfg, model_path=str(pt)).model_path == str(pt)


@pytest.mark.parametrize("content", [
    "[]", "detector: [640]", "performance: {frame_skip: -1}", "performance: {frame_skip: 1.5}",
    "performance: {use_onnx: 'false'}", "performance: {target_fps: 0}",
    "temporal: {confirm_seconds: .nan}", "detector: {imgsz: 0}", "spatial: {overlap_threshold: 1.1}",
    "detector: {conf_threshold: true}", "database: {db_path: ''}",
    "enhancements: {zero_retraining: {multiscale_interval: 0}}",
    "enhancements: {roi_crop: {enabled: 'false'}}",
    "enhancements: {roi_crop: {padding_ratio: -0.01}}",
    "enhancements: {roi_crop: {padding_ratio: 1.1}}",
    "enhancements: {roi_crop: {padding_ratio: .nan}}",
])
def test_bad_settings_fail_before_opening_camera(tmp_path, content):
    path = tmp_path / "bad.yaml"
    path.write_text(content, encoding="utf8")
    with pytest.raises(ConfigError):
        load_settings(path)


def test_authoritative_tracker_yaml_and_legacy_motion(tmp_path):
    bt = yaml.safe_load(Path("configs/bytetrack_custom.yaml").read_text(encoding="utf8"))
    bt["track_low_thresh"] = 0.09
    tracker_path = tmp_path / "tracker.yaml"
    tracker_path.write_text(yaml.safe_dump(bt), encoding="utf8")
    path = tmp_path / "my.yaml"
    path.write_text(yaml.safe_dump({
        "tracking": {"tracker_config": str(tracker_path), "track_low_thresh": 0.16},
        "temporal": {"max_displacement_pixels": 50, "min_stationary_seconds": 1.75},
        "enhancements": {"motion_filter": {"max_displacement_pixels": 42}},
    }), encoding="utf8")
    cfg = load_settings(path)
    assert cfg["tracking"]["track_low_thresh"] == 0.09
    assert cfg["enhancements"]["hysteresis_tracking"]["retention_conf"] == 0.09
    verifier = build_verifier_from_settings(cfg)
    assert verifier.max_displacement_pixels == 42 and verifier.min_stationary_seconds == 1.75
    bt["track_low_thresh"] = 0.95
    tracker_path.write_text(yaml.safe_dump(bt), encoding="utf8")
    with pytest.raises(ConfigError, match="track_low_thresh"):
        load_settings(path)


def test_metadata_uses_real_objects(monkeypatch, tmp_path):
    import tracking.tracker as module
    monkeypatch.setattr(module, "YOLO", Mock())
    cfg = with_overrides(load_settings(), imgsz=512, skip_frames=4, overlap=0.43, conf=0.33,
                         max_displacement=28, confirm_seconds=4.25, evidence_dir=str(tmp_path / "images"))
    tracker = build_tracker_from_settings(cfg)
    checker = build_checker_from_settings(cfg)
    verifier = build_verifier_from_settings(cfg)
    info = pipeline_metadata(tracker, checker, verifier, cfg["performance"]["frame_skip"])
    assert info["imgsz"] == 512 and info["frame_skip"] == 4 and info["device"] == "cpu"
    assert info["confirm_seconds"] == 4.25 and info["max_displacement_pixels"] == 28
    assert info["overlap_threshold"] == 0.43 and info["activation_conf"] == 0.33
    assert Path(build_evidence_from_settings(cfg).base_dir) == tmp_path / "images"


def test_dashboard_uses_config_for_player_and_paths(tmp_path, monkeypatch):
    from dashboard import web_app as web

    open_tab = Mock()
    monkeypatch.setattr("webbrowser.open", open_tab)
    cfg = with_overrides(load_settings(), conf=0.36, imgsz=512, skip_frames=5,
                         db=str(tmp_path / "demo.sqlite"), evidence_dir=str(tmp_path / "ảnh"))
    server, database = Mock(), Mock()
    monkeypatch.setattr(web, "ThreadingHTTPServer", server)
    monkeypatch.setattr(web, "ViolationDatabase", database)
    for key in ("db", "DB_PATH", "_dashboard_cfg"):
        monkeypatch.setattr(web, key, None)
    web.run_dashboard(cfg=cfg)
    open_tab.assert_not_called()
    database.assert_called_once_with(str(tmp_path / "demo.sqlite"))
    html = web.player_html(web.dashboard_settings())
    for number in ("0.36", "512", "5"):
        assert f'value="{number}" selected' in html
    assert "__SKIP_OPTIONS__" not in html
    assert web.player_settings(cfg, {}) == cfg
    selected = web.player_settings(cfg, {"skip": ["0"], "conf": ["0"]})
    assert selected["performance"]["frame_skip"] == 0
    assert selected["detector"]["conf_threshold"] == 0
    with pytest.raises(ConfigError):
        web.player_settings(cfg, {"conf": ["nan"]})
    root = tmp_path / "ảnh"
    assert web.evidence_url(root / "raw" / "a b.jpg", root) == "/configured-evidence/raw/a%20b.jpg"


def test_roi_opens_tab_on_listening_port(monkeypatch, tmp_path):
    import socket
    from threading import Event
    from urllib.parse import urlsplit
    from dashboard import web_app as web

    for key in ("db", "DB_PATH", "_dashboard_cfg"):
        monkeypatch.setattr(web, key, None)
    opened = Event()
    attempts = []

    def probe(url):
        target = urlsplit(url)
        with socket.socket() as sock:
            sock.settimeout(1)
            attempts.append((url, sock.connect_ex((target.hostname, target.port))))
        opened.set()
        return True

    def serve(server):
        assert opened.wait(3)
        assert attempts == [(f"http://127.0.0.1:{server.server_port}/?tab=roi", 0)]

    monkeypatch.setattr("webbrowser.open", probe)
    monkeypatch.setattr(web.ThreadingHTTPServer, "serve_forever", serve)
    main.main(["--mode", "roi", "--port", "0", "--db", str(tmp_path / "roi.db")])


def test_roi_port_in_use_does_not_open_unrelated_site(monkeypatch):
    from dashboard import web_app as web

    for key in ("db", "DB_PATH", "_dashboard_cfg"):
        monkeypatch.setattr(web, key, None)
    open_tab = Mock()
    monkeypatch.setattr("webbrowser.open", open_tab)
    monkeypatch.setattr(web, "ViolationDatabase", Mock())
    monkeypatch.setattr(web, "ThreadingHTTPServer", Mock(side_effect=OSError("port in use")))
    with pytest.raises(OSError, match="port in use"):
        main.main(["--mode", "roi"])
    open_tab.assert_not_called()


@pytest.mark.parametrize("available", [3, 2])
def test_pi_profiles_and_seed_wrapper(monkeypatch, tmp_path, available):
    cfg = with_overrides(load_settings(), imgsz=512, skip_frames=4)
    cfg["performance"]["pi4_frame_skip"] = 7
    profiles = runpy.run_path("deploy/pi4/benchmark_pi4.py")["profile_specs"](cfg)
    assert [(size, skip) for _, size, skip in profiles] == [(512, 4), (512, 7), (960, 7)]
    entry = Mock()
    monkeypatch.setattr(main, "main", entry)
    seed = runpy.run_path("scripts/seed_today_violations.py")
    entry.assert_not_called()
    # Kiểm tra wrapper độc lập với bộ MP4 tùy chọn trên máy. Monitor đã được mock.
    project = Path.cwd()
    monkeypatch.chdir(tmp_path)
    video_dir = Path("data/videos")
    video_dir.mkdir(parents=True)
    names = ["video test.mp4", "videotesst2.mp4", "video test3.mp4"][:available]
    for name in names:
        (video_dir / name).touch()
    seed["main"](["--db", str(tmp_path / "demo.db"), "--evidence-dir", str(tmp_path / "demo")])
    assert entry.call_count == available
    for name, call in zip(names, entry.call_args_list):
        args = call.args[0]
        assert Path(args[args.index("--source")+1]) == video_dir / name
        assert args[args.index("--db")+1] == str(tmp_path / "demo.db")
        assert args[args.index("--evidence-dir")+1] == str(tmp_path / "demo")
        assert (project / args[args.index("--config")+1]).is_file()


def test_web_request_forwards_validated_config(monkeypatch, tmp_path):
    import io
    from dashboard import web_app as web

    root = tmp_path / "demo files"
    cfg = with_overrides(load_settings(), conf=0.34, imgsz=512, skip_frames=4, evidence_dir=str(root))
    monkeypatch.setattr(web, "_dashboard_cfg", cfg)
    handler = Mock()
    handler.path = "/api/stream/video?name=video.mp4&skip=0"
    web.DashboardHandler.do_GET(handler)
    run = handler.stream_ai_video.call_args.kwargs["cfg"]
    assert run["detector"]["conf_threshold"] == 0.34 and run["detector"]["imgsz"] == 512
    assert run["performance"]["frame_skip"] == 0 and cfg["performance"]["frame_skip"] == 4
    handler.path = "/api/stream/video?name=video.mp4&skip=-1"
    web.DashboardHandler.do_GET(handler)
    handler.send_error.assert_called_once_with(400, "Invalid player parameters")
    handler.stream_ai_video.assert_called_once()

    image = root / "records" / "ảnh 1.jpg"
    image.parent.mkdir(parents=True)
    image.write_bytes(b"image fixture")
    handler.path = web.evidence_url(str(image), str(root))
    handler.wfile = io.BytesIO()
    web.DashboardHandler.do_GET(handler)
    handler.send_response.assert_called_once_with(200)
    assert handler.wfile.getvalue() == b"image fixture"


def test_nondefault_yaml_single_video_and_benchmark(tmp_path):
    from evaluation.evaluate_videos import evaluate_single_video

    path = tmp_path / "case.yaml"
    data = yaml.safe_load(Path("configs/settings.yaml").read_text(encoding="utf8"))
    data["detector"].update(imgsz=512, conf_threshold=0.31)
    data["performance"].update(frame_skip=79, use_onnx=False)
    data["temporal"].update(confirm_seconds=4.5)
    data["spatial"]["overlap_threshold"] = 0.46
    path.write_text(yaml.safe_dump(data), encoding="utf8")
    cfg = load_settings(path)
    result = evaluate_single_video("data/videos/video test.mp4", "configs/roi_video_test.json",
                                   cfg=cfg, crop_dir=str(tmp_path / "crops"))
    report = result["configuration"]
    assert report["model"] == SystemBenchmark(cfg=cfg).model_path == "models/best.pt"
    assert report["runtime"].startswith("PyTorch")
    assert report["imgsz"] == 512 and report["frame_skip"] == 79
    assert report["conf_threshold"] == 0.31 and report["overlap_threshold"] == 0.46
    assert report["confirm_seconds"] == 4.5
