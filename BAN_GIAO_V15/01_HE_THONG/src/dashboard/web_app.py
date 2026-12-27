"""
==============================================================================
ĐỒ ÁN TỐT NGHIỆP: PHÁT HIỆN BIỂN HIỆU/BIỂN QUẢNG CÁO LẤN CHIẾM VỈA HÈ QUA CCTV
Chủ đề: Web Dashboard hỗ trợ cán bộ duyệt hồ sơ cảnh báo (Human-in-the-Loop)
Hỗ trợ Cán bộ Đội Quản lý Trật tự Đô thị duyệt/bác bỏ hồ sơ vi phạm theo quy trình
==============================================================================
"""

from html import escape
from tempfile import mkdtemp
import os
from pathlib import Path
import sys
import json
import re
import hmac
import secrets
import sqlite3
import socket
import mimetypes
import time
import urllib.parse
from http.cookies import SimpleCookie
from http.server import HTTPServer, ThreadingHTTPServer, BaseHTTPRequestHandler
import cv2
import threading
import math
import numpy as np

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Tự động kích hoạt môi trường ảo .venv nếu chạy ngoài venv
_venv_subpath = (".venv", "Scripts", "python.exe") if os.name == "nt" else (".venv", "bin", "python")
_venv_py = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", *_venv_subpath))
if os.path.exists(_venv_py) and os.path.normcase(sys.executable) != os.path.normcase(_venv_py):
    try:
        import ultralytics
    except ImportError:
        import subprocess
        result = subprocess.run([_venv_py] + sys.argv)
        sys.exit(result.returncode)

from video_catalog import load_catalog
from camera.video_file import VideoFile, VideoReadError, frame_count
from database import ViolationDatabase
from database.db import EvidenceIntegrityError, MAX_DISMISS_REASON
from dashboard.video_upload import MAX_MIB, VIDEO_DIR, UPLOAD_DIR, UploadError, receive_video
from dashboard.roi_audit import AuditPending, ROISaveAudit, reconcile_roi_audits
from roi import ROIManager
from roi.source import FileROI, resolve_roi
from roi.storage import ROIConflict, ROIError, write_roi
from utils.fps_tracker import session_rates
from utils.config_loader import (
    ConfigError, build_evidence_from_settings, load_settings, model_label, model_sha256,
    resolve_model_path, with_overrides, recheck_options,
)

PORT = 8501
# Không mở DB mặc định khi import, đặc biệt khi chạy với --db.
db = None
DB_PATH = None
_dashboard_cfg = None


def dashboard_settings():
    return _dashboard_cfg if _dashboard_cfg is not None else load_settings()


def player_html(cfg):
    """Dùng chung các giá trị đã kiểm tra cho giao diện và API MJPEG."""
    det = cfg["detector"]
    defaults = {
        "CONF": (det["conf_threshold"], (0.10, 0.15, 0.20, 0.25, 0.30), "Độ nhạy", "%"),
        "IMGSZ": (det["imgsz"], (640, 960, 1280), "Độ nét", "px"),
        "SKIP": (cfg["performance"]["frame_skip"], (0, 1, 2, 3, 5, 11), "Bỏ qua", " khung"),
    }
    crop_checked = "checked" if cfg["enhancements"]["roi_crop"]["enabled"] else ""
    html = HTML_TEMPLATE.replace("__ROI_CROP_CHECKED__", crop_checked)
    recheck = cfg["enhancements"]["roi_recheck"]["enabled"]
    html = html.replace("__ROI_RECHECK_CHECKED__", "checked" if recheck else "")
    try:
        label = model_label(cfg, resolve_model_path(cfg))
    except ConfigError:
        label = "Chưa có trọng số"
    html = html.replace("__DETECTOR_LABEL__", escape(label))
    for key, (default, choices, label, unit) in defaults.items():
        options = []
        for value in dict.fromkeys((default, *choices)):
            selected = " selected" if value == default else ""
            display = value * 100 if unit == "%" else value
            suffix = " (mặc định)" if selected else ""
            text = f"{label} {display:g}{unit}{suffix}"
            if key == "CONF" and selected:
                text = "Ngưỡng theo cấu hình"
            options.append(f'<option value="{value}"{selected}>{text}</option>')
        html = html.replace(f"__{key}_OPTIONS__", "".join(options))
    try:
        names = [escape(Path(v["video_path"]).name) for v in load_catalog()]
    except (OSError, ValueError, KeyError):
        names = []
    options = "".join(f'<option value="{name}">{name}</option>' for name in names)
    return html.replace("__EVAL_OPTIONS__", options)


def player_settings(cfg, query):
    def number(name, cast):
        return cast(query[name][0]) if name in query else None

    def switch(name):
        if name not in query:
            return None
        values = query[name]
        if values not in (["0"], ["1"]):
            raise ValueError(f"{name} phải là 0 hoặc 1")
        return values[0] == "1"

    # Trình phát luôn gửi cả tùy chọn mặc định. Khi đó giữ ngưỡng kích hoạt của YAML.
    conf = number("conf", float)
    if conf == cfg["detector"]["conf_threshold"]:
        conf = None
    return with_overrides(cfg, skip_frames=number("skip", int),
                          conf=conf, imgsz=number("imgsz", int),
                          roi_crop=switch("roi_crop"), roi_recheck=switch("roi_recheck"))


def evidence_url(path, base_dir):
    """Ánh xạ đường dẫn trong DB sang URL nội bộ cho cả thư mục tùy chọn."""
    if not path:
        return path
    if base_dir == "artifacts/evidence" and str(path).replace("\\", "/").startswith("artifacts/evidence/"):
        return path
    try:
        relative = os.path.relpath(path, base_dir).replace("\\", "/")
    except ValueError:
        return path
    if relative.split("/")[0] not in ("records", "crops", "raw"):
        return path
    return "/configured-evidence/" + urllib.parse.quote(relative)

# Quản lý phiên đăng nhập RBAC trên server (HttpOnly Cookie Session, hạn 8 giờ)
_SESSIONS = {}
_SESSION_LOCK = threading.Lock()
# Tuần tự hóa cấp phiên với khóa tài khoản, không giữ khóa đọc phiên khi truy vấn SQLite.
_ACCOUNT_LOCK = threading.Lock()
_SESSION_TTL_SEC = 8 * 3600
_REVIEW_TARGETS = {
    "pending": ("confirmed", "dismissed"),
    "confirmed": ("resolved", "dismissed"),
    "dismissed": ("pending",),
    "resolved": ("confirmed",),
}


def _create_session(user: dict) -> str:
    tok = secrets.token_urlsafe(32)
    with _SESSION_LOCK:
        now = time.time()
        # Dọn phiên hết hạn
        expired = [k for k, v in _SESSIONS.items() if now > v["expires_at"]]
        for k in expired:
            _SESSIONS.pop(k, None)
        _SESSIONS[tok] = {
            "user": dict(user),
            "created_at": now,
            "expires_at": now + _SESSION_TTL_SEC,
        }
    return tok


def _get_session_user(token: str):
    if not token:
        return None
    with _SESSION_LOCK:
        entry = _SESSIONS.get(token)
        if not entry:
            return None
        if time.time() > entry["expires_at"]:
            _SESSIONS.pop(token, None)
            return None
        return dict(entry["user"])


def _destroy_session(token: str):
    if not token:
        return
    with _SESSION_LOCK:
        entry = _SESSIONS.pop(token, None)
        if entry and time.time() < entry["expires_at"]:
            return entry["user"]


def _revoke_user_sessions(username):
    with _SESSION_LOCK:
        for token, entry in list(_SESSIONS.items()):
            if entry["user"]["username"] == username:
                del _SESSIONS[token]


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Giám sát vỉa hè · Duyệt cảnh báo</title>
    <style>
        :root {
            --bg-dark: #0b1120;
            --card-bg: #1e293b;
            --card-hover: #243248;
            --border: #334155;
            --primary: #3b82f6;
            --primary-hover: #2563eb;
            --danger: #ef4444;
            --danger-bg: rgba(239, 68, 68, 0.15);
            --warning: #f59e0b;
            --warning-bg: rgba(245, 158, 11, 0.15);
            --success: #10b981;
            --success-bg: rgba(16, 185, 129, 0.15);
            --purple: #8b5cf6;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --text-dim: #64748b;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: "Segoe UI", system-ui, sans-serif; }
        body { background-color: var(--bg-dark); color: var(--text-main); min-height: 100vh; display: flex; flex-direction: column; }
        
        /* Container */
        .container { max-width: 1440px; margin: 0 auto; padding: 1.8rem; width: 100%; flex: 1; }

        /* Banner thông tin quy trình */
        .workflow-banner {
            background: linear-gradient(135deg, rgba(30, 41, 59, 0.9) 0%, rgba(15, 23, 42, 0.95) 100%);
            border: 1px solid var(--border);
            border-left: 4px solid var(--primary);
            border-radius: 10px;
            padding: 1rem 1.4rem;
            margin-bottom: 1.8rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
        }
        .workflow-banner-text {
            font-size: 0.88rem;
            color: var(--text-muted);
            line-height: 1.4;
        }
        .workflow-banner-text strong { color: #fff; }
        .workflow-steps {
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 0.8rem;
            color: var(--text-muted);
        }
        .step-pill {
            padding: 4px 10px;
            border-radius: 6px;
            font-weight: 600;
            background: #0f172a;
            border: 1px solid var(--border);
        }
        .step-pill.active { background: rgba(59, 130, 246, 0.2); color: var(--primary); border-color: var(--primary); }

        .btn-action {
            flex: 1;
            padding: 7px 12px;
            border-radius: 6px;
            border: none;
            font-size: 0.82rem;
            font-weight: 600;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 6px;
            transition: all 0.15s;
        }
        .btn-confirm { background: #10b981; color: white; }
        .btn-confirm:hover { background: #059669; }
        .btn-dismiss { background: #475569; color: white; }
        .btn-dismiss:hover { background: #334155; }
        .btn-resolve { background: #3b82f6; color: white; }
        .btn-resolve:hover { background: #2563eb; }
        .btn-reopen { background: #64748b; color: white; }
        .btn-reopen:hover { background: #475569; }

        .btn-forensic {
            background: rgba(56, 189, 248, 0.14);
            color: #7dd3fc;
            border: 1px solid rgba(56, 189, 248, 0.35);
            border-radius: 6px;
            padding: 4px 9px;
            font-size: 0.74rem;
            font-weight: 600;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 5px;
            transition: all 0.15s;
        }
        .btn-forensic:hover { background: rgba(56, 189, 248, 0.28); color: #e0f2fe; }
        .btn-forensic.btn-raw {
            background: rgba(168, 85, 247, 0.14);
            color: #d8b4fe;
            border-color: rgba(168, 85, 247, 0.35);
        }
        .btn-forensic.btn-raw:hover { background: rgba(168, 85, 247, 0.28); color: #f3e8ff; }
        .integrity-badge {
            width: 100%;
            font-size: 0.73rem;
            padding: 4px 8px;
            border-radius: 6px;
            display: none;
            align-items: center;
            gap: 6px;
            word-break: break-all;
        }
        .integrity-badge.show { display: flex; }
        .integrity-badge.ok { background: rgba(16, 185, 129, 0.15); color: #6ee7b7; border: 1px solid rgba(16, 185, 129, 0.4); }
        .integrity-badge.fail { background: rgba(239, 68, 68, 0.18); color: #fca5a5; border: 1px solid rgba(239, 68, 68, 0.5); }
        .integrity-badge.warn { background: rgba(245, 158, 11, 0.15); color: #fcd34d; border: 1px solid rgba(245, 158, 11, 0.4); }

        .compare-modal-box {
            display: none;
            flex-direction: column;
            gap: 12px;
            max-width: 94vw;
            max-height: 92vh;
            background: #0f172a;
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 16px;
            overflow: auto;
        }
        .compare-modal-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            color: #f8fafc;
            font-size: 0.95rem;
            font-weight: 700;
            gap: 12px;
        }
        .compare-modal-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
            gap: 14px;
        }
        .compare-pane {
            display: flex;
            flex-direction: column;
            gap: 6px;
            background: #1e293b;
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 10px;
        }
        .compare-pane-title { font-size: 0.82rem; font-weight: 600; color: #cbd5e1; }
        .compare-pane img { width: 100%; height: auto; max-height: 68vh; object-fit: contain; border-radius: 6px; }
        .compare-hash-footer {
            font-family: monospace;
            font-size: 0.78rem;
            color: #94a3b8;
            background: rgba(30, 41, 59, 0.9);
            padding: 8px 10px;
            border-radius: 6px;
            word-break: break-all;
        }

        /* RBAC Auth Header & Login Modal */
        .header-user-box {
            display: flex;
            align-items: center;
            gap: 8px;
            background: rgba(15, 23, 42, 0.75);
            border: 1px solid rgba(148, 163, 184, 0.25);
            border-radius: 999px;
            padding: 5px 12px;
            font-size: 0.78rem;
            color: #e2e8f0;
        }
        .role-pill {
            font-size: 0.68rem;
            font-weight: 700;
            text-transform: uppercase;
            padding: 2px 8px;
            border-radius: 999px;
            letter-spacing: 0.4px;
        }
        .role-pill.role-admin { background: rgba(168, 85, 247, 0.22); color: #d8b4fe; border: 1px solid rgba(168, 85, 247, 0.5); }
        .role-pill.role-officer { background: rgba(56, 189, 248, 0.2); color: #7dd3fc; border: 1px solid rgba(56, 189, 248, 0.5); }
        .role-pill.role-supervisor { background: rgba(245, 158, 11, 0.22); color: #fcd34d; border: 1px solid rgba(245, 158, 11, 0.5); }
        .btn-auth-mini {
            background: rgba(239, 68, 68, 0.16);
            color: #fca5a5;
            border: 1px solid rgba(239, 68, 68, 0.35);
            border-radius: 6px;
            padding: 3px 8px;
            font-size: 0.72rem;
            font-weight: 600;
            cursor: pointer;
        }
        .btn-auth-mini:hover { background: rgba(239, 68, 68, 0.3); color: #fff; }
        .btn-auth-login {
            background: rgba(59, 130, 246, 0.22);
            color: #93c5fd;
            border-color: rgba(59, 130, 246, 0.5);
        }
        .btn-auth-login:hover { background: rgba(59, 130, 246, 0.4); color: #fff; }
        .audit-grid {
            display: grid;
            grid-template-columns: 1fr;
            gap: 18px;
        }
        .audit-card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 18px;
        }
        .user-form-row {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 10px;
            margin-bottom: 14px;
        }

        .player-viol-banner {
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: rgba(239, 68, 68, 0.14);
            border: 1px solid rgba(239, 68, 68, 0.4);
            border-radius: 8px;
            padding: 9px 14px;
            margin: 10px 14px 0;
            color: #fca5a5;
            font-size: 0.85rem;
            flex-wrap: wrap;
            gap: 8px;
            animation: pulseBanner 2s infinite;
        }
        @keyframes pulseBanner {
            0%, 100% { border-color: rgba(239, 68, 68, 0.4); }
            50% { border-color: rgba(239, 68, 68, 0.85); }
        }
        .player-viol-banner .pvb-left {
            display: flex;
            align-items: center;
            gap: 8px;
            font-weight: 600;
        }
        .btn-goto-viol-tab {
            background: #ef4444;
            color: white;
            border: none;
            padding: 6px 14px;
            border-radius: 6px;
            font-size: 0.8rem;
            font-weight: 700;
            cursor: pointer;
            display: flex;
            align-items: center;
            gap: 6px;
            transition: all 0.15s;
        }
        .btn-goto-viol-tab:hover {
            background: #dc2626;
            transform: translateY(-1px);
        }

        /* Modal Preview */
        .modal {
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background: rgba(0,0,0,0.88);
            align-items: center;
            justify-content: center;
        }
        .modal-content { max-width: 90%; max-height: 90%; border-radius: 8px; border: 2px solid var(--border); }
        .modal-close { position: absolute; top: 20px; right: 30px; color: white; font-size: 2rem; cursor: pointer; }

        .dialog-input, .dialog-select {
            width: 100%;
            background: #0f172a;
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 9px 12px;
            color: #fff;
            font-size: 0.9rem;
            outline: none;
        }
        .dialog-input:focus, .dialog-select:focus { border-color: var(--primary); }
        /* ROI Studio Layout */
        .roi-header-stats {
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .badge-pill-stat {
            background: #0f172a;
            border: 1px solid var(--border);
            padding: 5px 12px;
            border-radius: 20px;
            font-size: 0.82rem;
            font-weight: 600;
            color: var(--text-muted);
            display: flex;
            align-items: center;
            gap: 6px;
        }
        .roi-studio-grid {
            display: grid;
            grid-template-columns: 360px 1fr;
            gap: 1.5rem;
            margin-bottom: 2rem;
            align-items: start;
        }
        @media (max-width: 1024px) {
            .roi-studio-grid { grid-template-columns: 1fr; }
        }
        .roi-sidebar {
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1.2rem;
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }
        .roi-sidebar-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-weight: 700;
            font-size: 0.95rem;
            color: #fff;
        }
        .sidebar-title {
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .sidebar-title i { color: var(--primary); }
        .btn-sidebar-refresh {
            background: #0f172a;
            border: 1px solid var(--border);
            color: var(--text-muted);
            border-radius: 6px;
            width: 30px;
            height: 30px;
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            transition: all 0.2s;
        }
        .btn-sidebar-refresh:hover { color: #fff; border-color: var(--primary); }
        .roi-search-box {
            position: relative;
            display: flex;
            align-items: center;
        }
        .roi-search-box i {
            position: absolute;
            left: 12px;
            color: var(--text-dim);
            font-size: 0.85rem;
        }
        .roi-search-box input {
            width: 100%;
            background: #0f172a;
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 8px 12px 8px 34px;
            color: #fff;
            font-size: 0.85rem;
            outline: none;
            transition: border-color 0.2s;
        }
        .roi-search-box input:focus { border-color: var(--primary); }
        .roi-video-list {
            display: flex;
            flex-direction: column;
            gap: 8px;
            max-height: calc(100vh - 360px);
            overflow-y: auto;
            padding-right: 4px;
        }
        .roi-video-list::-webkit-scrollbar { width: 5px; }
        .roi-video-list::-webkit-scrollbar-thumb { background: #334155; border-radius: 4px; }
        .roi-video-card {
            background: #0f172a;
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 12px 14px;
            cursor: pointer;
            transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
            display: flex;
            flex-direction: column;
            gap: 6px;
        }
        .roi-video-card:hover {
            border-color: var(--primary);
            background: #152238;
            transform: translateX(3px);
        }
        .roi-video-card.active {
            border-color: var(--primary);
            background: rgba(59, 130, 246, 0.12);
            box-shadow: 0 0 0 1px var(--primary);
        }
        .roi-video-card-top {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 8px;
        }
        .roi-video-filename {
            font-weight: 600;
            font-size: 0.88rem;
            color: #fff;
            word-break: break-all;
            display: flex;
            align-items: center;
            gap: 6px;
        }
        .roi-video-filename i { color: #60a5fa; }
        .badge-roi-status {
            font-size: 0.72rem;
            font-weight: 600;
            padding: 3px 8px;
            border-radius: 12px;
            white-space: nowrap;
            display: inline-flex;
            align-items: center;
            gap: 5px;
        }
        .badge-roi-status.configured {
            background: var(--success-bg);
            color: var(--success);
            border: 1px solid rgba(16, 185, 129, 0.3);
        }
        .badge-roi-status.missing {
            background: var(--warning-bg);
            color: var(--warning);
            border: 1px solid rgba(245, 158, 11, 0.3);
        }
        .roi-video-meta {
            display: flex;
            align-items: center;
            gap: 10px;
            font-size: 0.76rem;
            color: var(--text-muted);
        }
        .roi-video-meta span { display: flex; align-items: center; gap: 4px; }

        /* Workspace / Canvas Area */
        .roi-workspace {
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1.2rem;
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }
        .roi-toolbar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
            background: #0f172a;
            padding: 10px 14px;
            border-radius: 10px;
            border: 1px solid var(--border);
        }
        .roi-toolbar-left {
            display: flex;
            align-items: center;
            gap: 10px;
            flex-wrap: wrap;
        }
        .active-video-badge {
            font-size: 0.9rem;
            font-weight: 700;
            color: #fff;
            display: flex;
            align-items: center;
            gap: 7px;
        }
        .active-video-badge i { color: var(--primary); }
        .roi-meta-badge {
            background: #1e293b;
            color: var(--text-muted);
            border: 1px solid var(--border);
            padding: 3px 9px;
            border-radius: 6px;
            font-size: 0.76rem;
            font-family: monospace;
        }
        .roi-cursor-coord {
            color: #38bdf8;
            font-family: monospace;
            font-size: 0.8rem;
            background: rgba(56, 189, 248, 0.1);
            padding: 3px 9px;
            border-radius: 6px;
            border: 1px solid rgba(56, 189, 248, 0.25);
        }
        .roi-toolbar-actions {
            display: flex;
            align-items: center;
            gap: 8px;
            flex-wrap: wrap;
        }
        .roi-btn {
            border: none;
            padding: 7px 14px;
            border-radius: 7px;
            font-weight: 600;
            font-size: 0.82rem;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 6px;
            transition: all 0.2s;
        }
        .roi-btn-primary {
            background: rgba(59, 130, 246, 0.2);
            color: #60a5fa;
            border: 1px solid var(--primary);
        }
        .roi-btn-primary:hover {
            background: var(--primary);
            color: #fff;
        }
        .roi-btn-secondary {
            background: #334155;
            color: #e2e8f0;
        }
        .roi-btn-secondary:hover { background: #475569; color: #fff; }
        .roi-btn-danger {
            background: rgba(239, 68, 68, 0.2);
            color: #f87171;
            border: 1px solid rgba(239, 68, 68, 0.4);
        }
        .roi-btn-danger:hover { background: var(--danger); color: #fff; }
        .roi-btn-success {
            background: var(--success);
            color: #fff;
            box-shadow: 0 2px 10px rgba(16, 185, 129, 0.35);
        }
        .roi-btn-success:hover {
            background: #059669;
            transform: translateY(-1px);
        }

        .roi-canvas-container {
            background: #020617;
            border: 1px solid var(--border);
            border-radius: 10px;
            position: relative;
            min-height: min(240px, 45vw);
            display: flex;
            align-items: center;
            justify-content: center;
            overflow: hidden;
            box-shadow: inset 0 0 20px rgba(0,0,0,0.6);
        }
        #roiCanvas {
            max-width: 100%;
            max-height: max(240px, 100vh - 340px);
            width: auto;
            height: auto;
            object-fit: contain;
            cursor: crosshair;
            display: none;
            box-shadow: 0 4px 20px rgba(0,0,0,0.6);
        }
        .roi-canvas-placeholder {
            text-align: center;
            color: var(--text-dim);
            padding: 3rem;
        }
        .roi-canvas-placeholder i {
            font-size: 3.5rem;
            margin-bottom: 1rem;
            color: #334155;
        }
        .roi-canvas-placeholder h3 {
            color: var(--text-muted);
            margin-bottom: 6px;
            font-size: 1.1rem;
        }
        .roi-canvas-placeholder p {
            font-size: 0.85rem;
            max-width: 400px;
            margin: 0 auto;
        }
        .roi-canvas-loader {
            position: absolute;
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 12px;
            color: #fff;
            font-size: 0.9rem;
            font-weight: 500;
            background: rgba(11, 17, 32, 0.85);
            padding: 24px 32px;
            border-radius: 12px;
            border: 1px solid var(--border);
            z-index: 10;
        }
        .roi-canvas-loader i {
            font-size: 2rem;
            color: var(--primary);
        }

        .roi-hud-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
            background: #0f172a;
            padding: 10px 14px;
            border-radius: 10px;
            border: 1px solid var(--border);
        }
        .roi-hud-tips {
            display: flex;
            align-items: center;
            gap: 14px;
            flex-wrap: wrap;
            font-size: 0.78rem;
            color: var(--text-muted);
        }
        .hud-tip { display: flex; align-items: center; gap: 5px; }
        .hud-tip kbd {
            background: #1e293b;
            border: 1px solid var(--border);
            color: #fff;
            padding: 1px 6px;
            border-radius: 4px;
            font-size: 0.72rem;
            font-weight: 700;
        }
        .roi-regions-summary {
            display: flex;
            align-items: center;
            gap: 8px;
            flex-wrap: wrap;
        }
        .region-badge-pill {
            background: #1e293b;
            border: 1px solid var(--border);
            padding: 4px 10px;
            border-radius: 6px;
            font-size: 0.76rem;
            display: flex;
            align-items: center;
            gap: 8px;
            color: #fff;
        }
        .region-badge-pill .color-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            display: inline-block;
        }
        .region-delete-btn {
            background: none;
            border: none;
            color: var(--text-dim);
            cursor: pointer;
            padding: 0;
            font-size: 0.8rem;
            transition: color 0.2s;
        }
        .region-delete-btn:hover { color: var(--danger); }

        /* Toast notification */
        .roi-toast {
            position: fixed;
            pointer-events: none;
            bottom: 24px;
            right: 24px;
            background: #10b981;
            color: #fff;
            padding: 12px 20px;
            border-radius: 8px;
            font-weight: 600;
            font-size: 0.9rem;
            box-shadow: 0 10px 25px rgba(0,0,0,0.5);
            display: none;
            align-items: center;
            gap: 10px;
            z-index: 1000;
            animation: slideInToast 0.3s ease;
        }
        @keyframes slideInToast {
            from { transform: translateY(100%); opacity: 0; }
            to { transform: translateY(0); opacity: 1; }
        }

        /* ====================================================================
           LIVE AI VIDEO PLAYER & TESTING STUDIO (PHÁT & KIỂM THỬ VIDEO TRỰC TIẾP)
           ==================================================================== */
        .player-studio-grid {
            display: grid;
            grid-template-columns: 340px 1fr;
            gap: 1.5rem;
            margin-bottom: 2rem;
            align-items: start;
        }
        @media (max-width: 1024px) {
            .player-studio-grid { grid-template-columns: 1fr; }
        }

        /* Sidebar Playlist */
        .player-sidebar {
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1.2rem;
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }
        .player-sidebar-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-weight: 700;
            font-size: 0.95rem;
            color: #fff;
        }
        .player-video-list {
            display: flex;
            flex-direction: column;
            gap: 10px;
            max-height: 620px;
            overflow-y: auto;
            padding-right: 4px;
        }
        .player-video-card {
            background: #0f172a;
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 10px;
            display: flex;
            gap: 12px;
            align-items: center;
            cursor: pointer;
            transition: all 0.2s ease;
            position: relative;
        }
        .player-video-card:hover {
            border-color: #475569;
            transform: translateX(4px);
            background: #1e293b;
        }
        .player-video-card.active {
            border-color: var(--primary);
            background: rgba(59, 130, 246, 0.14);
            box-shadow: 0 4px 14px rgba(59, 130, 246, 0.25);
        }
        .pvc-thumb-box {
            position: relative;
            width: 84px;
            height: 54px;
            border-radius: 6px;
            overflow: hidden;
            background: #000;
            flex-shrink: 0;
            border: 1px solid rgba(255, 255, 255, 0.1);
        }
        .pvc-thumb-img {
            width: 100%;
            height: 100%;
            object-fit: cover;
            display: block;
        }
        .pvc-play-overlay {
            position: absolute;
            inset: 0;
            background: rgba(0, 0, 0, 0.35);
            display: flex;
            align-items: center;
            justify-content: center;
            color: #fff;
            font-size: 0.9rem;
            opacity: 0.7;
            transition: opacity 0.2s;
        }
        .player-video-card:hover .pvc-play-overlay { opacity: 1; color: var(--primary); }
        .player-video-card.active .pvc-play-overlay {
            background: rgba(59, 130, 246, 0.45);
            opacity: 1;
            color: #fff;
        }
        .pvc-info {
            flex: 1;
            min-width: 0;
            display: flex;
            flex-direction: column;
            gap: 4px;
        }
        .pvc-title {
            font-size: 0.88rem;
            font-weight: 700;
            color: #fff;
            overflow-wrap: anywhere;
        }
        .pvc-meta-row {
            display: flex;
            align-items: center;
            gap: 6px;
            flex-wrap: wrap;
        }
        .pvc-badge-roi {
            font-size: 0.68rem;
            padding: 2px 6px;
            border-radius: 4px;
            font-weight: 600;
        }
        .pvc-badge-roi.has-roi { background: rgba(16, 185, 129, 0.2); color: #34d399; }
        .pvc-badge-roi.no-roi { background: rgba(148, 163, 184, 0.15); color: #94a3b8; }
        .pvc-playing-tag {
            font-size: 0.72rem;
            color: #38bdf8;
            font-weight: 700;
            display: none;
            align-items: center;
            gap: 4px;
        }
        .player-video-card.active .pvc-playing-tag { display: flex; }

        /* Cinema Player Workspace */
        .player-cinema-box {
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 14px;
            overflow: hidden;
            display: flex;
            flex-direction: column;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
        }
        .player-screen-frame {
            position: relative;
            background: #020617;
            width: 100%;
            height: 520px;
            display: flex;
            align-items: center;
            justify-content: center;
            overflow: hidden;
        }
        @media (max-width: 768px) {
            .player-screen-frame { height: 320px; }
        }
        #ai-live-stream-player {
            width: 100%;
            height: 100%;
            object-fit: contain;
            display: block;
            background: #000;
        }
        #raw-video-player {
            width: 100%;
            height: 100%;
            object-fit: contain;
            display: none;
            background: #000;
        }
        .player-screen-placeholder {
            position: absolute;
            inset: 0;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            color: var(--text-dim);
            gap: 12px;
            background: #070b14;
            z-index: 2;
        }
        .player-screen-placeholder i { font-size: 4rem; color: #334155; }
        .player-screen-placeholder h3 { color: #94a3b8; font-size: 1.15rem; font-weight: 700; }
        .player-screen-placeholder p { font-size: 0.85rem; max-width: 440px; text-align: center; color: var(--text-muted); }

        /* HUD Overlay on Screen */
        .player-hud-top {
            flex-wrap: wrap;
            gap: 6px;
            position: absolute;
            top: 14px;
            left: 14px;
            right: 14px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            z-index: 10;
            pointer-events: none;
        }
        #player-hud-title {
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }
        .player-hud-title-badge {
            max-width: 100%;
            background: rgba(15, 23, 42, 0.88);
            backdrop-filter: blur(8px);
            border: 1px solid rgba(255, 255, 255, 0.12);
            padding: 6px 14px;
            border-radius: 8px;
            font-size: 0.85rem;
            font-weight: 700;
            color: #fff;
            display: flex;
            align-items: center;
            gap: 8px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.5);
        }
        .hud-live-tag {
            background: #ef4444;
            color: #fff;
            font-size: 0.65rem;
            font-weight: 800;
            padding: 2px 7px;
            border-radius: 4px;
            letter-spacing: 0.6px;
            display: inline-flex;
            align-items: center;
            gap: 4px;
            animation: pulseLive 1.5s infinite;
        }
        @keyframes pulseLive {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        .player-hud-stats-group {
            flex-wrap: wrap;
            display: flex;
            gap: 8px;
        }
        .hud-stat-chip {
            background: rgba(15, 23, 42, 0.88);
            backdrop-filter: blur(8px);
            border: 1px solid rgba(255, 255, 255, 0.12);
            padding: 6px 12px;
            border-radius: 8px;
            font-size: 0.8rem;
            font-weight: 700;
            color: #38bdf8;
            font-family: 'Consolas', monospace;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.5);
            display: flex;
            align-items: center;
            gap: 6px;
        }

        /* Player Control Toolbar */
        .player-controls-bar {
            background: #0f172a;
            border-top: 1px solid var(--border);
            padding: 12px 18px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 12px;
        }
        .player-btn-group {
            display: flex;
            align-items: center;
            gap: 8px;
            flex-wrap: wrap;
        }
        .btn-pctrl {
            background: #1e293b;
            color: #f8fafc;
            border: 1px solid var(--border);
            padding: 8px 14px;
            border-radius: 8px;
            font-size: 0.84rem;
            font-weight: 600;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 7px;
            transition: all 0.18s;
        }
        .btn-pctrl:hover { background: #334155; color: #fff; border-color: #64748b; }
        .btn-pctrl-primary {
            background: linear-gradient(135deg, #3b82f6, #2563eb);
            border-color: #2563eb;
            color: #fff;
            box-shadow: 0 2px 8px rgba(37, 99, 235, 0.35);
        }
        .btn-pctrl-primary:hover {
            background: linear-gradient(135deg, #60a5fa, #3b82f6);
        }
        .player-options-group {
            display: flex;
            align-items: center;
            gap: 12px;
            flex-wrap: wrap;
        }
        .player-mode-switch {
            display: flex;
            background: #020617;
            padding: 3px;
            border-radius: 8px;
            border: 1px solid var(--border);
        }
        .mode-btn {
            background: transparent;
            color: var(--text-muted);
            border: none;
            padding: 5px 12px;
            border-radius: 6px;
            font-size: 0.78rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s;
            display: flex;
            align-items: center;
            gap: 6px;
        }
        .mode-btn.active {
            background: var(--purple);
            color: #fff;
        }

        /* Live Detection Feed Bar */
        .player-live-feed {
            background: #090e1a;
            border-top: 1px solid rgba(255, 255, 255, 0.06);
            padding: 12px 18px;
        }
        .player-live-feed-header {
            font-size: 0.8rem;
            font-weight: 700;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 8px;
            display: flex;
            align-items: center;
            gap: 6px;
        }
        .player-live-feed-chips {
            display: flex;
            gap: 8px;
            overflow-x: auto;
            padding-bottom: 4px;
        }
        .live-obj-chip {
            background: #0f172a;
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 6px 12px;
            font-size: 0.8rem;
            display: flex;
            align-items: center;
            gap: 8px;
            flex-shrink: 0;
            font-weight: 600;
        }
        .live-obj-chip.chip-confirmed {
            border-color: rgba(239, 68, 68, 0.5);
            background: rgba(239, 68, 68, 0.12);
            color: #fca5a5;
        }
        .live-obj-chip.chip-suspected {
            border-color: rgba(245, 158, 11, 0.5);
            background: rgba(245, 158, 11, 0.12);
            color: #fde68a;
        }
        .live-obj-chip.chip-normal {
            border-color: rgba(16, 185, 129, 0.5);
            background: rgba(16, 185, 129, 0.12);
            color: #a7f3d0;
        }

        /* ====================================================================
           EVALUATION STUDIO (KIỂM THỬ & ĐÁNH GIÁ VIDEO)
           ==================================================================== */
        .eval-dashboard-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-bottom: 24px;
        }
        @media (max-width: 900px) {
            .eval-dashboard-grid {
                grid-template-columns: 1fr;
            }
        }
        .eval-control-card, .eval-telemetry-card {
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.25);
            display: flex;
            flex-direction: column;
        }
        .eval-card-header {
            font-size: 0.95rem;
            font-weight: 700;
            color: var(--text-main);
            display: flex;
            align-items: center;
            gap: 10px;
            border-bottom: 1px solid rgba(255, 255, 255, 0.08);
            padding-bottom: 12px;
            margin-bottom: 16px;
        }
        .eval-card-header i {
            color: var(--purple);
        }
        .eval-card-body {
            display: flex;
            flex-direction: column;
            gap: 14px;
            flex: 1;
        }
        .eval-label {
            font-size: 0.85rem;
            font-weight: 600;
            color: var(--text-muted);
            margin-bottom: 6px;
            display: block;
        }
        .eval-select {
            width: 100%;
            background: #0f172a;
            border: 1px solid var(--border);
            color: var(--text-main);
            padding: 10px 14px;
            border-radius: 8px;
            font-size: 0.88rem;
            outline: none;
            transition: border-color 0.2s;
        }
        .eval-select:focus {
            border-color: var(--primary);
        }
        .eval-action-buttons {
            display: flex;
            gap: 10px;
            margin-top: auto;
            padding-top: 8px;
            flex-wrap: wrap;
        }
        .btn-eval-primary {
            background: linear-gradient(135deg, #3b82f6, #2563eb);
            color: #ffffff;
            border: none;
            border-radius: 8px;
            padding: 10px 18px;
            font-weight: 600;
            font-size: 0.88rem;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 8px;
            transition: all 0.2s;
            box-shadow: 0 4px 12px rgba(37, 99, 235, 0.35);
        }
        .btn-eval-primary:hover:not(:disabled) {
            transform: translateY(-1px);
            box-shadow: 0 6px 16px rgba(37, 99, 235, 0.5);
            background: linear-gradient(135deg, #60a5fa, #3b82f6);
        }
        .btn-eval-primary:disabled {
            opacity: 0.6;
            cursor: not-allowed;
            transform: none;
        }
        .btn-eval-secondary {
            background: #334155;
            color: #f8fafc;
            border: 1px solid #475569;
            border-radius: 8px;
            padding: 10px 16px;
            font-weight: 600;
            font-size: 0.88rem;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 8px;
            transition: all 0.2s;
        }
        .btn-eval-secondary:hover {
            background: #475569;
        }
        .btn-eval-danger {
            background: linear-gradient(135deg, #ef4444, #dc2626);
            color: #ffffff;
            border: none;
            border-radius: 8px;
            padding: 10px 16px;
            font-weight: 600;
            font-size: 0.88rem;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 8px;
            transition: all 0.2s;
        }
        .eval-progress-meta {
            display: flex;
            justify-content: space-between;
            font-size: 0.85rem;
            color: var(--text-muted);
            font-weight: 500;
        }
        .eval-progress-bar-bg {
            background: #0f172a;
            border-radius: 999px;
            height: 12px;
            overflow: hidden;
            border: 1px solid #334155;
            position: relative;
        }
        .eval-progress-bar-fill {
            height: 100%;
            background: linear-gradient(90deg, #3b82f6, #8b5cf6, #10b981);
            width: 0%;
            border-radius: 999px;
            transition: width 0.25s ease-out;
            box-shadow: 0 0 12px rgba(59, 130, 246, 0.6);
        }
        .eval-telemetry-stats {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 10px;
            margin-top: 6px;
        }
        .telemetry-box {
            background: #0f172a;
            border: 1px solid #334155;
            border-radius: 8px;
            padding: 10px 8px;
            text-align: center;
        }
        .telemetry-val {
            font-size: 1.15rem;
            font-weight: 700;
            color: #38bdf8;
            font-family: 'Consolas', monospace;
        }
        .telemetry-lbl {
            font-size: 0.72rem;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 0.3px;
            margin-top: 2px;
        }
        .eval-console-wrapper {
            background: #070b14;
            border: 1px solid #1e293b;
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 6px 20px rgba(0, 0, 0, 0.4);
            margin-bottom: 24px;
        }
        .eval-console-header {
            background: #0f172a;
            padding: 10px 16px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid #1e293b;
        }
        .console-title {
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 0.85rem;
            font-weight: 600;
            color: #94a3b8;
            font-family: 'Consolas', monospace;
        }
        .live-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #10b981;
            display: inline-block;
            box-shadow: 0 0 8px #10b981;
        }
        .console-actions {
            display: flex;
            align-items: center;
            gap: 14px;
        }
        .console-autoscroll-toggle {
            font-size: 0.78rem;
            color: var(--text-muted);
            cursor: pointer;
            display: flex;
            align-items: center;
            gap: 6px;
            user-select: none;
        }
        .btn-console-clear {
            background: transparent;
            border: 1px solid #334155;
            color: var(--text-muted);
            padding: 4px 10px;
            border-radius: 6px;
            font-size: 0.75rem;
            cursor: pointer;
            transition: all 0.2s;
        }
        .btn-console-clear:hover {
            color: var(--text-main);
            border-color: #64748b;
        }
        .eval-console-screen {
            padding: 14px 16px;
            font-family: 'Consolas', 'Courier New', monospace;
            font-size: 0.82rem;
            line-height: 1.55;
            color: #38bdf8;
            max-height: 260px;
            min-height: 150px;
            overflow-y: auto;
            white-space: pre-wrap;
            word-break: break-all;
            margin: 0;
            background: #070b14;
        }
        .results-section-title {
            font-size: 1.15rem;
            font-weight: 700;
            color: var(--text-main);
            display: flex;
            align-items: center;
            gap: 10px;
            margin-bottom: 16px;
        }
        .results-section-title i {
            color: var(--primary);
        }
        .results-timestamp {
            font-size: 0.8rem;
            color: var(--text-muted);
            font-weight: 400;
            margin-left: auto;
        }
        .eval-crop-thumb {
            width: 60px;
            height: 60px;
            object-fit: cover;
            border-radius: 6px;
            border: 1px solid var(--border);
            cursor: pointer;
            transition: transform 0.2s, border-color 0.2s;
            background: #000;
        }
        .eval-crop-thumb:hover {
            transform: scale(1.08);
            border-color: var(--primary);
        }
        .eval-tag-tp {
            background: rgba(16, 185, 129, 0.2);
            color: #34d399;
            border: 1px solid rgba(16, 185, 129, 0.4);
            padding: 3px 8px;
            border-radius: 4px;
            font-size: 0.75rem;
            font-weight: 700;
            display: inline-block;
        }
        .eval-tag-fp {
            background: rgba(239, 68, 68, 0.2);
            color: #f87171;
            border: 1px solid rgba(239, 68, 68, 0.4);
            padding: 3px 8px;
            border-radius: 4px;
            font-size: 0.75rem;
            font-weight: 700;
            display: inline-block;
        }
        .eval-tag-fn {
            background: rgba(245, 158, 11, 0.2);
            color: #fbbf24;
            border: 1px solid rgba(245, 158, 11, 0.4);
            padding: 3px 8px;
            border-radius: 4px;
            font-size: 0.75rem;
            font-weight: 700;
            display: inline-block;
        }
        .eval-tag-tn {
            background: rgba(59, 130, 246, 0.2);
            color: #60a5fa;
            border: 1px solid rgba(59, 130, 246, 0.4);
            padding: 3px 8px;
            border-radius: 4px;
            font-size: 0.75rem;
            font-weight: 700;
            display: inline-block;
        }

        /* Footer */
        footer {
            border-top: 1px solid var(--border);
            padding: 1.2rem;
            text-align: center;
            font-size: 0.82rem;
            color: var(--text-muted);
            background: #111827;
        }
        __DASHBOARD_STYLE__
    </style>
</head>
<body>
    <header class="topbar">
        <div class="topbar-inner">
            <div class="wordmark"><span class="brand-mark"><i class="fa-solid fa-video"></i></span>Giám sát vỉa hè</div>
            <nav class="main-tabs" aria-label="Phân hệ">
                <button id="btn-tab-violations" class="nav-tab-btn active" onclick="switchMainTab('violations')"><i class="fa-solid fa-clipboard-list"></i>Hồ sơ</button>
                <button id="btn-tab-roi" class="nav-tab-btn" onclick="switchMainTab('roi')"><i class="fa-solid fa-draw-polygon"></i>Vùng ROI</button>
                <button id="btn-tab-eval" class="nav-tab-btn" onclick="switchMainTab('eval')"><i class="fa-solid fa-play-circle"></i>Video AI</button>
                <button id="btn-tab-audit" class="nav-tab-btn" style="display:none" onclick="switchMainTab('audit')"><i class="fa-solid fa-user-shield"></i>Kiểm toán</button>
            </nav>
            <div class="header-user-box" id="header-user-box"></div>
        </div>
    </header>
    <div class="container">
        <main id="tab-view-violations">
            <div class="review-heading">
                <div>
                    <h1>Duyệt cảnh báo</h1>
                    <p>Đối chiếu ảnh gốc và vùng vỉa hè trước khi xác nhận hoặc bác bỏ hồ sơ do AI đề xuất.</p>
                </div>
                <div class="review-refresh">
                    <span id="last-update"></span>
                    <button class="control" id="refresh-cases" onclick="loadData()" title="Làm mới hồ sơ" aria-label="Làm mới hồ sơ"><i class="fa-solid fa-rotate"></i><span>Làm mới</span></button>
                </div>
            </div>
            <div id="case-statuses" role="group" aria-label="Lọc trạng thái theo ngày đã chọn"></div>
            <div class="review-tools">
                <label class="control search-control">
                    <i class="fa-solid fa-magnifying-glass"></i>
                    <input type="search" id="case-search" placeholder="Tìm mã hồ sơ, camera hoặc track" aria-label="Tìm trong danh sách đã tải theo mã hồ sơ, camera hoặc track">
                </label>
                <label class="control date-control">
                    <i class="fa-solid fa-calendar"></i>
                    <select id="case-date" aria-label="Ngày ghi nhận" onchange="loadData()"><option value="all">Tất cả các ngày</option></select>
                </label>
                <button class="link-button" id="clear-search" hidden onclick="resetReview()">Xóa bộ lọc</button>
                <span id="case-count" role="status"></span>
            </div>
            <div id="violations-grid" aria-label="Danh sách hồ sơ"></div>
            <button id="more-cases" class="control" hidden>Xem thêm hồ sơ <i class="fa-solid fa-arrow-down"></i></button>
        </main>

        <!-- TAB 2: STUDIO CẤU HÌNH VỈA HÈ (MULTI-ROI) CHO TẤT CẢ VIDEO -->
        <div id="tab-view-roi" style="display: none;">
            <!-- Banner hướng dẫn Studio -->
            <div class="workflow-banner" style="border-left-color: #10b981;">
                <div class="workflow-banner-text">
                    <i class="fa-solid fa-compass-drafting" style="color: var(--success); margin-right: 6px;"></i>
                    <strong>Vùng vỉa hè (ROI).</strong> Chọn video rồi vẽ vùng. Chỉ quản trị viên được lưu. Bản chỉnh sửa dùng cho lần phát AI tiếp theo và giữ nguyên vùng đối chứng.
                </div>
                <div class="roi-header-stats">
                    <span class="badge-pill-stat"><i class="fa-solid fa-video"></i> <span id="roi-video-count-badge">0</span> Video</span>
                    <span class="badge-pill-stat" style="background: rgba(16, 185, 129, 0.15); color: var(--success); border-color: rgba(16, 185, 129, 0.3);">
                        <i class="fa-solid fa-check"></i> <span id="roi-configured-count-badge">0</span> Đã có ROI
                    </span>
                </div>
            </div>

            <!-- Layout 2 cột: Danh sách Video & Canvas Workspace -->
            <div class="roi-studio-grid">
                <!-- Sidebar: Danh sách video -->
                <div class="roi-sidebar">
                    <div class="roi-sidebar-header">
                        <div class="sidebar-title">
                            <i class="fa-solid fa-film"></i>
                            <span>Thư viện video</span>
                        </div>
                        <button class="btn-sidebar-refresh" onclick="loadRoiVideos()" title="Quét lại thư mục">
                            <i class="fa-solid fa-rotate-right"></i>
                        </button>
                    </div>

                    __UPLOAD_CONTROLS__
                    <div class="roi-search-box">
                        <i class="fa-solid fa-magnifying-glass"></i>
                        <input type="text" id="roi-video-search" placeholder="Tìm kiếm video..." oninput="filterRoiVideoList()">
                    </div>

                    <div class="roi-video-list" id="roi-video-list">
                        <!-- Render qua JS -->
                    </div>
                </div>

                <!-- Workspace: Canvas & Công cụ vẽ -->
                <div class="roi-workspace">
                    <!-- Toolbar điều khiển -->
                    <div class="roi-toolbar">
                        <div class="roi-toolbar-left">
                            <div class="active-video-badge" id="roi-current-video-title">
                                <i class="fa-solid fa-video"></i> Chưa chọn video
                            </div>
                            <div class="roi-meta-badge" id="roi-current-meta">
                                1280 &times; 720 px
                            </div>
                            <div class="roi-cursor-coord" id="roi-cursor-coord">
                                X: 0 | Y: 0
                            </div>
                        </div>

                        <div class="roi-toolbar-actions">
                            <button class="roi-btn roi-btn-primary" onclick="finishCurrentPolygon()" title="Chốt vùng hiện tại và bắt đầu vẽ vùng tiếp theo (Phím N)">
                                <i class="fa-solid fa-plus"></i> Chốt Vùng (+ Vùng Mới)
                            </button>
                            <button class="roi-btn roi-btn-secondary" onclick="undoVertex()" title="Xóa đỉnh vừa chấm gần nhất (Chuột phải / Phím Backspace)">
                                <i class="fa-solid fa-rotate-left"></i> Hoàn Tác (Undo)
                            </button>
                            <button class="roi-btn roi-btn-secondary" onclick="clearCurrentPolygon()" title="Xóa vùng đang vẽ dở (Phím C)">
                                <i class="fa-solid fa-eraser"></i> Xóa Đang Vẽ
                            </button>
                            <button class="roi-btn roi-btn-danger" onclick="clearAllPolygons()" title="Xóa tất cả các vùng">
                                <i class="fa-solid fa-trash-can"></i> Xóa Hết
                            </button>
                            <button class="roi-btn roi-btn-success" id="save-roi" hidden onclick="saveRoiConfigToServer()" title="Lưu cấu hình ra file JSON (Phím S)">
                                <i class="fa-solid fa-floppy-disk"></i> Lưu Cấu Hình ROI
                            </button>
                            <button class="roi-btn" style="background: rgba(139, 92, 246, 0.22); border: 1px solid rgba(139, 92, 246, 0.5); color: #c4b5fd;" onclick="testCurrentVideoFromRoi()" title="Phát với ROI đã lưu. AI có thể tạo hồ sơ chờ duyệt.">
                                <i class="fa-solid fa-play"></i> Thử ROI với AI
                            </button>
                        </div>
                    </div>

                    <div id="roi-audit-note" role="status" hidden style="color:#fbbf24;padding:8px 14px">
                        Nhật ký ROI đang chờ đối soát. Chọn lại video để kiểm tra trước khi lưu tiếp.
                    </div>
                    <!-- Khung Canvas -->
                    <div class="roi-canvas-container" id="roi-canvas-container">
                        <canvas id="roiCanvas"></canvas>
                        <div class="roi-canvas-placeholder" id="roi-canvas-placeholder">
                            <i class="fa-solid fa-photo-film"></i>
                            <h3>Chưa chọn video để vẽ ROI</h3>
                            <p>Nhấp vào bất kỳ video nào trong danh sách bên trái để tải khung hình và cấu hình tọa độ vỉa hè.</p>
                        </div>
                        <div class="roi-canvas-loader" id="roi-canvas-loader" style="display: none;">
                            <i class="fa-solid fa-circle-notch fa-spin"></i>
                            <span>Đang trích xuất khung hình video...</span>
                        </div>
                    </div>

                    <!-- HUD hướng dẫn & Tóm tắt vùng đã vẽ -->
                    <div class="roi-hud-bar">
                        <div class="roi-hud-tips">
                            <span class="hud-tip"><i class="fa-solid fa-mouse"></i> <strong>Chuột trái:</strong> Chấm đỉnh</span>
                            <span class="hud-tip"><i class="fa-solid fa-mouse-pointer"></i> <strong>Chuột phải:</strong> Undo đỉnh</span>
                            <span class="hud-tip"><kbd>N</kbd> Chốt vùng mới</span>
                            <span class="hud-tip"><kbd>S</kbd> Lưu JSON</span>
                            <span class="hud-tip"><kbd>C</kbd> Xóa điểm dở</span>
                        </div>
                        <div class="roi-regions-summary" id="roi-regions-summary">
                            <!-- Các badge vùng vỉa hè được render qua JS -->
                        </div>
                    </div>
                </div>
            </div>
        </div> <!-- /#tab-view-roi -->

        <!-- TAB 3: PHÁT & KIỂM THỬ VIDEO AI TRỰC TIẾP (LIVE AI VIDEO PLAYER) -->
        <div id="tab-view-eval" style="display: none;">
            <!-- Workflow Banner -->
            <div class="workflow-banner" style="border-left-color: #8b5cf6;">
                <div class="workflow-banner-text">
                    <i class="fa-solid fa-play-circle" style="color: var(--purple); margin-right: 6px;"></i>
                    <strong>Phát lại video.</strong> Chọn chế độ trước khi chọn tệp. Lớp phủ AI có thể lưu hồ sơ chờ duyệt. Chế độ video gốc chỉ phát hình.
                </div>
                <div class="roi-header-stats">
                    <span class="badge-pill-stat" id="player-active-video-pill">
                        <i class="fa-solid fa-film"></i> <span id="player-active-video-name">Chưa chọn video</span>
                    </span>
                    <span class="badge-pill-stat" style="background: rgba(16, 185, 129, 0.15); color: var(--success); border-color: rgba(16, 185, 129, 0.3);">
                        <i class="fa-solid fa-circle" id="player-status-dot" style="font-size: 8px;"></i>
                        <span id="player-status-text" role="status">Sẵn sàng</span>
                    </span>
                </div>
            </div>

            <!-- Two-column Grid: Danh sách Video (Trái) & Khung Chiếu Video (Phải) -->
            <div class="player-studio-grid">
                <!-- Cột trái: Playlist tất cả video -->
                <div class="player-sidebar">
                    <div class="player-sidebar-header">
                        <div class="sidebar-title">
                            <i class="fa-solid fa-film" style="color: var(--primary);"></i>
                            <span>Video cục bộ</span>
                        </div>
                        <button class="btn-sidebar-refresh" onclick="loadPlayerVideos()" title="Quét lại thư mục video">
                            <i class="fa-solid fa-rotate-right"></i>
                        </button>
                    </div>

                    __UPLOAD_CONTROLS__
                    <div class="roi-search-box">
                        <i class="fa-solid fa-magnifying-glass"></i>
                        <input type="text" id="player-video-search" placeholder="Tìm video..." oninput="filterPlayerVideoList()">
                    </div>

                    <div class="player-video-list" id="player-video-list">
                        <!-- Rendered by JS -->
                    </div>
                </div>

                <!-- Cột phải: Khung Chiếu Cinema Player & Điều Khiển -->
                <div class="player-cinema-box">
                    <!-- Khung Màn Hình Video 16:9 -->
                    <div class="player-screen-frame">
                        <!-- HUD nổi trên video -->
                        <div class="player-hud-top" id="player-hud-top">
                            <div class="player-hud-title-badge">
                                <span class="hud-live-tag">VIDEO AI</span>
                                <span id="player-hud-title">Chưa chọn video</span>
                            </div>
                            <div class="player-hud-stats-group">
                                <div class="hud-stat-chip"><i class="fa-solid fa-gauge"></i> <span id="player-stat-fps">– FPS</span></div>
                                <div class="hud-stat-chip"><i class="fa-solid fa-clock"></i> <span id="player-stat-frame">Khung 0/0</span></div>
                                <div class="hud-stat-chip" style="color: #f87171;"><i class="fa-solid fa-triangle-exclamation"></i> <span id="player-stat-viol">0 cảnh báo</span></div>
                            </div>
                        </div>

                        <!-- 1. Trình phát luồng AI (MJPEG Stream) -->
                        <img id="ai-live-stream-player" alt="Luồng Video AI">

                        <!-- 2. Trình phát Video Gốc (HTML5 MP4) -->
                        <video id="raw-video-player" controls playsinline></video>

                        <!-- Màn hình chờ khi chưa chọn video -->
                        <div class="player-screen-placeholder" id="player-screen-placeholder">
                            <i class="fa-solid fa-circle-play"></i>
                            <h3>Chưa chọn video để phát</h3>
                            <p>Chọn video trong danh sách để bắt đầu. Với dữ liệu đồ án, đây là video mô phỏng.</p>
                        </div>
                    </div>

                    <!-- Thanh Điều Khiển Phát Video -->
                    <div class="player-controls-bar">
                        <div class="player-btn-group">
                            <button id="btn-player-play" class="btn-pctrl btn-pctrl-primary" onclick="resumeLiveStream()" title="Phát video">
                                <i class="fa-solid fa-play"></i> Phát
                            </button>
                            <button id="btn-player-pause" class="btn-pctrl" onclick="pauseLiveStream()" hidden>
                                <i class="fa-solid fa-pause"></i> Tạm dừng
                            </button>
                            <button class="btn-pctrl" onclick="restartLiveStream()" title="Phát lại từ đầu">
                                <i class="fa-solid fa-rotate-left"></i> Phát Lại
                            </button>
                            <button class="btn-pctrl" onclick="stopLiveStream()" title="Dừng phát">
                                <i class="fa-solid fa-stop"></i> Dừng
                            </button>
                        </div>

                        <div class="player-crop-control">
                            <label class="player-crop-switch">
                                <input id="player-roi-crop" type="checkbox" role="switch" autocomplete="off"
                                       aria-describedby="player-crop-status player-crop-hint"
                                       onchange="onPlayerCropChange(this)" __ROI_CROP_CHECKED__>
                                Cắt ROI
                            </label>
                            <label class="player-crop-switch" title="Kiểm tra thêm biển tĩnh có độ tin cậy thấp ở 640 px. Tự tắt Cắt ROI.">
                                <input id="player-roi-recheck" type="checkbox" role="switch" autocomplete="off"
                                       aria-describedby="player-crop-status player-crop-hint"
                                       onchange="onPlayerCropChange(this)" __ROI_RECHECK_CHECKED__>
                                Xác minh ROI
                            </label>
                            <div class="player-crop-info">
                                <span id="player-crop-status" role="status"></span>
                                <span id="player-crop-hint">Đổi chế độ sẽ phát lại từ đầu.</span>
                            </div>
                        </div>

                        <div class="player-options-group">
                            <!-- Chuyển đổi chế độ: AI vs Video Gốc -->
                            <div class="player-mode-switch">
                                <button id="mode-btn-ai" class="mode-btn active" onclick="setPlayerMode('ai')">
                                    <i class="fa-solid fa-robot"></i> Lớp Phủ AI
                                </button>
                                <button id="mode-btn-raw" class="mode-btn" onclick="setPlayerMode('raw')">
                                    <i class="fa-solid fa-film"></i> Video Gốc (MP4)
                                </button>
                            </div>

                            <small id="detector-label">__DETECTOR_LABEL__</small>
                            <!-- Độ nhạy (Confidence) -->
                            <select id="player-conf-select" class="eval-select" style="width: auto; padding: 6px 10px; font-size: 0.8rem;" onchange="onPlayerSettingChange()" title="Độ nhạy AI (Confidence Threshold)">
                                __CONF_OPTIONS__
                            </select>

                            <!-- Độ phân giải AI (Imgsz) -->
                            <select id="player-imgsz-select" class="eval-select" style="width: auto; padding: 6px 10px; font-size: 0.8rem;" onchange="onPlayerSettingChange()" title="Độ phân giải nạp vào AI">
                                __IMGSZ_OPTIONS__
                            </select>

                            <!-- Lựa chọn Frame Skip -->
                            <select id="player-skip-select" class="eval-select" style="width: auto; padding: 6px 10px; font-size: 0.8rem;" onchange="onPlayerSkipChange()" title="Bỏ qua khung hình">
                                __SKIP_OPTIONS__
                            </select>

                            <!-- Tùy chọn ghi nhận lại khi kiểm thử video trùng -->
                            <label id="force-save-label" hidden style="display:inline-flex;align-items:center;gap:6px;font-size:0.78rem;color:#cbd5e1;cursor:pointer;padding:5px 9px;border-radius:6px;background:rgba(15,23,42,0.7);border:1px solid var(--border);" title="Cho phép lưu hồ sơ mới khi phát lại video kiểm thử dù vị trí đó đã có hồ sơ chờ duyệt cũ trong CSDL">
                                <input type="checkbox" id="player-force-save" onchange="onPlayerSettingChange()"> Ghi nhận lại (bỏ chống trùng)
                                </label>
                                <span id="preview-hint" style="font-size:.82rem;color:var(--accent)">Chỉ xem · Không lưu hồ sơ</span>
                        </div>
                    </div>

                    <!-- Banner thông báo khi có vi phạm trong video -->
                    <div id="player-violation-alert" class="player-viol-banner" style="display: none;">
                        <div class="pvb-left">
                            <i class="fa-solid fa-triangle-exclamation" style="font-size: 1.1rem; color: #ef4444;"></i>
                            <span id="player-viol-alert-text">Có cảnh báo từ AI</span>
                        </div>
                        <button class="btn-goto-viol-tab" onclick="resetReview('pending')">
                            <i class="fa-solid fa-clipboard-check"></i> Xem hồ sơ chờ duyệt &rarr;
                        </button>
                    </div>

                    <!-- Dòng Sự Kiện Vi Phạm Thời Gian Thực -->
                    <div class="player-live-feed">
                        <div class="player-live-feed-header">
                            <i class="fa-solid fa-bullseye" style="color: var(--primary);"></i>
                            <span>Kết quả nhận diện của AI</span>
                        </div>
                        <div class="player-live-feed-chips" id="player-live-chips">
                            <span style="font-size: 0.8rem; color: var(--text-dim); padding: 4px 0;">Chưa phát video AI</span>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Bảng Mở Rộng: Chỉ Số Đánh Giá Học Thuật & Ground Truth -->
            <div style="background: var(--card-bg); border: 1px solid var(--border); border-radius: 12px; margin-bottom: 24px; overflow: hidden;">
                <button type="button" id="eval-toggle" onclick="toggleEvalAcademicMetrics()" aria-expanded="false" aria-controls="eval-academic-body">
                    <i class="fa-solid fa-chart-pie"></i> Đánh giá video · Ground Truth
                    <i id="eval-metrics-chevron" class="fa-solid fa-chevron-down"></i>
                </button>
                <div id="eval-academic-body" style="padding: 20px; display: none;">
                    <div id="eval-actions" hidden>
                        <select id="eval-mode-select" class="eval-select" aria-label="Phạm vi đánh giá"
                                onchange="byId('eval-video-select').hidden = this.value !== 'single'">
                            <option value="batch">GT v1.1 · 6 video · 45 nhãn</option>
                            <option value="legacy">Đối chứng cũ · 3 video · 16 nhãn</option>
                            <option value="single">GT v1.1 · Chọn một video</option>
                        </select>
                        <select id="eval-video-select" class="eval-select" aria-label="Video cần chấm" hidden>__EVAL_OPTIONS__</select>
                        <button class="btn-eval-primary" id="btn-start-eval" hidden onclick="startEvaluation()">
                            <i id="btn-start-icon" class="fa-solid fa-play"></i><span id="btn-start-text">Chạy đánh giá</span>
                        </button>
                    </div>
                    <div id="eval-progress" hidden>
                        <div class="eval-progress-meta"><span id="eval-progress-label" role="status"></span><span id="eval-progress-pct"></span></div>
                        <div class="eval-progress-bar-bg"><div class="eval-progress-bar-fill" id="eval-progress-fill"></div></div>
                    </div>
                    <div id="results-timestamp" class="results-timestamp">Chưa có kết quả đã hoàn tất.</div>
                    <p id="eval-provenance" style="margin: 0 0 14px; color: var(--text-muted);"></p>
                    <div class="stats-grid" id="eval-kpi-grid">
                        <!-- Rendered by JS -->
                    </div>

                    <div class="table-container" id="eval-summary" hidden>
                        <table class="data-table">
                            <thead><tr><th>Video</th><th>Nhãn</th><th>TP</th><th>FP</th><th>FN</th><th>TN</th>
                            <th>Precision</th><th>Recall</th><th>F1</th></tr></thead>
                            <tbody id="eval-summary-body"></tbody>
                        </table>
                    </div>
                    <div class="table-container" style="margin-top: 20px;">
                        <div class="table-header-title" style="padding: 16px 20px 8px; font-weight: 700; color: var(--text-main); display: flex; align-items: center; gap: 8px;">
                            <i class="fa-solid fa-table-list" style="color: var(--primary);"></i>
                            Đối chiếu từng đối tượng với nhãn tham chiếu
                        </div>
                        <table class="data-table" id="eval-gt-table">
                            <thead>
                                <tr>
                                    <th style="width: 75px;">Video</th>
                                    <th style="width: 65px; text-align: center;">Track ID</th>
                                    <th style="width: 75px; text-align: center;">Ảnh Crop</th>
                                    <th>Tên Biển Hiệu / Đối Tượng</th>
                                    <th style="width: 75px; text-align: center;">Số Khung</th>
                                    <th style="width: 80px; text-align: center;">Độ Tin Cậy</th>
                                    <th style="width: 85px; text-align: center;">% Lấn Chiếm</th>
                                    <th style="width: 125px; text-align: center;">Kết Luận AI</th>
                                    <th>Nhãn tham chiếu (GT)</th>
                                    <th style="width: 110px; text-align: center;">Phân Loại</th>
                                </tr>
                            </thead>
                            <tbody id="eval-gt-tbody">
                                <!-- Rendered by JS -->
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div> <!-- /#tab-view-eval -->

        <!-- TAB 4: NHẬT KÝ KIỂM TOÁN & QUẢN LÝ PHÂN QUYỀN RBAC (SUPERVISOR / ADMIN) -->
        <div id="tab-view-audit" style="display: none;">
            <div class="workflow-banner">
                <div class="workflow-banner-text">
                    <i class="fa-solid fa-scale-balanced" style="color: #fcd34d; margin-right: 6px;"></i>
                    <strong>Quyền truy cập.</strong> Quản trị viên quản lý tài khoản và cấu hình ROI.
                    Cán bộ duyệt hồ sơ. Đội trưởng có thể duyệt và mở lại hồ sơ đã đóng.
                </div>
            </div>

            <div class="audit-grid">
                <!-- Quản lý tài khoản (chỉ ADMIN) -->
                <div class="audit-card" id="admin-users-panel" style="display: none;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
                        <h3 style="margin:0; font-size:1rem; color:#f8fafc;">
                            <i class="fa-solid fa-users-gear" style="color:#c084fc;"></i> Quản Lý Tài Khoản &amp; Phân Quyền (Chỉ ADMIN)
                        </h3>
                        <button class="btn-forensic" onclick="loadUsersList()"><i class="fa-solid fa-rotate"></i> Tải lại</button>
                    </div>
                    <div class="user-form-row">
                        <input type="text" class="dialog-input" id="new-user-username" placeholder="Tên đăng nhập (vd: canbo2)">
                        <input type="text" class="dialog-input" id="new-user-fullname" placeholder="Họ tên cán bộ">
                        <select class="dialog-select" id="new-user-role">
                            <option value="officer">OFFICER — Cán bộ thẩm định</option>
                            <option value="supervisor">SUPERVISOR — Đội trưởng</option>
                            <option value="admin">ADMIN — Quản trị kỹ thuật</option>
                        </select>
                        <input type="password" class="dialog-input" id="new-user-password" placeholder="Mật khẩu (>=6 ký tự)">
                        <button class="btn-action btn-confirm" onclick="createUserAccount()"><i class="fa-solid fa-user-plus"></i> Tạo tài khoản</button>
                    </div>
                    <div style="overflow-x:auto;">
                        <table class="data-table">
                            <thead>
                                <tr>
                                    <th>Tài khoản</th>
                                    <th>Họ tên</th>
                                    <th>Vai trò</th>
                                    <th>Trạng thái</th>
                                    <th>Ngày tạo</th>
                                    <th>Thao tác</th>
                                </tr>
                            </thead>
                            <tbody id="users-tbody"></tbody>
                        </table>
                    </div>
                </div>

                <!-- Nhật ký kiểm toán bất biến (SUPERVISOR & ADMIN) -->
                <div class="audit-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
                        <h3 style="margin:0; font-size:1rem; color:#f8fafc;">
                            <i class="fa-solid fa-clock-rotate-left" style="color:#38bdf8;"></i> Nhật Ký Kiểm Toán Bất Biến (Audit Trail — Append-Only)
                        </h3>
                        <button class="btn-forensic" onclick="loadAuditLogs()"><i class="fa-solid fa-rotate"></i> Làm mới</button>
                    </div>
                    <div style="overflow-x:auto;">
                        <table class="data-table">
                            <thead>
                                <tr>
                                    <th style="width:155px;">Thời gian</th>
                                    <th>Tài khoản</th>
                                    <th style="width:105px;">Vai trò</th>
                                    <th style="width:130px;">Hành động</th>
                                    <th style="width:110px;">Đối tượng</th>
                                    <th>Chi tiết nghiệp vụ</th>
                                    <th style="width:105px;">IP</th>
                                </tr>
                            </thead>
                            <tbody id="audit-logs-tbody"></tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div> <!-- /#tab-view-audit -->
    </div>

    <!-- Modal Đăng nhập Hệ thống RBAC -->
    <dialog id="loginOverlay" class="desk-dialog" aria-labelledby="login-title">
        <form onsubmit="submitLogin(event)">
            <div class="brand-mark"><i class="fa-solid fa-video"></i></div>
            <h2 id="login-title">Đăng nhập hệ thống</h2>
            <p>Dùng tài khoản được cấp để duyệt hồ sơ, quản lý vùng ROI hoặc xem nhật ký theo quyền của bạn.</p>
            <label>Tên đăng nhập<input class="dialog-input" id="login-username" autocomplete="username" required autofocus></label>
            <label>Mật khẩu<input type="password" class="dialog-input" id="login-password" autocomplete="current-password" required></label>
            <div id="login-error-msg" role="alert"></div>
            <div class="desk-buttons">
                <button class="control" type="button" onclick="closeLoginModal()">Chỉ xem</button>
                <button class="control primary" type="submit">Đăng nhập <i class="fa-solid fa-arrow-right"></i></button>
            </div>
        </form>
    </dialog>

    <!-- Image Modal Preview (Single & Side-by-Side Raw Forensic Comparison) -->
    <dialog class="modal" id="imageModal" aria-label="Ảnh hồ sơ" onclick="closeModal()">
        <button class="modal-close" aria-label="Đóng ảnh">&times;</button>
        <img class="modal-content" id="modalImg" alt="Ảnh hồ sơ">
        <div class="compare-modal-box" id="compareModalBox" onclick="event.stopPropagation()">
            <div class="compare-modal-header">
                <span id="compareModalTitle">Đối chiếu ảnh</span>
                <button class="btn-forensic" onclick="closeModal()"><i class="fa-solid fa-xmark"></i> Đóng</button>
            </div>
            <div class="compare-modal-grid">
                <div class="compare-pane">
                    <div class="compare-pane-title">Ảnh bằng chứng có lớp phủ</div>
                    <img id="compareFullImg" alt="Ảnh bằng chứng">
                </div>
                <div class="compare-pane">
                    <div class="compare-pane-title">Ảnh gốc chưa vẽ lớp phủ</div>
                    <img id="compareRawImg" alt="Ảnh gốc nguyên bản">
                </div>
            </div>
            <div class="compare-hash-footer" id="compareModalHash"></div>
        </div>
    </dialog>

    <dialog class="desk-dialog" id="reviewDialog" aria-labelledby="decision-title">
        <form id="review-form">
            <h2 id="decision-title"></h2>
            <p id="decision-summary"></p>
            <div id="decision-reason" hidden>
                <label>Lý do bác bỏ
                    <select class="dialog-select" id="dismiss-reason-select">
                        <option value="">Chọn lý do</option>
                        <option>Biển nằm ngoài vùng vỉa hè</option>
                        <option>Nhận diện nhầm vật thể</option>
                        <option>Di chuyển hoặc dừng tạm thời</option>
                        <option>Đã kiểm tra giấy phép sử dụng tạm thời</option>
                        <option value="other">Lý do khác</option>
                    </select>
                </label>
                <label id="custom-reason-group" hidden>Chi tiết
                    <textarea id="dismiss-reason-custom" class="dialog-input" rows="3" maxlength="__MAX_DISMISS_REASON__"></textarea>
                </label>
            </div>
            <p id="decision-actor"></p>
            <div role="alert" id="decision-error"></div>
            <div class="desk-buttons">
                <button type="button" class="control" id="decision-cancel" autofocus>Hủy</button>
                <button type="submit" class="control primary" id="decision-submit"></button>
            </div>
        </form>
    </dialog>
    <input type="file" id="upload-video-file" accept="video/mp4,.mp4" data-max-mib="__MAX_MIB__" hidden>
    <div class="roi-toast" id="roi-toast" role="status"></div>

    <footer>
        ĐATN 20224083 · Hệ thống hỗ trợ phát hiện biển hiệu lấn chiếm vỉa hè qua CCTV cố định
    </footer>

    <script>
        function escapeHtml(str) {
            if (str === null || str === undefined) return '';
            return String(str)
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/"/g, '&quot;')
                .replace(/'/g, '&#39;');
        }
        
        __REVIEW_SCRIPT__
        __UPLOAD_SCRIPT__

        function normImgUrl(pathStr) {
            if (!pathStr) return '';
            let cleaned = String(pathStr).split(String.fromCharCode(92)).join('/');
            while (cleaned.startsWith('/')) cleaned = cleaned.slice(1);
            return '/' + cleaned;
        }

        function openModal(src) {
            const img = document.getElementById('modalImg');
            const cmp = document.getElementById('compareModalBox');
            if (cmp) cmp.style.display = 'none';
            if (img) {
                img.style.display = 'block';
                img.src = src;
            }
            document.getElementById('imageModal').showModal();
        }

        function openCompareModal(fullSrc, rawSrc, violId, sha256) {
            const img = document.getElementById('modalImg');
            const cmp = document.getElementById('compareModalBox');
            if (img) img.style.display = 'none';
            if (cmp) {
                cmp.style.display = 'flex';
                document.getElementById('compareModalTitle').innerHTML =
                    `<i class="fa-solid fa-scale-balanced" style="color:#38bdf8;"></i> Đối chiếu ảnh hồ sơ #${violId}`;
                document.getElementById('compareFullImg').src = fullSrc;
                document.getElementById('compareRawImg').src = rawSrc;
                document.getElementById('compareModalHash').textContent = sha256
                    ? `SHA-256 (ảnh có lớp phủ): ${sha256}`
                    : 'Hồ sơ này chưa có mã băm SHA-256 (tạo trước bản cập nhật v2.0).';
            }
            document.getElementById('imageModal').showModal();
        }

        function closeModal() {
            document.getElementById('imageModal').close();
        }

        async function verifyEvidenceIntegrity(id, btnEl) {
            const badge = document.getElementById(`integrity-badge-${id}`);
            if (!badge) return;
            const oldHtml = btnEl ? btnEl.innerHTML : '';
            if (btnEl) {
                btnEl.disabled = true;
                btnEl.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Đang kiểm tra...';
            }
            try {
                const res = await fetch(`/api/violations/${id}/verify`);
                const data = await res.json();
                badge.classList.remove('ok', 'fail', 'warn');
                badge.classList.add('show');
                const layers = Object.keys(data.layers || {});
                const names = {full: 'ảnh có lớp phủ', raw: 'ảnh gốc', crop: 'ảnh cắt'};
                if (data.valid && layers.length) {
                    badge.classList.add('ok');
                    badge.textContent = 'Khớp SHA-256 · ' + layers.map(k => names[k]).join(', ');
                } else {
                    badge.classList.add(data.reason === 'NO_HASH_RECORDED' ? 'warn' : 'fail');
                    const full = data.layers?.full?.valid ? 'Ảnh có lớp phủ khớp SHA-256. ' : '';
                    badge.textContent = full + (data.error || 'Chưa xác minh được bộ ảnh.');
                }
            } catch (err) {
                badge.classList.remove('ok', 'warn');
                badge.classList.add('show', 'fail');
                badge.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i> Không kết nối được API kiểm chứng SHA-256.';
            } finally {
                if (btnEl) {
                    btnEl.disabled = false;
                    btnEl.innerHTML = oldHtml;
                }
            }
        }

        /* API Call & RBAC Session State */
        let currentUser = null;
        let dashboardPinRequired = false;

        function openLoginModal() {
            byId('login-error-msg').textContent = '';
            byId('loginOverlay').showModal();
        }

        function closeLoginModal() {
            byId('loginOverlay').close();
        }

        byId('loginOverlay').onclose = () => {
            byId('login-password').value = '';
        };

        function renderAuthHeader() {
            const box = document.getElementById('header-user-box');
            const auditTabBtn = document.getElementById('btn-tab-audit');
            const adminPanel = document.getElementById('admin-users-panel');
            if (!box) return;
            byId('save-roi').hidden = currentUser?.role !== 'admin';
            for (const panel of uploadBoxes) panel.hidden = currentUser?.role !== 'admin';
            if (currentUser?.role !== 'admin') resetUpload();
            byId('btn-start-eval').hidden = !['admin', 'supervisor'].includes(currentUser?.role);
            byId('eval-actions').hidden = byId('btn-start-eval').hidden;
            byId('force-save-label').hidden = !currentUser;
            byId('preview-hint').hidden = !!currentUser;
            if (!currentUser) byId('player-force-save').checked = false;
            if (currentUser) {
                const r = currentUser.role;
                const roles = {officer: 'Cán bộ', supervisor: 'Đội trưởng', admin: 'Quản trị'};
                box.innerHTML = `
                    <i class="fa-solid fa-user-check" style="color: #34d399;"></i>
                    <span class="display-name" title="@${escapeHtml(currentUser.username)}">${escapeHtml(currentUser.full_name)}</span>
                    <span class="role-pill role-${escapeHtml(r)}">${escapeHtml(roles[r] || r)}</span>
                    <button class="btn-auth-mini" onclick="logoutUser()">Đăng xuất</button>
                `;
                if (auditTabBtn) auditTabBtn.style.display = (r === 'supervisor' || r === 'admin') ? 'inline-flex' : 'none';
                if (adminPanel) adminPanel.style.display = (r === 'admin') ? 'block' : 'none';
            } else {
                box.innerHTML = `
                    <i class="fa-solid fa-user-lock" style="color: #94a3b8;"></i>
                    <span>Chế độ chỉ đọc</span>
                    <button class="btn-auth-mini btn-auth-login" onclick="openLoginModal()">Đăng nhập</button>
                `;
                if (auditTabBtn) auditTabBtn.style.display = 'none';
                if (adminPanel) adminPanel.style.display = 'none';
            }
        }

        async function fetchCurrentUser() {
            try {
                const res = await fetch('/api/auth/status');
                const d = await res.json();
                dashboardPinRequired = !!d.pin_required;
                currentUser = d.authenticated ? d.user : null;
            } catch (e) {
                currentUser = null;
            }
            renderAuthHeader();
        }

        async function submitLogin(ev) {
            ev.preventDefault();
            const username = document.getElementById('login-username').value.trim();
            const password = document.getElementById('login-password').value;
            const errBox = document.getElementById('login-error-msg');
            try {
                const res = await fetch('/api/auth/login', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ username, password })
                });
                const data = await res.json();
                if (res.ok && data.ok) {
                    currentUser = data.user;
                    renderAuthHeader();
                    closeLoginModal();
                    loadData();
                } else {
                    if (errBox) {
                        errBox.textContent = data.error || 'Đăng nhập thất bại.';
                        errBox.style.display = 'block';
                    }
                }
            } catch (e) {
                if (errBox) {
                    errBox.textContent = 'Không thể kết nối máy chủ.';
                    errBox.style.display = 'block';
                }
            }
        }

        function clearSession() {
            sessionStorage.removeItem('dashboard_officer_pin');
            currentUser = null;
            byId('users-tbody').replaceChildren();
            byId('audit-logs-tbody').replaceChildren();
            for (const field of document.querySelectorAll('#admin-users-panel input')) field.value = '';
            renderAuthHeader();
            renderCases();
            if (byId('tab-view-audit').style.display !== 'none') switchMainTab('violations');
        }

        function sessionExpired(response, user) {
            if (response.status !== 401) return false;
            if (user && user === currentUser) {
                clearSession();
                openLoginModal();
                byId('login-error-msg').textContent = 'Phiên không còn hiệu lực. Hãy đăng nhập lại.';
                byId('login-error-msg').style.display = 'block';
            }
            return true;
        }

        async function logoutUser() {
            let auditFailed = false;
            try {
                const res = await fetch('/api/auth/logout', {method: 'POST'});
                if (!res.ok) throw new Error();
                auditFailed = (await res.json()).audit_failed;
            } catch {
                showToast('Không thể đăng xuất. Kiểm tra kết nối và thử lại.', true);
                return;
            }
            clearSession();
            if (!byId('btn-tab-violations').classList.contains('active')) switchMainTab('violations');
            openLoginModal();
            if (auditFailed) {
                byId('login-error-msg').textContent = 'Đã đăng xuất nhưng không ghi được nhật ký.';
                byId('login-error-msg').style.display = 'block';
            }
        }

        async function loadAuditLogs() {
            const tbody = document.getElementById('audit-logs-tbody');
            const user = currentUser;
            if (!tbody || !user) return;
            try {
                const res = await fetch('/api/audit-logs');
                if (sessionExpired(res, user) || user !== currentUser) return;
                if (!res.ok) {
                    tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:#fca5a5;">Không có quyền xem Nhật ký Kiểm toán.</td></tr>';
                    return;
                }
                const logs = await res.json();
                if (user !== currentUser) return;
                if (!logs.length) {
                    tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:var(--text-muted);">Chưa có nhật ký kiểm toán nào.</td></tr>';
                    return;
                }
                tbody.innerHTML = logs.map(l => `
                    <tr>
                        <td style="font-family:monospace;font-size:0.78rem;">${escapeHtml(l.timestamp)}</td>
                        <td><strong>@${escapeHtml(l.username)}</strong><br><span style="font-size:0.72rem;color:var(--text-muted);">${escapeHtml(l.full_name)}</span></td>
                        <td><span class="role-pill role-${escapeHtml(l.role)}">${escapeHtml(l.role)}</span></td>
                        <td><code>${escapeHtml(l.action)}</code></td>
                        <td>${escapeHtml(l.target_type)} ${escapeHtml(l.target_id)}</td>
                        <td style="font-size:0.8rem;">${escapeHtml(l.details)}</td>
                        <td style="font-family:monospace;font-size:0.76rem;">${escapeHtml(l.client_ip)}</td>
                    </tr>
                `).join('');
            } catch (e) {}
        }

        async function loadUsersList() {
            const tbody = document.getElementById('users-tbody');
            if (!tbody || !currentUser || currentUser.role !== 'admin') return;
            const user = currentUser;
            try {
                const res = await fetch('/api/users');
                if (sessionExpired(res, user) || !res.ok) return;
                const users = await res.json();
                if (user !== currentUser) return;
                tbody.innerHTML = users.map(u => `
                    <tr>
                        <td><strong>@${escapeHtml(u.username)}</strong></td>
                        <td>${escapeHtml(u.full_name)}</td>
                        <td><span class="role-pill role-${escapeHtml(u.role)}">${escapeHtml(u.role)}</span></td>
                        <td>${u.is_active ? '<span style="color:#34d399;font-weight:600;">Hoạt động</span>' : '<span style="color:#f87171;font-weight:600;">Đã khóa</span>'}</td>
                        <td style="font-family:monospace;font-size:0.78rem;">${escapeHtml(u.created_at || '')}</td>
                        <td>
                            ${u.username === 'admin' ? '<span style="color:var(--text-muted);font-size:0.75rem;">Mặc định</span>' :
                                `<button class="btn-auth-mini ${u.is_active ? '' : 'btn-auth-login'}" onclick="toggleUserActive('${escapeHtml(u.username)}', ${!u.is_active})">${u.is_active ? 'Khóa' : 'Mở khóa'}</button>`}
                        </td>
                    </tr>
                `).join('');
            } catch (e) {}
        }

        async function createUserAccount() {
            const user = currentUser;
            const username = document.getElementById('new-user-username').value.trim();
            const full_name = document.getElementById('new-user-fullname').value.trim();
            const role = document.getElementById('new-user-role').value;
            const password = document.getElementById('new-user-password').value;
            const res = await fetch('/api/users', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ action: 'create', username, full_name, role, password })
            });
            if (sessionExpired(res, user) || user !== currentUser) return;
            const data = await res.json();
            alert(data.message || data.error || (res.ok ? 'Thành công' : 'Lỗi tạo tài khoản'));
            if (res.ok && data.ok) {
                document.getElementById('new-user-username').value = '';
                document.getElementById('new-user-fullname').value = '';
                document.getElementById('new-user-password').value = '';
                loadUsersList();
                loadAuditLogs();
            }
        }

        async function toggleUserActive(username, isActive) {
            const user = currentUser;
            const res = await fetch('/api/users', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ action: 'toggle_active', username, is_active: isActive })
            });
            if (sessionExpired(res, user) || user !== currentUser) return;
            const data = await res.json();
            if (!res.ok || !data.ok) alert(data.message || data.error || 'Không thể cập nhật tài khoản');
            loadUsersList();
            loadAuditLogs();
        }

        function getOfficerHeaders() {
            const headers = { 'Content-Type': 'application/json' };
            if (!currentUser && dashboardPinRequired) {
                let pin = sessionStorage.getItem('dashboard_officer_pin') || '';
                if (!pin) {
                    pin = prompt('Nhập mã PIN Cán bộ Đội TTĐT để thực hiện thao tác thẩm định:') || '';
                    if (pin) sessionStorage.setItem('dashboard_officer_pin', pin);
                }
                if (pin) headers['X-Officer-Pin'] = pin;
            }
            return headers;
        }


        /* ====================================================================
           CHUYỂN ĐỔI TAB CHÍNH: HỒ SƠ VI PHẠM <-> STUDIO ROI <-> KIỂM THỬ VIDEO
           ==================================================================== */
        function switchMainTab(tabName) {
            const tabViol = document.getElementById('tab-view-violations');
            const tabRoi = document.getElementById('tab-view-roi');
            const tabEval = document.getElementById('tab-view-eval');
            const tabAudit = document.getElementById('tab-view-audit');
            const btnViol = document.getElementById('btn-tab-violations');
            const btnRoi = document.getElementById('btn-tab-roi');
            const btnEval = document.getElementById('btn-tab-eval');
            const btnAudit = document.getElementById('btn-tab-audit');
            if (tabName !== 'eval' && tabEval.style.display !== 'none') stopLiveStream();
            // Ẩn tất cả tab và bỏ active class
            if (tabViol) tabViol.style.display = 'none';
            if (tabRoi) tabRoi.style.display = 'none';
            if (tabEval) tabEval.style.display = 'none';
            if (tabAudit) tabAudit.style.display = 'none';
            if (btnViol) btnViol.classList.remove('active');
            if (btnRoi) btnRoi.classList.remove('active');
            if (btnEval) btnEval.classList.remove('active');
            if (btnAudit) btnAudit.classList.remove('active');

            if (tabName === 'roi') {
                if (tabRoi) tabRoi.style.display = 'block';
                if (btnRoi) btnRoi.classList.add('active');
                if (allVideosList.length === 0) {
                    loadRoiVideos();
                }
            } else if (tabName === 'eval') {
                if (tabEval) tabEval.style.display = 'block';
                if (btnEval) btnEval.classList.add('active');
                initEvalTab();
            } else if (tabName === 'audit') {
                if (!currentUser || (currentUser.role !== 'supervisor' && currentUser.role !== 'admin')) {
                    alert('Chỉ Đội trưởng (SUPERVISOR) hoặc Quản trị viên (ADMIN) được truy cập Nhật ký Kiểm toán.');
                    switchMainTab('violations');
                    return;
                }
                if (tabAudit) tabAudit.style.display = 'block';
                if (btnAudit) btnAudit.classList.add('active');
                loadAuditLogs();
                if (currentUser.role === 'admin') loadUsersList();
            } else {
                if (tabViol) tabViol.style.display = 'block';
                if (btnViol) btnViol.classList.add('active');
                loadData();
            }
        }

        /* ====================================================================
           STUDIO VẼ & CẤU HÌNH VỈA HÈ TƯƠNG TÁC (MULTI-ROI STUDIO)
           ==================================================================== */
        let allVideosList = [];
        let currentVideo = null;
        let currentImage = null;
        let completedPolygons = [];
        let activePolygon = [];
        let savedRoiSnapshot = '[]';
        let mousePos = null;

        function hasRoiDraft() {
            return !!currentImage && (activePolygon.length > 0 ||
                JSON.stringify(completedPolygons) !== savedRoiSnapshot);
        }

        const canvas = document.getElementById('roiCanvas');
        const ctx = canvas ? canvas.getContext('2d') : null;

        const REGION_PALETTE = [
            { fill: 'rgba(0, 200, 255, 0.28)', stroke: '#00e5ff', text: '#00e5ff', dot: '#00e5ff' },
            { fill: 'rgba(16, 185, 129, 0.28)', stroke: '#10b981', text: '#10b981', dot: '#10b981' },
            { fill: 'rgba(139, 92, 246, 0.28)', stroke: '#a855f7', text: '#c084fc', dot: '#a855f7' },
            { fill: 'rgba(245, 158, 11, 0.28)', stroke: '#f59e0b', text: '#fbbf24', dot: '#f59e0b' }
        ];

        function renderRoiCatalog() {
            filterRoiVideoList();
            byId('roi-video-count-badge').innerText = allVideosList.length;
            byId('roi-configured-count-badge').innerText = allVideosList.filter(v => v.has_roi).length;
        }

        async function loadRoiVideos() {
            const version = videoListVersion;
            try {
                const res = await fetch('/api/roi/videos');
                if (!res.ok) throw new Error('Không thể tải danh sách video');
                const videos = await res.json();
                if (version !== videoListVersion) return;
                allVideosList = videos;
                renderRoiCatalog();

                // Tự động nạp video đầu tiên nếu chưa chọn
                if (!currentVideo && allVideosList.length > 0) {
                    selectVideo(allVideosList[0].filename);
                }
            } catch (err) {
                console.error('Lỗi loadRoiVideos:', err);
            }
        }

        function renderRoiVideoList(videos) {
            const listEl = document.getElementById('roi-video-list');
            if (!videos || videos.length === 0) {
                listEl.innerHTML = `
                    <div style="text-align: center; color: var(--text-dim); padding: 2rem 1rem; font-size: 0.85rem;">
                        <i class="fa-solid fa-film" style="font-size: 2rem; margin-bottom: 8px; color: #334155;"></i>
                        <p>Không tìm thấy video phù hợp</p>
                    </div>
                `;
                return;
            }

            listEl.innerHTML = videos.map(v => {
                const isActive = currentVideo && currentVideo.filename === v.filename ? 'active' : '';
                const statusBadge = v.has_roi
                    ? `<span class="badge-roi-status configured"><i class="fa-solid fa-circle-check"></i> Đã có ROI (${v.regions_count} vùng / ${v.points_count} đỉnh)</span>`
                    : `<span class="badge-roi-status missing"><i class="fa-solid fa-circle-exclamation"></i> Chưa có ROI</span>`;

                return `
                    <button class="roi-video-card ${isActive}" data-video="${escapeHtml(v.filename)}" onclick="selectVideo(this.dataset.video)">
                        <div class="roi-video-card-top">
                            <div class="roi-video-filename">
                                <i class="fa-solid fa-video"></i> ${escapeHtml(v.filename)}
                            </div>
                        </div>
                        <div>${statusBadge}</div>
                        <div class="roi-video-meta">
                            <span><i class="fa-solid fa-expand"></i> ${v.width}&times;${v.height}</span>
                            <span><i class="fa-solid fa-gauge"></i> ${v.fps} FPS</span>
                            <span><i class="fa-solid fa-hard-drive"></i> ${v.size_mb} MB</span>
                        </div>
                    </button>
                `;
            }).join('');
        }

        function filterRoiVideoList() {
            const q = (document.getElementById('roi-video-search').value || '').toLowerCase().trim();
            const filtered = allVideosList.filter(v => v.filename.toLowerCase().includes(q));
            renderRoiVideoList(filtered);
        }

        function updateRoiSummary(video, data) {
            video.has_roi = data.total_regions > 0;
            // Quét lại thư mục tạo các thẻ mới. Giữ revision riêng của bản đang sửa.
            const card = allVideosList.find(v => v.filename === video.filename);
            if (card) {
                card.has_roi = video.has_roi;
                card.regions_count = data.total_regions;
                card.points_count = data.total_points;
            }
            filterRoiVideoList();
            byId('roi-configured-count-badge').innerText = allVideosList.filter(v => v.has_roi).length;
        }

        let roiRequestId = 0;

        function setRoiAuditPending(pending) {
            byId('roi-audit-note').hidden = !pending;
            byId('save-roi').disabled = !!pending;
        }

        async function selectVideo(fname) {
            const vid = allVideosList.find(v => v.filename === fname);
            if (!vid) return;
            if (hasRoiDraft() && !confirm('Vùng ROI đã thay đổi nhưng chưa lưu. Bỏ bản nháp để mở video?')) return;

            const requestId = ++roiRequestId;
            setRoiAuditPending(false);
            currentVideo = vid;
            currentImage = null;
            canvas.style.display = 'none';
            byId('roi-current-video-title').textContent = fname;
            byId('roi-current-meta').textContent = 'Đang tải…';
            document.querySelectorAll('.roi-video-card').forEach(card => {
                card.classList.toggle('active', card.dataset.video === fname);
            });

            // Show loader
            const loader = document.getElementById('roi-canvas-loader');
            if (loader) loader.style.display = 'flex';

            activePolygon = [];
            completedPolygons = [];
            updateRegionsSummary();
            try {
                const [configRes, imgRes] = await Promise.all([
                    fetch(`/api/roi/config?video=${encodeURIComponent(fname)}`).then(r => {
                        if (!r.ok) throw new Error('Không tải được cấu hình ROI');
                        return r.json();
                    }),
                    fetch(`/api/roi/frame?video=${encodeURIComponent(fname)}`)
                ]);

                if (!imgRes.ok) throw new Error("Không thể trích xuất khung hình từ video");

                if (imgRes.headers.get('X-Source-SHA256') !== configRes.source_sha256) {
                    throw new Error('Nguồn đã thay đổi. Hãy mở lại video.');
                }
                const blob = await imgRes.blob();
                const imgUrl = URL.createObjectURL(blob);
                const img = new Image();

                try {
                    img.src = imgUrl;
                    await img.decode();
                } finally {
                    URL.revokeObjectURL(imgUrl);
                }
                if (requestId !== roiRequestId) return;
                currentImage = img;
                canvas.width = img.naturalWidth || vid.width || 1280;
                canvas.height = img.naturalHeight || vid.height || 720;
                updateRoiSummary(vid, configRes);
                vid.source_sha256 = configRes.source_sha256;
                vid.revision = configRes.revision;
                setRoiAuditPending(configRes.audit_pending);
                completedPolygons = configRes.polygons || [];
                savedRoiSnapshot = JSON.stringify(completedPolygons);
                byId('roi-current-meta').innerText = `${canvas.width} × ${canvas.height} px (${vid.fps} FPS)`;
                byId('roi-canvas-placeholder').style.display = 'none';
                canvas.style.display = 'block';
                updateRegionsSummary();
                redrawCanvas();
            } catch (err) {
                if (requestId !== roiRequestId) return;
                byId('roi-current-meta').textContent = 'Lỗi tải video';
                showToast(err.message || 'Không thể mở video. Hãy chọn lại tệp.', true);
            } finally {
                if (loader && requestId === roiRequestId) loader.style.display = 'none';
            }
        }

        function getCanvasCoords(e) {
            const rect = canvas.getBoundingClientRect();
            const scaleX = canvas.width / rect.width;
            const scaleY = canvas.height / rect.height;
            let x = Math.round((e.clientX - rect.left) * scaleX);
            let y = Math.round((e.clientY - rect.top) * scaleY);
            x = Math.max(0, Math.min(canvas.width, x));
            y = Math.max(0, Math.min(canvas.height, y));
            return { x, y };
        }

        function redrawCanvas() {
            if (!ctx || !currentImage) return;

            ctx.clearRect(0, 0, canvas.width, canvas.height);
            ctx.drawImage(currentImage, 0, 0, canvas.width, canvas.height);

            // 1. Vẽ các polygon đã chốt
            completedPolygons.forEach((poly, polyIdx) => {
                if (!poly || poly.length < 3) return;
                const color = REGION_PALETTE[polyIdx % REGION_PALETTE.length];

                ctx.beginPath();
                ctx.moveTo(poly[0][0], poly[0][1]);
                for (let i = 1; i < poly.length; i++) {
                    ctx.lineTo(poly[i][0], poly[i][1]);
                }
                ctx.closePath();
                ctx.fillStyle = color.fill;
                ctx.fill();
                ctx.strokeStyle = color.stroke;
                ctx.lineWidth = 3;
                ctx.stroke();

                // Vẽ các đỉnh
                poly.forEach((pt, ptIdx) => {
                    ctx.beginPath();
                    ctx.arc(pt[0], pt[1], 5, 0, Math.PI * 2);
                    ctx.fillStyle = '#ffffff';
                    ctx.fill();
                    ctx.strokeStyle = color.stroke;
                    ctx.lineWidth = 2;
                    ctx.stroke();
                });

                // Vẽ nhãn vùng
                const firstPt = poly[0];
                const labelText = `[VỈA HÈ #${polyIdx + 1}] (${poly.length} đỉnh)`;
                ctx.font = 'bold 15px Inter, sans-serif';
                const tw = ctx.measureText(labelText).width;
                const lx = firstPt[0] + 8;
                const ly = Math.max(22, firstPt[1] - 12);

                ctx.fillStyle = 'rgba(15, 23, 42, 0.88)';
                ctx.fillRect(lx, ly - 18, tw + 14, 24);
                ctx.strokeStyle = color.stroke;
                ctx.lineWidth = 1;
                ctx.strokeRect(lx, ly - 18, tw + 14, 24);
                ctx.fillStyle = color.text;
                ctx.fillText(labelText, lx + 7, ly);
            });

            // 2. Vẽ polygon đang chấm dở
            if (activePolygon.length > 0) {
                ctx.beginPath();
                ctx.moveTo(activePolygon[0][0], activePolygon[0][1]);
                for (let i = 1; i < activePolygon.length; i++) {
                    ctx.lineTo(activePolygon[i][0], activePolygon[i][1]);
                }
                if (mousePos) {
                    ctx.lineTo(mousePos.x, mousePos.y);
                }
                ctx.strokeStyle = '#f59e0b';
                ctx.lineWidth = 2.5;
                ctx.setLineDash([6, 4]);
                ctx.stroke();
                ctx.setLineDash([]);

                if (activePolygon.length >= 3) {
                    ctx.closePath();
                    ctx.fillStyle = 'rgba(245, 158, 11, 0.18)';
                    ctx.fill();
                }

                activePolygon.forEach((pt, ptIdx) => {
                    ctx.beginPath();
                    ctx.arc(pt[0], pt[1], 6, 0, Math.PI * 2);
                    ctx.fillStyle = '#ef4444';
                    ctx.fill();
                    ctx.strokeStyle = '#ffffff';
                    ctx.lineWidth = 2;
                    ctx.stroke();

                    ctx.font = 'bold 13px Inter, sans-serif';
                    ctx.fillStyle = '#f59e0b';
                    ctx.fillText(`P${ptIdx + 1}`, pt[0] + 8, pt[1] - 5);
                });
            }
        }

        function finishCurrentPolygon() {
            if (activePolygon.length < 3) {
                showToast('Một vùng vỉa hè cần tối thiểu 3 đỉnh!', true);
                return;
            }
            completedPolygons.push([...activePolygon]);
            activePolygon = [];
            updateRegionsSummary();
            redrawCanvas();
            showToast(`Đã chốt Vỉa hè #${completedPolygons.length}! Bạn có thể vẽ tiếp vùng khác.`);
        }

        function undoVertex() {
            if (activePolygon.length > 0) {
                activePolygon.pop();
                redrawCanvas();
            } else if (completedPolygons.length > 0) {
                activePolygon = completedPolygons.pop();
                updateRegionsSummary();
                redrawCanvas();
                showToast('Đã mở lại vùng trước để chỉnh sửa tiếp.');
            }
        }

        function clearCurrentPolygon() {
            if (activePolygon.length > 0) {
                activePolygon = [];
                redrawCanvas();
                showToast('Đã xóa vùng đang vẽ dở.');
            }
        }

        function clearAllPolygons() {
            if (completedPolygons.length === 0 && activePolygon.length === 0) return;
            if (confirm('Bạn có chắc chắn muốn xóa TẤT CẢ các vùng vỉa hè của video này?')) {
                completedPolygons = [];
                activePolygon = [];
                updateRegionsSummary();
                redrawCanvas();
                showToast('Đã xóa tất cả các vùng.');
            }
        }

        function deleteRegion(idx) {
            if (idx >= 0 && idx < completedPolygons.length) {
                completedPolygons.splice(idx, 1);
                updateRegionsSummary();
                redrawCanvas();
                showToast(`Đã xóa vùng vỉa hè #${idx + 1}.`);
            }
        }

        function updateRegionsSummary() {
            const container = document.getElementById('roi-regions-summary');
            if (!container) return;

            if (completedPolygons.length === 0) {
                container.innerHTML = `<span style="font-size: 0.78rem; color: var(--text-dim);">Chưa chốt vùng nào</span>`;
                return;
            }

            container.innerHTML = completedPolygons.map((poly, idx) => {
                const color = REGION_PALETTE[idx % REGION_PALETTE.length];
                return `
                    <div class="region-badge-pill">
                        <span class="color-dot" style="background: ${color.dot};"></span>
                        <span>Vỉa hè #${idx + 1} (${poly.length} đỉnh)</span>
                        <button class="region-delete-btn" onclick="deleteRegion(${idx})" title="Xóa vùng này">
                            <i class="fa-solid fa-xmark"></i>
                        </button>
                    </div>
                `;
            }).join('');
        }

        async function saveRoiConfigToServer() {
            const user = currentUser;
            if (byId('save-roi').disabled) return;
            if (currentUser?.role !== 'admin') {
                showToast('Chỉ quản trị viên được lưu cấu hình ROI.', true);
                return;
            }
            const video = currentVideo;
            const requestId = roiRequestId;
            if (!video || !currentImage) {
                showToast('Chờ tải xong khung hình trước khi lưu.', true);
                return;
            }

            if (activePolygon.length && activePolygon.length < 3) {
                showToast("Vùng đang vẽ chưa đủ ba đỉnh. Hãy hoàn tất hoặc xóa vùng dở.", true);
                return;
            }
            // Giữ nguyên bản nháp để người dùng sửa tiếp nếu máy chủ từ chối.
            const polygons = activePolygon.length ? [...completedPolygons, activePolygon] : completedPolygons;
            if (polygons.length === 0) {
                alert('Chưa có vùng vỉa hè nào được vẽ! Hãy chấm ít nhất 3 điểm trên khung hình.');
                return;
            }

            try {
                const payload = {
                    video: video.filename,
                    source_sha256: video.source_sha256,
                    revision: video.revision,
                    polygons,
                    resolution: {
                        width: canvas.width,
                        height: canvas.height
                    }
                };

                // Không cho bản nháp thay đổi trong lúc đang ghi chính các tọa độ này.
                byId('tab-view-roi').inert = true;
                byId('save-roi').disabled = true;
                const res = await fetch('/api/roi/save', {
                    method: 'POST',
                    headers: getOfficerHeaders(),
                    body: JSON.stringify(payload)
                });

                if (sessionExpired(res, user)) return;
                const data = await res.json();
                if (requestId !== roiRequestId) return;
                setRoiAuditPending(data.audit_pending);
                if (res.ok && data.ok) {
                    completedPolygons = polygons;
                    activePolygon = [];
                    savedRoiSnapshot = JSON.stringify(polygons);
                    video.revision = data.revision;
                    if (data.audit_pending) {
                        showToast('Đã lưu vùng. Nhật ký đang chờ ghi. Không cần gửi lại.', true);
                    } else {
                        showToast(`Đã lưu ${data.total_regions} vùng riêng cho ${video.filename}. Mở lại phiên AI để áp dụng.`);
                    }

                    updateRoiSummary(video, data);
                    updateRegionsSummary();
                    redrawCanvas();
                } else {
                    alert('Lỗi lưu cấu hình: ' + (data.error || 'Không xác định'));
                }
            } catch (err) {
                console.error('Lỗi lưu cấu hình:', err);
                if (requestId === roiRequestId) alert('Chưa xác nhận được kết quả lưu. Mở lại video để kiểm tra.');
            } finally {
                byId('tab-view-roi').inert = false;
                if (requestId === roiRequestId) byId('save-roi').disabled = !byId('roi-audit-note').hidden;
            }
        }

        function showToast(msg, isWarn = false) {
            const toast = document.getElementById('roi-toast');
            if (!toast) return;
            toast.style.background = isWarn ? '#f59e0b' : '#10b981';
            toast.textContent = msg;
            toast.style.display = 'flex';
            clearTimeout(toast._timer);
            toast._timer = setTimeout(() => {
                toast.style.display = 'none';
            }, 3500);
        }

        // Lắng nghe sự kiện Canvas
        if (canvas) {
            canvas.addEventListener('mousedown', (e) => {
                if (!currentImage) return;
                const coords = getCanvasCoords(e);

                if (e.button === 0) { // Chuột trái: Thêm đỉnh
                    activePolygon.push([coords.x, coords.y]);
                    redrawCanvas();
                } else if (e.button === 2) { // Chuột phải: Undo đỉnh
                    e.preventDefault();
                    undoVertex();
                }
            });

            canvas.addEventListener('mousemove', (e) => {
                if (!currentImage) return;
                const coords = getCanvasCoords(e);
                mousePos = coords;
                document.getElementById('roi-cursor-coord').innerText = `X: ${coords.x} | Y: ${coords.y}`;
                if (activePolygon.length > 0) {
                    redrawCanvas();
                }
            });

            canvas.addEventListener('mouseleave', () => {
                mousePos = null;
                if (activePolygon.length > 0) redrawCanvas();
            });

            canvas.addEventListener('contextmenu', (e) => {
                e.preventDefault();
            });
        }

        // Lắng nghe phím tắt bàn phím
        window.addEventListener('keydown', (e) => {
            const tabRoi = document.getElementById('tab-view-roi');
            if (!tabRoi || tabRoi.inert || tabRoi.style.display === 'none') return;
            if (e.target.closest('input, textarea, select, [contenteditable]') || document.querySelector('dialog[open]')) return;
            if (e.altKey || e.metaKey || (e.ctrlKey && !['s', 'z'].includes(e.key.toLowerCase()))) return;
            if (e.key === 'n' || e.key === 'N') {
                finishCurrentPolygon();
            } else if (e.key === 's' || e.key === 'S') {
                if (e.ctrlKey) e.preventDefault();
                saveRoiConfigToServer();
            } else if (e.key === 'c' || e.key === 'C') {
                clearCurrentPolygon();
            } else if (e.key === 'Escape') {
                clearCurrentPolygon();
            } else if ((e.ctrlKey && (e.key === 'z' || e.key === 'Z')) || e.key === 'Backspace') {
                if (e.target.tagName !== 'INPUT') {
                    e.preventDefault();
                    undoVertex();
                }
            }
        });

        /* ====================================================================
           LIVE AI VIDEO PLAYER & EVALUATION STUDIO
           ==================================================================== */
        let currentStreamVideo = null;
        let currentStreamToken = null;
        let lastStreamToken = 0;
        let streamTelemetryInterval = null;
        let currentFrameSkip = Number(document.getElementById('player-skip-select').value);
        let currentConfidence = Number(document.getElementById('player-conf-select').value);
        let currentImgsz = Number(document.getElementById('player-imgsz-select').value);
        let currentPlayerMode = 'ai'; // 'ai' or 'raw'
        let allPlayerVideos = [];
        const cropSwitch = byId('player-roi-crop');
        const recheckSwitch = byId('player-roi-recheck');
        updatePlayerCropStatus();

        function updatePlayerCropStatus(active = null, data = {}) {
            const status = byId('player-crop-status');
            const raw = currentPlayerMode === 'raw';
            cropSwitch.disabled = recheckSwitch.disabled = raw;
            byId('player-crop-hint').hidden = raw;
            const fallback = !raw && ((cropSwitch.checked && active === false) ||
                (recheckSwitch.checked && data.roi_recheck_active === false));
            status.classList.toggle('crop-fallback', fallback);
            let text = 'Toàn khung';
            if (raw) text = 'Chỉ dùng với lớp phủ AI';
            else if (recheckSwitch.checked) {
                text = 'Toàn khung · Xác minh 640 px';
                if (data.roi_recheck_failed) text = 'Lỗi xác minh · Vẫn chạy toàn khung';
                else if (fallback) text = 'Chỉ toàn khung · Kiểm tra ROI và bộ lọc chuyển động';
                else if (data.roi_recheck_active) text += ' · ' + data.roi_recheck_calls + ' lượt';
            }
            else if (fallback) text = 'Đang dùng toàn khung · Kiểm tra ROI';
            else if (cropSwitch.checked) text = active ? 'Đang cắt ROI · Ưu tiên biển nhỏ' : 'Ưu tiên biển nhỏ';
            if (status.textContent !== text) status.textContent = text;
        }

        function onPlayerCropChange(changed) {
            if (changed.checked) {
                const other = changed === cropSwitch ? recheckSwitch : cropSwitch;
                other.checked = false;
            }
            if (currentStreamToken && currentPlayerMode === 'ai') {
                selectAndPlayVideo(currentStreamVideo);
            } else {
                updatePlayerCropStatus();
            }
        }

        let evalPollInterval = null;
        let evalLogOffset = 0;
        let evalRunning = false;

        function initEvalTab() {
            initPlayerStudio();
            checkInitialEvalStatus();
            loadEvaluationResults();
        }

        async function initPlayerStudio() {
            await loadPlayerVideos();
        }

        async function loadPlayerVideos() {
            const version = videoListVersion;
            try {
                const res = await fetch('/api/roi/videos');
                const videos = await res.json();
                if (version !== videoListVersion) return;
                allPlayerVideos = videos;
                filterPlayerVideoList();
            } catch (e) {
                byId('player-video-list').textContent = 'Không tải được danh sách. Hãy quét lại thư mục video.';
            }
        }

        function renderPlayerVideoList(videos) {
            const container = document.getElementById('player-video-list');
            if (!container) return;

            if (!videos || videos.length === 0) {
                container.innerHTML = `<div style="text-align: center; color: var(--text-dim); padding: 2rem 1rem;">Không tìm thấy video phù hợp</div>`;
                return;
            }

            container.innerHTML = videos.map(v => {
                const isActive = (currentStreamToken && currentStreamVideo === v.filename);
                const roiBadge = v.has_roi
                    ? `<span class="pvc-badge-roi has-roi"><i class="fa-solid fa-check"></i> Đã có ROI</span>`
                    : `<span class="pvc-badge-roi no-roi"><i class="fa-solid fa-circle-question"></i> Chưa có ROI</span>`;

                return `
                    <button class="player-video-card ${isActive ? 'active' : ''}" data-video="${escapeHtml(v.filename)}" onclick="selectAndPlayVideo(this.dataset.video)">
                        <div class="pvc-thumb-box">
                            <img src="/api/roi/frame?video=${encodeURIComponent(v.filename)}" class="pvc-thumb-img" alt="${escapeHtml(v.filename)}">
                            <div class="pvc-play-overlay">
                                <i class="fa-solid fa-play"></i>
                            </div>
                        </div>
                        <div class="pvc-info">
                            <div class="pvc-title" title="${escapeHtml(v.filename)}">${escapeHtml(v.filename).replaceAll('_', '_<wbr>')}</div>
                            <div class="pvc-meta-row">
                                ${roiBadge}
                                <span style="font-size: 0.72rem; color: var(--text-muted);">${v.width && v.height ? v.width + ' × ' + v.height : '–'}</span>
                            </div>
                            <div class="pvc-playing-tag">
                                <i class="fa-solid fa-circle-play"></i> Đã chọn
                            </div>
                        </div>
                    </button>
                `;
            }).join('');
        }

        function filterPlayerVideoList() {
            const q = (document.getElementById('player-video-search').value || '').toLowerCase().trim();
            const filtered = allPlayerVideos.filter(v => v.filename.toLowerCase().includes(q));
            renderPlayerVideoList(filtered);
        }

        function selectAndPlayVideo(videoName) {
            currentStreamVideo = videoName;
            lastStreamToken = Math.max(Date.now(), lastStreamToken + 1);
            currentStreamToken = lastStreamToken;
            byId('player-violation-alert').style.display = 'none';
            byId('player-live-chips').textContent = currentPlayerMode === 'ai' ? 'Đang tải mô hình…' : 'Đang xem video gốc';
            byId('player-stat-fps').textContent = '– FPS';
            byId('player-stat-frame').textContent = 'Khung –';
            byId('player-stat-viol').textContent = '– cảnh báo';
            // Cập nhật giao diện thẻ được chọn
            document.querySelectorAll('.player-video-card').forEach(c => {
                if (c.getAttribute('data-video') === videoName) {
                    c.classList.add('active');
                } else {
                    c.classList.remove('active');
                }
            });

            // Ẩn placeholder
            const placeholder = document.getElementById('player-screen-placeholder');
            if (placeholder) placeholder.style.display = 'none';

            // Cập nhật tiêu đề HUD
            const titleElem = document.getElementById('player-hud-title');
            if (titleElem) titleElem.textContent = videoName;
            const activePill = document.getElementById('player-active-video-name');
            if (activePill) activePill.textContent = videoName;
            const statusText = document.getElementById('player-status-text');
            if (statusText) statusText.textContent = currentPlayerMode === 'ai' ? 'Đang khởi tạo AI…' : 'Đang phát';

            updatePlayerSource();

            // Bắt đầu telemetry polling
            if (streamTelemetryInterval) clearInterval(streamTelemetryInterval);
            if (currentPlayerMode === 'ai') streamTelemetryInterval = setInterval(pollStreamTelemetry, 500);
        }

        function updatePlayerSource() {
            if (!currentStreamVideo) return;
            updatePlayerCropStatus();
            const imgPlayer = document.getElementById('ai-live-stream-player');
            const rawPlayer = document.getElementById('raw-video-player');

            if (currentPlayerMode === 'ai') {
                if (rawPlayer) {
                    rawPlayer.pause();
                    rawPlayer.style.display = 'none';
                }
                if (imgPlayer) {
                    const tabSid = window.__playerTabSid || (window.__playerTabSid = Math.random().toString(36).slice(2, 10));
                    const forceSaveEl = document.getElementById('player-force-save');
                    const forceSaveFlag = (forceSaveEl && forceSaveEl.checked) ? 1 : 0;
                    const token = currentStreamToken;
                    imgPlayer.onerror = async () => {
                        if (token !== currentStreamToken || currentPlayerMode !== 'ai') return;
                        // MJPEG có thể đóng trước lần thăm dò định kỳ kế tiếp.
                        await pollStreamTelemetry();
                        if (token !== currentStreamToken || currentPlayerMode !== 'ai') return;
                        stopLiveStream();
                        byId('player-status-text').textContent = 'Không mở được phiên AI';
                        byId('player-live-chips').textContent = 'Kiểm tra video, vùng ROI và mô hình AI hoặc chọn Video Gốc.';
                    };
                    imgPlayer.style.display = 'block';
                    imgPlayer.src = `/api/stream/video?name=${encodeURIComponent(currentStreamVideo)}&token=${currentStreamToken}&sid=${encodeURIComponent(tabSid)}&skip=${currentFrameSkip}&overlay=1&conf=${currentConfidence}&imgsz=${currentImgsz}&roi_crop=${cropSwitch.checked ? 1 : 0}&roi_recheck=${recheckSwitch.checked ? 1 : 0}&force_save=${forceSaveFlag}`;
                }
            } else {
                if (imgPlayer) {
                    imgPlayer.style.display = 'none';
                    imgPlayer.removeAttribute('src');
                }
                if (rawPlayer) {
                    rawPlayer.style.display = 'block';
                    rawPlayer.src = `/videos/${encodeURIComponent(currentStreamVideo)}`;
                    rawPlayer.play().catch(e => console.log('Autoplay:', e));
                }
            }
        }

        // MJPEG không có thao tác tạm dừng/tiếp tục tại cùng khung hình.
        function pauseLiveStream() {
            if (!currentStreamToken || currentPlayerMode !== 'raw') return;
            byId('raw-video-player').pause();
        }

        function resumeLiveStream() {
            if (currentStreamToken && currentPlayerMode === 'raw') {
                byId('raw-video-player').play().catch(() => showToast('Không phát được video gốc.', true));
            } else if (!currentStreamToken && currentStreamVideo) {
                selectAndPlayVideo(currentStreamVideo);
            } else if (!currentStreamVideo) {
                showToast('Chọn một video trong danh sách để phát.', true);
            }
        }

        function restartLiveStream() {
            if (currentStreamVideo) selectAndPlayVideo(currentStreamVideo);
        }

        const rawVideo = byId('raw-video-player');
        rawVideo.onpause = () => {
            if (currentStreamToken && currentPlayerMode === 'raw') byId('player-status-text').textContent = 'Tạm dừng';
        };
        rawVideo.onplay = () => {
            if (currentStreamToken && currentPlayerMode === 'raw') byId('player-status-text').textContent = 'Đang phát';
        };
        rawVideo.onended = () => {
            if (currentPlayerMode === 'raw') stopLiveStream();
        };


        function stopLiveStream() {
            currentStreamToken = 0;
            updatePlayerCropStatus();
            document.querySelectorAll('.player-video-card.active').forEach(card => card.classList.remove('active'));
            byId('player-violation-alert').style.display = 'none';
            byId('player-live-chips').textContent = 'Chưa phát video AI';
            const imgPlayer = document.getElementById('ai-live-stream-player');
            if (imgPlayer) {
                imgPlayer.removeAttribute('src');
                imgPlayer.style.display = 'none';
            }
            const rawPlayer = document.getElementById('raw-video-player');
            if (rawPlayer) {
                rawPlayer.pause();
                rawPlayer.style.display = 'none';
            }
            const placeholder = document.getElementById('player-screen-placeholder');
            if (placeholder) placeholder.style.display = 'flex';
            if (streamTelemetryInterval) {
                clearInterval(streamTelemetryInterval);
                streamTelemetryInterval = null;
            }
            const statusText = document.getElementById('player-status-text');
            if (statusText) statusText.textContent = 'Đã Dừng';
        }

        function setPlayerMode(mode) {
            currentPlayerMode = mode;
            const btnAi = document.getElementById('mode-btn-ai');
            const btnRaw = document.getElementById('mode-btn-raw');
            if (btnAi) btnAi.classList.toggle('active', mode === 'ai');
            if (btnRaw) btnRaw.classList.toggle('active', mode === 'raw');
            byId('btn-player-pause').hidden = mode !== 'raw';
            byId('player-hud-top').hidden = mode !== 'ai';
            if (currentStreamToken) selectAndPlayVideo(currentStreamVideo);
            else updatePlayerCropStatus();
        }

        function onPlayerSkipChange() {
            const select = document.getElementById('player-skip-select');
            if (select) {
                const val = parseInt(select.value, 10);
                if (Number.isInteger(val)) currentFrameSkip = val;
                if (currentStreamToken && currentStreamVideo && currentPlayerMode === 'ai') {
                    selectAndPlayVideo(currentStreamVideo);
                }
            }
        }

        function onPlayerSettingChange() {
            const confSelect = document.getElementById('player-conf-select');
            const imgszSelect = document.getElementById('player-imgsz-select');
            if (confSelect) currentConfidence = Number(confSelect.value);
            if (imgszSelect) currentImgsz = Number(imgszSelect.value);
            if (currentStreamToken && currentStreamVideo && currentPlayerMode === 'ai') {
                selectAndPlayVideo(currentStreamVideo);
            }
        }

        async function pollStreamTelemetry() {
            const token = currentStreamToken;
            if (!token || !currentStreamVideo || currentPlayerMode !== 'ai') return;
            try {
                const res = await fetch(`/api/stream/telemetry?video=${encodeURIComponent(currentStreamVideo)}&sid=${encodeURIComponent(window.__playerTabSid)}`);
                if (!res.ok) return;
                const data = await res.json();
                if (!data || token !== currentStreamToken || data.token !== token) return;
                if (data.status === 'starting') return;
                if (data.status === 'streaming') byId('player-status-text').textContent = 'Đang phát';
                updatePlayerCropStatus(data.status === 'stopped' ? null : data.roi_crop_active, data);
                if (data.status === 'stopped') {
                    stopLiveStream();
                    byId('player-status-text').textContent = data.startup_failed
                        ? 'Không mở được phiên AI' : (data.video_error ? 'Lỗi phát video' : 'Đã dừng');
                }

                const fpsStat = document.getElementById('player-stat-fps');
                if (fpsStat) {
                    const rate = value => Number.isFinite(value) ? value.toFixed(1) : '–';
                    fpsStat.textContent = `Nguồn ${data.fps_estimated ? '~' : ''}${rate(data.source_fps)} FPS · Xử lý ${rate(data.processing_fps)} FPS · AI ${rate(data.inference_hz)} Hz`;
                }

                const frameStat = document.getElementById('player-stat-frame');
                if (frameStat) frameStat.textContent = `Lượt ${data.playback_round || 1} · Khung ${data.current_frame || 0}/${data.total_frames || '?'}`;

                const violStat = document.getElementById('player-stat-viol');
                if (violStat) violStat.textContent = `${data.active_confirmed_count || 0} đang thấy · ${data.round_alerts || 0} cảnh báo lượt này`;

                const violAlert = document.getElementById('player-violation-alert');
                const violAlertText = document.getElementById('player-viol-alert-text');
                if (data.violations_count && data.violations_count > 0) {
                    if (violAlert) {
                        violAlert.style.display = 'flex';
                        const review = violAlert.querySelector('.btn-goto-viol-tab');
                        if (review) review.style.display = data.saving_enabled ? 'flex' : 'none';
                    }
                    if (violAlertText) {
                        const savedCnt = data.saved_new_count || 0;
                        const dupCnt = data.dup_skipped_count || 0;
                        violAlertText.textContent = `Cả phiên · ${data.violations_count} cảnh báo AI` +
                            (data.saving_enabled ? ` · ${savedCnt} hồ sơ mới · ${dupCnt} lượt trùng`
                                                 : ' · Chỉ xem, không lưu hồ sơ');
                        if (data.save_error_count > 0) {
                            violAlertText.append(` · ${data.save_error_count} lượt lưu thất bại`);
                        }
                    }
                } else {
                    if (violAlert) violAlert.style.display = 'none';
                }

                const chipsContainer = document.getElementById('player-live-chips');
                if (chipsContainer && (data.video_error || data.video_warning)) {
                    chipsContainer.textContent = data.video_error || data.video_warning;
                } else if (chipsContainer && data.roi_ready === false) {
                    chipsContainer.textContent = 'Chỉ xem · Chưa có ROI đúng nguồn · Không xét vi phạm hoặc lưu hồ sơ';
                } else if (chipsContainer && data.events && data.events.length > 0) {
                    chipsContainer.innerHTML = data.events.map(ev => {
                        let badgeClass = 'chip-normal';
                        let icon = 'fa-check';
                        let statusLabel = 'Chưa cảnh báo';
                        if (ev.status === 'MOVING') {
                            statusLabel = 'Đang di chuyển';
                            icon = 'fa-arrow-right';
                        } else if (ev.status === 'CONFIRMED') {
                            badgeClass = 'chip-confirmed';
                            icon = 'fa-triangle-exclamation';
                            statusLabel = 'Cảnh báo AI';
                        } else if (ev.status === 'SUSPECTED') {
                            badgeClass = 'chip-suspected';
                            icon = 'fa-clock';
                            statusLabel = 'Nghi vấn';
                        }
                        return `
                            <div class="live-obj-chip ${badgeClass}">
                                <i class="fa-solid ${icon}"></i>
                                <span>Track #${ev.track_id}</span>
                                <span style="font-weight: 700;">${statusLabel}</span>
                                <span style="opacity: 0.8; font-size: 0.72rem;">(${Math.round(ev.overlap)}% giao ROI)</span>
                            </div>
                        `;
                    }).join('');
                } else if (chipsContainer && data.status === 'streaming') {
                    chipsContainer.textContent = 'Chưa phát hiện biển trong khung hình này.';
                }
            } catch (e) {}
        }

        function toggleEvalAcademicMetrics() {
            const body = document.getElementById('eval-academic-body');
            const icon = document.getElementById('eval-metrics-chevron');
            if (!body) return;
            const isHidden = (body.style.display === 'none');
            body.style.display = isHidden ? 'block' : 'none';
            byId('eval-toggle').setAttribute('aria-expanded', String(isHidden));
            if (icon) {
                icon.style.transform = isHidden ? 'rotate(180deg)' : 'rotate(0deg)';
            }
            if (isHidden) {
                loadEvaluationResults();
            }
        }

        async function testCurrentVideoFromRoi() {
            if (!currentVideo || !currentImage) {
                showToast('Chưa chọn video nào trong ROI Studio để test!', true);
                return;
            }
            if (hasRoiDraft() || !currentVideo.has_roi) {
                showToast('ROI chưa lưu. Hãy lưu vùng hoặc mở lại video để dùng vùng đã lưu.', true);
                return;
            }
            const video = currentVideo;
            const requestId = roiRequestId;
            try {
                const res = await fetch('/api/roi/config?video=' + encodeURIComponent(video.filename));
                if (!res.ok) throw new Error();
                const latest = await res.json();
                if (requestId !== roiRequestId || byId('tab-view-roi').style.display === 'none') return;
                if (hasRoiDraft() || byId('tab-view-roi').inert ||
                    latest.source_sha256 !== video.source_sha256 || latest.revision !== video.revision) {
                    showToast('Vùng ROI hoặc nguồn đã thay đổi. Hãy kiểm tra và mở lại video.', true);
                    return;
                }
            } catch {
                showToast('Không kiểm tra được ROI đã lưu. Hãy thử lại.', true);
                return;
            }
            switchMainTab('eval');
            setPlayerMode('ai');
            selectAndPlayVideo(video.filename);
        }

        async function startEvaluation(explicitMode = null, explicitVideo = null) {
            if (evalRunning) return;
            const user = currentUser;

            const modeSelect = document.getElementById('eval-mode-select');
            const videoSelect = document.getElementById('eval-video-select');
            
            let mode = explicitMode || (modeSelect ? modeSelect.value : 'batch');
            let videoName = explicitVideo || (videoSelect && mode === 'single' ? videoSelect.value : '');

            if (mode === 'single' && !videoName) {
                alert('Vui lòng chọn video để kiểm thử!');
                return;
            }

            setEvalRunningUI(true);
            evalLogOffset = 0;
            const consoleScreen = document.getElementById('eval-console-screen');
            if (consoleScreen) consoleScreen.textContent = `[${new Date().toLocaleTimeString()}] Bắt đầu tiến trình kiểm thử (${mode.toUpperCase()})...\n`;

            try {
                const res = await fetch('/api/eval/run', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ mode: mode, video: videoName })
                });
                if (sessionExpired(res, user)) {
                    setEvalRunningUI(false);
                    return;
                }
                const data = await res.json();
                if (!res.ok || !data.ok) {
                    alert('Lỗi: ' + (data.error || 'Không thể bắt đầu kiểm thử.'));
                    setEvalRunningUI(false);
                    return;
                }

                if (evalPollInterval) clearInterval(evalPollInterval);
                evalPollInterval = setInterval(pollEvalStatus, 600);
            } catch (e) {
                console.error('Lỗi gọi API /api/eval/run:', e);
                alert('Không thể kết nối đến máy chủ.');
                setEvalRunningUI(false);
            }
        }

        async function checkInitialEvalStatus() {
            try {
                const res = await fetch('/api/eval/status?since=0');
                if (!res.ok) return;
                const data = await res.json();
                if (data.status === 'running') {
                    setEvalRunningUI(true);
                    if (evalPollInterval) clearInterval(evalPollInterval);
                    evalPollInterval = setInterval(pollEvalStatus, 600);
                } else if (data.status === 'completed' && data.has_results) {
                    loadEvaluationResults();
                }
            } catch (e) {}
        }

        async function pollEvalStatus() {
            try {
                const res = await fetch(`/api/eval/status?since=${evalLogOffset}`);
                if (!res.ok) return;
                const data = await res.json();

                if (data.new_logs && data.new_logs.length > 0) {
                    const screen = document.getElementById('eval-console-screen');
                    if (screen) {
                        data.new_logs.forEach(l => {
                            screen.textContent += l + String.fromCharCode(10);
                        });
                        evalLogOffset = data.total_logs;
                        const autoscroll = document.getElementById('eval-autoscroll');
                        if (autoscroll && autoscroll.checked) {
                            screen.scrollTop = screen.scrollHeight;
                        }
                    }
                }

                const pct = Math.min(100, Math.max(0, data.percent || 0));
                const fill = document.getElementById('eval-progress-fill');
                if (fill) fill.style.width = pct + '%';
                const pctLabel = document.getElementById('eval-progress-pct');
                if (pctLabel) pctLabel.textContent = Math.round(pct) + '%';

                const metaLabel = document.getElementById('eval-progress-label');
                if (metaLabel) metaLabel.textContent = data.message || 'Đang thực thi...';

                const frameStat = document.getElementById('eval-stat-frame');
                if (frameStat) frameStat.textContent = `${data.current_frame} / ${data.total_frames}`;

                const fpsStat = document.getElementById('eval-stat-fps');
                if (fpsStat) fpsStat.textContent = `${data.fps || 0.0} FPS`;

                const timeStat = document.getElementById('eval-stat-time');
                if (timeStat) timeStat.textContent = `${data.elapsed_sec || 0.0}s`;

                if (data.status === 'completed') {
                    if (evalPollInterval) clearInterval(evalPollInterval);
                    evalPollInterval = null;
                    setEvalRunningUI(false);
                    updateStatusPill('completed');
                    showToast('Đã hoàn thành kiểm thử video thành công!', 'success');
                    loadEvaluationResults();
                } else if (data.status === 'error') {
                    if (evalPollInterval) clearInterval(evalPollInterval);
                    evalPollInterval = null;
                    setEvalRunningUI(false);
                    updateStatusPill('error');
                    alert('Lỗi kiểm thử: ' + (data.error || data.message));
                }
            } catch (e) {
                console.error('Lỗi polling:', e);
            }
        }

        function setEvalRunningUI(isRunning) {
            evalRunning = isRunning;
            byId('eval-mode-select').disabled = byId('eval-video-select').disabled = isRunning;
            byId('eval-progress').hidden = !isRunning;
            if (isRunning) {
                byId('eval-progress-label').textContent = 'Đang chuẩn bị đánh giá…';
                byId('eval-progress-fill').style.width = '0%';
                byId('eval-progress-pct').textContent = '0%';
            }
            const btnStart = document.getElementById('btn-start-eval');
            const iconStart = document.getElementById('btn-start-icon');
            const textStart = document.getElementById('btn-start-text');
            const dot = document.getElementById('console-live-dot');

            if (isRunning) {
                if (btnStart) btnStart.disabled = true;
                if (iconStart) iconStart.className = 'fa-solid fa-circle-notch fa-spin';
                if (textStart) textStart.textContent = 'Đang Chạy Kiểm Thử...';
                if (dot) dot.style.opacity = '1';
                updateStatusPill('running');
            } else {
                if (btnStart) btnStart.disabled = false;
                if (iconStart) iconStart.className = 'fa-solid fa-play';
                if (textStart) textStart.textContent = 'Chạy đánh giá';
                if (dot) dot.style.opacity = '0.4';
            }
        }

        function updateStatusPill(status) {
            const pill = document.getElementById('eval-status-pill');
            const dot = document.getElementById('eval-status-dot');
            const text = document.getElementById('eval-status-text');
            if (!pill || !dot || !text) return;

            if (status === 'running') {
                dot.style.color = '#38bdf8';
                text.textContent = 'Đang Thực Thi';
                pill.style.borderColor = 'rgba(56, 189, 248, 0.4)';
            } else if (status === 'completed') {
                dot.style.color = '#10b981';
                text.textContent = 'Đã Hoàn Thành';
                pill.style.borderColor = 'rgba(16, 185, 129, 0.4)';
            } else if (status === 'error') {
                dot.style.color = '#ef4444';
                text.textContent = 'Có Lỗi Xảy Ra';
                pill.style.borderColor = 'rgba(239, 68, 68, 0.4)';
            } else {
                dot.style.color = 'var(--text-dim)';
                text.textContent = 'Sẵn Sàng';
                pill.style.borderColor = 'var(--border)';
            }
        }

        function clearConsoleLog() {
            const screen = document.getElementById('eval-console-screen');
            if (screen) screen.textContent = '';
        }

        async function loadEvaluationResults() {
            try {
                const res = await fetch('/api/eval/results');
                if (!res.ok) return;
                const data = await res.json();
                if (data && (data.metrics_version_b_official || data.results || data.gt_eval)) {
                    renderEvaluationResults(data);
                }
            } catch (e) {
                console.error('Lỗi nạp kết quả kiểm thử:', e);
            }
        }

        function renderEvaluationResults(data) {
            const container = document.getElementById('eval-academic-body');
            if (!container) return;

            const isBatch = !!data.metrics_version_b_official;
            const meta = data.metadata || {};
            const origin = document.getElementById('eval-provenance');
            if (origin) {
                origin.textContent = meta.academic_disclosure ||
                    'Nguồn clip chưa được khai báo trong kết quả này.';
                if (Number.isFinite(meta.median_iou_threshold)) {
                    const threshold = meta.median_iou_threshold.toFixed(2).replace('.', ',');
                    origin.textContent += ` Ghép một-một theo IoU trung vị ≥ ${threshold}.`;
                }
            }
            const tsLabel = document.getElementById('results-timestamp');
            const summary = byId('eval-summary-body');
            summary.replaceChildren();
            byId('eval-summary').hidden = true;
            if (tsLabel) {
                const scope = isBatch ? (data.videos || []).length + ' video' : data.video;
                const version = meta.ground_truth_version === 'legacy' ? 'Đối chứng cũ' :
                    meta.ground_truth_version ? 'GT v' + meta.ground_truth_version : 'Kết quả';
                tsLabel.textContent = [version, scope, meta.generated_at].filter(Boolean).join(' · ');
            }

            const kpiGrid = document.getElementById('eval-kpi-grid');
            const tbody = document.getElementById('eval-gt-tbody');
            if (tbody) tbody.replaceChildren();
            function addResult(item, video) {
                const tr = document.createElement('tr');
                const tid = item.matched_track_id;
                const hasTrack = tid != null;
                const status = item.system_status || 'UNKNOWN';
                const badge = {CONFIRMED: 'confirmed', SUSPECTED: 'suspected'}[status] || 'dismissed';
                const result = item.eval_result;
                const label = {TP: 'TP', FP: 'FP', FN: 'FN (Bỏ sót)', TN: 'TN (Không báo)'}[result] || '—';
                const tag = label === '—' ? '' : 'eval-tag-' + result.toLowerCase();
                let note = item.scoring_note || (!hasTrack ? 'Không ghép được track.' : '');
                if (hasTrack && item.match_score != null && Number.isFinite(meta.median_iou_threshold)) {
                    note += ' IoU trung vị ' + item.match_score.toFixed(3).replace('.', ',') + '.';
                }
                const pct = (value, factor) => hasTrack && Number.isFinite(value)
                    ? (value * factor).toFixed(1) + '%' : '—';
                tr.innerHTML = `
                    <td>${escapeHtml(video)}</td>
                    <td style="text-align:center">${hasTrack ? '#' + escapeHtml(tid) : '—'}</td>
                    <td class="crop-cell" style="text-align:center">—</td>
                    <td>${escapeHtml(item.description)}<br><small>${escapeHtml(item.object_id)}</small></td>
                    <td>${hasTrack ? escapeHtml(item.total_detections) : '—'}</td>
                    <td>${pct(item.avg_conf, 100)}</td>
                    <td>${pct(item.avg_overlap, 1)}</td>
                    <td><span class="badge badge-${badge}">${escapeHtml(status)}</span></td>
                    <td><strong>${escapeHtml(item.gt_label)}</strong> · ${escapeHtml(item.justification)}
                        <br><small>${escapeHtml(note)}</small></td>
                    <td><span class="${tag}">${label}</span></td>
                `;
                if (hasTrack && item.best_crop_path) {
                    const path = item.best_crop_path.replaceAll(String.fromCharCode(92), '/');
                    const url = '/' + (path.startsWith('/') ? path.slice(1) : path);
                    const img = document.createElement('img');
                    img.className = 'eval-crop-thumb';
                    img.src = url;
                    img.alt = 'Track #' + tid;
                    img.onclick = () => openModal(url);
                    tr.querySelector('.crop-cell').replaceChildren(img);
                }
                tbody.appendChild(tr);
            }

            const formatRate = (value, digits = 2) => Number.isFinite(value)
                ? (value * 100).toFixed(digits) + '%' : 'N/A';
            const interval = bounds => bounds && bounds.every(Number.isFinite)
                ? bounds.map(v => formatRate(v, 1)).join(' – ') : 'N/A';

            if (isBatch) {
                const mb = data.metrics_version_b_official;
                const addSummary = (name, m) => {
                    const tr = document.createElement('tr');
                    for (const val of [name, m.total_ground_truth_objects, m.true_positives, m.false_positives,
                            m.false_negatives, m.true_negatives, formatRate(m.precision), formatRate(m.recall), formatRate(m.f1_score)]) {
                        const td = document.createElement('td');
                        td.textContent = val;
                        tr.append(td);
                    }
                    summary.append(tr);
                };
                for (const video of data.videos || []) {
                    if (video.metrics) addSummary(video.video_path.split('/').pop(), video.metrics);
                }
                if (summary.childElementCount) {
                    addSummary('Tổng', mb);
                    byId('eval-summary').hidden = false;
                }
                if (origin && mb.evaluation_row_count != null) {
                    origin.textContent += ` ${mb.total_ground_truth_objects} nhãn · ${mb.total_tracks} track · `
                        + `${mb.evaluation_row_count} dòng đối chiếu · ${mb.unmatched_tn_count} TN không ghép được track.`;
                }
                const fpsRange = `${mb.pipeline_throughput_fps_min} – ${mb.pipeline_throughput_fps_max} FPS`;

                if (kpiGrid) {
                    kpiGrid.innerHTML = `
                        <div class="stat-card">
                            <div class="stat-icon" style="background: rgba(16, 185, 129, 0.15); color: var(--success);"><i class="fa-solid fa-bullseye"></i></div>
                            <div class="stat-label">System Precision</div>
                            <div class="stat-value" style="color: var(--success);">${formatRate(mb.precision)}</div>
                            <div class="stat-sub">Wilson 95% CI: ${interval(mb.precision_wilson_95_ci)}</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-icon" style="background: rgba(59, 130, 246, 0.15); color: var(--primary);"><i class="fa-solid fa-magnifying-glass-chart"></i></div>
                            <div class="stat-label">System Recall</div>
                            <div class="stat-value" style="color: var(--primary);">${formatRate(mb.recall)}</div>
                            <div class="stat-sub">Wilson 95% CI: ${interval(mb.recall_wilson_95_ci)}</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-icon" style="background: rgba(139, 92, 246, 0.15); color: var(--purple);"><i class="fa-solid fa-scale-balanced"></i></div>
                            <div class="stat-label">System F1-Score</div>
                            <div class="stat-value" style="color: var(--purple);">${formatRate(mb.f1_score)}</div>
                            <div class="stat-sub">Theo đối tượng</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-icon" style="background: rgba(245, 158, 11, 0.15); color: var(--warning);"><i class="fa-solid fa-bolt"></i></div>
                            <div class="stat-label">Xử lý không khóa nhịp</div>
                            <div class="stat-value" style="color: var(--warning); font-size: 1.55rem;">${fpsRange}</div>
                            <div class="stat-sub">Tần suất AI: ${Number.isFinite(mb.inference_hz_min) && Number.isFinite(mb.inference_hz_max)
                                ? `${mb.inference_hz_min} – ${mb.inference_hz_max} Hz`
                                : (mb.estimated_inference_rate_hz ? 'ước tính ' + mb.estimated_inference_rate_hz : 'N/A')}</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-icon" style="background: rgba(148, 163, 184, 0.15); color: var(--text-muted);"><i class="fa-solid fa-table-cells"></i></div>
                            <div class="stat-label">Ma Trận Nhầm Lẫn</div>
                            <div class="stat-value" style="font-size: 1.35rem; color: #38bdf8;">TP:${mb.true_positives} | FP:${mb.false_positives}</div>
                            <div class="stat-sub">FN:${mb.false_negatives} | TN:${mb.true_negatives}</div>
                        </div>
                    `;
                }

                if (tbody && mb.item_evaluations) {
                    tbody.innerHTML = '';
                    mb.item_evaluations.forEach(item => addResult(item, item.video_id));
                }
            } else {
                const r = data.results || {};
                const gt = data.gt_eval;
                const hasLabels = !!(gt && gt.items && gt.items.length);
                if (origin && hasLabels) {
                    origin.textContent += ` ${gt.total_ground_truth_objects} nhãn · Precision ${formatRate(gt.precision)} · Recall ${formatRate(gt.recall)} · F1 ${formatRate(gt.f1_score)}`;
                }
                if (tbody && !hasLabels) {
                    tbody.innerHTML = '<tr><td colspan="10">Chưa có nhãn đối chiếu cho tệp này. Không tính TP, FP, FN, TN.</td></tr>';
                }
                const fps = r.avg_fps ? r.avg_fps.toFixed(1) : 'N/A';
                const lat = r.latency_stats ? r.latency_stats.tracker_p50_ms : 'N/A';

                if (kpiGrid) {
                    kpiGrid.innerHTML = `
                        <div class="stat-card">
                            <div class="stat-icon" style="background: rgba(59, 130, 246, 0.15); color: var(--primary);"><i class="fa-solid fa-video"></i></div>
                            <div class="stat-label">Video Kiểm Thử</div>
                            <div class="stat-value" style="font-size: 1.25rem; color: #38bdf8;">${escapeHtml(data.video || 'Một video')}</div>
                            <div class="stat-sub">${r.total_frames || 0} frames (${(r.duration_sec || 0).toFixed(1)}s)</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-icon" style="background: rgba(239, 68, 68, 0.15); color: var(--danger);"><i class="fa-solid fa-triangle-exclamation"></i></div>
                            <div class="stat-label">Cảnh báo từ AI</div>
                            <div class="stat-value" style="color: var(--danger);">${r.confirmed_count || 0}</div>
                            <div class="stat-sub">Nghi vấn: ${r.suspected_count || 0} | Bình thường: ${r.normal_count || 0}</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-icon" style="background: rgba(245, 158, 11, 0.15); color: var(--warning);"><i class="fa-solid fa-bolt"></i></div>
                            <div class="stat-label">Xử lý không khóa nhịp</div>
                            <div class="stat-value" style="color: var(--warning);">${fps} FPS</div>
                            <div class="stat-sub">Nguồn ${r.video_timing?.fps_estimated ? '~' : ''}${r.video_timing?.source_fps ?? '–'} FPS · AI ${Number.isFinite(r.inference_hz) ? r.inference_hz.toFixed(2) : '–'} Hz · p50 ${lat} ms</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-icon" style="background: rgba(16, 185, 129, 0.15); color: var(--success);"><i class="fa-solid fa-chart-line"></i></div>
                            <div class="stat-label">Đối Chiếu Ground Truth</div>
                            <div class="stat-value" style="font-size: 1.25rem; color: var(--success);">${hasLabels ? `TP: ${gt.tp} | FP: ${gt.fp}` : 'Chưa có nhãn'}</div>
                            <div class="stat-sub">${hasLabels ? `FN: ${gt.fn} | TN: ${gt.tn}` : 'Không chấm điểm'}</div>
                        </div>
                    `;
                }

                if (tbody && hasLabels) {
                    tbody.innerHTML = '';
                    gt.items.forEach(item => addResult(item, data.video));
                }
            }
        }

        // Khởi động trang web dựa theo tham số URL (?tab=roi hoặc ?tab=eval)
        async function initAppOnLoad() {
            await fetchCurrentUser();
            const urlParams = new URLSearchParams(window.location.search);
            const tabParam = urlParams.get('tab');
            if (tabParam === 'roi') {
                switchMainTab('roi');
            } else if (tabParam === 'eval') {
                switchMainTab('eval');
            } else {
                loadData();
            }
            if (!currentUser) {
                openLoginModal();
            }
        }

        if (document.readyState === 'loading') {
            window.addEventListener('DOMContentLoaded', initAppOnLoad);
        } else {
            initAppOnLoad();
        }
    </script>
</body>
</html>
"""

# Nhúng tài nguyên cục bộ một lần. Dashboard vẫn hoạt động khi máy trình diễn ngoại tuyến.
UPLOAD_CONTROLS = """
<div class="video-upload" hidden>
    <div class="upload-row">
        <button type="button" class="upload-choose" onclick="uploadPicker.click()">
            <span aria-hidden="true">＋</span> Thêm video
        </button>
        <span class="upload-limit">MP4 · ≤ __MAX_MIB__ MiB</span>
    </div>
    <progress value="0" max="100" aria-label="Tiến độ tải video" hidden></progress>
    <span class="upload-status" role="status"></span>
    <button type="button" class="link-button upload-cancel" onclick="pendingUpload?.abort()" hidden>Hủy tải</button>
    <button type="button" class="link-button upload-open" hidden>Mở trong ROI Studio →</button>
</div>
"""
HTML_TEMPLATE = HTML_TEMPLATE.replace(
    "__UPLOAD_CONTROLS__", UPLOAD_CONTROLS
).replace("__MAX_MIB__", str(MAX_MIB)).replace(
    "__UPLOAD_SCRIPT__", Path(__file__).with_name("upload.js").read_text(encoding="utf-8")
).replace(
    "__MAX_DISMISS_REASON__", str(MAX_DISMISS_REASON)
).replace(
    "__DASHBOARD_STYLE__", Path(__file__).with_name("dashboard.css").read_text(encoding="utf-8")
).replace(
    "__REVIEW_SCRIPT__", Path(__file__).with_name("review.js").read_text(encoding="utf-8")
)


# ==============================================================================
# BỘ TRỢ GIÚP QUẢN LÝ & XỬ LÝ KHUNG HÌNH CHO STUDIO CẤU HÌNH VỈA HÈ (ROI STUDIO)
# ==============================================================================
VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".flv", ".wmv"}


def _video_path(name):
    if not isinstance(name, str) or not name or "\x00" in name or name != os.path.basename(name):
        raise ROIError("Tên video không hợp lệ.")
    if Path(name).suffix.lower() in VIDEO_EXTENSIONS and not name.startswith("."):
        for folder in (VIDEO_DIR, UPLOAD_DIR):
            path = folder / name
            if (path.is_file() and path.resolve().parent == folder.resolve()
                    and path.resolve().is_relative_to(VIDEO_DIR.resolve())):
                return path.resolve()
    raise ROIError("Không tìm thấy video trong thư mục data/videos.")


def get_roi_videos_list():
    """Liệt kê video mẫu và các tệp đã tải lên, bỏ qua tệp đang ghi."""
    videos = []
    names = {p.name for folder in (VIDEO_DIR, UPLOAD_DIR) if folder.is_dir()
             for p in folder.iterdir() if p.suffix.lower() in VIDEO_EXTENSIONS and not p.name.startswith(".")}
    for fname in sorted(names):
        try:
            fpath = str(_video_path(fname))
        except (ROIError, OSError):
            continue
        try:
            size_mb = round(os.path.getsize(fpath) / (1024 * 1024), 2)
        except Exception:
            size_mb = 0

        w, h, fps, total_frames = 1280, 720, 0.0, 0
        cap = None
        try:
            cap = cv2.VideoCapture(fpath)
            vw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            vh = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            raw_fps = cap.get(cv2.CAP_PROP_FPS)
            vfps = round(raw_fps, 2) if raw_fps and math.isfinite(raw_fps) and raw_fps > 0 else 0.0
            vframes = frame_count(cap)
            if vw > 0 and vh > 0:
                w, h, fps, total_frames = vw, vh, vfps, vframes
        except (ValueError, OverflowError, cv2.error):
            pass
        finally:
            if cap is not None:
                cap.release()

        base_name = os.path.splitext(fname)[0]
        clean_name = base_name.replace(" ", "_").replace(",", "").replace("-", "_")

        info = get_roi_config(fname, preview=True)
        polygons = info.get("polygons", [])

        videos.append({
            "filename": fname,
            "clean_id": clean_name,
            "size_mb": size_mb,
            "width": w,
            "height": h,
            "fps": fps,
            "total_frames": total_frames,
            "has_roi": bool(polygons),
            "config_filename": info.get("config_path"),
            "regions_count": len(polygons),
            "points_count": sum(map(len, polygons)),
            "created_at": info.get("created_at", "")
        })

    return videos


def _first_frame(path):
    cap = cv2.VideoCapture(str(path))
    try:
        ok, frame = cap.read()
        if not ok or frame is None:
            raise ROIError("Không đọc được khung đầu video.")
        return frame
    finally:
        cap.release()


def get_roi_config(video_name: str, *, preview=False) -> dict:
    """Danh sách, trình vẽ và monitor cùng nhận dạng theo nội dung tệp."""
    try:
        source = FileROI.open(_video_path(video_name), preview=preview)
        pending = not preview and db is not None and reconcile_roi_audits(db, source.digest)
        target, version, camera, manager = source.editor()
        polygons = manager.polygons if manager else []
        return dict(
            camera_id=camera, source_sha256=source.digest, revision=version,
            audit_pending=pending,
            config_path=str(Path(manager.config_path if manager else target).relative_to("configs")),
            created_at=manager.created_at if manager else "",
            polygon_points=polygons[0] if polygons else [],
            has_existing=bool(polygons), polygons=polygons,
            total_regions=len(polygons), total_points=sum(map(len, polygons)),
            resolution=dict(width=manager.orig_width, height=manager.orig_height) if manager else None,
        )
    except (ROIError, OSError) as exc:
        return dict(has_existing=False, polygons=[], error=str(exc))


def save_roi_config(data: dict, *, actor=None, client_ip="") -> dict:
    """Chỉ lưu cho khung vừa mở, từ chối bản sửa trên video hoặc ROI đã cũ."""
    try:
        if not isinstance(data, dict):
            raise ROIError("Thiếu dữ liệu ROI.")
        source = FileROI.open(_video_path(data.get("video")))
        if data.get("source_sha256") != source.digest:
            raise ROIConflict("Nguồn video đã thay đổi. Hãy mở lại video trước khi lưu.")
        target, version, camera, _ = source.editor()
        if data.get("revision") != version:
            raise ROIConflict("ROI đã thay đổi. Hãy mở lại video trước khi lưu.")
        res = data.get("resolution")
        if not isinstance(res, dict):
            raise ROIError("Thiếu kích thước khung hình.")
        width, height = res.get("width"), res.get("height")
        if _first_frame(source.source).shape[:2] != (height, width):
            raise ROIError("Kích thước ROI không khớp khung hình gốc.")
        audit = ROISaveAudit(db, actor, client_ip, data["video"]) if actor is not None else None
        saved = write_roi(target, data.get("polygons"), width, height, camera,
                          source_sha256=source.digest, expected_revision=version, audit=audit)
        return dict(ok=True, config_filename=str(target.relative_to("configs")),
                    audit_pending=audit.pending if audit else False,
                    revision=saved["revision"], total_regions=saved["total_regions"],
                    total_points=saved["total_points"], video=data["video"])
    except AuditPending:
        return dict(ok=False, audit_pending=True, error="Chưa lưu thay đổi. Chọn lại video để đối soát nhật ký ROI.")
    except sqlite3.Error:
        return dict(ok=False, storage_error=True, error="Chưa ghi được yêu cầu lưu vào cơ sở dữ liệu. Vùng cũ được giữ nguyên.")
    except ROIConflict as exc:
        return dict(ok=False, conflict=True, error=str(exc))
    except (ROIError, cv2.error) as exc:
        return dict(ok=False, error=str(exc))
    except OSError:
        return dict(ok=False, storage_error=True, error="Lỗi đọc hoặc ghi ROI. Hãy kiểm tra quyền và dung lượng.")


# Tiến trình đánh giá video
_EVAL_LOCK = threading.Lock()
_EVAL_STATE = {
    "status": "idle",       # "idle", "running", "completed", "error"
    "mode": "batch",        # batch (v1.1), legacy (v2.0), single
    "video_name": "",
    "current_frame": 0,
    "total_frames": 0,
    "fps": 0.0,
    "percent": 0.0,
    "elapsed_sec": 0.0,
    "message": "Sẵn sàng",
    "logs": [],
    "results": None,
    "error": None
}


class WebEvalLogger:
    """Thu thập dòng log streaming từ pipeline đánh giá đưa vào bộ nhớ đệm web."""
    def write(self, msg):
        if not msg:
            return
        try:
            sys.stdout.write(msg)
            sys.stdout.flush()
        except Exception:
            pass
        
        lines = msg.splitlines(keepends=False)
        with _EVAL_LOCK:
            for l in lines:
                if l.strip():
                    _EVAL_STATE["logs"].append(l)
            if len(_EVAL_STATE["logs"]) > 2500:
                _EVAL_STATE["logs"] = _EVAL_STATE["logs"][-2000:]

    def flush(self):
        try:
            sys.stdout.flush()
        except Exception:
            pass


EVAL_RUNS = Path("artifacts/runs/evaluation")
EVAL_SNAPSHOT = Path("artifacts/evaluation/gt_v1_1/verified")


def latest_batch_result(*, cfg=None):
    """A legacy, partial or single-video run must not replace the six-clip default."""
    if cfg is not None:
        try:
            digest = model_sha256(resolve_model_path(cfg))
        except (ConfigError, OSError):
            return None
    for folder in [*sorted(EVAL_RUNS.glob("web-batch-*"), reverse=True), EVAL_SNAPSHOT]:
        if not (folder / "COMPLETE").is_file():
            continue
        try:
            result = json.loads((folder / "system_eval_results.json").read_text(encoding="utf-8"))
            from frozen_gt import VERSION, LABEL_SHA256
            from evaluation.scoring import SCORING_PROTOCOL
            meta = result.get("metadata") if isinstance(result, dict) else None
            if cfg is not None and isinstance(meta, dict):
                run = result.get("configuration")
                hashes = result.get("integrity_hashes")
                if (not isinstance(run, dict) or not isinstance(hashes, dict)
                        or hashes.get(run.get("model")) != digest):
                    continue
            if (isinstance(meta, dict) and meta.get("ground_truth_version") == VERSION
                    and meta.get("ground_truth_sha256") == LABEL_SHA256
                    and meta.get("scoring_protocol") == SCORING_PROTOCOL
                    and meta.get("evaluation_mode") == "batch"
                    and len(result.get("videos", [])) == 6):
                return result
        except (OSError, ValueError, TypeError):
            continue
    return None


def _eval_worker_func(mode: str, video_name: str):
    """Lưu riêng từng lần chạy. Chỉ công bố kết quả đã hoàn tất."""
    logger = WebEvalLogger()
    t_start = time.time()

    def _batch_cb(pct, vid_label, f_idx, f_total, fps_val):
        with _EVAL_LOCK:
            _EVAL_STATE["percent"] = pct
            _EVAL_STATE["current_frame"] = f_idx
            _EVAL_STATE["total_frames"] = f_total
            _EVAL_STATE["fps"] = fps_val
            _EVAL_STATE["elapsed_sec"] = time.time() - t_start
            _EVAL_STATE["message"] = f"Đang đánh giá {vid_label}: {f_idx}/{f_total} frames ({fps_val} FPS)"

    def _single_cb(f_idx, f_total, fps_val):
        with _EVAL_LOCK:
            pct = min(100, int(f_idx / f_total * 100)) if f_total else 0
            _EVAL_STATE["percent"] = pct
            _EVAL_STATE["current_frame"] = f_idx
            _EVAL_STATE["total_frames"] = f_total
            _EVAL_STATE["fps"] = fps_val
            _EVAL_STATE["elapsed_sec"] = time.time() - t_start
            _EVAL_STATE["message"] = f"Đang xử lý {video_name}: {f_idx}/{f_total} frames ({fps_val} FPS)"

    try:
        from evaluation import evaluate_videos as ev
        EVAL_RUNS.mkdir(parents=True, exist_ok=True)
        prefix = f"web-{mode}-{time.time_ns()}-"
        folder = Path(mkdtemp(prefix=prefix, dir=EVAL_RUNS)).absolute().relative_to(Path.cwd())
        if mode in ("batch", "legacy"):
            with _EVAL_LOCK:
                _EVAL_STATE["message"] = "Đang kiểm tra video, ROI và nhãn đối chiếu…"
            res = ev.run_full_evaluation(progress_callback=_batch_cb, custom_logger=logger,
                                         cfg=dashboard_settings(), out_dir=folder, legacy=mode == "legacy")
            message = f"Đã đánh giá {len(res['videos'])} video mô phỏng có nhãn."
        else:
            res = ev.run_single_video_eval_named(video_name, progress_callback=_single_cb, custom_logger=logger,
                                                  cfg=dashboard_settings(), crop_dir=str(folder / "video_eval_crops"))
            if "error" in res:
                raise ValueError(res["error"])
            res["metadata"]["generated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            (folder / "system_eval_results.json").write_text(
                json.dumps(res, ensure_ascii=False, allow_nan=False), encoding="utf-8")
            message = f"Đã đánh giá {video_name}."
        (folder / "COMPLETE").touch(exist_ok=False)
        with _EVAL_LOCK:
            _EVAL_STATE.update(results=res, status="completed", percent=100.0,
                               elapsed_sec=time.time() - t_start, message=message)
            _EVAL_STATE["logs"].append(f"[{time.strftime('%H:%M:%S')}] {message}")
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        with _EVAL_LOCK:
            _EVAL_STATE["status"] = "error"
            _EVAL_STATE["error"] = str(e)
            _EVAL_STATE["message"] = f"Lỗi thực thi: {e}"
            _EVAL_STATE["logs"].append(f"[EXCEPTION] {e}\n{tb}")


# ==============================================================================
# HỆ THỐNG TRUYỀN PHÁT LUỒNG VIDEO AI TRỰC TIẾP (LIVE AI STREAMING SERVER)
# ==============================================================================
_STREAM_LOCK = threading.Lock()
_ACTIVE_STREAM_TOKENS = {}
_STREAM_TELEMETRY = {}


def _player_tab_key(session_id):
    sid = re.sub(r"[^a-zA-Z0-9_-]", "", str(session_id or ""))[:32]
    return f"sid:{sid}" if sid else None


# Giữ kết quả cuối đủ lâu cho lần thăm dò sau khi MJPEG đóng, không giữ ảnh hoặc tracker.
_RECENT_STREAMS = {}
_RECENT_LIMIT = 64
_RECENT_SECONDS = 30


class _StreamSession:
    """Một yêu cầu MJPEG. Các yêu cầu trùng tên video hoặc token vẫn có chủ sở hữu riêng."""

    def __init__(self, video_name, token, session_id):
        self.name = video_name
        self.tab = _player_tab_key(session_id)
        self.key = self.tab or f"vid:{video_name}:{token}"
        self.info = {"status": "starting", "token": token, "video": video_name,
                     "current_frame": 0, "total_frames": 0, "fps": 0.0,
                     "objects_count": 0, "violations_count": 0, "events": []}

    def start(self):
        with _STREAM_LOCK:
            previous = _ACTIVE_STREAM_TOKENS.get(self.key)
            if previous is not None:
                previous._retire()
            _RECENT_STREAMS.pop(self.tab, None)
            _ACTIVE_STREAM_TOKENS[self.key] = self
            _STREAM_TELEMETRY[self.name] = self.info

    def current(self):
        with _STREAM_LOCK:
            return _ACTIVE_STREAM_TOKENS.get(self.key) is self

    def publish(self, info):
        with _STREAM_LOCK:
            if _ACTIVE_STREAM_TOKENS.get(self.key) is self:
                self.info = info
                _STREAM_TELEMETRY[self.name] = info

    def _retire(self, **details):
        # Gọi khi đang giữ _STREAM_LOCK. Máy khách cũ không gửi sid vẫn tra theo tên.
        del _ACTIVE_STREAM_TOKENS[self.key]
        self.info = dict(self.info, status="stopped", **details)
        _STREAM_TELEMETRY[self.name] = next(
            (s.info for s in _ACTIVE_STREAM_TOKENS.values() if s.name == self.name), self.info
        )

    def finish(self, **details):
        with _STREAM_LOCK:
            if _ACTIVE_STREAM_TOKENS.get(self.key) is not self:
                return False
            self._retire(**details)
            if self.tab:
                if len(_RECENT_STREAMS) >= _RECENT_LIMIT:
                    _RECENT_STREAMS.pop(next(iter(_RECENT_STREAMS)))
                _RECENT_STREAMS[self.tab] = (time.monotonic() + _RECENT_SECONDS, self.info)
            return True


def _stream_snapshot(name, tab):
    with _STREAM_LOCK:
        if not tab:
            return _STREAM_TELEMETRY.get(name)
        active = _ACTIVE_STREAM_TOKENS.get(tab)
        if active is not None:
            return active.info if active.name == name else None
        recent = _RECENT_STREAMS.get(tab)
        if recent is not None:
            expires, info = recent
            if time.monotonic() >= expires:
                _RECENT_STREAMS.pop(tab, None)
            elif info["video"] == name:
                return info
        return None


def evidence_problem(layer, reason):
    name = {"full": "Ảnh có lớp phủ", "raw": "Ảnh gốc", "crop": "Ảnh cắt"}.get(layer, "Bằng chứng")
    issue = {
        "FILE_MISSING": "bị thiếu",
        "FILE_UNREADABLE": "không đọc được",
        "NO_HASH_RECORDED": "chưa có SHA-256 đối chiếu",
        "HASH_MISMATCH_TAMPERED": "không khớp SHA-256",
    }.get(reason, "chưa xác minh được")
    return f"{name} {issue}. Cần kiểm tra hoặc bổ sung bằng chứng."


class DashboardHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Giảm thiểu log rác ra console
        pass

    def serve_video_file(self, file_path):
        """Phục vụ file video mp4 hỗ trợ HTTP 206 Partial Content (Range header) cho HTML5 player."""
        if not os.path.isfile(file_path):
            self.send_response(404)
            self.end_headers()
            return

        file_size = os.path.getsize(file_path)
        range_header = self.headers.get("Range")
        if range_header:
            range_match = re.match(r"bytes=(\d+)-(\d*)", range_header)
            if range_match:
                start = int(range_match.group(1))
                end = min(int(range_match.group(2)) if range_match.group(2) else file_size - 1, file_size - 1)
                if start > end or start >= file_size:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{file_size}")
                    self.end_headers()
                    return
                length = end - start + 1
                self.send_response(206)
                self.send_header("Content-Type", "video/mp4")
                self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
                self.send_header("Content-Length", str(length))
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                try:
                    with open(file_path, "rb") as f:
                        f.seek(start)
                        remaining = length
                        while remaining > 0:
                            chunk = f.read(min(65536, remaining))
                            if not chunk:
                                break
                            self.wfile.write(chunk)
                            remaining -= len(chunk)
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass
                return

        self.send_response(200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Content-Length", str(file_size))
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()
        try:
            with open(file_path, "rb") as f:
                while chunk := f.read(65536):
                    self.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass

    def stream_ai_video(self, video_name, token, overlay=True, session_id=None, force_save=False, cfg=None, *, save_evidence=True):
        """Truyền phát trực tiếp luồng video AI (MJPEG Stream) kèm nhận diện YOLO & bám vết ByteTrack."""
        try:
            video_path = str(_video_path(video_name))
        except (ROIError, OSError):
            self.send_error(404, "Video unavailable")
            return
        session = _StreamSession(video_name, token, session_id)
        cap = None
        response_started = False
        video_error = warning = ""
        frame_idx = total_frames = 0
        frames_processed = inference_count = 0
        started_at = None
        error_code = 503
        error_message = "AI stream unavailable"
        try:
            session.start()
            try:
                roi_manager = resolve_roi(video_path)
            except (ROIError, OSError):
                if save_evidence:
                    error_code = 422
                    error_message = "Missing or mismatched ROI. Open ROI Studio or view original video."
                    raise VideoReadError("Chưa có ROI đúng nguồn. Mở ROI Studio hoặc xem Video Gốc.")
                # Khách vẫn xem được toàn khung, không xét vùng và không tạo hồ sơ.
                roi_manager = ROIManager("", data={})

            cfg = cfg if cfg is not None else dashboard_settings()
            frame_skip = cfg["performance"]["frame_skip"]
            stream_model = resolve_model_path(cfg)
            if not session.current():
                return
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise VideoReadError("Không mở được nguồn video. Kiểm tra tệp và bộ giải mã.")
            video = VideoFile(cap)
            fps_source = video.fps
            total_frames = video.expected
            frame_delay = 1.0 / fps_source
            warning = video.sampling_warning(frame_skip, cfg["temporal"]["max_observation_gap_seconds"])
            if video.fps_estimated:
                warning = ("FPS nguồn không hợp lệ, đang ước lượng 24 FPS. " + warning).strip()

            from evidence.recorder import EvidenceRecorder
            from utils.visualizer import visible_detections
            from tracking import TrackState
            from utils import (
                FPSTracker,
                draw_detection,
                build_tracker_from_settings,
                build_checker_from_settings,
                build_verifier_from_settings,
            )

            camera_clean_id = roi_manager.camera_id or os.path.splitext(video_name)[0]
            checker = build_checker_from_settings(cfg)
            # Đồng bộ logic FPS hiệu dụng với main.py và evaluate_videos.py (fps_source / (frame_skip + 1))
            effective_fps = fps_source / (frame_skip + 1)
            verifier = build_verifier_from_settings(cfg, source_fps=effective_fps)
            fps_tracker = FPSTracker(alpha=0.15)
            # Khởi tạo ObjectTracker riêng cho mỗi luồng stream (tuân thủ Ultralytics thread-safety, tránh trộn trạng thái Kalman)
            tracker = build_tracker_from_settings(
                cfg,
                model_path=stream_model,
                roi_polygons=roi_manager.polygons,
                allow_roi_crop=roi_manager.has_resolution,
                effective_fps=effective_fps,
            )
            evidence_saver = build_evidence_from_settings(cfg) if save_evidence else None

            roi_validated = False
            last_results = []
            playback_round = 1
            previous_alerts = 0
            recorder = EvidenceRecorder(db, evidence_saver, camera_clean_id, force_save=force_save) if save_evidence else None

            started_at = time.perf_counter()
            while session.current():
                t_start = time.perf_counter()
                ret, frame = video.read()
                if not ret:
                    # Chỉ tua khi đã giải mã đủ một lượt có số khung kiểm chứng được.
                    if not video.count_verified:
                        warning = (warning + " Chưa xác minh được tổng số khung. Đã dừng sau một lượt.").strip()
                        break
                    video.rewind()
                    playback_round += 1
                    previous_alerts = verifier.alert_count
                    verifier.reset()
                    tracker.reset()
                    if recorder is not None:
                        recorder.reset_views()
                    ret, frame = video.read()

                frame_idx = video.decoded
                frames_processed += 1  # Không đặt lại khi tua video.
                fh, fw = frame.shape[:2]
                if not roi_validated:
                    if roi_manager.polygons:
                        roi_manager.validate_resolution(fw, fh)
                    tracker.set_roi_polygons(roi_manager.polygons)
                    roi_validated = True

                clean_frame = frame.copy()
                curr_fps = fps_tracker.update()
                is_infer = (frame_skip <= 0) or (frame_idx % (frame_skip + 1) == 1)

                info = None
                if is_infer:
                    # Kỹ thuật 1 & 3: Hysteresis Thresholding & Spatial Adaptive Thresholding theo ROI
                    tracked_objs = tracker.track(frame, roi_polygons=roi_manager.polygons)
                    inference_count += 1
                    sim_ts = video.timestamp
                    last_results = verifier.process_frame(
                        tracked_objs, checker, roi_manager.polygons, current_timestamp=sim_ts,
                        defer_alerts=True, **recheck_options(tracker, clean_frame),
                    )

                    if not session.current():
                        break
                    last_results = visible_detections(last_results)
                    if recorder is not None:
                        recorder.observe(last_results, clean_frame, sim_ts)
                    events = []
                    for obj in last_results:
                        tid = obj["track_id"]
                        stat = obj["temporal_status"]
                        sp = obj["spatial_res"]
                        box = obj["box"]
                        is_mov = obj.get("is_moving", False)

                        if stat == TrackState.CONFIRMED:
                            events.append({"track_id": tid, "status": "CONFIRMED", "overlap": sp["overlap_pct"]})

                            # Chế độ khách chỉ phát hình, không tạo ảnh hoặc ghi hồ sơ.
                            if obj.get("is_new_alert", False):
                                if recorder is None:
                                    # Không cần thử lưu lại cảnh báo trong phiên chỉ xem.
                                    verifier.finish_alert(tid, True)
                                else:
                                    base_roi_frame = clean_frame.copy()
                                    roi_manager.draw_overlay(base_roi_frame, alpha=0.25)
                                    if not session.current():
                                        return
                                    if self._get_current_user() is None:
                                        raise VideoReadError("Phiên đăng nhập không còn hiệu lực. Đã dừng trước khi lưu hồ sơ.")
                                    delivered = recorder.record(obj, clean_frame, base_roi_frame)
                                    verifier.finish_alert(tid, delivered)
                        elif is_mov or stat == TrackState.MOVING:
                            # Kỹ thuật 2: Đang di chuyển (xe cộ / người bê biển) -> Loại trừ khỏi vi phạm
                            reason = obj.get("suspect_reason", "DI CHUYEN")
                            events.append({"track_id": tid, "status": "MOVING", "overlap": sp["overlap_pct"], "reason": reason})
                        elif stat == TrackState.SUSPECTED:
                            events.append({"track_id": tid, "status": "SUSPECTED", "overlap": sp["overlap_pct"]})
                        else:
                            events.append({"track_id": tid, "status": "NORMAL", "overlap": sp["overlap_pct"]})

                    info = {
                        "status": "streaming",
                        "token": token,
                        "video": video_name,
                        "current_frame": frame_idx,
                        "total_frames": total_frames,
                        "source_fps": fps_source,
                        "fps_estimated": video.fps_estimated,
                        "sync_playback": True,
                        "video_warning": warning,
                        "roi_crop_active": tracker.last_roi_crop is not None,
                        "roi_recheck_active": getattr(tracker, "enable_roi_recheck", False) is True,
                        "roi_recheck_failed": getattr(tracker, "roi_recheck_failed", False) is True,
                        "roi_recheck_calls": tracker.roi_recheck_calls if cfg["enhancements"]["roi_recheck"]["enabled"] else 0,
                        "roi_ready": bool(roi_manager.polygons),
                        "fps": round(curr_fps, 1),
                        "objects_count": len(last_results),
                        "playback_round": playback_round,
                        "round_alerts": verifier.alert_count - previous_alerts,
                        "active_confirmed_count": sum(e["status"] == "CONFIRMED" for e in events),
                        "saving_enabled": recorder is not None,
                        "violations_count": verifier.alert_count,
                        "saved_new_count": recorder.saved_count if recorder else 0,
                        "dup_skipped_count": recorder.duplicate_count if recorder else 0,
                        "save_error_count": recorder.failed_count if recorder else 0,
                        "events": events[:8]
                    }

                if overlay:
                    roi_manager.draw_overlay(frame, alpha=0.25)
                    for obj in last_results:
                        box = obj["box"]
                        tid = obj["track_id"]
                        stat = obj["temporal_status"]
                        sp = obj["spatial_res"]
                        ov_pct = sp["overlap_pct"]
                        is_mov = obj.get("is_moving", False)

                        if stat == TrackState.CONFIRMED:
                            lbl = f"CANH BAO {ov_pct:.0f}%"
                            draw_stat = TrackState.CONFIRMED
                        elif is_mov or stat == TrackState.MOVING:
                            reason = obj.get("suspect_reason", "DI CHUYEN")
                            lbl = f"[BO QUA] {reason}"
                            draw_stat = "MOVING"
                        elif stat == TrackState.SUSPECTED:
                            lbl = f"NGHI VAN {ov_pct:.0f}%"
                            draw_stat = TrackState.SUSPECTED
                        else:
                            lbl = f"BINH THUONG {ov_pct:.0f}%"
                            draw_stat = TrackState.NORMAL

                        draw_detection(frame, box, lbl, is_violation=(stat == TrackState.CONFIRMED), track_id=tid, status=draw_stat)

                    # Trình phát Web hiển thị FPS nguồn, tốc độ xử lý và tần suất AI từ telemetry.
                    hud_title = (f"{video_name} | Khung {frame_idx}/{total_frames or '?'}"
                                 f" | Luot {playback_round}: {verifier.alert_count - previous_alerts} canh bao")
                    cv2.putText(frame, hud_title, (20, fh - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 0, 0), 4)
                    cv2.putText(frame, hud_title, (20, fh - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (56, 189, 248), 2)

                if fw > 960:
                    scale = 960 / fw
                    render_frame = cv2.resize(frame, (960, int(fh * scale)), interpolation=cv2.INTER_LINEAR)
                else:
                    render_frame = frame

                encoded, jpeg = cv2.imencode('.jpg', render_frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
                if not encoded or jpeg is None or not jpeg.size:
                    raise VideoReadError("Không mã hóa được khung hình JPEG.")
                frame_bytes = jpeg.tobytes()

                chunk = (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n"
                    b"Content-Length: " + str(len(frame_bytes)).encode() + b"\r\n\r\n"
                    + frame_bytes + b"\r\n"
                )
                if not session.current():
                    break
                # ONNX có thể chỉ khởi tạo khi suy luận lần đầu. Chờ đủ JPEG mới mở MJPEG.
                try:
                    if not response_started:
                        response_started = True
                        self.send_response(200)
                        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
                        self.send_header("Pragma", "no-cache")
                        self.send_header("Expires", "0")
                        self.send_header("Connection", "close")
                        self.end_headers()
                        # Đã biết vùng cắt. Chỉ báo đang phát sau khi gửi được ảnh đầu tiên.
                        session.publish(dict(info, status="starting"))
                    if not session.current():
                        break
                    self.wfile.write(chunk)
                    self.wfile.flush()
                except OSError:
                    # Trình duyệt đóng kết nối. Không gửi thêm phản hồi trên cùng socket.
                    break
                now = time.perf_counter()
                if info is None:
                    info = dict(session.info, current_frame=frame_idx, fps=round(curr_fps, 1))
                info.update(session_rates(frames_processed, inference_count, now - started_at))
                session.publish(info)

                elapsed = now - t_start
                sleep_time = max(0.002, frame_delay - elapsed)
                time.sleep(sleep_time)

        except VideoReadError as exc:
            video_error = str(exc)
        except Exception as exc:
            # Không gửi đường dẫn cục bộ hoặc nội dung ngoại lệ của thư viện cho máy khách.
            print(f"[LỖI LUỒNG AI] {type(exc).__name__}")
            video_error = ("Lỗi khi xử lý luồng AI." if response_started else
                           "Không khởi tạo được phiên AI. Kiểm tra mô hình và cấu hình.")
        finally:
            elapsed = time.perf_counter() - started_at if started_at is not None else 0.0
            if cap is not None:
                try:
                    cap.release()
                except Exception as exc:
                    print(f"[LỖI ĐÓNG VIDEO] {type(exc).__name__}")
            owner = session.finish(video_error=video_error, video_warning=warning,
                                   startup_failed=bool(video_error and not response_started),
                                   current_frame=frame_idx, total_frames=total_frames,
                                   **session_rates(frames_processed, inference_count, elapsed))
            if not response_started:
                try:
                    if owner:
                        self.send_error(error_code, error_message)
                    else:
                        self.send_error(409, "Stream superseded")
                except OSError:
                    pass

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(player_html(dashboard_settings()).encode("utf-8"))

        elif path == "/api/stats":
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            query_params = urllib.parse.parse_qs(parsed.query)
            date_param = query_params.get("date", [None])[0]
            if date_param in ("all", "", None):
                date_param = None
            stats = db.get_statistics(date_str=date_param)
            self.wfile.write(json.dumps(stats).encode("utf-8"))

        elif path == "/api/dates":
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            dates_data = db.get_available_dates()
            self.wfile.write(json.dumps(dates_data, ensure_ascii=False).encode("utf-8"))

        elif path == "/api/violations":
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            query_params = urllib.parse.parse_qs(parsed.query)
            status_param = query_params.get("status", [None])[0]
            date_param = query_params.get("date", [None])[0]
            if date_param in ("all", "", None):
                date_param = None
            records = db.get_violations(limit=300, status=status_param, date_str=date_param)
            base_dir = dashboard_settings()["evidence"]["base_dir"]
            for record in records:
                for key in ("full_image_path", "crop_image_path", "raw_image_path"):
                    record[key] = evidence_url(record.get(key), base_dir)
            self.wfile.write(json.dumps(records).encode("utf-8"))

        elif path == "/api/roi/videos":
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            vids = get_roi_videos_list()
            self.wfile.write(json.dumps(vids, ensure_ascii=False).encode("utf-8"))

        elif path == "/api/roi/frame":
            query_params = urllib.parse.parse_qs(parsed.query)
            video_name = query_params.get("video", [None])[0]
            if not video_name:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Missing video parameter")
                return
            try:
                source = FileROI.open(_video_path(video_name), preview=True)
                ok, buf = cv2.imencode(".jpg", _first_frame(source.source), [cv2.IMWRITE_JPEG_QUALITY, 85])
                if not ok:
                    raise ROIError("Không mã hóa được ảnh.")
            except (OSError, ROIError, cv2.error):
                self.send_error(404, "Video frame unavailable")
                return
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Source-SHA256", source.digest)
            self.end_headers()
            self.wfile.write(buf.tobytes())

        elif path == "/api/roi/config":
            query_params = urllib.parse.parse_qs(parsed.query)
            video_name = query_params.get("video", [None])[0]
            if not video_name:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Missing video parameter")
                return
            cfg_data = get_roi_config(video_name)
            self.send_response(400 if "error" in cfg_data else 200)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(cfg_data, ensure_ascii=False).encode("utf-8"))

        elif path == "/api/stream/video":
            query_params = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
            video_name = query_params.get("name", [None])[0]
            try:
                token = int(query_params.get("token", [0])[0])
            except Exception:
                token = 0
            overlay = query_params.get("overlay", ["1"])[0] == "1"
            try:
                selected = player_settings(dashboard_settings(), query_params)
            except (ValueError, OverflowError):
                self.send_error(400, "Invalid player parameters")
                return
            session_id = query_params.get("sid", [None])[0]
            force_save = query_params.get("force_save", ["0"])[0] in ("1", "true", "True")
            if not video_name:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Missing name parameter")
                return
            save_evidence = self._get_current_user() is not None
            self.stream_ai_video(
                video_name, token, overlay=overlay, session_id=session_id, cfg=selected,
                force_save=force_save and save_evidence, save_evidence=save_evidence,
            )

        elif path == "/api/stream/telemetry":
            query_params = urllib.parse.parse_qs(parsed.query)
            video_name = query_params.get("video", [None])[0]
            tab_key = _player_tab_key(query_params.get("sid", [None])[0])
            self.send_response(200)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            tdata = _stream_snapshot(video_name, tab_key)
            if not tdata:
                tdata = {
                    "status": "idle",
                    "video": video_name or "",
                    "current_frame": 0,
                    "total_frames": 0,
                    "fps": 0.0,
                    "objects_count": 0,
                    "violations_count": 0,
                    "events": []
                }
            self.wfile.write(json.dumps(tdata, ensure_ascii=False).encode("utf-8"))

        elif path.startswith("/videos/"):
            raw_name = path[len("/videos/"):]
            video_name = urllib.parse.unquote(raw_name)
            try:
                video_path = _video_path(video_name)
            except (ROIError, OSError):
                self.send_error(404, "Video unavailable")
                return
            self.serve_video_file(str(video_path))

        elif re.fullmatch(r"/artifacts/(?:evaluation/gt_v1_1/verified|runs/evaluation/web-(?:batch|single|legacy)-[a-zA-Z0-9_-]+)/video_eval_crops/[a-zA-Z0-9_-]+/track_[0-9]+_conf[0-9]+[.]jpg", path):
            crop = Path(path[1:])
            if (not (crop.parents[2] / "COMPLETE").is_file() or not crop.is_file()
                    or crop.resolve() != crop.absolute()):
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Cache-Control", "private, no-store")
            self.end_headers()
            self.wfile.write(crop.read_bytes())
        elif path.startswith(("/configured-evidence/", "/evidence/", "/artifacts/evidence/", "/artifacts/evaluation/video_eval_crops/", "/reports/video_eval_crops/")):
            # Kiểm tra an toàn path traversal và chỉ cho phép phục vụ ảnh bằng chứng hợp lệ
            base_dir = os.path.abspath(".")
            allowed_dirs = [
                os.path.abspath(os.path.join("artifacts", "evidence")),
                os.path.abspath(os.path.join("artifacts", "evaluation", "video_eval_crops")),
                os.path.abspath("evidence"),
                os.path.abspath(os.path.join("data", "evidence")),
                os.path.abspath(os.path.join("reports", "video_eval_crops")),
            ]
            if path.startswith("/configured-evidence/"):
                base_dir = os.path.realpath(dashboard_settings()["evidence"]["base_dir"])
                raw_path = urllib.parse.unquote(path[len("/configured-evidence/"):])
                allowed_dirs = [os.path.join(base_dir, d) for d in ("records", "crops", "raw")]
            else:
                raw_path = urllib.parse.unquote(path).lstrip("/")
            file_path = os.path.realpath(os.path.join(base_dir, raw_path))

            # 1. Kiểm tra phần mở rộng: CHỈ cho phép file ảnh (.jpg, .jpeg, .png, .webp)
            ext = os.path.splitext(file_path)[1].lower()
            if ext not in {".jpg", ".jpeg", ".png", ".webp"}:
                self.send_response(403)
                self.end_headers()
                self.wfile.write(b"403 Forbidden: Only evidence images are allowed")
                return

            # 2. Kiểm tra an toàn thư mục (sử dụng commonpath chuẩn xác thay vì startswith/rstrip)
            is_inside_allowed = any(
                os.path.commonpath([d, file_path]) == d
                for d in allowed_dirs
                if os.path.exists(d) and os.path.splitdrive(d)[0].lower() == os.path.splitdrive(file_path)[0].lower()
            )

            if not is_inside_allowed:
                self.send_response(403)
                self.end_headers()
                self.wfile.write(b"403 Forbidden: Access outside allowed evidence directories")
            elif os.path.isfile(file_path):
                self.send_response(200)
                mime, _ = mimetypes.guess_type(file_path)
                self.send_header("Content-Type", mime or "image/jpeg")
                self.send_header("Cache-Control", "private, no-cache, no-store, must-revalidate")
                self.send_header("Pragma", "no-cache")
                self.send_header("Expires", "0")
                with open(file_path, "rb") as f:
                    image = f.read()
                try:
                    self.end_headers()
                    self.wfile.write(image)
                except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
                    # Đóng tab khi ảnh đang tải. Lỗi đọc tệp vẫn được báo ở trên.
                    self.close_connection = True
            else:
                self.send_response(404)
                self.end_headers()
        elif path == "/api/eval/status":
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            query_params = urllib.parse.parse_qs(parsed.query)
            try:
                since_idx = int(query_params.get("since", [0])[0])
            except Exception:
                since_idx = 0
            with _EVAL_LOCK:
                new_logs = _EVAL_STATE["logs"][since_idx:]
                resp_data = {
                    "status": _EVAL_STATE["status"],
                    "mode": _EVAL_STATE["mode"],
                    "video_name": _EVAL_STATE["video_name"],
                    "current_frame": _EVAL_STATE["current_frame"],
                    "total_frames": _EVAL_STATE["total_frames"],
                    "fps": _EVAL_STATE["fps"],
                    "percent": _EVAL_STATE["percent"],
                    "elapsed_sec": round(_EVAL_STATE["elapsed_sec"], 1),
                    "message": _EVAL_STATE["message"],
                    "error": _EVAL_STATE["error"],
                    "total_logs": len(_EVAL_STATE["logs"]),
                    "new_logs": new_logs,
                    "has_results": _EVAL_STATE["results"] is not None
                }
            self.wfile.write(json.dumps(resp_data, ensure_ascii=False).encode("utf-8"))

        elif path == "/api/eval/results":
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            res_data = None
            with _EVAL_LOCK:
                if _EVAL_STATE.get("results"):
                    res_data = _EVAL_STATE["results"]
            if not res_data:
                res_data = latest_batch_result(cfg=dashboard_settings())
            self.wfile.write(json.dumps(res_data or {}, ensure_ascii=False).encode("utf-8"))
        elif path == "/api/auth/status":
            pin_configured = bool(os.environ.get("DASHBOARD_OFFICER_PIN", "").strip())
            cur_user = self._get_current_user()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps({
                "pin_required": pin_configured,
                "authenticated": cur_user is not None,
                "user": cur_user,
            }, ensure_ascii=False).encode("utf-8"))
        elif path == "/api/auth/me":
            cur_user = self._get_current_user()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps({
                "authenticated": cur_user is not None,
                "user": cur_user,
            }, ensure_ascii=False).encode("utf-8"))
        elif path == "/api/audit-logs":
            user = self._require_roles(("supervisor", "admin"))
            if not user:
                return
            logs = db.get_audit_logs(limit=150)
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(logs, ensure_ascii=False).encode("utf-8"))
        elif path == "/api/users":
            user = self._require_roles(("admin",))
            if not user:
                return
            users = db.list_users()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(users, ensure_ascii=False).encode("utf-8"))
        elif re.match(r"^/api/violations/(\d+)/verify$", path):
            v_id = int(re.match(r"^/api/violations/(\d+)/verify$", path).group(1))
            verify_res = db.verify_evidence_integrity(v_id)
            if verify_res.get("found") and not verify_res["valid"]:
                verify_res["error"] = evidence_problem(verify_res["layer"], verify_res["reason"])
            code = 200 if verify_res.get("found", False) else 404
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(verify_res, ensure_ascii=False).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def _is_local_request(self):
        host_hdr = self.headers.get("Host") or ""
        origin = self.headers.get("Origin")
        ok_origin = (not origin) or urllib.parse.urlparse(origin).netloc == host_hdr
        return host_hdr.rsplit(":", 1)[0].strip("[]") in ("127.0.0.1", "localhost", "::1") and ok_origin

    def _extract_session_token(self) -> str:
        """Lấy mã phiên từ Cookie HttpOnly `datn_session` hoặc header `Authorization: Bearer ...`."""
        auth_hdr = (self.headers.get("Authorization") or "").strip()
        if auth_hdr.lower().startswith("bearer "):
            return auth_hdr[7:].strip()
        cookie_hdr = self.headers.get("Cookie") or ""
        if cookie_hdr:
            c = SimpleCookie()
            try:
                c.load(cookie_hdr)
                if "datn_session" in c:
                    return c["datn_session"].value
            except Exception:
                pass
        return ""

    def _get_current_user(self):
        return _get_session_user(self._extract_session_token())

    def _require_roles(self, allowed_roles: tuple, body_data: dict = None):
        """
        Kiểm tra đăng nhập & phân quyền RBAC trên API.
        Trả về dict user nếu hợp lệ; tự gửi HTTP 401/403 và trả None nếu bị từ chối.
        """
        user = self._get_current_user()
        if user is None:
            # Tương thích ngược với script dùng X-Officer-Pin khi DASHBOARD_OFFICER_PIN được đặt
            expected_pin = os.environ.get("DASHBOARD_OFFICER_PIN", "").strip()
            provided_pin = (self.headers.get("X-Officer-Pin") or "").strip()
            if not provided_pin and isinstance(body_data, dict):
                provided_pin = str(body_data.get("officer_pin") or "").strip()
            if expected_pin and provided_pin and hmac.compare_digest(provided_pin, expected_pin):
                user = {
                    "id": 0,
                    "username": "pin_officer",
                    "full_name": "Cán bộ (Xác thực PIN)",
                    "role": "officer",
                }
            else:
                self.send_response(401)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(json.dumps({
                    "ok": False,
                    "error": "Yêu cầu đăng nhập tài khoản để thực hiện thao tác này.",
                }, ensure_ascii=False).encode("utf-8"))
                return None

        if user["role"] not in allowed_roles:
            self.send_response(403)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps({
                "ok": False,
                "error": f"Từ chối truy cập: Vai trò '{user['role']}' không có quyền thực hiện thao tác này (Yêu cầu: {', '.join(allowed_roles)}).",
            }, ensure_ascii=False).encode("utf-8"))
            return None

        return user

    def _check_officer_pin(self, body_data: dict = None) -> bool:
        """Kiểm tra mã PIN cán bộ (nếu biến môi trường DASHBOARD_OFFICER_PIN được thiết lập)."""
        expected_pin = os.environ.get("DASHBOARD_OFFICER_PIN", "").strip()
        if not expected_pin:
            return True
        provided = (self.headers.get("X-Officer-Pin") or "").strip()
        if not provided and isinstance(body_data, dict):
            provided = str(body_data.get("officer_pin") or "").strip()
        if provided and hmac.compare_digest(provided, expected_pin):
            return True
        self.send_response(401)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps({"ok": False, "error": "Unauthorized: Invalid or missing X-Officer-Pin"}, ensure_ascii=False).encode("utf-8"))
        return False

    def _read_json_body(self, max_bytes: int = 1_048_576):
        """Đọc và kiểm tra an toàn kích thước JSON POST body (chống treo RAM do Content-Length quá lớn/âm)."""
        raw_len = self.headers.get("Content-Length", "0")
        try:
            content_length = int(raw_len)
        except (TypeError, ValueError):
            self.send_response(400)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": False, "error": "Invalid Content-Length"}).encode("utf-8"))
            return None, False
        if content_length < 0:
            self.send_response(400)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": False, "error": "Negative Content-Length"}).encode("utf-8"))
            return None, False
        if content_length > max_bytes:
            self.send_response(413)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": False, "error": "Payload Too Large"}).encode("utf-8"))
            return None, False
        if content_length == 0:
            return {}, True
        body = self.rfile.read(content_length).decode("utf-8", errors="replace")
        return json.loads(body), True

    def _upload_video(self, parsed, client_host):
        self.close_connection = True
        if client_host not in ("127.0.0.1", "::1", "localhost") or not self._is_local_request():
            self.send_error(403, "Local access required")
            return
        actor = self._require_roles(("admin",))
        if not actor:
            return

        def audit(name, size):
            if self._get_current_user() != actor:
                raise UploadError(401, "Phiên đăng nhập đã hết hạn.")
            db.log_audit(actor["username"], actor["full_name"], actor["role"], "VIDEO_UPLOAD",
                         "video", name, f"Thêm {name} · {size} byte", client_host)

        try:
            self.connection.settimeout(60)
            name = urllib.parse.parse_qs(parsed.query).get("name", [""])[0]
            filename = receive_video(self.rfile, name, self.headers.get("Content-Length"), audit=audit)
            status, result = 201, {"ok": True, "filename": filename}
        except UploadError as exc:
            status, result = exc.status, {"ok": False, "error": str(exc)}
        except TimeoutError:
            status, result = 408, {"ok": False, "error": "Hết thời gian chờ tải video."}
        except (OSError, sqlite3.Error, cv2.error):
            status, result = 500, {"ok": False, "error": "Không thể lưu video. Kiểm tra ổ đĩa và thử lại."}
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(result, ensure_ascii=False).encode("utf8"))
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            return

    def do_POST(self):
        """Xử lý đăng nhập RBAC, quản trị tài khoản, cấu hình ROI và thẩm định vi phạm."""
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        client_host = self.client_address[0] if self.client_address else ""

        if path == "/api/videos/upload":
            try:
                self._upload_video(parsed, client_host)
            finally:
                # Cho trình duyệt nhận phản hồi từ chối trước khi đóng socket còn dữ liệu.
                try:
                    self.connection.shutdown(socket.SHUT_WR)
                    self.connection.settimeout(0.15)
                    for _ in range(16):
                        if not self.rfile.read1(65536):
                            break
                except OSError:
                    pass
            return

        # POST /api/auth/login
        if path == "/api/auth/login":
            if client_host not in ("127.0.0.1", "::1", "localhost") or not self._is_local_request():
                self.send_response(403)
                self.end_headers()
                self.wfile.write(b"403 Forbidden: Login requires local access")
                return
            try:
                data, ok_body = self._read_json_body()
                if not ok_body:
                    return
                uname = str(data.get("username", "")).strip()
                pwd = str(data.get("password", ""))
                with _ACCOUNT_LOCK:
                    user = db.authenticate_user(uname, pwd)
                    if user:
                        db.log_audit(user["username"], user["full_name"], user["role"], "LOGIN", "auth", user["username"], "Đăng nhập thành công", client_host)
                        tok = _create_session(user)
                if not user:
                    db.log_audit(uname or "unknown", "", "anonymous", "LOGIN_FAILED", "auth", uname, "Sai tài khoản/mật khẩu hoặc tài khoản bị khóa", client_host)
                    self.send_response(401)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(json.dumps({"ok": False, "error": "Sai tên đăng nhập, mật khẩu hoặc tài khoản đã bị khóa."}, ensure_ascii=False).encode("utf-8"))
                    return
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Set-Cookie", f"datn_session={tok}; HttpOnly; Path=/; SameSite=Lax; Max-Age={_SESSION_TTL_SEC}")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": True, "user": user}, ensure_ascii=False).encode("utf-8"))
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False).encode("utf-8"))
            return

        # POST /api/auth/logout
        if path == "/api/auth/logout":
            tok = self._extract_session_token()
            cur_user = _destroy_session(tok)
            audit_failed = False
            if cur_user:
                try:
                    db.log_audit(cur_user["username"], cur_user["full_name"], cur_user["role"], "LOGOUT", "auth", cur_user["username"], "Đăng xuất phiên làm việc", client_host)
                except sqlite3.Error:
                    audit_failed = True
                    print("[CẢNH BÁO] Đã hủy phiên nhưng không ghi được nhật ký đăng xuất.")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Set-Cookie", "datn_session=; HttpOnly; Path=/; SameSite=Lax; Max-Age=0")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "audit_failed": audit_failed}).encode("utf-8"))
            return

        # POST /api/users (chỉ ADMIN)
        if path == "/api/users":
            if client_host not in ("127.0.0.1", "::1", "localhost") or not self._is_local_request():
                self.send_response(403)
                self.end_headers()
                self.wfile.write(b"403 Forbidden: Local access required")
                return
            try:
                data, ok_body = self._read_json_body()
                if not ok_body:
                    return
                actor = self._require_roles(("admin",), body_data=data)
                if not actor:
                    return
                action = data.get("action", "create")
                if action not in ("create", "toggle_active") or (
                    action == "toggle_active" and not isinstance(data.get("is_active"), bool)
                ):
                    self.send_response(400)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(json.dumps({"ok": False, "error": "Thao tác hoặc trạng thái tài khoản không hợp lệ."}).encode())
                    return
                if action == "toggle_active":
                    target_u = str(data.get("username", "")).strip().lower()
                    active_val = data["is_active"]
                    with _ACCOUNT_LOCK:
                        ok_t = db.set_user_active(target_u, active_val, actor=actor, client_ip=client_host)
                        if ok_t and not active_val:
                            _revoke_user_sessions(target_u)
                    self.send_response(200 if ok_t else 400)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(json.dumps({"ok": ok_t, "message": "Đã cập nhật trạng thái tài khoản." if ok_t else "Không thể khóa tài khoản admin mặc định hoặc tài khoản không tồn tại."}, ensure_ascii=False).encode("utf-8"))
                    return
                ok_c, msg_c = db.create_user(
                    username=data.get("username", ""),
                    full_name=data.get("full_name", ""),
                    role=data.get("role", "officer"),
                    password=data.get("password", ""),
                    actor=actor, client_ip=client_host,
                )
                self.send_response(200 if ok_c else 400)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": ok_c, "message": msg_c}, ensure_ascii=False).encode("utf-8"))
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False).encode("utf-8"))
            return

        # POST /api/violations/{id}/status
        match = re.match(r'/api/violations/(\d+)/status', path)
        if match:
            if client_host not in ("127.0.0.1", "::1", "localhost") or not self._is_local_request():
                self.send_response(403)
                self.end_headers()
                self.wfile.write(b"403 Forbidden: Status updates require local access")
                return

            violation_id = int(match.group(1))
            try:
                data, ok_body = self._read_json_body()
                if not ok_body:
                    return
                # Tách quyền (Separation of Duties): chỉ officer & supervisor được duyệt/bác bỏ; admin bị chặn 403
                actor = self._require_roles(("officer", "supervisor"), body_data=data)
                if not actor:
                    return
                new_status = str(data.get('status', '')).strip()
                existing_rec = db.get_violation_by_id(violation_id)
                if not existing_rec:
                    self.send_response(404)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(json.dumps({"ok": False, "error": "Không tìm thấy hồ sơ vi phạm."}, ensure_ascii=False).encode("utf-8"))
                    return
                old_status = existing_rec.get("status", "pending")
                expected = data.get("expected_status", old_status)
                # Chỉ Đội trưởng (supervisor) mới được phép MỞ LẠI hồ sơ đã bác bỏ hoặc đã hoàn thành
                if expected == old_status and old_status in ("dismissed", "resolved") and actor["role"] != "supervisor":
                    self.send_response(403)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(json.dumps({
                        "ok": False,
                        "error": "Chỉ Đội trưởng (Supervisor) mới có quyền mở lại hồ sơ đã bác bỏ hoặc đã xử lý!",
                    }, ensure_ascii=False).encode("utf-8"))
                    return

                # Tự động đóng dấu tên cán bộ từ phiên đăng nhập (chống giả mạo reviewed_by)
                reviewed_by = f"{actor['full_name']} (@{actor['username']})"[:80]
                # Chống ghi đè quyết định từ màn hình cũ, kể cả khi có ghi đồng thời.
                if expected == old_status and new_status not in _REVIEW_TARGETS.get(old_status, ()):
                    self.send_response(400)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(json.dumps({"ok": False, "error": "Chuyển trạng thái hồ sơ không hợp lệ."}).encode())
                    return
                dismiss_reason = None
                if new_status == "dismissed" and expected == old_status:
                    raw_reason = data.get("dismiss_reason")
                    dismiss_reason = raw_reason.strip() if isinstance(raw_reason, str) else ""
                    if not 1 <= len(dismiss_reason) <= MAX_DISMISS_REASON:
                        self.send_response(400)
                        self.send_header("Content-Type", "application/json; charset=utf-8")
                        self.end_headers()
                        self.wfile.write(json.dumps({
                            "ok": False, "error": f"Hãy nhập lý do bác bỏ từ 1 đến {MAX_DISMISS_REASON} ký tự.",
                        }, ensure_ascii=False).encode("utf-8"))
                        return
                success = expected == old_status and db.update_violation_status(
                    violation_id=violation_id,
                    new_status=new_status,
                    reviewed_by=reviewed_by,
                    dismiss_reason=dismiss_reason,
                    expected_status=old_status, actor=actor, client_ip=client_host,
                )
                if not success and new_status in ("pending", "confirmed", "dismissed", "resolved"):
                    self.send_response(409)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(json.dumps({
                        "ok": False,
                        "error": "Hồ sơ đã thay đổi. Hãy hủy thao tác và làm mới danh sách.",
                    }, ensure_ascii=False).encode("utf-8"))
                    return
                self.send_response(200 if success else 400)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": success, "reviewed_by": reviewed_by}, ensure_ascii=False).encode("utf-8"))
            except EvidenceIntegrityError as exc:
                self.send_response(422)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(json.dumps({
                    "ok": False, "reason": exc.reason, "layer": exc.layer,
                    "error": evidence_problem(exc.layer, exc.reason),
                }, ensure_ascii=False).encode("utf-8"))
            except Exception as exc:
                print(f"[LỖI DUYỆT] Hồ sơ #{violation_id}: {exc}")
                self.send_response(500)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(json.dumps({
                    "ok": False, "error": "Không lưu được quyết định và nhật ký. Hãy làm mới hồ sơ trước khi thử lại.",
                }, ensure_ascii=False).encode("utf-8"))

        elif path == "/api/roi/save":
            if client_host not in ("127.0.0.1", "::1", "localhost") or not self._is_local_request():
                self.send_response(403)
                self.end_headers()
                self.wfile.write(b"403 Forbidden: Saving ROI requires local access")
                return

            try:
                data, ok_body = self._read_json_body()
                if not ok_body:
                    return
                # Chỉ quản trị kỹ thuật (admin) được sửa vùng ROI vỉa hè
                actor = self._require_roles(("admin",), body_data=data)
                if not actor:
                    return
                res = save_roi_config(data, actor=actor, client_ip=client_host)
                if res.get("audit_pending"):
                    status = 202 if res["ok"] else 503
                else:
                    status = (200 if res["ok"] else 409 if res.get("conflict") else
                              500 if res.get("storage_error") else 400)
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(json.dumps(res, ensure_ascii=False).encode("utf-8"))
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False).encode("utf-8"))
        elif path == "/api/eval/run":
            if client_host not in ("127.0.0.1", "::1", "localhost") or not self._is_local_request():
                self.send_response(403)
                self.end_headers()
                self.wfile.write(b"403 Forbidden: Evaluation requires local access")
                return

            try:
                data, ok_body = self._read_json_body()
                if not ok_body:
                    return
                actor = self._require_roles(("admin", "supervisor"), body_data=data)
                if not actor:
                    return
                mode = data.get("mode", "batch") if isinstance(data, dict) else None
                video_name = data.get("video", "") if mode == "single" else ""
                if (mode not in ("batch", "legacy", "single") or
                        (mode == "single" and (not isinstance(video_name, str) or not video_name
                         or video_name != os.path.basename(video_name) or chr(92) in video_name
                         or Path(video_name).suffix.lower() not in VIDEO_EXTENSIONS))):
                    self.send_response(400)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(json.dumps({"ok": False, "error": "Chế độ hoặc tên video không hợp lệ."}).encode())
                    return

                with _EVAL_LOCK:
                    if _EVAL_STATE["status"] == "running":
                        self.send_response(409)
                        self.send_header("Content-Type", "application/json; charset=utf-8")
                        self.end_headers()
                        self.wfile.write(json.dumps({"ok": False, "error": "Tiến trình kiểm thử đang chạy dở. Vui lòng đợi!"}, ensure_ascii=False).encode("utf-8"))
                        return
                    _EVAL_STATE["status"] = "running"
                    _EVAL_STATE["mode"] = mode
                    _EVAL_STATE["video_name"] = video_name
                    _EVAL_STATE["current_frame"] = 0
                    _EVAL_STATE["total_frames"] = 0
                    _EVAL_STATE["fps"] = 0.0
                    _EVAL_STATE["percent"] = 0.0
                    _EVAL_STATE["elapsed_sec"] = 0.0
                    _EVAL_STATE["message"] = f"Khởi động kiểm thử ({mode.upper()})..."
                    _EVAL_STATE["logs"] = [f"[{time.strftime('%H:%M:%S')}] Khởi động kiểm thử video (Chế độ: {mode.upper()})..."]
                    _EVAL_STATE["error"] = None

                try:
                    detail = video_name or ("batch_3_videos" if mode == "legacy" else "batch_6_videos")
                    db.log_audit(actor["username"], actor["full_name"], actor["role"],
                                 "EVAL_RUN", "eval", mode, detail, client_host)
                    threading.Thread(target=_eval_worker_func, args=(mode, video_name), daemon=True).start()
                except Exception:
                    with _EVAL_LOCK:
                        _EVAL_STATE.update(status="error", error="Không khởi động được đánh giá.")
                    raise
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": True, "status": "started"}, ensure_ascii=False).encode("utf-8"))
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()


def _open_web_tab(url):
    import webbrowser
    try:
        if webbrowser.open(url):
            return
    except (OSError, webbrowser.Error):
        pass
    print(f"[Web] Không tự mở được trình duyệt. Hãy truy cập {url}")


def run_dashboard(port: int = PORT, host: str = "127.0.0.1", initial_tab: str = None,
                  db_path: str = None, cfg: dict = None, *, interactive: bool = False):
    global DB_PATH, db, _dashboard_cfg
    _dashboard_cfg = with_overrides(cfg if cfg is not None else load_settings(), db=db_path)
    DB_PATH = _dashboard_cfg["database"]["db_path"]
    db = ViolationDatabase(DB_PATH)
    reconcile_roi_audits(db)
    server = ThreadingHTTPServer((host, port), DashboardHandler)
    port = server.server_port
    print("=" * 75)
    print(" DASHBOARD GIÁM SÁT CCTV, STUDIO VẼ ROI & PHÁT VIDEO AI ĐÃ KHỞI ĐỘNG THÀNH CÔNG!")
    print(" Truy cập an toàn tại trình duyệt:")
    if initial_tab == "roi":
        roi_url = f"http://127.0.0.1:{port}/?tab=roi"
        print(f"    {roi_url}   (Studio Cấu Hình ROI Vỉa Hè)")
    elif initial_tab == "eval":
        print(f"    http://127.0.0.1:{port}/?tab=eval  (Phát & Kiểm Thử Video AI Trực Tiếp)")
    else:
        print(f"    http://127.0.0.1:{port}            (Duyệt hồ sơ cảnh báo)")
        print(f"    http://127.0.0.1:{port}/?tab=roi   (Studio Cấu Hình ROI Vỉa Hè)")
        print(f"    http://127.0.0.1:{port}/?tab=eval  (Phát & Kiểm Thử Video AI Trực Tiếp)")
    print("=" * 75)
    if not interactive:
        print("Nhấn 'Ctrl + C' trong Terminal để dừng máy chủ Dashboard.")
    try:
        if initial_tab == "roi" or interactive:
            # Socket đã lắng nghe. Không để trình duyệt chặn vòng lặp phục vụ HTTP.
            url = roi_url if initial_tab == "roi" else f"http://127.0.0.1:{port}/"
            threading.Thread(target=_open_web_tab, args=(url,), daemon=True).start()
        if interactive:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                input("Dừng video và lưu thay đổi trên Web, sau đó nhấn Enter tại đây để về menu.\n")
            except EOFError:
                pass
            finally:
                server.shutdown()
                worker.join()
        else:
            server.serve_forever()
    except KeyboardInterrupt:
        print("\n[OK] Đã dừng máy chủ Web Dashboard an toàn.")
    finally:
        server.server_close()


if __name__ == "__main__":
    p = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    run_dashboard(p)
