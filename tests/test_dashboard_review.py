"""Hồi quy Dashboard với dữ liệu tạm, không khởi chạy model hoặc dùng DB của dự án."""
from html.parser import HTMLParser
from io import BytesIO
import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import sqlite3
from threading import Barrier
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


def test_local_dashboard_assets():
    html = web.player_html(web.load_settings())
    page = Page(html)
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
    html = web.player_html(cfg)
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
    html = web.player_html(cfg)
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


@pytest.mark.parametrize("layer", ["full", "raw", "crop"])
@pytest.mark.parametrize("failure", ["FILE_MISSING", "HASH_MISMATCH_TAMPERED", "NO_HASH_RECORDED"])
def test_decision_rechecks_all_layers_after_preview(records, layer, failure):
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
    for status in ("confirmed", "resolved"):
        code, response = post_decision({"status": status, "expected_status": "pending"})
        assert code == 422 and not response["ok"]
        assert response["layer"] == layer and response["reason"] == failure
        assert str(path) not in response["error"]
    assert records.get_violation_by_id(1) == before and not records.get_audit_logs()
    assert post_decision({"status": "dismissed", "dismiss_reason": "Không đủ bằng chứng"})[0] == 200
    assert len(records.get_audit_logs()) == 1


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
