"""
Unit test for SystemBenchmark (evaluation/benchmark.py)
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

import pytest

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.abspath("."))
import main
from camera.video_file import VideoReadError
from evaluation import benchmark
from evaluation.benchmark import SystemBenchmark
from utils.config_loader import ConfigError


@pytest.mark.parametrize("limit", [0, -1, 1.5, True, "100", None])
def test_benchmark_rejects_invalid_sample_limit(limit):
    with pytest.raises(ConfigError, match="số nguyên dương"):
        SystemBenchmark(num_frames=limit)


@pytest.mark.parametrize("flag", ["--max-frames", "--frames"])
@pytest.mark.parametrize("limit", ["0", "-1"])
def test_benchmark_cli_rejects_limit_before_reading_video(flag, limit, monkeypatch, tmp_path, capsys):
    report = tmp_path / "old.md"
    report.write_bytes(b"keep")
    args = ["--source", str(tmp_path / "missing.mp4"), flag, limit, "--report", str(report)]
    with pytest.raises(SystemExit) as error:
        if flag == "--max-frames":
            main.main(["--mode", "benchmark", *args])
        else:
            monkeypatch.setattr(sys, "argv", ["benchmark.py", *args])
            benchmark.main()
    assert error.value.code == 2
    message = capsys.readouterr().err
    assert flag in message and "số nguyên dương" in message
    assert report.read_bytes() == b"keep"


class TestSystemBenchmark(unittest.TestCase):
    def setUp(self):
        self.bench = SystemBenchmark(
            model_path="models/best.pt",
            num_frames=5
        )

    def test_hardware_info(self):
        hw = self.bench.get_hardware_info()
        self.assertIn("os", hw)
        self.assertIn("python_version", hw)
        self.assertIn("device_name", hw)

    def test_run_benchmark(self):
        results = self.bench.run_benchmark(verbose=False)
        self.assertIn("latency_breakdown_ms", results)
        self.assertIn("throughput_fps", results)
        self.assertIn("ablation_study", results)
        self.assertGreater(results["throughput_fps"]["fps_average"], 0)

    def test_count_difference_without_spatial_hits(self):
        self.assertTrue(SystemBenchmark._count_difference({"raw_single_frame_alerts": 0}).startswith("N/A"))
        self.assertEqual(SystemBenchmark._count_difference({
            "raw_single_frame_alerts": 100, "false_alarm_reduction_pct": 95.0
        }), "95.0%")

    def test_export_report(self):
        results = self.bench.run_benchmark(verbose=False)
        report_path = "artifacts/evaluation/test_report.md"
        out = self.bench.export_markdown_report(results, output_file=report_path)
        self.assertTrue(os.path.exists(out))
        with open(out, "r", encoding="utf-8") as f:
            content = f.read()
        self.assertIn("CHƯƠNG 7: THỰC NGHIỆM VÀ ĐÁNH GIÁ KẾT QUẢ HỆ THỐNG", content)
        self.assertIn("Bảng 7.1. Phân rã độ trễ từng thành phần", content)

        self.assertIn("không đối chiếu nhãn", content)
        self.assertIn("không ghi hồ sơ vào SQLite", content)
        self.assertNotIn("giảm báo giả/spam", content)
        self.assertNotIn("Cần nâng cấp GPU", content)

        # Cleanup
        if os.path.exists(report_path):
            os.remove(report_path)

    def test_export_rejects_missing_samples_before_touching_files(self):
        result = self.bench.run_benchmark(verbose=False)
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "saved.md"
            target.write_bytes(b"keep")
            for section, key, value in (("source_info", "frames_evaluated", 0),
                                        ("throughput_fps", "frames_processed", 0),
                                        ("throughput_fps", "inference_count", 0),
                                        ("throughput_fps", "inference_count", 4)):
                invalid = {**result, section: {**result[section], key: value}}
                with self.subTest(key=key, value=value), self.assertRaises(VideoReadError):
                    self.bench.export_markdown_report(invalid, str(target))
                self.assertEqual(target.read_bytes(), b"keep")
            missing = Path(folder) / "new" / "empty.md"
            with self.assertRaises(VideoReadError):
                self.bench.export_markdown_report({}, str(missing))
            self.assertFalse(missing.parent.exists())


if __name__ == "__main__":
    unittest.main()
