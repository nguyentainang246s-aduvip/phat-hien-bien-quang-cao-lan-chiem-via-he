"""Single-user CCTV demo. Run in its own process on the loopback interface."""
import os
from pathlib import Path
import re
import sys
from threading import Thread
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT / "src"))
    os.environ.update(YOLO_OFFLINE="true", YOLO_AUTOINSTALL="false")

from dashboard import web_app as web


class PersonalHandler(web.DashboardHandler):
    """Dashboard 29, accessible only in the local browser. No account routes."""
    personal = True
    reads = {"/", "/index.html", "/api/stats", "/api/dates", "/api/violations",
             "/api/roi/videos", "/api/roi/config", "/api/roi/frame", "/api/stream/video",
             "/api/stream/telemetry", "/api/audit-logs", "/api/eval/status", "/api/eval/results"}
    writes = {"/api/roi/save", "/api/videos/upload", "/api/eval/run"}

    def _local(self):
        host = f"127.0.0.1:{self.server.server_port}"
        return (self.client_address[0] == "127.0.0.1"
                and self.headers.get("Host") == host
                and self.headers.get("Origin", "http://" + host) == "http://" + host
                and self.headers.get("Sec-Fetch-Site", "none") in {"same-origin", "none"})

    def _get_current_user(self):
        # A fixed audit label, never a dashboard account or a session cookie.
        return dict(username="local", full_name="Cá nhân", role="local") if self._local() else None

    def _require_roles(self, allowed_roles, body_data=None):
        # Only the explicitly listed routes below can reach the shared handler.
        return self._get_current_user()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def do_GET(self):
        if not self._local():
            return self.send_error(403)
        path = urlparse(self.path).path
        if path == "/favicon.ico":
            self.send_response(204)
            return self.end_headers()
        if path == "/api/stream/video" and self.headers.get("Sec-Fetch-Site") != "same-origin":
            return self.send_error(403)
        if (path in self.reads or re.fullmatch(r"/api/violations/[0-9]{1,19}/verify", path)
                or path.startswith(("/videos/", "/configured-evidence/",
                                    "/artifacts/evaluation/video_eval_crops/", "/reports/video_eval_crops/"))):
            return super().do_GET()
        self.send_error(404)

    def do_POST(self):
        path = urlparse(self.path).path
        if path not in self.writes and not re.fullmatch(r"/api/violations/[0-9]{1,19}/status", path):
            return self.send_error(404)
        if not self._local() or self.headers.get("Sec-Fetch-Site") != "same-origin":
            return self.send_error(403)
        self.connection.settimeout(30)
        return super().do_POST()


def make_server():
    return web.ThreadingHTTPServer(("127.0.0.1", 0), PersonalHandler)


def configure():
    folder = Path("artifacts/personal")
    folder.mkdir(parents=True, exist_ok=True)
    cfg = web.with_overrides(web.load_settings(), skip_frames=11, imgsz=640,
                             roi_crop=False, roi_recheck=True, db=str(folder / "local.db"),
                             evidence_dir=str(folder / "evidence"))
    cfg["performance"]["use_onnx"] = True
    web.resolve_model_path(cfg)
    web._dashboard_cfg = cfg
    web.DB_PATH = cfg["database"]["db_path"]
    web.db = web.ViolationDatabase(web.DB_PATH)
    return folder


def main():
    folder = configure()
    with make_server() as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Giám sát vỉa hè · {url}\nẢnh cảnh báo lưu tại {folder.resolve() / 'evidence'}", flush=True)
        Thread(target=web._open_web_tab, args=(url,), daemon=True).start()
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            input("Nhấn Enter khi muốn đóng ứng dụng.\n")
        except (KeyboardInterrupt, EOFError):
            pass
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
