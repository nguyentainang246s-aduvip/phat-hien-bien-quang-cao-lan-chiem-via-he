"""Thử HTTP trên loopback với SQLite và tài khoản thử riêng, không dùng DB vận hành."""
import argparse
from contextlib import closing, contextmanager
import hashlib
import http.client
import json
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
import threading
import time
from urllib.parse import urlencode

from monitor import cv2, digest, inputs, read_json, save, sources
from evaluate import rows
from dashboard import web_app as web


@contextmanager
def server_at(folder):
    web.DB_PATH = str(folder/"web.db")
    web.db = web.ViolationDatabase(web.DB_PATH)
    web._dashboard_cfg = web.with_overrides(web.load_settings(), db=web.DB_PATH, evidence_dir=str(folder/"ev"))
    with web.ThreadingHTTPServer(("127.0.0.1", 0),web.DashboardHandler) as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            worker.join()


class Browser:
    def __init__(self, port, role=None):
        self.port = port
        self.cookie = ""
        if role:
            username = "test14_"+role
            pwd = secrets.token_urlsafe(20)
            assert web.db.create_user(username,"Kiểm tra "+role,role,pwd)[0]
            user = self.request("/api/auth/login", dict(username=username,password=pwd))["user"]
            assert user["role"] == role and self.request("/api/auth/me")["authenticated"]

    def send(self, conn, path, data=None):
        headers = {"Origin":f"http://127.0.0.1:{self.port}"}
        if self.cookie:
            headers["Cookie"] = self.cookie
        if data is not None:
            headers["Content-Type"] = "application/json"
        conn.request("POST" if data is not None else "GET", path,
                     body=json.dumps(data).encode() if data is not None else None, headers=headers)
        return conn.getresponse()

    def request(self, path, data=None, status=200):
        with closing(http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)) as conn:
            with self.send(conn,path,data) as res:
                assert res.status == status, (path,res.status,status)
                cookie = res.getheader("Set-Cookie")
                if cookie:
                    self.cookie = cookie.split(";")[0]
                content = res.read()
                return json.loads(content) if res.getheader("Content-Type","").startswith("application/json") else content

    def stream(self, case, cycles=1):
        name = Path(case["video"]).name
        query = urlencode(dict(name=name,token=case["scene"],overlay=1,roi_crop=1,force_save=0))
        frames = case["frames"]*cycles
        snapshots = []
        with closing(http.client.HTTPConnection("127.0.0.1",self.port, timeout=45)) as conn:
            with self.send(conn,"/api/stream/video?"+query) as res:
                assert res.status == 200 and "multipart" in res.getheader("Content-Type")
                for n in range(1,frames+1):
                    assert res.readline() == b"--frame\r\n", (name,n)
                    assert res.readline().strip() == b"Content-Type: image/jpeg"
                    length = int(res.readline().split(b":")[1])
                    assert res.readline() == b"\r\n"
                    jpeg = res.read(length)
                    assert jpeg.startswith(b"\xff\xd8") and jpeg.endswith(b"\xff\xd9") and res.read(2)==b"\r\n"
                    if n % case["frames"] == case["frames"]-12:
                        info = self.request("/api/stream/telemetry?"+urlencode(dict(video=name)))
                        assert info["video"] == name and info["roi_crop_active"] and info["save_error_count"] == 0
                        snapshots.append({k:info[k] for k in ("current_frame","violations_count","saved_new_count",
                                                             "dup_skipped_count","save_error_count","roi_crop_active")})
        for _ in range(200):
            with web._STREAM_LOCK:
                if not web._ACTIVE_STREAM_TOKENS:
                    break
            time.sleep(0.05)
        else:
            raise AssertionError("Luồng chưa dừng")
        return dict(scene=case["scene"], mjpeg_frames=frames, snapshots=snapshots)


def review(port, officer, guest, folder):
    admin, lead = Browser(port,"admin"), Browser(port,"supervisor")
    assert admin.request("/api/users")
    officer.request("/api/users",status=403)
    officer.request("/api/audit-logs",status=403)
    lead.request("/api/users",status=403)
    log = []

    def decide(client, role, vid, previous, new, code, reason=""):
        reply = client.request(f"/api/violations/{vid}/status",
                               dict(status=new,expected_status=previous,dismiss_reason=reason),code)
        assert bool(reply["ok"]) == (code == 200)
        log.append(dict(role=role,id=vid,expected=previous,new=new,http=code))

    decide(guest,"guest",1,"pending","confirmed",401)
    decide(admin,"admin",1,"pending","confirmed",403)
    decide(officer,"officer",1,"pending","confirmed",200)
    decide(lead,"supervisor",1,"pending","dismissed",409)
    assert web.db.get_violation_by_id(1)["status"] == "confirmed"
    decide(officer,"officer",1,"confirmed","resolved",200)
    decide(officer,"officer",2,"pending","dismissed",200,"Kiểm thử mục 14")
    assert web.db.get_violation_by_id(2)["dismiss_reason"] == "Kiểm thử mục 14"
    decide(officer,"officer",2,"dismissed","pending",403)
    decide(lead,"supervisor",2,"dismissed","pending",200)
    status = officer.request("/api/stats")["violations_by_status"]
    assert status == {"pending":15,"resolved":1}
    logs = [r for r in lead.request("/api/audit-logs") if r["action"] == "STATUS_UPDATE"]
    assert len(logs) == 4
    for r, change in zip(reversed(logs), [t for t in log if t["http"]==200], strict=True):
        assert r["username"] == "test14_"+change["role"] and r["target_id"] == "#"+str(change["id"])
        assert r["details"].startswith(change["expected"]+" -> "+change["new"])

    # Bản sao dùng một lần. Hai thư mục A, B và ảnh Web gốc không bị sửa.
    original = Path(web.db.get_violation_by_id(1)["full_image_path"])
    copy = folder/"copy.jpg"
    copy.write_bytes(original.read_bytes()+b"TEST")
    with closing(web.db.get_connection()) as db:
        db.execute("UPDATE violations SET full_image_path=? WHERE id=1",(str(copy),))
        db.commit()
    mismatch = lead.request("/api/violations/1/verify")["reason"]
    assert mismatch == "HASH_MISMATCH_TAMPERED"
    for client in (officer,lead,admin):
        client.request("/api/auth/logout",{})
        assert not client.request("/api/auth/me")["authenticated"]
    return dict(decisions=log, audit_status_updates=len(logs), final_status=status,
                changed_copy=mismatch, logged_out=3)


def check(out, folder, port):
    guest, officer = Browser(port), Browser(port,"officer")
    assert b"reviewDialog" in guest.request("/")
    assert not guest.request("/api/auth/me")["authenticated"]
    expected = [e for e in rows(out/"alerts.csv") if e["mode"]=="B"]
    expected_files = {(r["db_id"],r["layer"]):r["sha256"] for r in rows(out/"evidence.csv") if r["mode"]=="B"}
    clips, verified, image_count = [], [], 0
    for case in inputs():
        events = [e for e in expected if int(e["scene"]) == case["scene"]]
        player = officer.stream(case, cycles=2 if case["scene"]==1 else 1)
        print(player,flush=True)
        for i, snapshot in enumerate(player["snapshots"]):
            assert snapshot["saved_new_count"] == len(events) and snapshot["dup_skipped_count"] == i*len(events)
        clips.append(player)
        records = [r for r in officer.request("/api/violations?status=pending") if r["camera_id"]==case["camera"]]
        assert len(records) == len(events)
        for e in events:
            box = json.loads(e["bbox"])
            r, = [r for r in records if r["track_id"]==int(e["track"]) and
                  [r["bbox_"+k] for k in ("x1","y1","x2","y2")]==box]
            records.remove(r)
            assert r["confidence"] == round(float(e["confidence"]),2) and r["overlap_pct"] == float(e["roi_pct"])
            result = officer.request(f"/api/violations/{r['id']}/verify")
            assert result["valid"] and result["reason"] == "VERIFIED_INTACT"
            for layer, key in (("raw","raw"),("crops","crop"),("records","full")):
                blob = officer.request(r[key+"_image_path"])
                assert blob.startswith(b"\xff\xd8")
                sha = hashlib.sha256(blob).hexdigest()
                if layer=="records":
                    assert sha == result["stored_sha256"]
                else:
                    assert sha == expected_files[e["db_id"],layer]
                image_count += 1
            verified.append(dict(ref=e["ref"],web_id=r["id"],record_sha256=result["stored_sha256"]))
    stats = officer.request("/api/stats")
    assert stats["total_violations"] == len(verified) == 16
    assert len(list((folder/"ev").rglob("*.jpg"))) == image_count == 48
    anonymous = guest.request("/api/violations")
    assert len(anonymous)==len(verified)
    assert guest.request(anonymous[0]["raw_image_path"]).startswith(b"\xff\xd8")
    checks = review(port,officer,guest,folder)
    return dict(mode="B",clips=clips,web_records=verified,images=image_count,anonymous_list=len(anonymous),
                anonymous_raw_read=True,**checks)


def main(out):
    cv2.setNumThreads(1)
    assert read_json(out/"monitor.json")["sha256"] == sources()
    with TemporaryDirectory(dir=out,prefix="w") as temp:
        folder = Path(temp)
        with server_at(folder) as port:
            summary = check(out,folder,port)
    assert all(digest(out/r["path"])==r["sha256"] for r in rows(out/"evidence.csv"))
    save(out/"dashboard.json",summary)
    print("HTTP OK",summary["images"],summary["audit_status_updates"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    main(parser.parse_args().out.resolve())
