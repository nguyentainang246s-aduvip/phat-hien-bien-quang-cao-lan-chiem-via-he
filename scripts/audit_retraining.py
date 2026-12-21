"""22.4.5. Recount local labels and join archived measurements. No inference or training."""
import csv
import hashlib
import io
import json
from collections import Counter
from itertools import combinations
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "artifacts/evaluation"
OLD = ROOT / "docs/reports/muc_13_9"
SPLITS = ("train", "valid", "test")
BANDS = ("small_w16", "small_other", "other")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def dimensions(width, height, bw, bh):
    scale = 640 / max(width, height)
    return bw * scale, bh * scale


def band(w, h):
    if w * h >= 1024:
        return "other"
    return "small_w16" if w <= 16 else "small_other"


def inspect_split(root, split):
    folder = root / split
    images = sorted(p for p in (folder / "images").iterdir()
                    if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"))
    labels = {p.stem: p for p in (folder / "labels").glob("*.txt")}
    if not images or len(images) != len(labels) or {p.stem for p in images} != labels.keys():
        raise ValueError(f"Invalid pairs in {folder}")
    hashes, boxes = {}, {}
    empty = 0
    for p in images:
        label = labels[p.stem]
        data = p.read_bytes()
        text = label.read_bytes()
        hashes[p.relative_to(root).as_posix()] = digest(data)
        hashes[label.relative_to(root).as_posix()] = digest(text)
        with Image.open(io.BytesIO(data)) as image:
            w, h = image.size
            if image.getexif().get(274, 1) in (5, 6, 7, 8):
                w, h = h, w
        lines = text.decode("utf-8-sig").splitlines()
        empty += not any(line.strip() for line in lines)
        for i, line in enumerate(lines, 1):
            if not line.strip():
                continue
            try:
                cls, x, y, bw, bh = map(float, line.split())
                if not (cls == 0 and 0 <= x <= 1 and 0 <= y <= 1 and 0 < bw <= 1 and 0 < bh <= 1):
                    raise ValueError
            except ValueError as exc:
                raise ValueError(f"{label}:{i}") from exc
            boxes[p.name, i] = band(*dimensions(w, h, w * bw, h * bh))
    # A filename prefix is a grouping hint, never a count of independent scenes.
    groups = {p.name: p.stem.split(".rf.", 1)[0] for p in images}
    narrow = {groups[k[0]] for k, v in boxes.items() if v == "small_w16"}
    stats = dict(filename_groups=len(set(groups.values())), narrow_filename_groups=len(narrow),
                 images=len(images), distinct_images=len(image_hashes(hashes)), empty=empty,
                 boxes=len(boxes), counts=Counter(boxes.values()),
                 images_by_band={b: len({k[0] for k, v in boxes.items() if v == b}) for b in BANDS},
                 sha256=digest(json.dumps(hashes, sort_keys=True).encode()))
    return stats, boxes, hashes


def image_hashes(hashes):
    return {v for k, v in hashes.items() if "/images/" in k}


def match_small(boxes, rows):
    pending = {k: v for k, v in boxes.items() if v != "other"}
    out = {b: Counter() for b in BANDS[:2]}
    for row in rows:
        k = row["image"], int(row["line"])
        outcome = row["runtime_onnx"]
        if k not in pending or outcome not in ("640+960", "640", "960", "miss"):
            raise ValueError(f"Invalid small.csv entry {k}")
        out[pending.pop(k)][outcome] += 1
    if pending:
        raise ValueError("Incomplete small.csv")
    return out


def trace_counts(rows, steps=80):
    if len(rows) != steps or {int(r["frame"]) for r in rows} != set(range(1, steps * 3, 3)):
        raise ValueError("Missing or duplicate frame")
    nearby = [r for r in rows if r["pre_conf"]]
    return dict(steps=steps, nearby=len(nearby),
                nearby_ge022=sum(float(r["pre_conf"]) >= .22 for r in nearby),
                seen=sum(r["kind"] == "seen" for r in rows),
                nearby_without_seen=sum(r["kind"] != "seen" for r in nearby))


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def video_counts(gt, objects, trace):
    labels = {r["object_id"]: r for r in gt["ground_truth_items"]}
    by_size = {b: Counter() for b in BANDS}
    focus = {}
    for row in objects:
        if row["profile"] != "default" or row["eval_result"] == "FP":
            continue
        key = row["object_id"]
        item = labels.pop(key)
        source = gt["video_sources"][item["video_id"]]
        x, y, x2, y2 = item["approx_box_xyxy"]
        w, h = dimensions(source["width"], source["height"], x2 - x, y2 - y)
        group = band(w, h)
        result = row["eval_result"]
        by_size[group][result] += 1
        if result == "FN":
            counts = trace_counts([t for t in trace if t["object_id"] == key])
            if counts["seen"] != int(row["total_detections"]):
                raise ValueError(f"Different track counts for {key}")
            focus[key] = dict(wh640=[w, h], group=group, **counts)
    if labels or len(focus) != 4:
        raise ValueError("Expected the complete 22.4.3 baseline")
    focus["T11"] = trace_counts([t for t in trace if t["object_id"] == "UNMATCHED_videotest6_T11"])
    return dict(labeled_by_size=by_size, focus=focus)


def audit():
    paths = dict(runtime=OLD / "runtime.json", small=OLD / "small.csv",
                 gt=ROOT / "configs/ground_truth/v1.0/labels.json",
                 objects=EVAL / "scale_22_4_3/verified/objects.csv",
                 trace=EVAL / "gt_v1_diagnostics/trace.csv")
    manifest = json.loads(paths["runtime"].read_bytes())["manifest"]
    hashes = {p.relative_to(ROOT).as_posix(): digest(p.read_bytes()) for p in paths.values()}
    for ext in ("pt", "onnx"):
        p = ROOT / f"models/best.{ext}"
        hashes[f"models/best.{ext}"] = actual = digest(p.read_bytes())
        if actual != manifest["models"][ext]:
            raise ValueError(f"{p} differs from 13.9")
    datasets = {}
    for name in ("v13_clean", "v13_7"):
        splits, images = {}, {}
        for split in SPLITS:
            stats, boxes, files = inspect_split(ROOT / "data/datasets" / name, split)
            splits[split] = stats
            images[split] = image_hashes(files)
            if name == "v13_7" and split == "valid":
                if stats["sha256"] != manifest["valid_sha256"]:
                    raise ValueError("Validation data differ from 13.9")
                stats["runtime_onnx"] = match_small(boxes, read_csv(paths["small"]))
        datasets[name] = dict(splits=splits, shared_image_hashes={
            f"{a}_{b}": len(images[a] & images[b]) for a, b in combinations(SPLITS, 2)})
    if datasets["v13_clean"]["splits"]["test"]["sha256"] != datasets["v13_7"]["splits"]["test"]["sha256"]:
        raise ValueError("Historical test split changed between datasets")
    videos = video_counts(json.loads(paths["gt"].read_bytes()), read_csv(paths["objects"]),
                          read_csv(paths["trace"]))
    return dict(datasets=datasets, video_gt_v1=videos, source_sha256=hashes)


if __name__ == "__main__":
    result = audit()
    target = EVAL / "retrain_22_4_5/summary.json"
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(target)
