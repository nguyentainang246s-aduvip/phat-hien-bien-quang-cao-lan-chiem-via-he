"""
==============================================================================
ĐỒ ÁN TỐT NGHIỆP: PHÁT HIỆN BIỂN HIỆU/BIỂN QUẢNG CÁO LẤN CHIẾM VỈA HÈ QUA CCTV
Đánh giá hệ thống trên sáu video mô phỏng góc nhìn CCTV có nhãn đối chiếu.
Tự động hóa 100%: Đo timer từng khâu, ghi log trace từng frame, đối chiếu Ground Truth
từ bộ nhãn GT v1.1 và xuất báo cáo Markdown + JSON Single Source of Truth
==============================================================================
"""

import csv
import os
import sys
import time
import json
import platform
import hashlib
from collections import Counter

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')


def compute_file_sha256(filepath: str) -> str:
    """Tính mã băm SHA-256 từ file vật lý thực tế trên đĩa."""
    if not os.path.exists(filepath):
        return "FILE_NOT_FOUND"
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(8192):
            h.update(chunk)
    return h.hexdigest()


sys_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if sys_root not in sys.path:
    sys.path.insert(0, sys_root)

if __name__ == "__main__":
    from evaluation_cli import prepare_run, run_cli
    from functools import partial
    destination, legacy_cli = prepare_run(
        "labeled", "Chấm 6 clip mô phỏng theo GT v1.1. Xuất JSON, CSV, Markdown, nhật ký và ảnh cắt.",
        allow_legacy=True)

import cv2
import numpy as np

from frozen_gt import LABEL_FILE as GROUND_TRUTH_FILE, reference
from video_catalog import CATALOG, GROUND_TRUTH, LABELED, identify_video, load_catalog, metadata, validate_labels, verified_group
from camera.video_file import open_video
from evaluation.observations import OBSERVATION_PROTOCOL, is_observation
from tracking.verifier import TrackState
from roi.roi_manager import ROIManager
from roi.source import ROIError, resolve_roi
from utils.fps_tracker import session_rates
from utils.config_loader import (
    recheck_options,
    load_settings, with_overrides, resolve_model_path, pipeline_metadata, model_label,
    build_tracker_from_settings,
    build_checker_from_settings,
    build_verifier_from_settings,
)

REPORT_FILE = "docs/reports/BAO_CAO_DANH_GIA_VIDEO_MO_PHONG.md"
JSON_OUTPUT = "artifacts/evaluation/system_eval_results.json"
LOG_FILE = "artifacts/evaluation/evaluation_run.log"


# Giữ các hàm đã được script thí nghiệm nhập từ evaluate_videos.
from evaluation.scoring import (
    SCORING_PROTOCOL, MEDIAN_IOU_THRESHOLD, compute_box_iou, compute_temporal_iou, compute_metrics_from_ground_truth,
    export_metrics, match_gt_to_tracks_robust, wilson_score_interval,
)


def _pct(value):
    return f"{value * 100:.2f}%" if value is not None else "N/A"


def _interval(bounds):
    return " – ".join(_pct(x) for x in bounds) if bounds[0] is not None else "N/A"


def _write_scoring_table(mf, a, b):
    mf.write("## 4. Đánh giá cảnh báo theo đối tượng\n\n")
    mf.write("Một track được tính dương nếu từng đạt CONFIRMED. Ghép một-một trong từng clip. "
             "Mỗi nhãn tạo một dòng. Mỗi track dương chưa ghép tạo thêm một FP. "
             "TN chỉ cho biết không có cảnh báo ghép với nhãn NORMAL.\n\n")
    mf.write("| Đại lượng | ROI A | ROI B | Diễn giải |\n|---|---:|---:|---|\n")
    for key, title, note in [
        ("total_tracks", "Track", "Tổng số ID theo từng clip, gồm cả track không được chấm"),
        ("total_ground_truth_objects", "Nhãn", "Mỗi đối tượng tính một lần"),
        ("matched_gt_count", "Nhãn ghép được", "IoU trung vị ≥ 0,50 trong khoảng nhãn"),
        ("evaluation_row_count", "Dòng đối chiếu", "TP + FP + FN + TN"),
        ("true_positives", "TP", "Nhãn VIOLATION có track đã xác nhận"),
        ("false_positives", "FP", "Xác nhận trên nhãn NORMAL hoặc ngoài cặp ghép"),
        ("unmatched_confirmed_count", "Trong FP, số ngoài cặp ghép", "Cần rà độ đầy đủ của nhãn"),
        ("false_negatives", "FN", "Nhãn VIOLATION thiếu cảnh báo ghép được"),
        ("unmatched_fn_count", "Trong FN, số không có track ghép", "Trạng thái UNKNOWN"),
        ("true_negatives", "TN", "Nhãn NORMAL không có cảnh báo ghép được"),
        ("unmatched_tn_count", "Trong TN, số không có track ghép", "Trạng thái UNKNOWN"),
    ]:
        mf.write(f"| {title} | {a[key]} | {b[key]} | {note} |\n")
    for key, title, formula in [("precision", "Precision", "TP / (TP + FP)"),
                                ("recall", "Recall", "TP / (TP + FN)"),
                                ("f1_score", "F1", "2TP / (2TP + FP + FN)")]:
        if key != "f1_score":
            formula += " · Wilson 95% cho B " + _interval(b[key + "_wilson_95_ci"])
        mf.write(f"| {title} | {_pct(a[key])} | **{_pct(b[key])}** | {formula} |\n")
    mf.write("\nN/A nghĩa là mẫu số bằng 0. Khoảng Wilson chỉ tham khảo theo từng dòng. "
             "Các đối tượng trong cùng clip có thể phụ thuộc nhau. "
             "Chưa thể ước lượng báo sai theo camera/ngày từ các clip mô phỏng.\n\n")


def evaluate_single_video(
    video_path: str,
    roi_config_path: str,
    model_path: str = None,
    conf_threshold: float = None,
    overlap_threshold: float = None,
    confirm_frames: int = None,
    confirm_seconds: float = None,
    frame_skip: int = None,
    crop_dir: str = "artifacts/evaluation/video_eval_crops",
    log_file_handle = None,
    progress_callback = None,
    cfg: dict = None,
    diagnostics: dict = None,
):
    """Đánh giá một clip. crop_dir=None bỏ ghi ảnh, diagnostics nhận số đo khi cần."""
    cfg = with_overrides(
        cfg if cfg is not None else load_settings(), conf=conf_threshold, overlap=overlap_threshold,
        confirm_frames=confirm_frames, confirm_seconds=confirm_seconds, skip_frames=frame_skip,
    )
    model_path = resolve_model_path(cfg, model_path)
    frame_skip = cfg["performance"]["frame_skip"]
    det_cfg = cfg["detector"]
    conf_threshold = det_cfg["conf_threshold"]
    overlap_threshold = cfg["spatial"]["overlap_threshold"]
    confirm_frames = cfg["temporal"]["confirm_frames"]
    confirm_seconds = cfg["temporal"]["confirm_seconds"]
    min_avg_conf = cfg["temporal"]["min_avg_confidence"]
    max_disp = cfg["enhancements"]["motion_filter"]["max_displacement_pixels"]

    if not os.path.exists(video_path):
        err = f"[LOI] Khong tim thay video: {video_path}"
        print(err)
        if log_file_handle: log_file_handle.write(err + "\n")
        return None

    if not os.path.exists(roi_config_path):
        err = f"[LOI] Khong tim thay ROI config: {roi_config_path}"
        print(err)
        if log_file_handle: log_file_handle.write(err + "\n")
        return None

    roi_manager = ROIManager(roi_config_path)
    roi_sha256 = compute_file_sha256(roi_config_path)
    roi_pts_count = sum(len(p) for p in roi_manager.polygons) if roi_manager.polygons else 0

    header_msg = (
        f"{'='*75}\n"
        f"[START] BAT DAU DANH GIA VIDEO: {video_path}\n"
        f"   - ROI Config: {roi_config_path} (Points: {roi_pts_count}, SHA-256: {roi_sha256})\n"
        f"   - Model     : {model_path} (Conf: {conf_threshold*100:.0f}%, Overlap: {overlap_threshold*100:.0f}%)\n"
        f"   - Temporal  : confirm_seconds={confirm_seconds}s (frames if seconds=0: {confirm_frames}, min_conf: {min_avg_conf}, max_disp: {max_disp}px)\n"
        f"   - Perf      : frame_skip={frame_skip} (suy luan 1 trong moi {frame_skip + 1} frames, cac frame bo qua chi doc video)\n"
        f"{'='*75}"
    )
    print(header_msg)
    if log_file_handle:
        log_file_handle.write(header_msg + "\n")

    with open_video(video_path) as video:
        total_frames = video.expected
        effective_fps = video.fps / (frame_skip + 1)
        warning = video.sampling_warning(frame_skip, cfg["temporal"]["max_observation_gap_seconds"])
        if warning:
            print(f"[CẢNH BÁO VIDEO] {warning}")
        width, height = video.width, video.height

        roi_ready = width > 0 and height > 0 and roi_manager.validate_resolution(width, height)

        tracker = build_tracker_from_settings(
            cfg,
            model_path=model_path,
            roi_polygons=roi_manager.polygons,
            allow_roi_crop=roi_ready,
            effective_fps=effective_fps,
        )
        checker = build_checker_from_settings(cfg)
        verifier = build_verifier_from_settings(cfg, source_fps=effective_fps)
        run = pipeline_metadata(tracker, checker, verifier, frame_skip)

        video_basename = os.path.splitext(os.path.basename(video_path))[0].replace(" ", "_")
        if crop_dir is not None:
            video_crop_dir = os.path.join(crop_dir, video_basename)
            os.makedirs(video_crop_dir, exist_ok=True)
        if diagnostics is not None:
            scale_counts, first_confirmed, alerts = {}, {}, []
            clahe_count = 0
            roi_crop_count = 0

        tracks_summary = {}
        inference_times = []
        coasts_by_id = Counter()
        track_latencies = []       # tracker.track time (ms)
        verifier_latencies = []    # verifier.process_frame time (ms)
        infer_frame_latencies = [] # total time for inferred frames (ms)
        skip_frame_latencies = []  # total time for skipped frames (ms)

        prev_track_status = {}
        frame_idx = 0
        if diagnostics is not None:
            cpu_start = time.process_time()
        t_start = time.perf_counter()

        while True:
            t_frame_start = time.perf_counter()
            ret, frame = video.read()
            if not ret or frame is None:
                break

            frame_idx = video.decoded
            is_infer = (frame_skip <= 0) or (frame_idx % (frame_skip + 1) == 1)

            if is_infer:
                clean_frame = frame.copy() if crop_dir is not None else None

                # 1. Timer cho Detection + Tracking
                t0 = time.perf_counter()
                tracked_objs = tracker.track(frame)
                t_track = (time.perf_counter() - t0) * 1000
                track_latencies.append(t_track)
                if diagnostics is not None:
                    size = str(tracker.last_infer_imgsz)
                    scale_counts[size] = scale_counts.get(size, 0) + 1
                    clahe_count += int(tracker.last_lowlight_applied)
                    roi_crop_count += int(tracker.last_roi_crop is not None)

                # 2. Timer cho Temporal Verifier & Spatial Check
                simulated_ts = video.timestamp
                # Một mốc cho mỗi lần chạy AI, kể cả khi không có biển nào.
                inference_times.append(simulated_ts)
                t0 = time.perf_counter()
                verified_objs = verifier.process_frame(
                    tracked_objs, checker, roi_manager.polygons, current_timestamp=simulated_ts,
                    **recheck_options(tracker, frame),
                )
                t_verify = (time.perf_counter() - t0) * 1000
                verifier_latencies.append(t_verify)

                t_infer_total = (time.perf_counter() - t_frame_start) * 1000
                infer_frame_latencies.append(t_infer_total)

                for vo in verified_objs:
                    tid = vo["track_id"]
                    if tid <= 0:
                        continue
                    # Không để hộp duy trì tạo track, kéo dài thời gian ghép nhãn
                    # hoặc cạnh tranh với quan sát thật khi chọn ảnh đại diện.
                    if not is_observation(vo):
                        coasts_by_id[tid] += 1
                        continue

                    box = vo["box"]
                    conf = vo["conf"]
                    spatial = vo["spatial_res"]
                    t_status = vo["temporal_status"]
                    if diagnostics is not None:
                        if t_status == TrackState.CONFIRMED:
                            first_confirmed.setdefault(tid, frame_idx)
                        if vo.get("is_new_alert", False):
                            alerts.append({"frame": frame_idx, "track_id": tid, "box": list(map(int, box))})

                    rec = verifier.track_records.get(tid, {})
                    cnt = rec.get("count", 0)
                    confs = [c for t, c in rec.get("viol_confs", [])]
                    running_avg = (sum(confs) / len(confs)) if confs else conf

                    # Log su kien chuyen trang thai
                    old_status = prev_track_status.get(tid, None)
                    if old_status is not None and old_status != t_status:
                        if log_file_handle:
                            log_file_handle.write(
                                f"  >>> [STATUS CHANGE] Track #{tid:02d}: {old_status} -> {t_status} "
                                f"tai F{frame_idx:03d} ({simulated_ts:.2f}s) | streak={cnt} frames, "
                                f"running_avg_conf={running_avg:.3f} (gate={verifier.min_avg_confidence:.2f})\n"
                            )
                    prev_track_status[tid] = t_status

                    # Log trace chi tiet cho cac track trong yeu (#3, #7, #8, #11, #14)
                    if log_file_handle and tid in {3, 7, 8, 11, 14}:
                        reason_info = f" [REASON: {vo['suspect_reason']}]" if vo.get("suspect_reason") else ""
                        log_file_handle.write(
                            f"  [TRACE F{frame_idx:03d} - {simulated_ts:.2f}s] Track #{tid:02d}: "
                            f"conf={conf:.2f}, running_avg_conf={running_avg:.3f}, streak={cnt}, "
                            f"overlap={spatial['overlap_ratio']*100:5.1f}%, base_in_roi={spatial.get('is_base_inside', False)}, "
                            f"is_viol={spatial['is_violation']}, status={t_status}{reason_info}\n"
                        )

                    if tid not in tracks_summary:
                        tracks_summary[tid] = {
                            "track_id": tid,
                            "first_frame": frame_idx,
                            "last_frame": frame_idx,
                            "total_detections": 0,
                            "conf_list": [],
                            "overlap_list": [],
                            "boxes": [],
                            "observed_steps": [],
                            "best_box": [0, 0, 0, 0],
                            "is_spatial_viol_count": 0,
                            "final_status": t_status,
                            "best_conf": 0.0,
                            "best_crop_path": ""
                        }

                    t_info = tracks_summary[tid]
                    t_info["last_frame"] = frame_idx
                    t_info["total_detections"] += 1
                    t_info["conf_list"].append(conf)
                    t_info["overlap_list"].append(spatial["overlap_ratio"] * 100)
                    t_info["boxes"].append([int(v) for v in box])
                    t_info["observed_steps"].append(len(inference_times) - 1)
                    t_info["is_spatial_viol_count"] += (1 if spatial["is_violation"] else 0)
                    STATUS_PRIO = {TrackState.NORMAL: 0, TrackState.SUSPECTED: 1, TrackState.CONFIRMED: 2}
                    if STATUS_PRIO.get(t_status, 0) >= STATUS_PRIO.get(t_info.get("final_status", TrackState.NORMAL), 0):
                        t_info["final_status"] = t_status

                    # Luu crop anh tieu bieu co conf cao nhat
                    if conf > t_info["best_conf"]:
                        t_info["best_conf"] = conf
                        x1, y1, x2, y2 = [int(v) for v in box]
                        x1, y1 = max(0, x1), max(0, y1)
                        x2, y2 = min(width, x2), min(height, y2)
                        t_info["best_box"] = [x1, y1, x2, y2]
                        if clean_frame is not None and (x2 - x1) > 10 and (y2 - y1) > 10:
                            crop = clean_frame[y1:y2, x1:x2]
                            crop_fname = f"track_{tid}_conf{int(conf*100)}.jpg"
                            crop_path = os.path.join(video_crop_dir, crop_fname)
                            if not cv2.imwrite(crop_path, crop):
                                raise OSError(f"Không ghi được ảnh cắt: {crop_path}")
                            t_info["best_crop_path"] = crop_path
            else:
                # Frame bi bo qua: chi cap.read(), khong chay ByteTrack
                t_skip_total = (time.perf_counter() - t_frame_start) * 1000
                skip_frame_latencies.append(t_skip_total)

            if progress_callback and (frame_idx % 8 == 0 or frame_idx == total_frames):
                partial = session_rates(frame_idx, len(track_latencies), time.perf_counter() - t_start)
                progress_callback(frame_idx, total_frames, round(partial["processing_fps"], 1))

        total_time = time.perf_counter() - t_start
    rates = session_rates(frame_idx, len(track_latencies), total_time)
    counts = {
        "observed_boxes": sum(t["total_detections"] for t in tracks_summary.values()),
        "coasted_boxes": sum(coasts_by_id.values()),
    }
    for tid, track in tracks_summary.items():
        track["coasted_boxes"] = coasts_by_id[tid]
    if diagnostics is not None:
        # Cùng cửa sổ với thông lượng, gồm giải mã, khung suy luận đầu và các luồng CPU.
        diagnostics.update(
            **counts,
            process_cpu_sec=time.process_time() - cpu_start, wall_sec=total_time,
            inference_count=len(track_latencies), tracker_imgsz_counts=scale_counts,
            multiscale_active_at_end=tracker.enable_multiscale_confirm,
            roi_crop_count=roi_crop_count,
            roi_recheck_calls=getattr(tracker, "roi_recheck_calls", 0),
            roi_recheck_failed=getattr(tracker, "roi_recheck_failed", False),
            clahe_count=clahe_count, first_confirmed_frame=first_confirmed, alerts=alerts,
        )
    avg_fps = rates["processing_fps"]

    # Loai bo frame khoi dong dau tien (warmup frame) de do trinh on dinh
    warm_track = track_latencies[1:] if len(track_latencies) > 1 else track_latencies
    warm_infer = infer_frame_latencies[1:] if len(infer_frame_latencies) > 1 else infer_frame_latencies

    warmup_sec = float(infer_frame_latencies[0]) / 1000.0 if infer_frame_latencies else 0.0
    steady_time = max(0.001, total_time - warmup_sec)
    steady_fps = (frame_idx - 1) / steady_time if (frame_idx > 1 and steady_time > 0) else avg_fps

    latency_stats = {
        "warmup_frame_ms": round(float(track_latencies[0]), 2) if track_latencies else 0.0,
        "steady_state_fps": round(steady_fps, 1),
        "overall_fps": round(avg_fps, 1),
        "tracker_mean_ms": round(float(np.mean(warm_track)), 2) if warm_track else 0.0,
        "tracker_p50_ms": round(float(np.percentile(warm_track, 50)), 2) if warm_track else 0.0,
        "tracker_p95_ms": round(float(np.percentile(warm_track, 95)), 2) if warm_track else 0.0,
        "verifier_mean_ms": round(float(np.mean(verifier_latencies)), 2) if verifier_latencies else 0.0,
        "verifier_p50_ms": round(float(np.percentile(verifier_latencies, 50)), 2) if verifier_latencies else 0.0,
        "verifier_p95_ms": round(float(np.percentile(verifier_latencies, 95)), 2) if verifier_latencies else 0.0,
        "inferred_frame_mean_ms": round(float(np.mean(warm_infer)), 2) if warm_infer else 0.0,
        "inferred_frame_p50_ms": round(float(np.percentile(warm_infer, 50)), 2) if warm_infer else 0.0,
        "inferred_frame_p95_ms": round(float(np.percentile(warm_infer, 95)), 2) if warm_infer else 0.0,
        "skipped_frame_mean_ms": round(float(np.mean(skip_frame_latencies)), 2) if skip_frame_latencies else 0.0,
    }

    perf_report = (
        f"\n[DONE] DA XU LY XONG {frame_idx}/{total_frames or '?'} FRAMES ({video.timestamp:.1f}s)\n"
        f"[THONG LUONG] Khong khoa nhip: {avg_fps:.1f} FPS | AI {rates['inference_hz']:.2f} Hz (Tong thoi gian: {total_time:.3f}s)\n"
        f"[DO TRE - LATENCY] (Khong tinh frame khoi dong dau tien: {latency_stats['warmup_frame_ms']} ms):\n"
        f"   - AI Detection + ByteTrack (imgsz={det_cfg['imgsz']}, {run['runtime']}, {run['device']}): "
        f"Mean = {latency_stats['tracker_mean_ms']} ms | p50 = {latency_stats['tracker_p50_ms']} ms | p95 = {latency_stats['tracker_p95_ms']} ms\n"
        f"   - Spatial Check + Verifier (Python):           "
        f"Mean = {latency_stats['verifier_mean_ms']} ms | p50 = {latency_stats['verifier_p50_ms']} ms | p95 = {latency_stats['verifier_p95_ms']} ms\n"
        f"   - Tong do tre 1 frame suy luan (Inferred):    "
        f"Mean = {latency_stats['inferred_frame_mean_ms']} ms | p50 = {latency_stats['inferred_frame_p50_ms']} ms | p95 = {latency_stats['inferred_frame_p95_ms']} ms\n"
        f"   - Do tre 1 frame bo qua (Skipped Frame Read): "
        f"Mean = {latency_stats['skipped_frame_mean_ms']} ms\n"
        f"[TRACKS] {OBSERVATION_PROTOCOL} | {len(tracks_summary)} ID | "
        f"{counts['observed_boxes']} quan sat | {counts['coasted_boxes']} hop tam\n"
        f"{'-'*75}\n"
        f"{'Track ID':<10} | {'Quan sat':<8} | {'Hop tam':<7} | {'Avg Conf':<10} | {'Avg Overlap':<12} | {'Trang thai phan quyet'}\n"
        f"{'-'*75}"
    )
    print(perf_report)
    if log_file_handle:
        log_file_handle.write(perf_report + "\n")

    confirmed_count = 0
    suspected_count = 0
    normal_count = 0

    for tid, info in sorted(tracks_summary.items()):
        avg_c = np.mean(info["conf_list"]) if info["conf_list"] else 0
        avg_ov = np.mean(info["overlap_list"]) if info["overlap_list"] else 0
        status_str = info["final_status"]

        if status_str == TrackState.CONFIRMED:
            confirmed_count += 1
            status_display = "[VI PHAM] CONFIRMED"
        elif status_str == TrackState.SUSPECTED:
            suspected_count += 1
            status_display = "[NGHI VAN] SUSPECTED"
        else:
            normal_count += 1
            status_display = "[HOP LE] NORMAL"

        line_str = (f"#{tid:<9} | {info['total_detections']:<8} | {info['coasted_boxes']:<7} | "
                    f"{avg_c*100:>5.1f}%    | {avg_ov:>6.1f}%      | {status_display}")
        print(line_str)
        if log_file_handle:
            log_file_handle.write(line_str + "\n")

    summary_str = (
        f"{'-'*75}\n"
        f"[KET QUA] CONFIRMED (Vi pham): {confirmed_count} | SUSPECTED (Nghi van): {suspected_count} | NORMAL (Hop le): {normal_count}\n"
        f"{'='*75}\n"
    )
    print(summary_str)
    if log_file_handle:
        log_file_handle.write(summary_str + "\n")

    return {
        "configuration": run,
        "observation_protocol": OBSERVATION_PROTOCOL,
        **counts,
        "video_path": video_path,
        "video_basename": video_basename,
        "roi_config_path": roi_config_path,
        "roi_points": roi_pts_count,
        "roi_sha256": roi_sha256,
        "total_frames": frame_idx,
        "duration_sec": video.timestamp,
        "video_timing": video.metadata(),
        **rates,
        "sync_playback": False,
        "avg_fps": avg_fps,
        "latency_stats": latency_stats,
        "tracks": tracks_summary,
        "inference_times": inference_times,
        "confirmed_count": confirmed_count,
        "suspected_count": suspected_count,
        "normal_count": normal_count
    }


def _export_tables(folder, report):
    """UTF-8 with BOM for Excel. Ratios retain the JSON scale of 0–1."""
    columns = ("total_ground_truth_objects", "true_positives", "false_positives", "false_negatives",
               "true_negatives", "precision", "recall", "f1_score")
    with open(os.path.join(folder, "per_video.csv"), "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("video_id", "video_path", *columns))
        for video in report["videos"]:
            writer.writerow((video["video_id"], video["video_path"], *(video["metrics"][k] for k in columns)))
    rows = report["metrics_version_b_official"]["item_evaluations"]
    with open(os.path.join(folder, "per_object.csv"), "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run_full_evaluation(progress_callback=None, custom_logger=None, cfg=None, *, out_dir=None, legacy=False):
    """Default to the frozen six clips. Legacy uses the original three-clip cohort."""
    if out_dir is None:
        out_dir = os.path.join("artifacts", "runs", "evaluation", "legacy" if legacy else "gt_v1_1")
    log_file, report_file, json_output = (
        os.path.join(out_dir, os.path.basename(path)) for path in (LOG_FILE, REPORT_FILE, JSON_OUTPUT)
    )
    crop_dir = os.path.join(out_dir, "video_eval_crops")
    cfg = cfg if cfg is not None else load_settings()
    model = resolve_model_path(cfg)
    gt_file = GROUND_TRUTH if legacy else GROUND_TRUTH_FILE
    if legacy:
        group, source_meta = verified_group(LABELED, gt_file), metadata(LABELED)
        source_meta.update(ground_truth_version="legacy", ground_truth_sha256=compute_file_sha256(gt_file))
    else:
        group, source_meta = reference()
    source_meta["evaluation_mode"] = "legacy" if legacy else "batch"
    baseline, = [v for v in group if "baseline_roi_path" in v]
    print(source_meta["academic_disclosure"])
    for path in (log_file, report_file, json_output):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(log_file, "w", encoding="utf-8") as log_f:
        class _CombinedLogger:
            def __init__(self, f_h, c_h):
                self.f_h = f_h
                self.c_h = c_h
            def write(self, msg):
                if self.f_h:
                    self.f_h.write(msg)
                if self.c_h:
                    self.c_h.write(msg)
            def flush(self):
                if self.f_h: self.f_h.flush()
                if self.c_h: self.c_h.flush()

        logger = _CombinedLogger(log_f, custom_logger)
        logger.write(f"===============================================================================\n")
        logger.write(f"NHAT KY THUC NGHIEM DANH GIA TOAN DIEN HE THONG (EVALUATION RUN LOG)\n")
        logger.write(f"Thoi gian thuc hien: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        logger.write(f"He dieu hanh: {platform.platform()} | Python: {platform.python_version()}\n")
        logger.write(f"Phan cung CPU: {platform.processor()}\n")
        logger.write(f"Ground Truth: {gt_file}\n")
        logger.write(source_meta["academic_disclosure"] + "\n")
        logger.write(f"===============================================================================\n\n")

        # 1. Chay danh gia Version B (Chinh thuc - ROI day du 8 dinh da dong bang)
        videos_to_eval_b = [(v["video_id"], v["video_path"], v["roi_path"]) for v in group]

        # Include the separate ROI A pass and both repeat trials in web progress.
        passes = len(group) * 3 + 1
        completed = 0

        def process(key, path, roi, phase):
            nonlocal completed

            def update(idx, total, fps):
                fraction = min(1, idx / total) if total else 0
                if progress_callback:
                    progress_callback(int(99 * (completed + fraction) / passes),
                                      f"{phase} · {key}", idx, total, fps)

            folder = os.path.join(crop_dir, "baseline") if phase == "ROI A" else crop_dir
            result = evaluate_single_video(path, roi, model_path=model, cfg=cfg, crop_dir=folder,
                                           log_file_handle=logger, progress_callback=update)
            if not result:
                raise RuntimeError(f"{phase} không xử lý được {path}")
            completed += 1
            return result

        results_dict_b = {key: process(key, path, roi, "Lượt 1/3")
                          for key, path, roi in videos_to_eval_b}

        logger.write(f"\n[VERSION A] ROI doi chung {baseline['baseline_roi_path']}\n")
        res_v1_a = process(baseline["video_id"], baseline["video_path"], baseline["baseline_roi_path"], "ROI A")
        results_dict_a = {**results_dict_b, baseline["video_id"]: res_v1_a}

        # ----------------------------------------------------------------------
        # 3. DOI CHIEU GROUND TRUTH & TINH TOAN DONG METRICS (A & B)
        # ----------------------------------------------------------------------
        metrics_b = compute_metrics_from_ground_truth(results_dict_b, gt_file)
        metrics_a = compute_metrics_from_ground_truth(results_dict_a, gt_file)

        v1_obj3_a = next((x for x in metrics_a["item_evaluations"] if x["object_id"] == "V1_OBJ_3"), None)
        v1_obj3_b = next((x for x in metrics_b["item_evaluations"] if x["object_id"] == "V1_OBJ_3"), None)
        standee_3_v1_ov_a = v1_obj3_a.get("avg_overlap", 0.0) if v1_obj3_a else 0.0
        standee_3_v1_ov_b = v1_obj3_b.get("avg_overlap", 0.0) if v1_obj3_b else 0.0
        standee_3_v1_status_a = v1_obj3_a.get("system_status", "N/A") if v1_obj3_a else "N/A"
        standee_3_v1_status_b = v1_obj3_b.get("system_status", "N/A") if v1_obj3_b else "N/A"

        total_frames = sum(r["total_frames"] for r in results_dict_b.values())
        duration = sum(r["duration_sec"] for r in results_dict_b.values())

        all_hz = [r["inference_hz"] for r in results_dict_b.values()]
        all_fps = [r["avg_fps"] for r in results_dict_b.values()]
        all_steady_fps = [r["latency_stats"]["steady_state_fps"] for r in results_dict_b.values()]
        all_tracker_lat = [r["latency_stats"]["tracker_mean_ms"] for r in results_dict_b.values()]
        all_infer_lat = [r["latency_stats"]["inferred_frame_mean_ms"] for r in results_dict_b.values()]

        # ----------------------------------------------------------------------
        # 3.1. CHAY LAP 3 LAN DOC LAP DE DANH GIA DO ON DINH (STABILITY ANALYSIS)
        # ----------------------------------------------------------------------
        trial_runs = [
            {"trial": 1, "results": results_dict_b, "metrics": metrics_b}
        ]
        logger.write(f"\n===============================================================================\n")
        logger.write("DO LUONG DO ON DINH QUA 3 LUOT CUNG DAU VAO\n")
        logger.write(f"===============================================================================\n")
        for t_idx in [2, 3]:
            logger.write(f"\n[STABILITY TRIAL {t_idx}/3] Chay lai cung bo clip mo phong co nhan.\n")
            t_res = {key: process(key, path, roi, f"Lượt {t_idx}/3")
                     for key, path, roi in videos_to_eval_b}
            t_metrics = compute_metrics_from_ground_truth(t_res, gt_file)
            trial_runs.append({"trial": t_idx, "results": t_res, "metrics": t_metrics})

        stability_summary = []
        for gt_it in metrics_b["item_evaluations"]:
            if gt_it["row_type"] != "ground_truth":
                continue
            oid = gt_it["object_id"]
            vid_id = gt_it["video_id"]
            obj_desc = gt_it["description"]
            gt_label = gt_it["gt_label"]

            t_tids = []
            t_statuses = []
            t_evals = []
            for tr in trial_runs:
                found = next((x for x in tr["metrics"]["item_evaluations"]
                              if x["row_type"] == "ground_truth" and x["video_id"] == vid_id
                              and x["object_id"] == oid), None)
                if found:
                    t_tids.append(found["matched_track_id"])
                    t_statuses.append(found["system_status"])
                    t_evals.append(found["eval_result"])
                else:
                    t_tids.append(None)
                    t_statuses.append("UNMATCHED")
                    t_evals.append("MISSING")

            is_status_stable = (len(set(t_statuses)) == 1)
            is_eval_stable = (len(set(t_evals)) == 1)

            stability_summary.append({
                "object_id": oid,
                "video_id": vid_id,
                "description": obj_desc,
                "gt_label": gt_label,
                "expected_track_id": gt_it["expected_track_id"],
                "trial_matched_track_ids": t_tids,
                "trial_system_statuses": t_statuses,
                "trial_eval_results": t_evals,
                "is_status_stable": is_status_stable,
                "is_eval_stable": is_eval_stable
            })

        total_stable_status = sum(1 for s in stability_summary if s["is_status_stable"])
        total_objects = len(stability_summary)
        classification_consistency_pct = (total_stable_status / total_objects) * 100.0 if total_objects > 0 else 0.0

        throughput_trials = []
        for tr in trial_runs:
            clips = tr["results"].values()
            totals = session_rates(sum(r["total_frames"] for r in clips),
                                   sum(r["inference_count"] for r in clips),
                                   sum(r["elapsed_sec"] for r in clips))
            t_fps = [r["avg_fps"] for r in tr["results"].values()]
            t_steady = [r["latency_stats"]["steady_state_fps"] for r in tr["results"].values()]
            throughput_trials.append({
                "trial": tr["trial"],
                "fps_min": round(min(t_fps), 1),
                "fps_max": round(max(t_fps), 1),
                **totals,
                "fps_mean": round(totals["processing_fps"], 1),
                "steady_fps_min": round(min(t_steady), 1),
                "steady_fps_max": round(max(t_steady), 1)
            })

        # ----------------------------------------------------------------------
        # 4. XUAT FILE SINGLE SOURCE OF TRUTH: reports/system_eval_results.json
        # ----------------------------------------------------------------------
        if not legacy:
            # Do not publish scores if a reference file changed during the run.
            reference()
        tracked_hashes = {
            gt_file: compute_file_sha256(gt_file),
            CATALOG: source_meta["catalog_sha256"],
            **{v["video_path"]: v["sha256"] for v in group},
        }
        for path in {v["roi_path"] for v in group} | {baseline["baseline_roi_path"],
                     "configs/roi_video_test.json", "configs/roi_video_test_version_c.json"}:
            tracked_hashes[path] = compute_file_sha256(path)

        run = next(iter(results_dict_b.values()))["configuration"]
        detector_label = model_label(cfg, run["model"])

        for path in ("configs/settings.yaml", run["tracker_config"], run["model"]):
            tracked_hashes[path] = compute_file_sha256(path)

        eval_json_data = {
            "metadata": {
                **source_meta,
                "detector_label": detector_label,
                "scoring_protocol": SCORING_PROTOCOL,
                "median_iou_threshold": MEDIAN_IOU_THRESHOLD,
                "observation_protocol": OBSERVATION_PROTOCOL,
                "scoring_unit": "Mỗi nhãn và mỗi track CONFIRMED chưa ghép được tính một lần.",
                "match_score_scale": "IoU trung vị từ 0 đến 1. match_confidence là khóa tương thích.",
                "tn_definition": "Nhãn NORMAL không có cảnh báo ghép được, kể cả UNKNOWN.",
                "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "generator_script": "src/evaluation/evaluate_videos.py",
                "ground_truth_file": gt_file,
                "hardware_platform": platform.platform(),
                "processor": platform.processor(),
                "python_version": platform.python_version()
            },
            "integrity_hashes": tracked_hashes,
            "legal_basis": {
                "decree": "Nghị định 168/2024/NĐ-CP",
                "article": "Điều 12",
                "effective_date": "2025-01-01",
                "scope": "Quy định xử phạt hành vi đặt, treo biển hiệu, biển quảng cáo trên lòng đường, hè phố trái quy định",
                "fines_vnd": "2-3 triệu đồng (cá nhân), 4-6 triệu đồng (tổ chức)",
                "system_classification": "Hệ thống Hỗ trợ Ra Quyết định (Decision Support System - Human-in-the-Loop)"
            },
            "configuration": run,
            "metrics_version_b_official": {
                "description": "Phiên bản B với ROI 8 đỉnh trên clip mô phỏng thứ nhất",
                **export_metrics(metrics_b),
                "false_alarms_in_sample": metrics_b["false_positives"],
                "standee_3_v1_avg_overlap": standee_3_v1_ov_b,
                "standee_3_v1_status": standee_3_v1_status_b,
                "pipeline_throughput_fps_min": round(min(all_fps), 1),
                "pipeline_throughput_fps_max": round(max(all_fps), 1),
                "pipeline_steady_state_fps_min": round(min(all_steady_fps), 1),
                "pipeline_steady_state_fps_max": round(max(all_steady_fps), 1),
                "inference_hz_min": round(min(all_hz), 2),
                "inference_hz_max": round(max(all_hz), 2),
                "sync_playback": False,
                "measured_tracker_mean_ms": round(float(np.mean(all_tracker_lat)), 2),
                "measured_inferred_frame_mean_ms": round(float(np.mean(all_infer_lat)), 2),
            },
            "metrics_version_a_baseline": {
                "description": "Phiên bản A với ROI 7 đỉnh trên clip mô phỏng thứ nhất",
                **export_metrics(metrics_a),
                "standee_3_v1_avg_overlap": standee_3_v1_ov_a,
                "standee_3_v1_status": standee_3_v1_status_a
            },
            "stability_analysis": {
                "num_trials": 3,
                "total_ground_truth_objects": total_objects,
                "unmatched_alerts_across_trials": [tr["metrics"]["unmatched_confirmed_count"] for tr in trial_runs],
                "stable_status_count": total_stable_status,
                "classification_consistency_rate_pct": classification_consistency_pct,
                "metric_consistency": {
                    "tp_across_trials": [tr["metrics"]["true_positives"] for tr in trial_runs],
                    "fp_across_trials": [tr["metrics"]["false_positives"] for tr in trial_runs],
                    "fn_across_trials": [tr["metrics"]["false_negatives"] for tr in trial_runs],
                    "tn_across_trials": [tr["metrics"]["true_negatives"] for tr in trial_runs],
                    **{key + "_across_trials": [
                        round(tr["metrics"][key] * 100, 2) if tr["metrics"][key] is not None else None
                        for tr in trial_runs
                    ] for key in ("recall", "precision")}
                },
                "throughput_across_trials": throughput_trials,
                "object_stability_details": stability_summary,
                "technical_explanation": (
                    "Ba lượt xử lý cùng các clip mô phỏng chỉ đo độ lặp lại. "
                    "Mã theo dõi có thể thay đổi. Đối sánh sử dụng vị trí và thời gian trong clip."
                )
            },
            "videos": []
        }

        by_id = {v["video_id"]: v for v in group}
        for vid_key, r in results_dict_b.items():
            measured = export_metrics(compute_metrics_from_ground_truth({vid_key: r}, gt_file))
            measured.pop("item_evaluations")
            v_data = {
                "video_id": vid_key,
                "catalog_purpose": by_id[vid_key]["purpose"],
                "metrics": measured,
                "source_type": by_id[vid_key]["source_type"],
                "purpose": LABELED,
                "video_sha256": by_id[vid_key]["sha256"],
                "video_path": r["video_path"],
                "basename": r["video_basename"],
                "roi_config_path": r.get("roi_config_path"),
                "roi_points": r.get("roi_points"),
                "roi_sha256": r.get("roi_sha256"),
                "total_frames": r["total_frames"],
                "duration_sec": r["duration_sec"],
                "video_timing": r["video_timing"],
                **{key: r[key] for key in ("frames_processed", "elapsed_sec", "processing_fps",
                                           "inference_count", "inference_hz", "sync_playback")},
                "fps_throughput": round(r["avg_fps"], 1),
                "latency_stats": r["latency_stats"],
                "inference_times": r["inference_times"],
                "tracks_count": len(r["tracks"]),
                "observed_boxes": r["observed_boxes"],
                "coasted_boxes": r["coasted_boxes"],
                "confirmed_count": r["confirmed_count"],
                "suspected_count": r["suspected_count"],
                "normal_count": r["normal_count"],
                "tracks": []
            }
            for tid, t in sorted(r["tracks"].items()):
                v_data["tracks"].append({
                    "track_id": tid,
                    "observed_steps": t["observed_steps"],
                    "detections": t["total_detections"],
                    "coasted_boxes": t["coasted_boxes"],
                    "first_frame": t["first_frame"],
                    "last_frame": t["last_frame"],
                    "avg_conf": round(float(np.mean(t["conf_list"])), 3) if t["conf_list"] else 0,
                    "avg_overlap": round(float(np.mean(t["overlap_list"])), 1) if t["overlap_list"] else 0,
                    "status": t["final_status"],
                    "best_crop_path": t["best_crop_path"]
                })
            eval_json_data["videos"].append(v_data)

        _export_tables(out_dir, eval_json_data)
        with open(json_output, "w", encoding="utf-8") as jf:
            json.dump(eval_json_data, jf, ensure_ascii=False, indent=2)
        print(f"[EXPORT] Da xuat du lieu danh gia chuan: {json_output}")

        # ----------------------------------------------------------------------
        # 5. Báo cáo trên video mô phỏng có nhãn
        # ----------------------------------------------------------------------
        with open(report_file, "w", encoding="utf-8") as mf:
            mf.write("# ĐÁNH GIÁ HỆ THỐNG TRÊN VIDEO MÔ PHỎNG GÓC NHÌN CCTV CÓ NHÃN\n\n")
            mf.write(f"> {source_meta['academic_disclosure']}\n\n")
            mf.write(f"> **Thời gian chạy kiểm thử:** {time.strftime('%Y-%m-%d %H:%M:%S')}  \n")
            mf.write(f"> **Người thực hiện:** Nguyễn Đức Tài Năng (ĐATN 20224083)  \n")
            mf.write(f"> **Cơ chế đo đạc:** Chạy tự động từ `src/evaluation/evaluate_videos.py`, "
                     f"đối chiếu với `{gt_file}` và trích xuất `{json_output}`.\n\n")
            mf.write("---\n\n")

            mf.write("## 1. Cấu Hình Phần Cứng & Môi Trường Suy Luận\n\n")
            mf.write(f"| Thông số | Giá trị thực nghiệm | Ghi chú kỹ thuật |\n")
            mf.write(f"| :--- | :--- | :--- |\n")
            mf.write(f"| **Hệ thống thử nghiệm** | CPU {platform.processor()} ({platform.platform()}) | Tối ưu hóa suy luận trên CPU phổ thông |\n")
            mf.write(f"| **Engine suy luận AI** | {detector_label} · {run['runtime']} ({run['device']}) | `{run['model']}`, imgsz={run['imgsz']}, frame_skip={run['frame_skip']} |\n")
            mf.write(f"| **Bám vết** | ByteTrack (`{run['tracker_config']}`) | conf={run['conf_threshold']}, kích hoạt={run['activation_conf']}, duy trì={run['retention_conf']} |\n")
            mf.write(f"| **Quy tắc không gian** | Overlap ≥ {run['overlap_threshold']:.1%} | Kiểm tra tiếp đất={run['ground_contact_rule']} |\n")
            mf.write(f"| **Bộ lọc thời gian** | confirm_seconds={run['confirm_seconds']}s, min_avg_confidence={run['min_avg_confidence']} | Đứng yên={run['require_stationary']}, cửa sổ={run['stationary_window_seconds']}s, độ dời={run['max_displacement_pixels']}px |\n")
            mf.write(f"| **Mật độ quan sát** | Tối thiểu {run['min_observation_ratio']:.0%} lượt suy luận gần nhất | Mất dấu quá {run['max_observation_gap_seconds']:g}s thì bắt đầu lại. Ngưỡng {run['confirm_frames']} mẫu chỉ áp dụng nếu confirm_seconds=0. |\n")
            mf.write(f"| **Mẫu đánh giá** | {len(group)} clip mô phỏng có nhãn, {total_frames} khung, {duration:.1f} giây | Bộ nhãn {source_meta['ground_truth_version']} |\n\n")
            mf.write("---\n\n")

            mf.write("## 2. Kết quả từng clip mô phỏng có nhãn\n\n")
            mf.write(f"Quy tắc `{OBSERVATION_PROTOCOL}` chỉ dùng hộp quan sát có ID dương để "
                     "tính trung bình, chọn ảnh và ghép nhãn. Hộp tạm khi mất dấu được đếm riêng. "
                     "Một khung hình có thể chứa nhiều hộp.\n\n")
            mf.write("| Video | Nhãn | TP | FP | FN | TN | Precision | Recall | F1 |\n"
                     "|---|---:|---:|---:|---:|---:|---:|---:|---:|\n")
            for video in eval_json_data["videos"]:
                per = video["metrics"]
                mf.write(f"| {video['video_id']} | {per['total_ground_truth_objects']} | "
                         f"{per['true_positives']} | {per['false_positives']} | {per['false_negatives']} | "
                         f"{per['true_negatives']} | {_pct(per['precision'])} | {_pct(per['recall'])} | "
                         f"{_pct(per['f1_score'])} |\n")
            mf.write("\n")
            for vid_key, r in results_dict_b.items():
                mf.write(f"### Video: `{r['video_path']}`\n")
                mf.write(f"* Có {r['observed_boxes']} lượt quan sát và {r['coasted_boxes']} lượt hộp tạm.\n")
                mf.write(f"* **Độ dài:** {r['total_frames']} frames ({r['duration_sec']:.1f} giây) &bull; Nguồn {'~' if r['video_timing']['fps_estimated'] else ''}{r['video_timing']['source_fps']:g} FPS, xử lý không khóa nhịp **{r['avg_fps']:.1f} FPS**, AI {r['inference_hz']:.2f} Hz ({r['inference_count']} lượt / {r['elapsed_sec']:.3f} s)\n")
                mf.write(f"* **Phân tích độ trễ:** AI+Tracker Mean = {r['latency_stats']['tracker_mean_ms']:.2f} ms (p50: {r['latency_stats']['tracker_p50_ms']:.2f} ms, p95: {r['latency_stats']['tracker_p95_ms']:.2f} ms); "
                         f"Verifier Mean = {r['latency_stats']['verifier_mean_ms']:.2f} ms; "
                         f"Tổng khung hình infer = {r['latency_stats']['inferred_frame_mean_ms']:.2f} ms (Frame khởi động: {r['latency_stats']['warmup_frame_ms']} ms)\n")
                mf.write(f"* Track theo trạng thái cao nhất — {r['confirmed_count']} CONFIRMED, "
                         f"{r['suspected_count']} SUSPECTED, {r['normal_count']} trạng thái khác.\n\n")

                mf.write("| Track ID | Quan sát | Hộp tạm | Độ tin cậy TB | % Lấn chiếm TB | Kết luận Hệ thống | File ảnh Crop |\n")
                mf.write("| :---: | :---: | :---: | :---: | :---: | :---: | :--- |\n")
                for tid, t in sorted(r["tracks"].items()):
                    avg_c = np.mean(t["conf_list"]) if t["conf_list"] else 0
                    avg_ov = np.mean(t["overlap_list"]) if t["overlap_list"] else 0
                    st = t["final_status"]
                    crop_name = os.path.basename(t["best_crop_path"]) if t["best_crop_path"] else "N/A"
                    mf.write(f"| **#{tid}** | {t['total_detections']} | {t['coasted_boxes']} | "
                             f"{avg_c*100:.1f}% | {avg_ov:.1f}% | `{st}` | `{crop_name}` |\n")
                mf.write("\n---\n\n")

            mf.write("## 3. Đối chiếu nhãn với track ở phiên bản B\n\n")
            mf.write(f"Quy tắc `{SCORING_PROTOCOL}` tính IoU cho từng hộp thực sự quan sát được "
                     "trong khoảng nhãn, kể cả hai đầu. Chỉ ghép khi IoU trung vị ≥ 0,50. "
                     "Ghép một-một sao cho số cặp hợp lệ lớn nhất, sau đó tối đa tổng IoU trung vị. "
                     "Dấu — ở cột track nghĩa là không ghép được.\n\n")
            mf.write("| Clip | Mã dòng | Mô tả | Nhãn | Track | IoU trung vị | Trạng thái | Kết quả | Giải thích |\n")
            mf.write("|---|---|---|---|---:|---:|---|---|---|\n")
            for item in metrics_b["item_evaluations"]:
                tid = item["matched_track_id"]
                iou = round(item["spatial_iou"], 3) if item["match_score"] is not None else "—"
                mf.write(f"| {item['video_id']} | `{item['object_id']}` | {item['description']} | {item['gt_label']} | "
                         f"{tid if tid is not None else '—'} | {iou} | "
                         f"{item['system_status']} | **{item['eval_result']}** | {item['scoring_note']} |\n")
            mf.write("\n")

            mf.write("### Đối chiếu hai ROI trên clip thứ nhất\n\n")
            map_a = {it["object_id"]: it for it in metrics_a["item_evaluations"]
                     if it["video_id"] == baseline["video_id"] and it["row_type"] == "ground_truth"}
            for it in metrics_b["item_evaluations"]:
                if it["video_id"] != baseline["video_id"] or it["row_type"] != "ground_truth":
                    continue
                before = map_a[it["object_id"]]
                if before["eval_result"] != it["eval_result"]:
                    mf.write(f"* `{it['object_id']}` chuyển từ {before['eval_result']} "
                             f"({before['system_status']}) sang {it['eval_result']} ({it['system_status']}).\n")
            mf.write("\nHai ROI dùng cùng nhãn. Đây là so sánh trong mẫu, chưa có tập kiểm tra độc lập.\n\n")
            _write_scoring_table(mf, metrics_a, metrics_b)

            mf.write("---\n\n")

            mf.write("## 4.1. Độ lặp lại trên cùng bộ nhãn\n\n")
            mf.write("Ba lượt chạy sử dụng lại cùng bộ clip mô phỏng. Tỷ lệ nhất quán đo khả năng lặp lại trên mẫu này, không tăng số mẫu độc lập. Mã ByteTrack có thể thay đổi nên dùng đối sánh theo vị trí và thời gian.\n\n")
            mf.write("### Đối chiếu qua ba lượt chạy\n\n")
            mf.write("| Video | Đối tượng Ground Truth | Label GT | Trial 1 (ID / Status) | Trial 2 (ID / Status) | Trial 3 (ID / Status) | Kết luận Độ Ổn Định |\n")
            mf.write("| :--- | :--- | :---: | :---: | :---: | :---: | :---: |\n")
            for stab in stability_summary:
                values = [f"{tid if tid is not None else '—'} (`{status}`)"
                          for tid, status in zip(stab["trial_matched_track_ids"], stab["trial_system_statuses"])]
                label = "Ổn định" if stab["is_status_stable"] else "Biến thiên"
                mf.write(f"| {stab['video_id']} | {stab['object_id']} | {stab['gt_label']} | "
                         + " | ".join(values) + f" | {label} |\n")
            mf.write(f"\nTrạng thái lặp lại trên {total_stable_status}/{total_objects} nhãn "
                     f"({classification_consistency_pct:.1f}%). UNKNOWN cũng có thể lặp lại. "
                     "Các cảnh báo ngoài nhãn được đếm riêng ở từng lượt.\n\n")
            for trial in trial_runs:
                m = trial["metrics"]
                mf.write(f"* Lượt {trial['trial']} — {m['true_positives']} TP, {m['false_positives']} FP, "
                         f"{m['false_negatives']} FN, {m['true_negatives']} TN. "
                         f"Có {m['unmatched_confirmed_count']} FP ngoài cặp ghép.\n")
            mf.write(f"* **Độ ổn định thông lượng xử lý:** " + ", ".join([f"Trial {tt['trial']}: {tt['fps_min']}–{tt['fps_max']} FPS (Ổn định {tt['steady_fps_min']}–{tt['steady_fps_max']} FPS)" for tt in throughput_trials]) + ".\n\n")
            mf.write("---\n\n")

            mf.write("## 5. Ảnh cắt từ clip mô phỏng có nhãn\n\n")
            mf.write(f"Ảnh cắt tiêu biểu của lần chạy này nằm trong `{crop_dir}`.\n")
            for vid_key, r in results_dict_b.items():
                v_bname = r["video_basename"]
                crop_files = [
                    f"`{os.path.basename(t['best_crop_path'])}`"
                    for _, t in sorted(r["tracks"].items())
                    if t.get("best_crop_path")
                ]
                crops_joined = ", ".join(crop_files) if crop_files else "Không có"
                mf.write(f"* `{os.path.join(crop_dir, v_bname)}`: {crops_joined}\n")
            mf.write("\n")

            mf.write("---\n\n")
            mf.write("## 6. Quản Lý Phiên Bản ROI & Mã Băm Toàn Vẹn Dữ Liệu (SHA-256)\n\n")
            mf.write("Mã băm dùng đối chiếu phiên bản đầu vào của lần chạy này.\n\n")
            for path, digest in sorted(tracked_hashes.items()):
                if path != CATALOG and path not in {v["video_path"] for v in group}:
                    mf.write(f"* `{path}` — `{digest}`\n")
            mf.write(f"\nDanh mục `{CATALOG}` có SHA-256 `{tracked_hashes[CATALOG]}`. Các mã băm nhận diện nội dung tệp, không chứng minh nguồn quay.\n")
            for video in group:
                mf.write(f"* `{video['video_path']}` — `{video['sha256']}`\n")

        print(f"[EXPORT] Da xuat bao cao Markdown: {report_file}")
        print(f"[EXPORT] Da ghi nhat ky thuc thi chi tiet: {log_file}")
        if progress_callback:
            progress_callback(100, "Hoan tat", 0, 0, 0)
        return eval_json_data


def run_single_video_eval_named(video_filename: str, progress_callback=None, custom_logger=None, cfg=None,
                                *, legacy=False, crop_dir=None):
    """Đánh giá 1 video cụ thể theo tên file và trả về kết quả chi tiết kèm đối chiếu Ground Truth."""
    video_dir = "data/videos"
    video_filename = os.path.basename(video_filename)

    video_path = os.path.join(video_dir, video_filename)
    if not os.path.exists(video_path):
        return {"error": f"Không tìm thấy video: {video_filename}"}

    source = identify_video(video_path)
    gt_file = GROUND_TRUTH if legacy else GROUND_TRUTH_FILE
    labeled = source and (not legacy or source["purpose"] == LABELED)
    if labeled:
        if legacy:
            validate_labels(load_catalog(), gt_file)
            source_meta = metadata(LABELED)
            source_meta.update(ground_truth_version="legacy", ground_truth_file=gt_file,
                               academic_disclosure="Clip mô phỏng đối chứng với bộ nhãn cũ.")
        else:
            _, source_meta = reference(source["video_id"])
        source_meta.update(video_id=source["video_id"], video_sha256=source["sha256"])
    elif source:
        source_meta = metadata(source["purpose"])
        source_meta.update(video_id=source["video_id"], video_sha256=source["sha256"])
    else:
        source_meta = {"source_type": "UNVERIFIED", "purpose": "unclassified", "ground_truth_used": False,
                       "academic_disclosure": "Tệp chưa khớp danh mục. Không đối chiếu nhãn."}
    base_name = os.path.splitext(os.path.basename(video_path))[0]
    clean_name = base_name.replace(" ", "_").replace(",", "").replace("-", "_")

    try:
        # Giữ bản đối chứng khi chấm nhãn, không lấy bản vừa chỉnh trong Studio.
        pinned = source["roi_path"] if labeled else None
        roi_path = resolve_roi(video_path, pinned).config_path
    except (ROIError, OSError) as exc:
        return {"error": f"Không thể đánh giá {video_filename}. {exc}"}

    res = evaluate_single_video(
        video_path=video_path,
        roi_config_path=roi_path,
        log_file_handle=custom_logger, crop_dir=crop_dir,
        progress_callback=progress_callback, cfg=cfg
    )
    if not res:
        return {"error": "Lỗi trong quá trình chạy đánh giá video."}

    gt_eval = None
    if labeled:
        vid_key = source["video_id"]
        source_meta["scoring_protocol"] = SCORING_PROTOCOL
        source_meta["median_iou_threshold"] = MEDIAN_IOU_THRESHOLD
        gt_metrics = compute_metrics_from_ground_truth({vid_key: res}, gt_file)
        vid_items = [it for it in gt_metrics["item_evaluations"] if it["video_id"] == vid_key]
        gt_eval = {"items": vid_items, **{k: gt_metrics[k] for k in ("precision", "recall", "f1_score", "total_ground_truth_objects")},
                   "evaluation_row_count": gt_metrics["evaluation_row_count"], **{
            key.lower(): sum(it["eval_result"] == key for it in vid_items)
            for key in ("TP", "FP", "FN", "TN")
        }}

    return {
        "metadata": source_meta,
        "video": video_filename,
        "clean_id": clean_name,
        "results": res,
        "gt_eval": gt_eval
    }


if __name__ == "__main__":
    raise SystemExit(run_cli(partial(run_full_evaluation, legacy=legacy_cli), destination))
