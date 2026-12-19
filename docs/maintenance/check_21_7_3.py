"""Đối chiếu luồng AI, HTTP, ba lớp JPEG và giao dịch duyệt trên bản sao tạm."""
import argparse
from contextlib import chdir, closing
import json
from pathlib import Path
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "reports/muc_21_3"))
from check_modes import stage, sha, VIDEO, ROI


def reconcile(db, report, events):
    with closing(db.get_connection()) as conn:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        rows = [dict(r) for r in conn.execute("SELECT * FROM violations ORDER BY id")]
        audit = [dict(r) for r in conn.execute(
            "SELECT * FROM audit_logs WHERE action='STATUS_UPDATE' ORDER BY id")]
    assert [r["status"] for r in rows] == ["resolved", "dismissed", "pending", "pending"]
    assert rows[1]["dismiss_reason"] == report["reason"]
    assert not any(r["dismiss_reason"] for r in rows if r["id"] != 2)
    assert [r["target_id"] for r in audit] == ["#1", "#2", "#1"]
    assert [r["details"] for r in audit] == ["pending -> confirmed",
        "pending -> dismissed | Lý do: " + report["reason"], "confirmed -> resolved"]
    assert all(r["username"] == "thu_duyet" and r["role"] == "officer" for r in audit)
    assert all("@thu_duyet" in r["reviewed_by"] for r in rows[:2])
    for row, log in zip(rows[:2], [audit[2], audit[1]]):
        assert row["reviewed_at"] == log["timestamp"]
    assert report["audit"] == [r["details"] for r in reversed(audit)]
    assert len(events) == 8
    assert [e["outcome"] for e in events] == ["saved"] * 4 + ["duplicate"] * 4
    files = set()
    for row, event in zip(rows, events[:4]):
        assert row["track_id"] == event["track"] and row["overlap_pct"] == event["overlap_pct"]
        for layer, field in (("raw", "raw_sha256"), ("crop", "crop_sha256"), ("full", "evidence_sha256")):
            path = Path(row[layer + "_image_path"]).resolve()
            assert path.is_relative_to(Path("ev").resolve())
            assert sha(path) == row[field] == report["images"][str(row["id"])][layer]
            files.add(path)
    assert len(files) == 12 and files == set(Path("ev").resolve().rglob("*.jpg"))
    report.update(events=events, jpeg_verified=len(files), final_status=[r["status"] for r in rows],
                  sqlite_integrity="ok", model_sha256=sha(Path("models/best.onnx")),
                  roi_sha256=sha(Path(ROI)), video_sha256=sha(Path(VIDEO)))


def run(work, out):
    sys.path.insert(0, str(work / "src"))
    from dashboard import web_app as web
    from evidence.recorder import EvidenceRecorder
    from tracking import TrackState

    web.DB_PATH = "data/trial.db"
    web.db = web.ViolationDatabase(web.DB_PATH)
    settings = web.with_overrides(web.load_settings(), db=web.DB_PATH, evidence_dir="ev",
                                  skip_frames=11, roi_crop=True)
    web._dashboard_cfg = settings
    assert web.resolve_model_path(settings).endswith(".onnx")
    password = secrets.token_urlsafe(24)
    for user, role in [("thu_duyet", "officer"), ("thu_nhat_ky", "supervisor")]:
        assert web.db.create_user(user, "Tài khoản thử", role, password)[0]

    events = []
    record = EvidenceRecorder.record

    def observed(self, item, *args, **kwargs):
        previous = self.saved_count, self.duplicate_count
        delivered = record(self, item, *args, **kwargs)
        spatial = item["spatial_res"]
        assert item["temporal_status"] == TrackState.CONFIRMED and not item["is_moving"]
        assert spatial["is_violation"] and spatial["is_base_inside"]
        assert spatial["overlap_ratio"] >= settings["spatial"]["overlap_threshold"]
        assert item["violation_seconds"] >= settings["temporal"]["confirm_seconds"]
        assert delivered and not self.force_save
        delta = self.saved_count - previous[0], self.duplicate_count - previous[1]
        assert delta in ((1, 0), (0, 1))
        events.append(dict(track=int(item["track_id"]), seconds=item["violation_seconds"],
                           overlap_pct=spatial["overlap_pct"], base_inside=bool(spatial["is_base_inside"]),
                           outcome="saved" if delta[0] else "duplicate"))
        return delivered

    with web.ThreadingHTTPServer(("127.0.0.1", 0), web.DashboardHandler) as server, \
            patch.object(EvidenceRecorder, "record", observed):
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            subprocess.run(["node", str(HERE / "check_21_7_3.cjs"), str(server.server_port),
                            str(out), Path(VIDEO).name], input=password, text=True, check=True, timeout=240)
        finally:
            server.shutdown()
            thread.join()
    report = json.loads((out / "browser.json").read_text(encoding="utf8"))
    reconcile(web.db, report, events)
    (out / "result.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print("OK ·", report["jpeg_verified"], "JPEG ·", len(report["audit"]), "quyết định ·", report["final_status"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    if not __debug__:
        parser.error("Cần bật assert")
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="datn2173-") as tmp:
        work = Path(tmp)
        stage(work)
        with chdir(work):
            run(work, out)
