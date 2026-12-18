"""Kiểm tra lệnh đọc ZIP bằng gói nhỏ, không cần ZIP 141 MB hay mã ứng dụng M18."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile

import pytest

ROOT = Path(__file__).resolve().parents[1]
NAME = "DATN20224083_v2.0_M18"


def check(tmp_path, fault=None):
    script = tmp_path / "scripts/check_m18.py"
    doc = tmp_path / "docs/reports/muc_18"
    archive = tmp_path / "artifacts/releases" / (NAME + ".zip")
    for directory in (script.parent, doc, archive.parent):
        directory.mkdir(parents=True)
    shutil.copyfile(ROOT / "docs/reports/muc_18/snapshot.py", doc / "snapshot.py")
    shutil.copyfile(ROOT / "scripts/check_m18.py", script)
    files = {"main.py": b"sample", "data/videos/example.mp4": b"clip"}
    manifest = dict(version=NAME, sha256={k: sha256(v).hexdigest() for k, v in files.items()})
    raw = json.dumps(manifest).encode()
    (doc / "manifest.json").write_bytes(raw)
    with ZipFile(archive, "x") as z:
        z.writestr(NAME + "/manifest.json", raw + (b" " if fault == "embedded" else b""))
        for name, data in files.items():
            z.writestr(NAME + "/" + name, b"changed" if fault == "member" else data)
        if fault == "extra":
            z.writestr(NAME + "/private.db", b"unexpected")
    release = dict(file=archive.name, bytes=archive.stat().st_size, sha256=sha256(archive.read_bytes()).hexdigest(),
                   files_checked=2, video_count=1, manifest_sha256=sha256(raw).hexdigest())
    if fault in ("bytes", "files_checked", "video_count"):
        release[fault] += 1
    elif fault in ("sha256", "manifest_sha256"):
        release[fault] = "0" * 64
    elif fault == "missing":
        archive.unlink()
    (doc / "release.json").write_text(json.dumps(release), encoding="utf8")
    result = subprocess.run([sys.executable, "-B", "-X", "utf8", str(script)], cwd=doc,
                            capture_output=True, encoding="utf8", timeout=20)
    assert not (archive.parent / NAME).exists()
    return result


def test_verify_zip_without_application_sources(tmp_path):
    result = check(tmp_path)
    assert result.returncode == 0, result.stderr
    assert "2 tệp" in result.stdout and "1 video" in result.stdout


@pytest.mark.parametrize("fault", ["missing", "bytes", "sha256", "manifest_sha256",
                                   "files_checked", "video_count", "embedded", "member", "extra"])
def test_bad_release_is_not_accepted(tmp_path, fault):
    result = check(tmp_path, fault)
    assert result.returncode == 1 and "M18" in result.stderr
    assert "Traceback" not in result.stderr and "[OK]" not in result.stdout
