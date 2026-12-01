"""
Benchmark baseline models/best.pt và models/best.onnx trên máy hiện tại.
- Không ghi đè file kết quả hay báo cáo cũ trong artifacts/evaluation/
- Lưu kết quả riêng tại artifacts/experiments/baseline_benchmark/results/
- Tách bạch:
  (1) Detector thuần frame_skip=0 (Preprocess / Inference / Postprocess)
  (2) Full pipeline frame_skip=0 (Read + AI/Tracker + Spatial + Temporal)
  (3) Full pipeline frame_skip=2 (Inferred frames + Skipped frames + Throughput FPS)
"""

import gc
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import torch
import onnxruntime as ort
import ultralytics
from ultralytics import YOLO

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from roi import ROIManager
from tracking import ObjectTracker, TemporalVerifier
from violation import ViolationChecker


VIDEO_PATH = str(ROOT_DIR / "data" / "videos" / "videotesst2.mp4")
ROI_PATH = str(ROOT_DIR / "configs" / "roi_videotesst2.json")
RESULTS_DIR = Path(__file__).resolve().parent / "results"

WARMUP_FRAMES = 15
TRIALS = 3
CONF_THRESHOLD = 0.25
IOU_THRESHOLD = 0.50


def get_machine_info() -> dict:
    """Thu thập thông số phần cứng & phần mềm thực tế của máy chạy benchmark."""
    cpu_name = platform.processor() or "Unknown"
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"],
            text=True,
            timeout=5,
        ).strip()
        if out:
            cpu_name = out
    except Exception:
        pass

    ram_gb = "Unknown"
    phys_cores = None
    log_cores = os.cpu_count()
    try:
        import psutil
        ram_gb = f"{psutil.virtual_memory().total / (1024 ** 3):.2f} GB"
        phys_cores = psutil.cpu_count(logical=False)
        log_cores = psutil.cpu_count(logical=True)
    except Exception:
        pass

    return {
        "os": platform.platform(),
        "cpu_name": cpu_name,
        "physical_cores": phys_cores,
        "logical_cores": log_cores,
        "ram": ram_gb,
        "python_version": platform.python_version(),
        "torch_version": torch.__version__,
        "cuda_available": torch.cuda.is_available(),
        "torch_num_threads": torch.get_num_threads(),
        "onnxruntime_version": ort.__version__,
        "ort_providers": ort.get_available_providers(),
        "ultralytics_version": ultralytics.__version__,
    }


def get_video_info(video_path: str) -> dict:
    cap = cv2.VideoCapture(video_path)
    info = {
        "path": os.path.relpath(video_path, ROOT_DIR).replace("\\", "/"),
        "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
        "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        "fps": float(cap.get(cv2.CAP_PROP_FPS)),
        "total_frames": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
    }
    cap.release()
    return info


def read_warmup_and_reset(cap: cv2.VideoCapture, n_warmup: int, step_fn):
    """Chạy warm-up N frames đầu rồi tua video về frame 0."""
    for _ in range(n_warmup):
        ok, frame = cap.read()
        if not ok or frame is None:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = cap.read()
        if ok and frame is not None:
            step_fn(frame)
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)


def bench_detector_trial(model: YOLO, video_path: str, imgsz: int) -> dict:
    """Đo thuần suy luận Detector (frame_skip=0, không tracking/overlay)."""
    cap = cv2.VideoCapture(video_path)
    read_warmup_and_reset(
        cap,
        WARMUP_FRAMES,
        lambda fr: model.predict(fr, imgsz=imgsz, conf=CONF_THRESHOLD, iou=IOU_THRESHOLD, device="cpu", verbose=False),
    )

    pre_ms, inf_ms, post_ms, e2e_ms, read_ms = [], [], [], [], []
    det_count = 0

    while True:
        t0 = time.perf_counter()
        ok, frame = cap.read()
        if not ok or frame is None:
            break
        t1 = time.perf_counter()
        res = model.predict(
            frame, imgsz=imgsz, conf=CONF_THRESHOLD, iou=IOU_THRESHOLD, device="cpu", verbose=False
        )[0]
        t2 = time.perf_counter()

        spd = res.speed
        pre_ms.append(float(spd.get("preprocess", 0.0)))
        inf_ms.append(float(spd.get("inference", 0.0)))
        post_ms.append(float(spd.get("postprocess", 0.0)))
        read_ms.append((t1 - t0) * 1000.0)
        e2e_ms.append((t2 - t1) * 1000.0)
        if res.boxes is not None:
            det_count += len(res.boxes)

    cap.release()
    mean_ai = statistics.mean(e2e_ms)
    return {
        "frames": len(e2e_ms),
        "detections": det_count,
        "read_mean_ms": statistics.mean(read_ms),
        "pre_mean_ms": statistics.mean(pre_ms),
        "infer_mean_ms": statistics.mean(inf_ms),
        "post_mean_ms": statistics.mean(post_ms),
        "ai_e2e_mean_ms": mean_ai,
        "ai_fps": 1000.0 / mean_ai if mean_ai > 0 else 0.0,
        "e2e_samples_ms": e2e_ms,
    }


def bench_pipeline_trial(model_path: str, video_path: str, roi_path: str, imgsz: int, frame_skip: int) -> dict:
    """Đo toàn pipeline: cv2 read + ObjectTracker + ViolationChecker + TemporalVerifier (no sleep, no disk write)."""
    roi_mgr = ROIManager(roi_path)
    tracker = ObjectTracker(
        model_path=model_path,
        conf_threshold=CONF_THRESHOLD,
        iou=IOU_THRESHOLD,
        imgsz=imgsz,
        device="cpu",
        roi_polygons=roi_mgr.polygons,
    )
    checker = ViolationChecker(threshold=0.30, ground_contact_rule=True)
    cap = cv2.VideoCapture(video_path)
    fps_src = float(cap.get(cv2.CAP_PROP_FPS)) or 24.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    roi_mgr.validate_resolution(width, height)

    effective_fps = fps_src / (frame_skip + 1) if frame_skip > 0 else fps_src
    verifier = TemporalVerifier(
        confirm_frames=20,
        confirm_seconds=3.0,
        source_fps=effective_fps,
        min_avg_confidence=0.40,
        require_stationary=True,
        tolerance_frames=5,
        max_missing_frames=45,
    )

    read_warmup_and_reset(cap, WARMUP_FRAMES, lambda fr: tracker.track(fr, roi_polygons=roi_mgr.polygons))
    tracker.reset()
    verifier.reset()

    infer_lat_ms = []
    track_lat_ms = []
    logic_lat_ms = []
    skip_lat_ms = []
    all_frame_ms = []

    frame_idx = 0
    t_wall_start = time.perf_counter()
    while True:
        t0 = time.perf_counter()
        ok, frame = cap.read()
        if not ok or frame is None:
            break
        frame_idx += 1
        is_infer = (frame_skip <= 0) or (frame_idx % (frame_skip + 1) == 1)

        if is_infer:
            t1 = time.perf_counter()
            tracked = tracker.track(frame, roi_polygons=roi_mgr.polygons)
            t2 = time.perf_counter()
            ts = frame_idx / fps_src
            _ = verifier.process_frame(tracked, checker, roi_mgr.polygons, current_timestamp=ts)
            t3 = time.perf_counter()

            track_lat_ms.append((t2 - t1) * 1000.0)
            logic_lat_ms.append((t3 - t2) * 1000.0)
            infer_lat_ms.append((t3 - t0) * 1000.0)
            all_frame_ms.append((t3 - t0) * 1000.0)
        else:
            t3 = time.perf_counter()
            skip_lat_ms.append((t3 - t0) * 1000.0)
            all_frame_ms.append((t3 - t0) * 1000.0)

    total_wall_s = time.perf_counter() - t_wall_start
    cap.release()

    return {
        "frames_total": frame_idx,
        "inferred_frames": len(infer_lat_ms),
        "skipped_frames": len(skip_lat_ms),
        "wall_seconds": total_wall_s,
        "pipeline_fps": frame_idx / total_wall_s if total_wall_s > 0 else 0.0,
        "effective_ai_hz": len(infer_lat_ms) / total_wall_s if total_wall_s > 0 else 0.0,
        "track_mean_ms": statistics.mean(track_lat_ms),
        "logic_mean_ms": statistics.mean(logic_lat_ms),
        "infer_frame_mean_ms": statistics.mean(infer_lat_ms),
        "skipped_frame_mean_ms": statistics.mean(skip_lat_ms) if skip_lat_ms else 0.0,
        "infer_samples_ms": infer_lat_ms,
        "all_samples_ms": all_frame_ms,
    }


def summarize_detector(trials_list: list) -> dict:
    pooled = [x for t in trials_list for x in t["e2e_samples_ms"]]
    fps_vals = [t["ai_fps"] for t in trials_list]
    mean_vals = [t["ai_e2e_mean_ms"] for t in trials_list]
    return {
        "trials": len(trials_list),
        "frames_per_trial": trials_list[0]["frames"],
        "detections_per_trial": [t["detections"] for t in trials_list],
        "read_mean_ms": round(statistics.mean(t["read_mean_ms"] for t in trials_list), 2),
        "pre_mean_ms": round(statistics.mean(t["pre_mean_ms"] for t in trials_list), 2),
        "infer_mean_ms": round(statistics.mean(t["infer_mean_ms"] for t in trials_list), 2),
        "post_mean_ms": round(statistics.mean(t["post_mean_ms"] for t in trials_list), 2),
        "ai_e2e_mean_ms": round(statistics.mean(mean_vals), 2),
        "ai_e2e_std_ms": round(statistics.stdev(mean_vals), 2) if len(mean_vals) > 1 else 0.0,
        "ai_e2e_p50_ms": round(float(np.percentile(pooled, 50)), 2),
        "ai_e2e_p95_ms": round(float(np.percentile(pooled, 95)), 2),
        "ai_fps_mean": round(statistics.mean(fps_vals), 2),
        "ai_fps_std": round(statistics.stdev(fps_vals), 2) if len(fps_vals) > 1 else 0.0,
    }


def summarize_pipeline(trials_list: list) -> dict:
    pooled_inf = [x for t in trials_list for x in t["infer_samples_ms"]]
    fps_vals = [t["pipeline_fps"] for t in trials_list]
    inf_means = [t["infer_frame_mean_ms"] for t in trials_list]
    hz_vals = [t["effective_ai_hz"] for t in trials_list]
    return {
        "trials": len(trials_list),
        "frames_total": trials_list[0]["frames_total"],
        "inferred_frames": trials_list[0]["inferred_frames"],
        "skipped_frames": trials_list[0]["skipped_frames"],
        "track_mean_ms": round(statistics.mean(t["track_mean_ms"] for t in trials_list), 2),
        "logic_mean_ms": round(statistics.mean(t["logic_mean_ms"] for t in trials_list), 2),
        "infer_frame_mean_ms": round(statistics.mean(inf_means), 2),
        "infer_frame_std_ms": round(statistics.stdev(inf_means), 2) if len(inf_means) > 1 else 0.0,
        "infer_frame_p50_ms": round(float(np.percentile(pooled_inf, 50)), 2),
        "infer_frame_p95_ms": round(float(np.percentile(pooled_inf, 95)), 2),
        "skipped_frame_mean_ms": round(statistics.mean(t["skipped_frame_mean_ms"] for t in trials_list), 2),
        "pipeline_fps_mean": round(statistics.mean(fps_vals), 2),
        "pipeline_fps_std": round(statistics.stdev(fps_vals), 2) if len(fps_vals) > 1 else 0.0,
        "effective_ai_hz_mean": round(statistics.mean(hz_vals), 2),
    }


def main():
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    hw = get_machine_info()
    vid = get_video_info(VIDEO_PATH)

    configs = [
        {"label": "best.onnx (ORT FP32)", "path": "models/best.onnx", "backend": "ONNX Runtime CPUExecutionProvider", "imgsz": 640},
        {"label": "best.onnx (ORT FP32)", "path": "models/best.onnx", "backend": "ONNX Runtime CPUExecutionProvider", "imgsz": 960},
        {"label": "best.pt (PyTorch FP32)", "path": "models/best.pt", "backend": "PyTorch CPU", "imgsz": 640},
        {"label": "best.pt (PyTorch FP32)", "path": "models/best.pt", "backend": "PyTorch CPU", "imgsz": 960},
    ]

    print("=" * 78, flush=True)
    print("BENCHMARK BASELINE TREN MAY HIEN TAI (KHONG PHAI THIET BI BIEN)", flush=True)
    print(f"CPU: {hw['cpu_name']} | RAM: {hw['ram']} | Threads: {hw['torch_num_threads']}", flush=True)
    print(f"Video: {vid['path']} ({vid['width']}x{vid['height']}, {vid['fps']} FPS, {vid['total_frames']} frames)", flush=True)
    print(f"Warmup: {WARMUP_FRAMES} frames | Trials/config: {TRIALS} | Conf={CONF_THRESHOLD}, IoU={IOU_THRESHOLD}", flush=True)
    print("=" * 78, flush=True)

    output = {
        "benchmark_scope": "local_development_machine_only_not_edge_device",
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "machine": hw,
        "video": vid,
        "roi_config": os.path.relpath(ROI_PATH, ROOT_DIR).replace("\\", "/"),
        "protocol": {
            "warmup_frames": WARMUP_FRAMES,
            "trials_per_config": TRIALS,
            "conf_threshold": CONF_THRESHOLD,
            "iou_threshold": IOU_THRESHOLD,
            "sync_playback": False,
        },
        "results": [],
    }

    for cfg in configs:
        mpath = str(ROOT_DIR / cfg["path"])
        fsize_mb = round(os.path.getsize(mpath) / 1e6, 2)
        imgsz = cfg["imgsz"]
        print(f"\n>>> Testing {cfg['label']} | imgsz={imgsz} | file={fsize_mb} MB", flush=True)

        # 1. Pure detector (frame_skip=0) x 3 trials
        det_trials = []
        for t in range(1, TRIALS + 1):
            m = YOLO(mpath)
            r = bench_detector_trial(m, VIDEO_PATH, imgsz)
            det_trials.append(r)
            print(f"  [Detector skip=0 | Trial {t}/{TRIALS}] Infer={r['infer_mean_ms']:.2f}ms, E2E={r['ai_e2e_mean_ms']:.2f}ms ({r['ai_fps']:.2f} FPS)", flush=True)
            del m
            gc.collect()

        # 2. Full pipeline (frame_skip=0) x 3 trials
        pipe0_trials = []
        for t in range(1, TRIALS + 1):
            r = bench_pipeline_trial(mpath, VIDEO_PATH, ROI_PATH, imgsz, frame_skip=0)
            pipe0_trials.append(r)
            print(f"  [Pipeline skip=0 | Trial {t}/{TRIALS}] InferFrame={r['infer_frame_mean_ms']:.2f}ms, FPS={r['pipeline_fps']:.2f}", flush=True)
            gc.collect()

        # 3. Full pipeline (frame_skip=2) x 3 trials
        pipe2_trials = []
        for t in range(1, TRIALS + 1):
            r = bench_pipeline_trial(mpath, VIDEO_PATH, ROI_PATH, imgsz, frame_skip=2)
            pipe2_trials.append(r)
            print(f"  [Pipeline skip=2 | Trial {t}/{TRIALS}] InferFrame={r['infer_frame_mean_ms']:.2f}ms, PipelineFPS={r['pipeline_fps']:.2f} (AI Hz={r['effective_ai_hz']:.2f})", flush=True)
            gc.collect()

        output["results"].append({
            "model_path": cfg["path"],
            "model_label": cfg["label"],
            "backend": cfg["backend"],
            "imgsz": imgsz,
            "file_size_mb": fsize_mb,
            "detector_skip0": summarize_detector(det_trials),
            "pipeline_skip0": summarize_pipeline(pipe0_trials),
            "pipeline_skip2": summarize_pipeline(pipe2_trials),
        })

    json_out = RESULTS_DIR / "baseline_benchmark_results.json"
    with open(json_out, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    # Xuất thêm báo cáo Markdown trong thư mục thí nghiệm riêng
    md_lines = [
        "# Benchmark Baseline Trên Máy Hiện Tại (`models/best.pt` & `models/best.onnx`)",
        "",
        "> **Phạm vi:** Đây là kết quả benchmark trên máy tính hiện tại dùng để phát triển/thử nghiệm, **KHÔNG phải kết quả trên thiết bị biên**.",
        "",
        "## Điều kiện đo & Cấu hình máy",
        f"- **Thời điểm đo:** {output['generated_at']}",
        f"- **Hệ điều hành:** {hw['os']}",
        f"- **CPU:** {hw['cpu_name']} ({hw['physical_cores']} nhân vật lý / {hw['logical_cores']} luồng logic, `torch_num_threads={hw['torch_num_threads']}`)",
        f"- **RAM:** {hw['ram']}",
        f"- **Python / PyTorch / ONNX Runtime / Ultralytics:** `{hw['python_version']}` / `{hw['torch_version']}` / `{hw['onnxruntime_version']}` / `{hw['ultralytics_version']}`",
        f"- **Video kiểm thử chung:** `{vid['path']}` ({vid['width']}×{vid['height']}, {vid['fps']} FPS, {vid['total_frames']} frames)",
        f"- **ROI Config:** `{output['roi_config']}`",
        f"- **Giao thức đo:** Warm-up **{WARMUP_FRAMES} frames** trước mỗi lượt, lặp **{TRIALS} lần độc lập/cấu hình**, đo trọn 240 frames, tắt sleep (`sync_playback=False`), `conf={CONF_THRESHOLD}`, `iou={IOU_THRESHOLD}`.",
        "",
        "## Bảng 1. Độ trễ suy luận thuần Detector & Tốc độ AI khi `frame_skip=0`",
        "",
        "| Model & Backend | `imgsz` | Size (MB) | Pre / Infer / Post (ms) | AI E2E Mean ± Std (ms) | p50 / p95 (ms) | Pure AI FPS (`skip=0`) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in output["results"]:
        d = r["detector_skip0"]
        md_lines.append(
            f"| `{r['model_path']}` ({r['backend']}) | {r['imgsz']} | {r['file_size_mb']} | "
            f"{d['pre_mean_ms']} / {d['infer_mean_ms']} / {d['post_mean_ms']} | "
            f"**{d['ai_e2e_mean_ms']} ± {d['ai_e2e_std_ms']}** | {d['ai_e2e_p50_ms']} / {d['ai_e2e_p95_ms']} | "
            f"**{d['ai_fps_mean']} ± {d['ai_fps_std']}** |"
        )

    md_lines += [
        "",
        "## Bảng 2. Pipeline Đầy đủ khi `frame_skip=0` vs `frame_skip=2` (AI + ByteTrack + Anti-Flicker + Spatial + Motion + Temporal)",
        "",
        "| Model | `imgsz` | Chế độ | Frame có AI (`Mean ± Std` ms) | p50 / p95 AI Frame (ms) | Frame skip (ms) | **Pipeline FPS** (`Mean ± Std`) | Tần suất AI thực (Hz) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in output["results"]:
        for key, mode_name in [("pipeline_skip0", "`frame_skip=0`"), ("pipeline_skip2", "`frame_skip=2`")]:
            p = r[key]
            md_lines.append(
                f"| `{r['model_path']}` | {r['imgsz']} | {mode_name} | "
                f"{p['infer_frame_mean_ms']} ± {p['infer_frame_std_ms']} | {p['infer_frame_p50_ms']} / {p['infer_frame_p95_ms']} | "
                f"{p['skipped_frame_mean_ms']} | **{p['pipeline_fps_mean']} ± {p['pipeline_fps_std']}** | {p['effective_ai_hz_mean']} Hz |"
            )

    md_out = RESULTS_DIR / "baseline_benchmark_report.md"
    with open(md_out, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")

    print(f"\n[DONE] Saved JSON: {json_out}", flush=True)
    print(f"[DONE] Saved MD  : {md_out}", flush=True)


if __name__ == "__main__":
    main()

