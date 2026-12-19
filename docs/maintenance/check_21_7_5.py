"""Tổng duyệt bằng CHAY_DEMO.cmd trên Windows với Python 3.12. Chỉ ghi vào bản sao tạm."""
import argparse
from base64 import b64encode
from contextlib import chdir, closing, contextmanager
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "docs/reports/muc_21_3"))
from check_modes import stage, VIDEO, ROI, sha

DEMO = Path("artifacts/demo")
MOVIE = Path(VIDEO).name
MENU = "Chọn 0–5"


def prepare(work, password):
    stage(work)
    for rel in ("CHAY_DEMO.cmd", "requirements.txt", "scripts/launch_demo.py", "scripts/check_env.py"):
        (work / rel).parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT / rel, work / rel)
    # BROWSER chuyển URL tự mở sang Edge thử, tránh dùng hồ sơ trình duyệt cá nhân.
    (work / "capture.cjs").write_text(
        'require("node:fs").appendFileSync("urls.txt",process.argv[2]+"\\n");', encoding="utf8")
    sys.path.insert(0, str(work / "src"))
    from database import ViolationDatabase
    db = ViolationDatabase(str(work / DEMO / "demo.db"))
    for name, role in (("thu_roi", "admin"), ("thu_duyet", "officer"), ("thu_nhat_ky", "supervisor")):
        assert db.create_user(name, "Tài khoản diễn tập", role, password)[0]
    assert not db.get_violations()
    return db


@contextmanager
def launcher(work, log):
    import _winapi
    # Trỏ tới môi trường đã cài, chỉ trong thư mục tạm. Không sao chép thư viện.
    link = work / ".venv-demo"
    _winapi.CreateJunction(str(ROOT / ".venv-demo"), str(link))
    try:
        env = dict(os.environ, PYTHONUNBUFFERED="1", BROWSER="node capture.cjs %s")
        env.pop("DASHBOARD_OFFICER_PIN", None)
        with log.open("wb") as output, subprocess.Popen(
            ["cmd.exe", "/d", "/c", "CHAY_DEMO.cmd"], cwd=work, env=env,
            stdin=subprocess.PIPE, stdout=output, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW,
        ) as proc:
            try:
                yield proc
            finally:
                if proc.poll() is None:
                    # EOF trả quyền điều khiển cho menu, cả khi kiểm tra trình duyệt thất bại.
                    proc.stdin.close()
                    proc.wait(timeout=120)
    finally:
        if link.is_junction():
            link.rmdir()


def wait_until(proc, log, predicate, timeout=120):
    deadline = time.monotonic() + timeout
    while proc.poll() is None and time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(.1)
    raise RuntimeError(log.read_text(encoding="utf8", errors="replace")[-1400:])


def press(proc, key=""):
    proc.stdin.write((key + "\n").encode("ascii"))
    proc.stdin.flush()


def browser(url, mode, out, password):
    parsed = urlsplit(url)
    assert parsed.hostname == "127.0.0.1" and parsed.port and parsed.scheme == "http"
    assert parsed.query == ("tab=roi" if mode == "roi" else "")
    script = "check_21_7_3.cjs" if mode == "review" else "check_21_7_5.cjs"
    args = [str(parsed.port)] if mode == "review" else [mode, url]
    subprocess.run(["node", str(HERE / script), *args, str(out), MOVIE],
                   input=password, text=True, check=True, timeout=240)
    name = "browser" if mode == "review" else mode
    return json.loads((out / (name + ".json")).read_text(encoding="utf8"))


def evidence(work, rows):
    folder = (work / DEMO / "evidence").resolve()
    paths = set()
    for row in rows:
        for layer, column in (("full", "evidence_sha256"), ("raw", "raw_sha256"), ("crop", "crop_sha256")):
            image = (work / row[layer + "_image_path"]).resolve()
            assert image.is_relative_to(folder) and sha(image) == row[column]
            paths.add(image)
    assert len(paths) == 3 * len(rows) and paths == set(folder.rglob("*.jpg"))
    return len(paths)


@contextmanager
def missing_crop(work, row):
    # Chỉ thử với tệp do menu vừa tạo trong bản sao tạm.
    path = (work / row["crop_image_path"]).resolve()
    assert path.is_relative_to(work / DEMO / "evidence") and sha(path) == row["crop_sha256"]
    backup = work / "temporary-crop.jpg"
    assert not backup.exists()
    path.rename(backup)
    try:
        yield
    finally:
        backup.rename(path)
        assert sha(path) == row["crop_sha256"]


def offline_guide(out):
    """Đóng gói ảnh vào HTML để có thể mang một tệp đi bảo vệ."""
    template = (HERE / "DEMO_21_7_5.html").read_text(encoding="utf8")

    def panel(match):
        name, title = match.groups()
        image = b64encode((out / (name + ".jpg")).read_bytes()).decode("ascii")
        return (f'<details><summary>{title}</summary>'
                f'<img alt="{title}" src="data:image/jpeg;base64,{image}"></details>')

    html, count = re.subn(r"<!--shot:([a-z]+):([^<>]+)-->", panel, template)
    assert count == 8
    (out / "Bao_ve_4_phut.html").write_text(html, encoding="utf8")


def run(work, out):
    password = secrets.token_urlsafe(24)
    db = prepare(work, password)
    log = out / "menu.log"
    captured = work / "urls.txt"
    report = {"video": MOVIE, "launcher": "CHAY_DEMO.cmd", "menu": ["9", "4", "2", "Enter", "0"],
              "ports_closed": [], "model_sha256": sha(work / "models/best.onnx")}

    def transcript():
        return log.read_text(encoding="utf8", errors="replace")

    def urls():
        if not captured.exists():
            return []
        return [line.strip() for line in captured.read_text().splitlines(keepends=True) if line.endswith("\n")]

    def cases():
        return sorted(db.get_violations(), key=lambda r: r["id"])

    with launcher(work, log) as proc:
        wait_until(proc, log, lambda: MENU in transcript())
        press(proc, "9")
        wait_until(proc, log, lambda: transcript().count(MENU) == 2)
        assert "Vui lòng chọn số từ 0 đến 5" in transcript()
        report["invalid_choice_recovered"] = True
        for i, (key, mode) in enumerate([("4", "roi"), ("2", "review"), ("", "resume")], 1):
            print("Menu", key or "Enter", mode, flush=True)
            press(proc, key)
            wait_until(proc, log, lambda: len(urls()) == i)
            url = urls()[-1]
            if mode == "resume":
                rows = cases()
                assert rows[:4] == previous and len(rows) == 5 and rows[4]["status"] == "pending"
                assert rows[4]["track_id"] == rows[0]["track_id"]
                with missing_crop(work, rows[4]):
                    report[mode] = browser(url, mode, out, password)
            else:
                data = browser(url, mode, out, password)
                if mode == "roi":
                    assert data["source"] == sha(work / VIDEO)
                    assert data["polygons"] == json.loads((work / ROI).read_text(encoding="utf8"))["polygons"]
                    local = work / "configs/local_roi" / (data["source"] + ".json")
                    assert local.is_file() and json.loads(local.read_text(encoding="utf8"))["polygons"] == data["polygons"]
                    assert not cases()
                    report[mode] = data
                else:
                    previous = cases()
                    assert [r["status"] for r in previous] == ["resolved", "dismissed", "pending", "pending"]
                    assert evidence(work, previous) == 12
                    for row in previous:
                        hashes = data["images"][str(row["id"])]
                        assert hashes == dict(raw=row["raw_sha256"], crop=row["crop_sha256"], full=row["evidence_sha256"])
                    report[mode] = dict(edge=data["edge"], streams=data["streams"], audit=data["audit"], jpeg_verified=12)
            press(proc)
            wait_until(proc, log, lambda: transcript().count(MENU) == i + 2)
            with socket.socket() as sock:
                sock.settimeout(3)
                assert sock.connect_ex(("127.0.0.1", urlsplit(url).port)) != 0
            report["ports_closed"].append(mode)
        press(proc, "0")
        assert proc.wait(timeout=20) == 0

    text = transcript()
    assert "pip check đạt" in text and "local_roi" in text and "[LỖI]" not in text
    fields = dict(re.findall(r"• ([^:\n]+?)\s*:\s*([^\n]+)", text.split("TỔNG KẾT PHIÊN GIÁM SÁT:")[-1]))
    measured = {k: int(fields[label]) for k, label in (
        ("frames", "Tổng số khung hình đã xử lý"), ("inferences", "Số lượt suy luận AI"),
        ("saved", "Tổng số sự kiện vi phạm được ghi nhận"), ("duplicates", "Lượt bỏ qua do trùng hồ sơ"),
        ("failed", "Lượt lưu thất bại sau khi thử lại"), ("unresolved", "Sự kiện chưa lưu được"))}
    assert measured == dict(frames=240, inferences=20, saved=1, duplicates=3, failed=0, unresolved=0)
    report["monitor_after_resolution"] = measured
    assert rows == cases() and sha(ROOT / ROI) == sha(work / ROI)
    report["final_status"] = [row["status"] for row in rows]
    report["jpeg_after_restore"] = evidence(work, rows)
    # Các đường dẫn ảnh do menu lưu tương đối với thư mục chạy main.py.
    with chdir(work):
        assert all(db.verify_evidence_integrity(row["id"])["valid"] for row in rows)
    changes = [l for l in reversed(db.get_audit_logs()) if l["action"] == "STATUS_UPDATE"]
    assert [l["target_id"] for l in changes] == ["#1", "#2", "#1"]
    assert [l["details"] for l in reversed(changes)] == report["review"]["audit"]
    assert all(l["username"] == "thu_duyet" for l in changes)
    with closing(db.get_connection()) as conn:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    report["sqlite_integrity"] = "ok"
    offline_guide(out)
    (out / "result.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print("OK", measured, report["final_status"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    if not __debug__ or sys.platform != "win32" or sys.version_info < (3, 12):
        parser.error("Cần Windows, Python 3.12 và bật assert")
    output = parser.parse_args().out.resolve()
    output.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory(prefix="datn2175-") as folder:
        run(Path(folder), output)
