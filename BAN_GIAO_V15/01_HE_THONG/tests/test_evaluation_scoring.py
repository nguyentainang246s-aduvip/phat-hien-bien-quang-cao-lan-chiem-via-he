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


def test_single_sample_inside_window_scores_exact_iou():
    t = track(first=24, last=24)
    match = match_gt_to_tracks_robust([label()], {2: t})
    assert match["item"]["matched_track_id"] == 2
    score = match_gt_to_tracks_robust([label()], {2: track()})["item"]["match_score"]
    assert score == 1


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
              {"clip": sampled_result({3: sampled(range(80))})})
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


@pytest.mark.parametrize("file,positives,short", [
    (evaluation.GROUND_TRUTH_FILE, 43, []),
    (evaluation.GROUND_TRUTH, 14, ["V2_OBJ_8"]),
])
def test_frozen_gt_defaults_all_labels_and_no_invented_tracks(monkeypatch, file, positives, short):
    monkeypatch.chdir(ROOT)
    gt = json.loads((ROOT / file).read_text(encoding="utf-8"))
    m = compute_metrics_from_ground_truth({key: result({}) for key in gt["video_sources"]}, file)
    assert (m["false_negatives"], m["true_negatives"], m["total_tracks"]) == (positives, 2, 0)
    assert m["short_positive_ids"] == short and m["evaluation_row_count"] == positives + 2
    assert m["precision"] is None and m["f1_score"] == 0
    assert m["unmatched_tn_count"] == 2


def sampled(steps, x=0, status="CONFIRMED", width=50):
    frames = [1 + 3 * k for k in steps]
    return dict(track(status, frames[0], frames[-1], x), observed_steps=list(steps),
                total_detections=len(steps), boxes=[[x, 0, x + width, 50] for _ in steps])


def sampled_result(tracks):
    return dict(result(tracks), inference_times=[(1 + 3 * k) / 24 for k in range(80)])


@pytest.mark.parametrize("reverse", [True, False])
@pytest.mark.parametrize("dense_status", ["CONFIRMED", "SUSPECTED"])
def test_only_median_iou_ranks_eligible_tracks(tmp_path, reverse, dense_status):
    # Both pass 0.50. Coverage and confirmation must not outweigh better localization.
    other = "SUSPECTED" if dense_status == "CONFIRMED" else "CONFIRMED"
    sparse = sampled([47, 63, 79], 3, other)
    dense = sampled(range(77), 10, dense_status)
    tracks = {999: sparse, 7: dense} if reverse else {7: dense, 999: sparse}
    m = score(tmp_path, [label()], {"clip": sampled_result(tracks)})
    row = m["item_evaluations"][0]
    assert row["matched_track_id"] == 999
    assert (row["observations_in_window"], row["inference_steps_in_window"]) == (3, 80)
    assert row["temporal_iou"] == pytest.approx(3/80, abs=.00051)
    assert m["false_positives"] == m["false_negatives"] == int(other != "CONFIRMED")


def test_hole_in_track_has_no_real_overlap(tmp_path):
    r = sampled_result({7: sampled([0, 1, 79])})
    m = score(tmp_path, [label(start=2, end=8)], {"clip": r})
    assert m["false_negatives"] == m["unmatched_confirmed_count"] == 1


def test_window_uses_real_timestamps_and_outside_samples_in_union(tmp_path):
    r = dict(result({1: sampled([0, 2, 3])}), inference_times=[.04, .12, .55, .8, .97])
    row = score(tmp_path, [label(start=.12, end=.8)], {"clip": r})["item_evaluations"][0]
    assert (row["observations_in_window"], row["inference_steps_in_window"]) == (2, 3)
    assert row["temporal_iou"] == .5  # 2 / (3 + 1)
    assert row["match_method"] == "median_iou_bipartite"


def test_spatial_evidence_must_also_be_inside_label_window(tmp_path):
    t = sampled([0, 1, 30])
    t["boxes"][-1] = [300, 0, 350, 50]
    r = sampled_result({7: t})
    m = score(tmp_path, [label(start=3, end=4)], {"clip": r})
    assert m["false_negatives"] == m["unmatched_confirmed_count"] == 1


def test_single_observation_can_match_a_short_label(tmp_path):
    r = sampled_result({7: sampled([1])})
    m = score(tmp_path, [label(start=.12, end=.20)], {"clip": r})
    assert m["item_evaluations"][0]["temporal_iou"] == 1


@pytest.mark.parametrize("steps", [[0, 0], [3, 1], [0, 80], [-1, 5], [0], None])
def test_invalid_observation_history_is_not_silently_scored(tmp_path, steps):
    t = sampled([0, 1])
    t["observed_steps"] = steps
    with pytest.raises(ValueError):
        score(tmp_path, [label()], {"clip": sampled_result({7: t})})


@pytest.mark.parametrize("times", [[.2, .2], [.2, .1], [.1, float("nan")], None])
def test_invalid_or_missing_timeline_cannot_revert_to_interval_scoring(tmp_path, times):
    r = dict(result({1: sampled([0, 1])}), inference_times=times)
    with pytest.raises(ValueError):
        score(tmp_path, [label()], {"clip": r})


@pytest.mark.parametrize("stride", [1, 3, 12])
def test_coverage_counts_inferences_not_decoded_frames(tmp_path, stride):
    frames = list(range(1, 241, stride))
    t = dict(sampled(range(len(frames))), last_frame=frames[-1], coasted_boxes=50)
    r = dict(result({1: t}), inference_times=[f / 24 for f in frames])
    row = score(tmp_path, [label()], {"clip": r})["item_evaluations"][0]
    assert row["inference_steps_in_window"] == row["observations_in_window"] == len(frames)
    assert row["temporal_iou"] == 1


def test_long_track_with_wrong_location_cannot_outweigh_correct_sparse_track(tmp_path):
    r = sampled_result({2: sampled(range(80), x=100), 5: sampled([1, 48, 79])})
    m = score(tmp_path, [label()], {"clip": r})
    assert m["item_evaluations"][0]["matched_track_id"] == 5
    assert m["unmatched_confirmed_count"] == 1


@pytest.mark.parametrize("width,accepted", [(1, False), (24.999, False), (25, True), (30, True)])
def test_no_center_or_rounding_bypass_at_half_iou(tmp_path, width, accepted):
    data = sampled_result({1: sampled([0, 1], width=width)})
    m = score(tmp_path, [label()], {"clip": data})
    assert (m["true_positives"], m["false_positives"], m["false_negatives"]) == (
        int(accepted), int(not accepted), int(not accepted))
    if accepted:
        row = m["item_evaluations"][0]
        assert row["match_score"] == row["spatial_iou"] == width / 50


def test_median_includes_zero_overlaps_and_only_in_window_boxes(tmp_path):
    t = sampled([0, 1, 2, 3, 4])
    t["boxes"][1:4] = [[0, 0, 24, 50], [0, 0, 24, 50], [0, 0, 50, 50]]
    data = dict(result({1: t}), inference_times=[0, 1, 2, 3, 4])
    assert score(tmp_path, [label(start=1, end=3)], {"clip": data})["false_negatives"] == 1
    t["boxes"][1:4] = [[75, 0, 125, 50], [0, 0, 50, 50], [75, 0, 125, 50]]
    assert score(tmp_path, [label(start=1, end=3)], {"clip": data})["false_negatives"] == 1
    row = score(tmp_path, [label(start=1, end=2)], {"clip": data})["item_evaluations"][0]
    assert row["match_score"] == .5 and row["observations_in_window"] == 2


def test_maximum_cardinality_before_total_iou(tmp_path):
    # The best single edge is 1.0 but using it would strand the second label.
    data = sampled_result({1: sampled([0]), 2: sampled([0], x=15)})
    m = score(tmp_path, [label(x=0), label("left", x=-15)], {"clip": data})
    assert [r["matched_track_id"] for r in m["item_evaluations"]] == [2, 1]


def test_legacy_partial_window_cannot_borrow_unlocated_boxes(tmp_path):
    with pytest.raises(ValueError, match="quan sát"):
        score(tmp_path, [label(start=1, end=2)], {"clip": result({1: track()})})


def test_explicit_reviewed_empty_has_only_unmatched_alerts(tmp_path):
    path = tmp_path / "empty.json"
    path.write_text(json.dumps({"metadata": {"empty": ["clip"], "human_reviewed": True,
                                            "approved": ["clip"]}, "ground_truth_items": []}))
    m = compute_metrics_from_ground_truth({"clip": sampled_result({1: sampled([0])})}, path)
    assert (m["total_ground_truth_objects"], m["true_negatives"], m["false_positives"]) == (0, 0, 1)
    assert m["recall"] is None
    assert compute_metrics_from_ground_truth({"clip": sampled_result({})}, path)["evaluation_row_count"] == 0
    with pytest.raises(ValueError):
        compute_metrics_from_ground_truth({"other": sampled_result({})}, path)
