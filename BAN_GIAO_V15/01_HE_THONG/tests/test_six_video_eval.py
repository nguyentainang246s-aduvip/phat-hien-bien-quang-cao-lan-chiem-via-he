"""Mục 22.2. Chấm bộ đã chốt, giữ đường đối chứng 3 clip và thử tải."""
import csv
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from dashboard import web_app as web
from evaluation import evaluate_videos as ev
from tracking import tracker
from video_catalog import load_catalog
from frozen_gt import LABEL_SHA256, VERSION


CURRENT = dict(ground_truth_version=VERSION, ground_truth_sha256=LABEL_SHA256,
               scoring_protocol="object_alert_v4", evaluation_mode="batch")

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def detector(monkeypatch):
    monkeypatch.chdir(ROOT)
    monkeypatch.setattr(tracker, "YOLO", lambda _: SimpleNamespace(names={0: "sign"}))
    monkeypatch.setattr(tracker.ObjectTracker, "track", lambda *args, **kwargs: [])


def test_default_scores_six_and_reports_each_clip_and_repeat(detector, tmp_path):
    updates = []
    report = ev.run_full_evaluation(out_dir=tmp_path, progress_callback=lambda *a: updates.append(a))
    mb = report["metrics_version_b_official"]
    assert report["metadata"]["ground_truth_version"] == "1.1"
    assert report["metadata"]["scoring_protocol"] == "object_alert_v4"
    assert report["metadata"]["median_iou_threshold"] == .5
    assert len(report["videos"]) == 6
    assert mb["total_ground_truth_objects"] == 45
    assert (mb["false_negatives"], mb["true_negatives"]) == (43, 2)
    assert [v["metrics"]["total_ground_truth_objects"] for v in report["videos"]] == [6, 5, 9, 9, 5, 11]
    assert report["stability_analysis"]["metric_consistency"]["fn_across_trials"] == [43] * 3
    pct = [u[0] for u in updates]
    assert pct == sorted(pct) and pct[-1] == 100
    assert len({u[1] for u in updates if u[0] < 100}) == 19
    for name, count in (("per_video.csv", 6), ("per_object.csv", 45)):
        with (tmp_path / name).open(encoding="utf-8-sig") as f:
            assert len(list(csv.DictReader(f))) == count
    assert "Không gộp các clip thử tải" not in next(tmp_path.glob("*.md")).read_text("utf-8")


@pytest.mark.parametrize("i,n", list(enumerate([6, 5, 9, 9, 5, 11])))
def test_each_clip_including_former_stress_uses_frozen_roi(detector, monkeypatch, i, n):
    v = load_catalog()[i]
    monkeypatch.setattr(ev, "evaluate_single_video", lambda **kw: dict(tracks={}, roi=kw["roi_config_path"]))
    r = ev.run_single_video_eval_named(Path(v["video_path"]).name)
    assert r["metadata"]["ground_truth_version"] == "1.1"
    assert r["metadata"]["ground_truth_used"]
    assert r["metadata"]["scoring_protocol"] == "object_alert_v4"
    assert r["metadata"]["median_iou_threshold"] == .5
    assert r["gt_eval"]["total_ground_truth_objects"] == n
    assert Path(r["results"]["roi"]).resolve() == Path(v["roi_path"]).resolve()


def test_failed_manifest_never_falls_back_to_legacy(tmp_path, monkeypatch):
    import shutil
    monkeypatch.chdir(tmp_path)
    shutil.copytree(ROOT / "configs", "configs", ignore=shutil.ignore_patterns("local_roi"))
    path = Path("configs/ground_truth/v1.1/labels.json")
    path.write_bytes(path.read_bytes() + b" ")
    monkeypatch.setattr(ev, "resolve_model_path", lambda cfg: "unused")
    with pytest.raises(ValueError, match="SHA-256"):
        ev.run_full_evaluation(cfg={}, out_dir=tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_dashboard_routes_profiles_and_isolates_runs(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(web, "_EVAL_STATE", dict(web._EVAL_STATE, logs=[]))
    monkeypatch.setattr(web, "dashboard_settings", lambda: {})
    seen = []
    def batch(**kw):
        directory = Path(kw["out_dir"])
        assert directory.is_dir() and not (directory / "COMPLETE").exists()
        seen.append((kw["legacy"], directory))
        result = {"metadata": {} if kw["legacy"] else CURRENT, "videos": [{}] * (3 if kw["legacy"] else 6)}
        (directory / "system_eval_results.json").write_text(json.dumps(result))
        return result
    monkeypatch.setattr(ev, "run_full_evaluation", batch)
    for mode in ["batch", "legacy"]:
        web._eval_worker_func(mode, "")
        assert web._EVAL_STATE["status"] == "completed", web._EVAL_STATE["error"]
        assert (seen[-1][1] / "COMPLETE").exists()
    assert [x[0] for x in seen] == [False, True]
    assert len(web.latest_batch_result()["videos"]) == 6
    assert seen[0][1] != seen[1][1]


@pytest.mark.parametrize("changes", [
    {"ground_truth_version": "1.0"}, {"ground_truth_sha256": "0"*64},
    {"scoring_protocol": "object_alert_v2"}, {"scoring_protocol": "object_alert_v3"},
    {"evaluation_mode": "single"},
])
def test_web_skips_stale_completed_batches(tmp_path, monkeypatch, changes):
    monkeypatch.setattr(web, "EVAL_RUNS", tmp_path)
    monkeypatch.setattr(web, "EVAL_SNAPSHOT", tmp_path/"absent")
    for suffix, meta in [("1", CURRENT), ("2", dict(CURRENT, **changes))]:
        path = tmp_path / ("web-batch-" + suffix)
        path.mkdir()
        (path / "COMPLETE").touch()
        (path / "system_eval_results.json").write_text(json.dumps(dict(metadata=meta, videos=[{}]*6)))
    assert web.latest_batch_result()["metadata"] == CURRENT
