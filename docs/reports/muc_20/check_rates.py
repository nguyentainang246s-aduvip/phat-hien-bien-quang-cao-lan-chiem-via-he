"""Mục 20.7. Đối chiếu CLI và các bộ xuất báo cáo, chỉ ghi hồ sơ vào thư mục tạm."""
import argparse
import contextlib
from functools import partial
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import sqlite3
import subprocess
import sys
import tempfile
from unittest.mock import patch

from check import NAME, ROOT, rate_meter

VIDEO = f"data/videos/{NAME}.mp4"
ROI = f"configs/roi_{NAME}.json"


def monitor(temp, sync):
    option = "--sync-fps" if sync else "--no-sync"
    db, ev = temp / "cases.db", temp / "images"
    command = [sys.executable, "-B", "main.py", "--mode", "monitor", "--source", VIDEO,
               "--config", ROI, "--edge-roi", "--headless", option,
               "--db", str(db), "--evidence-dir", str(ev)]
    run = subprocess.run(command, capture_output=True, encoding="utf8", errors="replace", timeout=240)
    if run.returncode:
        raise RuntimeError((run.stdout + run.stderr)[-1200:])
    summary = run.stdout.split("TỔNG KẾT PHIÊN GIÁM SÁT:")[-1]
    fields = dict(re.findall(r"• ([^:\n]+?)\s*:\s*([^\n]+)", summary))

    def number(key):
        return float(fields[key].split()[0])

    assert fields["Nhịp phát"] == ("Đồng bộ" if sync else "Không khóa nhịp")
    frames = number("Tổng số khung hình đã xử lý")
    calls = number("Số lượt suy luận AI")
    elapsed = number("Thời gian đo toàn phiên")
    fps = number("Tốc độ xử lý trung bình")
    hz = number("Tần suất suy luận AI")
    source = number("FPS nguồn gần nhất")
    assert (frames, calls, source) == (240, 20, 24)
    assert math.isclose(fps, frames / elapsed, abs_tol=.0006, rel_tol=1e-6)
    assert math.isclose(hz, calls / elapsed, abs_tol=.0006, rel_tol=1e-6)
    with contextlib.closing(sqlite3.connect(db)) as con:
        rows = con.execute("SELECT full_image_path, evidence_sha256 FROM violations WHERE status='pending'").fetchall()
    matches = sum(hashlib.sha256(Path(path).read_bytes()).hexdigest() == sha for path, sha in rows)
    photos = len(list(ev.rglob("*.jpg")))
    assert len(rows) == matches == number("Tổng số sự kiện vi phạm được ghi nhận") == 4
    assert photos == 12 and number("Sự kiện chưa lưu được") == 0
    return dict(option=option, sync_playback=sync, source_fps=source, frames_processed=int(frames),
                inference_count=int(calls), elapsed_sec=elapsed, processing_fps=fps, inference_hz=hz,
                pending=len(rows), hashes_verified=matches, jpegs=photos)


def verify(row):
    keys = ("frames_processed", "inference_count", "elapsed_sec", "processing_fps", "inference_hz")
    assert math.isclose(row["processing_fps"], row["frames_processed"] / row["elapsed_sec"])
    assert math.isclose(row["inference_hz"], row["inference_count"] / row["elapsed_sec"])
    return {k: row[k] for k in keys}


def reports(temp):
    from evaluation import benchmark, evaluate_videos as evaluation, stress_test_synthetic as stress

    job = benchmark.SystemBenchmark(source=VIDEO, config_path=ROI, num_frames=12)
    sample = job.run_benchmark(verbose=False)
    job.export_markdown_report(sample, str(temp / "bench.md"))
    bench = sample["throughput_fps"]
    assert bench["frames_processed"] == bench["inference_count"] == 12
    assert not bench["sync_playback"] and "Tần suất AI" in (temp / "bench.md").read_text(encoding="utf8")
    result = {"benchmark": verify(bench)}
    with patch.multiple(stress, JSON_OUTPUT=str(temp / "stress.json"), REPORT_OUTPUT=str(temp / "stress.md")):
        stress.run_synthetic_stress_test()
    with patch.multiple(evaluation, JSON_OUTPUT=str(temp / "eval.json"),
                        REPORT_FILE=str(temp / "eval.md"), LOG_FILE=str(temp / "eval.log")), \
            patch.object(evaluation, "evaluate_single_video",
                         partial(evaluation.evaluate_single_video, crop_dir=None)):
        evaluation.run_full_evaluation()
    for group in ("stress", "eval"):
        data = json.loads((temp / (group + ".json")).read_text(encoding="utf8"))
        assert "không khóa nhịp" in (temp / (group + ".md")).read_text(encoding="utf8")
        result[group] = []
        for row in data["videos"]:
            assert not row["sync_playback"]
            assert row["frames_processed"] == row["total_frames"]
            assert row["inference_count"] == math.ceil(row["total_frames"] / 3)
            result[group].append(dict(video=Path(row["video_path"]).name,
                                      source_fps=row["video_timing"]["source_fps"], **verify(row)))
        if group == "eval":
            trials = data["stability_analysis"]["throughput_across_trials"]
            result["trials"] = [verify(t) for t in trials]
            assert math.isclose(sum(r["elapsed_sec"] for r in result[group]), trials[0]["elapsed_sec"])
            assert all(t["fps_mean"] == round(t["processing_fps"], 1) for t in trials)
            metrics = data["metrics_version_b_official"]
            hz = [r["inference_hz"] for r in result[group]]
            assert (metrics["inference_hz_min"], metrics["inference_hz_max"]) == (round(min(hz), 2), round(max(hz), 2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reports", action="store_true", help="Đo thêm benchmark và hai nhóm clip mô phỏng")
    args = parser.parse_args()
    target = args.out.resolve()
    os.chdir(ROOT)
    result = dict(python=platform.python_version(), machine=platform.machine(), processor=platform.processor(),
                  video=VIDEO, source_type="AI_GENERATED", preset="--edge-roi", frame_skip=11,
                  intervals=rate_meter(), monitor=[])
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        for sync in (True, False):
            sub = folder / ("sync" if sync else "unlocked")
            sub.mkdir()
            row = monitor(sub, sync)
            result["monitor"].append(row)
            print(row, flush=True)
        if args.reports:
            result["reports_skip_2_benchmark_skip_0"] = reports(folder)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf8")
