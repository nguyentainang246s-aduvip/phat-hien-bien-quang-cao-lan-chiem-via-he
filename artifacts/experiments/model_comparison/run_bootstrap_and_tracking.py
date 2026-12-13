import os
import sys
import json
import time
import numpy as np
from pathlib import Path
from ultralytics import YOLO

# Add root directory to sys.path
root_dir = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(root_dir))

from evaluation.evaluate_videos import evaluate_single_video, compute_metrics_from_ground_truth

data_yaml = 'data/datasets/v13_clean/data.yaml'
models = [
    {
        'key': 'yolov8n_retrain_960',
        'name': 'YOLOv8n (Retrain)',
        'pt': 'artifacts/experiments/model_comparison/results/yolov8n_retrain_960/weights/best.pt',
        'onnx_640': 'artifacts/experiments/model_comparison/results/yolov8n_retrain_960/weights/best_img640.onnx',
        'is_yolo26': False
    },
    {
        'key': 'yolo11n_960',
        'name': 'YOLO11n',
        'pt': 'artifacts/experiments/model_comparison/results/yolo11n_960/weights/best.pt',
        'onnx_640': 'artifacts/experiments/model_comparison/results/yolo11n_960/weights/best_img640.onnx',
        'is_yolo26': False
    },
    {
        'key': 'yolo26n_960',
        'name': 'YOLO26n',
        'pt': 'artifacts/experiments/model_comparison/results/yolo26n_960/weights/best.pt',
        'onnx_640': 'artifacts/experiments/model_comparison/results/yolo26n_960/weights/best_img640_nmsNone.onnx',
        'is_yolo26': True
    },
    {
        'key': 'yolo12n_960',
        'name': 'YOLO12n',
        'pt': 'artifacts/experiments/model_comparison/results/yolo12n_960/weights/best.pt',
        'onnx_640': 'artifacts/experiments/model_comparison/results/yolo12n_960/weights/best_img640.onnx',
        'is_yolo26': False
    }
]

print("=" * 80)
print("BẮT ĐẦU: TRÍCH XUẤT IMAGE METRICS CHO 4 MÔ HÌNH TRÊN VALID SPLIT (267 ẢNH)")
print("=" * 80)

model_image_metrics = {}
for m_cfg in models:
    k = m_cfg['key']
    print(f"[*] Running val @ 640 on {k}...")
    m = YOLO(m_cfg['pt'])
    res = m.val(data=data_yaml, split='val', imgsz=640, device='cpu', batch=16, verbose=False, plots=False)
    # res.box.image_metrics is a dict mapping filename -> {'precision', 'recall', 'f1', 'tp', 'fp', 'fn'}
    model_image_metrics[k] = {fn: v for fn, v in res.box.image_metrics.items()}
    print(f"    -> Extracted {len(model_image_metrics[k])} image metrics for {k}")

# Group image filenames by base stem
# e.g., '0c65dbaf-1aa8-4133-8505-ecdd152532e0_1_jpg.rf.d3d2cf10064041f0edbcc1d01ab64ae9.jpg' -> base stem '0c65dbaf-1aa8-4133-8505-ecdd152532e0_1_jpg'
all_filenames = list(next(iter(model_image_metrics.values())).keys())
stem_to_files = {}
for fn in all_filenames:
    stem = fn.split('.rf.')[0] if '.rf.' in fn else fn
    stem_to_files.setdefault(stem, []).append(fn)

unique_stems = sorted(list(stem_to_files.keys()))
num_stems = len(unique_stems)
print(f"\n[✓] Tổng số ảnh: {len(all_filenames)} | Số nhóm ảnh độc lập (base stems): {num_stems}")

print("=" * 80)
print(f"BẮT ĐẦU: PAIRED BOOTSTRAP RESAMPLING (B=1000) TRÊN {num_stems} BASE STEMS")
print("=" * 80)

np.random.seed(42)
B = 1000

# Arrays to store bootstrap metric values
# Model order: yolov8n, yolo11n, yolo26n, yolo12n
keys = [m['key'] for m in models]
boot_f1 = {k: np.zeros(B) for k in keys}
boot_p = {k: np.zeros(B) for k in keys}
boot_r = {k: np.zeros(B) for k in keys}

for b in range(B):
    # Sample stem indices with replacement
    sampled_indices = np.random.choice(num_stems, size=num_stems, replace=True)
    sampled_files = []
    for idx in sampled_indices:
        st = unique_stems[idx]
        sampled_files.extend(stem_to_files[st])
        
    for k in keys:
        m_dict = model_image_metrics[k]
        tp_tot = sum(m_dict[fn]['tp'] for fn in sampled_files)
        fp_tot = sum(m_dict[fn]['fp'] for fn in sampled_files)
        fn_tot = sum(m_dict[fn]['fn'] for fn in sampled_files)
        
        prec = tp_tot / (tp_tot + fp_tot) if (tp_tot + fp_tot) > 0 else 0.0
        rec = tp_tot / (tp_tot + fn_tot) if (tp_tot + fn_tot) > 0 else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
        
        boot_f1[k][b] = f1
        boot_p[k][b] = prec
        boot_r[k][b] = rec

bootstrap_summary = {}
for k in keys:
    f1_mean = float(np.mean(boot_f1[k]))
    f1_ci = [float(np.percentile(boot_f1[k], 2.5)), float(np.percentile(boot_f1[k], 97.5))]
    p_ci = [float(np.percentile(boot_p[k], 2.5)), float(np.percentile(boot_p[k], 97.5))]
    r_ci = [float(np.percentile(boot_r[k], 2.5)), float(np.percentile(boot_r[k], 97.5))]
    
    bootstrap_summary[k] = {
        'f1_mean': round(f1_mean, 4),
        'f1_ci95': [round(f1_ci[0], 4), round(f1_ci[1], 4)],
        'p_ci95': [round(p_ci[0], 4), round(p_ci[1], 4)],
        'r_ci95': [round(r_ci[0], 4), round(r_ci[1], 4)],
    }
    print(f"[*] {k:<20} -> F1: {f1_mean:.4f} [95% CI: {f1_ci[0]:.4f} - {f1_ci[1]:.4f}] | Rec CI: [{r_ci[0]:.4f} - {r_ci[1]:.4f}]")

# Paired Differences relative to YOLO26n
print("\n--- PHÂN TÍCH CHÊNH LỆCH CẶP (PAIRED DIFFERENCE) VS YOLO26n ---")
paired_diffs = {}
ref_k = 'yolo26n_960'
for k in keys:
    if k == ref_k:
        continue
    diff_f1 = boot_f1[ref_k] - boot_f1[k]
    diff_r = boot_r[ref_k] - boot_r[k]
    diff_p = boot_p[ref_k] - boot_p[k]
    
    mean_d_f1 = float(np.mean(diff_f1))
    ci_d_f1 = [float(np.percentile(diff_f1, 2.5)), float(np.percentile(diff_f1, 97.5))]
    mean_d_r = float(np.mean(diff_r))
    ci_d_r = [float(np.percentile(diff_r, 2.5)), float(np.percentile(diff_r, 97.5))]
    
    p_val_approx = float(np.mean(diff_f1 <= 0) if mean_d_f1 > 0 else np.mean(diff_f1 >= 0)) * 2
    is_significant = not (ci_d_f1[0] <= 0 <= ci_d_f1[1])
    
    paired_diffs[f"{ref_k}_vs_{k}"] = {
        'delta_f1_mean': round(mean_d_f1, 4),
        'delta_f1_ci95': [round(ci_d_f1[0], 4), round(ci_d_f1[1], 4)],
        'delta_recall_mean': round(mean_d_r, 4),
        'delta_recall_ci95': [round(ci_d_r[0], 4), round(ci_d_r[1], 4)],
        'contains_zero': bool(ci_d_f1[0] <= 0 <= ci_d_f1[1]),
        'statistically_significant_at_0.05': is_significant,
        'interpretation': 'Không có sự khác biệt có ý nghĩa thống kê (p > 0.05)' if not is_significant else 'Có sự khác biệt có ý nghĩa thống kê (p < 0.05)'
    }
    print(f"[*] Delta F1 ({ref_k} - {k}): Mean = {mean_d_f1:+.4f} | 95% CI: [{ci_d_f1[0]:+.4f}, {ci_d_f1[1]:+.4f}] | 0 in CI: {ci_d_f1[0] <= 0 <= ci_d_f1[1]} -> {paired_diffs[f'{ref_k}_vs_{k}']['interpretation']}")

# Video Tracking Evaluation on videotesst2.mp4
print("\n" + "=" * 80)
print("BẮT ĐẦU: ĐÁNH GIÁ BYTETRACKING TRÊN VIDEO MÔ PHỎNG AI (videotesst2.mp4, 240 frames)")
print("=" * 80)

video_path = "data/videos/videotesst2.mp4"
roi_path = "configs/roi_videotesst2.json"
gt_path = "configs/video_ground_truth.json"

tracking_eval_results = {}

for m_cfg in models:
    k = m_cfg['key']
    onnx_file = m_cfg['onnx_640']
    print(f"\n[*] Evaluating Video Tracking with {m_cfg['name']} (model: {onnx_file})...")
    
    t_start = time.perf_counter()
    eval_res = evaluate_single_video(
        video_path=video_path,
        roi_config_path=roi_path,
        model_path=onnx_file,
        crop_dir=f"artifacts/evaluation/video_eval_crops/{k}"
    )
    t_end = time.perf_counter()
    
    if eval_res:
        # Match with Ground Truth
        results_by_vid = {'videotesst2': eval_res}
        gt_metrics = compute_metrics_from_ground_truth(results_by_vid, gt_path)
        v2_items = [it for it in gt_metrics.get("item_evaluations", []) if it["video_id"] == "videotesst2"]
        
        tp = sum(1 for it in v2_items if it["eval_result"] == "TP")
        fp = sum(1 for it in v2_items if it["eval_result"] == "FP")
        fn = sum(1 for it in v2_items if it["eval_result"] == "FN")
        tn = sum(1 for it in v2_items if it["eval_result"] == "TN")
        
        total_tracks = eval_res.get("tracks_detected", 0)
        fps_steady = eval_res.get("latency_stats", {}).get("steady_state_fps", 0.0)
        fps_overall = eval_res.get("latency_stats", {}).get("overall_fps", 0.0)
        infer_mean_ms = eval_res.get("latency_stats", {}).get("inferred_frame_mean_ms", 0.0)
        
        tracking_eval_results[k] = {
            'model_name': m_cfg['name'],
            'model_path': onnx_file,
            'total_tracks': total_tracks,
            'tp': tp,
            'fp': fp,
            'fn': fn,
            'tn': tn,
            'video_precision': round(tp / (tp + fp), 4) if (tp + fp) > 0 else 0.0,
            'video_recall': round(tp / (tp + fn), 4) if (tp + fn) > 0 else 0.0,
            'steady_fps': fps_steady,
            'overall_fps': fps_overall,
            'inferred_frame_mean_ms': infer_mean_ms,
            'wall_clock_time_sec': round(t_end - t_start, 2),
            'item_evaluations': v2_items
        }
        print(f"    -> Tracks: {total_tracks} | TP={tp}, FP={fp}, FN={fn}, TN={tn} | Steady FPS: {fps_steady:.1f} | Infer: {infer_mean_ms:.1f} ms")
    else:
        print(f"    [!] Error evaluating video for {k}")

# Final Combined JSON output
out_data = {
    'note': 'KẾT QUẢ THỐNG KÊ PAIRED BOOTSTRAP VÀ ĐÁNH GIÁ BYTETRACK THỰC NGHIỆM',
    'sample_info': {
        'total_images': len(all_filenames),
        'unique_base_stems': num_stems,
        'bootstrap_iterations': B,
        'tested_video': video_path,
        'tested_frames': 240
    },
    'bootstrap_summary': bootstrap_summary,
    'paired_differences_vs_yolo26n': paired_diffs,
    'video_tracking_evaluation': tracking_eval_results
}

out_path = Path("artifacts/experiments/model_comparison/results/advanced_evaluation_results.json")
out_path.write_text(json.dumps(out_data, indent=2, ensure_ascii=False), encoding='utf-8')
print("\n" + "=" * 80)
print(f"[✓] ĐÃ LƯU TOÀN BỘ KẾT QUẢ THỐNG KÊ VÀ TRACKING TẠI: {out_path}")
print("=" * 80)
