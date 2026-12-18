"""Mục 20.6. Thử luồng MJPEG ở 127.0.0.1 bằng khách chỉ xem và cổng tạm."""
import argparse
from contextlib import closing, contextmanager, chdir
from http.client import HTTPConnection
import json
from pathlib import Path
import threading
import time
from unittest.mock import patch
from urllib.parse import urlencode

from check import NAME, ROOT, stream_init
from dashboard import web_app as web


VIDEO = NAME + ".mp4"


@contextmanager
def request(port, route, **params):
    with closing(HTTPConnection("127.0.0.1", port, timeout=45)) as client:
        client.request("GET", "/api/stream/" + route + "?" + urlencode(params))
        with client.getresponse() as response:
            yield response


def snapshot(port, sid, expected):
    deadline = time.monotonic() + 10
    while True:
        with request(port, "telemetry", video=VIDEO, sid=sid) as response:
            assert response.status == 200
            data = json.loads(response.read())
        if data["status"] == expected:
            return {k: data.get(k) for k in ("status", "token", "roi_crop_active", "startup_failed")}
        if time.monotonic() >= deadline:
            raise RuntimeError((sid, data))
        time.sleep(.05)


def read_frame(response):
    assert response.status == 200 and "multipart" in response.getheader("Content-Type")
    assert response.readline() == b"--frame\r\n"
    assert response.readline().strip() == b"Content-Type: image/jpeg"
    size = int(response.readline().split(b":")[1])
    assert response.readline() == b"\r\n"
    data = response.read(size)
    assert data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9")
    assert response.read(2) == b"\r\n"


def exercise(port):
    # Hai tab chủ động dùng cùng token. HTTP client không gửi cookie hoặc tài khoản.
    params = dict(name=VIDEO, token=17, skip=11)
    result = {}
    with request(port, "video", sid="left", roi_crop=1, **params) as left:
        read_frame(left)
        result["first_http"] = left.status
        with patch("utils.build_tracker_from_settings", side_effect=RuntimeError("test_init")):
            with request(port, "video", sid="right", roi_crop=0, **params) as broken:
                assert broken.status == 503 and b"test_init" not in broken.read()
                result["failed_http"] = broken.status
        result["failed_tab"] = snapshot(port, "right", "stopped")
        assert result["failed_tab"]["startup_failed"]
        result["left_after_failure"] = snapshot(port, "left", "streaming")
        read_frame(left)
        with request(port, "video", sid="right", roi_crop=0, **params) as right:
            read_frame(right)
            result["retry_http"] = right.status
            result["right"] = snapshot(port, "right", "streaming")
            result["left"] = snapshot(port, "left", "streaming")
            assert result["left"]["roi_crop_active"] and not result["right"]["roi_crop_active"]
        result["closed_tab"] = snapshot(port, "right", "stopped")
        result["left_after_close"] = snapshot(port, "left", "streaming")
        read_frame(left)
    result["last_closed"] = snapshot(port, "left", "stopped")
    with web._STREAM_LOCK:
        result["tokens_left"] = len(web._ACTIVE_STREAM_TOKENS)
    assert result["tokens_left"] == 0
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Cần đường dẫn kết quả mới")
    with chdir(ROOT):
        probe = stream_init(web, web.load_settings())
        assert probe == dict(http=503, released=True, tokens_left=0, status="stopped")
        with web.ThreadingHTTPServer(("127.0.0.1", 0), web.DashboardHandler) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                data = exercise(server.server_port)
            finally:
                server.shutdown()
                worker.join()
    with args.out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(dict(video=VIDEO, probe=probe, http=data), f, ensure_ascii=False, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
