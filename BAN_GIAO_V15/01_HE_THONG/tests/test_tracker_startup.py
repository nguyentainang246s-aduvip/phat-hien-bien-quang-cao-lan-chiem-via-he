"""Regression tests for redundant ONNX sessions during class-name lookup."""
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import torch
from ultralytics.engine.results import Boxes

from tracking import ObjectTracker


def test_labels_are_resolved_after_inference_and_filter_by_name(monkeypatch):
    class Detector:
        def __init__(self, path):
            self.predictor = None

        @property
        def names(self):
            if self.predictor is None:
                raise AssertionError("Looking up labels before inference loads a temporary backend")
            return self.predictor.names

        def track(self, *, source, **kwargs):
            self.predictor = SimpleNamespace(names={0: "poster", 1: "sign"})
            data = torch.tensor([[10, 10, 30, 50, 1, .95, 0], [60, 10, 90, 50, 2, .95, 1]])
            return [SimpleNamespace(boxes=Boxes(data, source.shape[:2]), names=self.predictor.names)]

    monkeypatch.setattr("tracking.tracker.YOLO", Detector)
    tracker = ObjectTracker(model_path="yolo26n.pt", allowed_classes=["sign"], spatial_adaptive=False)
    frame = np.full((100, 120, 3), 127, dtype=np.uint8)
    for _ in range(2):
        item, = tracker.track(frame)
        assert (item["class_id"], item["class_name"]) == (1, "sign")
        tracker.reset()


def test_local_onnx_uses_one_session_across_frames_and_reset(monkeypatch):
    path = Path("models/best.onnx")
    if not path.is_file():
        pytest.skip("Local demo model unavailable")
    ort = pytest.importorskip("onnxruntime")
    original = ort.InferenceSession.__init__
    opened = []

    def observe(session, *args, **kwargs):
        original(session, *args, **kwargs)
        opened.append(session.get_providers())

    monkeypatch.setattr(ort.InferenceSession, "__init__", observe)
    tracker = ObjectTracker(model_path=str(path), device="cpu")
    assert not opened
    frame = np.full((360, 640, 3), 127, dtype=np.uint8)
    tracker.track(frame)
    tracker.reset()
    tracker.track(frame)
    assert tracker.class_names
    assert opened == [["CPUExecutionProvider"]]
