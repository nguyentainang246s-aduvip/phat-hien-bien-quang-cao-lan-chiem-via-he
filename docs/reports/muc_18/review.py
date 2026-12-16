"""Diễn tập trên bản sao tách biệt của DB và ảnh vừa tạo, không chạm hồ sơ vận hành."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "muc_14"))
from dashboard_check import Browser, server_at, web
from monitor import digest, read_json, save


def copy_session(source, folder):
    with closing(sqlite3.connect((source / "events.db").as_uri() + "?mode=ro", uri=True)) as original, \
            closing(sqlite3.connect(folder / "web.db")) as clone:
        original.backup(clone)
        rows = clone.execute("SELECT id,raw_image_path,crop_image_path,full_image_path,status FROM violations").fetchall()
        assert len(rows) == 4
        for vid, raw, crop, full, status in rows:
            assert status == "pending"
            paths = []
            for name in (raw, crop, full):
                src = Path(name).resolve()
                dst = folder / "ev" / src.relative_to(source / "ev")
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
                assert digest(src) == digest(dst)
                paths.append(str(dst))
            clone.execute("UPDATE violations SET raw_image_path=?, crop_image_path=?, full_image_path=? WHERE id=?",
                          (*paths, vid))
        clone.commit()


def review(out):
    source = out / "skip11"
    summary = read_json(source / "summary.json")
    assert summary["audit"]["expected_once"]
    expected = {e["db_id"]: e["images"] for e in summary["audit"]["events"] if e["new"]}
    assert set(expected) == {1, 2, 3, 4}
    report = {"decisions": [], "images": 0, "verified": 0}
    with TemporaryDirectory(prefix="review18-", dir=out) as temp:
        folder = Path(temp)
        copy_session(source, folder)
        with server_at(folder) as port:
            def login(role):
                name = "trial18_" + role
                secret = secrets.token_urlsafe(20)
                assert web.db.create_user(name, "Thử " + role, role, secret)[0]
                client = Browser(port)
                user = client.request("/api/auth/login", dict(username=name, password=secret))["user"]
                assert user["role"] == role
                return client

            guest = Browser(port)
            admin, officer, lead = (login(r) for r in ("admin", "officer", "supervisor"))
            pending = officer.request("/api/violations?status=pending")
            assert len(pending) == 4
            for row in pending:
                vid = row["id"]
                result = officer.request(f"/api/violations/{vid}/verify")
                assert result["valid"] and result["reason"] == "VERIFIED_INTACT"
                report["verified"] += 1
                for layer, field in (("records", "full"), ("raw", "raw"), ("crops", "crop")):
                    data = officer.request(row[field + "_image_path"])
                    assert data.startswith(b"\xff\xd8")
                    assert hashlib.sha256(data).hexdigest() == expected[vid][layer]["sha256"]
                    report["images"] += 1

            def decide(client, role, vid, previous, target, status):
                result = client.request(f"/api/violations/{vid}/status",
                                        dict(expected_status=previous, status=target, dismiss_reason="Thử mục 18"), status)
                assert bool(result["ok"]) == (status == 200)
                report["decisions"].append(dict(role=role, id=vid, previous=previous, target=target, http=status))

            decide(guest, "guest", 1, "pending", "confirmed", 401)
            decide(admin, "admin", 1, "pending", "confirmed", 403)
            officer.request("/api/audit-logs", status=403)
            assert admin.request("/api/users")
            password = secrets.token_urlsafe(20)
            assert web.db.create_user("review18", "Cán bộ kiểm thử", "officer", password)[0]
            browser = subprocess.run([os.environ.get("NODE", "node"), str(HERE / "review.cjs"), str(port), str(out)],
                                     input=password, text=True, capture_output=True, encoding="utf8", timeout=90)
            if browser.returncode:
                raise RuntimeError(browser.stderr.replace(password, "***"))
            report["ui"] = json.loads(browser.stdout)
            assert web.db.get_violation_by_id(1)["status"] == "resolved"
            assert web.db.get_violation_by_id(2)["dismiss_reason"]
            decide(lead, "supervisor", 1, "pending", "confirmed", 409)
            decide(officer, "officer", 2, "dismissed", "pending", 403)
            decide(lead, "supervisor", 2, "dismissed", "pending", 200)
            report["after_review"] = officer.request("/api/stats")["violations_by_status"]
            assert report["after_review"] == {"pending": 3, "resolved": 1}
            logs = [r for r in lead.request("/api/audit-logs") if r["action"] == "STATUS_UPDATE"]
            expected_actions = [("review18", "#1", "pending -> confirmed"),
                                ("review18", "#2", "pending -> dismissed"),
                                ("review18", "#1", "confirmed -> resolved"),
                                ("trial18_supervisor", "#2", "dismissed -> pending")]
            for entry, (actor, vid, msg) in zip(reversed(logs), expected_actions, strict=True):
                assert entry["username"] == actor and entry["target_id"] == vid and entry["details"].startswith(msg)
            report["audit"] = expected_actions
            # Thử âm chỉ trên ảnh bản sao trong thư mục tạm.
            path = Path(web.db.get_violation_by_id(1)["full_image_path"]).resolve()
            assert path.is_relative_to(folder / "ev/records")
            with path.open("ab") as f:
                f.write(b"TEST_COPY")
            result = lead.request("/api/violations/1/verify")
            assert not result["valid"] and result["reason"] == "HASH_MISMATCH_TAMPERED"
            report["altered_copy"] = result["reason"]
            for client in (admin, officer, lead):
                client.request("/api/auth/logout", {})
                assert not client.request("/api/auth/me")["authenticated"]
    with closing(sqlite3.connect((source / "events.db").as_uri() + "?mode=ro", uri=True)) as db:
        assert db.execute("SELECT status,count(*) FROM violations GROUP BY status").fetchall() == [("pending", 4)]
    for images in expected.values():
        for image in images.values():
            assert digest(out / image["path"]) == image["sha256"]
    report["original_pending"] = 4
    report["original_images_intact"] = 12
    save(out / "review.json", report)
    print("OK", report["ui"], report["after_review"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    if not __debug__:
        parser.error("Không dùng -O")
    review(parser.parse_args().out.resolve())
