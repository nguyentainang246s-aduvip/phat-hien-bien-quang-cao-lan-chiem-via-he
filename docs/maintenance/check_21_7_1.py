"""Kiểm tra bố cục bằng Edge headless. Dùng SQLite và tài khoản tạm riêng."""
import argparse
from pathlib import Path
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from dashboard import web_app as web


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        web.DB_PATH = str(folder / "web.db")
        web.db = web.ViolationDatabase(web.DB_PATH)
        web._dashboard_cfg = web.with_overrides(web.load_settings(), db=web.DB_PATH, evidence_dir=temp)
        password = secrets.token_urlsafe(24)
        for role in ("admin", "officer"):
            ok, _ = web.db.create_user("demo_" + role, "Nguyễn Hoàng Minh Anh", role, password)
            if not ok:
                raise RuntimeError("Không tạo được tài khoản thử")
        video = ROOT / "data/videos/gemini_generated_video_144e1ad8.mp4"
        cap = web.cv2.VideoCapture(str(video))
        try:
            ok, frame = cap.read()
            if not ok:
                raise RuntimeError(str(video))
        finally:
            cap.release()
        height, width = frame.shape[:2]
        left, top, right, bottom = int(.62*width), int(.58*height), int(.71*width), int(.81*height)
        for kind in ("raw", "crops", "records"):
            (folder / kind).mkdir()
            image = frame.copy()
            if kind == "crops":
                image = frame[top:bottom, left:right]
            if kind == "records":
                web.cv2.rectangle(image, (left, top), (right, bottom), (0, 190, 255), 3)
                web.cv2.putText(image, "DEMO", (left, top - 8), 0, 0.8, (0, 190, 255), 2)
            if not web.cv2.imwrite(str(folder / kind / "demo.jpg"), image):
                raise RuntimeError(kind)
        for track in range(1, 4):
            web.db.insert_violation(video.stem, track, "2026-12-18 08:05:07", 0.87, 75,
                                    str(folder / "records/demo.jpg"), str(folder / "crops/demo.jpg"),
                                    raw_image_path=str(folder / "raw/demo.jpg"))
        with web.ThreadingHTTPServer(("127.0.0.1", 0), web.DashboardHandler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                subprocess.run(["node", str(Path(__file__).with_suffix(".cjs")), str(server.server_port),
                                str(out)], input=password, text=True, check=True, timeout=150, cwd=ROOT)
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out.resolve())
