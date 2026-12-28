"""Đo đường xử lý video cục bộ của Pi 4 theo số khung hoặc thời gian thực."""
import argparse
from collections import Counter
from contextlib import ExitStack
from datetime import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import sys
import tempfile
import time

import cv2
import numpy as np
import psutil

ROOT = Path(__file__).resolve().parents[2]
for directory in (ROOT, ROOT / "src"):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

from database.db import ViolationDatabase
from deploy.pi4.pi_runtime import (
    ResourceLog, cpu_model, cpu_providers, is_raspberry_pi_host, read_board_model, verify_records,
)
from evidence.recorder import EvidenceRecorder
from roi.roi_manager import ROIManager
from tracking.verifier import TrackState
from utils.visualizer import visible_detections
from utils.config_loader import (
    build_checker_from_settings, build_evidence_from_settings, build_tracker_from_settings,
    build_verifier_from_settings, load_settings, model_runtime, pipeline_metadata, recheck_options,
)


def profile_specs(cfg):
    size = cfg["detector"]["imgsz"]
    high = cfg["enhancements"]["zero_retraining"]["confirm_imgsz"]
    perf = cfg["performance"]
    return [
        ("Standard Edge", size, perf["frame_skip"]),
        ("Pi 4", size, perf["pi4_frame_skip"]),
        ("Pi 4 HighRes", high, perf["pi4_frame_skip"]),
    ]


def rate_metrics(frames, calls, elapsed, fps, skip, latencies, paced):
    """Tính trên toàn lượt, kể cả khởi động. Độ trễ ổn định bỏ lần AI đầu."""
    target = fps / (skip + 1)
    hz = calls / elapsed
    throughput = frames / elapsed
    budget = 1000 / target
    steady = latencies[1:]
    p50, p95 = np.percentile(steady, [50, 95]).tolist() if steady else (None, None)
    # Dung sai 1% cho lịch phát file có sleep. Các lượt quá ngắn không kết luận.
    ratio = 0.99 if paced else 1.0
    enough = len(steady) >= 10 and frames >= fps
    meets = hz >= target * ratio and throughput >= fps * ratio and p95 <= budget if enough else None
    return {
        "frames_processed": frames, "inference_count": calls, "inferred_frames_measured": len(steady),
        "elapsed_sec": round(elapsed, 4), "source_fps": fps, "target_infer_hz": round(target, 4),
        "actual_infer_hz": round(hz, 4), "effective_throughput_fps": round(throughput, 4),
        "budget_ms_per_infer": round(budget, 3), "first_infer_ms": round(latencies[0], 3),
        "infer_latency_mean_ms": round(float(np.mean(steady)), 3) if steady else None,
        "infer_latency_p50_ms": round(p50, 3) if steady else None,
        "infer_latency_p95_ms": round(p95, 3) if steady else None,
        "meets_file_rate": meets,
    }


def benchmark_profile(video_path, roi_path, model_path, cfg, name, imgsz, frame_skip,
                      max_frames=240, *, duration=None, pi4=False, trace=None):
    """Optional trace stays in memory until after the timed video loop."""
    if not Path(video_path).is_file():
        raise ValueError("Benchmark chỉ hỗ trợ tệp video cục bộ")
    if not cfg["evidence"]["save_full"] or not cfg["evidence"]["save_crop"]:
        raise ValueError("Phép đo này cần bật đủ ba lớp ảnh")
    with ExitStack() as scope:
        cap = cv2.VideoCapture(str(video_path))
        scope.callback(cap.release)
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not cap.isOpened() or not math.isfinite(fps) or fps <= 0:
            raise ValueError(f"Không mở được video hoặc thiếu FPS: {video_path}")
        count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if count <= 0:
            raise ValueError("Không có số khung nguồn hợp lệ")
        roi = ROIManager(str(roi_path))
        width, height = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if not roi.validate_resolution(width, height) or not roi.polygons:
            raise ValueError(f"ROI không hợp lệ: {roi_path}")
        target = fps / (frame_skip + 1)
        tracker = build_tracker_from_settings(cfg, model_path=model_path, imgsz=imgsz,
                                              roi_polygons=roi.polygons, effective_fps=target,
                                              allow_roi_crop=roi.has_resolution)
        checker = build_checker_from_settings(cfg)
        verifier = build_verifier_from_settings(cfg, source_fps=target)
        tmp = Path(scope.enter_context(tempfile.TemporaryDirectory(prefix="datn_pi4_")))
        database = ViolationDatabase(str(tmp / "benchmark.db"))
        saver = build_evidence_from_settings(cfg, base_dir=str(tmp / "evidence"))
        recorder = EvidenceRecorder(database, saver, roi.camera_id)
        frames = calls = loops = 0
        sizes = Counter()
        latencies = []
        providers = []
        resources = ResourceLog(pi4)
        start = time.perf_counter()
        # Theo thời lượng: giữ nhịp file, lặp lại cùng cảnh, không đặt lại thời gian quan sát.
        limit = min(max_frames or count, count) if duration is None else None
        while True:
            elapsed = time.perf_counter() - start
            if duration is None:
                if frames >= limit:
                    break
            elif elapsed >= duration:
                break
            if frames and frames % count == 0:
                if not cap.set(cv2.CAP_PROP_POS_FRAMES, 0):
                    raise RuntimeError("Không thể quay về đầu video")
                loops += 1
            ok, frame = cap.read()
            if not ok or frame is None:
                raise RuntimeError(f"Giải mã dừng sớm ở khung {frames}, không xuất kết quả thiếu")
            infer = frames % (frame_skip + 1) == 0
            frames += 1
            if infer:
                if trace is not None:
                    old_roi, old_saved = tracker.roi_recheck_calls, recorder.saved_count
                    attempts = []
                before = time.perf_counter()
                tracked = tracker.track(frame)
                if trace is not None:
                    track_end = time.perf_counter()
                if not calls:
                    providers = cpu_providers(tracker)
                sizes[tracker.last_infer_imgsz] += 1
                overlay = frame.copy()
                roi.draw_overlay(overlay, alpha=0.25)
                current_ts = frames / fps
                items = verifier.process_frame(tracked, checker, roi.polygons,
                                               current_timestamp=current_ts, defer_alerts=True,
                                               **recheck_options(tracker, frame))
                visible = visible_detections(items)
                if trace is not None:
                    verify_end = time.perf_counter()
                # Như Monitor, cập nhật ảnh tham chiếu từ khung sạch ở mọi lượt AI.
                recorder.observe(visible, frame, current_ts)
                for item in visible:
                    if item["temporal_status"] == TrackState.CONFIRMED and item["is_new_alert"]:
                        delivered = recorder.record(item, frame, overlay)
                        verifier.finish_alert(item["track_id"], delivered)
                        if trace is not None:
                            attempts.append(item)
                done = time.perf_counter()
                latencies.append((done - before) * 1000)
                if trace is not None:
                    trace.append(dict(
                        frame=frames, px=int(tracker.last_infer_imgsz),
                        start_lag_ms=(before - start - (frames - 1) / fps) * 1000 if duration else None,
                        latency_ms=latencies[-1], tracking_ms=(track_end - before) * 1000,
                        overlay_verify_ms=(verify_end - track_end) * 1000,
                        record_stage_ms=(done - verify_end) * 1000,
                        visible_count=len(visible), coasted_count=len(items) - len(visible),
                        roi_calls=tracker.roi_recheck_calls - old_roi, saved=recorder.saved_count - old_saved,
                        alerts=[dict(track_id=int(item["track_id"]), box=list(map(float, item["box"])))
                                for item in attempts],
                    ))
                calls += 1
            resources.take(time.perf_counter() - start, frames, calls)
            if duration is not None:
                delay = min(frames / fps, duration) - (time.perf_counter() - start)
                if delay > 0:
                    time.sleep(delay)
        elapsed = time.perf_counter() - start
        resources.take(elapsed, frames, calls, final=True)
        if not frames or not calls:
            raise RuntimeError("Không đủ dữ liệu để đo")
        integrity = verify_records(database, recorder.saved_count)
        return {
            "profile_name": name, "configuration": pipeline_metadata(tracker, checker, verifier, frame_skip),
            "providers": providers, "imgsz": imgsz, "sizes_used": dict(sizes), "frame_skip": frame_skip,
            "mode": "paced" if duration is not None else "throughput", "duration_requested_sec": duration,
            "source_frames": count, "rewinds": loops,
            **rate_metrics(frames, calls, elapsed, fps, frame_skip, latencies, duration is not None),
            **resources.summary(), **integrity, "confirmed_alerts_saved": recorder.saved_count,
            "duplicate_alerts": recorder.duplicate_count, "save_failures": recorder.failed_count,
        }


def export_markdown(report, md_path):
    host = report["host"]
    lines = [
        f"# Đo xử lý video trên CPU · {report['label']}", "",
        f"{report['timestamp']} · {host['board_model']} · {host['machine']} · Python {host['python_version']}",
        f"\nTệp `{report['video_path']}` · `{report['model_path']}` · {report['runtime']}",
        "",
    ]
    if not host["is_raspberry_pi"]:
        lines += ["**Chạy thử trên máy phát triển. Chưa có số đo Raspberry Pi 4 từ lượt này.**", ""]
    lines += [
        "| Cấu hình | Khung / lần AI | Giây | FPS đọc | Hz thật / mục tiêu | p50 / p95 (ms) | Theo kịp tệp |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    def val(x):
        return "N/A" if x is None else x

    for p in report["profiles"]:
        status = {True: "Có", False: "Không", None: "Thiếu mẫu"}[p["meets_file_rate"]]
        lines.append(
            f"| {p['profile_name']} · {p['imgsz']} px · skip {p['frame_skip']} | "
            f"{p['frames_processed']} / {p['inference_count']} | {p['elapsed_sec']} | "
            f"{p['effective_throughput_fps']} | {p['actual_infer_hz']} / {p['target_infer_hz']} | "
            f"{val(p['infer_latency_p50_ms'])} / {val(p['infer_latency_p95_ms'])} | {status} |"
        )
    lines += [
        "", "| Cấu hình | CPU máy TB / đỉnh (%) | RSS đầu / đỉnh / cuối (MiB) | Nhiệt đỉnh (°C) | Cờ đầu / cuối | Mới / trùng / lỗi | Ảnh đọc lại |",
        "|---|---:|---:|---:|---|---:|---:|",
    ]
    for p in report["profiles"]:
        lines.append(
            f"| {p['profile_name']} | {val(p['cpu_percent_mean'])} / {val(p['cpu_percent_peak'])} | "
            f"{p['rss_start_mib']} / {p['rss_peak_mib']} / {p['rss_end_mib']} | {val(p['soc_temp_peak_c'])} | "
            f"{val(p['throttled_before'])} / {val(p['throttled_after'])} | {p['confirmed_alerts_saved']} / "
            f"{p['duplicate_alerts']} / {p['save_failures']} | {p['decoded_images']} |"
        )
    lines += [
        "", "Đo từ khi bắt đầu đọc tệp. FPS và Hz gồm lần suy luận đầu, sau khi dựng mô hình. "
        "p50 và p95 bỏ lần đầu, gồm AI, bám vết, kiểm tra, vẽ ROI và ghi hồ sơ nếu có.",
        "", "Nhịp tệp đạt khi FPS, Hz đạt mục tiêu và p95 trong ngân sách. "
        "Chế độ theo thời lượng cho phép sai lệch 1%. Cần ít nhất 10 mẫu sau khởi động và một giây video.",
        "", "N/A là thiếu số đo. Xem mảng samples trong JSON để kiểm tra cờ giữa lượt. "
        "Bài đo dùng tệp cục bộ và SQLite tạm, không đánh giá độ trễ mạng hay độ chính xác nhận diện.",
    ]
    Path(md_path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def file_hash(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", default="data/videos/videotesst2.mp4")
    parser.add_argument("--roi", default="configs/roi_videotesst2.json")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--max-frames", type=int, default=240, help="Đọc tối đa N khung, 0 là hết tệp")
    mode.add_argument("--duration-seconds", "--duration", type=int, help="Số giây thực cho mỗi cấu hình")
    parser.add_argument("--profile", choices=["standard", "pi4", "highres", "all"])
    parser.add_argument("--out-dir", type=Path)
    args = parser.parse_args(argv)
    if args.max_frames < 0 or (args.duration_seconds is not None and args.duration_seconds <= 0):
        parser.error("Số khung không âm và thời lượng phải dương")
    os.chdir(ROOT)
    cfg = load_settings()
    path = cpu_model(cfg)
    board = read_board_model()
    pi4 = is_raspberry_pi_host(board)
    label = "MEASURED_ON_PI4" if pi4 else "DRY_RUN_NON_PI4_HOST"
    now = datetime.now().astimezone()
    directory = args.out_dir or Path("artifacts/pi4") / label / now.strftime("%Y%m%d_%H%M%S_%f")
    directory.mkdir(parents=True, exist_ok=True)
    result_file = directory / "pi4_hardware_benchmark.json"
    md = directory / "BAO_CAO_DO_PHAN_CUNG_PI4.md"
    if result_file.exists() or md.exists():
        parser.error("Đã có báo cáo, hãy chọn --out-dir khác")
    report = {
        "timestamp": now.isoformat(timespec="seconds"), "label": label,
        "host": {"board_model": board or platform.processor() or platform.machine(),
                 "is_raspberry_pi": pi4, "machine": platform.machine(), "os_platform": platform.platform(),
                 "python_version": platform.python_version(), "cpu_cores": os.cpu_count(),
                 "ram_total_gib": round(psutil.virtual_memory().total / 2**30, 2)},
        "model_path": path, "runtime": model_runtime(path), "device": "cpu",
        "video_path": args.video, "roi_path": args.roi,
        "sha256": {f: file_hash(f) for f in (path, args.video, args.roi, "configs/settings.yaml",
                                             cfg["tracking"]["tracker_config"])},
        "profiles": [],
    }
    selection = args.profile or ("pi4" if args.duration_seconds else "all")
    print(label, selection, flush=True)
    for key, (name, size, skip) in zip(("standard", "pi4", "highres"), profile_specs(cfg)):
        if selection not in (key, "all"):
            continue
        result = benchmark_profile(args.video, args.roi, path, cfg, name, size, skip,
                                   max_frames=args.max_frames, duration=args.duration_seconds, pi4=pi4)
        report["profiles"].append(result)
        print(f"{name} | {result['frames_processed']} frames | {result['actual_infer_hz']} Hz | "
              f"p95 {result['infer_latency_p95_ms']} ms | {result['confirmed_alerts_saved']} hồ sơ", flush=True)
    with result_file.open("x", encoding="utf-8") as target:
        json.dump(report, target, ensure_ascii=False, indent=2, allow_nan=False)
        target.write("\n")
    export_markdown(report, md)
    print(result_file, md, sep="\n")
    return int(any(p["save_failures"] for p in report["profiles"]))


if __name__ == "__main__":
    sys.exit(main())
