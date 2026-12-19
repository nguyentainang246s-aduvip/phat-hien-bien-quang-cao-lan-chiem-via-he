"""Tải MP4 từ Dashboard qua HTTP cục bộ, dùng video và SQLite tạm."""
from contextlib import closing
from hashlib import sha256
from http.client import HTTPConnection
import json
from io import BytesIO
import sqlite3
from pathlib import Path
from threading import Thread
from urllib.parse import quote

import cv2
import numpy as np
import pytest

from dashboard import web_app as web
from dashboard.video_upload import UploadError, receive_video
from database import ViolationDatabase


@pytest.fixture
def clip(tmp_path):
    path = tmp_path / "source.mp4"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10, (160, 96))
    try:
        assert writer.isOpened()
        for n in range(6):
            writer.write(np.full((96, 160, 3), n * 20, np.uint8))
    finally:
        writer.release()
    return path.read_bytes()


@pytest.fixture
def request_web(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(web, "db", ViolationDatabase(str(tmp_path / "trial.db")))
    monkeypatch.setattr(web, "_SESSIONS", {})
    monkeypatch.delenv("DASHBOARD_OFFICER_PIN", raising=False)
    tokens = {role: web._create_session(dict(username=role, full_name=role, role=role))
              for role in ("admin", "officer", "supervisor")}
    with web.ThreadingHTTPServer(("127.0.0.1", 0), web.DashboardHandler) as server:
        thread = Thread(target=server.serve_forever, args=(.02,), daemon=True)
        thread.start()

        def request(path, body=None, role="admin", headers=None):
            fields = dict(headers or {})
            if role:
                fields["Cookie"] = "datn_session=" + tokens[role]
            with closing(HTTPConnection("127.0.0.1", server.server_port, timeout=10)) as client:
                client.request("GET" if body is None else "POST", path, body, fields)
                response = client.getresponse()
                content = response.read()
                if "application/json" in response.getheader("Content-Type", ""):
                    content = json.loads(content)
                return response.status, content

        try:
            yield request
        finally:
            server.shutdown()
            thread.join()


NAME = "Cảnh phố 01.mp4"
URL = "/api/videos/upload?name=" + quote(NAME)
UPLOADS = Path("data/videos/uploads")


def test_upload_list_play_draw_and_keep_original(request_web, clip):
    status, data = request_web(URL, clip)
    assert status == 201 and data["filename"] == NAME
    assert (UPLOADS / NAME).read_bytes() == clip
    status, videos = request_web("/api/roi/videos")
    assert status == 200 and [v["filename"] for v in videos] == [NAME]
    assert videos[0]["width"] == 160 and not videos[0]["has_roi"]
    assert request_web("/videos/" + quote(NAME), headers={"Range": "bytes=0-19"}) == (206, clip[:20])
    assert request_web("/api/roi/frame?video=" + quote(NAME))[1].startswith(b"\xff\xd8")
    payload = dict(video=NAME, source_sha256=sha256(clip).hexdigest(), revision="",
                   resolution=dict(width=160, height=96), polygons=[[[1, 1], [150, 2], [80, 82]]])
    assert request_web("/api/roi/save", json.dumps(payload).encode())[0] == 200
    assert web.get_roi_config(NAME)["polygons"] == payload["polygons"]
    assert request_web(URL, clip)[0] == 409
    assert (UPLOADS / NAME).read_bytes() == clip
    assert [e["action"] for e in web.db.get_audit_logs()].count("VIDEO_UPLOAD") == 1


def test_upload_preserves_sample(request_web, clip):
    sample = Path("data/videos") / NAME
    sample.parent.mkdir(parents=True)
    sample.write_bytes(b"sample")
    assert request_web(URL, clip)[0] == 409
    assert sample.read_bytes() == b"sample"


@pytest.mark.parametrize("role,status", [(None, 401), ("officer", 403), ("supervisor", 403)])
def test_upload_requires_admin(request_web, role, status):
    assert request_web(URL, b"test", role=role)[0] == status
    assert not UPLOADS.exists()


def test_reject_invalid_files_and_clean_up(request_web):
    assert request_web(URL, b"")[0] == 400
    assert request_web(URL, b"bad", headers={"Content-Length": str(513 * 1024 * 1024)})[0] == 413
    assert request_web("/api/videos/upload?name=clip.txt", b"data")[0] == 415
    assert request_web(URL, b"not a movie")[0] == 422
    assert request_web(URL, b"\x00\x00\x00\x18ftypisom" + bytes(40))[0] == 422
    assert not list(UPLOADS.glob("*"))


def test_interrupted_upload_releases_slot_and_removes_partial_file(request_web, clip):
    with pytest.raises(UploadError) as error:
        receive_video(BytesIO(clip[:200]), NAME, str(len(clip)), audit=lambda *_: pytest.fail("partial"))
    assert error.value.status == 400
    assert not list(UPLOADS.iterdir())
    assert request_web(URL, clip)[0] == 201


def test_audit_failure_rolls_back_new_file(request_web, clip, monkeypatch):
    def fail(*args):
        raise sqlite3.OperationalError("test")

    monkeypatch.setattr(web.db, "log_audit", fail)
    assert request_web(URL, clip)[0] == 500
    assert not list(UPLOADS.iterdir())
    assert web.get_roi_videos_list() == []


def test_upload_in_progress_is_hidden_and_second_upload_is_rejected(request_web, clip):
    class CheckWhileReading(BytesIO):
        def read(self, n=-1):
            assert 0 < n <= 1024 * 1024
            assert web.get_roi_videos_list() == []
            assert request_web(URL, b"second upload")[0] == 409
            return super().read(n)

    receive_video(CheckWhileReading(clip), NAME, str(len(clip)), audit=lambda *_: None)
    assert (UPLOADS / NAME).read_bytes() == clip
