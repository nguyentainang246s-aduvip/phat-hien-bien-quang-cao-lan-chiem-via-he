import time
import json
from pathlib import Path
from ultralytics import YOLO

data_yaml = 'data/datasets/v13_clean/data.yaml'

models_config = [
    {
        'key': 'yolov8n_retrain_960',
        'pt': 'artifacts/experiments/model_comparison/results/yolov8n_retrain_960/weights/best.pt',
        'is_yolo26': False
    },
    {
        'key': 'yolo11n_960',
        'pt': 'artifacts/experiments/model_comparison/results/yolo11n_960/weights/best.pt',
        'is_yolo26': False
    },
    {
        'key': 'yolo26n_960',
        'pt': 'artifacts/experiments/model_comparison/results/yolo26n_960/weights/best.pt',
        'is_yolo26': True
    },
    {
        'key': 'yolo12n_960',
        'pt': 'artifacts/experiments/model_comparison/results/yolo12n_960/weights/best.pt',
        'is_yolo26': False
    }
]

results = {}

for cfg in models_config:
    k = cfg['key']
    pt_path = cfg['pt']
    print(f"\n==========================================")
    print(f"[*] Validating {k}...")
    print(f"==========================================")
    results[k] = {}
    
    m = YOLO(pt_path)
    
    # Val @ 640
    print(f"  -> Running Val @ 640...")
    res640 = m.val(data=data_yaml, split='val', imgsz=640, device='cpu', batch=16, verbose=False, plots=False)
    results[k]['val640'] = {
        'P': round(float(res640.results_dict['metrics/precision(B)']), 4),
        'R': round(float(res640.results_dict['metrics/recall(B)']), 4),
        'mAP50': round(float(res640.results_dict['metrics/mAP50(B)']), 4),
        'mAP50_95': round(float(res640.results_dict['metrics/mAP50-95(B)']), 4),
        'inference_ms': round(float(res640.speed['inference']), 2),
        'preprocess_ms': round(float(res640.speed['preprocess']), 2),
        'postprocess_ms': round(float(res640.speed['postprocess']), 2),
    }
    
    # Val @ 960
    print(f"  -> Running Val @ 960...")
    res960 = m.val(data=data_yaml, split='val', imgsz=960, device='cpu', batch=8, verbose=False, plots=False)
    results[k]['val960'] = {
        'P': round(float(res960.results_dict['metrics/precision(B)']), 4),
        'R': round(float(res960.results_dict['metrics/recall(B)']), 4),
        'mAP50': round(float(res960.results_dict['metrics/mAP50(B)']), 4),
        'mAP50_95': round(float(res960.results_dict['metrics/mAP50-95(B)']), 4),
        'inference_ms': round(float(res960.speed['inference']), 2),
        'preprocess_ms': round(float(res960.speed['preprocess']), 2),
        'postprocess_ms': round(float(res960.speed['postprocess']), 2),
    }
    
    # Cho YOLO26n: thử thêm chế độ nms=False
    if cfg['is_yolo26']:
        print(f"  -> Running Val YOLO26n @ 640 with nms=False...")
        res640_e2e = m.val(data=data_yaml, split='val', imgsz=640, device='cpu', batch=16, verbose=False, plots=False, nms=False)
        results[k]['val640_e2e'] = {
            'P': round(float(res640_e2e.results_dict['metrics/precision(B)']), 4),
            'R': round(float(res640_e2e.results_dict['metrics/recall(B)']), 4),
            'mAP50': round(float(res640_e2e.results_dict['metrics/mAP50(B)']), 4),
            'mAP50_95': round(float(res640_e2e.results_dict['metrics/mAP50-95(B)']), 4),
        }
        print(f"  -> Running Val YOLO26n @ 960 with nms=False...")
        res960_e2e = m.val(data=data_yaml, split='val', imgsz=960, device='cpu', batch=8, verbose=False, plots=False, nms=False)
        results[k]['val960_e2e'] = {
            'P': round(float(res960_e2e.results_dict['metrics/precision(B)']), 4),
            'R': round(float(res960_e2e.results_dict['metrics/recall(B)']), 4),
            'mAP50': round(float(res960_e2e.results_dict['metrics/mAP50(B)']), 4),
            'mAP50_95': round(float(res960_e2e.results_dict['metrics/mAP50-95(B)']), 4),
        }

out_p = Path('artifacts/experiments/model_comparison/results/all_models_val_direct.json')
out_p.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding='utf-8')
print(f"\n[✓] Hoàn tất và lưu kết quả tại: {out_p}")
