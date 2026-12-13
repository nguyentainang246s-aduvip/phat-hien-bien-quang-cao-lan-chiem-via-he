"""Kiểm tra chấm cảnh báo theo đối tượng mà không cần nạp trọng số hoặc video."""
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from evaluation import evaluate_videos as evaluation
from evaluation.scoring import (
    compute_metrics_from_ground_truth, export_metrics, match_gt_to_tracks_robust,
    wilson_score_interval,
)


def label(oid="item", vid="clip", kind="VIOLATION", start=0.0, end=10.0, x=0):
    return dict(video_id=vid, object_id=oid, ground_truth_label=kind,
                approx_box_xyxy=[x, 0, x + 50, 50], appearance_time_range_sec=[start, end],
                expected_track_id=999)


def track(status="CONFIRMED", first=1, last=240, x=0):
    return dict(final_status=status, first_frame=first, last_frame=last,
                boxes=[[x, 0, x + 50, 50]])


def result(tracks, seconds=3.0):
    return dict(total_frames=240, duration_sec=10.0, configuration={"confirm_seconds": seconds}, tracks=tracks)


def score(tmp_path, labels, by_video):
    path = tmp_path / "gt.json"
    path.write_text(json.dumps({"ground_truth_items": labels}), encoding="utf-8")
    return compute_metrics_from_ground_truth(by_video, path)


def test_one_clip_does_not_create_false_negatives_or_tns_from_other_clips(tmp_path):
    m = score(tmp_path, [label(), label("two", "other"), label("three", "other", "NORMAL")],
              {"clip": result({3: track()})})
    assert (m["total_ground_truth_objects"], m["true_positives"], m["evaluation_row_count"]) == (1, 1, 1)
    assert m["false_negatives"] == m["true_negatives"] == 0
    assert m["item_evaluations"][0]["matched_track_id"] == 3


@pytest.mark.parametrize("start,end,first,last", [(7, 9, 1, 24), (1, 2, 120, 150),
                                                 (1, 2, 1, 24), (2, 4, 1, 1)])
def test_non_overlapping_times_cannot_match(tmp_path, start, end, first, last):
    m = score(tmp_path, [label(start=start, end=end)], {"clip": result({1: track(first=first, last=last)})})
    assert (m["true_positives"], m["false_negatives"], m["false_positives"]) == (0, 1, 1)
    assert m["unmatched_confirmed_count"] == 1


def test_single_sample_inside_window_and_score_is_not_probability():
    t = track(first=24, last=24)
    match = match_gt_to_tracks_robust([label()], {2: t})
    assert match["item"]["matched_track_id"] == 2
    score = match_gt_to_tracks_robust([label()], {2: track()})["item"]["match_score"]
    assert 1 < score <= 1.3


@pytest.mark.parametrize("seconds,short", [(3, True), (2.63, False), (0, False), (4, True)])
def test_short_window_stays_fn_and_uses_runtime_seconds(tmp_path, seconds, short):
    m = score(tmp_path, [label(start=7.29, end=9.92)], {"clip": result({}, seconds)})
    row = m["item_evaluations"][0]
    assert (row["label_duration_sec"], row["system_status"], row["eval_result"]) == (2.63, "UNKNOWN", "FN")
    assert row["short_positive_window"] is short
    assert m["short_positive_ids"] == (["item"] if short else [])
    assert m["unmatched_fn_count"] == m["false_negatives"] == 1


def test_unmatched_normal_counts_as_no_alert_but_never_as_recognized(tmp_path):
    m = score(tmp_path, [label(kind="NORMAL"), label("other", kind="NORMAL", x=500)],
              {"clip": result({8: track("NORMAL")})})
    assert (m["true_negatives"], m["matched_gt_count"], m["unmatched_tn_count"]) == (2, 1, 1)
    row = m["item_evaluations"][1]
    assert row["system_status"] == "UNKNOWN" and row["matched_track_id"] is None
    assert row["match_score"] is None and row["eval_result"] == "TN"
    assert m["recall"] is None and m["precision"] is None and m["f1_score"] is None
    assert export_metrics(m)["precision_wilson_95_ci"] == [None, None]


def test_mixed_counts_and_distinct_units(tmp_path):
    items = [label(), label("neg", kind="NORMAL", x=300), label("miss", x=600)]
    tracks = {1: track(), 2: track(x=300), 3: track("SUSPECTED", x=600),
              4: track(x=900), 5: track("NORMAL", x=1200), 6: track("MOVING", x=1500)}
    m = score(tmp_path, items, {"clip": result(tracks)})
    assert (m["total_ground_truth_objects"], m["evaluation_row_count"], m["total_tracks"]) == (3, 4, 6)
    assert [x["eval_result"] for x in m["item_evaluations"]] == ["TP", "FP", "FN", "FP"]
    assert m["unmatched_fn_count"] == 0 and m["unmatched_confirmed_count"] == 1
    assert (m["precision"], m["recall"], m["f1_score"]) == pytest.approx((1/3, 1/2, 2/5))


def test_one_to_one_competing_labels_do_not_reuse_track(tmp_path):
    m = score(tmp_path, [label(), label("short", start=7.29, end=9.92, x=2)],
              {"clip": result({3: track()})})
    assert [(r["matched_track_id"], r["eval_result"]) for r in m["item_evaluations"]] == [(3, "TP"), (None, "FN")]


def test_two_confirmations_for_one_gt_count_one_extra_fp(tmp_path):
    m = score(tmp_path, [label()], {"clip": result({1: track(), 2: track(x=1)})})
    assert (m["true_positives"], m["unmatched_confirmed_count"], m["false_positives"]) == (1, 1, 1)
    assert m["item_evaluations"][1]["row_type"] == "unmatched_alert"


@pytest.mark.parametrize("labels,data", [
    ([label()], {}), ([label()], {"other": result({})}), ([label()], {"clip": None}),
    ([label(), label()], {"clip": result({})}), ([label(kind="typo")], {"clip": result({})}),
    ([label(start=8, end=7)], {"clip": result({})}),
])
def test_missing_or_inconsistent_inputs_are_not_scored(tmp_path, labels, data):
    with pytest.raises(ValueError):
        score(tmp_path, labels, data)


def test_wilson_interval_and_zero_denominator():
    assert wilson_score_interval(13, 15) == pytest.approx((0.6212, 0.9626), abs=0.0001)
    assert wilson_score_interval(13, 14) == pytest.approx((0.6853, 0.9873), abs=0.0001)
    assert wilson_score_interval(13, 14, 0.90)[0] > wilson_score_interval(13, 14)[0]
    assert wilson_score_interval(0, 0) == (None, None)
    with pytest.raises(ValueError):
        wilson_score_interval(2, 1)


def test_frozen_gt_defaults_all_labels_and_no_invented_tracks(monkeypatch):
    monkeypatch.chdir(ROOT)
    gt = json.loads((ROOT / evaluation.GROUND_TRUTH_FILE).read_text(encoding="utf-8"))
    m = compute_metrics_from_ground_truth({key: result({}) for key in gt["video_sources"]}, evaluation.GROUND_TRUTH_FILE)
    assert (m["false_negatives"], m["true_negatives"], m["total_tracks"]) == (14, 2, 0)
    assert m["short_positive_ids"] == ["V2_OBJ_8"] and m["evaluation_row_count"] == 16
    assert m["precision"] is None and m["f1_score"] == 0
    assert m["unmatched_tn_count"] == 2
