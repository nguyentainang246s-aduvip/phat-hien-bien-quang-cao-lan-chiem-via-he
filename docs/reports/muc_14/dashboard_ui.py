"""Chạy thao tác trình duyệt trên bản sao SQLite B. Cần Node, Playwright và Edge."""
import argparse
from contextlib import closing
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
from tempfile import TemporaryDirectory

from monitor import HERE, digest, save
from dashboard_check import server_at, web


def main(out):
    original = out/"B/events.db"
    assert original.is_file()
    with TemporaryDirectory(dir=out,prefix="ui") as tmp:
        folder = Path(tmp)
        with closing(sqlite3.connect(original.as_uri()+"?mode=ro",uri=True)) as source, \
             closing(sqlite3.connect(folder/"web.db")) as copy:
            source.backup(copy)
        with server_at(folder) as port:
            web._dashboard_cfg = web.with_overrides(web._dashboard_cfg, evidence_dir=str(out/"B/evidence"))
            password = secrets.token_urlsafe(20)
            assert web.db.create_user("ui14","Cán bộ kiểm thử","officer",password)[0]
            result = subprocess.run([os.environ.get("NODE","node"),str(HERE/"dashboard_ui.cjs"),str(port),str(out)],
                                    input=password, capture_output=True, text=True, encoding="utf8", timeout=90)
            if result.returncode:
                raise RuntimeError(result.stderr.replace(password,"***"))
            stats = web.db.get_statistics()["violations_by_status"]
            assert stats == {"pending":14,"dismissed":1,"confirmed":1}
            audit = [r for r in web.db.get_audit_logs() if r["action"]=="STATUS_UPDATE"]
            assert len(audit)==2 and all(r["username"]=="ui14" for r in audit)
    with closing(sqlite3.connect(original.as_uri()+"?mode=ro",uri=True)) as db:
        assert db.execute("SELECT count(*) FROM violations WHERE status='pending'").fetchone()[0]==16
    report = dict(copy_status=stats, audit_changes=len(audit), original_pending=16,
                  browser=result.stdout.strip(), sha256={p:digest(p) for p in (
                      "src/dashboard/web_app.py","src/dashboard/dashboard.css","src/dashboard/review.js")})
    save(out/"dashboard_ui.json",report)
    print(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    main(parser.parse_args().out.resolve())
