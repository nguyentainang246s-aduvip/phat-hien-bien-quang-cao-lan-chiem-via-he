"""Dựng v13_7 từ bản v13_2b_filtered đã chốt. Chạy tại thư mục gốc dự án."""
import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED

import yaml
from PIL import Image

HERE = Path(__file__).resolve().parent
SOURCE = Path("data/datasets/v13_2b_filtered")
# Băm tên tệp tương đối + NUL + SHA-256 nội dung, theo thứ tự tên trong gói nguồn.
SOURCE_HASH = "860015ed4e200223f416a3a5c7e757e4be49bbad7d1e78242e66ce0efddae1d0"
SPLITS = ("train", "valid", "test")
HEADER = b"# v13_7 | source v13_2b_filtered | visible sign supports | test unchanged"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def members(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


def sha(data):
    return hashlib.sha256(data).digest()


def update(digest, name, data):
    digest.update(name.encode("utf8") + b"\0" + sha(data))


def pixels(line, width, height):
    cls, x, y, w, h = map(float, line.split())
    xyxy = x-w/2, y-h/2, x+w/2, y+h/2
    require(cls == 0 and w > 0 and h > 0, "Sai lớp hoặc kích thước hộp")
    require(all(math.isfinite(v) and -1e-6 <= v <= 1+1e-6 for v in xyxy), "Hộp ngoài ảnh")
    return tuple(round(v*s) for v, s in zip(xyxy, (width, height)*2))


def encode(coords, width, height):
    left, top, right, bottom = coords
    values = ((left+right)/(2*width), (top+bottom)/(2*height),
              (right-left)/width, (bottom-top)/height)
    return ("0 " + " ".join(f"{v:.9f}" for v in values)).encode("ascii")


def read_plan(names):
    with (HERE / "decisions.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    changes, original = {}, {}
    for row in rows:
        split, image, ref = row["split"], row["image"], row["ref"]
        ip = f"{split}/images/{image}"
        lp = f"{split}/labels/{Path(image).stem}.txt"
        require(split in ("train", "valid") and ip in names and lp in names, ref)
        require(lp not in changes, f"Trùng ảnh {ref}")
        with Image.open(SOURCE / ip) as im:
            width, height = im.size
        old, new = [tuple(map(int, row[k].split())) for k in ("before", "after")]
        line = int(row["line"]) - 1
        data = (SOURCE / lp).read_bytes()
        lines = data.splitlines(keepends=True)
        require(0 <= line < len(lines) and pixels(lines[line], width, height) == old, ref)
        require(0 <= new[0] <= old[0] and new[1] == old[1] and old[2] <= new[2] <= width
                and old[3] <= new[3] <= height, f"Biên không hợp lệ {ref}")
        require(row["decision"] == ("keep" if old == new else "adjust"), ref)
        if row["role"] == "original":
            original[ref] = (split, width, height, old, new)
        else:
            require(ref.endswith("b") and row["role"] in ("same", "flip"), ref)
            def align(box):
                x1, y1, x2, y2 = box
                return (width-x2, y1, width-x1, y2) if row["role"] == "flip" else box
            require(original[ref[:-1]] == (split, width, height, align(old), align(new)), ref)
        if new != old:
            value = encode(new, width, height)
            require(pixels(value, width, height) == new and new[3] > old[3], ref)
            ending = lines[line][len(lines[line].rstrip(b"\r\n")):]
            lines[line] = value + ending
        changes[lp] = b"".join(lines)
    require(len(rows) == 30 and len(original) == 19, "Thiếu quyết định")
    return changes


def yaml_bytes():
    old = (SOURCE / "data.yaml").read_bytes()
    # Giữ nguyên kiểu xuống dòng của YAML nguồn khi Git checkout trên Windows.
    data = HEADER + old[len(old.splitlines()[0]):]
    cfg = yaml.safe_load(data)
    require(cfg == yaml.safe_load(old) and cfg["names"] == {0: "bien-quang-cao"}
            and cfg["nc"] == 1 and [cfg[k] for k in ("train", "val", "test")] ==
            ["train/images", "valid/images", "test/images"], "Sai data.yaml")
    return data


def build(dest, archive, names, changes):
    # Chỉ cho phép thư mục mới hoặc thư mục chỉ có data.yaml đã được đưa vào Git.
    if dest.exists():
        require(all(p.name == "data.yaml" and p.is_file() and not p.is_symlink()
                    and p.read_bytes() == changes["data.yaml"] for p in dest.iterdir()),
                f"Thư mục đã có dữ liệu, dùng --verify để kiểm tra {dest}")
    require(not archive.exists(), f"Đã có {archive}")
    dest.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive, "x") as z:
        for name in names:
            value = changes[name] if name in changes else (SOURCE / name).read_bytes()
            target = dest / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if name != "data.yaml" or not target.exists():
                with target.open("xb") as f:
                    f.write(value)
            info = ZipInfo(name, date_time=(2026, 12, 15, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, value, compress_type=ZIP_STORED if name.endswith(".jpg") else ZIP_DEFLATED)


def verify(dest, archive, names, changes):
    require(members(dest) == names, "Sai danh sách tệp")
    stats = {s: Counter(images=0, empty=0, boxes=0, edited_lines=0, edited_files=0) for s in SPLITS}
    old_hash, new_hash, test_hash = (hashlib.sha256() for _ in range(3))
    sizes = {}
    with ZipFile(archive) as z:
        require(sorted(z.namelist()) == names, "Chênh lệch danh sách tệp nén")
        for name in names:
            source = (SOURCE / name).read_bytes()
            actual = (dest / name).read_bytes()
            update(old_hash, name, source)
            update(new_hash, name, actual)
            require(actual == changes.get(name, source), f"Sai nội dung {name}")
            require(z.read(name) == actual, f"Sai tệp ZIP {name}")
            if name == "data.yaml":
                continue
            split, kind, filename = name.split("/")
            stat = stats[split]
            if split == "test":
                require(source == actual, name)
                update(test_hash, name, actual)
            key = (split, Path(filename).stem)
            if kind == "images":
                require(source == actual and key not in sizes, name)
                with Image.open(BytesIO(actual)) as im:
                    im.load()
                    sizes[key] = im.size
                stat["images"] += 1
                continue
            require(kind == "labels" and key in sizes, name)
            width, height = sizes.pop(key)
            lines = actual.splitlines()
            old = source.splitlines()
            require(len(lines) == len(old), name)
            edits = sum(a != b for a, b in zip(lines, old))
            require(edits <= 1, name)
            stat["edited_lines"] += edits
            stat["edited_files"] += source != actual
            stat["empty"] += not lines
            stat["boxes"] += len(lines)
            boxes = [pixels(line, width, height) for line in lines]
            for index, (line, prev) in enumerate(zip(lines, old)):
                if line != prev:
                    require(boxes.count(boxes[index]) == 1, f"Tạo hộp trùng {name}")
    require(not sizes, "Ảnh chưa có nhãn")
    require(old_hash.hexdigest() == SOURCE_HASH, "Nguồn bị thay đổi")
    require([stats[s]["edited_lines"] for s in SPLITS] == [18, 8, 0], "Sai số dòng sửa")
    with archive.open("rb") as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return dict(source_sha256=old_hash.hexdigest(), dataset_sha256=new_hash.hexdigest(),
                test_sha256_both=test_hash.hexdigest(), zip_sha256=h.hexdigest(),
                files=len(names), bytes_zip=archive.stat().st_size, splits=stats)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", type=Path, default=SOURCE.with_name("v13_7"))
    parser.add_argument("--verify", action="store_true", help="Chỉ kiểm tra bản đã tạo")
    args = parser.parse_args()
    dest = args.dest
    archive = dest.with_name(dest.name + ".zip")
    require(not dest.is_symlink() and SOURCE.resolve() not in dest.resolve().parents
            and SOURCE.resolve() != dest.resolve(), "Đích trùng hoặc nằm trong nguồn")
    names = members(SOURCE)
    digest = hashlib.sha256()
    for name in names:
        update(digest, name, (SOURCE / name).read_bytes())
    require(digest.hexdigest() == SOURCE_HASH, "Nguồn khác v13_2b_filtered đã chốt")
    changes = read_plan(set(names))
    changes["data.yaml"] = yaml_bytes()
    if not args.verify:
        build(dest, archive, names, changes)
    print(json.dumps(verify(dest, archive, names, changes), indent=2))


if __name__ == "__main__":
    main()
