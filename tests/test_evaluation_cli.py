"""Mục 21.8.2. Chạy hai điểm vào CLI trong thư mục tách biệt."""
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from tracking import tracker

ROOT = Path(__file__).resolve().parents[1]
LABELED = ROOT / "src/evaluation/evaluate_videos.py"
STRESS = ROOT / "src/evaluation/stress_test_synthetic.py"
SCRIPTS = [LABELED, STRESS]


@pytest.mark.parametrize("script", SCRIPTS)
@pytest.mark.parametrize("args,code", [
    (["--help"], 0), (["-h"], 0), (["--hlep"], 2), (["--out-dir", "old"], 2),
])
def test_cli_rejects_bad_inputs_or_shows_help_before_loading_ai(tmp_path, script, args, code):
    # Không có gói AI, mô hình, video hay cấu hình trong lần gọi này.
    (tmp_path / "old").mkdir()
    result = subprocess.run([sys.executable, "-B", "-S", "-X", "utf8", str(script), *args],
                            cwd=tmp_path, capture_output=True, encoding="utf8", timeout=15)
    assert result.returncode == code, result.stderr
    if code == 0:
        assert "--out-dir" in result.stdout
    assert list(tmp_path.rglob("*")) == [tmp_path / "old"]


@pytest.fixture
def project(tmp_path, monkeypatch):
    """Clip ngắn và bộ phát hiện thay thế. Ghi ảnh, chấm và xuất tệp chạy thật."""
    monkeypatch.chdir(tmp_path)
    shutil.copytree(ROOT / "configs", "configs", ignore=shutil.ignore_patterns("local_roi"))
    Path("models").mkdir()
    Path("models/best.onnx").touch()
    Path("data/videos").mkdir(parents=True)
    movie = Path("fixture.mp4")
    writer = cv2.VideoWriter(str(movie), cv2.VideoWriter_fourcc(*"mp4v"), 24, (320, 180))
    try:
        assert writer.isOpened()
        for _ in range(6):
            writer.write(np.zeros((180, 320, 3), np.uint8))
    finally:
        writer.release()
    catalog = Path("configs/video_catalog.json")
    data = json.loads(catalog.read_text(encoding="utf8"))
    for i, row in enumerate(data["videos"]):
        payload = movie.read_bytes() + bytes([i])
        Path(row["video_path"]).write_bytes(payload)
        row["sha256"] = hashlib.sha256(payload).hexdigest()
    catalog.write_text(json.dumps(data), encoding="utf8")
    monkeypatch.setattr(tracker, "YOLO", lambda _: SimpleNamespace(names={0: "sign"}))
    monkeypatch.setattr(tracker.ObjectTracker, "track", lambda *a, **kw: [
        dict(track_id=1, box=[90, 90, 130, 130], conf=.9, class_id=0, class_name="sign")
    ])
    for name in ("artifacts/evaluation/evaluation_run.log", "artifacts/evaluation/system_eval_results.json",
                 "artifacts/evaluation/synthetic_stress_test_results.json",
                 "artifacts/evaluation/video_eval_crops/video_test/track_1_conf90.jpg",
                 "docs/reports/BAO_CAO_DANH_GIA_VIDEO_MO_PHONG.md",
                 "docs/reports/BAO_CAO_STRESS_TEST_MULTI_ROI_SYNTHETIC.md"):
        path = Path(name)
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(b"previous")


def snapshot():
    return {p: p.read_bytes() for folder in ("artifacts/evaluation", "docs/reports")
            for p in Path(folder).rglob("*") if p.is_file()}


def invoke(script, *args):
    # The synthetic six-frame fixture has custom hashes, so exercise the legacy
    # protocol here. The default protocol must reject substituted media.
    sys_args = [str(script), *(["--legacy"] if script == LABELED else []), *args]
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sys, "argv", sys_args)
        try:
            runpy.run_path(str(script), run_name="__main__")
        except SystemExit as exc:
            return exc.code
        except KeyboardInterrupt:
            pytest.fail("CLI để Ctrl+C thoát ra ngoài thay vì trả mã 130")
    return 0


@pytest.mark.parametrize("script", SCRIPTS)
def test_help_with_valid_inputs_never_starts_a_run(project, script):
    old = snapshot()
    assert invoke(script, "--help") == 0
    assert snapshot() == old
    assert not Path("artifacts/runs").exists()


@pytest.mark.parametrize("script", SCRIPTS)
def test_new_run_keeps_previous_outputs_and_points_to_own_files(project, script):
    old = snapshot()
    assert invoke(script, "--out-dir", "first run") == 0
    assert snapshot() == old
    destination = Path("first run")
    assert (destination / "COMPLETE").exists()
    report, = destination.glob("*.md")
    result, = destination.glob("*.json")
    text = report.read_text(encoding="utf8")
    assert str(result) in text
    videos = json.loads(result.read_text(encoding="utf8"))["videos"]
    assert len(videos) == 3
    if script == LABELED:
        assert (destination / "evaluation_run.log").stat().st_size
        for video in videos:
            crop = Path(video["tracks"][0]["best_crop_path"])
            assert destination in crop.parents and cv2.imread(str(crop)) is not None
            assert crop.name in text
    previous = {p: p.read_bytes() for p in destination.rglob("*") if p.is_file()}
    assert invoke(script, "--out-dir", "first run") == 2
    assert previous == {p: p.read_bytes() for p in destination.rglob("*") if p.is_file()}


@pytest.mark.parametrize("script", SCRIPTS)
def test_default_runs_never_reuse_a_directory(project, script):
    old = snapshot()
    for _ in range(2):
        assert invoke(script) == 0
    assert snapshot() == old
    assert len(list(Path("artifacts/runs/evaluation").glob("*/COMPLETE"))) == 2


@pytest.mark.parametrize("script", SCRIPTS)
def test_interrupt_never_completes_a_run(project, script, monkeypatch):
    def stop(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(tracker.ObjectTracker, "track", stop)
    old = snapshot()
    assert invoke(script, "--out-dir", "interrupted") == 130
    assert snapshot() == old
    assert not Path("interrupted/COMPLETE").exists()


@pytest.mark.parametrize("script", SCRIPTS)
def test_late_report_write_failure_does_not_publish_success(project, script, monkeypatch):
    import builtins
    real_open = builtins.open

    def full_disk(file, mode="r", *args, **kwargs):
        if "w" in mode and str(file).endswith(".md"):
            raise OSError("disk full")
        return real_open(file, mode, *args, **kwargs)

    old = snapshot()
    monkeypatch.setattr(builtins, "open", full_disk)
    assert invoke(script, "--out-dir", "partial") == 1
    assert snapshot() == old
    assert not Path("partial/COMPLETE").exists()


def test_failed_crop_is_not_published_as_a_valid_result(project, monkeypatch):
    monkeypatch.setattr(cv2, "imwrite", lambda *args: False)
    old = snapshot()
    assert invoke(LABELED, "--out-dir", "broken") == 1
    assert snapshot() == old
    assert not Path("broken/COMPLETE").exists()


def test_vietnamese_output_path_keeps_decodable_crops(project):
    folder = Path("lần thử có dấu")
    assert invoke(LABELED, "--out-dir", str(folder)) == 0
    crops = list(folder.rglob("*.jpg"))
    assert crops
    for path in crops:
        data = np.frombuffer(path.read_bytes(), dtype=np.uint8)
        assert cv2.imdecode(data, cv2.IMREAD_COLOR) is not None
