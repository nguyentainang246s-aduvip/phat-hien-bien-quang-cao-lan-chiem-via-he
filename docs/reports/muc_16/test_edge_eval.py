"""Kiểm tra cách đếm và điều kiện lựa chọn cấu hình Edge."""
from pathlib import Path

import pytest

from compare_edge import compare, gates, load, rows
from edge_eval import persistence, states_by_ref

HERE = Path(__file__).resolve().parent


def test_missing_and_downgrade_both_interrupt_confirmation():
    states = ["SUSPECTED", "CONFIRMED", None, None, "CONFIRMED", "SUSPECTED", "CONFIRMED"]
    assert persistence(states) == dict(eligible=7, confirmed=3, absent=2, drops=2)


def test_coasting_and_temporary_ids_are_not_positive_observations():
    box = [2, 5, 30, 45]
    item = dict(box=box, key="01.7")
    tracks = [dict(id=i, coast=coast, b=box, state="CONFIRMED")
              for i, coast in [(2, True), (-1, False), (0, False), (2, False)]]
    trace = [dict(f=i+1, t=i, tracks=[t]) for i, t in enumerate(tracks)]
    assert states_by_ref(trace, [item])["01.7"] == [(0, None), (1, None), (2, None), (3, "CONFIRMED")]


def test_reports_match_samples_and_manifests():
    assert compare(HERE) == load(HERE / "decision.json")


@pytest.mark.parametrize("failure", ["missed", "fp", "review", "repeats", "unmatched"])
def test_reject_extra_or_missing_alert(failure):
    clips = load(HERE / "clips/metrics.json")
    long = {"default": load(HERE.parent / "muc_15/skip2/summary.json"), "edge": load(HERE / "skip11/summary.json")}
    clips["edge"][failure] = ["01.7"] if failure == "missed" else 1
    assert not gates(long, clips)["all_targets" if failure == "missed" else "no_other_events"]


def test_identical_count_can_hide_instability():
    long = {"default": load(HERE.parent / "muc_15/skip2/summary.json"), "edge": load(HERE / "skip11/summary.json")}
    long["edge"]["signs"]["7"]["cycles_confirmed"] = 1
    assert not gates(long, load(HERE / "clips/metrics.json"))["red_sign"]


def test_only_three_static_small_targets():
    signs = rows(HERE / "clips/signs.csv")
    for t in signs:
        expected = t["group"] == "inside" and int(t["short_px"]) < 32
        assert (t["small"] == "True") == expected
        assert int(t["confirmed"]) <= int(t["live"])
    assert len(signs) == 87


def test_monitor_preset_reproduces_every_trace_and_alert():
    direct = load(HERE / "clips/monitor.json")
    preset = load(HERE / "preset/monitor.json")
    assert preset["inputs"] == direct["inputs"] and len(preset["runs"]) == 7
    assert preset["preset"] and not direct["preset"]
    for key, result in preset["runs"].items():
        for field in ("trace_sha256", "frames", "steps", "crop", "deliveries"):
            assert result[field] == direct["runs"][key][field]
    check = load(HERE / "preset/check.json")
    assert check["alerts"] == 16 and check["images"] == 48


def test_05_replay_separates_coasting_and_live_confirmation():
    probe = load(HERE / "clips/probe_05.json")
    for model in probe.values():
        assert model["alerts"] == [73] and model["confirmed"] == 3
        assert [t["frame"] for t in model["points"] if t["coast"]] == [85, 97, 133, 145]
        assert [t["frame"] for t in model["points"] if t["state"] == "CONFIRMED"
                and not t["coast"]] == [73, 217, 229]
