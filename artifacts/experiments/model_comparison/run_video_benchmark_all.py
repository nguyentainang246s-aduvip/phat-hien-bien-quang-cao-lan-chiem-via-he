"""
Benchmark toàn diện 5 cấu hình mô hình ONNX trên video mô phỏng AI 'videotesst2.mp4' (240 khung hình)
kết hợp hệ thống ByteTrack + bộ lọc thời gian TemporalVerifier + bộ kiểm tra vi phạm ViolationChecker:
1. YOLOv8n (640 ONNX)
2. YOLO11n (640 ONNX)
3. YOLO26n (640 ONNX nmsNone [1, 5, 8400] One-to-Many)
4. YOLO26n (640 ONNX nmsFalse [1, 300, 6] End-to-End NMS-Free)
5. YOLO12n (640 ONNX)

Đo đạc: TP, FP, FN, TN, Precision, Recall, F1, Steady FPS, Latency chi tiết từng khâu, số ID Switches.
"""

import os
import sys
import json
import time
from pathlib import Path

# Add root directory to sys.path
root_dir = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(root_dir))

from evaluation.evaluate_videos import evaluate_single_video, compute_metrics_from_ground_truth

video_path = "data/videos/videotesst2.mp4"
roi_path = "configs/roi_videotesst2.json"
gt_path = "configs/video_ground_truth.json"
video_id = "videotesst2"

candidates = [
    {
        "key": "yolov8n_640",
        "name": "YOLOv8n (640)",
        "model_path": "artifacts/experiments/model_comparison/results/yolov8n_retrain_960/weights/best_img640.onnx",
        "type": "Standard One-to-Many (Output [1, 5, 8400])"
    },
    {
        "key": "yolo11n_640",
        "name": "YOLO11n (640)",
        "model_path": "artifacts/experiments/model_comparison/results/yolo11n_960/weights/best_img640.onnx",
        "type": "Standard One-to-Many (Output [1, 5, 8400])"
    },
    {
        "key": "yolo26n_640_nmsNone",
        "name": "YOLO26n (640 nmsNone)",
        "model_path": "artifacts/experiments/model_comparison/results/yolo26n_960/weights/best_img640_nmsNone.onnx",
        "type": "One-to-Many with Manual NMS (Output [1, 5, 8400])"
    },
    {
        "key": "yolo26n_640_nmsFalse",
        "name": "YOLO26n (640 nmsFalse E2E)",
        "model_path": "artifacts/experiments/model_comparison/results/yolo26n_960/weights/best_img640_nmsFalse.onnx",
        "type": "End-to-End NMS-Free (Output [1, 300, 6])"
    },
    {
        "key": "yolo12n_640",
        "name": "YOLO12n (640)",
        "model_path": "artifacts/experiments/model_comparison/results/yolo12n_960/weights/best_img640.onnx",
        "type": "Standard One-to-Many with Area Attention (Output [1, 5, 8400])"
    }
]

benchmark_results = {}

print("=" * 80)
print(f"BẮT ĐẦU BENCHMARK VIDEO MÔ PHỎNG AI: {video_path} (240 frames, 5 Ground Truth items)")
print("=" * 80)

for cand in candidates:
    k = cand["key"]
    m_path = cand["model_path"]
    print(f"\n[*] Đang chạy đánh giá: {cand['name']}...")
    print(f"    - File: {m_path}")
    print(f"    - Cấu trúc: {cand['type']}")
    
    t0 = time.time()
    try:
        vid_summary = evaluate_single_video(
            video_path=video_path,
            roi_config_path=roi_path,
            model_path=m_path,
            crop_dir=f"artifacts/evaluation/video_eval_crops_{k}"
        )
        wall_time = round(time.time() - t0, 2)
        
        # Compute ground truth evaluation metrics
        metrics = compute_metrics_from_ground_truth(
            results_by_video={video_id: vid_summary},
            gt_file=gt_path
        )
        
        tracks = vid_summary.get("tracks", {})
        total_tracks = len(tracks)
        
        perf = vid_summary.get("performance", {})
        steady_fps = perf.get("steady_fps", 0.0)
        overall_fps = perf.get("overall_fps", 0.0)
        avg_infer_ms = perf.get("inferred_frame_mean_ms", 0.0)
        
        res_item = {
            "key": k,
            "name": cand["name"],
            "model_path": m_path,
            "architecture_type": cand["type"],
            "wall_clock_time_sec": wall_time,
            "steady_fps": steady_fps,
            "overall_fps": overall_fps,
            "avg_frame_latency_ms": avg_infer_ms,
            "total_system_tracks": total_tracks,
            "tp": metrics["true_positives"],
            "fp": metrics["false_positives"],
            "fn": metrics["false_negatives"],
            "tn": metrics["true_negatives"],
            "precision": round(metrics["precision"], 4),
            "recall": round(metrics["recall"], 4),
            "f1_score": round(metrics["f1_score"], 4),
            "item_evaluations": metrics["item_evaluations"]
        }
        benchmark_results[k] = res_item
        print(f"    [✓] Hoàn thành trong {wall_time}s | Steady FPS: {steady_fps} | Mean Latency: {avg_infer_ms}ms")
        print(f"        TP: {metrics['true_positives']} | FP: {metrics['false_positives']} | FN: {metrics['false_negatives']} | Precision: {metrics['precision']:.4f} | Recall: {metrics['recall']:.4f} | F1: {metrics['f1_score']:.4f}")
    except Exception as e:
        print(f"    [!] Lỗi khi đánh giá {k}: {e}")
        import traceback
        traceback.print_exc()
        benchmark_results[k] = {"error": str(e)}

out_file = Path("artifacts/experiments/model_comparison/results/video_tracking_comprehensive_benchmark.json")
out_file.parent.mkdir(parents=True, exist_ok=True)
with open(out_file, "w", encoding="utf-8") as f:
    json.dump(benchmark_results, f, indent=2, ensure_ascii=False)

print(f"\n[✓] Đã lưu kết quả video benchmark toàn diện vào: {out_file.resolve()}")
