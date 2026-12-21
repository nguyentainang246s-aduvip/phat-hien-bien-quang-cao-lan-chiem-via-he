"""Regression checks for isolated ByteTrack comparisons on the frozen video set."""
from copy import deepcopy
from pathlib import Path
import sys

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


def test_experiments_pass_actual_tracker_files_and_leave_settings_unchanged(tmp_path, monkeypatch):
    import compare_bytetrack as exp
    monkeypatch.chdir(ROOT)
    base = exp.load_settings()
    original = deepcopy(base)
    source = Path(base["tracking"]["tracker_config"])
    data = source.read_bytes()
    profiles = exp.make_profiles(base, tmp_path)
    assert base == original and source.read_bytes() == data
    assert profiles["default"] == original
    for name, cfg in profiles.items():
        tracker = cfg["tracking"]
        loaded = yaml.safe_load(Path(tracker["tracker_config"]).read_bytes())
        expected = dict(yaml.safe_load(data), **exp.VARIANTS[name])
        assert loaded == expected
        assert all(tracker[k] == v for k, v in loaded.items() if k != "tracker_type")
        assert dict(cfg, tracking=original["tracking"]) == original
    with pytest.raises(FileExistsError):
        exp.make_profiles(base, tmp_path)


def test_rejects_crop_in_full_frame_experiment(tmp_path, monkeypatch):
    import compare_bytetrack as exp
    monkeypatch.chdir(ROOT)
    cfg = exp.load_settings()
    cfg["enhancements"]["roi_crop"]["enabled"] = True
    with pytest.raises(ValueError, match="ROI"):
        exp.make_profiles(cfg, tmp_path)


def test_guard_rejects_missing_or_duplicate_ground_truth_rows():
    import compare_bytetrack as exp
    rows = [{"video_id":"v", "object_id":"A", "gt_label":"VIOLATION", "eval_result":"FN"},
            {"video_id":"v", "object_id":"B", "gt_label":"NORMAL", "eval_result":"TN"}]
    assert exp.label_map(rows + [dict(rows[0], gt_label="BACKGROUND")], rows) == {("v","A"):"FN", ("v","B"):"TN"}
    for bad in (rows[:1], rows + rows[:1], [rows[0],dict(rows[1], gt_label="VIOLATION")]):
        with pytest.raises(ValueError):
            exp.label_map(bad, rows)


def test_probe_counts_disappearing_sign_as_missing_even_when_coasting(monkeypatch):
    import bytetrack_pair_probe as probe
    monkeypatch.chdir(ROOT)
    result = probe.exercise(probe.load_settings(), [[("A", 10, .9)]] * 4 + [[]] + [[("A", 10, .9)]])
    assert result["observations"] == {"A": 5}
    assert result["id_reuse"] == []
    assert result["steps"][4]["seen"] == {}
    assert result["steps"][5]["seen"] == {"A": 1}


def test_probe_tracks_true_sign_identity_when_scores_change_order(monkeypatch):
    import bytetrack_pair_probe as probe
    monkeypatch.chdir(ROOT)
    order1 = [("A", 10, .9), ("B", 36, .6)]
    order2 = [("B", 36, .95), ("A", 10, .65)]
    result = probe.exercise(probe.load_settings(), [order1, order2] * 16)
    assert result["observations"] == {"A": 32, "B": 32}
    assert not result["id_reuse"]
    assert result["steps"][0]["seen"] == result["steps"][-1]["seen"]
    assert sorted(e["sign"] for e in result["alerts"]) == ["A", "B"]


def test_probe_flags_an_identity_inherited_by_a_different_sign(monkeypatch):
    import bytetrack_pair_probe as probe
    monkeypatch.chdir(ROOT)
    result = probe.exercise(probe.load_settings(), [[("A", 10, .9)]] * 22 + [[("B", 10, .9)]] * 12)
    assert result["id_reuse"] == [1]
    assert result["alerts"][0]["sign"] == "B"
    assert result["alerts"][0]["step"] == 25
