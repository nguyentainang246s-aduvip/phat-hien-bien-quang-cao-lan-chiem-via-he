"""Nhận dạng tập video theo khai báo của tác giả và SHA-256 của tệp đã kiểm tra."""

import hashlib
import json
from pathlib import Path

CATALOG = "configs/video_catalog.json"
GROUND_TRUTH = "configs/video_ground_truth.json"
PLAN = "configs/video_intake_plan.json"
LABELED = "labeled_evaluation"
STRESS = "stress_test"
ORIGIN = "AI_GENERATED"
DISCLOSURE = {
    LABELED: "Ba clip mô phỏng góc nhìn CCTV do AI tạo từ ảnh, có nhãn đối chiếu. "
             "Kết quả chỉ mô tả mẫu mô phỏng, chưa kiểm chứng bằng camera ngoài đường.",
    STRESS: "Ba clip mô phỏng góc nhìn CCTV do AI tạo từ ảnh, dùng thử tải. "
            "Lượt thử tải không chấm nhãn. Chế độ đánh giá GT v1.1 chấm riêng cả sáu clip.",
}


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def load_catalog(path=CATALOG):
    videos = read_json(path)["videos"]
    for key in ("video_id", "video_path", "sha256"):
        if len({v[key] for v in videos}) != len(videos):
            raise ValueError(f"Danh mục video trùng {key}")
    for v in videos:
        if v["source_type"] != ORIGIN or v["purpose"] not in DISCLOSURE:
            raise ValueError(f"Nguồn hoặc vai trò chưa được hỗ trợ cho {v['video_id']}")
    return videos


def metadata(purpose):
    return {
        "source_type": ORIGIN,
        "purpose": purpose,
        "field_recording": False,
        "provenance_basis": "author_declaration",
        "dataset_type": ("SYNTHETIC_AI_GENERATED_LABELED" if purpose == LABELED
                         else "SYNTHETIC_AI_GENERATED_STRESS_TEST"),
        "ground_truth_used": purpose == LABELED,
        "catalog_file": CATALOG,
        "catalog_sha256": sha256(CATALOG),
        "academic_disclosure": DISCLOSURE[purpose],
    }


def validate_labels(videos, gt_path=GROUND_TRUTH):
    gt = read_json(gt_path)
    labeled = {v["video_id"]: v for v in videos if v["purpose"] == LABELED}
    sources = gt["video_sources"]
    items = gt["ground_truth_items"]
    if set(labeled) != set(sources) or {i["video_id"] for i in items} != set(labeled):
        raise ValueError("Danh sách clip có nhãn khác danh mục đánh giá")
    meta = gt["metadata"]
    if (meta.get("source_type") != ORIGIN or meta.get("purpose") != LABELED
            or meta.get("field_recording") is not False):
        raise ValueError("Nguồn video trong tệp nhãn chưa khớp")
    for key, video in labeled.items():
        source = sources[key]
        if (source["path"] != video["video_path"] or source.get("source_type") != ORIGIN
                or source.get("location") is not None):
            raise ValueError(f"Sai đường dẫn, loại nguồn hoặc địa điểm chưa xác minh ở {key}")
    return items


def verified_group(purpose, gt_path=GROUND_TRUTH):
    """Kiểm tra trước khi ghi đầu ra. Tệp bổ sung không tự tham gia phép đo."""
    videos = load_catalog()
    group = [v for v in videos if v["purpose"] == purpose]
    if len(group) != 3:
        raise ValueError(f"Bộ đối chứng v2.0 phải có ba clip cho {purpose}")
    if purpose == LABELED:
        validate_labels(videos, gt_path)
    for v in group:
        if sha256(v["video_path"]) != v["sha256"]:
            raise ValueError(f"SHA-256 không khớp cho {v['video_path']}. Kiểm tra lại nguồn và nhãn.")
        for key in ("roi_path", "baseline_roi_path"):
            if key in v and not Path(v[key]).is_file():
                raise FileNotFoundError(v[key])
    return group


def identify_video(path):
    """Tệp đổi nội dung hoặc chỉ giống tên sau chuẩn hóa không được dùng nhãn cũ."""
    file = Path(path)
    for v in load_catalog():
        if file.resolve() == Path(v["video_path"]).resolve() and file.is_file():
            return v if sha256(file) == v["sha256"] else None
    return None


def intake_status(videos, plan_path=PLAN):
    """Chỉ kiểm kê. Có tệp không đồng nghĩa đã xác minh được xuất xứ hay nhãn."""
    plan = read_json(plan_path)["planned"]
    known = {v["sha256"]: v["video_id"] for v in videos}
    paths = {Path(v["video_path"]).resolve() for v in videos}
    for item in plan:
        path = item["video_path"]
        if Path(path).resolve() in paths:
            raise ValueError(f"Tên video dự kiến bị trùng: {path}")
        paths.add(Path(path).resolve())
        result = {"video_path": path, "purpose": item["purpose"], "status": "pending"}
        if Path(path).is_file():
            digest = sha256(path)
            result.update(status="needs_review", sha256=digest)
            if digest in known:
                result.update(status="duplicate", duplicate_of=known[digest])
            known[digest] = path
        yield result
