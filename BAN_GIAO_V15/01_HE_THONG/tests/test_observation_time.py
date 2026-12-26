"""Kiểm tra theo mốc thu hình, không cần sleep hay phần cứng camera."""
import pytest

from tracking.motion_filter import MotionFilter
from tracking.verifier import TemporalVerifier, TrackState
from utils import build_verifier_from_settings, load_settings
from utils.config_loader import ConfigError
from violation import ViolationChecker

ROI = [[(0, 0), (600, 0), (600, 600), (0, 600)]]
CHECKER = ViolationChecker(threshold=0.3)


def observe(verifier, t, kind="real", x=100, confidence=0.9):
    objects = [] if kind == "missing" else [{
        "track_id": 1, "box": (x, 100, x + 100, 250),
        "conf": confidence, "is_coasted": kind == "coast",
    }]
    result = verifier.process_frame(objects, CHECKER, ROI, current_timestamp=t)
    return result[0] if result else None


@pytest.mark.parametrize("hz", [2, 8])
def test_real_samples_confirm_at_three_seconds_and_only_once(hz):
    v = TemporalVerifier(source_fps=hz, confirm_frames=999)
    output = [observe(v, i / hz) for i in range(6 * hz + 1)]
    assert [i for i, obj in enumerate(output) if obj["is_new_alert"]] == [3 * hz]
    assert output[3 * hz]["violation_frames"] == 3 * hz + 1
    assert output[3 * hz]["violation_seconds"] == 3.0


@pytest.mark.parametrize("hz", [2, 8])
@pytest.mark.parametrize("kind", ["coast", "missing", "no_call"])
def test_long_gap_needs_fresh_evidence_and_motion_history(hz, kind):
    v = build_verifier_from_settings(load_settings(), source_fps=hz)
    observe(v, 0.0)
    if kind != "no_call":
        for i in range(1, 3 * hz):
            obj = observe(v, i / hz, kind)
            if obj:
                assert not obj["is_new_alert"] and obj["violation_seconds"] == 0
    first = observe(v, 3.0)
    assert first["temporal_status"] == TrackState.SUSPECTED
    assert not first["is_new_alert"] and first["violation_frames"] == 1
    assert first["violation_seconds"] == 0
    assert v.motion_filter.estimate_motion(1)["stationary_duration"] == 0
    alerts = [i for i in range(1, 4 * hz) if observe(v, 3 + i / hz)["is_new_alert"]]
    assert alerts == [3 * hz]


@pytest.mark.parametrize("hz", [2, 8])
@pytest.mark.parametrize("kind", ["coast", "missing"])
def test_brief_occlusion_pauses_both_clocks(hz, kind):
    v = TemporalVerifier(source_fps=hz)
    out = [observe(v, i / hz) for i in range(hz + 1)]
    assert out[-1]["violation_seconds"] == 1
    held = observe(v, 1 + 1 / hz, kind)
    if held:
        assert held["violation_seconds"] == 1 and not held["is_new_alert"]
    returned = observe(v, 1 + 2 / hz)
    assert returned["violation_seconds"] == 1
    assert v.motion_filter.estimate_motion(1)["stationary_duration"] == 1
    alerts = [i for i in range(hz + 3, 5 * hz) if observe(v, i / hz)["is_new_alert"]]
    assert alerts == [3 * hz + 2]


@pytest.mark.parametrize("hz", [2, 8])
def test_density_rejects_scattered_samples_then_recovers(hz):
    v = TemporalVerifier(source_fps=hz)
    for i in range(15 * hz):
        res = observe(v, i / hz, "missing" if i % 3 == 2 else "real")
        assert not res or not res["is_new_alert"]
    assert v.track_records[1]["observed_seconds"] >= 3.0
    assert len(v.track_records[1]["valid_steps"]) <= v.observation_window
    alerts = [i for i in range(4 * hz) if observe(v, 15 + i / hz)["is_new_alert"]]
    assert len(alerts) == 1


@pytest.mark.parametrize("hz", [2, 8])
def test_slow_consumer_gets_at_most_one_nominal_interval_per_pair(hz):
    v = TemporalVerifier(source_fps=hz)
    alerts = []
    for i in range(3 * hz + 2):
        result = observe(v, i * 0.9)
        assert result["violation_seconds"] <= i / hz + 0.005
        if result["is_new_alert"]:
            alerts.append(i)
    assert alerts == [3 * hz]


@pytest.mark.parametrize("hz", [2, 8])
def test_moving_sign_then_stops(hz):
    v = TemporalVerifier(source_fps=hz)
    for i in range(5 * hz + 1):
        obj = observe(v, i / hz, x=100 + 50 * i / hz)
        assert not obj["is_new_alert"]
        if i:
            assert obj["is_moving"] and obj["violation_seconds"] == 0
    alerts = [i for i in range(1, 6 * hz) if observe(v, 5 + i / hz, x=350)["is_new_alert"]]
    assert len(alerts) == 1 and alerts[0] >= 3 * hz


@pytest.mark.parametrize("offset", [0, 1])
@pytest.mark.parametrize("kind", ["coast", "missing"])
def test_exact_gap_05_preserves_evidence_without_crediting_occlusion(offset, kind):
    # Video 05 ở 24 FPS. (109/24 - 73/24) cho 1.5000000000000004.
    v = TemporalVerifier(source_fps=2)
    def at(frame, sample="real"):
        return observe(v, (frame - offset) / 24, sample)
    for frame in range(1, 74, 12):
        last = at(frame)
    assert last["is_new_alert"]
    for frame in (85, 97):
        held = at(frame, kind)
        assert not held or not held["is_new_alert"]
    returned = at(109)
    assert returned["violation_seconds"] == 3
    assert v.motion_filter.estimate_motion(1)["stationary_duration"] == 3
    # 5/7 mẫu thật. Chưa đủ 75% để trở lại trạng thái xác nhận.
    assert returned["temporal_status"] == TrackState.SUSPECTED
    assert not returned["is_new_alert"]
    assert v.track_records[1]["alerted"]
    for frame in range(121, 230, 12):
        last = at(frame)
        assert not last["is_new_alert"]
    assert last["temporal_status"] == TrackState.CONFIRMED


@pytest.mark.parametrize("extra", [-1e-6, 0, 1e-6])
def test_gap_boundary_consistent_for_query_update_and_credit(extra):
    first, last = 73 / 24, 109 / 24 + extra
    v = TemporalVerifier(source_fps=2)
    observe(v, first - 0.5)
    observe(v, first)
    duration = v.motion_filter.estimate_motion(1, last)["stationary_duration"]
    assert duration == (0.5 if extra <= 0 else 0)
    result = observe(v, last)
    assert result["violation_seconds"] == (1 if extra <= 0 else 0)
    assert v.motion_filter.estimate_motion(1)["stationary_duration"] == result["violation_seconds"]


def test_short_occlusion_does_not_confirm_early_or_preserve_motion_after_real_gap():
    v = TemporalVerifier(source_fps=2)
    for frame in range(13, 74, 12):
        assert not observe(v, frame / 24)["is_new_alert"]
    for frame in (85, 97):
        assert not observe(v, frame / 24, "coast")["is_new_alert"]
    assert observe(v, 109 / 24)["violation_seconds"] == 2.5
    assert not observe(v, 121 / 24)["is_new_alert"]
    assert observe(v, 158 / 24)["violation_seconds"] == 0
    assert v.motion_filter.estimate_motion(1)["stationary_duration"] == 0


def test_duplicate_timestamp_and_backwards_clock():
    v = TemporalVerifier(source_fps=2)
    for i in range(6):
        observe(v, i / 2)
    for _ in range(10):
        same = observe(v, 2.5)
        assert same["violation_frames"] == 6 and not same["is_new_alert"]
    assert v.current_frame_index == 6
    back = observe(v, 0)
    assert back["violation_frames"] == 1 and back["violation_seconds"] == 0
    with pytest.raises(ValueError):
        observe(v, float("nan"))


def test_motion_query_cannot_advance_standing_time_or_reuse_old_pair():
    mf = MotionFilter(min_stationary_seconds=1)
    box = (100, 100, 200, 250)
    mf.update(1, box, 0)
    mf.update(1, box, 0.5)
    assert mf.estimate_motion(1, 1.4)["stationary_duration"] == 0.5
    assert not mf.estimate_motion(1, 1.4)["is_stationary"]
    assert mf.update(1, box, 3.0)["status"] == "UNKNOWN"
    assert not mf.estimate_motion(42)["is_stationary"]


def test_explicit_frame_mode_counts_only_real_samples():
    v = TemporalVerifier(source_fps=2, confirm_seconds=0, confirm_frames=4, require_stationary=False)
    results = [observe(v, i / 2, "coast" if i == 1 else "real") for i in range(6)]
    assert [i for i, o in enumerate(results) if o["is_new_alert"]] == [4]


def test_settings_applied_to_verifier_and_motion(tmp_path):
    path = tmp_path / "timing.yaml"
    path.write_text("temporal: {max_observation_gap_seconds: 0.7, min_observation_ratio: 0.9}", encoding="utf8")
    v = build_verifier_from_settings(load_settings(path), source_fps=2)
    assert v.min_observation_ratio == 0.9
    assert v.motion_filter.max_observation_gap_seconds == v.max_observation_gap_seconds == 0.7
    observe(v, 0.0)
    assert observe(v, 0.8)["violation_frames"] == 1


@pytest.mark.parametrize("setting", ["min_observation_ratio: 0", "min_observation_ratio: 1.01",
                                     "max_observation_gap_seconds: -1", "max_observation_gap_seconds: 0"])
def test_invalid_time_config(tmp_path, setting):
    path = tmp_path / "bad.yaml"
    path.write_text("temporal: {" + setting + "}", encoding="utf8")
    with pytest.raises(ConfigError):
        load_settings(path)


def test_legal_detection_and_coast_cannot_raise_average_confidence():
    v = TemporalVerifier(source_fps=2, min_avg_confidence=0.65, require_stationary=False)
    for i in range(16):
        if i == 4:
            result = observe(v, 2, x=700, confidence=1.0)
        elif i == 5:
            result = observe(v, 2.5, kind="coast", confidence=1.0)
        else:
            result = observe(v, i / 2, confidence=0.60)
        assert not result["is_new_alert"]
    assert result["violation_seconds"] >= 3
    assert all(conf == 0.6 for _, conf in v.track_records[1]["viol_confs"])


def test_long_stream_bounds_history_and_garbage_collects():
    v = TemporalVerifier(source_fps=8)
    for i in range(500):
        observe(v, i / 8)
    rec = v.track_records[1]
    assert len(rec["valid_steps"]) == 25 and len(rec["viol_confs"]) == 200
    assert len(v.motion_filter.tracks[1]["pos_window"]) <= 9
    for i in range(500, 500 + v.max_missing_frames + 1):
        observe(v, i / 8, "missing")
    assert not v.track_records and not v.motion_filter.tracks
