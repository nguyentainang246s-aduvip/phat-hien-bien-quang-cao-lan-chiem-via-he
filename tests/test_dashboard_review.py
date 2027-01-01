"""Hồi quy Dashboard với dữ liệu tạm, không khởi chạy model hoặc dùng DB của dự án."""
from html.parser import HTMLParser
from http.client import HTTPConnection
from io import BytesIO
import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import sqlite3
from threading import Barrier, Thread
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import numpy as np

from dashboard import web_app as web
from database.db import EvidenceIntegrityError, ViolationDatabase
from evidence import EvidenceSaver
from evidence.recorder import EvidenceRecorder


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.ids = []
        self.sources = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.append(attrs["id"])
        if tag in {"link", "script", "img"}:
            self.sources.append(attrs.get("src") or attrs.get("href") or "")


def evidence_request(tmp_path, monkeypatch, output):
    monkeypatch.chdir(tmp_path)
    image = tmp_path / "evidence" / "sample.jpg"
    image.parent.mkdir()
    image.write_bytes(b"\xff\xd8sample\xff\xd9")
    # Giữ nguyên đường xử lý GET và bộ ghi header của BaseHTTPRequestHandler.
    handler = web.DashboardHandler.__new__(web.DashboardHandler)
    handler.path = "/evidence/sample.jpg"
    handler.request_version = "HTTP/1.1"
    handler.requestline = "GET /evidence/sample.jpg HTTP/1.1"
    handler.command = "GET"
    handler.close_connection = False
    handler.wfile = output
    return handler


@pytest.mark.parametrize("error", [ConnectionAbortedError, ConnectionResetError, BrokenPipeError])
@pytest.mark.parametrize("phase", ["headers", "body"])
def test_evidence_client_disconnect_closes_response(tmp_path, monkeypatch, error, phase):
    class Disconnected(BytesIO):
        def write(self, data):
            if phase == "headers" or self.tell():
                raise error("client closed")
            return super().write(data)

    handler = evidence_request(tmp_path, monkeypatch, Disconnected())
    handler.do_GET()
    assert handler.close_connection


def test_evidence_unrelated_write_error_is_visible(tmp_path, monkeypatch):
    class FailedOutput(BytesIO):
        def write(self, data):
            if self.tell():
                raise OSError("unexpected I/O error")
            return super().write(data)

    handler = evidence_request(tmp_path, monkeypatch, FailedOutput())
    with pytest.raises(OSError, match="unexpected I/O error"):
        handler.do_GET()


def test_local_dashboard_assets():
    html = web.player_html(web.load_settings())
    page = Page(html)
    assert {i for i in page.ids if i.startswith("btn-tab-")} == {
        "btn-tab-eval", "btn-tab-violations", "btn-tab-audit"
    }
    assert {"edit-roi", "player-save", "roi-video-list", "roiCanvas"} <= set(page.ids)
    assert not {"player-video-list", "player-conf-select", "player-force-save",
                "player-skip-select", "player-roi-recheck", "player-roi-crop",
                "player-imgsz-select", "eval-gt-table", "btn-start-eval"}.intersection(page.ids)
    assert not any(url.startswith(("http:", "https:", "//")) for url in page.sources)
    assert "fillDemoCreds" not in html
    assert "__REVIEW_SCRIPT__" not in html and "__DASHBOARD_STYLE__" not in html
    assert "function renderCases()" in html and ".case-actions" in html
    assert len(page.ids) == len(set(page.ids))
    assert {"case-statuses", "reviewDialog", "case-search", "loginOverlay"} <= set(page.ids)


@pytest.mark.parametrize("default", [False, True])
def test_player_crop_switch_overrides_only_this_request(default, monkeypatch):
    cfg = web.with_overrides(web.load_settings(), roi_crop=default)
    monkeypatch.setattr(web, "_dashboard_cfg", cfg)
    html = web.player_html(cfg, research=True)
    switch = html.split('id="player-roi-crop"', 1)[1].split(">", 1)[0]
    assert 'role="switch"' in switch and ("checked" in switch) is default
    assert "__ROI_CROP_CHECKED__" not in html
    assert web.player_settings(cfg, {}) == cfg
    for value in (not default, default):
        handler = Mock(path=f"/api/stream/video?name=clip.mp4&roi_crop={int(value)}&skip=3&force_save=1")
        handler._get_current_user.return_value = None
        web.DashboardHandler.do_GET(handler)
        options = handler.stream_ai_video.call_args.kwargs
        assert options["cfg"]["enhancements"]["roi_crop"]["enabled"] is value
        assert options["cfg"]["performance"]["frame_skip"] == 3
        assert not options["force_save"] and not options["save_evidence"]
        assert cfg["enhancements"]["roi_crop"]["enabled"] is default


@pytest.mark.parametrize("value", ["", "true", "2", "0&roi_crop=1"])
def test_player_rejects_invalid_or_duplicate_crop_query(value, monkeypatch):
    monkeypatch.setattr(web, "_dashboard_cfg", web.load_settings())
    handler = Mock(path=f"/api/stream/video?name=clip.mp4&roi_crop={value}")
    web.DashboardHandler.do_GET(handler)
    handler.send_error.assert_called_once_with(400, "Invalid player parameters")
    handler.stream_ai_video.assert_not_called()


@pytest.mark.parametrize("skip", (3, 5, 11))
def test_player_accepts_demo_skip_without_changing_default(skip):
    cfg = web.load_settings()
    original = cfg["performance"]["frame_skip"]
    html = web.player_html(cfg, research=True)
    options = html.split('id="player-skip-select"', 1)[1].split("</select>", 1)[0]
    assert f'value="{skip}"' in options
    assert f'value="{original}" selected' in options
    assert web.player_settings(cfg, {"skip": [str(skip)]})["performance"]["frame_skip"] == skip
    assert cfg["performance"]["frame_skip"] == original


@pytest.fixture
def records(tmp_path, monkeypatch):
    db = ViolationDatabase(str(tmp_path / "test.db"))
    recorder = EvidenceRecorder(db, EvidenceSaver(str(tmp_path / "ảnh")), "demo")
    item = dict(track_id=1, box=(20, 15, 80, 95), conf=0.83, spatial_res={"overlap_pct": 45.2})
    assert recorder.record(item, np.full((120, 160, 3), 120, np.uint8))
    monkeypatch.setattr(web, "db", db)
    return db


def post_decision(body, role="officer"):
    actor = {"username": "reviewer", "full_name": "Cán bộ", "role": role}
    handler = SimpleNamespace(
        path="/api/violations/1/status", client_address=("127.0.0.1", 1234),
        _is_local_request=lambda: True, _read_json_body=lambda: (body, True),
        _get_current_user=lambda: actor, headers={}, wfile=BytesIO(),
        send_response=Mock(), send_header=Mock(), end_headers=Mock(),
    )
    handler._require_roles = lambda *a, **kw: web.DashboardHandler._require_roles(handler, *a, **kw)
    web.DashboardHandler.do_POST(handler)
    return handler.send_response.call_args.args[0], json.loads(handler.wfile.getvalue())


@pytest.fixture
def dashboard(records, monkeypatch):
    """Serve only the temporary database. Keep concurrent sessions independent."""
    monkeypatch.setattr(web, "_SESSIONS", {})
    monkeypatch.delenv("DASHBOARD_OFFICER_PIN", raising=False)
    with web.ThreadingHTTPServer(("127.0.0.1", 0), web.DashboardHandler) as server:
        worker = Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        worker.start()

        def request(path, body=None, token=None):
            headers = {"Content-Type": "application/json"}
            if token:
                headers["Cookie"] = "datn_session=" + token
            with closing(HTTPConnection(*server.server_address, timeout=5)) as conn:
                conn.request("GET" if body is None else "POST", "/api/" + path,
                             None if body is None else json.dumps(body), headers)
                res = conn.getresponse()
                return res.status, json.loads(res.read())

        try:
            yield request
        finally:
            server.shutdown()
            worker.join()


def session(name, role):
    return web._create_session(dict(username=name, full_name=name, role=role))


def test_lock_revokes_all_sessions_even_after_unlock(dashboard, records):
    assert records.create_user("member", "Thử", "officer", "demo-only")[0]
    tokens = [session("member", "officer") for _ in range(2)]
    admin = session("admin", "admin")
    for active in (False, True):
        assert dashboard("users", dict(action="toggle_active", username="Member", is_active=active), admin)[0] == 200
        for token in tokens:
            assert not dashboard("auth/status", token=token)[1]["authenticated"]
            assert dashboard("violations/1/status", {"status": "confirmed"}, token)[0] == 401
    assert records.get_violation_by_id(1)["status"] == "pending"
    assert [row["action"] for row in records.get_audit_logs()] == ["USER_TOGGLE"] * 2


@pytest.mark.parametrize("value", ["false", None, 1])
def test_toggle_needs_explicit_boolean(dashboard, records, value):
    assert records.create_user("member", "Thử", "officer", "demo-only")[0]
    assert records.set_user_active("member", False)
    payload = dict(action="toggle_active", username="member", is_active=value)
    assert dashboard("users", payload, session("admin", "admin"))[0] == 400
    assert not records.authenticate_user("member", "demo-only")
    assert not records.get_audit_logs()


@pytest.mark.parametrize("action", ["create", "toggle_active"])
def test_user_changes_roll_back_if_audit_fails(dashboard, records, action):
    payload = dict(action=action, username="member", full_name="Thử", role="officer",
                   password="demo-only", is_active=False)
    if action == "toggle_active":
        assert records.create_user("member", "Thử", "officer", "demo-only")[0]
    before = records.list_users()
    with closing(records.get_connection()) as conn, conn:
        conn.execute("CREATE TRIGGER no_log BEFORE INSERT ON audit_logs BEGIN SELECT RAISE(IGNORE); END")
    assert dashboard("users", payload, session("admin", "admin"))[0] == 500
    assert records.list_users() == before
    assert not records.get_audit_logs()


def test_legacy_officer_pin_has_officer_permissions_only(dashboard, records, monkeypatch):
    monkeypatch.setenv("DASHBOARD_OFFICER_PIN", "trial")
    case = "violations/1/status"
    assert dashboard(case, dict(officer_pin="trial", status="dismissed", dismiss_reason="Thử"))[0] == 200
    assert dashboard(case, dict(officer_pin="trial", status="pending"))[0] == 403
    log, = records.get_audit_logs()
    assert log["role"] == "officer" and log["username"] == "pin_officer"


def test_unknown_account_action_does_not_create_user(dashboard, records):
    body = dict(action="toggle", username="member", full_name="Thử", role="officer", password="demo-only")
    before = records.list_users()
    assert dashboard("users", body, session("admin", "admin"))[0] == 400
    assert records.list_users() == before and not records.get_audit_logs()


def test_logout_revokes_even_if_audit_is_unavailable(dashboard, records):
    token = session("member", "officer")
    with closing(records.get_connection()) as conn, conn:
        conn.execute("CREATE TRIGGER no_log BEFORE INSERT ON audit_logs BEGIN SELECT RAISE(IGNORE); END")
    code, data = dashboard("auth/logout", {}, token)
    assert code == 200 and data["ok"] and data["audit_failed"]
    assert not dashboard("auth/status", token=token)[1]["authenticated"]


def test_outdated_view_gets_conflict_when_other_officer_dismissed(records):
    assert post_decision(dict(status="dismissed", dismiss_reason="Thử"))[0] == 200
    assert post_decision(dict(status="confirmed", expected_status="pending"))[0] == 409
    assert len(records.get_audit_logs()) == 1


@pytest.mark.parametrize("old,target,role,code", [
    ("pending", "resolved", "officer", 400),
    ("confirmed", "pending", "supervisor", 400),
    ("dismissed", "resolved", "officer", 403),
    ("resolved", "dismissed", "officer", 403),
    ("dismissed", "confirmed", "supervisor", 400),
    ("resolved", "pending", "supervisor", 400),
])
def test_api_respects_review_workflow(records, old, target, role, code):
    if old != "pending":
        assert records.update_violation_status(1, old)
    before = records.get_violation_by_id(1), records.get_audit_logs()
    result, data = post_decision(dict(status=target, expected_status=old, dismiss_reason="Thử"), role)
    assert result == code and not data["ok"] and data["error"]
    assert (records.get_violation_by_id(1), records.get_audit_logs()) == before


@pytest.mark.parametrize("reason", [None, "  \n", [], False, "x" * 301])
def test_bad_dismissal_reason_keeps_case_and_log_unchanged(records, reason):
    before = records.get_violation_by_id(1)
    code, result = post_decision({"status": "dismissed", "expected_status": "pending",
                                  "dismiss_reason": reason})
    assert code == 400 and not result["ok"] and result["error"]
    assert records.get_violation_by_id(1) == before
    assert not records.get_audit_logs()


def test_confirmation_ignores_leftover_reason_and_dismissal_records_trimmed_reason(records):
    assert post_decision({"status": "confirmed", "dismiss_reason": "Bản nháp"})[0] == 200
    assert records.get_violation_by_id(1)["dismiss_reason"] is None
    assert records.get_audit_logs()[0]["details"] == "pending -> confirmed"
    reason = "Đ" * 300
    assert post_decision({"status": "dismissed", "dismiss_reason": " " + reason + " "})[0] == 200
    assert records.get_violation_by_id(1)["dismiss_reason"] == reason
    assert records.get_audit_logs()[0]["details"] == f"confirmed -> dismissed | Lý do: {reason}"


def test_old_browser_tab_does_not_replace_decision_or_add_audit(records):
    assert post_decision({"status": "confirmed", "expected_status": "pending"})[0] == 200
    code, result = post_decision({"status": "dismissed", "expected_status": "pending",
                                  "dismiss_reason": "Bản nháp cũ"})
    assert code == 409 and not result["ok"]
    case = records.get_violation_by_id(1)
    assert case["status"] == "confirmed" and not case["dismiss_reason"]
    assert len(records.get_audit_logs()) == 1


def test_simultaneous_decision_between_read_and_write(records, monkeypatch):
    original = records.get_violation_by_id

    def read_before_other_commit(violation_id):
        case = original(violation_id)
        records.update_violation_status(violation_id, "dismissed", "Người khác", "Ngoài ROI")
        return case

    monkeypatch.setattr(records, "get_violation_by_id", read_before_other_commit)
    code, result = post_decision({"status": "confirmed", "expected_status": "pending"})
    assert code == 409 and not result["ok"]
    assert original(1)["dismiss_reason"] == "Ngoài ROI"
    logs = records.get_audit_logs()
    assert len(logs) == 1 and "pending -> dismissed" in logs[0]["details"]
    assert logs[0]["username"] != "reviewer"


@pytest.mark.parametrize("action", ["ABORT, 'test'", "IGNORE"])
def test_audit_write_failure_rolls_back_entire_decision(records, action):
    original = records.get_violation_by_id(1)
    with closing(records.get_connection()) as conn:
        conn.execute(f"CREATE TRIGGER block_log BEFORE INSERT ON audit_logs "
                     f"BEGIN SELECT RAISE({action}); END")
        conn.commit()
    request = {"status": "confirmed", "expected_status": "pending"}
    code, result = post_decision(request)
    assert code == 500 and not result["ok"]
    assert records.get_violation_by_id(1) == original
    assert not records.get_audit_logs()
    with closing(records.get_connection()) as conn:
        conn.execute("DROP TRIGGER block_log")
        conn.commit()
    assert post_decision(request)[0] == 200
    assert post_decision(request)[0] == 409
    log, = records.get_audit_logs()
    assert log["username"] == "reviewer" and log["role"] == "officer"
    assert log["action"] == "STATUS_UPDATE" and log["target_id"] == "#1"
    assert log["details"] == "pending -> confirmed"
    assert log["timestamp"] == records.get_violation_by_id(1)["reviewed_at"]


@pytest.mark.parametrize("old, target", [("pending", "confirmed"), ("confirmed", "resolved")])
@pytest.mark.parametrize("layer", ["full", "raw", "crop"])
@pytest.mark.parametrize("failure", ["FILE_MISSING", "HASH_MISMATCH_TAMPERED", "NO_HASH_RECORDED"])
def test_decision_rechecks_all_layers_after_preview(records, layer, failure, old, target):
    if old == "confirmed":
        assert post_decision({"status": "confirmed"})[0] == 200
    previous_logs = records.get_audit_logs()
    assert records.verify_evidence_integrity(1)["valid"]
    path = Path(records.get_violation_by_id(1)[layer + "_image_path"])
    if failure == "FILE_MISSING":
        path.unlink()
    elif failure == "HASH_MISMATCH_TAMPERED":
        path.write_bytes(path.read_bytes() + b"x")
    else:
        column = "evidence_sha256" if layer == "full" else layer + "_sha256"
        with closing(records.get_connection()) as conn:
            conn.execute(f"UPDATE violations SET {column} = '' WHERE id=1")
            conn.commit()
    before = records.get_violation_by_id(1)
    result = records.verify_evidence_integrity(1)
    assert not result["valid"] and result["reason"] == failure
    assert result["layers"][layer]["reason"] == failure
    if layer != "full":
        assert result["layers"]["full"]["valid"]
    code, response = post_decision({"status": target, "expected_status": old})
    assert code == 422 and not response["ok"]
    assert response["layer"] == layer and response["reason"] == failure
    assert str(path) not in response["error"]
    assert records.get_violation_by_id(1) == before and records.get_audit_logs() == previous_logs
    assert post_decision({"status": "dismissed", "dismiss_reason": "Không đủ bằng chứng"})[0] == 200
    assert len(records.get_audit_logs()) == len(previous_logs) + 1


def test_cannot_close_confirmed_case_after_losing_raw_photo(records):
    assert post_decision({"status": "confirmed"})[0] == 200
    Path(records.get_violation_by_id(1)["raw_image_path"]).unlink()
    assert post_decision({"status": "resolved", "expected_status": "confirmed"})[0] == 422
    assert records.get_violation_by_id(1)["status"] == "confirmed"
    assert len(records.get_audit_logs()) == 1


def test_two_reviewers_commit_only_one_decision_and_one_log(records):
    barrier = Barrier(2, timeout=10)

    def submit(status):
        barrier.wait()
        ok = records.update_violation_status(
            1, status, reviewed_by=status, expected_status="pending",
            actor=dict(username=status, full_name="Cán bộ", role="officer"))
        return status, ok

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(submit, ["confirmed", "dismissed"]))
    winner, = [status for status, ok in results if ok]
    log, = records.get_audit_logs()
    assert records.get_violation_by_id(1)["status"] == winner == log["username"]
    assert log["details"] == f"pending -> {winner}"


def test_legacy_migration_never_trusts_files_without_original_digests(tmp_path):
    from hashlib import sha256

    photo = EvidenceSaver(str(tmp_path / "legacy")).save_evidence(
        np.full((100, 150, 3), 90, np.uint8), (5, 25, 45, 85), 1)
    path = str(tmp_path / "legacy.db")
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("""CREATE TABLE violations (
            id INTEGER PRIMARY KEY, camera_id TEXT, track_id INTEGER, timestamp TEXT,
            full_image_path TEXT, raw_image_path TEXT, crop_image_path TEXT, evidence_sha256 TEXT)""")
        conn.execute("INSERT INTO violations VALUES (1, 'demo', 1, '2026-12-15', ?, ?, ?, ?)",
                     (photo["full_path"], photo["raw_path"], photo["crop_path"], photo["sha256"]))
        conn.commit()
    for _ in range(2):
        db = ViolationDatabase(path)
        row = db.get_violation_by_id(1)
        assert row["status"] == "pending" and row["supplements_id"] is None
        assert row["evidence_sha256"] == sha256(Path(photo["full_path"]).read_bytes()).hexdigest()
        assert not row["raw_sha256"] and not row["crop_sha256"]
        result = db.verify_evidence_integrity(1)
        assert result["layers"]["full"]["valid"] and result["reason"] == "NO_HASH_RECORDED"
        with pytest.raises(EvidenceIntegrityError):
            db.update_violation_status(1, "confirmed")
        assert db.get_violation_by_id(1) == row and not db.get_audit_logs()


def test_existing_client_and_role_boundaries(records):
    assert post_decision({"status": "confirmed"}, role="admin")[0] == 403
    assert post_decision({"status": "dismissed", "dismiss_reason": "Nhầm đối tượng"})[0] == 200
    assert post_decision({"status": "pending"})[0] == 403
    assert post_decision({"status": "pending", "expected_status": "dismissed"}, role="supervisor")[0] == 200
    assert records.get_violation_by_id(1)["status"] == "pending"


@pytest.mark.parametrize("role", [None, "officer"])
def test_view_only_stream_cannot_request_evidence(role, monkeypatch):
    monkeypatch.setattr(web, "_dashboard_cfg", web.load_settings())
    handler = Mock(path="/api/stream/video?name=demo.mp4&force_save=1")
    handler._get_current_user.return_value = {"role": role} if role else None
    web.DashboardHandler.do_GET(handler)
    options = handler.stream_ai_video.call_args.kwargs
    assert options["save_evidence"] is bool(role)
    assert options["force_save"] is bool(role)

def test_eval_rejects_unknown_modes_and_keeps_rbac(dashboard, monkeypatch):
    monkeypatch.setattr(web, "_EVAL_STATE", dict(web._EVAL_STATE, status="idle"))
    monkeypatch.setattr(web, "_eval_worker_func", lambda *args: None)
    for mode in ("gt14", "batch"):
        assert dashboard("eval/run", {"mode": mode}, session("staff", "officer"))[0] == 403
    token = session("tester", "admin")
    for body in ({"mode": "other"}, {"mode": "single"}, {"mode": "single", "video": "../movie.mp4"}):
        assert dashboard("eval/run", body, token)[0] == 400
    assert web._EVAL_STATE["status"] == "idle"


def test_eval_official_or_legacy_is_recorded(dashboard, monkeypatch, records):
    from threading import Event
    monkeypatch.setattr(web, "_EVAL_STATE", dict(web._EVAL_STATE, status="idle"))
    called = Event()
    monkeypatch.setattr(web, "_eval_worker_func", lambda mode, video: called.set())
    for mode, key in [("gt14", "gt14_14_videos"), ("batch", "batch_6_videos"), ("legacy", "batch_3_videos")]:
        called.clear()
        web._EVAL_STATE["status"] = "idle"
        token = session("boss", "supervisor")
        assert dashboard("eval/run", {"mode": mode}, token)[0] == 200
        assert called.wait(2)
        assert records.get_audit_logs()[0]["details"] == key
        assert dashboard("eval/run", {"mode": mode}, token)[0] == 409

def test_research_exposes_gt14_without_old_dataset_selectors():
    page = Page(web.player_html(web.load_settings(), research=True))
    assert {"eval-ref", "btn-start-eval", "eval-gt-table"} <= set(page.ids)
    assert not {"eval-mode-select", "eval-video-select"}.intersection(page.ids)
    assert len(page.ids) == len(set(page.ids))


@pytest.mark.parametrize("authenticated,save,expected", [
    (True, "0", False), (False, "1", False), (True, "1", True)
])
def test_stream_recording_can_be_disabled_but_never_granted_by_url(authenticated, save, expected):
    request = Mock(path=f"/api/stream/video?name=clip.mp4&save={save}&force_save=1")
    request._get_current_user.return_value = {"role": "officer"} if authenticated else None
    web.DashboardHandler.do_GET(request)
    options = request.stream_ai_video.call_args.kwargs
    assert options["save_evidence"] is expected
    assert options["force_save"] is expected
