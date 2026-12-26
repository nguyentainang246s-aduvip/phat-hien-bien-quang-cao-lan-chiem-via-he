"""Đối soát lần lưu ROI của Dashboard theo SHA-256, không ghi lại tệp khi phục hồi."""
from contextlib import closing, contextmanager, nullcontext
import logging
import secrets
import sqlite3

from roi.source import local_roi_path
from roi.storage import ROIConflict, revision, roi_write_lock

logger = logging.getLogger(__name__)


class AuditPending(Exception):
    """Cần hoàn tất nhật ký trước khi thay tiếp vùng của nguồn này."""


def _finish(db, conn, row, actual):
    # Cả nhật ký và việc lấy ý định khỏi hàng chờ cùng commit hoặc cùng rollback.
    if actual != row["old_revision"]:
        verified = actual == row["new_revision"]
        details = (row["summary"] if verified else "Phiên bản ROI đã khác, cần kiểm tra") + (
            f" | id={row['operation_id']} | nguồn={row['source_sha256']}"
            f" | cũ={row['old_revision'] or '-'} | mới={row['new_revision']}"
        )
        db.log_audit(row["username"], row["full_name"], row["role"],
                     "ROI_SAVE" if verified else "ROI_SAVE_UNVERIFIED", "roi", row["video"],
                     details, row["client_ip"], connection=conn, timestamp=row["timestamp"])
    deleted = conn.execute("DELETE FROM roi_audit_pending WHERE operation_id=?", (row["operation_id"],))
    if deleted.rowcount != 1:
        raise sqlite3.IntegrityError("Không thể hoàn tất nhật ký ROI")


def reconcile_roi_audits(db, digest=None, *, locked_path=None):
    """Trả True nếu còn phải đối soát. Không lấy khóa ghi khi không có việc."""
    pending = False
    try:
        with closing(db.get_connection()) as conn:
            query = "SELECT operation_id, source_sha256 FROM roi_audit_pending"
            jobs = (conn.execute(query).fetchall() if digest is None else
                    conn.execute(query + " WHERE source_sha256=?", (digest,)).fetchall())
            if jobs:
                conn.execute("PRAGMA synchronous=FULL")
            for job in jobs:
                try:
                    # Luôn khóa tệp trước giao dịch ghi DB để tránh chờ khóa lẫn nhau.
                    # Khi gọi publishing, write_roi đã giữ khóa của đúng tệp này.
                    path = local_roi_path(job["source_sha256"])
                    guard = nullcontext() if path == locked_path else roi_write_lock(path)
                    with guard, conn:
                        conn.execute("BEGIN IMMEDIATE")
                        row = conn.execute("SELECT * FROM roi_audit_pending WHERE operation_id=?",
                                           (job["operation_id"],)).fetchone()
                        if row:
                            _finish(db, conn, row, revision(path))
                except Exception:
                    logger.exception("Chưa đối soát được thao tác ROI %s", job["operation_id"])
                    pending = True
    except sqlite3.Error:
        logger.exception("Không đọc được hàng chờ nhật ký ROI")
        return True
    return pending


class ROISaveAudit:
    def __init__(self, db, actor, client_ip, video):
        self.db = db
        self.actor = actor
        self.client_ip = client_ip
        self.video = video
        self.operation_id = secrets.token_hex(16)
        self.pending = False

    @contextmanager
    def publishing(self, document, previous, proposed):
        digest = document["source_sha256"]
        if reconcile_roi_audits(self.db, digest, locked_path=local_roi_path(digest)):
            raise AuditPending
        published = False
        try:
            with closing(self.db.get_connection()) as conn:
                # Chỉ tăng độ bền cho kết nối ghi ROI, không đổi nhịp ghi của Monitor.
                conn.execute("PRAGMA synchronous=FULL")
                with conn:
                    conn.execute("""
                        INSERT INTO roi_audit_pending
                        (source_sha256, operation_id, old_revision, new_revision, video,
                         timestamp, username, full_name, role, client_ip, summary)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (digest, self.operation_id, previous, proposed, self.video,
                          document["created_at"], self.actor["username"], self.actor["full_name"],
                          self.actor["role"], self.client_ip,
                          f"Lưu {document['total_regions']} vùng ({document['total_points']} đỉnh)"))
                # Lệnh thay tệp chỉ chạy sau commit trên. Không để đối soát đọc
                # phiên bản cũ giữa lúc công bố và lúc hoàn tất nhật ký.
                with conn:
                    conn.execute("BEGIN IMMEDIATE")
                    row = conn.execute("SELECT * FROM roi_audit_pending WHERE operation_id=?",
                                       (self.operation_id,)).fetchone()
                    if row is None:
                        raise ROIConflict("Phiên lưu vùng đã thay đổi. Hãy mở lại video.")
                    yield
                    published = True
                    _finish(self.db, conn, row, proposed)
        except Exception:
            if not published:
                raise
            self.pending = True
            logger.exception("Đã thay tệp ROI, chờ ghi nhật ký %s", self.operation_id)
