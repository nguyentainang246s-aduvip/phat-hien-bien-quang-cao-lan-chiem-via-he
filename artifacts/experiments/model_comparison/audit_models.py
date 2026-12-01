from pathlib import Path
import yaml
import csv

models = ['yolov8n_retrain_960', 'yolo11n_960', 'yolo26n_960', 'yolo12n_960']
for m in models:
    p = Path(f'artifacts/experiments/model_comparison/results/{m}')
    print(f'=== {m} ===')
    w_files = list((p / 'weights').glob('*')) if (p / 'weights').exists() else []
    print('  Weights:', [f.name for f in w_files])
    args_p = p / 'args.yaml'
    if args_p.exists():
        args = yaml.safe_load(args_p.read_text(encoding='utf-8'))
        print(f"  Args: epochs={args.get('epochs')}, imgsz={args.get('imgsz')}, batch={args.get('batch')}, opt={args.get('optimizer')}, lr0={args.get('lr0')}, seed={args.get('seed')}")
    res_p = p / 'results.csv'
    if res_p.exists():
        with open(res_p, 'r', encoding='utf-8') as f:
            r = [{k.strip(): float(v.strip()) for k, v in row.items()} for row in csv.DictReader(f)]
            print('  Epochs trained:', len(r))
            best_m = max(r, key=lambda x: x['metrics/mAP50-95(B)'])
            print(f"  Best Epoch {int(best_m['epoch'])}: P={best_m['metrics/precision(B)']:.4f}, R={best_m['metrics/recall(B)']:.4f}, mAP50={best_m['metrics/mAP50(B)']:.4f}, mAP50-95={best_m['metrics/mAP50-95(B)']:.4f}")
            last_m = r[-1]
            print(f"  Last Epoch {int(last_m['epoch'])}: P={last_m['metrics/precision(B)']:.4f}, R={last_m['metrics/recall(B)']:.4f}, mAP50={last_m['metrics/mAP50(B)']:.4f}, mAP50-95={last_m['metrics/mAP50-95(B)']:.4f}")
