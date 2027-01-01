"""Validate the separate, loopback-only single user application."""
from http.client import HTTPConnection
import json
from threading import Thread
from unittest.mock import patch

import pytest

from dashboard import personal


@pytest.fixture
def request_local():
    with personal.make_server() as server:
        assert server.server_address[0] == "127.0.0.1"
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        def send(path, method="GET", headers=None, body=None):
            with_conn = HTTPConnection(*server.server_address, timeout=4)
            try:
                with_conn.request(method, path, headers=headers or {}, body=body)
                response = with_conn.getresponse()
                return response.status, response.read()
            finally:
                with_conn.close()
        try:
            yield send
        finally:
            server.shutdown()
            worker.join()


def test_personal_interface(request_local):
    status, html = request_local("/?tab=research")
    assert status == 200
    for text in ("btn-tab-violations", "roiCanvas", "player-save", "audit-logs-tbody",
                 "Thêm video", "Xác nhận", "Đánh dấu đã xử lý", "Mở lại hồ sơ"):
        assert text.encode() in html
    for text in ("loginOverlay", "/api/auth/", "admin-users-panel", "Đăng nhập", "Vai trò", "Tài khoản"):
        assert text.encode() not in html
    assert b'btn-start-eval' in html
    normal = request_local("/")[1]
    assert b'id="btn-start-eval"' not in normal
    assert b'id="btn-tab-violations"' in normal
    for path in ("/api/users", "/api/auth/status", "/api/auth/me"):
        assert request_local(path)[0] == 404
    for path in ("/api/users", "/api/auth/login", "/api/auth/logout"):
        assert request_local(path, "POST")[0] == 404
    # The original server must still require authentication.
    regular = personal.web.player_html(personal.web.dashboard_settings())
    assert 'id="loginOverlay"' in regular and 'id="admin-users-panel"' in regular


def test_private_only(request_local):
    assert request_local("/", headers={"Host": "example.org"})[0] == 403
    for path in ("/api/violations/1/status", "/api/roi/save", "/api/videos/upload", "/api/eval/run"):
        assert request_local(path, "POST")[0] == 403
        assert request_local(path, "POST", {"Origin": "https://example.org", "Sec-Fetch-Site": "same-origin"})[0] == 403
    assert request_local("/api/stream/video?name=v.mp4&token=1")[0] == 403


def test_review_local_records(request_local, tmp_path, monkeypatch):
    db = personal.web.ViolationDatabase(str(tmp_path / "local.db"))
    monkeypatch.setattr(personal.web, "db", db)
    image = tmp_path / "record.jpg"
    image.write_bytes(b"test image")
    ids = [db.insert_violation("A", i, "2026-12-01 09:00:00", .92, 88, str(image)) for i in range(3)]

    def review(key, status, reason=None, expected="pending"):
        payload = json.dumps(dict(expected_status=expected, status=status, dismiss_reason=reason, reviewed_by="admin"))
        return request_local(f"/api/violations/{key}/status", "POST", {"Sec-Fetch-Site": "same-origin"}, payload)[0]

    def records(status):
        code, body = request_local("/api/violations?status=" + status)
        assert code == 200
        return json.loads(body)

    assert len(records("pending")) == 3
    assert review(ids[0], "resolved") == 400
    assert review(ids[0], "confirmed") == 200
    assert db.get_violation_by_id(ids[0])["reviewed_by"] == "Cá nhân"
    assert review(ids[0], "dismissed", "stale") == 409
    assert records("confirmed")[0]["id"] == ids[0]
    for reason in (None, "  ", "a" * 301):
        assert review(ids[1], "dismissed", reason) == 400
    assert review(ids[1], "dismissed", "  Nhầm xe  ") == 200
    dismissed = records("dismissed")[0]
    assert dismissed["dismiss_reason"] == "Nhầm xe" and dismissed["reviewed_at"]
    assert review(ids[1], "pending", expected="dismissed") == 200
    assert review(ids[0], "resolved", expected="confirmed") == 200
    assert review(ids[0], "confirmed", expected="resolved") == 200
    assert request_local("/api/audit-logs")[0] == 200
    image.write_bytes(b"changed")
    assert review(ids[2], "confirmed") == 422
    assert [row["id"] for row in records("pending")] == [ids[2], ids[1]]


def test_dashboard_player_honors_preview(request_local):
    def stream(self, name, token, **options):
        assert name == "v.mp4" and token == 25
        assert options.get("force_save", False) is False
        assert options["save_evidence"] is False
        self.send_response(204)
        self.end_headers()

    with patch.object(personal.PersonalHandler, "stream_ai_video", stream):
        assert request_local("/api/stream/video?name=v.mp4&token=25&force_save=1&save=0",
                             headers={"Sec-Fetch-Site": "same-origin"})[0] == 204
