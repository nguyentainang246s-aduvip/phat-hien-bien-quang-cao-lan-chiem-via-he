"""Đối chiếu biên bản mục 18 với log, tệp gốc và các điều kiện xuất bản."""
from collections import Counter
import csv
import json
import statistics
from pathlib import Path
from zipfile import ZipFile

import pytest
from snapshot import HERE, MANIFEST, NAME, check_zip, inventory, read, sha


def rows(name):
    with (HERE / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def test_thirteen_distinct_sources_and_restoration():
    files = inventory()
    assert len([k for k in files if k.endswith(".mp4")]) == 13
    restored = read(HERE / "restored.json")["files"]
    assert len(restored) == 3
    assert all(files[i["video_path"]] == i["sha256"] for i in restored)
    assert not any(k.endswith((".db", ".log", ".pyc", ".jpg")) for k in files)


def test_two_separate_evaluation_groups():
    data = read(HERE / "evaluation.json")
    for name, digest in data["raw_sha256"].items():
        assert sha(HERE / "evaluation" / name) == digest
    labeled = read(HERE / "evaluation/system_eval_results.json")
    stress = read(HERE / "evaluation/synthetic_stress_test_results.json")
    assert len({v["video_sha256"] for d in (labeled, stress) for v in d["videos"]}) == 6
    assert not stress["metadata"]["ground_truth_used"] and data["stress"] == stress["aggregate"]
    assert data["stress"]["total_unique_alerts_after_spatial_cooldown"] == 26
    m = data["roi_b"]
    assert m == labeled["metrics_version_b_official"]
    score = Counter(r["eval_result"] for r in m["item_evaluations"])
    assert score == dict(TP=13, FP=2, FN=1, TN=2)
    assert m["total_ground_truth_objects"] == 16 and m["unmatched_tn_count"] == 1
    assert m["f1_score"] == round(2 * score["TP"] / (2 * score["TP"] + score["FP"] + score["FN"]), 4)
    assert data["stability"]["tp_across_trials"] == [13] * 3


def test_preset_alerts_by_location():
    items = rows("signs.csv")
    assert Counter(r["group"] for r in items) == dict(inside=16, outside=7, moving=1, review=5)
    alerts = rows("alerts.csv")
    assert Counter(r["ref"] for r in alerts) == Counter(r["ref"] for r in items if r["group"] == "inside")
    assert Counter(r["scene"] for r in alerts) == {"01": 4, "02": 1, "03": 4, "05": 1, "06": 2, "07": 4}
    assert all(float(e["observed"]) >= 3 for e in alerts)
    assert sum(int(r["confirmed"]) for r in items if r["small"] == "True") == 42
    for code, count in (("03.1", 4), ("05.2", 10)):
        row = next(r for r in items if r["ref"] == code)
        assert int(row["confirmed"]) == count and int(row["eligible"]) == 14
    images = rows("images.csv")
    assert len(images) == 48 and Counter(i["check"] for i in images) == dict(db_sha256=16, source_jpeg=32)
    assert {(i["db_id"], i["layer"]) for i in images} == {
        (a["db_id"], layer) for a in alerts for layer in ("raw", "crops", "records")}


def test_trace_agreement():
    now = read(HERE / "preset/monitor.json")
    ref = read(HERE.parent / "muc_17/preset/monitor.json")
    assert now["inputs"] == ref["inputs"] and now["sha256"] == ref["sha256"]
    assert sum(i["frames"] / i["fps"] for i in now["inputs"]) == 68
    assert len(now["runs"]) == 7
    for key, run in now["runs"].items():
        for field in ("trace_sha256", "deliveries", "crop"):
            assert run[field] == ref["runs"][key][field]
        assert run["steps"] * 12 == run["frames"]


def test_soak_uses_wall_clock_and_real_cli():
    info = read(HERE / "skip11/run.json")
    log = read(HERE / "skip11/summary.json")
    assert "--edge-roi" in info["args"] and "--skip-frames" not in info["args"]
    assert info["clahe_steps"] == 0
    for name, key in (("events.jsonl", "events_sha256"), ("samples.csv", "samples_sha256")):
        assert info[key] == sha(HERE / "skip11" / name)
    series = rows("skip11/samples.csv")
    assert len(series) == 60 and int(series[-1]["frames"]) == log["frames"] == 14400
    assert sum(int(p["steps"]) for p in series) == log["steps"] == 1200
    assert log["fps"] == pytest.approx(14400 / info["elapsed_s"])
    assert log["ai_hz"] == pytest.approx(1200 / info["elapsed_s"])
    rss = [float(p["rss_mib"]) for p in series]
    assert max(rss) == log["rss"]["sample_max"]
    assert statistics.median(rss[-6:]) - statistics.median(rss[6:12]) == pytest.approx(log["rss"]["delta"])
    assert log["audit"]["expected_once"] and log["audit"]["images"] == 12
    assert log["new"] == 4 and log["failed"] == log["duplicate"] == 0
    assert all(int(p["new"]) == 0 for p in series[1:])


def test_review_preserves_original_and_records_decisions():
    report = read(HERE / "review.json")
    assert report["ui"]["errors"] == 0 and report["ui"]["comparison"] and report["ui"]["verify"]
    assert report["images"] == report["original_images_intact"] == 12
    assert report["verified"] == report["original_pending"] == len(report["audit"]) == 4
    assert report["after_review"] == {"pending": 3, "resolved": 1}
    assert report["altered_copy"] == "HASH_MISMATCH_TAMPERED"
    assert [r["http"] for r in report["decisions"]] == [401, 403, 409, 403, 200]
    demo = read(HERE / "demo.json")
    assert demo["pending"] == demo["verified_records"] == 4
    assert demo["images"] == 12


def test_table_matches_machine_readable_results():
    data = read(HERE / "evaluation.json")
    table = rows("so_lieu.csv")
    assert all((HERE / r["Nguồn"]).is_file() for r in table)
    b = {r["Chỉ số"]: float(r["Giá trị"]) for r in table if r["Nhóm"].endswith("ROI B")}
    assert b["F1"] == pytest.approx(data["roi_b"]["f1_score"] * 100)
    assert b["TP"] + b["FP"] == 15 and b["TP"] + b["FN"] == 14


@pytest.mark.parametrize("fault", ["unexpected_db", "changed_source", "missing_file"])
def test_reject_unapproved_archive_content(tmp_path, fault):
    path = tmp_path / "release.zip"
    files = {"main.py": sha(Path(__file__))}
    with ZipFile(path, "w") as z:
        z.writestr(NAME + "/" + MANIFEST, json.dumps({"sha256": files}))
        if fault == "unexpected_db":
            z.writestr(NAME + "/cases.db", "private")
            z.write(__file__, NAME + "/main.py")
        elif fault == "changed_source":
            z.writestr(NAME + "/main.py", "different")
    with pytest.raises(ValueError):
        check_zip(path, files)
