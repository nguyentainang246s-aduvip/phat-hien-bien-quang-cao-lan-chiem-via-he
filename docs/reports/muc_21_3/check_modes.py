"""Mục 21.3. Chạy trên bản sao độc lập. Không ghi vào DB hay vùng vỉa hè gốc."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
NAME = "gemini_generated_video_144e1ad8"
VIDEO = f"data/videos/{NAME}.mp4"
ROI = f"configs/roi_{NAME}.json"
BENCH = "data/videos/video test.mp4"
STORAGE = ["--db", "data/trial.db", "--evidence-dir", "ev"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stage(work):
    shutil.copytree(ROOT / "src", work / "src", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for rel in ["main.py", VIDEO, BENCH, "models/best.onnx", "models/best.pt",
                *(f"configs/{p.name}" for p in (ROOT / "configs").iterdir()
                  if p.is_file() and p.suffix in (".json", ".yaml"))]:
        (work / rel).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(ROOT / rel, work / rel)
    manifest = json.loads((ROOT / "docs/reports/muc_18/manifest.json").read_text(encoding="utf8"))
    for rel in (VIDEO, BENCH, ROI, "models/best.onnx"):
        assert sha(work / rel) == manifest["sha256"][rel], rel


def cli(work, *args):
    cmd = [sys.executable, "-B", "main.py", "--mode", *args]
    proc = subprocess.run(cmd, cwd=work, capture_output=True, encoding="utf8",
                          errors="replace", timeout=180)
    if proc.returncode:
        raise RuntimeError((proc.stdout + proc.stderr)[-1800:])
    return proc.stdout


def evidence(work):
    hashes = {}
    with closing(sqlite3.connect((work / "data/trial.db").as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        for row in db.execute("SELECT * FROM violations ORDER BY id"):
            assert row["status"] == "pending"
            layers = hashes[row["id"]] = {}
            for kind, field in (("full", "evidence_sha256"), ("raw", "raw_sha256"), ("crop", "crop_sha256")):
                image = (work / row[kind + "_image_path"]).resolve()
                assert image.is_relative_to(work / "ev") and image.read_bytes().startswith(b"\xff\xd8")
                layers[kind] = sha(image)
                assert layers[kind] == row[field]
    assert list(hashes) == [1, 2, 3, 4] and len(list((work / "ev").rglob("*.jpg"))) == 12
    return hashes


def monitor(work):
    log = cli(work, "monitor", "--source", VIDEO, "--config", ROI, "--edge-roi",
              "--sync-fps", "--headless", *STORAGE)
    summary = log.split("TỔNG KẾT PHIÊN GIÁM SÁT:")[-1].strip()
    fields = dict(re.findall(r"• ([^:\n]+?)\s*:\s*([^\n]+)", summary))

    def value(key):
        return float(fields[key].split()[0])

    assert fields["Nhịp phát"] == "Đồng bộ"
    assert value("Tổng số khung hình đã xử lý") == 240 and value("Số lượt suy luận AI") == 20
    assert value("Tổng số sự kiện vi phạm được ghi nhận") == 4
    assert value("Sự kiện chưa lưu được") == value("Lượt lưu thất bại sau khi thử lại") == 0
    hashes = evidence(work)
    return {"video": VIDEO, "summary": fields, "jpeg_checked": 12, "sha256": hashes}


def benchmark(work, out):
    cli(work, "benchmark", "--source", BENCH, "--config", "configs/roi_video_test.json",
        "--onnx", "--max-frames", "100", "--report", "bench.md")
    path = work / "bench.md"
    report = path.read_text(encoding="utf8")
    assert "best.onnx" in report and "frame_skip=0" in report and "100 frames" in report
    fps, sec = map(float, re.search(r"([\d.]+) FPS\*\* \| 100 khung / ([\d.]+) giây", report).groups())
    hz = float(re.search(r"([\d.]+) Hz \| 100 lượt", report)[1])
    assert abs(fps - 100 / sec) < .051 and abs(hz - 100 / sec) < .0051
    shutil.copyfile(path, out / "benchmark.md")
    return dict(video=BENCH, frames=100, calls=100, seconds=sec, processing_fps=fps,
                inference_hz=hz, report_sha256=sha(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cli-only", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Các kiểm tra cần bật assert")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    os.environ.update(PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1",
                      YOLO_OFFLINE="true", YOLO_AUTOINSTALL="false")
    result = dict(python=platform.python_version(), environment=Path(sys.prefix).name)
    with tempfile.TemporaryDirectory(prefix="datn213-") as folder:
        work = Path(folder).resolve()
        stage(work)
        result["monitor"] = monitor(work)
        print("Monitor OK", result["monitor"]["summary"], flush=True)
        result["benchmark"] = benchmark(work, out)
        print("Benchmark OK", result["benchmark"], flush=True)
        assert evidence(work) == result["monitor"]["sha256"]
        if not args.cli_only:
            from check_web import exercise
            result.update(exercise(work, out, result["monitor"]["sha256"]))
        assert sha(work / ROI) == sha(ROOT / ROI)
    (out / "result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
