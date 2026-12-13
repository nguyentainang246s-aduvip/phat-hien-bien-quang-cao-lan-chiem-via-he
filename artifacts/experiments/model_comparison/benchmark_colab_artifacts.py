"""
Benchmark các artifacts (.pt và .onnx tải từ Google Colab về) trên CHÍNH CPU laptop hiện tại
theo đúng giao thức của run_baseline_benchmark.py:
- Cùng video: data/videos/videotesst2.mp4 (1280x720, 24.0 FPS, 240 frames)
- Cùng ROI: configs/roi_videotesst2.json
- Cùng Warmup=15 frames, 3 lượt độc lập/cấu hình, conf=0.25, iou=0.50, sync_playback=False
- Tách riêng: Pure Detector (frame_skip=0), Full Pipeline (frame_skip=0), Full Pipeline (frame_skip=2)

CẢNH BÁO: Đây là kết quả benchmark trên CPU laptop hiện tại để so sánh tương đối giữa các model,
CHƯA PHẢI benchmark trên thiết bị biên thật.
"""

import argparse
import gc
import json
import sys
import time
from pathlib import Path

from ultralytics import YOLO

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.baseline_benchmark.run_baseline_benchmark import (  # noqa: E402
    CONF_THRESHOLD,
    IOU_THRESHOLD,
    ROI_PATH,
    TRIALS,
    VIDEO_PATH,
    WARMUP_FRAMES,
    bench_detector_trial,
    bench_pipeline_trial,
    get_machine_info,
    get_video_info,
    summarize_detector,
    summarize_pipeline,
)


def parse_spec(raw: str) -> dict:
    """Định dạng: <nhãn>@<imgsz>=<đường_dẫn_file> (ví dụ: yolo26n_e2e@640=path/to/best_img640_nmsFalse.onnx)."""
    if "@" not in raw or "=" not in raw:
        raise ValueError(f"Sai cú pháp '{raw}'. Dùng: <nhan>@<imgsz>=<duong_dan_model>")
    left, mpath = raw.split("=", 1)
    label, sz_str = left.rsplit("@", 1)
    p = Path(mpath)
    if not p.exists():
        raise FileNotFoundError(f"Không tìm thấy artifact: {p}")
    return {"label": label.strip(), "imgsz": int(sz_str), "path": str(p)}


def main():
    parser = argparse.ArgumentParser(description="Benchmark downloaded Colab .pt/.onnx artifacts on local CPU")
    parser.add_argument(
        "--entry",
        action="append",
        required=True,
        help="Thêm cấu hình cần đo dạng: <nhan>@<imgsz>=<duong_dan_file> (lặp nhiều lần)",
    )
    parser.add_argument(
        "--out-dir",
        type=str,
        default=str(Path(__file__).resolve().parent / "results"),
    )
    parser.add_argument("--name", type=str, default="colab_artifacts_local_cpu_bench")
    args = parser.parse_args()

    entries = [parse_spec(x) for x in args.entry]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    hw = get_machine_info()
    vid = get_video_info(VIDEO_PATH)

    output = {
        "benchmark_scope": "local_laptop_cpu_comparison_not_edge_device",
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "machine": hw,
        "video": vid,
        "roi_config": "configs/roi_videotesst2.json",
        "protocol": {
            "warmup_frames": WARMUP_FRAMES,
            "trials_per_config": TRIALS,
            "conf_threshold": CONF_THRESHOLD,
            "iou_threshold": IOU_THRESHOLD,
            "sync_playback": False,
        },
        "results": [],
    }

    for item in entries:
        mpath = item["path"]
        imgsz = item["imgsz"]
        fsize_mb = round(Path(mpath).stat().st_size / 1e6, 2)
        backend = "ONNX Runtime CPUExecutionProvider" if mpath.endswith(".onnx") else "PyTorch CPU"
        print(f"\n>>> Benchmarking {item['label']} ({backend}) | imgsz={imgsz} | {fsize_mb} MB", flush=True)

        det_trials = []
        for t in range(1, TRIALS + 1):
            m = YOLO(mpath)
            r = bench_detector_trial(m, VIDEO_PATH, imgsz)
            det_trials.append(r)
            print(f"  [Detector skip=0 | {t}/{TRIALS}] Infer={r['infer_mean_ms']:.2f}ms | AI E2E={r['ai_e2e_mean_ms']:.2f}ms ({r['ai_fps']:.2f} FPS)", flush=True)
            del m
            gc.collect()

        pipe0_trials = []
        for t in range(1, TRIALS + 1):
            r = bench_pipeline_trial(mpath, VIDEO_PATH, ROI_PATH, imgsz, frame_skip=0)
            pipe0_trials.append(r)
            print(f"  [Pipeline skip=0 | {t}/{TRIALS}] InferFrame={r['infer_frame_mean_ms']:.2f}ms | FPS={r['pipeline_fps']:.2f}", flush=True)
            gc.collect()

        pipe2_trials = []
        for t in range(1, TRIALS + 1):
            r = bench_pipeline_trial(mpath, VIDEO_PATH, ROI_PATH, imgsz, frame_skip=2)
            pipe2_trials.append(r)
            print(f"  [Pipeline skip=2 | {t}/{TRIALS}] InferFrame={r['infer_frame_mean_ms']:.2f}ms | PipelineFPS={r['pipeline_fps']:.2f} (AI Hz={r['effective_ai_hz']:.2f})", flush=True)
            gc.collect()

        output["results"].append({
            "model_label": item["label"],
            "model_path": mpath,
            "backend": backend,
            "imgsz": imgsz,
            "file_size_mb": fsize_mb,
            "detector_skip0": summarize_detector(det_trials),
            "pipeline_skip0": summarize_pipeline(pipe0_trials),
            "pipeline_skip2": summarize_pipeline(pipe2_trials),
        })

    json_out = out_dir / f"{args.name}.json"
    json_out.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")

    md = [
        f"# Benchmark Trên CPU Laptop Hiện Tại (`{args.name}`)",
        "",
        "> **Lưu ý:** Đo trên cùng CPU laptop phát triển (clip AI `videotesst2.mp4`, 3 lượt, 15 warm-up), **CHƯA phải kết quả trên thiết bị biên**.",
        "",
        "| Model | Backend | `imgsz` | Size (MB) | Pure Infer (ms) | AI E2E Mean±Std (ms) | p50/p95 AI (ms) | Pure AI FPS (`skip=0`) | Pipeline FPS (`skip=0`) | Pipeline FPS (`skip=2`, AI Hz) |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in output["results"]:
        d, p0, p2 = r["detector_skip0"], r["pipeline_skip0"], r["pipeline_skip2"]
        md.append(
            f"| {r['model_label']} | {r['backend']} | {r['imgsz']} | {r['file_size_mb']} | "
            f"{d['infer_mean_ms']} | {d['ai_e2e_mean_ms']} ± {d['ai_e2e_std_ms']} | {d['ai_e2e_p50_ms']} / {d['ai_e2e_p95_ms']} | "
            f"**{d['ai_fps_mean']}** | {p0['pipeline_fps_mean']} | **{p2['pipeline_fps_mean']}** ({p2['effective_ai_hz_mean']} Hz) |"
        )
    md_out = out_dir / f"{args.name}.md"
    md_out.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\n[DONE] Saved:\n  - {json_out}\n  - {md_out}")


if __name__ == "__main__":
    main()

