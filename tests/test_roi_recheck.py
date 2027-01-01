"""Selective confirmation must never advance ByteTrack or the observation clock."""
from unittest.mock import Mock
import numpy as np
import pytest
import main
from dashboard import web_app as web
from tracking import tracker as tracking
from tracking.verifier import TemporalVerifier
from utils import config_loader as cfg

ROI = [[[100, 60], [160, 60], [160, 140], [100, 140]]]
FRAME = np.full((200, 400, 3), 127, dtype=np.uint8)
BOX = (110, 70, 135, 115)
ITEM = dict(box=BOX, class_id=0, track_id=1, conf=.29, is_coasted=False)
CHECK = cfg.build_checker_from_settings(cfg.load_settings())


def test_options_are_opt_in_and_exclusive(monkeypatch):
    base = cfg.load_settings()
    assert base["enhancements"]["roi_recheck"]["enabled"] is False
    on = cfg.with_overrides(base, roi_recheck=True)
    with pytest.raises(cfg.ConfigError):
        cfg.with_overrides(on, roi_crop=True)
    with pytest.raises(cfg.ConfigError):
        cfg.with_overrides(base, roi_recheck="false")
    monkeypatch.setattr(tracking, "YOLO", Mock())
    for settings, allowed in ((base, True), (on, False)):
        tracker = cfg.build_tracker_from_settings(settings, allow_roi_crop=allowed)
        assert cfg.recheck_options(tracker, FRAME) == {}
    assert tracking.YOLO.call_count == 2
    assert not base["enhancements"]["roi_recheck"]["enabled"]


def test_player_recheck():
    base = cfg.load_settings()
    on = web.player_settings(base, {"roi_recheck": ["1"]})
    assert on["enhancements"]["roi_recheck"]["enabled"]
    switch = web.player_html(on, research=True).split('id="player-roi-recheck"', 1)[1].split(">", 1)[0]
    assert "checked" in switch
    assert web.player_settings(on, {"roi_recheck":["0"]}) == base
    for bad in (["2"], ["0","1"], [""]):
        with pytest.raises(ValueError):
            web.player_settings(base, {"roi_recheck":bad})


def step(v, t, match, items=None, **kw):
    return v.process_frame([ITEM] if items is None else items, CHECK, ROI,
                           current_timestamp=t, roi_recheck=match, **kw)


def ready():
    v = TemporalVerifier(source_fps=2)
    for i in range(6):
        assert not step(v, i/2, None)[0]["is_new_alert"]
    return v


@pytest.mark.parametrize("last_conf, expected, rechecks", [
    (0.4999, "SUSPECTED", 1),
    (0.5000, "CONFIRMED", 0),
    (0.5001, "CONFIRMED", 0),
])
def test_mean_confidence_at_threshold_confirms_without_roi(last_conf, expected, rechecks):
    # At 2 Hz the seventh observation completes 3 s. Exactly 2.8 / 7 must pass.
    v = TemporalVerifier(source_fps=2, min_avg_confidence=0.40)
    match = Mock(return_value=set())
    for i, score in enumerate((0.3, 0.3, 0.3, 0.4, 0.5, 0.5, last_conf)):
        out = step(v, i / 2, match, [dict(ITEM, conf=score)])[0]
    assert out["violation_seconds"] == 3.0
    assert out["temporal_status"] == expected, out["suspect_reason"]
    assert out["is_new_alert"] == (expected == "CONFIRMED")
    assert match.call_count == rechecks


def test_two_votes_held_only_for_current_candidate():
    v = ready()
    match = Mock(return_value={1})
    for t in (3, 3, 3.5):
        assert not step(v,t,match)[0]["is_new_alert"]
    assert match.call_count == 1
    out = step(v,4,match,defer_alerts=True)[0]
    assert out["is_new_alert"] and out["violation_seconds"] == 4
    assert out["conf"] == ITEM["conf"] and out["roi_confirmed"]
    v.finish_alert(1,False)
    assert not step(v,4.5,match)[0]["is_new_alert"]
    assert step(v,5,match)[0]["is_new_alert"]
    assert v.unresolved_alerts == 0
    for i in range(11,31):
        out = step(v,i/2,match)[0]
        assert out["temporal_status"] == "CONFIRMED" and not out["is_new_alert"]
    assert match.call_count == 2
    assert step(v,19,match)[0]["temporal_status"] == "SUSPECTED"
    assert not v.track_records[1].get("roi_confirmed")
    v.reset()
    assert not v.track_records


def test_bounded_attempts_and_expiry():
    v = ready()
    match = Mock(side_effect=[{1},set(),{1}])
    for t in (3,3.5,4,4.5,5,5.5,6,6.5,7,7.5,8):
        # At 5 s the voter has no input. A vote at 6 cannot pair with t=3.
        assert not step(v,t,None if 5<=t<6 else match)[0]["is_new_alert"]
    assert match.call_count == 3
    for i in range(17,70):
        step(v,i/2,match,[])
    assert not v.track_records


def test_motion_coast_density_and_primary_success_skip_inference():
    for obj in (dict(ITEM,is_coasted=True),dict(ITEM,box=(200,10,245,40)),
                dict(ITEM,track_id=-1),dict(ITEM,conf=1.)):
        v = ready()
        match = Mock(return_value={1})
        if obj["conf"]==1.:
            v.min_avg_confidence=.35
        step(v,3,match,[obj])
        match.assert_not_called()
    v=ready()
    match=Mock()
    v.require_stationary=False
    step(v,3,match)
    match.assert_not_called()
    v=ready()
    v.track_records[1]["valid_steps"].clear()
    step(v,3,match)
    match.assert_not_called()


def test_one_call_one_vote_per_box_and_no_transfer():
    v=TemporalVerifier(source_fps=2)
    match=Mock(return_value={1,2})
    items=[ITEM,dict(ITEM,track_id=2,box=(136,70,154,115))]
    for i in range(7):
        step(v,i/2,match,items)
    assert match.call_count==1
    step(v,3.5,match,[dict(ITEM,box=(136,70,154,115))])
    assert not step(v,4,match)[0]["is_new_alert"]
    assert v.track_records[1]["observed_seconds"]==0


@pytest.mark.parametrize("score,cls,offset,expected",[(.4,0,0,{1}),(.399,0,0,set()),(.8,1,0,set()),(.8,0,14,set())])
def test_original_coordinates_and_one_to_one(monkeypatch,score,cls,offset,expected):
    model=Mock()
    model.predict.return_value=[Mock()]
    model.predict.return_value[0].boxes.data.cpu.return_value.tolist.return_value=[
        [42+offset,26,67+offset,71,score,cls]]
    factory=Mock(side_effect=[Mock(),model])
    monkeypatch.setattr(tracking,"YOLO",factory)
    tracker=cfg.build_tracker_from_settings(cfg.with_overrides(cfg.load_settings(),roi_recheck=True))
    match=cfg.recheck_options(tracker,FRAME)["roi_recheck"]
    assert factory.call_count==1
    items=[ITEM,dict(ITEM,track_id=2,box=(111,70,134,115))]
    assert not match(items,CHECK,[])
    assert match(items,CHECK,ROI)==expected
    assert match(items,CHECK,ROI)==expected
    assert factory.call_count==2 and not tracker.track_memory
    args=model.predict.call_args.kwargs
    assert args["imgsz"]==640 and args["source"].shape==(113,125,3)
    assert model.predict.call_count==2


def test_secondary_error_disables_it_for_session(monkeypatch):
    model=Mock()
    model.predict.side_effect=RuntimeError("out of memory")
    monkeypatch.setattr(tracking,"YOLO",Mock(side_effect=[Mock(),model]))
    tracker=cfg.build_tracker_from_settings(cfg.with_overrides(cfg.load_settings(),roi_recheck=True))
    match=cfg.recheck_options(tracker,FRAME)["roi_recheck"]
    assert not match([ITEM],CHECK,ROI)
    assert cfg.recheck_options(tracker,FRAME)=={}
    assert tracker.roi_recheck_failed
