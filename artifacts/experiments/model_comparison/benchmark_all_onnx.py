import time
import json
import numpy as np
import onnxruntime as ort
import platform
import psutil
from pathlib import Path

base_dir = Path('artifacts/experiments/model_comparison/results')

onnx_configs = [
    {
        'model_name': 'YOLOv8n (Retrain)',
        'file': base_dir / 'yolov8n_retrain_960' / 'weights' / 'best_img640.onnx',
        'imgsz': 640,
        'variant': 'Standard NMS (output [1, 5, 8400])'
    },
    {
        'model_name': 'YOLOv8n (Retrain)',
        'file': base_dir / 'yolov8n_retrain_960' / 'weights' / 'best_img960.onnx',
        'imgsz': 960,
        'variant': 'Standard NMS (output [1, 5, 18900])'
    },
    {
        'model_name': 'YOLO11n',
        'file': base_dir / 'yolo11n_960' / 'weights' / 'best_img640.onnx',
        'imgsz': 640,
        'variant': 'Standard NMS (output [1, 5, 8400])'
    },
    {
        'model_name': 'YOLO11n',
        'file': base_dir / 'yolo11n_960' / 'weights' / 'best_img960.onnx',
        'imgsz': 960,
        'variant': 'Standard NMS (output [1, 5, 18900])'
    },
    {
        'model_name': 'YOLO26n',
        'file': base_dir / 'yolo26n_960' / 'weights' / 'best_img640_nmsNone.onnx',
        'imgsz': 640,
        'variant': 'Standard NMS (output [1, 5, 8400])'
    },
    {
        'model_name': 'YOLO26n',
        'file': base_dir / 'yolo26n_960' / 'weights' / 'best_img640_nmsFalse.onnx',
        'imgsz': 640,
        'variant': 'End-to-End NMS-Free (output [1, 300, 6])'
    },
    {
        'model_name': 'YOLO26n',
        'file': base_dir / 'yolo26n_960' / 'weights' / 'best_img960_nmsNone.onnx',
        'imgsz': 960,
        'variant': 'Standard NMS (output [1, 5, 18900])'
    },
    {
        'model_name': 'YOLO26n',
        'file': base_dir / 'yolo26n_960' / 'weights' / 'best_img960_nmsFalse.onnx',
        'imgsz': 960,
        'variant': 'End-to-End NMS-Free (output [1, 300, 6])'
    },
    {
        'model_name': 'YOLO12n',
        'file': base_dir / 'yolo12n_960' / 'weights' / 'best_img640.onnx',
        'imgsz': 640,
        'variant': 'Standard NMS (output [1, 5, 8400])'
    },
    {
        'model_name': 'YOLO12n',
        'file': base_dir / 'yolo12n_960' / 'weights' / 'best_img960.onnx',
        'imgsz': 960,
        'variant': 'Standard NMS (output [1, 5, 18900])'
    }
]

cpu_info = {
    'processor': platform.processor(),
    'cpu_count_physical': psutil.cpu_count(logical=False),
    'cpu_count_logical': psutil.cpu_count(logical=True),
    'ram_total_gb': round(psutil.virtual_memory().total / (1024**3), 2),
    'os': platform.system() + ' ' + platform.release(),
    'onnxruntime_version': ort.__version__,
    'threads_configured': 4
}

benchmark_results = {
    'hardware_test_env': cpu_info,
    'note': 'ĐO TRỰC TIẾP TRÊN LAPTOP CPU - KHÔNG PHẢI RASPBERRY PI 4. Dữ liệu mang tính chất tham chiếu gián tiếp.',
    'benchmarks': []
}

print("=" * 80)
print(f"BẮT ĐẦU BENCHMARK SUY LUẬN ONNX RUNTIME TRÊN CPU (Threads=4)")
print(f"Phần cứng: {cpu_info['processor']} | RAM: {cpu_info['ram_total_gb']} GB")
print("=" * 80)

WARMUP = 15
ITERS = 50

for cfg in onnx_configs:
    fpath = cfg['file']
    if not fpath.exists():
        print(f"[!] Bỏ qua {cfg['model_name']} ({cfg['imgsz']}): không tìm thấy {fpath}")
        continue
    
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 4
    opts.inter_op_num_threads = 1
    opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    
    session = ort.InferenceSession(str(fpath), opts, providers=['CPUExecutionProvider'])
    input_name = session.get_inputs()[0].name
    sz = cfg['imgsz']
    
    dummy_input = np.random.randn(1, 3, sz, sz).astype(np.float32)
    
    # Warmup
    for _ in range(WARMUP):
        _ = session.run(None, {input_name: dummy_input})
        
    latencies = []
    for _ in range(ITERS):
        t0 = time.perf_counter()
        _ = session.run(None, {input_name: dummy_input})
        t1 = time.perf_counter()
        latencies.append((t1 - t0) * 1000.0) # ms
        
    lat_arr = np.array(latencies)
    mean_ms = round(float(np.mean(lat_arr)), 2)
    std_ms = round(float(np.std(lat_arr)), 2)
    p50_ms = round(float(np.percentile(lat_arr, 50)), 2)
    p95_ms = round(float(np.percentile(lat_arr, 95)), 2)
    min_ms = round(float(np.min(lat_arr)), 2)
    max_ms = round(float(np.max(lat_arr)), 2)
    fps = round(1000.0 / mean_ms, 2)
    
    print(f"[*] {cfg['model_name']:<18} @ {sz:<4} [{cfg['variant'][:18]:<18}] -> Mean: {mean_ms:>6.2f} ms | p50: {p50_ms:>6.2f} ms | p95: {p95_ms:>6.2f} ms | FPS: {fps:>5.2f}")
    
    benchmark_results['benchmarks'].append({
        'model_name': cfg['model_name'],
        'imgsz': sz,
        'variant': cfg['variant'],
        'file': str(fpath),
        'file_size_mb': round(fpath.stat().st_size / 1e6, 2),
        'latency_mean_ms': mean_ms,
        'latency_std_ms': std_ms,
        'latency_p50_ms': p50_ms,
        'latency_p95_ms': p95_ms,
        'latency_min_ms': min_ms,
        'latency_max_ms': max_ms,
        'fps': fps
    })

out_json = base_dir / 'onnx_cpu_benchmark_results.json'
out_json.write_text(json.dumps(benchmark_results, indent=2, ensure_ascii=False), encoding='utf-8')
print("=" * 80)
print(f"[✓] Đã lưu kết quả benchmark CPU tại: {out_json}")
print("=" * 80)
