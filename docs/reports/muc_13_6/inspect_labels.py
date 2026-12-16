"""Kiểm tra train và valid. Vẽ các hộp thật trên vùng phóng lớn để đọc chân biển."""
import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

DATA = Path("data/datasets/v13_2b_filtered")
OUT = Path(__file__).resolve().parent


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def sha(key):
    return hashlib.sha256(key.encode()).hexdigest()


def scan():
    by_image, counts = {}, {}
    digest = hashlib.sha256()
    for split in ("train", "valid"):
        base = DATA / split
        images = {p.stem: p for p in (base / "images").glob("*.jpg")}
        labels = {p.stem: p for p in (base / "labels").glob("*.txt")}
        assert images and images.keys() == labels.keys()
        stats = Counter(images=len(images))
        for stem in sorted(images):
            img, target = images[stem], labels[stem]
            content = target.read_bytes()
            digest.update((split + "/" + target.name + "\0").encode())
            digest.update(hashlib.sha256(content).digest())
            with Image.open(img) as im:
                width, height = im.size
            boxes = []
            for index, line in enumerate(content.decode("utf-8-sig").splitlines(), 1):
                cls, cx, cy, bw, bh = map(float, line.split())
                assert cls == 0 and bw > 0 and bh > 0
                norm = (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2)
                assert all(math.isfinite(x) and -1e-6 <= x <= 1+1e-6 for x in norm), target
                box = [round(x * scale) for x, scale in zip(norm, (width, height) * 2)]
                small = bw * width * bh * height * (640 / max(width, height)) ** 2 < 1024
                boxes.append(dict(split=split, image=img.name, line=index, box=box, small=int(small)))
                stats["boxes"] += 1
                stats["small"] += int(small)
            stats["empty"] += not boxes
            by_image[split, img.name] = boxes
        counts[split] = dict(stats)
    return by_image, dict(counts=counts, labels_sha256=digest.hexdigest())


def containment(box, old):
    dx = max(0, min(box[2], old[2]) - max(box[0], old[0]))
    dy = max(0, min(box[3], old[3]) - max(box[1], old[1]))
    return dx * dy / ((old[2] - old[0]) * (old[3] - old[1]))


def select(data, journal):
    entries = csv_rows(journal)
    edited = {(e["tap"], e["tep_anh"]) for e in entries}
    selected = []
    for e in entries:
        key = e["tap"], e["tep_anh"]
        if key not in data or "chân" not in e["ly_do"].lower():
            continue
        boxes = data[key]
        if e["dong_moi"]:
            target = boxes[int(e["dong_moi"]) - 1]
            expected = list(map(int, e["xyxy_moi"].split()))
            assert max(abs(a-b) for a,b in zip(target["box"], expected)) <= 1, e["ma_anh"]
        else:
            # Khung chân từng đứng riêng đã bị bỏ. Xem hộp hiện tại phủ phần cũ nhiều nhất.
            old = list(map(int, e["xyxy_cu"].split()))
            target = max(boxes, key=lambda t: containment(t["box"], old))
            assert containment(target["box"], old) > 0, e["ma_anh"]
        selected.append(dict(source=e["ma_anh"], **target))
    for split in ("train", "valid"):
        for small in (1, 0):
            pool = [b for key, boxes in data.items() if key[0] == split and key not in edited
                    for b in boxes if b["small"] == small]
            order = sorted(pool, key=lambda b: sha(f"{split}/{b['image']}:{b['line']}"))
            chosen = {}
            for b in order:
                chosen.setdefault(b["image"], b)
                if len(chosen) == 12:
                    break
            assert len(chosen) == 12
            selected.extend(dict(source="sample", **b) for b in chosen.values())
    return selected


def sheet(rows, start, folder):
    canvas = np.zeros((4*212, 6*186, 3), np.uint8)
    for i, row in enumerate(rows):
        path = DATA / row["split"] / "images" / row["image"]
        img = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
        x, y, r, b = row["box"]
        w, h = r-x, b-y
        left, top = max(0, x-round(w*.5)), max(0, y-round(h*.15))
        patch = img[top:b+round(h*.56)+4, left:r+round(w*.5)]
        scale = min(180 / patch.shape[1], 185 / patch.shape[0])
        tile = cv2.resize(patch, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
        def pt(a, c):
            return round((a-left)*scale), round((c-top)*scale)
        cv2.rectangle(tile, pt(x,y), pt(r,b), (0,245,255), 1)
        l, t = (i%6)*186, (i//6)*212
        l += (186-tile.shape[1])//2
        canvas[t:t+tile.shape[0], l:l+tile.shape[1]] = tile
        cv2.putText(canvas, f"{start+i:03} {row['source']}", ((i%6)*186+25,t+204),
                    cv2.FONT_HERSHEY_SIMPLEX,.53,(210,245,230),1,cv2.LINE_AA)
    cv2.imwrite(str(folder / f"labels_{start}.png"), canvas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--journal", type=Path, help="01_nhat_ky_sua.csv trong gói 13.2B")
    parser.add_argument("--output", type=Path, required=True, help="Thư mục riêng cho bảng ảnh")
    args = parser.parse_args()
    data, audit = scan()
    saved = json.loads((OUT / "audit_labels.json").read_text(encoding="utf8"))
    assert audit == saved, "Phiên bản nhãn khác lần rà 13.6"
    rows = []
    for sample in csv_rows(OUT / "nhan_chan_bien.csv"):
        key = sample["split"], sample["image"]
        item = data[key][int(sample["line"]) - 1]
        assert item["box"] == json.loads(sample["box"])
        assert item["small"] == int(sample["small"])
        rows.append(dict(source=sample["source"], **item))
    if args.journal:
        assert select(data, args.journal) == rows, "Khác danh sách 13.6"
    args.output.mkdir(parents=True, exist_ok=True)
    for i in range(0, len(rows), 24):
        sheet(rows[i:i+24], i+1, args.output)
    print(audit["counts"], "Hộp được đối chiếu", len(rows))


if __name__ == "__main__":
    main()
