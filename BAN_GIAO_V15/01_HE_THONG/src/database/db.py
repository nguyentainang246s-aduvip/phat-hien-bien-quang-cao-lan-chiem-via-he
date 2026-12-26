"""
==============================================================================
ĐỒ ÁN TỐT NGHIỆP: PHÁT HIỆN BIỂN HIỆU/BIỂN QUẢNG CÁO LẤN CHIẾM VỈA HÈ QUA CCTV
Chủ đề: Database Management & Violation Records
TASK: 24 - Xây dựng Module database/db.py (Quản lý CSDL SQLite)
==============================================================================
"""

from contextlib import closing
import hashlib
import hmac
import logging
import os
import secrets
import sqlite3
from datetime import datetime

if __package__ == "src.database":
    from ..incident import same_sign_box
else:
    from incident import same_sign_box

logger = logging.getLogger(__name__)

VALID_ROLES = ("admin", "officer", "supervisor")
MAX_DISMISS_REASON = 300


def hash_password(password: str) -> str:
    """Băm mật khẩu an toàn bằng scrypt (Python stdlib, chống rainbow table & brute-force)."""
    salt = secrets.token_hex(16)
    dk = hashlib.scrypt(
        password.encode("utf-8"),
        salt=bytes.fromhex(salt),
        n=16384,
        r=8,
        p=1,
        dklen=32,
    )
    return f"scrypt${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Xác thực mật khẩu so sánh constant-time (chống timing attack)."""
    if not password or not stored_hash or not stored_hash.startswith("scrypt$"):
        return False
    parts = stored_hash.split("$")
    if len(parts) != 3:
        return False
    _, salt_hex, expected_hex = parts
    try:
        dk = hashlib.scrypt(
            password.encode("utf-8"),
            salt=bytes.fromhex(salt_hex),
            n=16384,
            r=8,
            p=1,
            dklen=32,
        )
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        return False


def _compute_sha256(filepath: str) -> str:
    """Tính mã băm SHA-256 của tệp vật lý (trả về chuỗi rỗng nếu tệp chưa tồn tại)."""
    if not filepath or not os.path.isfile(filepath):
        return ""
    h = hashlib.sha256()
    try:
        with open(filepath, "rb") as f:
            while chunk := f.read(65536):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return ""


class EvidenceIntegrityError(ValueError):
    """Bằng chứng chưa đủ điều kiện xác nhận hoặc đánh dấu đã xử lý."""

    def __init__(self, check):
        self.layer = check["layer"]
        self.reason = check["reason"]
        super().__init__(f"{self.layer}: {self.reason}")


def _frame_dimensions(frame_size):
    """Kích thước toàn khung (rộng, cao). API cũ không truyền thông tin này."""
    if frame_size is None:
        return None, None
    if (not isinstance(frame_size, (tuple, list)) or len(frame_size) != 2
            or any(type(value) is not int or value <= 0 for value in frame_size)):
        raise ValueError("Kích thước khung hình cần hai số nguyên dương (rộng, cao).")
    return tuple(frame_size)


class ViolationDatabase:
    """
    Quản lý cơ sở dữ liệu SQLite lưu trữ lịch sử các vụ vi phạm lấn chiếm vỉa hè.
    Hỗ trợ truy vấn nhanh theo Camera, Thời gian và phục vụ hiển thị lên Web Dashboard.
    """
    def __init__(self, db_path: str = "data/surveillance.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path) or ".", exist_ok=True)
        self.init_tables()

    def get_connection(self):
        """Tạo kết nối SQLite với Row Factory và busy_timeout chống lỗi database is locked khi đa tiến trình."""
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA busy_timeout=10000;")
            conn.execute("PRAGMA synchronous=NORMAL;")
        except Exception as e:
            logger.warning("Không thể thiết lập PRAGMA SQLite (%s).", e)
        return conn

    def init_tables(self):
        """Khởi tạo bảng violations, kích hoạt WAL Mode 1 lần và tự động migrate cột mới."""
        conn = self.get_connection()
        try:
            try:
                conn.execute("PRAGMA journal_mode=WAL;")
            except Exception as e:
                logger.warning("Không thể kích hoạt SQLite WAL mode (%s).", e)
            # Hai tiến trình monitor và Web có thể nâng cấp cùng một DB khi khởi động.
            conn.execute("BEGIN IMMEDIATE")
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS violations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    camera_id TEXT NOT NULL,
                    track_id INTEGER NOT NULL,
                    timestamp DATETIME NOT NULL,
                    violation_type TEXT DEFAULT 'lan_chiem_via_he',
                    confidence REAL,
                    overlap_pct REAL,
                    bbox_x1 INTEGER,
                    bbox_y1 INTEGER,
                    bbox_x2 INTEGER,
                    bbox_y2 INTEGER,
                    frame_width INTEGER,
                    frame_height INTEGER,
                    sidewalk_index INTEGER DEFAULT 1,
                    status TEXT DEFAULT 'pending',
                    reviewed_by TEXT DEFAULT NULL,
                    dismiss_reason TEXT DEFAULT NULL,
                    reviewed_at DATETIME DEFAULT NULL,
                    full_image_path TEXT,
                    crop_image_path TEXT,
                    raw_image_path TEXT DEFAULT '',
                    evidence_sha256 TEXT DEFAULT '',
                    raw_sha256 TEXT DEFAULT '',
                    crop_sha256 TEXT DEFAULT '',
                    supplements_id INTEGER REFERENCES violations(id),
                    created_at DATETIME DEFAULT (datetime('now', 'localtime'))
                )
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_camera ON violations(camera_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON violations(timestamp)")
            
            # Tự động kiểm tra và thêm từng cột mới nếu bảng đã tồn tại từ phiên bản cũ
            cursor.execute("PRAGMA table_info(violations)")
            existing_columns = {row[1] for row in cursor.fetchall()}
            
            new_columns = [
                ("bbox_x1", "INTEGER"),
                ("bbox_y1", "INTEGER"),
                ("bbox_x2", "INTEGER"),
                ("bbox_y2", "INTEGER"),
                ("frame_width", "INTEGER"),
                ("frame_height", "INTEGER"),
                ("sidewalk_index", "INTEGER DEFAULT 1"),
                ("status", "TEXT DEFAULT 'pending'"),
                ("reviewed_by", "TEXT DEFAULT NULL"),
                ("dismiss_reason", "TEXT DEFAULT NULL"),
                ("reviewed_at", "DATETIME DEFAULT NULL"),
                ("raw_image_path", "TEXT DEFAULT ''"),
                ("evidence_sha256", "TEXT DEFAULT ''"),
                ("raw_sha256", "TEXT DEFAULT ''"),
                ("crop_sha256", "TEXT DEFAULT ''"),
                ("supplements_id", "INTEGER REFERENCES violations(id)"),
            ]
            
            for col_name, col_type in new_columns:
                if col_name not in existing_columns:
                    cursor.execute(f"ALTER TABLE violations ADD COLUMN {col_name} {col_type}")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_status ON violations(status)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_supplements ON violations(supplements_id)")

            # Bảng tài khoản người dùng & phân quyền RBAC (admin / officer / supervisor)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    full_name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    is_active INTEGER DEFAULT 1,
                    created_at DATETIME DEFAULT (datetime('now', 'localtime'))
                )
            """)

            # Bảng Nhật ký Kiểm toán bất biến (Audit Trail — chỉ ghi thêm, không xóa/sửa)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME NOT NULL,
                    username TEXT NOT NULL,
                    full_name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    action TEXT NOT NULL,
                    target_type TEXT DEFAULT '',
                    target_id TEXT DEFAULT '',
                    details TEXT DEFAULT '',
                    client_ip TEXT DEFAULT ''
                )
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_logs(timestamp)")
            # Một ý định đã commit cho mỗi nguồn, còn lại tới khi đối soát tệp ROI.
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS roi_audit_pending (
                    source_sha256 TEXT PRIMARY KEY,
                    operation_id TEXT NOT NULL UNIQUE,
                    old_revision TEXT NOT NULL,
                    new_revision TEXT NOT NULL,
                    video TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    username TEXT NOT NULL,
                    full_name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    client_ip TEXT NOT NULL,
                    summary TEXT NOT NULL
                )
            """)

            # Khởi tạo sẵn 3 tài khoản mẫu đại diện 3 vai trò nếu bảng users đang trống
            cursor.execute("SELECT COUNT(*) FROM users")
            if cursor.fetchone()[0] == 0:
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                default_users = [
                    ("admin", "Kỹ thuật viên Quản trị (Admin)", "admin", hash_password("admin123"), 1, now_str),
                    ("canbo", "Cán bộ Thẩm định Đội TTĐT", "officer", hash_password("canbo123"), 1, now_str),
                    ("doitruong", "Đội trưởng Đội TTĐT (Supervisor)", "supervisor", hash_password("doitruong123"), 1, now_str),
                ]
                cursor.executemany(
                    "INSERT INTO users (username, full_name, role, password_hash, is_active, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    default_users,
                )

            conn.commit()
        finally:
            conn.close()

    def insert_violation(self, camera_id: str, track_id: int, timestamp: str, 
                         confidence: float, overlap_pct: float, 
                         full_image_path: str, crop_image_path: str = "",
                         violation_type: str = "lan_chiem_via_he",
                         bbox: tuple = None, sidewalk_index: int = 1,
                         raw_image_path: str = "", evidence_sha256: str = "", *,
                         raw_sha256: str = "", crop_sha256: str = "",
                         deduplicate: bool = False, frame_size: tuple[int, int] | None = None) -> int | None:
        """Trả ID sau commit. Khi bật kiểm tra trùng, None nghĩa là đã có hồ sơ."""

        x1, y1, x2, y2 = bbox if bbox else (0, 0, 0, 0)
        width, height = _frame_dimensions(frame_size)
        computed_hash = evidence_sha256 or _compute_sha256(full_image_path)
        # Chỉ tính khi tạo hồ sơ mới. Không lấy ảnh hiện tại làm chuẩn cho hồ sơ cũ.
        raw_hash = raw_sha256 or _compute_sha256(raw_image_path)
        crop_hash = crop_sha256 or _compute_sha256(crop_image_path)
        supplements_id = None
        sql = """
            INSERT INTO violations (
                camera_id, track_id, timestamp, violation_type, 
                confidence, overlap_pct, full_image_path, crop_image_path,
                bbox_x1, bbox_y1, bbox_x2, bbox_y2, sidewalk_index,
                frame_width, frame_height,
                raw_image_path, evidence_sha256, raw_sha256, crop_sha256, supplements_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        conn = self.get_connection()
        try:
            if deduplicate:
                # Chỉ khóa giao dịch ghi ngắn, không giữ khóa trong lúc mã hóa JPEG.
                conn.execute("PRAGMA busy_timeout=250")
                conn.execute("BEGIN IMMEDIATE")
                duplicate, supplements_id = self._incident_match(conn, camera_id, bbox, width, height)
                if duplicate:
                    conn.rollback()
                    return None
            cursor = conn.cursor()
            cursor.execute(sql, (
                camera_id, track_id, timestamp, violation_type,
                round(confidence, 2), round(overlap_pct, 1),
                full_image_path, crop_image_path,
                x1, y1, x2, y2, sidewalk_index,
                width, height,
                raw_image_path or "", computed_hash, raw_hash, crop_hash, supplements_id
            ))
            if cursor.rowcount != 1:
                raise sqlite3.IntegrityError("SQLite không chèn đúng một hồ sơ")
            conn.commit()
            return cursor.lastrowid
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    @staticmethod
    def _check_evidence(row):
        """Đối chiếu các lớp đã đăng ký khi ghi. Giữ các trường ảnh phủ cho client cũ."""
        layers = {}
        for name, hash_key in (("full", "evidence_sha256"), ("raw", "raw_sha256"), ("crop", "crop_sha256")):
            path, stored = row[name + "_image_path"] or "", row[hash_key] or ""
            if not path and not stored:
                continue
            actual = _compute_sha256(path)
            if not actual:
                reason = "FILE_MISSING" if not os.path.isfile(path) else "FILE_UNREADABLE"
            elif not stored:
                reason = "NO_HASH_RECORDED"
            elif actual != stored:
                reason = "HASH_MISMATCH_TAMPERED"
            else:
                reason = "VERIFIED_INTACT"
            layers[name] = dict(valid=reason == "VERIFIED_INTACT", reason=reason, actual_sha256=actual)

        bad = next((name for name, item in layers.items() if not item["valid"]), None)
        valid = bool(layers) and bad is None
        return dict(found=True, valid=valid, layers=layers, layer=bad if layers else "full",
                    reason=layers[bad]["reason"] if bad else ("VERIFIED_INTACT" if layers else "FILE_MISSING"),
                    full_image_path=row["full_image_path"] or "", stored_sha256=row["evidence_sha256"] or "",
                    actual_sha256=layers.get("full", {}).get("actual_sha256", ""))

    def verify_evidence_integrity(self, violation_id: int) -> dict:
        row = self.get_violation_by_id(violation_id)
        if row is None:
            return {"found": False, "valid": False, "reason": "RECORD_NOT_FOUND"}
        return self._check_evidence(row)

    def is_duplicate_violation(self, camera_id: str, bbox: tuple, time_window_minutes: int = None,
                               *, frame_size: tuple[int, int] | None = None) -> bool:
        """Chỉ chặn nếu đã có bằng chứng hợp lệ hoặc còn trong hạn bác bỏ."""
        width, height = _frame_dimensions(frame_size)
        conn = self.get_connection()
        try:
            duplicate, _ = self._incident_match(conn, camera_id, bbox, width, height, time_window_minutes)
            return duplicate
        finally:
            conn.close()

    def _incident_match(self, conn, camera_id, bbox, width, height, time_window_minutes=None):
        """Trả cờ trùng và ID hồ sơ hỏng cần bổ sung. Kiểm tra lại dưới khóa ghi."""
        if not bbox:
            return False, None
        x1, y1, x2, y2 = bbox
        window = (f"-{time_window_minutes} minutes" if time_window_minutes and time_window_minutes > 0
                  else "-24 hours")
        # Chiếu hộp cũ sang khung hiện tại trước cả lọc giao nhau và so IoU.
        # Giữ độ chính xác dưới pixel. Nếu thiếu kích thước thì so pixel như trước.
        candidates = conn.execute("""
            WITH projected AS (
                SELECT v.*,
                       COALESCE(bbox_x1 * 1.0 * :w / frame_width, bbox_x1) AS px1,
                       COALESCE(bbox_y1 * 1.0 * :h / frame_height, bbox_y1) AS py1,
                       COALESCE(bbox_x2 * 1.0 * :w / frame_width, bbox_x2) AS px2,
                       COALESCE(bbox_y2 * 1.0 * :h / frame_height, bbox_y2) AS py2
                FROM violations v
                WHERE camera_id = :camera
                  AND (status IN ('pending', 'confirmed') OR (
                       status = 'dismissed'
                       AND COALESCE(reviewed_at, timestamp) >= datetime('now', 'localtime', :window)))
                  AND NOT EXISTS (SELECT 1 FROM violations newer WHERE newer.supplements_id = v.id)
            )
            SELECT * FROM projected
            WHERE px1 < :x2 AND px2 > :x1 AND py1 < :y2 AND py2 > :y1
            ORDER BY id DESC
        """, dict(camera=camera_id, w=width, h=height, x1=x1, y1=y1, x2=x2, y2=y2, window=window))
        damaged_id = None
        for row in candidates:
            other = (row["px1"], row["py1"], row["px2"], row["py2"])
            if not same_sign_box(bbox, other):
                continue
            if row["status"] == "dismissed" or self._check_evidence(row)["valid"]:
                return True, None
            if damaged_id is None:
                damaged_id = row["id"]
        return False, damaged_id

    def find_evidence_record(self, camera_id, path):
        """Đối chiếu tên ảnh duy nhất nếu không rõ lần commit vừa rồi có thành công."""
        conn = self.get_connection()
        try:
            row = conn.execute("""
                SELECT id FROM violations WHERE camera_id = ?
                AND ? IN (full_image_path, raw_image_path, crop_image_path)
            """, (camera_id, path)).fetchone()
            return row[0] if row else None
        finally:
            conn.close()

    def update_violation_status(
        self, violation_id: int, new_status: str, reviewed_by: str = None,
        dismiss_reason: str = None, *, expected_status: str = None,
        actor: dict = None, client_ip: str = "",
    ) -> bool:
        """Quyết định và nhật ký cùng commit. False khi hồ sơ không còn đúng trạng thái."""
        if new_status not in {"pending", "confirmed", "dismissed", "resolved"}:
            return False
        with closing(self.get_connection()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT * FROM violations WHERE id = ?", (violation_id,)).fetchone()
            if not row or (expected_status is not None and row["status"] != expected_status):
                return False
            old_status = row["status"]
            if new_status == old_status:
                return False
            if new_status in ("confirmed", "resolved"):
                check = self._check_evidence(row)
                if not check["valid"]:
                    raise EvidenceIntegrityError(check)
            reviewed_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            changed = conn.execute("""
                UPDATE violations
                SET status = ?, reviewed_by = COALESCE(?, reviewed_by),
                    dismiss_reason = ?, reviewed_at = ?
                WHERE id = ? AND status = ?
            """, (new_status, reviewed_by, dismiss_reason, reviewed_at, violation_id, old_status))
            if changed.rowcount != 1:
                return False
            actor = actor or dict(username="system", full_name=reviewed_by, role="system")
            details = f"{old_status} -> {new_status}"
            if dismiss_reason:
                details += f" | Lý do: {dismiss_reason}"
            self.log_audit(actor["username"], actor["full_name"], actor["role"], "STATUS_UPDATE",
                           "violation", f"#{violation_id}", details, client_ip,
                           connection=conn, timestamp=reviewed_at)
        return True

    def get_violations(self, camera_id: str = None, date_str: str = None, status: str = None, limit: int = 100) -> list:
        """
        Truy vấn danh sách vi phạm có lọc theo camera, ngày hoặc trạng thái.
        """
        query = """SELECT v.*,
                   (SELECT newer.id FROM violations newer WHERE newer.supplements_id = v.id
                    ORDER BY newer.id DESC LIMIT 1) AS supplemented_by
                   FROM violations v WHERE 1=1"""
        params = []

        if camera_id:
            query += " AND camera_id = ?"
            params.append(camera_id)

        if date_str:
            query += " AND DATE(timestamp) = DATE(?)"
            params.append(date_str)

        if status and status != "all":
            query += " AND status = ?"
            params.append(status)

        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)

        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_statistics(self, date_str: str = None) -> dict:
        """
        Thống kê tổng quan phục vụ Dashboard.
        Hỗ trợ lọc theo ngày cụ thể (YYYY-MM-DD) nếu truyền date_str.
        """
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            date_filter = " WHERE DATE(timestamp) = DATE(?)" if date_str else ""
            params = (date_str,) if date_str else ()
            
            # Tổng số vụ
            cursor.execute(f"SELECT COUNT(*) FROM violations{date_filter}", params)
            total = cursor.fetchone()[0]

            # Số vụ hôm nay (hoặc ngày hiện tại)
            cursor.execute("SELECT COUNT(*) FROM violations WHERE DATE(timestamp) = DATE('now', 'localtime')")
            today = cursor.fetchone()[0]

            # Thống kê theo camera
            cursor.execute(f"SELECT camera_id, COUNT(*) as count FROM violations{date_filter} GROUP BY camera_id", params)
            by_cam = {row["camera_id"]: row["count"] for row in cursor.fetchall()}

            # Thống kê theo trạng thái (Pending, Confirmed, Dismissed, Resolved)
            cursor.execute(f"SELECT status, COUNT(*) as count FROM violations{date_filter} GROUP BY status", params)
            by_status = {row["status"]: row["count"] for row in cursor.fetchall()}

            return {
                "total_violations": total,
                "today_violations": today,
                "violations_by_camera": by_cam,
                "violations_by_status": by_status,
                "filter_date": date_str
            }
        finally:
            conn.close()

    def get_available_dates(self) -> list:
        """
        Lấy danh sách các ngày có ghi nhận vi phạm kèm số lượng hồ sơ.
        """
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT DATE(timestamp) as viol_date, COUNT(*) as count 
                FROM violations 
                WHERE timestamp IS NOT NULL 
                GROUP BY DATE(timestamp) 
                ORDER BY viol_date DESC
            """)
            rows = cursor.fetchall()
            return [{"date": row["viol_date"], "count": row["count"]} for row in rows if row["viol_date"]]
        finally:
            conn.close()

    def get_violation_by_id(self, violation_id: int):
        """Lấy chi tiết 1 hồ sơ vi phạm theo ID."""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM violations WHERE id = ?", (violation_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    # =========================================================================
    # QUẢN LÝ NGƯỜI DÙNG (RBAC) & NHẬT KÝ KIỂM TOÁN (AUDIT TRAIL)
    # =========================================================================

    def authenticate_user(self, username: str, password: str):
        """Xác thực đăng nhập, trả về thông tin người dùng (không kèm password_hash) hoặc None."""
        uname = (username or "").strip().lower()
        if not uname or not password:
            return None
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, username, full_name, role, password_hash, is_active FROM users WHERE LOWER(username) = ?",
                (uname,),
            )
            row = cursor.fetchone()
            if not row or not row["is_active"]:
                return None
            if not verify_password(password, row["password_hash"]):
                return None
            return {
                "id": row["id"],
                "username": row["username"],
                "full_name": row["full_name"],
                "role": row["role"],
                "is_active": bool(row["is_active"]),
            }
        finally:
            conn.close()

    def list_users(self) -> list:
        """Liệt kê toàn bộ tài khoản (ẩn password_hash)."""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, username, full_name, role, is_active, created_at FROM users ORDER BY id ASC"
            )
            return [
                {
                    "id": r["id"],
                    "username": r["username"],
                    "full_name": r["full_name"],
                    "role": r["role"],
                    "is_active": bool(r["is_active"]),
                    "created_at": r["created_at"],
                }
                for r in cursor.fetchall()
            ]
        finally:
            conn.close()

    def create_user(self, username: str, full_name: str, role: str, password: str, *,
                    actor=None, client_ip="") -> tuple:
        """Tạo tài khoản mới với vai trò hợp lệ (admin / officer / supervisor)."""
        uname = (username or "").strip().lower()
        fname = (full_name or "").strip()[:80]
        r_clean = (role or "").strip().lower()
        if not uname or len(uname) < 3 or len(uname) > 32 or not uname.replace("_", "").isalnum():
            return False, "Tên đăng nhập phải từ 3–32 ký tự (chữ, số hoặc gạch dưới)."
        if not fname:
            return False, "Họ tên không được để trống."
        if r_clean not in VALID_ROLES:
            return False, f"Vai trò không hợp lệ (chỉ nhận: {', '.join(VALID_ROLES)})."
        if not password or len(password) < 6:
            return False, "Mật khẩu tối thiểu 6 ký tự."

        message = f"Đã tạo tài khoản @{uname} ({r_clean})."
        with closing(self.get_connection()) as conn, conn:
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            try:
                conn.execute(
                    "INSERT INTO users (username, full_name, role, password_hash, is_active, created_at) VALUES (?, ?, ?, ?, 1, ?)",
                    (uname, fname, r_clean, hash_password(password), now_str),
                )
            except sqlite3.IntegrityError:
                return False, f"Tên đăng nhập '@{uname}' đã tồn tại."
            if actor:
                self.log_audit(actor["username"], actor["full_name"], actor["role"], "USER_CREATE",
                               "user", uname, message, client_ip, connection=conn, timestamp=now_str)
        return True, message

    def set_user_active(self, username: str, is_active: bool, *, actor=None, client_ip="") -> bool:
        """Khóa hoặc mở khóa tài khoản (không cho phép tự khóa tài khoản admin mặc định)."""
        uname = (username or "").strip().lower()
        if uname == "admin" and not is_active:
            return False
        with closing(self.get_connection()) as conn, conn:
            cursor = conn.execute(
                "UPDATE users SET is_active = ? WHERE LOWER(username) = ?",
                (1 if is_active else 0, uname),
            )
            if cursor.rowcount != 1:
                return False
            if actor:
                self.log_audit(actor["username"], actor["full_name"], actor["role"], "USER_TOGGLE",
                               "user", uname, f"is_active={is_active}", client_ip, connection=conn)
        return True

    def log_audit(
        self,
        username: str,
        full_name: str,
        role: str,
        action: str,
        target_type: str = "",
        target_id: str = "",
        details: str = "",
        client_ip: str = "",
        *,
        connection=None,
        timestamp=None,
    ):
        """Nếu có kết nối, bên gọi chịu trách nhiệm commit hoặc rollback cả giao dịch."""
        # Phần mô tả chuyển trạng thái nằm ngoài giới hạn của lý do bác bỏ.
        details_limit = MAX_DISMISS_REASON + len("confirmed -> dismissed | Lý do: ") if action == "STATUS_UPDATE" else 300
        values = (
            timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            str(username or "system")[:40], str(full_name or "")[:80],
            str(role or "")[:20], str(action or "")[:40],
            str(target_type or "")[:30], str(target_id or "")[:60],
            str(details or "")[:details_limit], str(client_ip or "")[:45],
        )

        def insert(conn):
            cursor = conn.execute("""
                INSERT INTO audit_logs (timestamp, username, full_name, role, action,
                                        target_type, target_id, details, client_ip)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, values)
            if cursor.rowcount != 1:
                raise sqlite3.IntegrityError("Không ghi được nhật ký")

        if connection is not None:
            insert(connection)
        else:
            with closing(self.get_connection()) as conn, conn:
                insert(conn)

    def get_audit_logs(self, limit: int = 120) -> list:
        """Truy vấn lịch sử kiểm toán mới nhất."""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?",
                (max(1, min(500, int(limit))),),
            )
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()
