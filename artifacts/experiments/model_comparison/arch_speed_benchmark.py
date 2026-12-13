"""
So sánh tốc độ suy luận thuần ONNX Runtime CPU giữa các kiến trúc YOLO được Ultralytics 8.4.152 hỗ trợ
cho bài toán 1 lớp (nc=1: bien-quang-cao) ở imgsz=640 và imgsz=960 trên cùng máy và cùng video.

Lưu ý khoa học quan trọng:
- Script này build kiến trúc nc=1 từ YAML chuẩn của Ultralytics và export sang ONNX tĩnh (fused + onnxslim)
  trong thư mục tạm, chỉ để đo tốc độ tính toán kiến trúc (Preprocess + ORT Forward + shape output).
- Để tránh nhiễu NMS từ trọng số ngẫu nhiên chưa train, thời gian ORT Forward được đo trực tiếp bằng
  onnxruntime.InferenceSession.run() trên từng frame video mô phỏng AI đã letterbox; đồng thời chạy kèm
  models/best.onnx làm mốc đối chiếu cùng phép đo.
- Độ chính xác (Precision / Recall / mAP) của các model mới CHƯA CÓ cho tới khi train trên Google Colab GPU
  bằng colab_train_compare.py.
"""

import gc
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
import ultralytics
import yaml
from ultralytics import YOLO
from ultralytics.utils.torch_utils import get_flops, get_num_params

ROOT_DIR = Path(__file__).resolve().parents[2]
VIDEO_PATH = ROOT_DIR / "data" / "videos" / "videotesst2.mp4"
RESULTS_DIR = Path(__file__).resolve().parent / "results"

WARMUP_FRAMES = 10
MEASURE_FRAMES = 40
TRIALS = 3
IMGSZ_LIST = [640]

ARCH_SPECS = [
    {"id": "best_onnx_anchor", "name": "YOLOv8n (gốc best.onnx)", "yaml": None, "nms": None},
    {"id": "yolov8n", "name": "YOLOv8n (nc=1)", "yaml": "v8/yolov8.yaml", "nms": None},
    {"id": "yolov9t", "name": "YOLOv9t (nc=1)", "yaml": "v9/yolov9t.yaml", "nms": None},
    {"id": "yolov10n", "name": "YOLOv10n (nc=1)", "yaml": "v10/yolov10n.yaml", "nms": False},
    {"id": "yolo11n", "name": "YOLO11n (nc=1)", "yaml": "11/yolo11.yaml", "nms": None},
    {"id": "yolo12n", "name": "YOLO12n (nc=1)", "yaml": "12/yolo12.yaml", "nms": None},
    {"id": "yolo26n_e2e", "name": "YOLO26n (nc=1, nms=False E2E)", "yaml": "26/yolo26.yaml", "nms": False},
    {"id": "yolo26n_raw", "name": "YOLO26n (nc=1, raw + NMS)", "yaml": "26/yolo26.yaml", "nms": None},
]


def letterbox_preprocess(frame: np.ndarray, imgsz: int) -> np.ndarray:
    """Tiền xử lý letterbox RGB NCHW float32 [0, 1] chuẩn YOLO."""
    h, w = frame.shape[:2]
    r = min(imgsz / h, imgsz / w)
    new_unpad = (int(round(w * r)), int(round(h * r)))
    dw, dh = (imgsz - new_unpad[0]) / 2.0, (imgsz - new_unpad[1]) / 2.0
    if (w, h) != new_unpad:
        img = cv2.resize(frame, new_unpad, interpolation=cv2.INTER_LINEAR)
    else:
        img = frame
    top, bottom = int(round(dh - 0.1)), int(round(dh + 0.1))
    left, right = int(round(dw - 0.1)), int(round(dw + 0.1))
    img = cv2.copyMakeBorder(img, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(114, 114, 114))
    img = img[:, :, ::-1].transpose(2, 0, 1)
    return np.ascontiguousarray(img, dtype=np.float32) / 255.0


def load_video_frames(video_path: Path, count: int) -> list:
    cap = cv2.VideoCapture(str(video_path))
    frames = []
    while len(frames) < count:
        ok, fr = cap.read()
        if not ok or fr is None:
            break
        frames.append(fr)
    cap.release()
    return frames


def get_machine_info() -> dict:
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
    return {
        "os": platform.platform(),
        "cpu_name": cpu_name,
        "onnxruntime_version": ort.__version__,
        "ultralytics_version": ultralytics.__version__,
    }


def build_temp_onnx(spec: dict, imgsz: int, tmp_dir: Path) -> dict:
    """Tạo file ONNX tĩnh fused+slimmed cho kiến trúc nc=1 và đọc thống số."""
    if spec["yaml"] is None:
        anchor = ROOT_DIR / "models" / "best.onnx"
        m_pt = YOLO(str(ROOT_DIR / "models" / "best.pt")).model
        return {
            "onnx_path": anchor,
            "size_mb": round(anchor.stat().st_size / 1e6, 2),
            "params_m": round(get_num_params(m_pt) / 1e6, 3),
            "gflops_at_imgsz": round(get_flops(m_pt, imgsz), 2),
            "cleanup": False,
        }

    cfg_root = Path(ultralytics.__file__).parent / "cfg" / "models"
    raw_cfg = yaml.safe_load((cfg_root / spec["yaml"]).read_text(encoding="utf-8"))
    raw_cfg["nc"] = 1

    # Ultralytics nhận scale (n/t) từ tên file yaml
    scale_tag = "yolov9t" if spec["id"] == "yolov9t" else (
        "yolov10n" if spec["id"] == "yolov10n" else f"{spec['id'].split('_')[0]}"
    )
    yml_path = tmp_dir / f"{scale_tag}_nc1_{imgsz}.yaml"
    yml_path.write_text(yaml.safe_dump(raw_cfg, sort_keys=False), encoding="utf-8")

    m = YOLO(str(yml_path))
    params_m = round(get_num_params(m.model) / 1e6, 3)
    gflops = round(get_flops(m.model, imgsz), 2)

    exp_kwargs = {"format": "onnx", "imgsz": imgsz, "dynamic": False, "simplify": True}
    if spec["nms"] is not None:
        exp_kwargs["nms"] = spec["nms"]

    old_cwd = os.getcwd()
    try:
        os.chdir(str(tmp_dir))
        exported = Path(m.export(**exp_kwargs)).resolve()
    finally:
        os.chdir(old_cwd)

    return {
        "onnx_path": exported,
        "size_mb": round(exported.stat().st_size / 1e6, 2),
        "params_m": params_m,
        "gflops_at_imgsz": gflops,
        "cleanup": True,
    }


def benchmark_ort_model(onnx_path: Path, frames: list, imgsz: int) -> dict:
    so = ort.SessionOptions()
    sess = ort.InferenceSession(str(onnx_path), sess_options=so, providers=["CPUExecutionProvider"])
    in_name = sess.get_inputs()[0].name
    out_shape = list(sess.get_outputs()[0].shape)

    # Warm-up
    for i in range(WARMUP_FRAMES):
        blob = letterbox_preprocess(frames[i % len(frames)], imgsz)[None, ...]
        sess.run(None, {in_name: blob})

    pre_ms, inf_ms, tot_ms = [], [], []
    for fr in frames[:MEASURE_FRAMES]:
        t0 = time.perf_counter()
        blob = letterbox_preprocess(fr, imgsz)[None, ...]
        t1 = time.perf_counter()
        sess.run(None, {in_name: blob})
        t2 = time.perf_counter()
        pre = (t1 - t0) * 1000.0
        inf = (t2 - t1) * 1000.0
        pre_ms.append(pre)
        inf_ms.append(inf)
        tot_ms.append(pre + inf)

    del sess
    return {
        "out_shape": out_shape,
        "pre_mean_ms": statistics.mean(pre_ms),
        "infer_mean_ms": statistics.mean(inf_ms),
        "total_mean_ms": statistics.mean(tot_ms),
        "infer_samples": inf_ms,
        "total_samples": tot_ms,
        "fps": 1000.0 / statistics.mean(tot_ms),
    }


def main():
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    frames = load_video_frames(VIDEO_PATH, MEASURE_FRAMES)
    hw = get_machine_info()
    tmp_dir = Path(tempfile.mkdtemp(prefix="yolo_arch_bench_"))

    print("=" * 80, flush=True)
    print("SO SANH TOC DO KIEN TRUC YOLO (ONNX Runtime CPU, nc=1) TREN MAY HIEN TAI", flush=True)
    print(f"CPU: {hw['cpu_name']} | ORT {hw['onnxruntime_version']} | Ultralytics {hw['ultralytics_version']}", flush=True)
    print(f"Video: {VIDEO_PATH.name} | Warmup={WARMUP_FRAMES}f | Measure={len(frames)}f x {TRIALS} trials", flush=True)
    print("=" * 80, flush=True)

    rows = []
    try:
        for imgsz in IMGSZ_LIST:
            for spec in ARCH_SPECS:
                info = build_temp_onnx(spec, imgsz, tmp_dir)
                trial_runs = []
                for t in range(1, TRIALS + 1):
                    r = benchmark_ort_model(info["onnx_path"], frames, imgsz)
                    trial_runs.append(r)
                    gc.collect()

                pooled_inf = [x for r in trial_runs for x in r["infer_samples"]]
                pooled_tot = [x for r in trial_runs for x in r["total_samples"]]
                tot_means = [r["total_mean_ms"] for r in trial_runs]
                inf_means = [r["infer_mean_ms"] for r in trial_runs]
                fps_vals = [r["fps"] for r in trial_runs]

                row = {
                    "id": spec["id"],
                    "name": spec["name"],
                    "imgsz": imgsz,
                    "params_m": info["params_m"],
                    "gflops": info["gflops_at_imgsz"],
                    "onnx_mb": info["size_mb"],
                    "output_shape": trial_runs[0]["out_shape"],
                    "nms_included_in_graph": len(trial_runs[0]["out_shape"]) == 3 and trial_runs[0]["out_shape"][1] == 300,
                    "pre_mean_ms": round(statistics.mean(r["pre_mean_ms"] for r in trial_runs), 2),
                    "infer_mean_ms": round(statistics.mean(inf_means), 2),
                    "infer_std_ms": round(statistics.stdev(inf_means), 2),
                    "pre_infer_mean_ms": round(statistics.mean(tot_means), 2),
                    "pre_infer_std_ms": round(statistics.stdev(tot_means), 2),
                    "pre_infer_p50_ms": round(float(np.percentile(pooled_tot, 50)), 2),
                    "pre_infer_p95_ms": round(float(np.percentile(pooled_tot, 95)), 2),
                    "forward_fps_mean": round(statistics.mean(fps_vals), 2),
                    "forward_fps_std": round(statistics.stdev(fps_vals), 2),
                }
                rows.append(row)
                print(
                    f"[imgsz={imgsz}] {row['name']:30s} | {row['params_m']:.3f}M | {row['gflops']:.2f}G | "
                    f"{row['onnx_mb']:5.2f}MB | Infer={row['infer_mean_ms']:6.2f}ms | "
                    f"Pre+Inf={row['pre_infer_mean_ms']:6.2f}+-{row['pre_infer_std_ms']:.2f}ms "
                    f"({row['forward_fps_mean']:5.2f} FPS) | out={row['output_shape']}",
                    flush=True,
                )

                if info["cleanup"] and info["onnx_path"].exists():
                    info["onnx_path"].unlink(missing_ok=True)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    payload = {
        "benchmark_scope": "architecture_speed_comparison_local_cpu_only_no_trained_map",
        "machine": hw,
        "video": str(VIDEO_PATH.relative_to(ROOT_DIR)).replace("\\", "/"),
        "protocol": {"warmup_frames": WARMUP_FRAMES, "measured_frames": len(frames), "trials": TRIALS},
        "results": rows,
    }
    json_out = RESULTS_DIR / "arch_speed_benchmark.json"
    json_out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    md = [
        "# So Sánh Tốc Độ Kiến Trúc YOLO (`nc=1`, ONNX Runtime CPU) Trên Máy Hiện Tại",
        "",
        "> **Phạm vi:** Đo tốc độ đồ thị ONNX thuần trên laptop phát triển (`i5-10300H` CPU), **CHƯA phải tốc độ trên thiết bị biên**, và **chưa có mAP** cho các kiến trúc mới (cần train trên Colab GPU).",
        "",
        "| `imgsz` | Kiến trúc (`nc=1`) | Params (M) | GFLOPs | ONNX (MB) | Output Shape (Graph) | Pre (ms) | ORT Infer Mean±Std (ms) | Pre+Infer Mean±Std (ms) | p50 / p95 (ms) | Forward FPS |",
        "| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in rows:
        md.append(
            f"| {r['imgsz']} | {r['name']} | {r['params_m']} | {r['gflops']} | {r['onnx_mb']} | `{r['output_shape']}` | "
            f"{r['pre_mean_ms']} | {r['infer_mean_ms']} ± {r['infer_std_ms']} | **{r['pre_infer_mean_ms']} ± {r['pre_infer_std_ms']}** | "
            f"{r['pre_infer_p50_ms']} / {r['pre_infer_p95_ms']} | **{r['forward_fps_mean']} ± {r['forward_fps_std']}** |"
        )
    md_out = RESULTS_DIR / "arch_speed_benchmark.md"
    md_out.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\n[DONE] Saved:\n  - {json_out}\n  - {md_out}", flush=True)


if __name__ == "__main__":
    main()

