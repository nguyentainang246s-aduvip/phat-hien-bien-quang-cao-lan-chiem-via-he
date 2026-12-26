"""Verify the read-only six-video reference set independently of the active 3+3 split."""
from collections import Counter
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
from video_catalog import CATALOG, LABELED, ORIGIN, load_catalog, metadata, read_json, sha256

RELATIVE = Path("configs/ground_truth/v1.1")
BUNDLE = ROOT / RELATIVE
LABEL_FILE = (RELATIVE / "labels.json").as_posix()
MANIFEST_SHA256 = "7742fcc714adb6ca4608bd39f4d113a4e84bdb92a4fedfbfce34c779f3914c93"
VERSION = "1.1"
LABEL_SHA256 = "5f63d014a9e773bb29325ff4a2d9a3cff3e1118df728d1029e761f90f0abf50a"
DECISION = ("video_id", "object_id", "approx_box_xyxy", "appearance_time_range_sec", "ground_truth_label")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_rows(rows, sources, numbers):
    seen, boxes = set(), set()
    for row in rows:
        vid, oid, box, span, label = (row.get(k) for k in DECISION)
        require(vid in sources and isinstance(oid, str)
                and re.fullmatch(fr"V{numbers[vid]}_OBJ_[1-9][0-9]*", oid), f"Sai mã biển hoặc video {oid}")
        require(oid not in seen, f"Mã trùng {oid}")
        seen.add(oid)
        s = sources[vid]
        require(isinstance(box, list) and len(box) == 4 and all(type(x) is int for x in box)
                and 0 <= box[0] < box[2] <= s["width"] and 0 <= box[1] < box[3] <= s["height"],
                f"Hộp không hợp lệ {oid}")
        key = (vid, *box)
        require(key not in boxes, f"Hộp trùng trong video {vid} ở {oid}")
        boxes.add(key)
        require(isinstance(span, list) and len(span) == 2 and all(type(x) in (int, float) for x in span)
                and 0 <= span[0] < span[1] <= s["duration_sec"], f"Sai thời gian {oid}")
        require(label in ("VIOLATION", "NORMAL"), f"Sai nhãn {oid}")
        for field in ("description", "justification"):
            require(isinstance(row.get(field), str) and row[field].strip(), f"Thiếu {field} ở {oid}")
    return seen


def validate(data, bundle=BUNDLE, *, root=ROOT):
    """Check structural invariants and compare every scoring field to the reviewed exports."""
    meta, sources, rows = data["metadata"], data["video_sources"], data["ground_truth_items"]
    require(meta["version"] == VERSION and meta["status"] == "frozen" and meta["assisted_annotation"] is True
            and meta["source_type"] == ORIGIN and meta["purpose"] == LABELED
            and meta["field_recording"] is False, "Sai phiên bản hoặc nguồn dữ liệu")
    videos = load_catalog(root / CATALOG)
    numbers = {v["video_id"]: i for i, v in enumerate(videos, 1)}
    exports = meta["reviewed_exports"]
    require(len(videos) == 6 and len(exports) == 1 and set(numbers) == set(sources), "Cần đủ sáu video")
    for v in videos:
        vid = v["video_id"]
        s = sources[vid]
        require(s["sha256"] == v["sha256"] and s["path"] == v["video_path"]
                and s["roi_path"] == v["roi_path"] and s["source_type"] == ORIGIN
                and (s["width"], s["height"], s["fps"], s["total_frames"], s["duration_sec"])
                == (1280, 720, 24, 240, 10), f"Sai thông tin nguồn {vid}")
    ids = check_rows(rows, sources, numbers)
    removed = meta["excluded_object_ids"]
    require(len(set(removed)) == len(removed) == 14 and ids.isdisjoint(removed), "Sai nhóm đã loại")
    e = exports[0]
    require(re.fullmatch(r"gt_all_[0-9]{8}_[0-9]{6}_[0-9]{6}[.]json", e["file"]), "Sai tệp duyệt")
    path = bundle / "sources" / e["file"]
    require(sha256(path) == e["sha256"], "Sai SHA-256 tệp duyệt")
    original = read_json(path)
    require(e["scope"] == "all" and e["revision"] == 87
            and all(e[k] == val for k, val in original["metadata"].items())
            and set(original["video_sources"]) == set(sources)
            and all(sources[vid][k] == val for vid, src in original["video_sources"].items()
                    for k, val in src.items()), "Sai nguồn duyệt")
    require(rows == original["ground_truth_items"] and {r["video_id"] for r in rows} == set(sources),
            "Danh sách biển khác bản duyệt")
    counts = Counter(t["ground_truth_label"] for t in rows)
    require(counts == {"VIOLATION": 43, "NORMAL": 2}, "Sai số nhãn đã duyệt")
    return len(sources), len(rows), counts["VIOLATION"], counts["NORMAL"]


def verify(bundle=BUNDLE, *, root=ROOT, video_id=None):
    """Verify the pinned manifest first, then video, ROI and annotation contents."""
    manifest = bundle / "SHA256SUMS"
    require(sha256(manifest) == MANIFEST_SHA256, "Sai SHA-256 của SHA256SUMS")
    for line in manifest.read_text(encoding="ascii").splitlines():
        digest, file = line.split("  ", 1)
        require(sha256(bundle / file) == digest, f"Sai SHA-256 của {file}")
    require(sha256(bundle / "labels.json") == LABEL_SHA256, "Sai SHA-256 của nhãn")
    data = read_json(bundle / "labels.json")
    counts = validate(data, bundle, root=root)
    sources = data["video_sources"]
    selected = sources.values() if video_id is None else [sources[video_id]]
    for source in selected:
        for path, digest in (("path", "sha256"), ("roi_path", "roi_sha256")):
            require(sha256(root / source[path]) == source[digest], f"Sai SHA-256 của {source[path]}")
    return counts


def reference(video_id=None):
    """Apply the v1.1 scoring role without changing the historical stress-test cohorts."""
    try:
        verify(RELATIVE, root=Path.cwd(), video_id=video_id)
    except (OSError, KeyError) as exc:
        raise ValueError(f"Không xác minh được SHA-256 hoặc nguồn Ground Truth v1.1. {exc}") from exc
    group = load_catalog()
    if video_id is not None:
        group = [v for v in group if v["video_id"] == video_id]
    export = read_json(LABEL_FILE)["metadata"]["reviewed_exports"][0]
    info = metadata(LABELED)
    info.update(ground_truth_version=VERSION, ground_truth_file=LABEL_FILE,
                ground_truth_sha256=sha256(LABEL_FILE), assisted_annotation=True,
                reviewed_export_sha256=export["sha256"], reviewed_revision=export["revision"],
                academic_disclosure=(
                    f"Ground Truth v1.1 · {len(group)} video mô phỏng AI. "
                    "Nhãn do người dùng duyệt với hỗ trợ của YOLO. Đã sửa nhãn sau khi xem kết quả v1.0. "
                    "Chưa kiểm chứng ngoài thực địa."))
    return group, info
