"""Runtime contract for the v15 release. No network or camera required."""
from pathlib import Path
import hashlib
import json
from io import BytesIO
from unittest.mock import Mock

import pytest

from utils import config_loader as cfg
from deploy.pi4 import run_pi4
from dashboard.web_app import player_html


@pytest.mark.parametrize("onnx,extension,expected", [
    (True, "onnx", "3314083d49cd96a08f1a98ca0d76d707540422118a04d4bbb064ffe03582cfef"),
    (False, "pt", "ad2e59fa89055495ceaf021f127e725c52f2b49908e805aa26f9c5efd8557608"),
])
def test_verified_weights(onnx, extension, expected):
    settings = cfg.load_settings()
    path = Path(cfg.resolve_model_path(settings, prefer_onnx=onnx))
    assert path.suffix == "." + extension
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected
    assert cfg.model_label(settings, path) == "YOLO11n · v15_1_final"


def test_identity_across_web_and_pi4():
    settings = cfg.load_settings()
    model = cfg.resolve_model_path(settings)
    assert model == "models/best.onnx"
    assert "YOLO11n · v15_1_final" in player_html(settings)
    for mode in ("demo", "dashboard"):
        args = run_pi4.app_args(mode, settings)
        assert args[args.index("--model") + 1] == model
        assert args[args.index("--skip-frames") + 1] == "11"


def test_nonrelease_model_not_mislabelled(tmp_path):
    settings = cfg.load_settings()
    other = tmp_path / "best.onnx"
    other.write_bytes(b"custom")
    assert cfg.model_label(settings, other) == "YOLO"
    settings["requested_model"] = str(other)
    assert "YOLO11n" not in player_html(settings)
    with pytest.raises(cfg.ConfigError):
        cfg.model_label(settings, other, require_match=True)


def test_web_results_require_matching_weights(tmp_path, monkeypatch):
    from dashboard import web_app as web
    from frozen_gt import VERSION, LABEL_SHA256
    from evaluation.scoring import SCORING_PROTOCOL

    monkeypatch.setattr(web, "EVAL_RUNS", tmp_path)
    monkeypatch.setattr(web, "EVAL_SNAPSHOT", tmp_path / "absent")
    monkeypatch.setattr(web, "_EVAL_STATE", {"results": None})
    settings = cfg.load_settings()
    monkeypatch.setattr(web, "dashboard_settings", lambda: settings)
    model = cfg.resolve_model_path(settings)
    expected = settings["detector"]["release"]["onnx_sha256"]

    def cached(suffix, digest):
        folder = tmp_path / ("web-batch-" + suffix)
        folder.mkdir()
        data = dict(metadata=dict(ground_truth_version=VERSION, ground_truth_sha256=LABEL_SHA256,
                                  scoring_protocol=SCORING_PROTOCOL, evaluation_mode="batch"),
                    videos=[{}]*6, configuration={"model": model}, integrity_hashes={model: digest})
        (folder / "system_eval_results.json").write_text(json.dumps(data))
        (folder / "COMPLETE").touch()

    def fetch():
        handler = Mock(path="/api/eval/results", wfile=BytesIO())
        web.DashboardHandler.do_GET(handler)
        return json.loads(handler.wfile.getvalue())

    cached("2", "0"*64)
    assert fetch() == {}
    cached("1", expected)
    assert fetch()["integrity_hashes"][model] == expected
