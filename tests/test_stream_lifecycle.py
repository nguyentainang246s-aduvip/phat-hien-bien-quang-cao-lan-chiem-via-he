"""Mục 20.6. Vòng đời luồng AI, lỗi khởi tạo và quyền sở hữu phiên phát."""
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import json
import re
import shutil
import subprocess
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock

import cv2
import numpy as np
import pytest

import utils
from dashboard import web_app as web


VIDEO = "video test.mp4"
FRAME = np.zeros((180, 320, 3), np.uint8)


def poll(sid="a"):
    request = Mock(path="/api/stream/telemetry?video=video%20test.mp4" + (f"&sid={sid}" if sid else ""),
                   wfile=BytesIO())
    web.DashboardHandler.do_GET(request)
    return json.loads(request.wfile.getvalue())


@pytest.fixture
def stream(monkeypatch):
    for attr in ("_ACTIVE_STREAM_TOKENS", "_STREAM_TELEMETRY", "_RECENT_STREAMS"):
        monkeypatch.setattr(web, attr, {})
    cap = Mock()
    cap.get.side_effect = lambda prop: 8 if prop == cv2.CAP_PROP_FPS else 0
    cap.read.side_effect = [(True, FRAME.copy()), (False, None)]
    monkeypatch.setattr(cv2, "VideoCapture", Mock(return_value=cap))
    tracker = Mock(last_roi_crop=None)
    tracker.track.return_value = []
    monkeypatch.setattr(utils, "build_tracker_from_settings", Mock(return_value=tracker))
    monkeypatch.setattr(web.time, "sleep", Mock())
    handler = Mock()
    cfg = web.with_overrides(utils.load_settings(), skip_frames=0)

    def run(save=False, overlay=False, force=False):
        web.DashboardHandler.stream_ai_video(handler, VIDEO, 42, session_id="a", cfg=cfg,
                                             overlay=overlay, save_evidence=save, force_save=force)

    return SimpleNamespace(run=run, cap=cap, handler=handler, tracker=tracker)


def test_web_hides_predicted_boxes_chips_and_concurrent_count(stream, monkeypatch):
    verifier = Mock(alert_count=2)
    verifier.process_frame.return_value = [
        dict(track_id=i, box=(10, 30, 70, 50), temporal_status="CONFIRMED",
             spatial_res={"overlap_pct": 85}, is_coasted=i == 1) for i in [1, 2]]
    monkeypatch.setattr(utils, "build_verifier_from_settings", Mock(return_value=verifier))
    draw = Mock()
    monkeypatch.setattr(utils, "draw_detection", draw)
    stream.run(overlay=True)
    assert [c.kwargs["track_id"] for c in draw.call_args_list] == [2]
    info = poll()
    assert [e["track_id"] for e in info["events"]] == [2]
    assert info["objects_count"] == info["active_confirmed_count"] == 1
    assert info["violations_count"] == 2 and info["saved_new_count"] == 0


def test_manual_save_is_consumed_before_automatic_replay(stream, monkeypatch):
    from evidence.recorder import EvidenceRecorder
    seen = []
    monkeypatch.setattr(EvidenceRecorder, "observe", lambda self, *args: seen.append(self.force_save))
    monkeypatch.setattr(web, "build_evidence_from_settings", Mock())
    stream.handler._get_current_user.return_value = {"role": "officer"}
    stream.cap.get.side_effect = lambda prop: {cv2.CAP_PROP_FPS: 8, cv2.CAP_PROP_FRAME_COUNT: 1}.get(prop, 0)
    stream.cap.read.side_effect = [(True, FRAME.copy()), (False, None)] * 2
    stream.cap.set.side_effect = [True, False]
    stream.run(save=True, force=True)
    assert seen == [True, False]


def test_rewind_clears_only_round_alerts(stream, monkeypatch):
    verifier = Mock(alert_count=0)
    def detect(*args, **kwargs):
        if not verifier.reset.called:
            verifier.alert_count += 1
        return []
    verifier.process_frame.side_effect = detect
    monkeypatch.setattr(utils, "build_verifier_from_settings", Mock(return_value=verifier))
    stream.cap.get.side_effect = lambda prop: {cv2.CAP_PROP_FPS: 8, cv2.CAP_PROP_FRAME_COUNT: 1}.get(prop, 0)
    stream.cap.read.side_effect = [(True, FRAME.copy()), (False, None), (True, FRAME.copy()), (False, None)]
    stream.cap.set.side_effect = [True, False]
    stream.run()
    info = poll()
    assert info["playback_round"] == 2 and info["round_alerts"] == 0
    assert info["violations_count"] == 1 and info["saved_new_count"] == 0
    assert not info["saving_enabled"]


def test_web_overlay_draws_each_id_once_and_leaves_fps_to_player(stream, monkeypatch):
    verifier = Mock(alert_count=1)
    verifier.process_frame.return_value = [
        dict(track_id=i, box=(10, 30 * i, 70, 30 * i + 20), temporal_status=status,
             spatial_res={"overlap_pct": 85})
        for i, status in enumerate(("CONFIRMED", "SUSPECTED", "MOVING", "NORMAL"), 1)
    ]
    monkeypatch.setattr(utils, "build_verifier_from_settings", Mock(return_value=verifier))
    put_text = Mock(wraps=cv2.putText)
    monkeypatch.setattr(cv2, "putText", put_text)
    stream.run(overlay=True)
    stream.handler.wfile.write.assert_called_once()
    texts = [call.args[1] for call in put_text.call_args_list]
    assert [text for text in texts if text.startswith("ID")] == [
        "ID:1 | CANH BAO 85%", "ID:2 | NGHI VAN 85%",
        "ID:3 | [BO QUA] DI CHUYEN", "ID:4 | BINH THUONG 85%",
    ]
    assert not any("FPS" in text for text in texts)
    info = poll()
    assert info["source_fps"] == 8 and info["processing_fps"] > 0 and info["inference_hz"] > 0


@pytest.mark.parametrize("fault", ["open", "metadata", "checker", "verifier", "tracker", "saver",
                                   "empty", "first_frame", "jpeg", "exception_on_release"])
def test_init_failure_sends_one_503_and_releases(stream, monkeypatch, fault):
    err = RuntimeError("private_model_path")
    if fault == "open":
        stream.cap.isOpened.return_value = False
    elif fault == "metadata":
        stream.cap.get.side_effect = err
    elif fault in ("checker", "verifier", "tracker"):
        monkeypatch.setattr(utils, f"build_{fault}_from_settings", Mock(side_effect=err))
    elif fault == "saver":
        monkeypatch.setattr(web, "build_evidence_from_settings", Mock(side_effect=OSError("private_model_path")))
    elif fault == "empty":
        stream.cap.read.side_effect = [(False, None)]
    elif fault == "first_frame":
        stream.tracker.track.side_effect = err
    elif fault == "jpeg":
        monkeypatch.setattr(cv2, "imencode", Mock(return_value=(False, None)))
    elif fault == "exception_on_release":
        stream.cap.release.side_effect = err
        stream.tracker.track.side_effect = err

    stream.run(save=fault == "saver")
    stream.cap.release.assert_called_once()
    assert not web._ACTIVE_STREAM_TOKENS
    stream.handler.send_response.assert_not_called()
    stream.handler.wfile.write.assert_not_called()
    stream.handler.send_error.assert_called_once()
    assert stream.handler.send_error.call_args.args[0] == 503
    stopped = poll()
    assert stopped["status"] == "stopped" and stopped["startup_failed"] and stopped["video_error"]
    assert "private_model_path" not in str(stopped) + str(stream.handler.send_error.call_args)
    assert poll("unrelated")["status"] == "idle"


@pytest.mark.parametrize("fault", ["model", "constructor"])
def test_failure_before_capture_is_registered_as_stopped(stream, monkeypatch, fault):
    if fault == "model":
        monkeypatch.setattr(web, "resolve_model_path", Mock(side_effect=web.ConfigError("bad model")))
    else:
        cv2.VideoCapture.side_effect = cv2.error("no capture")
    stream.run()
    assert not web._ACTIVE_STREAM_TOKENS and poll()["startup_failed"]
    stream.cap.release.assert_not_called()
    stream.handler.send_response.assert_not_called()
    assert stream.handler.send_error.call_args.args[0] == 503


@pytest.mark.parametrize("step", ["headers", "body", "flush", "error_response"])
def test_disconnected_client_never_gets_a_second_response(stream, step):
    h = stream.handler
    target = dict(headers=h.end_headers, body=h.wfile.write, flush=h.wfile.flush, error_response=h.send_error)
    target[step].side_effect = BrokenPipeError()
    if step == "error_response":
        stream.cap.isOpened.return_value = False
    stream.run()
    assert h.send_response.call_count + h.send_error.call_count == 1
    assert poll()["status"] == "stopped" and not web._ACTIVE_STREAM_TOKENS
    stream.cap.release.assert_called_once()


def test_ready_only_after_first_jpeg_and_successful_flush(stream, monkeypatch):
    order = []
    encode = cv2.imencode

    def note(stage):
        order.append((stage, poll()["status"]))

    def jpeg(*args):
        note("jpeg")
        return encode(*args)

    monkeypatch.setattr(cv2, "imencode", jpeg)
    stream.tracker.track.side_effect = lambda *a, **kw: note("track") or []
    stream.handler.send_response.side_effect = lambda code: note(code)
    stream.handler.wfile.write.side_effect = lambda data: note("write")
    stream.handler.wfile.flush.side_effect = lambda: note("flush")
    web.time.sleep.side_effect = lambda _: note("next")
    stream.run()
    assert order == [(stage, "starting") for stage in ("track", "jpeg", 200, "write", "flush")] + [
        ("next", "streaming")]
    assert poll()["status"] == "stopped"
    assert not poll()["startup_failed"] and not poll()["video_error"]
    stream.handler.send_error.assert_not_called()
    stream.cap.release.assert_called_once()


def test_second_frame_error_closes_mjpeg_without_another_http_status(stream):
    stream.cap.read.side_effect = [(True, FRAME.copy()), (True, FRAME.copy())]
    stream.tracker.track.side_effect = [[], RuntimeError("private_model_path")]
    stream.run()
    stream.handler.send_response.assert_called_once_with(200)
    stream.handler.wfile.write.assert_called_once()
    stream.handler.send_error.assert_not_called()
    stream.cap.release.assert_called_once()
    info = poll()
    assert info["status"] == "stopped" and info["video_error"] and not info["startup_failed"]
    assert "private_model_path" not in str(info)
    assert not web._ACTIVE_STREAM_TOKENS


def test_replacement_during_initialization_does_not_close_newer_session(stream, monkeypatch):
    entered, proceed = Event(), Event()

    def slow_tracker(*args, **kwargs):
        entered.set()
        proceed.wait(5)
        return stream.tracker

    monkeypatch.setattr(utils, "build_tracker_from_settings", slow_tracker)
    with ThreadPoolExecutor(max_workers=1) as pool:
        old = pool.submit(stream.run)
        try:
            assert entered.wait(5)
            assert poll()["status"] == "starting"
            replacement = web._StreamSession(VIDEO, 42, "a")
            replacement.start()
            replacement.publish(dict(replacement.info, status="streaming", current_frame=19))
        finally:
            proceed.set()
        old.result(timeout=5)
    assert poll()["current_frame"] == 19 and replacement.current()
    assert stream.handler.send_error.call_args.args[0] == 409
    stream.handler.send_response.assert_not_called()
    stream.handler.wfile.write.assert_not_called()
    stream.cap.release.assert_called_once()
    replacement.finish()
    assert not web._ACTIVE_STREAM_TOKENS


def test_replaced_during_inference_does_not_write_evidence(stream, monkeypatch):
    replacement = web._StreamSession(VIDEO, 43, "a")
    result = dict(track_id=1, temporal_status="CONFIRMED", spatial_res={"overlap_pct": 99},
                  box=(1, 1, 10, 20), is_new_alert=True)
    verifier = Mock(alert_count=1)
    verifier.process_frame.side_effect = lambda *a, **kw: replacement.start() or [result]
    monkeypatch.setattr(utils, "build_verifier_from_settings", lambda *a, **kw: verifier)
    monkeypatch.setattr(web, "build_evidence_from_settings", Mock())
    record = Mock()
    monkeypatch.setattr("evidence.recorder.EvidenceRecorder.record", record)
    stream.run(save=True)
    record.assert_not_called()
    assert replacement.current() and poll()["token"] == 43
    replacement.finish()
    stream.cap.release.assert_called_once()


@pytest.mark.parametrize("close_first", ["a", "b"])
def test_same_video_and_token_two_tabs_are_independent(stream, close_first):
    sessions = {sid: web._StreamSession(VIDEO, 42, sid) for sid in ("a", "b")}
    for sid, session in sessions.items():
        session.start()
        session.publish(dict(session.info, status="streaming", roi_crop_active=(sid == "a")))
    sessions[close_first].finish(video_error="closed")
    remaining = "b" if close_first == "a" else "a"
    assert poll(close_first)["video_error"] == "closed"
    assert poll(remaining)["status"] == "streaming"
    assert poll(None)["roi_crop_active"] == (remaining == "a")
    assert poll("other")["status"] == "idle"
    sessions[remaining].finish()
    assert not web._ACTIVE_STREAM_TOKENS
    assert poll(None)["status"] == "stopped"


def test_change_video_retires_previous_name_and_ignores_late_updates(stream):
    old = web._StreamSession(VIDEO, 42, "a")
    old.start()
    new = web._StreamSession("other.mp4", 43, "a")
    new.start()
    old.publish(dict(old.info, status="streaming"))
    assert not old.finish()
    assert poll(None)["status"] == "stopped" and poll()["status"] == "idle"
    assert new.current()
    new.finish()


def test_terminal_tab_cache_is_bounded_and_expires(stream, monkeypatch):
    monkeypatch.setattr(web, "_RECENT_LIMIT", 2)
    monkeypatch.setattr(web, "time", SimpleNamespace(monotonic=lambda: 0))
    for sid in ("a", "b", "c"):
        session = web._StreamSession(VIDEO, 42, sid)
        session.start()
        session.finish()
    assert len(web._RECENT_STREAMS) == 2 and not web._ACTIVE_STREAM_TOKENS
    assert poll("a")["status"] == "idle" and poll("c")["status"] == "stopped"
    monkeypatch.setattr(web.time, "monotonic", lambda: web._RECENT_SECONDS)
    assert poll("c")["status"] == "idle"


@pytest.mark.skipif(not shutil.which("node"), reason="Cần Node.js để chạy JavaScript trình phát")
def test_player_reports_actual_session_status_and_ignores_late_errors():
    html = web.player_html(web.load_settings(), research=True)
    script, = re.findall(r"<script[^>]*>(.*?)</script>", html, re.S)
    subprocess.run(["node", "--check"], input=script.encode(), check=True, timeout=15)
    player = script[script.index("let currentStreamVideo"):script.index("async function testCurrentVideoFromRoi")]
    harness = """
    const assert = require('node:assert/strict');
    const nodes = {};
    const byId = id => nodes[id] ??= {
        value:'2', style:{}, classList:{toggle(){}}, pause(){}, removeAttribute(){}
    };
    const document = {getElementById:byId, querySelectorAll:()=>[]};
    const window = {};
    const currentUser = null;
    const setInterval = () => 1, clearInterval = () => {};
    Date.now = () => 42;
    let info;
    const fetch = async () => ({ok:true, json:async()=>info});
    """
    checks = """
    (async () => {
        const status = () => byId('player-status-text').textContent;
        const chips = () => byId('player-live-chips').textContent;
        const img = byId('ai-live-stream-player');
        selectAndPlayVideo('a.mp4');
        const stale = img.onerror;
        const original = currentStreamToken;
        assert.equal(status(), 'Đang khởi tạo AI…');
        info = {token: original, status:'starting'};
        await pollStreamTelemetry();
        assert.equal(status(), 'Đang khởi tạo AI…');
        Object.assign(info, {status:'streaming', source_fps:24, fps_estimated:true,
                             processing_fps:3.2, inference_hz:1.6, fps:8.7});
        await pollStreamTelemetry();
        assert.equal(status(), 'Đang phát');
        assert.equal(byId('player-stat-fps').textContent, 'Nguồn ~24.0 FPS · Xử lý 3.2 FPS · AI 1.6 Hz');
        assert.match(chips(), /Chưa phát hiện/);
        const recheck = byId('player-roi-recheck');
        recheck.checked = true;
        onPlayerCropChange(recheck);
        assert.match(img.src, /roi_crop=0&roi_recheck=1/);
        info = {token:currentStreamToken, status:'streaming', roi_recheck_active:true, roi_recheck_calls:2};
        await pollStreamTelemetry();
        assert.match(byId('player-crop-status').textContent,/2 lượt/);
        cropSwitch.checked = true;
        onPlayerCropChange(cropSwitch);
        assert.equal(recheck.checked, false);
        assert.match(img.src, /roi_crop=1&roi_recheck=0/);
        recheck.checked = true;
        onPlayerCropChange(recheck);
        assert.equal(cropSwitch.checked, false);
        info = {token:currentStreamToken, status:'streaming', roi_recheck_active:false, roi_recheck_failed:true};
        await pollStreamTelemetry();
        assert.match(byId('player-crop-status').textContent,/Lỗi xác minh/);
        onPlayerSettingChange();
        assert.ok(currentStreamToken > original);
        await stale();
        await pollStreamTelemetry();
        assert.equal(status(), 'Đang khởi tạo AI…');
        info = {token:currentStreamToken, status:'stopped', startup_failed:true, video_error:'Lỗi mô hình'};
        await img.onerror();
        assert.equal(status(), 'Không mở được phiên AI');
        assert.equal(chips(), 'Lỗi mô hình');
        assert.equal(currentStreamToken, 0);
        assert.equal(streamTelemetryInterval, null);
        selectAndPlayVideo('a.mp4');
        info = {token:currentStreamToken, status:'stopped', video_error:'Đọc thiếu 4/9'};
        await pollStreamTelemetry();
        assert.equal(status(), 'Lỗi phát video');
        assert.equal(chips(), 'Đọc thiếu 4/9');
    })().catch(error => { console.error(error); process.exitCode = 1; });
    """
    subprocess.run(["node", "-"], input=(harness + player + checks).encode(), check=True, timeout=15)
