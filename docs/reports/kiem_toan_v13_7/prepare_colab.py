"""Verify the frozen ZIP before training. No package installs or training."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

SHA256 = "b572ae30653ba5dc8fc1210347f74448b2d3317d45837023c4debfb433ffc69d"
EXPECTED = {
    "train": (1030, 3200, 94),
    "valid": (137, 395, 9),
    "test": (153, 415, 12),
}


def prepare(folder="/content"):
    folder = Path(folder).resolve()
    archive = folder / "v14_final_candidate.zip"
    root = folder / "v14_final_candidate"
    check = sha256()
    with archive.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            check.update(block)
    if check.hexdigest() != SHA256:
        raise ValueError("Sai phiên bản ZIP hoặc tải chưa đủ. Dừng trước khi train.")
    if root.exists():
        raise FileExistsError(f"Thư mục đã tồn tại. Dùng thư mục trống để tránh trộn dữ liệu. {root}")
    with ZipFile(archive) as source:
        if len(source.namelist()) != 2641 or source.testzip() is not None:
            raise ValueError("ZIP không nguyên vẹn.")
        source.extractall(root)
    for split, expected in EXPECTED.items():
        pictures = {p.stem for p in (root / split / "images").glob("*.jpg")}
        labels = {p.stem: len(p.read_text().splitlines()) for p in (root / split / "labels").glob("*.txt")}
        result = len(pictures), sum(labels.values()), list(labels.values()).count(0)
        if pictures != set(labels) or result != expected:
            raise ValueError(f"Tập {split} sai số lượng ảnh hoặc nhãn.")
        print(split, *result)
    data = root / "data.yaml"
    if not data.is_file():
        raise FileNotFoundError(data)
    print(f"PASS  {data}")
    return str(data)


if __name__ == "__main__":
    DATA_YAML = prepare()

