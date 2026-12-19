"""Diễn tập phân quyền trên bản sao tạm, không khởi chạy mô hình hoặc sửa hồ sơ gốc."""
import argparse
from contextlib import chdir, closing
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "reports/muc_21_3"))
from check_modes import stage, VIDEO


def verify(db, report):
    with closing(db.get_connection()) as conn:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        rows = conn.execute("SELECT * FROM violations ORDER BY id").fetchall()
        logs = conn.execute("SELECT * FROM audit_logs ORDER BY id").fetchall()
    winner = report["race"].index(200)
    first = ["confirmed", "dismissed"][winner]
    assert [r["status"] for r in rows] == [first, "pending", "confirmed", "pending"]
    assert not rows[1]["dismiss_reason"] and not rows[3]["reviewed_by"]
    assert all(db.verify_evidence_integrity(r["id"])["valid"] for r in rows)
    assert [log["action"] for log in logs] == [
        "LOGIN", "USER_CREATE", "LOGIN", "LOGIN", "LOGIN", "ROI_SAVE",
        *(["STATUS_UPDATE"] * 6), "USER_TOGGLE", "LOGIN_FAILED", "USER_TOGGLE",
        "LOGIN", "LOGOUT", "LOGOUT",
    ]
    assert [(l["username"], l["role"], l["target_id"], l["details"].split(" | ")[0])
            for l in logs if l["action"] == "STATUS_UPDATE"] == [
        ("demo_" + ["officer", "supervisor"][winner], ["officer", "supervisor"][winner],
         "#1", "pending -> " + first),
        ("demo_officer", "officer", "#2", "pending -> dismissed"),
        ("demo_supervisor", "supervisor", "#2", "dismissed -> pending"),
        ("demo_supervisor", "supervisor", "#3", "pending -> confirmed"),
        ("demo_officer", "officer", "#3", "confirmed -> resolved"),
        ("demo_supervisor", "supervisor", "#3", "resolved -> confirmed"),
    ]
    assert all(l["username"] == "demo_admin" and l["role"] == "admin"
               for l in logs if l["action"] in ("USER_CREATE", "USER_TOGGLE", "ROI_SAVE"))
    assert [l["details"] for l in logs if l["action"] == "USER_TOGGLE"] == ["is_active=False", "is_active=True"]
    assert [l["username"] for l in logs if l["action"] == "LOGOUT"] == ["demo_officer", "demo_supervisor"]
    assert logs[13]["action"] == "LOGIN_FAILED" and logs[13]["target_id"] == "demo_officer"
    report["final_status"] = [r["status"] for r in rows]
    report["audit"] = [{k: l[k] for k in ("username", "role", "action", "target_id")} for l in logs]
    report["sqlite_integrity"] = "ok"


def run(work, out):
    sys.path.insert(0, str(work / "src"))
    from dashboard import web_app as web
    from evidence import EvidenceSaver
    from evidence.recorder import EvidenceRecorder

    os.environ.pop("DASHBOARD_OFFICER_PIN", None)
    web.DB_PATH = "data/trial.db"
    web.db = web.ViolationDatabase(web.DB_PATH)
    web._dashboard_cfg = web.with_overrides(web.load_settings(), db=web.DB_PATH, evidence_dir="ev")
    password = secrets.token_urlsafe(24)
    for role in ("admin", "supervisor"):
        assert web.db.create_user("demo_" + role, "Tài khoản thử", role, password)[0]
    cap = web.cv2.VideoCapture(VIDEO)
    try:
        ok, frame = cap.read()
        assert ok
    finally:
        cap.release()
    recorder = EvidenceRecorder(web.db, EvidenceSaver("ev"), "DEMO", force_save=True)
    for track in range(1, 5):
        assert recorder.record(dict(track_id=track, box=(795, 417, 902, 585), conf=0.8,
                                    spatial_res={"overlap_pct": 65}), frame)

    with web.ThreadingHTTPServer(("127.0.0.1", 0), web.DashboardHandler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            cmd = ["node", str(HERE / "check_21_7_4.cjs"), str(server.server_port), str(out), Path(VIDEO).name]
            with subprocess.Popen(cmd, stdin=subprocess.PIPE, text=True) as client:
                try:
                    client.stdin.write(password)
                    client.stdin.close()
                    deadline = time.monotonic() + 120
                    while client.poll() is None and not Path("expire").exists():
                        if time.monotonic() > deadline:
                            raise TimeoutError("Edge chưa đến bước thử hết phiên")
                        time.sleep(.05)
                    if Path("expire").exists():
                        # Chỉ đẩy mốc hết hạn của quản trị viên thử về quá khứ.
                        with web._SESSION_LOCK:
                            admin, = [v for v in web._SESSIONS.values() if v["user"]["role"] == "admin"]
                            admin["expires_at"] = time.time() - 1
                        Path("expired").touch()
                    assert client.wait(timeout=45) == 0
                finally:
                    if client.poll() is None:
                        client.kill()
        finally:
            server.shutdown()
            thread.join()
    report = json.loads((out / "browser.json").read_text(encoding="utf8"))
    verify(web.db, report)
    assert not web._SESSIONS
    (out / "result.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print("OK", report["race"], report["final_status"], len(report["audit"]), "audit")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    if not __debug__:
        parser.error("Cần bật assert")
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="datn2174-") as tmp:
        work = Path(tmp)
        stage(work)
        with chdir(work):
            run(work, out)
