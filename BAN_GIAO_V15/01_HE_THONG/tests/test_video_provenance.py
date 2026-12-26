"""Bảo vệ nguồn dữ liệu, ranh giới chấm điểm và kế hoạch tiếp nhận clip."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import video_catalog as catalog
from evaluation import evaluate_videos as evaluation


@pytest.fixture(autouse=True)
def project_dir(monkeypatch):
    monkeypatch.chdir(ROOT)


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_disjoint_sets_and_annotated_objects():
    videos = catalog.load_catalog()
    labeled = {v["video_id"] for v in videos if v["purpose"] == catalog.LABELED}
    stress = {v["video_id"] for v in videos if v["purpose"] == catalog.STRESS}
    assert len(videos) == 6 and len(labeled) == len(stress) == 3
    assert labeled.isdisjoint(stress)
    items = catalog.validate_labels(videos)
    assert len(items) == len({i["object_id"] for i in items}) == 16
    for purpose in (catalog.LABELED, catalog.STRESS):
        meta = catalog.metadata(purpose)
        assert meta["source_type"] == "AI_GENERATED" and not meta["field_recording"]
        assert meta["ground_truth_used"] == (purpose == catalog.LABELED)
        assert meta["catalog_sha256"] == catalog.sha256(catalog.CATALOG)


@pytest.mark.parametrize("key", ["video_id", "video_path", "sha256"])
def test_duplicate_in_catalog_rejected(tmp_path, key):
    videos = catalog.load_catalog()
    videos[-1][key] = videos[0][key]
    with pytest.raises(ValueError, match=key):
        catalog.load_catalog(save(tmp_path / "copy.json", {"videos": videos}))


@pytest.mark.parametrize("error", ["location", "source_type", "field_recording", "purpose", "cross_group"])
def test_contradictory_label_source_rejected(tmp_path, error):
    videos = catalog.load_catalog()
    truth = catalog.read_json(catalog.GROUND_TRUTH)
    if error == "location":
        truth["video_sources"]["video_test"]["location"] = "địa điểm chưa xác minh"
    elif error == "cross_group":
        truth["ground_truth_items"][0]["video_id"] = "videotest4"
    else:
        truth["metadata"][error] = True if error == "field_recording" else "wrong"
    with pytest.raises(ValueError):
        catalog.validate_labels(videos, save(tmp_path / "gt.json", truth))


def test_changed_file_stops_evaluation_before_output(tmp_path, monkeypatch):
    videos = catalog.load_catalog()
    truth = catalog.read_json(catalog.GROUND_TRUTH)
    monkeypatch.chdir(tmp_path)
    save(Path(catalog.CATALOG), {"videos": videos})
    save(Path(catalog.GROUND_TRUTH), truth)
    movie = Path(videos[0]["video_path"])
    movie.parent.mkdir(parents=True)
    movie.write_bytes(b"other content")
    assert catalog.identify_video(movie) is None
    monkeypatch.setattr(evaluation, "resolve_model_path", lambda cfg: "unused.onnx")
    with pytest.raises(ValueError, match="SHA-256"):
        evaluation.run_full_evaluation(cfg={})
    assert not Path(evaluation.LOG_FILE).exists()


def test_plan_is_optional_and_duplicate_never_promoted(tmp_path, monkeypatch):
    videos = catalog.load_catalog()
    plan = catalog.read_json(catalog.PLAN)
    monkeypatch.chdir(tmp_path)
    save(Path(catalog.PLAN), plan)
    status = list(catalog.intake_status(videos))
    assert len(status) == 8 and all(s["status"] == "pending" for s in status)
    assert plan["planned"][-1]["planned_source_type"] == "DERIVED_LOOP"
    assert status[-1]["purpose"] == "soak_test"
    Path("data/videos").mkdir(parents=True)
    for s in status[:2]:
        Path(s["video_path"]).write_bytes(b"new video")
    first, second, *_ = catalog.intake_status(videos)
    assert first["status"] == "needs_review"
    assert second["status"] == "duplicate" and second["duplicate_of"] == first["video_path"]
    assert len(videos) == 6
    plan["planned"][0]["video_path"] = "./" + videos[0]["video_path"]
    with pytest.raises(ValueError):
        list(catalog.intake_status(videos, save(Path("bad.json"), plan)))


@pytest.mark.parametrize("filename,expected", [
    ("video-test.mp4", "UNVERIFIED"), ("videotest4.mp4", "AI_GENERATED")
])
def test_single_unlabeled_cannot_borrow_labels(tmp_path, monkeypatch, filename, expected):
    videos = catalog.load_catalog()
    monkeypatch.chdir(tmp_path)
    movie = Path("data/videos") / filename
    movie.parent.mkdir(parents=True)
    movie.write_bytes(b"copy")
    for v in videos:
        if v["video_id"] == "videotest4":
            v["sha256"] = catalog.sha256(movie)
    save(Path(catalog.CATALOG), {"videos": videos})
    save(Path("configs/roi_video_test.json"), {})
    save(Path("configs/roi_videotest4.json"), {})
    # Có ROI tự vẽ đúng nội dung. Hai tệp trùng tên phía trên không được chọn.
    from roi.source import FileROI
    clip = FileROI.open(movie)
    save(clip.local, {"source_sha256": clip.digest, "resolution": [100, 100],
                      "polygons": [[[0, 0], [1, 0], [1, 1]]]})
    monkeypatch.setattr(evaluation, "evaluate_single_video", lambda **kwargs: {"tracks": {}})
    monkeypatch.setattr(evaluation, "compute_metrics_from_ground_truth",
                        lambda *args: pytest.fail("Không được chấm điểm"))
    result = evaluation.run_single_video_eval_named(filename, legacy=True)
    assert result["metadata"]["source_type"] == expected
    assert not result["metadata"]["ground_truth_used"] and result["gt_eval"] is None


def test_csv_excludes_stress_and_uses_measured_rows(tmp_path, monkeypatch):
    import csv
    from scripts import generate_ground_truth_csv as exporter

    video = catalog.load_catalog()[0]
    item = {"video_id": video["video_id"], "object_id": "one", "gt_label": "NORMAL",
            "system_status": "NORMAL", "eval_result": "TN", "description": "Biển ngoài vùng"}
    data = {"metadata": catalog.metadata(catalog.LABELED), "videos": [video],
            "metrics_version_b_official": {"item_evaluations": [item]}}
    source = save(tmp_path / "result.json", data)
    out = tmp_path / "events.csv"
    monkeypatch.setattr(exporter, "JSON_PATH", source)
    monkeypatch.setattr(exporter, "CSV_PATH", out)
    exporter.generate_gt_csv()
    with out.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 1 and rows[0]["Mã clip"] == video["video_id"]
    assert "AI" in rows[0]["Nguồn"] and "Tuyến phố" not in rows[0]
    data["metadata"] = catalog.metadata(catalog.STRESS)
    save(source, data)
    with pytest.raises(ValueError):
        exporter.generate_gt_csv()


def test_csv_default_uses_v1_snapshot():
    from scripts import generate_ground_truth_csv as exporter

    assert exporter.JSON_PATH == ROOT / "artifacts/evaluation/gt_v1_1/verified/system_eval_results.json"
    assert exporter.CSV_PATH.parent != ROOT / "artifacts/evaluation"
