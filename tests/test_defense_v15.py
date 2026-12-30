"""Hồi quy phiên bảo vệ, dữ liệu đối chứng và cấu hình Pi 4."""
from pathlib import Path
import json

import cv2
import numpy as np
import pytest

import main
import roi_drawer
from deploy.pi4 import run_pi4
from evidence.saver import EvidenceSaver
from scripts import launch_demo
from utils import load_settings


def test_all_images_are_offered_to_roi_drawer(tmp_path, monkeypatch):
    for name in ("b.jpg", "a.png", "notes.txt"):
        (tmp_path/name).touch()
    seen = []
    monkeypatch.setattr(roi_drawer, "run_roi_tool", lambda path: seen.append(Path(path).name))
    roi_drawer.run_batch_roi_drawer(str(tmp_path))
    assert seen == ["a.png", "b.jpg"]


def test_saved_image_is_a_warning_before_review(tmp_path, monkeypatch):
    labels = []
    draw = cv2.putText

    def collect(img, label, *args):
        labels.append(label)
        return draw(img, label, *args)

    monkeypatch.setattr(cv2, "putText", collect)
    EvidenceSaver(str(tmp_path)).save_evidence(np.zeros((300, 400, 3), np.uint8), (10, 40, 90, 160), 33)
    assert any("CANH BAO" in label and "33" in label for label in labels)
    assert not any("VI PHAM" in label for label in labels)


def test_defense_launch_is_fresh_and_uses_gt14(monkeypatch, tmp_path):
    monkeypatch.setattr(launch_demo, "DEMO", tmp_path)
    choices = iter(["6", "6", "0"])
    monkeypatch.setattr("builtins.input", lambda _: next(choices))
    captured = []
    monkeypatch.setattr(main, "run_dashboard_mode", lambda args: captured.append((args,main.settings_for_cli(args))))
    monkeypatch.setattr(launch_demo, "run_command", lambda mode, args: main.main(args[args.index("main.py")+1:]))
    launch_demo.menu()
    assert len(captured) == 2
    assert len({arg.db for arg, _ in captured}) == 2
    for arg,cfg in captured:
        assert Path(arg.db).parent == Path(arg.evidence_dir).parent
        assert Path(arg.db).parent.is_relative_to(tmp_path)
        assert cfg["performance"]["frame_skip"] == 11
        assert cfg["enhancements"]["roi_recheck"]["enabled"]
        assert not cfg["enhancements"]["roi_crop"]["enabled"]
        assert cfg["enhancements"]["zero_retraining"]["enable_multiscale_confirm"]


def test_pi_a_is_opt_in_and_controls_main_inference(monkeypatch):
    seen = []
    monkeypatch.setattr(main, "run_monitor_mode", lambda args: seen.append(main.settings_for_cli(args)))
    main.main(run_pi4.app_args("demo", load_settings(), fixed640=True))
    main.main(run_pi4.app_args("demo", load_settings()))
    assert not seen[0]["enhancements"]["zero_retraining"]["enable_multiscale_confirm"]
    assert seen[0]["enhancements"]["roi_recheck"]["enabled"]
    assert not seen[0]["enhancements"]["roi_crop"]["enabled"]
    assert seen[0]["detector"]["imgsz"] == 640
    assert seen[0]["performance"]["frame_skip"] == 11
    assert seen[1]["enhancements"]["zero_retraining"]["enable_multiscale_confirm"]


def test_pi_rejects_roi_bound_to_file(tmp_path):
    roi = json.loads(Path(run_pi4.ROI).read_text(encoding="utf8"))
    roi["source_sha256"] = "1"*64
    (tmp_path/"roi.json").write_text(json.dumps(roi))
    camera=tmp_path/"camera.json"
    camera.write_text(json.dumps(dict(source="0",roi=str(tmp_path/"roi.json"))))
    with pytest.raises(ValueError):
        run_pi4.read_camera(camera)


def test_published_gt14_is_scored_from_traces():
    from evaluation import gt14
    result = gt14.reference()
    m = result["metrics_gt14"]
    assert [m[k] for k in ("true_positives","false_positives","false_negatives","true_negatives")] == [63,4,13,11]
    assert m["f1_score"] == pytest.approx(126/143)
    assert len(result["videos"]) == 14 and len(m["item_evaluations"]) == 91
    assert result["videos"][0]["metrics"]["recall"] is None
    assert result["metadata"]["source"] == "archive"


def test_gt14_rejects_modified_labels_before_inference(tmp_path, monkeypatch):
    from evaluation import gt14
    bad = tmp_path/"labels.json"
    bad.write_text("{}")
    monkeypatch.setattr(gt14, "LABELS", bad)
    with pytest.raises(ValueError, match="GT14"):
        gt14.run()


def test_gt14_rejects_missing_video_instead_of_scoring_partial(tmp_path,monkeypatch):
    from evaluation import gt14
    monkeypatch.setattr(gt14, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="H01"):
        gt14.run()


def test_web_keeps_reference_separate_from_latest(monkeypatch, tmp_path):
    from io import BytesIO
    from unittest.mock import Mock
    from dashboard import web_app as web
    from evaluation import gt14

    def fetch(scope):
        request = Mock(path=f"/api/eval/results?scope={scope}", wfile=BytesIO())
        web.DashboardHandler.do_GET(request)
        return request.send_response.call_args.args[0], json.loads(request.wfile.getvalue())

    monkeypatch.setattr(web, "_EVAL_STATE", {"results": {"video": "test"}})
    assert fetch("current") == (200, {"video": "test"})
    assert fetch("gt14")[1]["metadata"]["source"] == "archive"
    monkeypatch.setattr(gt14, "ARCHIVE", tmp_path/"absent.zip")
    assert fetch("gt14")[0] == 422


def test_fixed_size_in_player_cannot_be_overridden(monkeypatch):
    from dashboard import web_app as web
    seen = []
    monkeypatch.setattr(main, "run_dashboard_mode", lambda args: seen.append(main.settings_for_cli(args)))
    main.main(["--mode", "dashboard", "--fixed-640"])
    with pytest.raises(ValueError):
        web.player_settings(seen[0], {"imgsz": ["960"]})
    assert 'value="960"' not in web.player_html(seen[0])


def test_export_live_roi_is_a_separate_file(tmp_path):
    src = tmp_path/"frame.json"
    dst = tmp_path/"live.json"
    data = json.loads(Path(run_pi4.ROI).read_text(encoding="utf8"))
    data["source_sha256"] = "1"*64
    src.write_text(json.dumps(data))
    roi_drawer.export_live_roi(src, dst, "cong_01")
    assert json.loads(src.read_text()) == data
    new = json.loads(dst.read_text(encoding="utf8"))
    assert new["polygons"] == data["polygons"] and "source_sha256" not in new
    assert new["camera_id"] == "cong_01"
    camera = tmp_path/"camera.json"
    camera.write_text(json.dumps(dict(source="0", roi=str(dst))))
    assert run_pi4.read_camera(camera) == ("0", str(dst))
    with pytest.raises(ValueError):
        roi_drawer.export_live_roi(src, dst, "other")
    assert json.loads(dst.read_text(encoding="utf8")) == new
