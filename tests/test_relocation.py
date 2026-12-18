"""Mục 20.5. Một ID có thể đặt biển ở hai vị trí khác nhau trong cùng ROI."""
from unittest.mock import Mock

import cv2
import numpy as np
import pytest

import utils
from dashboard import web_app as web
from tracking import TemporalVerifier
from violation import ViolationChecker


ROI = [[[0, 0], [639, 0], [639, 239], [0, 239]]]
CHECKER = ViolationChecker()
A, B = 50, 350


def sign(x, tid=7, *, coast=False, conf=.96, width=100):
    return dict(track_id=tid, box=(x, 30, x + width, 175), conf=conf, is_coasted=coast)


def see(v, tick, x, tid=7, *, defer=False, **kwargs):
    item, = v.process_frame([sign(x, tid, **kwargs)], CHECKER, ROI,
                            current_timestamp=tick / v.source_fps, defer_alerts=defer)
    return item


def confirmed(hz=8, **kwargs):
    v = TemporalVerifier(source_fps=hz, **kwargs)
    for tick in range(3 * hz + 1):
        item = see(v, tick, A)
    assert item["is_new_alert"] and v.alert_count == 1
    return v


@pytest.mark.parametrize("hz", [2, 8, 24])
@pytest.mark.parametrize("new_id", [False, True])
def test_same_route_two_stops_confirmed_after_fresh_observations(hz, new_id):
    v = confirmed(hz)
    for i in range(1, 3 * hz + 1):
        item = see(v, 3 * hz + i, A + 100 * i / hz)
        assert not item["is_new_alert"]
        # Cửa sổ 1 giây ban đầu còn chứa mẫu tĩnh, cần đi đủ xa để vượt 35 px/s.
        if i / hz > .35:
            assert item["is_moving"] and item["violation_seconds"] == 0
    events = []
    first_static = None
    for tick in range(6 * hz + 1, 75 * hz):
        item = see(v, tick, B, 8 if new_id else 7)
        if not item["is_moving"] and first_static is None:
            first_static = tick
            assert item["violation_seconds"] == 0
        if item["is_new_alert"]:
            assert item["violation_seconds"] == 3
            events.append(tick)
    assert events == [first_static + 3 * hz] and v.alert_count == 2
    assert not v.confirmed_locations  # Khóa theo ID vẫn giữ sau 60 giây.


@pytest.mark.parametrize("x,expected", [(A, 1), (A + 10, 1), (A + 45, 1), (A + 46, 2)])
def test_short_excursion_then_nearby_stop_even_after_cooldown(x, expected):
    v = confirmed(cooldown_seconds=1)
    assert see(v, 25, B)["is_moving"]
    for tick in range(26, 110):
        see(v, tick, x)
    assert v.alert_count == expected


def test_bigger_overlapping_sign_stays_locked_even_outside_radius():
    v = TemporalVerifier(source_fps=8, cooldown_seconds=0)
    for i in range(100):
        x = A if i < 30 else A + 60  # 30% chiều rộng, vượt bán kính 50 px
        see(v, i, x, width=200)
    assert v.alert_count == 1


@pytest.mark.parametrize("hz", [2, 8])
def test_jitter_coasting_repeated_timestamps_and_size_changes_do_not_rearm(hz):
    v = confirmed(hz, cooldown_seconds=0)
    for tick in range(3 * hz + 1, 15 * hz):
        if tick % (3 * hz) == 0:
            assert not see(v, tick, B, coast=True)["is_new_alert"]
            continue
        width = 100 if tick % 2 else 40
        see(v, tick, A + (100 - width) // 2 + (tick % 5), width=width)
        assert not see(v, tick, B)["is_new_alert"]
    assert v.alert_count == 1 and v.track_records[7]["last_alert_box"] == sign(A)["box"]


def test_temporary_stop_and_return_before_confirmation():
    v = confirmed(cooldown_seconds=0)
    for tick in range(25, 55):
        see(v, tick, B)
    for tick in range(55, 120):
        see(v, tick, A)
    assert v.alert_count == 1 and v.track_records[7]["alerted"]


def test_slow_drift_between_two_new_stops_cannot_combine_seconds():
    v = confirmed()
    for tick in range(25, 42):
        see(v, tick, B)
    for tick in range(42, 58):
        obj = see(v, tick, B + 3 * (tick - 41))
        assert not obj["is_moving"] and not obj["is_new_alert"]
    assert obj["violation_seconds"] < 1
    for tick in range(58, 90):
        see(v, tick, B + 48)
    assert v.alert_count == 2


def test_second_site_still_requires_high_confidence_and_real_samples():
    v = confirmed()
    for tick in range(25, 80):
        item = see(v, tick, B, conf=.1)
        assert not item["is_new_alert"]
    assert "CONF" in item["suspect_reason"]
    for tick in range(80, 87):
        assert not see(v, tick, B, coast=True)["is_new_alert"]
    assert v.alert_count == 1
    for tick in range(87, 160):
        see(v, tick, B)
    assert v.alert_count == 2


def test_same_id_cannot_bypass_cooldown_of_another_sign():
    v = TemporalVerifier(source_fps=8)
    for tick in range(25):
        v.process_frame([sign(A), sign(B, 8)], CHECKER, ROI, current_timestamp=tick / 8)
    for tick in range(25, 100):
        assert not see(v, tick, B)["is_new_alert"]
    assert v.alert_count == 2 and v.suppressed_count == 1


def test_retry_moves_anchor_only_on_success_and_does_not_count_twice():
    v = confirmed()
    for tick in range(25, 95):
        if see(v, tick, B, defer=True)["is_new_alert"]:
            break
    assert v.alert_count == 2
    v.finish_alert(7, False)
    assert v.unresolved_alerts == 1 and len(v.confirmed_locations) == 1
    assert v.track_records[7]["last_alert_box"] == sign(A)["box"]
    for delay in range(1, 8):
        assert not see(v, tick + delay, B, defer=True)["is_new_alert"]
    assert see(v, tick + 8, B, defer=True)["is_new_alert"]
    v.finish_alert(7, True)
    assert v.alert_count == 2 and v.unresolved_alerts == 0
    assert v.track_records[7]["last_alert_box"] == sign(B)["box"]
    assert len(v.confirmed_locations) == 2


def test_delivering_at_third_site_does_not_resolve_failure_at_second():
    v = confirmed()
    for tick in range(25, 90):
        if see(v, tick, B, defer=True)["is_new_alert"]:
            break
    v.finish_alert(7, False)
    for i in range(tick + 1, tick + 50):
        see(v, i, 200)
    assert v.unresolved_alerts == 1 and v.alert_count == 3
    assert [loc["box"][0] for loc in v.confirmed_locations] == [A, 200]


def test_frame_count_mode_also_requires_all_new_samples():
    v = TemporalVerifier(source_fps=8, confirm_seconds=0, confirm_frames=4, min_stationary_seconds=0)
    for tick in range(15):
        see(v, tick, A)
    assert v.alert_count == 1
    counts = []
    for tick in range(15, 50):
        obj = see(v, tick, B)
        if obj["is_new_alert"]:
            counts.append(obj["violation_frames"])
    assert counts == [4]


def test_no_motion_filter_does_not_guess_a_relocation():
    v = confirmed(require_stationary=False, cooldown_seconds=0)
    for tick in range(25, 80):
        see(v, tick, B)
    assert v.alert_count == 1


def test_web_counts_alerts_by_site_even_with_one_track(monkeypatch):
    cfg = utils.load_settings()
    cfg["performance"]["frame_skip"] = 0
    tracker = Mock()
    tracker.track.side_effect = [[sign(A if i < 32 else B)] for i in range(76)]
    monkeypatch.setattr(utils, "build_tracker_from_settings", lambda *a, **kw: tracker)
    monkeypatch.setattr(utils, "build_checker_from_settings", lambda *_: CHECKER)
    roi = Mock(polygons=ROI, camera_id="cam", has_resolution=True)
    monkeypatch.setattr(web, "resolve_roi", lambda _: roi)
    monkeypatch.setattr(web, "_ACTIVE_STREAM_TOKENS", {})
    monkeypatch.setattr(web, "_STREAM_TELEMETRY", {})
    monkeypatch.setattr(web.time, "sleep", Mock())
    cap = Mock()
    cap.get.side_effect = lambda prop: 8 if prop == cv2.CAP_PROP_FPS else 0
    cap.read.side_effect = [(True, np.zeros((240, 640, 3), np.uint8))] * 76 + [(False, None)]
    monkeypatch.setattr(cv2, "VideoCapture", lambda _: cap)
    name = "video test.mp4"
    web.DashboardHandler.stream_ai_video(Mock(), name, 10, overlay=False, save_evidence=False, cfg=cfg)
    info = web._STREAM_TELEMETRY[name]
    assert info["violations_count"] == 2 and info["saved_new_count"] == 0
    assert info["current_frame"] == 76
    cap.release.assert_called_once()
