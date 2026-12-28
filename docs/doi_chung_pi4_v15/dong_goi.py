"""Build the isolated Pi 4 experiment from allowlisted repository files."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = "PI4_DOI_CHUNG_FINAL"


def read_input(key, expected):
    source = (HERE if key in {"CHAY.sh", "BAT_DAU.txt"} else ROOT) / key
    data = source.read_bytes()
    if sha256(data).hexdigest() == expected:
        return data
    # Git may check out text as LF or CRLF. Never change the working tree.
    if source.suffix in {".py", ".sh", ".txt", ".yaml", ".json", ".css", ".js"}:
        lf = data.replace(b"\r\n", b"\n")
        for candidate in (lf, lf.replace(b"\n", b"\r\n")):
            if sha256(candidate).hexdigest() == expected:
                return candidate
    raise ValueError("Tệp khác bản đối chứng A/B: " + key)


def main():
    files = {}
    manifest = (HERE / "SHA256SUMS").read_text("utf8")
    for line in manifest.splitlines():
        digest, key = line.split("  ", 1)
        if Path(key).anchor or ".." in Path(key).parts or key in files or key == "SHA256SUMS":
            raise ValueError("Đường dẫn không hợp lệ: " + key)
        files[key] = read_input(key, digest)
    files["SHA256SUMS"] = manifest.encode("utf8")
    path = HERE / (NAME + ".zip")
    buf = BytesIO()
    with ZipFile(buf, "w", ZIP_DEFLATED) as z:
        for key, data in sorted(files.items()):
            entry = ZipInfo(NAME + "/" + key)
            entry.external_attr = 0o100644 << 16
            entry.create_system = 3
            z.writestr(entry, data, compress_type=ZIP_DEFLATED)
    with ZipFile(buf) as z:
        if z.testzip() is not None or len(z.namelist()) != len(files):
            raise ValueError("ZIP không hợp lệ")
    digest = sha256(buf.getbuffer()).hexdigest()
    if path.exists():
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise FileExistsError("Đã có ZIP khác. Dùng một thư mục mới: " + str(path))
    else:
        with path.open("xb") as out:
            out.write(buf.getbuffer())
    print(path, len(files), path.stat().st_size, digest)
    print("SHA256SUMS", sha256(files["SHA256SUMS"]).hexdigest())


if __name__ == "__main__":
    main()
