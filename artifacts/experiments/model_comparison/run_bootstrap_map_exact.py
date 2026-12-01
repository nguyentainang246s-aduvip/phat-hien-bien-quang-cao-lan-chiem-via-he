import time
import json
import numpy as np
import torch
from pathlib import Path
from PIL import Image
from ultralytics import YOLO
from ultralytics.utils.metrics import ap_per_class, box_iou

data_dir = Path('data/datasets/v13_clean/valid')
img_files = sorted(list((data_dir / 'images').glob('*.jpg')))
lbl_files = {p.stem: p for p in (data_dir / 'labels').glob('*.txt')}

models_cfg = [
    {
        'key': 'yolov8n_retrain_960',
        'name': 'YOLOv8n (Retrain)',
        'pt': 'artifacts/experiments/model_comparison/results/yolov8n_retrain_960/weights/best.pt',
    },
    {
        'key': 'yolo11n_960',
        'name': 'YOLO11n',
        'pt': 'artifacts/experiments/model_comparison/results/yolo11n_960/weights/best.pt',
    },
    {
        'key': 'yolo26n_960',
        'name': 'YOLO26n',
        'pt': 'artifacts/experiments/model_comparison/results/yolo26n_960/weights/best.pt',
    },
    {
        'key': 'yolo12n_960',
        'name': 'YOLO12n',
        'pt': 'artifacts/experiments/model_comparison/results/yolo12n_960/weights/best.pt',
    }
]

# 1. Parse ground truth for each image
# Format in label file: class x_center y_center width height (normalized 0-1)
gt_dict = {}
for img_path in img_files:
    stem = img_path.stem
    lbl_path = lbl_files.get(stem)
    
    with Image.open(img_path) as im:
        w_img, h_img = im.size
        
    boxes = []
    if lbl_path and lbl_path.exists():
        text = lbl_path.read_text().strip()
        if text:
            for line in text.split('\n'):
                parts = line.strip().split()
                if len(parts) >= 5:
                    cls_id = int(parts[0])
                    xc, yc, w, h = [float(x) for x in parts[1:5]]
                    x1 = (xc - w / 2) * w_img
                    y1 = (yc - h / 2) * h_img
                    x2 = (xc + w / 2) * w_img
                    y2 = (yc + h / 2) * h_img
                    boxes.append([x1, y1, x2, y2])
                    
    gt_dict[img_path.name] = {
        'boxes': torch.tensor(boxes, dtype=torch.float32) if boxes else torch.zeros((0, 4), dtype=torch.float32),
        'stem': stem.split('.rf.')[0] if '.rf.' in stem else stem
    }

print(f"[✓] Đã nạp nhãn Ground Truth cho {len(gt_dict)} ảnh.")

# IoU thresholds: 0.50 to 0.95 (10 values)
iouv = np.linspace(0.5, 0.95, 10)

def match_predictions_single_image(pred_boxes, pred_confs, true_boxes):
    """Match predictions to ground truth objects using IoU."""
    n_preds = len(pred_confs)
    correct = np.zeros((n_preds, 10), dtype=bool)
    if n_preds == 0 or len(true_boxes) == 0:
        return correct
        
    ious = box_iou(true_boxes, pred_boxes).numpy() # shape (M, N)
    
    for i, threshold in enumerate(iouv):
        matches = np.nonzero(ious >= threshold)
        matches = np.array(matches).T
        if matches.shape[0] > 0:
            if matches.shape[0] > 1:
                matches = matches[ious[matches[:, 0], matches[:, 1]].argsort()[::-1]]
                matches = matches[np.unique(matches[:, 1], return_index=True)[1]]
                matches = matches[np.unique(matches[:, 0], return_index=True)[1]]
            correct[matches[:, 1].astype(int), i] = True
    return correct

# 2. Extract predictions for each model
model_per_image = {}

for m_cfg in models_cfg:
    k = m_cfg['key']
    print(f"\n[*] Chạy trích xuất dự đoán cho {k}...")
    m = YOLO(m_cfg['pt'])
    # predict on valid images at 640
    preds = m.predict(source=str(data_dir / 'images'), imgsz=640, device='cpu', conf=0.001, iou=0.7, verbose=False)
    
    m_dict = {}
    for p in preds:
        fn = Path(p.path).name
        b_boxes = p.boxes.xyxy.cpu() if p.boxes else torch.zeros((0, 4))
        b_confs = p.boxes.conf.cpu().numpy() if p.boxes else np.zeros(0)
        
        t_boxes = gt_dict[fn]['boxes']
        correct = match_predictions_single_image(b_boxes, b_confs, t_boxes)
        
        m_dict[fn] = {
            'tp': correct,
            'conf': b_confs,
            'n_targets': len(t_boxes),
            'stem': gt_dict[fn]['stem']
        }
    model_per_image[k] = m_dict

# Group images by base stem
all_fns = list(gt_dict.keys())
stem_to_files = {}
for fn in all_fns:
    st = gt_dict[fn]['stem']
    stem_to_files.setdefault(st, []).append(fn)

unique_stems = sorted(list(stem_to_files.keys()))
num_stems = len(unique_stems)
print(f"\n[✓] Tổng số ảnh: {len(all_fns)} | Số base stems: {num_stems}")

# Verify metrics on full validation set
print("\n--- KIỂM TRA ĐỐI CHIẾU TRÊN TOÀN BỘ TẬP VALIDATION (FULL SET) ---")
full_metrics = {}
for m_cfg in models_cfg:
    k = m_cfg['key']
    m_dict = model_per_image[k]
    
    tp_all = np.vstack([m_dict[fn]['tp'] for fn in all_fns]) if sum(len(m_dict[fn]['conf']) for fn in all_fns) > 0 else np.zeros((0, 10), dtype=bool)
    conf_all = np.concatenate([m_dict[fn]['conf'] for fn in all_fns])
    n_targets_all = sum(m_dict[fn]['n_targets'] for fn in all_fns)
    
    # Sort descending by confidence
    order = np.argsort(-conf_all)
    tp_all = tp_all[order]
    conf_all = conf_all[order]
    
    pred_cls = np.zeros(len(conf_all))
    target_cls = np.zeros(n_targets_all)
    
    res = ap_per_class(tp_all, conf_all, pred_cls, target_cls, plot=False)
    # res = (tp, fp, p, r, f1, ap, unique_classes)
    map50 = float(res[5][0, 0])
    map50_95 = float(res[5][0].mean())
    prec = float(res[2][0])
    rec = float(res[3][0])
    f1 = float(res[4][0])
    
    full_metrics[k] = {
        'mAP50': round(map50, 4),
        'mAP50_95': round(map50_95, 4),
        'precision': round(prec, 4),
        'recall': round(rec, 4),
        'f1': round(f1, 4)
    }
    print(f"[*] {k:<20} -> mAP50: {map50:.4f} | mAP50-95: {map50_95:.4f} | P: {prec:.4f} | R: {rec:.4f} | F1: {f1:.4f}")

# 3. Run Paired Bootstrap (B=1000)
print(f"\n" + "=" * 80)
print(f"BẮT ĐẦU: PAIRED BOOTSTRAP RESAMPLING (B=1000) TRÊN {num_stems} BASE STEMS")
print("=" * 80)

np.random.seed(42)
B = 1000
keys = [m['key'] for m in models_cfg]

boot_map50 = {k: np.zeros(B) for k in keys}
boot_map50_95 = {k: np.zeros(B) for k in keys}
boot_recall = {k: np.zeros(B) for k in keys}
boot_f1 = {k: np.zeros(B) for k in keys}

for b in range(B):
    sampled_indices = np.random.choice(num_stems, size=num_stems, replace=True)
    sampled_files = []
    for idx in sampled_indices:
        st = unique_stems[idx]
        sampled_files.extend(stem_to_files[st])
        
    for k in keys:
        m_dict = model_per_image[k]
        total_preds = sum(len(m_dict[fn]['conf']) for fn in sampled_files)
        total_targets = sum(m_dict[fn]['n_targets'] for fn in sampled_files)
        
        if total_preds == 0 or total_targets == 0:
            boot_map50[k][b] = 0.0
            boot_map50_95[k][b] = 0.0
            boot_recall[k][b] = 0.0
            boot_f1[k][b] = 0.0
            continue
            
        tp_s = np.vstack([m_dict[fn]['tp'] for fn in sampled_files if len(m_dict[fn]['conf']) > 0])
        conf_s = np.concatenate([m_dict[fn]['conf'] for fn in sampled_files if len(m_dict[fn]['conf']) > 0])
        
        order = np.argsort(-conf_s)
        tp_s = tp_s[order]
        conf_s = conf_s[order]
        
        pred_cls_s = np.zeros(len(conf_s))
        target_cls_s = np.zeros(total_targets)
        
        res = ap_per_class(tp_s, conf_s, pred_cls_s, target_cls_s, plot=False)
        boot_map50[k][b] = float(res[5][0, 0])
        boot_map50_95[k][b] = float(res[5][0].mean())
        boot_recall[k][b] = float(res[3][0])
        boot_f1[k][b] = float(res[4][0])

bootstrap_ci_results = {}
for k in keys:
    m50_mean = float(np.mean(boot_map50[k]))
    m50_ci = [float(np.percentile(boot_map50[k], 2.5)), float(np.percentile(boot_map50[k], 97.5))]
    m95_mean = float(np.mean(boot_map50_95[k]))
    m95_ci = [float(np.percentile(boot_map50_95[k], 2.5)), float(np.percentile(boot_map50_95[k], 97.5))]
    rec_mean = float(np.mean(boot_recall[k]))
    rec_ci = [float(np.percentile(boot_recall[k], 2.5)), float(np.percentile(boot_recall[k], 97.5))]
    f1_mean = float(np.mean(boot_f1[k]))
    f1_ci = [float(np.percentile(boot_f1[k], 2.5)), float(np.percentile(boot_f1[k], 97.5))]
    
    bootstrap_ci_results[k] = {
        'map50_mean': round(m50_mean, 4),
        'map50_ci95': [round(m50_ci[0], 4), round(m50_ci[1], 4)],
        'map50_95_mean': round(m95_mean, 4),
        'map50_95_ci95': [round(m95_ci[0], 4), round(m95_ci[1], 4)],
        'recall_mean': round(rec_mean, 4),
        'recall_ci95': [round(rec_ci[0], 4), round(rec_ci[1], 4)],
        'f1_mean': round(f1_mean, 4),
        'f1_ci95': [round(f1_ci[0], 4), round(f1_ci[1], 4)]
    }
    print(f"[*] {k:<20} -> mAP50: {m50_mean:.4f} [{m50_ci[0]:.4f}, {m50_ci[1]:.4f}] | mAP50-95: {m95_mean:.4f} [{m95_ci[0]:.4f}, {m95_ci[1]:.4f}]")

# Paired differences vs YOLO26n
print("\n--- PHÂN TÍCH CHÊNH LỆCH CẶP (PAIRED DIFFERENCES) VS YOLO26n ---")
ref_k = 'yolo26n_960'
paired_ci = {}
for k in keys:
    if k == ref_k:
        continue
    d_m50 = boot_map50[ref_k] - boot_map50[k]
    d_m95 = boot_map50_95[ref_k] - boot_map50_95[k]
    d_rec = boot_recall[ref_k] - boot_recall[k]
    d_f1 = boot_f1[ref_k] - boot_f1[k]
    
    ci_m50 = [float(np.percentile(d_m50, 2.5)), float(np.percentile(d_m50, 97.5))]
    ci_m95 = [float(np.percentile(d_m95, 2.5)), float(np.percentile(d_m95, 97.5))]
    ci_rec = [float(np.percentile(d_rec, 2.5)), float(np.percentile(d_rec, 97.5))]
    ci_f1 = [float(np.percentile(d_f1, 2.5)), float(np.percentile(d_f1, 97.5))]
    
    contains_zero_m50 = bool(ci_m50[0] <= 0 <= ci_m50[1])
    contains_zero_m95 = bool(ci_m95[0] <= 0 <= ci_m95[1])
    contains_zero_rec = bool(ci_rec[0] <= 0 <= ci_rec[1])
    
    paired_ci[f"{ref_k}_vs_{k}"] = {
        'delta_mAP50_mean': round(float(np.mean(d_m50)), 4),
        'delta_mAP50_ci95': [round(ci_m50[0], 4), round(ci_m50[1], 4)],
        'delta_mAP50_contains_zero': contains_zero_m50,
        
        'delta_mAP50_95_mean': round(float(np.mean(d_m95)), 4),
        'delta_mAP50_95_ci95': [round(ci_m95[0], 4), round(ci_m95[1], 4)],
        'delta_mAP50_95_contains_zero': contains_zero_m95,
        
        'delta_recall_mean': round(float(np.mean(d_rec)), 4),
        'delta_recall_ci95': [round(ci_rec[0], 4), round(ci_rec[1], 4)],
        'delta_recall_contains_zero': contains_zero_rec,
        
        'delta_f1_mean': round(float(np.mean(d_f1)), 4),
        'delta_f1_ci95': [round(ci_f1[0], 4), round(ci_f1[1], 4)],
        
        'conclusion_mAP': 'Chưa đủ bằng chứng thống kê về sự khác biệt (p > 0.05)' if contains_zero_m50 else 'Có bằng chứng thống kê về sự khác biệt (p < 0.05)'
    }
    print(f"[*] Δ mAP50 ({ref_k} - {k}): Mean={np.mean(d_m50):+.4f} | 95% CI: [{ci_m50[0]:+.4f}, {ci_m50[1]:+.4f}] (Chứa 0: {contains_zero_m50})")
    print(f"[*] Δ mAP50-95 ({ref_k} - {k}): Mean={np.mean(d_m95):+.4f} | 95% CI: [{ci_m95[0]:+.4f}, {ci_m95[1]:+.4f}] (Chứa 0: {contains_zero_m95})")
    print(f"[*] Δ Recall ({ref_k} - {k}): Mean={np.mean(d_rec):+.4f} | 95% CI: [{ci_rec[0]:+.4f}, {ci_rec[1]:+.4f}] (Chứa 0: {contains_zero_rec})")

out_json = Path('artifacts/experiments/model_comparison/results/comprehensive_bootstrap_stats.json')
out_data = {
    'sample_scope': 'Tập thẩm định (Validation split data/datasets/v13_clean/valid - 267 ảnh, 724 nhãn)',
    'bootstrap_iterations': B,
    'unique_base_stems': num_stems,
    'full_validation_metrics': full_metrics,
    'bootstrap_ci_per_model': bootstrap_ci_results,
    'paired_differences_vs_yolo26n': paired_ci
}
out_json.write_text(json.dumps(out_data, indent=2, ensure_ascii=False), encoding='utf-8')
print(f"\n[✓] ĐÃ LƯU TOÀN BỘ KẾT QUẢ BOOTSTRAP CHÍNH XÁC TẠI: {out_json}")
