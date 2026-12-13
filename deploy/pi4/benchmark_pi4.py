"""
==============================================================================
ĐỒ ÁN TỐT NGHIỆP: PHÁT HIỆN BIỂN HIỆU/BIỂN QUẢNG CÁO LẤN CHIẾM VỈA HÈ QUA CCTV
Script: deploy/pi4/benchmark_pi4.py

Công cụ đo kiểm phần cứng thực tế trên Raspberry Pi 4 (ARM64):
  - Thông lượng hiệu dụng (FPS) và độ trễ AI+Tracker (mean / p50 / p95 ms)
  - Mức tải CPU (%) và bộ nhớ RAM tiến trình (RSS MB)
  - Nhiệt độ SoC (°C qua vcgencmd / thermal_zone0) và cờ điều tiết xung nhịp (get_throttled)
- Ba hồ sơ theo cấu hình chuẩn, mức bỏ khung Pi 4 và độ phân giải xác nhận.

Cách chạy trên Raspberry Pi 4:
    .venv/bin/python deploy/pi4/benchmark_pi4.py

Cách chạy kiểm thử nhanh (dry-run, không ghi đè báo cáo chính thức):
    python deploy/pi4/benchmark_pi4.py --max-frames 60 --out-dir /tmp/pi4_dryrun
==============================================================================
"""

import argparse
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
import cv2
import numpy as np
import psutil

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC_DIR = os.path.join(ROOT_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from roi.roi_manager import ROIManager
from tracking.verifier import TrackState
from utils.config_loader import (
    load_settings, build_evidence_from_settings, pipeline_metadata, model_runtime,
    resolve_model_path,
    build_tracker_from_settings,
    build_checker_from_settings,
    build_verifier_from_settings,
)


def read_board_model() -> str:
    """Đọc tên bo mạch trên Linux/Raspberry Pi hoặc CPU trên máy phát triển."""
    dt_model = "/proc/device-tree/model"
    if os.path.isfile(dt_model):
        try:
            with open(dt_model, "rb") as f:
                raw = f.read().replace(b"\x00", b"").decode("utf-8", errors="ignore").strip()
                if raw:
                    return raw
        except OSError:
            pass
    return platform.processor() or platform.machine() or "Unknown"


def read_soc_temp_c():
    """Đọc nhiệt độ SoC (°C) qua vcgencmd hoặc /sys/class/thermal/thermal_zone0/temp."""
    try:
        proc = subprocess.run(["vcgencmd", "measure_temp"], capture_output=True, text=True, timeout=2)
        if proc.returncode == 0 and "=" in proc.stdout:
            val_str = proc.stdout.strip().split("=")[1].replace("'C", "").replace("C", "").strip()
            return round(float(val_str), 1)
    except Exception:
        pass

    thermal_file = "/sys/class/thermal/thermal_zone0/temp"
    if os.path.isfile(thermal_file):
        try:
            with open(thermal_file, "r", encoding="utf-8") as f:
                milli_c = float(f.read().strip())
                return round(milli_c / 1000.0, 1)
        except Exception:
            pass
    return None


def read_throttled_hex():
    """Đọc cờ throttling/sụt áp trên Raspberry Pi (0x0 = bình thường)."""
    try:
        proc = subprocess.run(["vcgencmd", "get_throttled"], capture_output=True, text=True, timeout=2)
        if proc.returncode == 0 and "=" in proc.stdout:
            return proc.stdout.strip().split("=")[1].strip()
    except Exception:
        pass
    return "N/A"


def is_raspberry_pi_host(board_model: str) -> bool:
    return "raspberry pi" in (board_model or "").lower()


def benchmark_profile(
    video_path: str,
    roi_path: str,
    model_path: str,
    cfg: dict,
    name: str,
    imgsz: int,
    frame_skip: int,
    max_frames: int = 240,
) -> dict:
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Không mở được video kiểm thử: {video_path}")

    fps_src = cap.get(cv2.CAP_PROP_FPS) or 24.0
    total_video_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or max_frames
    target_frames = min(total_video_frames, max_frames) if max_frames > 0 else total_video_frames
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    roi_mgr = ROIManager(roi_path)
    roi_mgr.validate_resolution(w, h)
    eff_fps = fps_src / (frame_skip + 1) if frame_skip > 0 else fps_src

    tracker = build_tracker_from_settings(
        cfg,
        model_path=model_path,
        imgsz=imgsz,
        roi_polygons=roi_mgr.polygons,
        effective_fps=eff_fps,
    )
    checker = build_checker_from_settings(cfg)
    verifier = build_verifier_from_settings(cfg, source_fps=eff_fps)

    proc = psutil.Process(os.getpid())
    psutil.cpu_percent(interval=None)
    temp_start = read_soc_temp_c()

    infer_lat_ms = []
    cpu_samples = []
    ram_samples_mb = []
    temp_samples = [temp_start] if temp_start is not None else []
    confirmed_alerts = 0

    with tempfile.TemporaryDirectory(prefix="pi4_bench_ev_") as tmp_ev_dir:
        saver = build_evidence_from_settings(cfg, base_dir=tmp_ev_dir)
        t0 = time.perf_counter()
        f_idx = 0

        while f_idx < target_frames:
            ret, frame = cap.read()
            if not ret or frame is None:
                break
            f_idx += 1

            if frame_skip > 0 and (f_idx % (frame_skip + 1) != 1):
                continue

            sim_ts = f_idx / fps_src
            ti0 = time.perf_counter()
            tracked = tracker.track(frame, imgsz=imgsz, roi_polygons=roi_mgr.polygons)
            verified = verifier.process_frame(tracked, checker, roi_mgr.polygons,
                                              current_timestamp=sim_ts, defer_alerts=True)
            for obj in verified:
                if obj["temporal_status"] == TrackState.CONFIRMED and obj.get("is_new_alert", False):
                    saved = saver.save_evidence(
                        frame,
                        obj["box"],
                        track_id=obj["track_id"],
                        camera_id="pi4_bench",
                        overlap_pct=obj["spatial_res"]["overlap_pct"],
                    )
                    verifier.finish_alert(obj["track_id"], bool(saved))
                    if saved:
                        confirmed_alerts += 1
            ti1 = time.perf_counter()

            # Loại bỏ frame khởi động đầu tiên khỏi thống kê độ trễ ổn định
            if f_idx > (frame_skip + 1):
                infer_lat_ms.append((ti1 - ti0) * 1000.0)

            cpu_samples.append(psutil.cpu_percent(interval=None))
            ram_samples_mb.append(proc.memory_info().rss / (1024.0 * 1024.0))
            t_now = read_soc_temp_c()
            if t_now is not None:
                temp_samples.append(t_now)

        elapsed = time.perf_counter() - t0
    cap.release()

    temp_end = read_soc_temp_c()
    if temp_end is not None:
        temp_samples.append(temp_end)

    effective_throughput = round(f_idx / max(elapsed, 1e-6), 2)
    infer_count = len(infer_lat_ms)
    mean_ms = round(float(np.mean(infer_lat_ms)), 2) if infer_lat_ms else 0.0
    p50_ms = round(float(np.median(infer_lat_ms)), 2) if infer_lat_ms else 0.0
    p95_ms = round(float(np.percentile(infer_lat_ms, 95)), 2) if infer_lat_ms else 0.0

    # Đánh giá đạt chuẩn thời gian thực cho luồng 24 FPS ở mức frame_skip tương ứng
    budget_ms = (1000.0 / eff_fps) if eff_fps > 0 else 41.7
    realtime_capable = (mean_ms <= budget_ms) if mean_ms > 0 else False

    return {
        "profile_name": name,
        "configuration": pipeline_metadata(tracker, checker, verifier, frame_skip),
        "imgsz": imgsz,
        "frame_skip": frame_skip,
        "target_infer_hz": round(eff_fps, 2),
        "budget_ms_per_infer": round(budget_ms, 1),
        "frames_processed": f_idx,
        "inferred_frames_measured": infer_count,
        "elapsed_sec": round(elapsed, 2),
        "effective_throughput_fps": effective_throughput,
        "infer_latency_mean_ms": mean_ms,
        "infer_latency_p50_ms": p50_ms,
        "infer_latency_p95_ms": p95_ms,
        "realtime_capable_at_24fps": realtime_capable,
        "cpu_percent_mean": round(float(np.mean(cpu_samples)), 1) if cpu_samples else 0.0,
        "cpu_percent_peak": round(float(np.max(cpu_samples)), 1) if cpu_samples else 0.0,
        "ram_rss_mean_mb": round(float(np.mean(ram_samples_mb)), 1) if ram_samples_mb else 0.0,
        "ram_rss_peak_mb": round(float(np.max(ram_samples_mb)), 1) if ram_samples_mb else 0.0,
        "soc_temp_start_c": temp_start,
        "soc_temp_peak_c": round(max(temp_samples), 1) if temp_samples else None,
        "soc_temp_end_c": temp_end,
        "throttled_after": read_throttled_hex(),
        "confirmed_alerts_saved": confirmed_alerts,
    }


def export_markdown(report: dict, md_path: str):
    host = report["host"]
    tag = "MEASURED_ON_PI4" if host["is_raspberry_pi"] else "DRY_RUN_NON_PI4_HOST"
    os.makedirs(os.path.dirname(md_path), exist_ok=True)
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(f"# BÁO CÁO ĐO KIỂM HIỆU NĂNG PHẦN CỨNG BIÊN [{tag}]\n\n")
        f.write(f"> **Thời điểm đo:** {report['timestamp']}  \n")
        f.write(f"> **Thiết bị đo thực tế:** `{host['board_model']}` (`{host['machine']}`, {host['cpu_cores']} nhân, RAM {host['ram_total_gb']} GB)  \n")
        f.write(f"> **Hệ điều hành / Python:** `{host['os_platform']}` / Python `{host['python_version']}`  \n")
        f.write(f"> **Mô hình AI:** `{report['model_path']}` ({report['runtime']}, {report['device']})\n\n")

        if not host["is_raspberry_pi"]:
            f.write("> [!WARNING]\n")
            f.write("> Báo cáo này được chạy thử nghiệm (dry-run) trên máy không phải Raspberry Pi 4. ")
            f.write("Hãy chạy lại `.venv/bin/python deploy/pi4/benchmark_pi4.py` trực tiếp trên Raspberry Pi 4 thật để ghi nhận số liệu phần cứng chính thức.\n\n")

        f.write("## Kết Quả Đo 3 Hồ Sơ Vận Hành Thiết Bị Biên\n\n")
        f.write("| Hồ sơ cấu hình | Imgsz | Skip (Hz @24fps) | Throughput (FPS) | Độ trễ AI Mean / p50 / p95 (ms) | Ngân sách (ms/infer) | Đạt Realtime 24fps? | CPU TB / Đỉnh (%) | RAM RSS Đỉnh (MB) | Nhiệt độ SoC Đỉnh (°C) | Throttled |\n")
        f.write("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |\n")
        for p in report["profiles"]:
            temp_str = f"{p['soc_temp_peak_c']}°C" if p["soc_temp_peak_c"] is not None else "N/A"
            rt_str = "**ĐẠT**" if p["realtime_capable_at_24fps"] else "Chưa đạt"
            f.write(
                f"| **{p['profile_name']}** | `{p['imgsz']}px` | `{p['frame_skip']}` ({p['target_infer_hz']} Hz) | "
                f"**{p['effective_throughput_fps']} FPS** | {p['infer_latency_mean_ms']} / {p['infer_latency_p50_ms']} / {p['infer_latency_p95_ms']} | "
                f"{p['budget_ms_per_infer']} ms | {rt_str} | {p['cpu_percent_mean']}% / {p['cpu_percent_peak']}% | "
                f"{p['ram_rss_peak_mb']} MB | {temp_str} | `{p['throttled_after']}` |\n"
            )
        f.write("\n")


def profile_specs(cfg):
    size = cfg["detector"]["imgsz"]
    high = cfg["enhancements"]["zero_retraining"]["confirm_imgsz"]
    perf = cfg["performance"]
    return [
        ("Standard Edge", size, perf["frame_skip"]),
        ("Pi 4", size, perf["pi4_frame_skip"]),
        ("Pi 4 HighRes", high, perf["pi4_frame_skip"]),
    ]


def main():
    parser = argparse.ArgumentParser(description="Benchmark phần cứng thực tế cho Raspberry Pi 4 (ARM64)")
    parser.add_argument("--video", default="data/videos/videotesst2.mp4", help="Video đầu vào")
    parser.add_argument("--roi", default="configs/roi_videotesst2.json", help="File cấu hình ROI")
    parser.add_argument("--max-frames", type=int, default=240, help="Số frame đánh giá cho mỗi hồ sơ (mặc định 240 = 10s)")
    parser.add_argument("--out-dir", default=None, help="Thư mục xuất tùy chỉnh (dùng cho dry-run, không ghi đè báo cáo chính thức)")
    args = parser.parse_args()

    os.chdir(ROOT_DIR)
    cfg = load_settings()
    model_path = resolve_model_path(cfg)
    board_model = read_board_model()
    is_pi = is_raspberry_pi_host(board_model)

    host_info = {
        "board_model": board_model,
        "is_raspberry_pi": is_pi,
        "machine": platform.machine(),
        "os_platform": platform.platform(),
        "python_version": platform.python_version(),
        "cpu_cores": os.cpu_count() or 1,
        "ram_total_gb": round(psutil.virtual_memory().total / (1024.0 ** 3), 2),
        "initial_soc_temp_c": read_soc_temp_c(),
        "initial_throttled": read_throttled_hex(),
    }

    print("=" * 72)
    print(f"BENCHMARK PHẦN CỨNG BIÊN | Thiết bị: {board_model} ({host_info['machine']})")
    print(f"Model: {model_path} | Video: {args.video} ({args.max_frames} frames)")
    print("=" * 72)

    profiles_spec = profile_specs(cfg)
    results = []
    for pname, imgsz, skip in profiles_spec:
        res = benchmark_profile(
            video_path=args.video,
            roi_path=args.roi,
            model_path=model_path,
            cfg=cfg,
            name=pname,
            imgsz=imgsz,
            frame_skip=skip,
            max_frames=args.max_frames,
        )
        results.append(res)
        print(
            f"  • {pname:30s}: {res['effective_throughput_fps']:6.2f} FPS | "
            f"Mean={res['infer_latency_mean_ms']:6.2f}ms (budget {res['budget_ms_per_infer']}ms) | "
            f"CPU={res['cpu_percent_mean']}% | RAM={res['ram_rss_peak_mb']}MB | Temp={res['soc_temp_peak_c']}"
        )

    report = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "model_path": model_path,
        "runtime": model_runtime(model_path),
        "device": cfg["detector"]["device"],
        "video_path": args.video,
        "roi_path": args.roi,
        "host": host_info,
        "profiles": results,
    }

    if args.out_dir:
        json_out = os.path.join(args.out_dir, "pi4_hardware_benchmark.json")
        md_out = os.path.join(args.out_dir, "BAO_CAO_DO_PHAN_CUNG_PI4.md")
    else:
        json_out = os.path.join("artifacts", "evaluation", "pi4_hardware_benchmark.json")
        md_out = os.path.join("docs", "reports", "BAO_CAO_DO_PHAN_CUNG_PI4.md")

    os.makedirs(os.path.dirname(json_out), exist_ok=True)
    with open(json_out, "w", encoding="utf-8") as jf:
        json.dump(report, jf, ensure_ascii=False, indent=2)
    export_markdown(report, md_out)
    print(f"[EXPORT] JSON  : {json_out}")
    print(f"[EXPORT] Report: {md_out}")


if __name__ == "__main__":
    main()
