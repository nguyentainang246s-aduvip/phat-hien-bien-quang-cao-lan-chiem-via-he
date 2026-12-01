from pathlib import Path
import csv

for m in ['yolov8n_retrain_960', 'yolo11n_960', 'yolo26n_960', 'yolo12n_960']:
    p = Path(f'artifacts/experiments/model_comparison/results/{m}/results.csv')
    with open(p, 'r', encoding='utf-8') as f:
        rows = [{k.strip(): float(v.strip()) for k, v in row.items()} for row in csv.DictReader(f)]
        for r in rows:
            r['fitness'] = 0.1 * r['metrics/mAP50(B)'] + 0.9 * r['metrics/mAP50-95(B)']
        best_fit = max(rows, key=lambda x: x['fitness'])
        ep = int(best_fit['epoch'])
        fit = best_fit['fitness']
        m50 = best_fit['metrics/mAP50(B)']
        m95 = best_fit['metrics/mAP50-95(B)']
        p = best_fit['metrics/precision(B)']
        r_rec = best_fit['metrics/recall(B)']
        print(f"{m}: Best Fitness Epoch {ep}: Fitness={fit:.5f}, P={p:.4f}, R={r_rec:.4f}, mAP50={m50:.4f}, mAP50-95={m95:.4f}")
