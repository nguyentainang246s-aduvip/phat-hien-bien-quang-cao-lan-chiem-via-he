"""Hồi quy công cụ so sánh cấu hình. Không thay YAML hoặc chạy suy luận khi không cần."""
from copy import deepcopy
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from evaluation import compare_settings as compare
from evaluation import evaluate_videos as evaluation
from utils.config_loader import load_settings
from video_catalog import LABELED, STRESS, load_catalog


@pytest.fixture(autouse=True)
def use_project(monkeypatch):
    monkeypatch.chdir(ROOT)


@pytest.mark.parametrize("name", list(compare.PROFILES))
def test_profiles_never_mutate_base_or_relax_observation_rule(name):
    base = load_settings()
    original = deepcopy(base)
    case = compare.profile_settings(base, name)
    assert base == original
    assert case["temporal"]["confirm_seconds"] == base["temporal"]["confirm_seconds"]
    assert case["temporal"]["min_observation_ratio"] == base["temporal"]["min_observation_ratio"]
    assert case["tracking"] == base["tracking"]
    assert case["enhancements"]["motion_filter"] == base["enhancements"]["motion_filter"]
    if name.startswith("skip_"):
        assert case["performance"]["frame_skip"] == int(name.split("_")[1])
    elif name == "roi_crop":
        expected = deepcopy(original)
        expected["enhancements"]["roi_crop"]["enabled"] = True
        assert case == expected
    elif name == "single_scale":
        assert not case["enhancements"]["zero_retraining"]["enable_multiscale_confirm"]
    elif name == "activation_30":
        assert case["enhancements"]["hysteresis_tracking"]["activation_conf"] == 0.30
        assert case["enhancements"]["hysteresis_tracking"]["retention_conf"] == 0.08
    elif name == "avg_50":
        assert case["temporal"]["min_avg_confidence"] == 0.50
    elif name == "overlap_40":
        assert case["spatial"]["overlap_threshold"] == 0.40
    else:
        assert case == original
    case["detector"]["imgsz"] += 1
    assert base == original


def alert(x, frame=73, tid=1):
    return {"box": [x, 0, x + 30, 30], "frame": frame, "track_id": tid}


def test_one_to_one_location_matching_ignores_track_numbers_and_order():
    before = [alert(0), alert(100)]
    after = [alert(101, tid=99), alert(10, frame=79, tid=12)]
    out = compare.compare_alerts(before, after)
    assert out == dict(matched=2, lost=[], added=[], max_delay_frames=6)


def test_same_count_can_hide_lost_and_added_locations():
    before = [alert(0), alert(100)]
    after = [alert(0), alert(1)]
    out = compare.compare_alerts(before, after)
    assert out["matched"] == 1 and out["lost"] == [before[1]]
    assert out["added"] == [after[1]]


@pytest.mark.parametrize("before,after", [([], []), ([alert(7)], []), ([], [alert(1)])])
def test_empty_alert_sets(before, after):
    assert compare.compare_alerts(before, after) == dict(matched=0, lost=before, added=after,
                                                         max_delay_frames=None)


def test_costs_are_weighted_by_total_video_duration_and_wall_time():
    clips = [
        dict(video_id=str(i), frames=240, duration_sec=10, process_cpu_sec=cpu, wall_sec=wall,
             tracker_p95_ms=p95, inference_count=80, tracker_imgsz_counts={"640": 78, "960": 2},
             clahe_count=0, alerts=[])
        for i, (cpu, wall, p95) in enumerate([(10, 2, 35), (30, 6, 55)])
    ]
    totals = compare.aggregate(clips)
    assert totals["cpu_sec_per_video_sec"] == 2
    assert totals["source_frames_per_wall_sec"] == 60
    assert totals["worst_clip_tracker_p95_ms"] == 55
    assert totals["tracker_imgsz_counts"] == {"640": 156, "960": 4}


@pytest.mark.parametrize("legacy,objects,positives", [(False, 45, 43), (True, 16, 14)])
def test_scoring_scope_and_load_cohorts_remain_separate(monkeypatch, legacy, objects, positives):
    def fake_eval(path, roi, *, cfg, crop_dir, diagnostics):
        assert crop_dir is None
        stress = "videotest" in path
        diagnostics.update(inference_count=80, tracker_imgsz_counts={"640": 80}, clahe_count=0,
                           alerts=[alert(0)] if stress else [], first_confirmed_frame={},
                           wall_sec=5, process_cpu_sec=8, multiscale_active_at_end=True)
        return dict(configuration={"frame_skip": 2, "enable_multiscale_confirm": True},
                    total_frames=240, duration_sec=10, tracks={}, latency_stats={"tracker_p95_ms": 10})
    monkeypatch.setattr(compare, "evaluate_single_video", fake_eval)
    report = compare.run_profile(load_settings(), load_catalog(), legacy=legacy)
    first = report["metrics"]["rows"][0]
    assert (first["total_detections"], first["avg_conf"], first["avg_overlap"]) == (0, 0, 0)
    assert report["metrics"]["total_ground_truth_objects"] == objects
    assert report["metrics"]["false_negatives"] == positives
    assert report["metrics"]["false_positives"] == 0
    assert sum(report["groups"][STRESS]["alert_counts"].values()) == 3
    assert sum(report["groups"][LABELED]["alert_counts"].values()) == 0
    assert report["combined_cost"]["frames"] == 1440
    changed = deepcopy(report)
    changed["metrics"]["rows"][0]["eval_result"] = "TP"
    assert len(compare.compare_runs(report, changed)["changed_labels"]) == 1
    changed["clips"][0]["frames"] -= 1
    with pytest.raises(ValueError, match="Khác thời lượng"):
        compare.compare_runs(report, changed)


def test_incomplete_or_silent_fallback_is_rejected(monkeypatch):
    def bad_eval(*args, diagnostics, **kwargs):
        diagnostics.update(inference_count=80, multiscale_active_at_end=False)
        return dict(total_frames=240, configuration={"frame_skip": 2, "enable_multiscale_confirm": True})
    monkeypatch.setattr(compare, "evaluate_single_video", bad_eval)
    with pytest.raises(RuntimeError, match="tự tắt"):
        compare.run_profile(load_settings(), load_catalog())


def test_output_must_be_new_json(tmp_path, monkeypatch):
    existing = tmp_path / "keep.json"
    existing.write_text("preserve", encoding="utf8")
    monkeypatch.setattr(sys, "argv", ["compare_settings", "--output", str(existing)])
    with pytest.raises(SystemExit):
        compare.main()
    assert existing.read_text(encoding="utf8") == "preserve"


def test_no_crop_mode_measures_exact_frame_and_inference_counts(monkeypatch):
    import cv2
    monkeypatch.setattr(cv2, "imwrite", lambda *a: pytest.fail("Không được ghi ảnh"))
    data = {}
    report = evaluation.evaluate_single_video("data/videos/video test.mp4",
                                              "configs/roi_video_test_version_b.json",
                                              frame_skip=79, crop_dir=None, diagnostics=data)
    assert report["total_frames"] == 240
    assert data["inference_count"] == sum(data["tracker_imgsz_counts"].values()) == 3
    assert data["process_cpu_sec"] > 0 and data["wall_sec"] > 0
    assert data["first_confirmed_frame"] == {} and not data["alerts"]
    assert all(not track["best_crop_path"] for track in report["tracks"].values())


def test_crop_profile_rejects_even_one_uncropped_inference(monkeypatch):
    cfg = compare.profile_settings(load_settings(), "roi_crop")

    def partial_crop(*args, diagnostics, **kwargs):
        diagnostics.update(inference_count=80, multiscale_active_at_end=True, roi_crop_count=79)
        return dict(total_frames=240, configuration={"frame_skip": 2, "enable_multiscale_confirm": True})

    monkeypatch.setattr(compare, "evaluate_single_video", partial_crop)
    with pytest.raises(RuntimeError, match="ROI"):
        compare.run_profile(cfg, load_catalog())


def test_roi_comparison_rejects_enabled_baseline(monkeypatch):
    cfg = load_settings()
    cfg["enhancements"]["roi_crop"]["enabled"] = True
    monkeypatch.setattr(compare, "load_settings", lambda: cfg)
    monkeypatch.setattr(compare, "run_profile", lambda *a, **kw: pytest.fail("Already enabled"))
    with pytest.raises(ValueError, match="ROI"):
        compare.run(["default", "roi_crop"], 1)


def test_exported_comparison_version_follows_active_labels(monkeypatch):
    monkeypatch.setattr(compare, "run_profile", lambda *a, **k: {"metrics": {
        "rows": [], "true_positives": 0, "false_positives": 0, "false_negatives": 43, "true_negatives": 2},
        "combined_cost": {"cpu_sec": 1, "wall_sec": 1, "source_frames_per_wall_sec": 1, "alert_counts": {}},
        "clips": []})
    meta = compare.run(["default"], 1)["metadata"]
    assert meta["ground_truth_version"] == "1.1"
    assert meta["ground_truth_file"] == "configs/ground_truth/v1.1/labels.json"
