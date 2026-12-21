"""Mục 22.4.2.1. Hai biển kế tiếp không được dùng chung thời gian xác nhận."""
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import bytetrack_pair_probe as probe
from tracking.verifier import TemporalVerifier
from violation import ViolationChecker


@pytest.mark.parametrize("offset", [12, 14, -12, -14])
@pytest.mark.parametrize("n_a", [22, 24])
def test_replacement_must_accumulate_three_seconds_even_at_deadline(offset, n_a, monkeypatch):
    monkeypatch.chdir(ROOT)
    seq = [[("A", 50, .90 if i % 2 else .75)] if i <= n_a
           else [("B", 50 + offset, .75 if i % 2 else .90)] for i in range(1, n_a + 35)]
    result = probe.exercise(probe.load_settings(), seq)
    first_b = next(s["step"] for s in result["steps"] if "B" in s["seen"])
    assert result["id_reuse"] == [1]  # A và B đã thực sự dùng chung ID
    assert result["alerts"] == [{"sign": "B", "track_id": 1, "step": first_b + 24}]


def observe(v, i, x=50, y=15, *, score=.90, coast=False, width=24):
    item = dict(track_id=1, conf=score, box=(x, y, x + width, y + 40), is_coasted=coast)
    return v.process_frame([item], ViolationChecker(), probe.ROI, current_timestamp=i / v.source_fps)[0]


@pytest.mark.parametrize("hz", [2, 8])
def test_new_candidate_restarts_motion_density_and_confidence_after_coast(hz):
    v = TemporalVerifier(source_fps=hz)
    for i in range(3 * hz):
        observe(v, i)
    assert observe(v, 3 * hz, 62, coast=True)["violation_frames"] == 3 * hz
    out = observe(v, 3 * hz + 1, 62, score=.25)
    assert (out["violation_frames"], out["violation_seconds"]) == (1, 0)
    rec = v.track_records[1]
    assert len(rec["valid_steps"]) == len(rec["viol_confs"]) == 1
    assert v.motion_filter.estimate_motion(1)["stationary_duration"] == 0
    for i in range(3 * hz + 2, 6 * hz + 2):
        out = observe(v, i, 62, score=.25)
    assert out["violation_seconds"] == 3 and v.alert_count == 0
    assert "CONF" in out["suspect_reason"]


def test_vertical_shift_restarts_frame_mode_without_motion_filter():
    v = TemporalVerifier(source_fps=8, confirm_seconds=0, confirm_frames=4, require_stationary=False)
    results = [observe(v, i, y=15 if i < 3 else 35) for i in range(8)]
    assert [i for i, r in enumerate(results) if r["is_new_alert"]] == [6]


def test_small_jitter_and_short_occlusion_still_confirm_once():
    v = TemporalVerifier(source_fps=8)
    out = [observe(v, i, 50 + (i % 3) - 1, coast=(i == 10)) for i in range(50)]
    assert [i for i, r in enumerate(out) if r["is_new_alert"]] == [26]


def test_measurements_follow_original_detection_indices_and_expire():
    from types import SimpleNamespace
    import numpy as np
    from ultralytics.engine.results import Boxes

    p = SimpleNamespace(args=SimpleNamespace(tracker=str(ROOT / "configs/bytetrack_custom.yaml")),
                        dataset=SimpleNamespace(bs=1))
    probe.start_session_tracker(p)
    session = p.trackers[0]

    def update(*rows):
        data = np.asarray(rows, dtype=np.float32).reshape(-1, 6)
        session.update(Boxes(data, probe.FRAME.shape[:2]), probe.FRAME)

    a, b = (10, 15, 34, 55), (80, 15, 104, 55)
    update([*a, .9, 0], [*b, .9, 0])
    assert session.measured_boxes == {1: a, 2: b}
    # Hộp yếu ở dòng đầu được ghép ở vòng hai, sau hộp mạnh ở dòng sau.
    moved = (81, 15, 105, 55)
    update([*moved, .15, 0], [*a, .9, 0])
    assert session.measured_boxes == {1: a, 2: moved}
    update()
    assert session.measured_boxes == {}
    update([*a, .9, 0])
    assert session.measured_boxes
    session.reset()
    assert session.measured_boxes == {}


def test_replacement_cannot_bypass_velocity_check():
    v = TemporalVerifier(source_fps=8)
    for i in range(24):
        observe(v, i)
    moved = observe(v, 24, 95)
    assert moved["is_moving"] and moved["violation_frames"] == 0
    assert v.alert_count == 0


def test_repeated_timestamp_with_different_box_does_not_restart_clock():
    v = TemporalVerifier(source_fps=8)
    for i in range(24):
        observe(v, i)
    repeated = observe(v, 23, 62)
    assert not repeated["is_new_alert"] and repeated["violation_frames"] == 24
    assert observe(v, 24)["is_new_alert"]
