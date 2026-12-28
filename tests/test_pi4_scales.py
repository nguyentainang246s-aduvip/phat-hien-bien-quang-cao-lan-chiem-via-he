"""Tests for the paired Raspberry Pi 4 scale experiment."""
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import Mock
from zipfile import ZipFile

import cv2
import numpy as np
import pytest
from deploy.pi4 import benchmark_pi4 as bench
from utils.config_loader import load_settings


def test_scale_cli_can_write_vietnamese_to_a_redirected_log(monkeypatch):
    monkeypatch.setenv("PYTHONIOENCODING", "ascii")
    result = subprocess.run([sys.executable, "-B", "-S", "deploy/pi4/compare_scales.py", "--help"],
                            capture_output=True)
    assert result.returncode == 0, result.stderr
    assert "8 lượt trên Pi 4" in result.stdout.decode("utf8")


def test_package_restores_git_line_endings_but_rejects_a_code_edit(tmp_path):
    """A clean checkout can use different EOLs. A real edit must stop packaging."""
    doc = tmp_path / "docs/doi_chung_pi4_v15"
    doc.mkdir(parents=True)
    shutil.copyfile(Path(__file__).resolve().parents[1] / "docs/doi_chung_pi4_v15/dong_goi.py",
                    doc / "dong_goi.py")
    entries = {
        "BAT_DAU.txt": b"start\n", "CHAY.sh": b"echo abc\n",
        "src/evaluation/benchmark.py": b"n = 1\n",
        "deploy/pi4/compare_scales.py": b"main()\r\n",
    }
    lines = []
    for name, expected in entries.items():
        source = (tmp_path if "/" in name else doc) / name
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(expected.replace(b"\r\n", b"\n") if b"\r" in expected
                           else expected.replace(b"\n", b"\r\n"))
        lines.append(sha256(expected).hexdigest() + "  " + name + "\n")
    (doc / "SHA256SUMS").write_bytes("".join(lines).encode("ascii"))
    previous = doc / "PI4_DOI_CHUNG.zip"
    previous.write_bytes(b"earlier protocol")
    cmd = [sys.executable, "-B", str(doc / "dong_goi.py")]
    result = subprocess.run(cmd, capture_output=True)
    assert result.returncode == 0, result.stderr
    assert previous.read_bytes() == b"earlier protocol"
    archive = doc / "PI4_DOI_CHUNG_FINAL.zip"
    with ZipFile(archive) as package:
        for name, expected in entries.items():
            assert package.read("PI4_DOI_CHUNG_FINAL/" + name) == expected
    original = archive.read_bytes()
    (tmp_path / "deploy/pi4/compare_scales.py").write_bytes(b"other()\r\n")
    assert subprocess.run(cmd, capture_output=True).returncode != 0
    assert archive.read_bytes() == original


@pytest.mark.parametrize("traced", [True, False])
def test_benchmark_keeps_real_reference_but_skips_coasted_boxes(monkeypatch, traced):
    """Real verifier, evidence images and SQLite, with a weaker seventh observation."""
    tracker = Mock(last_infer_imgsz=640, roi_recheck_calls=0)
    tracker.track.side_effect = [
        [dict(track_id=1, box=[450, 225, 550, 370], conf=conf),
         dict(track_id=2, box=[350, 210, 410, 310], conf=.99, is_coasted=True)]
        for conf in [.99]*6 + [.55]
    ]
    monkeypatch.setattr(bench, "build_tracker_from_settings", lambda *a, **kw: tracker)
    monkeypatch.setattr(bench, "pipeline_metadata", lambda *a: {})
    monkeypatch.setattr(bench, "cpu_providers", lambda *a: ["CPUExecutionProvider"])
    trace = [] if traced else None
    p = bench.benchmark_profile("data/videos/video test.mp4", "configs/roi_video_test_version_b.json",
                                "m.onnx", load_settings(), "test", 640, 11, max_frames=73, trace=trace)
    assert p["verified_records"] == 1 and p["decoded_images"] == 3
    assert p["reference_images"] == 1
    if traced:
        assert len(trace) == 7
        assert all((r["visible_count"], r["coasted_count"]) == (1, 1) for r in trace)
        assert [r["frame"] for r in trace if r["saved"]] == [73]


def test_per_call_trace_matches_paced_clock(monkeypatch):
    clock = SimpleNamespace(t=0.)
    def advance(seconds):
        clock.t += seconds
    monkeypatch.setattr(bench.time, "perf_counter", lambda: clock.t)
    monkeypatch.setattr(bench.time, "sleep", advance)
    cap = Mock()
    cap.get.side_effect = {cv2.CAP_PROP_FPS: 24, cv2.CAP_PROP_FRAME_COUNT: 240,
                           cv2.CAP_PROP_FRAME_WIDTH: 1280, cv2.CAP_PROP_FRAME_HEIGHT: 720}.get
    cap.read.return_value = (True, np.zeros((720, 1280, 3), dtype=np.uint8))
    monkeypatch.setattr(bench.cv2, "VideoCapture", lambda _: cap)
    times = iter([.6, .2, .4, .3])
    tracker = Mock(last_infer_imgsz=640, roi_recheck_calls=0)
    def track(frame):
        advance(next(times))
        return []
    tracker.track.side_effect = track
    monkeypatch.setattr(bench, "build_tracker_from_settings", lambda *a, **kw: tracker)
    monkeypatch.setattr(bench, "pipeline_metadata", lambda *a: {})
    monkeypatch.setattr(bench, "cpu_providers", lambda *a: ["CPUExecutionProvider"])
    trace = []
    p = bench.benchmark_profile("data/videos/video test.mp4", "configs/roi_video_test_version_b.json",
                                "m.onnx", load_settings(), "test", 640, 11, duration=2, trace=trace)
    assert len(trace) == p["inference_count"] == 4
    assert [r["frame"] for r in trace] == [1,13,25,37]
    assert [r["latency_ms"] for r in trace] == pytest.approx([600,200,400,300])
    assert trace[1]["start_lag_ms"] == pytest.approx(100)
    assert trace[0]["px"] == 640 and trace[0]["roi_calls"] == trace[0]["saved"] == 0


def test_balanced_and_only_scale_changes():
    from deploy.pi4 import compare_scales as ab
    assert ab.PROTOCOL == "pi4_scales_v2"
    assert ab.ORDER == "ABBAABBA"
    a, b = ab.settings("A"), ab.settings("B")
    assert a["enhancements"]["roi_recheck"]["enabled"]
    assert not a["enhancements"]["roi_crop"]["enabled"]
    assert a["detector"]["imgsz"] == 640
    z = a["enhancements"]["zero_retraining"]
    assert not z["enable_multiscale_confirm"] and z["confirm_imgsz"] == 960
    z["enable_multiscale_confirm"] = True
    assert a == b
    assert not load_settings()["enhancements"]["roi_recheck"]["enabled"]


def test_steady_group_percentiles_do_not_count_first():
    from deploy.pi4 import compare_scales as ab
    rows = [dict(px=px, latency_ms=t, roi_calls=0, saved=0) for px,t in
            [(640,2400),(640,500),(640,250),(960,625)]]
    s = ab.trace_stats(rows)
    assert s["over_500"] == 1 and s["n_640"] == 2 and s["n_960"] == 1
    assert s["over_500_960"] == 1 and s["over_500_640"] == 0
    assert s["p95_ms"] == pytest.approx(612.5)
    assert s["p95_640_ms"] == pytest.approx(487.5)
    assert ab.trace_stats(rows[:-1])["p95_960_ms"] is None


def test_refuse_fake_pi_and_scale_fallback(monkeypatch):
    from deploy.pi4 import compare_scales as ab
    monkeypatch.setattr(ab, "is_pi", lambda: False)
    with pytest.raises(ValueError, match="Pi 4"):
        ab.require_pi()
    ab.check_sizes("A", [640]*10, False)
    ab.check_sizes("B", [640,960], True)
    for mode, sizes, actual in [("A",[640,960],False), ("B",[640],True),("B",[640,960],False)]:
        with pytest.raises(ValueError):
            ab.check_sizes(mode, sizes, actual)


def test_paired_comparison_keeps_order():
    from deploy.pi4 import compare_scales as ab
    rows=[dict(mode=m, p95_ms=n) for m,n in zip("ABBAABBA",[100,210,155,50,70,170,240,90])]
    assert ab.paired_deltas(rows)==[110,105,100,150]
    with pytest.raises(ValueError):
        ab.paired_deltas(rows[:-1])


def test_in_memory_full_plan_recomputes_trace_and_blocks_inconsistent_run():
    """Synthetic unit fixture only, never export it as hardware data."""
    from deploy.pi4 import compare_scales as ab
    runs = []
    for mode in ab.ORDER:
        adaptive = mode == "B"
        rows = []
        for j in range(600):
            high = adaptive and (j + 1) % 16 == 0
            ms = 2600 if j == 0 else (640 if high else 300)
            rows.append(dict(frame=1+j*12,px=960 if high else 640,latency_ms=ms,
                             tracking_ms=ms-10,overlay_verify_ms=10,record_stage_ms=0,
                             visible_count=1,coasted_count=0,
                             alerts=[dict(track_id=1,box=[100,100,200,300])] if j==6 else [],
                             roi_calls=0,saved=int(j==6)))
        profile = bench.rate_metrics(7200,600,300,24,11,[r["latency_ms"] for r in rows],True)
        cfg = dict(model=ab.MODEL,roi_recheck_enabled=True,roi_crop_enabled=False,
                   frame_skip=11,imgsz=640,confirm_imgsz=960,enable_multiscale_confirm=adaptive)
        profile.update(profile_name=mode,configuration=cfg,providers=["CPUExecutionProvider"],
                       frame_skip=11,source_frames=240,mode="paced",duration_requested_sec=300,
                       throttled_nonzero=False,samples=[dict(soc_temp_c=40,throttled="0x0")],
                       sizes_used={"640":563,"960":37} if adaptive else {"640":600},
                       journal_mode="wal",save_failures=0,verified_records=1,confirmed_alerts_saved=1,
                       decoded_images=3,reference_images=1,duplicate_alerts=0,cpu_percent_mean=70,rss_peak_mib=500,
                       soc_temp_start_c=30,soc_temp_peak_c=40)
        runs.append(dict(trial=False,mode=mode,model="test",board="Raspberry Pi 4 Model B",
                         cpu="aarch64",python="test",profile=profile,trace=rows))
    out = ab.aggregate(runs,False)
    assert len(out["luot_ai.csv"].splitlines()) == 4801
    assert len(out["tong_hop.csv"].splitlines()) == 9
    assert "340.000" in out["KET_QUA.txt"].decode()
    assert ab.PROTOCOL in out["KET_QUA.txt"].decode()
    assert b"reference_images" in out["tong_hop.csv"]
    runs[-1]["trace"][6]["visible_count"] = 0
    with pytest.raises(ValueError, match="quan sát"):
        ab.inspect_run(runs[-1], "A", False)
    runs[-1]["trace"][6]["visible_count"] = 1
    empty = {**runs[-1], "profile":dict(profile, verified_records=0,confirmed_alerts_saved=0,
                                         reference_images=0,decoded_images=0),
             "trace":[dict(r, saved=0,alerts=[]) for r in rows]}
    with pytest.raises(ValueError, match="hồ sơ"):
        ab.inspect_run(empty, "A", False)
    no_sensor = {**runs[-1], "profile":dict(profile, samples=[])}
    with pytest.raises(ValueError, match="nhiệt độ"):
        ab.inspect_run(no_sensor, "A", False)
    runs[-1]["profile"]["infer_latency_p95_ms"] = 400
    with pytest.raises(ValueError,match="phân vị"):
        ab.aggregate(runs,False)
    runs[-1]["profile"]["infer_latency_p95_ms"] = 300
    runs[-1]["profile"]["configuration"]["roi_recheck_enabled"] = False
    with pytest.raises(ValueError,match="cấu hình"):
        ab.aggregate(runs,False)
