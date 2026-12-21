"""Chấm cảnh báo theo đối tượng trên từng clip. Giữ nhãn gốc cho mọi ROI."""
import json
from bisect import bisect_left, bisect_right
from collections import Counter
from math import isfinite, sqrt
from statistics import NormalDist

import numpy as np
from scipy.optimize import linear_sum_assignment

from tracking.verifier import TrackState

SCORING_PROTOCOL = "object_alert_v3"


def wilson_score_interval(successes: int, total: int, confidence: float = 0.95):
    """Khoảng Wilson cho một tỷ lệ. Không có mẫu thì không ước lượng."""
    if not 0 <= successes <= total or not 0 < confidence < 1:
        raise ValueError("Tử số, mẫu số hoặc mức tin cậy không hợp lệ")
    if not total:
        return None, None
    z = NormalDist().inv_cdf((1.0 + confidence) / 2)
    p = successes / total
    denominator = 1 + z**2 / total
    center = p + z**2 / (2 * total)
    delta = z * sqrt((p * (1 - p) + z**2 / (4 * total)) / total)
    return max(0.0, (center - delta) / denominator), min(1.0, (center + delta) / denominator)


def compute_box_iou(b1, b2):
    """Tính Intersection over Union (IoU) giữa 2 bounding box 2D [x1, y1, x2, y2]."""
    xA = max(b1[0], b2[0])
    yA = max(b1[1], b2[1])
    xB = min(b1[2], b2[2])
    yB = min(b1[3], b2[3])
    inter = max(0.0, xB - xA) * max(0.0, yB - yA)
    a1 = max(0.0, b1[2] - b1[0]) * max(0.0, b1[3] - b1[1])
    a2 = max(0.0, b2[2] - b2[0]) * max(0.0, b2[3] - b2[1])
    union = a1 + a2 - inter
    return inter / union if union > 0 else 0.0


def compute_temporal_iou(r1, r2):
    """Tính độ giao thoa thời gian (Temporal IoU) giữa 2 khoảng thời gian [t_start, t_end]."""
    inter = max(0.0, min(r1[1], r2[1]) - max(r1[0], r2[0]))
    union = max(r1[1], r2[1]) - min(r1[0], r2[0])
    return inter / union if union > 0 else 0.0


def _compute_best_spatial_iou(gbox: list, t_info: dict) -> tuple:
    """
    Dùng trung vị IoU và trung vị tọa độ tâm qua các hộp của track.
    Chỉ dùng best_box khi thiếu lịch sử.
    """
    tbox = t_info.get("best_box", [0, 0, 0, 0])
    all_boxes = t_info.get("boxes", [])
    if all_boxes:
        # Tính Median IoU trên chuỗi lịch sử quan sát thực tế (phản ánh độ chính xác định vị tự nhiên, không lấy max 1.00)
        ious = [compute_box_iou(gbox, b) for b in all_boxes]
        s_iou = float(np.median(ious)) if ious else compute_box_iou(gbox, tbox)
        med_cx = float(np.median([(b[0] + b[2]) / 2.0 for b in all_boxes]))
        med_cy = float(np.median([(b[1] + b[3]) / 2.0 for b in all_boxes]))
        c_tr = (med_cx, med_cy)
    else:
        s_iou = compute_box_iou(gbox, tbox)
        c_tr = ((tbox[0] + tbox[2]) / 2.0, (tbox[1] + tbox[3]) / 2.0)

    c_gt = ((gbox[0] + gbox[2]) / 2.0, (gbox[1] + gbox[3]) / 2.0)
    dist_px = ((c_gt[0] - c_tr[0]) ** 2 + (c_gt[1] - c_tr[1]) ** 2) ** 0.5
    inside = (gbox[0] <= c_tr[0] <= gbox[2]) and (gbox[1] <= c_tr[1] <= gbox[3])
    return s_iou, dist_px, inside


def _validate_history(tracks, times):
    """Các bước của mỗi track trỏ đến đúng một hộp quan sát trong lượt suy luận."""
    if any(not isfinite(t) or t < 0 for t in times) or any(a >= b for a, b in zip(times, times[1:])):
        raise ValueError("Mốc suy luận không hợp lệ")
    for tid, track in tracks.items():
        steps = track.get("observed_steps")
        if (not steps or len(steps) != len(track["boxes"])
                or len(steps) != track.get("total_detections", len(steps))
                or any(type(k) is not int or not 0 <= k < len(times) for k in steps)
                or any(a >= b for a, b in zip(steps, steps[1:]))):
            raise ValueError(f"Lịch sử quan sát không hợp lệ ở track {tid}")


def _window_evidence(track, start, end, fps, window):
    if window is None:
        # Dữ liệu lịch sử v2 chỉ có mốc đầu và cuối. Không suy diễn số mẫu.
        first, last = track["first_frame"] / fps, track["last_frame"] / fps
        if first > last or (first == last and not start <= first <= end):
            return None
        if first < last and (last <= start or first >= end):
            return None
        return track, compute_temporal_iou((start, end), (first, last)), None, None

    # IoU rời rạc trên các lượt thực sự chạy AI, dùng cùng cửa sổ cho hình học.
    lo, hi = window
    steps = track["observed_steps"]
    left, right = bisect_left(steps, lo), bisect_left(steps, hi)
    hits = right - left
    if not hits:
        return None
    slots = hi - lo
    temporal = hits / (slots + len(steps) - hits)
    return {"boxes": track["boxes"][left:right]}, temporal, hits, slots


def match_gt_to_tracks_robust(gt_items_for_video: list, tracks_summary: dict, fps: float = 24.0,
                              *, inference_times=None) -> dict:
    """Ghép một-một, tối đa số cặp hợp lệ rồi tối đa tổng điểm. Không dùng ID kỳ vọng."""
    if not isfinite(fps) or fps <= 0:
        raise ValueError("FPS không hợp lệ")
    if not gt_items_for_video or not tracks_summary:
        return {}
    if inference_times is not None:
        _validate_history(tracks_summary, inference_times)
    elif any("observed_steps" in t for t in tracks_summary.values()):
        raise ValueError("Thiếu mốc suy luận của video")
    tids = list(tracks_summary)
    costs = np.full((len(gt_items_for_video), len(tids)), 1e6)
    candidates = {}
    for i, item in enumerate(gt_items_for_video):
        box = item["approx_box_xyxy"]
        start, end = item["appearance_time_range_sec"]
        window = None if inference_times is None else (
            bisect_left(inference_times, start), bisect_right(inference_times, end)
        )
        for j, tid in enumerate(tids):
            track = tracks_summary[tid]
            evidence = _window_evidence(track, start, end, fps, window)
            if evidence is None:
                continue
            local_track, temporal, hits, slots = evidence
            spatial, dist, inside = _compute_best_spatial_iou(box, local_track)
            if not (spatial >= 0.05 or (inside and dist <= 150.0)):
                continue
            affinity = (0.4 * spatial + 0.3 * max(0.0, 1.0 - dist / 1000.0)
                        + 0.3 * temporal + (0.3 if inside else 0.0))
            if affinity < 0.20:
                continue
            costs[i, j] = -affinity
            candidates[i, j] = {
                "matched_track_id": tid,
                "expected_track_id": item.get("expected_track_id"),
                "match_method": "observed_steps_bipartite" if window is not None else "spatio_temporal_bipartite",
                "observations_in_window": hits,
                "inference_steps_in_window": slots,
                "match_score": round(affinity, 3),
                "match_confidence": round(affinity, 3),  # Khóa cũ, điểm ghép có thể tới 1,3.
                "spatial_iou": round(spatial, 3),
                "temporal_iou": round(temporal, 3),
                "center_dist_px": round(dist, 1),
                "is_center_inside": inside,
                "track_info": track,
            }
    rows, cols = linear_sum_assignment(costs)
    return {gt_items_for_video[i]["object_id"]: candidates[i, j]
            for i, j in zip(rows, cols) if (i, j) in candidates}


def _track_stats(track):
    def mean(key, decimals):
        values = track.get(key, [])
        return round(float(np.mean(values)), decimals) if values else 0.0

    return {
        "total_detections": track.get("total_detections", 0),
        "avg_conf": mean("conf_list", 3),
        "avg_overlap": mean("overlap_list", 1),
        "best_crop_path": track.get("best_crop_path", "").replace("\\", "/"),
    }


def _labeled_row(item, match, seconds):
    track = match.get("track_info", {})
    status = track["final_status"] if match else "UNKNOWN"
    confirmed = status == TrackState.CONFIRMED
    positive = item["ground_truth_label"] == "VIOLATION"
    start, end = item["appearance_time_range_sec"]
    duration = end - start
    short = positive and seconds is not None and seconds > 0 and duration + 1e-9 < seconds
    if positive:
        outcome = "TP" if confirmed else "FN"
        note = "Ghép được track đã xác nhận." if confirmed else (
            "Track chưa xác nhận." if match else "Không ghép được track cho nhãn vi phạm.")
    else:
        outcome = "FP" if confirmed else "TN"
        note = "Track xác nhận trên nhãn NORMAL." if confirmed else (
            "Có track nhưng không có cảnh báo." if match
            else "Không có cảnh báo ghép được. Không chứng minh đã nhận diện biển hợp lệ.")
    if short:
        note += f" Khoảng nhãn {duration:.2f} s ngắn hơn ngưỡng {seconds:g} s. Vẫn chấm theo nhãn."
    return {
        "object_id": item["object_id"], "video_id": item["video_id"],
        "row_type": "ground_truth", "gt_label": item["ground_truth_label"],
        "expected_track_id": item.get("expected_track_id"),
        "matched_track_id": match.get("matched_track_id"),
        "match_method": match.get("match_method", "unmatched"),
        "match_score": match.get("match_score"), "match_confidence": match.get("match_confidence", 0.0),
        "spatial_iou": match.get("spatial_iou", 0.0), "temporal_iou": match.get("temporal_iou", 0.0),
        "observations_in_window": match.get("observations_in_window"),
        "inference_steps_in_window": match.get("inference_steps_in_window"),
        "description": item.get("description", ""), "justification": item.get("justification", ""),
        "system_status": status, "eval_result": outcome, "scoring_note": note,
        "label_duration_sec": round(duration, 6), "confirm_seconds": seconds,
        "short_positive_window": short,
        **_track_stats(track),
    }


def _extra_alert(vid, tid, track):
    return {
        "object_id": f"UNMATCHED_{vid}_T{tid}", "video_id": vid,
        "row_type": "unmatched_alert", "gt_label": "BACKGROUND",
        "matched_track_id": tid, "expected_track_id": None,
        "match_method": "unmatched_false_positive", "match_score": None, "match_confidence": 0.0,
        "spatial_iou": 0.0, "temporal_iou": 0.0,
        "observations_in_window": None, "inference_steps_in_window": None,
        "description": f"Track #{tid} đã xác nhận, ngoài các cặp ghép",
        "justification": "Không có nhãn được ghép một-một.",
        "system_status": TrackState.CONFIRMED, "eval_result": "FP",
        "scoring_note": "FP theo quy ước. Cần kiểm tra độ đầy đủ của nhãn.",
        "label_duration_sec": None, "confirm_seconds": None, "short_positive_window": False,
        **_track_stats(track),
    }


def compute_metrics_from_ground_truth(results_by_video: dict, gt_file: str):
    """Chỉ chấm clip đã xử lý. Track dương khi từng đạt CONFIRMED trong clip."""
    with open(gt_file, encoding="utf-8-sig") as f:
        items = json.load(f)["ground_truth_items"]
    if not results_by_video:
        raise ValueError("Chưa có clip để chấm")
    groups = {vid: [] for vid in results_by_video}
    for item in items:
        vid = item["video_id"]
        if vid not in groups:
            continue
        start, end = item["appearance_time_range_sec"]
        if (item["ground_truth_label"] not in ("VIOLATION", "NORMAL")
                or not 0 <= start < end or not isfinite(end)):
            raise ValueError(f"Nhãn hoặc thời gian không hợp lệ ở {item['object_id']}")
        groups[vid].append(item)

    labels, extras = [], []
    track_count = 0
    for vid, result in results_by_video.items():
        gt = groups[vid]
        if not gt or len({it["object_id"] for it in gt}) != len(gt):
            raise ValueError(f"Thiếu nhãn hoặc trùng mã đối tượng trong {vid}")
        if not result or not isinstance(result.get("tracks"), dict):
            raise ValueError(f"Thiếu kết quả bám vết của {vid}")
        tracks = result["tracks"]
        track_count += len(tracks)
        duration = result.get("duration_sec") or 0
        fps = result["total_frames"] / duration if duration > 0 and "total_frames" in result else 24.0
        matches = match_gt_to_tracks_robust(gt, tracks, fps, inference_times=result.get("inference_times"))
        seconds = result.get("configuration", {}).get("confirm_seconds")
        labels.extend(_labeled_row(it, matches.get(it["object_id"], {}), seconds) for it in gt)
        assigned = {m["matched_track_id"] for m in matches.values()}
        extras.extend(_extra_alert(vid, tid, t) for tid, t in tracks.items()
                      if tid not in assigned and t["final_status"] == TrackState.CONFIRMED)

    rows = labels + extras
    counts = Counter(r["eval_result"] for r in rows)
    tp, fp, fn, tn = (counts[k] for k in ("TP", "FP", "FN", "TN"))
    positive = [r for r in labels if r["gt_label"] == "VIOLATION"]
    unmatched = [r for r in labels if r["matched_track_id"] is None]
    if (tp + fn != len(positive) or tp + fp + fn + tn != len(rows)
            or tp + fp != sum(t["final_status"] == TrackState.CONFIRMED
                              for r in results_by_video.values() for t in r["tracks"].values())):
        raise ValueError("Tổng nhãn, cảnh báo và số dòng đối chiếu không khớp")
    return {
        "total_tracks": track_count,
        "total_ground_truth_objects": len(labels),
        "evaluation_row_count": len(rows),
        "matched_gt_count": len(labels) - len(unmatched),
        "unmatched_confirmed_count": len(extras),
        "unmatched_tn_count": sum(r["eval_result"] == "TN" for r in unmatched),
        "unmatched_fn_count": sum(r["eval_result"] == "FN" for r in unmatched),
        "short_positive_ids": [r["object_id"] for r in positive if r["short_positive_window"]],
        "true_positives": tp, "false_positives": fp, "false_negatives": fn, "true_negatives": tn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "f1_score": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
        "precision_wilson_95_ci": wilson_score_interval(tp, tp + fp),
        "recall_wilson_95_ci": wilson_score_interval(tp, tp + fn),
        "item_evaluations": rows,
    }


def export_metrics(metrics):
    """Chỉ làm tròn khi xuất, giữ None nếu mẫu số bằng 0."""
    exported = metrics.copy()
    for name in ("precision", "recall", "f1_score"):
        value = metrics[name]
        exported[name] = round(value, 4) if value is not None else None
    for name in ("precision_wilson_95_ci", "recall_wilson_95_ci"):
        exported[name] = [round(v, 4) if v is not None else None for v in metrics[name]]
    return exported
