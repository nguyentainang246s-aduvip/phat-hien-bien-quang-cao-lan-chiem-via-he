"""Spatial counterfactuals must keep the deployed tracker, timing and labels intact."""
from copy import deepcopy
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

ROI = [[0, 0], [100, 0], [100, 100], [0, 100]]


@pytest.mark.parametrize("policy,expected", [
    ("default", True), ("any0", True), ("center0", False),
    ("two0", False), ("all0", False), ("overlap50", False),
])
def test_one_corner_and_exact_threshold(policy, expected):
    import compare_contact as exp
    r = exp.checkers()[policy].check_multi((70, 10, 170, 90), [ROI])
    assert r["is_violation"] is expected


def test_contact_must_hold_inside_one_polygon():
    import compare_contact as exp
    other = [[130, 0], [230, 0], [230, 100], [130, 100]]
    assert not exp.checkers()["two0"].check_multi((65, 10, 165, 90), [ROI, other])["is_violation"]
    assert not exp.checkers()["all0"].check_multi((10, 10, 20, 20), [[]])["is_violation"]


def test_margin_does_not_invent_area_and_strict_means_zero_tolerance():
    import compare_contact as exp
    checks = exp.checkers()
    assert checks["default"].check((20, 50, 80, 110), ROI)["is_violation"]
    assert not checks["any0"].check((20, 50, 80, 110), ROI)["is_violation"]
    assert not checks["default"].check((20, 100, 80, 110), ROI)["is_violation"]


def test_coast_is_not_a_real_sample_and_replay_never_changes_input(monkeypatch):
    import compare_contact as exp
    monkeypatch.chdir(Path(__file__).resolve().parents[1])
    obj = dict(track_id=1, conf=.95, box=[20, 10, 40, 60], is_coasted=False)
    seq = [[obj] for _ in range(30)]
    seq[12] = [dict(obj, is_coasted=True)]
    before = deepcopy(seq)
    times = [(i * 3 + 1)/24 for i in range(30)]
    out, alerts = exp.replay(seq, times, [ROI], exp.checkers()["all0"], exp.load_settings())
    assert out == {1: "CONFIRMED"}
    assert alerts == [{"frame": 79, "track_id": 1, "box": obj["box"]}]
    assert seq == before
    with pytest.raises(ValueError):
        exp.replay(seq, times[:-1], [ROI], exp.checkers()["all0"], exp.load_settings())


def test_full_precision_overlap_not_rounded_display():
    import compare_contact as exp
    r = exp.checkers()["overlap75"].check((25.01, 10, 125.01, 90), ROI)
    assert r["overlap_ratio"] == .75 and not r["is_violation"]
