"""
Unit test for Unified System Entry Point (main.py) using standard library unittest.
"""
import os
import sys
import subprocess
import unittest
import hashlib
import sqlite3
import tempfile
from pathlib import Path

import cv2

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')


class TestMainCLI(unittest.TestCase):
    def test_main_help(self):
        res = subprocess.run(
            [sys.executable, "main.py", "--help"],
            capture_output=True, text=True, encoding="utf-8"
        )
        self.assertEqual(res.returncode, 0)
        self.assertIn("CCTV Sidewalk Signboard Surveillance System", res.stdout)
        self.assertIn("--mode", res.stdout)
        self.assertIn("monitor", res.stdout)
        self.assertIn("dashboard", res.stdout)
        self.assertIn("roi", res.stdout)

    def test_main_monitor_image_headless(self):
        # Dùng khung đầu của clip đã có sẵn, không cần thêm ảnh hoặc tải dữ liệu.
        cap = cv2.VideoCapture("data/videos/video test.mp4")
        try:
            ok, frame = cap.read()
        finally:
            cap.release()
        self.assertTrue(ok)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            img_path = root / "still.png"
            self.assertTrue(cv2.imwrite(str(img_path), frame))
            db_path = root / "image.db"
            res = subprocess.run(
                [sys.executable, "main.py", "--mode", "monitor", "--source", str(img_path),
                 "--config", "configs/roi_video_test_version_b.json", "--headless",
                 "--db", str(db_path), "--evidence-dir", str(root / "images")],
                capture_output=True, text=True, encoding="utf-8"
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("BẰNG CHỨNG", res.stdout)
            self.assertIn("DB record", res.stdout)
            con = sqlite3.connect(db_path)
            try:
                rows = con.execute("SELECT full_image_path, raw_image_path, crop_image_path, "
                                   "evidence_sha256, status FROM violations").fetchall()
            finally:
                con.close()
            self.assertGreater(len(rows), 0)
            self.assertIn(f"Đã lưu: {len(rows)} | Trùng: 0 | Lỗi: 0", res.stdout)
            self.assertEqual(len(list((root / "images").rglob("*.jpg"))), 3 * len(rows))
            for full, raw, crop, digest, status in rows:
                self.assertEqual(status, "pending")
                for path in (full, raw, crop):
                    self.assertTrue(Path(path).is_relative_to(root / "images"))
                    self.assertTrue(Path(path).is_file())
                self.assertEqual(hashlib.sha256(Path(full).read_bytes()).hexdigest(), digest)

    def test_main_monitor_video_max_frames(self):
        with tempfile.TemporaryDirectory() as folder:
            res = subprocess.run(
                [sys.executable, "main.py", "--mode", "monitor", "--max-frames", "10", "--headless",
                 "--db", str(Path(folder) / "monitor.db"), "--evidence-dir", str(Path(folder) / "images")],
                capture_output=True, text=True, encoding="utf-8"
            )
        self.assertEqual(res.returncode, 0)
        self.assertIn("TỔNG KẾT PHIÊN GIÁM SÁT", res.stdout)
        self.assertIn("Tổng số khung hình đã xử lý", res.stdout)

    def test_main_invalid_source(self):
        res = subprocess.run(
            [sys.executable, "main.py", "--mode", "monitor", "--source", "non_existent_file.mp4", "--headless"],
            capture_output=True, text=True, encoding="utf-8"
        )
        self.assertIn("không tồn tại", res.stdout)
        self.assertEqual(res.returncode, 1)

    def test_main_live_stream_missing_roi(self):
        res = subprocess.run(
            [sys.executable, "main.py", "--mode", "monitor", "--source", "rtsp://camera_no_roi:554/stream", "--headless"],
            capture_output=True, text=True, encoding="utf-8"
        )
        self.assertEqual(res.returncode, 1)
        self.assertIn("LỖI CẤU HÌNH", res.stdout)
        self.assertIn("chưa được chỉ định cấu hình ROI", res.stdout)
        self.assertNotIn("Traceback", res.stderr)
        self.assertNotIn("NameError", res.stderr)

    def test_main_live_stream_masked_password(self):
        res = subprocess.run(
            [sys.executable, "main.py", "--mode", "monitor", "--source", "rtsp://admin:super_secret_pwd@192.168.1.50/live", "--headless"],
            capture_output=True, text=True, encoding="utf-8"
        )
        self.assertEqual(res.returncode, 1)
        self.assertNotIn("super_secret_pwd", res.stdout)
        self.assertIn("rtsp://admin:***@192.168.1.50/live", res.stdout)


if __name__ == "__main__":
    unittest.main()
