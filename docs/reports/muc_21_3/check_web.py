"""Kiểm tra Web trên loopback và tài khoản dùng một lần của bản sao mục 21.3."""
from contextlib import closing, contextmanager
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import secrets
import socket
import sqlite3
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
# Đo trạng thái cổng tại thời điểm ROI yêu cầu mở tab. Dùng Edge thử riêng sau đó.
ROI_ENTRY = """
import json, runpy, socket, webbrowser
from urllib.parse import urlsplit

def open_in_test(url):
    target = urlsplit(url)
    with socket.socket() as sock:
        sock.settimeout(0.3)
        ready = sock.connect_ex((target.hostname, target.port)) == 0
    with open('open_tab.json', 'w', encoding='utf8') as f:
        json.dump(dict(tab=target.query, listening=ready), f)
    return True

webbrowser.open = open_in_test
runpy.run_path('main.py', run_name='__main__')
"""


@contextmanager
def server(work, mode):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    entry = ["-c", ROI_ENTRY] if mode == "roi" else ["main.py"]
    args = [sys.executable, "-B", "-u", *entry, "--mode", mode, "--port", str(port),
            "--db", "data/trial.db", "--evidence-dir", "ev", "--roi-crop", "--skip-frames", "11"]
    log_path = work / (mode + ".log")
    with log_path.open("wb") as log:
        process = subprocess.Popen(args, cwd=work, stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(240):
                if process.poll() is not None:
                    raise RuntimeError(log_path.read_text(encoding="utf8", errors="replace")[-900:])
                try:
                    with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as client:
                        client.request("GET", "/api/auth/status")
                        with client.getresponse() as response:
                            assert response.status == 200 and not json.loads(response.read())["authenticated"]
                    break
                except OSError:
                    time.sleep(.125)
            else:
                raise TimeoutError(mode)
            yield port
        finally:
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=15)


def exercise(work, out, hashes):
    sys.path.insert(0, str(work / "src"))
    from database import ViolationDatabase
    from roi.source import FileROI

    name = "gemini_generated_video_144e1ad8.mp4"
    db = ViolationDatabase(str(work / "data/trial.db"))
    users = {}
    for role in ("officer", "supervisor", "admin"):
        user = {"username": "trial_" + role, "password": secrets.token_urlsafe(24)}
        assert db.create_user(user["username"], "Thử " + role, role, user["password"])[0]
        users[role] = user

    results = {}
    for mode in ("dashboard", "roi"):
        with server(work, mode) as port:
            args = ["node", str(HERE / "browser.cjs"), mode, str(port), str(out)]
            result = subprocess.run(args, cwd=work, input=json.dumps(dict(users=users, name=name, hashes=hashes)),
                                    capture_output=True, text=True, encoding="utf8", timeout=135)
            if result.returncode:
                error = result.stderr
                for user in users.values():
                    error = error.replace(user["password"], "***")
                raise RuntimeError(error[-1600:])
            results[mode] = json.loads(result.stdout)
            print(mode, "OK", results[mode], flush=True)

    results["roi"]["auto_open"] = json.loads((work / "open_tab.json").read_text())
    assert results["roi"]["auto_open"]["tab"] == "tab=roi"
    # Đọc lại ROI theo cách Monitor chọn tệp sau khi dừng hai máy chủ.
    from contextlib import chdir
    with chdir(work):
        source = FileROI.open(Path("data/videos") / name)
        manager = source.load()
        assert source.local == Path(manager.config_path)
        assert manager.polygons == results["roi"]["polygons"]
        assert (manager.orig_width, manager.orig_height) == (1280, 720)
        assert json.loads(source.local.read_text(encoding="utf8"))["source_sha256"] == source.digest
        results["roi"]["source_sha256"] = source.digest

    with closing(sqlite3.connect((work / "data/trial.db").as_uri() + "?mode=ro", uri=True)) as conn:
        rows = conn.execute("SELECT id,status FROM violations ORDER BY id").fetchall()
        assert rows == [(1, "resolved"), (2, "pending"), (3, "pending"), (4, "pending")], rows
        logs = conn.execute("SELECT role,action,target_id,details FROM audit_logs "
                            "WHERE action IN ('STATUS_UPDATE','ROI_SAVE') ORDER BY id").fetchall()
        assert [(r[0], r[2], r[3].split(' |')[0]) for r in logs[:-1]] == [
            ("officer", "#1", "pending -> confirmed"), ("officer", "#2", "pending -> dismissed"),
            ("officer", "#1", "confirmed -> resolved"), ("supervisor", "#2", "dismissed -> pending")
        ], logs
        assert logs[-1][:3] == ("admin", "ROI_SAVE", name)
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert len(list((work / "ev").rglob("*.jpg"))) == 12
    results["audit"] = logs
    results["final_status"] = dict(rows)
    return results
