"""Đối chứng đầu vào ONNX, bảo toàn thiết lập đang dùng."""
from copy import deepcopy
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


def test_profiles_change_only_scale_and_schedule(monkeypatch):
    import compare_scale as exp
    monkeypatch.chdir(ROOT)
    cfg = exp.load_settings()
    saved = deepcopy(cfg)
    cases = exp.profiles(cfg)
    assert cfg == saved == cases["default"]
    expected = {"fixed640": (640, False, 16), "fixed960": (960, False, 16),
                "adaptive4": (640, True, 4), "default": (640, True, 16)}
    assert set(cases) == set(expected)
    for name, (size, enabled, interval) in expected.items():
        clone = deepcopy(saved)
        clone["detector"]["imgsz"] = size
        clone["enhancements"]["zero_retraining"].update(
            enable_multiscale_confirm=enabled, multiscale_interval=interval)
        assert cases[name] == clone


def test_real_tensor_size_must_match_each_request():
    import compare_scale as exp
    assert exp.checked_shapes([(1, 3, 384, 640), (1, 3, 544, 960)], [640, 960]) == {
        "384x640": 1, "544x960": 1}
    for shapes in ([], [(1, 3, 640, 640)], [(1, 3, 640, 640), (1, 3, 640, 640)],
                   [(1, 3, 960, 960), (1, 3, 640, 640)]):
        with pytest.raises(ValueError):
            exp.checked_shapes(shapes, [640, 960])


@pytest.mark.parametrize("key,value", [("multiscale_interval", 8), ("confirm_imgsz", 640),
                                       ("enable_multiscale_confirm", False)])
def test_unexpected_reference_is_not_measured(monkeypatch, key, value):
    import compare_scale as exp
    monkeypatch.chdir(ROOT)
    base = exp.load_settings()
    base["enhancements"]["zero_retraining"][key] = value
    with pytest.raises(ValueError):
        exp.profiles(base)


def test_probe_forwards_tracker_argument_and_rejects_silent_resize(monkeypatch):
    import compare_scale as exp
    from types import SimpleNamespace
    monkeypatch.chdir(ROOT)
    cfg = exp.load_settings()
    tracker = object.__new__(exp.ObjectTracker)
    session = object.__new__(exp.ort.InferenceSession)
    calls = []
    shape = (1, 3, 384, 640)

    def fake_run(self, names, feed):
        calls.append(feed["input"].shape)

    def fake_view(self, **kwargs):
        assert kwargs["tracker"] == cfg["tracking"]["tracker_config"]
        session.run([], {"input": SimpleNamespace(shape=shape)})

    def fake_evaluation(*args, diagnostics, **kwargs):
        for i in range(80):
            tracker._track_view(imgsz=640, tracker=cfg["tracking"]["tracker_config"])
        diagnostics.update(inference_count=80, roi_crop_count=0, tracker_imgsz_counts={"640": 80})
        return {"total_frames": 240, "configuration": {"device": "cpu"}}

    def profile(cfg, videos):
        diag = {}
        exp.comparison.evaluate_single_video(diagnostics=diag)
        return diag

    monkeypatch.setattr(exp.ort.InferenceSession, "run", fake_run)
    monkeypatch.setattr(exp.ObjectTracker, "_track_view", fake_view)
    monkeypatch.setattr(exp.comparison, "evaluate_single_video", fake_evaluation)
    monkeypatch.setattr(exp.comparison, "run_profile", profile)
    assert exp.measure(cfg, [])["onnx_inputs_hxw"] == {"384x640": 80}
    assert len(calls) == 80
    shape = (1, 3, 544, 960)
    with pytest.raises(ValueError, match="ONNX"):
        exp.measure(cfg, [])
    assert exp.ort.InferenceSession.run is fake_run and exp.ObjectTracker._track_view is fake_view
