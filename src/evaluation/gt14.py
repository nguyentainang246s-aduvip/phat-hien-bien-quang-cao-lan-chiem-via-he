"""Chấm GT14 v15 từ vết đã chốt hoặc chạy lại từ đủ 14 video gốc."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from evaluation.scoring import SCORING_PROTOCOL, MEDIAN_IOU_THRESHOLD, compute_metrics_from_ground_truth

ROOT = Path(__file__).resolve().parents[2]
LABELS = ROOT / "GT_V15_14.json"
EXPERIMENT = Path("BAN_GIAO_V15/02_THUC_NGHIEM")
ARCHIVE = ROOT / EXPERIMENT / "du_lieu/gt14/traces.zip"
LABEL_SHA = "918f9d9a2b9c114b9b96d3557577b687b9f0e819e6940b7fe05126e09730482a"
TRACE_SHA = "a359bdacbe85a226a47b5f2fefbd37c89cd52176255e141978e6ca4258c1e7d1"
INPUTS = {
    "models/best.onnx": "3314083d49cd96a08f1a98ca0d76d707540422118a04d4bbb064ffe03582cfef",
    "configs/settings.yaml": "0edd3b493e9f0c0f6ad46375c2d65cbe38ea41eb240309aa00618d1ad5fe9b51",
    "configs/bytetrack_custom.yaml": "1c25c9903e64d62b5c77f49de3d62c2eca6c86b3ab4d6d07ebc9334524cc299a",
}


def _check(path, expected, name):
    if not path.is_file():
        raise ValueError(f"GT14 · {name} thiếu tệp {path.name}")
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != expected:
        # Git trên Windows có thể chuyển xuống dòng LF thành CRLF.
        if path.suffix in (".json", ".yaml"):
            if hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == expected:
                return
        raise ValueError(f"GT14 · {name} sai SHA-256 của {path.name}")


def _sources():
    _check(LABELS, LABEL_SHA, "nhãn")
    if (SCORING_PROTOCOL, MEDIAN_IOU_THRESHOLD) != ("object_alert_v4", 0.5):
        raise ValueError("GT14 · giao thức chấm đã thay đổi")
    return json.loads(LABELS.read_text(encoding="utf-8-sig"))["video_sources"]


def _inputs(sources):
    paths = {}
    for vid, meta in sources.items():
        path, roi = ROOT / meta["path"], ROOT / meta["roi_path"]
        if vid.startswith("H") and not roi.is_file():
            roi = ROOT / EXPERIMENT / "nguon/gt/roi" / f"{vid}.json"
        _check(path, meta["sha256"], vid)
        _check(roi, meta["roi_sha256"], vid)
        paths[vid] = path, roi
    for filename, expected in INPUTS.items():
        _check(ROOT / filename, expected, "cấu hình đo")
    return paths


def _validate(vid, meta, result, diag, crop):
    cfg = result["configuration"]
    expected = dict(imgsz=640, frame_skip=11, roi_crop_enabled=crop,
                    roi_recheck_enabled=not crop, enable_multiscale_confirm=True,
                    require_stationary=True, confirm_imgsz=960, overlap_threshold=0.30,
                    confirm_seconds=3, min_avg_confidence=0.4, device="cpu")
    timing = result["video_timing"]
    if (not all(cfg.get(key) == value for key, value in expected.items())
            or result["roi_sha256"] != meta["roi_sha256"] or diag["roi_recheck_failed"]
            or diag["roi_crop_count"] != (20 if crop else 0)
            or not (result["inference_count"] == len(result["inference_times"]) ==
                    sum(diag["tracker_imgsz_counts"].values()) == 20)
            or not (result["frames_processed"] == result["total_frames"] == 240)
            or not timing["frame_count_verified"] or timing["source_fps"] != 24
            or result["sync_playback"] or result["duration_sec"] != 10
            or result["observation_protocol"] != "observed_only_v1"):
        raise ValueError(f"GT14 · {vid} thiếu dữ liệu hoặc sai cấu hình")


def _report(results, source, crop=False):
    sources = _sources()
    if set(results) != set(sources):
        raise ValueError("GT14 · cần đủ 14 video")
    def score(rows):
        return compute_metrics_from_ground_truth(rows, LABELS)

    videos = [dict(id=vid, label=f"H{i:02d}", video_path=sources[vid]["path"], metrics=score({vid: result}))
              for i, (vid, result) in enumerate(results.items(), 1)]
    return {
        "metadata": dict(source=source, evaluation_mode="gt14", ground_truth_version="GT14",
                         scoring_protocol=SCORING_PROTOCOL, median_iou_threshold=MEDIAN_IOU_THRESHOLD,
                         generated_at=datetime.now().astimezone().isoformat(timespec="seconds"),
                         ground_truth_sha256=LABEL_SHA, inputs=INPUTS,
                         archive_sha256=TRACE_SHA if source == "archive" else None,
                         roi_crop=crop, roi_recheck=not crop,
                         inference_count=sum(r["inference_count"] for r in results.values()),
                         academic_disclosure="14 video mô phỏng. Đơn vị chấm là biển trên từng video."),
        "metrics_gt14": score(results),
        "sensitivity_h01_h11": score({k: v for k, v in results.items() if k.startswith("H")}),
        "videos": videos,
    }


def reference():
    """Chấm lại vết đã lưu, không chạy suy luận hay cần video gốc."""
    sources = _sources()
    _check(ARCHIVE, TRACE_SHA, "vết gốc")
    results = {}
    with ZipFile(ARCHIVE) as archive:
        for vid, meta in sources.items():
            data = json.loads(archive.read(f"full/{vid}.json"))
            _validate(vid, meta, data["result"], data["diag"], False)
            results[vid] = data["result"]
    return _report(results, "archive")


def run(progress=None, *, folder=None, crop=False):
    """Đo lại từ video gốc. Chế độ cắt ROI chỉ dùng cho đối chứng."""
    sources = _sources()
    paths = _inputs(sources)
    from evaluation.evaluate_videos import evaluate_single_video
    from utils.config_loader import load_settings, with_overrides

    cfg = with_overrides(load_settings(), skip_frames=11, imgsz=640,
                         roi_recheck=not crop, roi_crop=crop)
    results, diagnostics = {}, {}
    for idx, (vid, meta) in enumerate(sources.items()):
        def update(frame, total, fps):
            if progress:
                pct = int(99 * (idx + frame / max(total, 1)) / len(sources))
                progress(pct, f"GT14 · {vid} ({idx+1}/14)", frame, total, fps)

        path, roi = paths[vid]
        diag = {}
        result = evaluate_single_video(str(path), str(roi), model_path=str(ROOT / "models/best.onnx"),
                                       cfg=cfg, crop_dir=None, diagnostics=diag, progress_callback=update)
        if not result:
            raise ValueError(f"GT14 · không xử lý được {vid}")
        _validate(vid, meta, result, diag, crop)
        result.update(video_path=meta["path"], roi_config_path=meta["roi_path"])
        results[vid], diagnostics[vid] = result, diag
    _inputs(sources)
    report = _report(results, "rerun", crop)
    if folder is not None:
        dest = Path(folder)
        dest.mkdir(parents=True, exist_ok=True)
        with ZipFile(dest / "traces.zip", "x", ZIP_DEFLATED) as archive:
            for vid, result in results.items():
                data = dict(result=result, diag=diagnostics[vid])
                archive.writestr(f"{'crop' if crop else 'full'}/{vid}.json", json.dumps(data))
        (dest / "system_eval_results.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
