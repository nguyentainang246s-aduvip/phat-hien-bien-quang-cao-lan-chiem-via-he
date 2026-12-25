"""Generated from 26.4 and 26.5 by build.py."""
import io
import contextlib
from collections import defaultdict

P = {'augment': {'control': {'close_mosaic': 0,
                         'degrees': 0.0,
                         'hsv_h': 0.0,
                         'hsv_s': 0.0,
                         'hsv_v': 0.0,
                         'mosaic': 0.0,
                         'scale': 0.0,
                         'translate': 0.0},
             'edge': {'close_mosaic': 15,
                      'degrees': 3.0,
                      'hsv_h': 0.015,
                      'hsv_s': 0.5,
                      'hsv_v': 0.4,
                      'mosaic': 0.5,
                      'scale': 0.3,
                      'translate': 0.1}},
 'dataset': {'counts': {'test': [153, 415, 12, 87, 79],
                        'train': [1030, 3200, 94, 572, 677],
                        'valid': [137, 395, 9, 73, 89]},
             'final_once': 'test',
             'fit': 'train',
             'id': 'v14_final',
             'manifest_sha256': '691fb812afabe1cfe465a598bbc09c13ec69085616028166ebce16608f23ce1a',
             'names': ['bien-quang-cao'],
             'selection': 'valid',
             'sha256': 'b572ae30653ba5dc8fc1210347f74448b2d3317d45837023c4debfb433ffc69d'},
 'export': {'batch': 1,
            'format': 'onnx',
            'max_abs_delta_ap': 0.005,
            'max_abs_delta_small_recall': 0.02,
            'precision': 'fp32',
            'ssd_dynamic': False,
            'yolo_dynamic': True},
 'metrics': {'ap_min_score': 0.001,
             'category_id': 1,
             'evaluator': 'pycocotools.COCOeval',
             'group_bootstrap_repetitions': 2000,
             'iou_type': 'bbox',
             'letterbox_pad': 114,
             'match_iou': 0.5,
             'max_dets': [1, 10, 100],
             'max_predictions': 300,
             'nms_iou': 0.5,
             'operating_score': 0.25,
             'small_reference_size': 640,
             'small_side_lt_px': 16},
 'runs': [{'eval': [320],
           'family': 'torchvision',
           'id': 'A_ssdlite',
           'nms': 'internal',
           'recipe': 'control',
           'size': 320,
           'weights': 'SSDLite320_MobileNet_V3_Large_Weights.COCO_V1'},
          {'eval': [320],
           'family': 'ultralytics',
           'id': 'A_26n',
           'nms': False,
           'recipe': 'control',
           'size': 320,
           'weights': 'yolo26n.pt'},
          {'eval': [640, 960],
           'family': 'ultralytics',
           'id': 'B_v8n',
           'nms': None,
           'recipe': 'edge',
           'size': 960,
           'weights': 'yolov8n.pt'},
          {'eval': [640, 960],
           'family': 'ultralytics',
           'id': 'B_11n',
           'nms': None,
           'recipe': 'edge',
           'size': 960,
           'weights': 'yolo11n.pt'},
          {'eval': [640, 960],
           'family': 'ultralytics',
           'id': 'B_12n',
           'nms': None,
           'recipe': 'edge',
           'size': 960,
           'weights': 'yolo12n.pt'},
          {'eval': [640, 960],
           'family': 'ultralytics',
           'id': 'B_26n',
           'nms': False,
           'recipe': 'edge',
           'size': 960,
           'weights': 'yolo26n.pt'}],
 'runtime': {'checkpoint': 'best_validation_ap50_95_native',
             'device': 'cuda:0',
             'fallback_batch': 4,
             'initialization': 'coco',
             'on_oom': 'restart_all_in_same_comparison_at_batch_4',
             'onnxruntime_reference': '1.30.0',
             'resume_final': False,
             'torch': '2.14.0',
             'torchvision': '0.29.0',
             'ultralytics': '8.4.152'},
 'train': {'amp': True,
           'augmentations': [],
           'batch': 8,
           'cache': False,
           'copy_paste': 0.0,
           'cos_lr': False,
           'cutmix': 0.0,
           'deterministic': True,
           'epochs': 100,
           'exist_ok': False,
           'fliplr': 0.5,
           'flipud': 0.0,
           'lr0': 0.002,
           'lrf': 0.01,
           'mixup': 0.0,
           'momentum': 0.937,
           'multi_scale': 0.0,
           'nbs': 8,
           'optimizer': 'AdamW',
           'patience': 25,
           'perspective': 0.0,
           'plots': True,
           'rect': False,
           'save': True,
           'seed': 42,
           'shear': 0.0,
           'val': True,
           'warmup_bias_lr': 0.0,
           'warmup_epochs': 3.0,
           'weight_decay': 0.0005,
           'workers': 2}}
FILES = {'A': {'control.py': '2eb59adbb8b894a6d1b3595bbb8be9b874cc9e1a805e4f4bdf3871e22be2d400',
       'inputs.json': 'a926dc9fd1ee6bfd92e0ba1dcb102718045d408d004ab6931197382ac4427719',
       'pairdata.py': '03488a3a91643ac3c9b664a129d76d094c3a24ae37cacc0e357bf2216323d18f',
       'protocol.yaml': 'd074797a34328abacdff744556d35b04ed32166059460f6973d029f766c92490',
       'scoring26.py': 'a836fa1a6405c128842dc8c78a539d5f27040ba724c727fe263d830a6150bf33'},
 'B': {'inputs.json': 'a926dc9fd1ee6bfd92e0ba1dcb102718045d408d004ab6931197382ac4427719',
       'protocol.yaml': 'd074797a34328abacdff744556d35b04ed32166059460f6973d029f766c92490',
       'runner26.py': '5a3ee50f0003e2c202f42d1cb104c16918243ba48414f68ff29a39e49bfbec98',
       'scoring26.py': '4fe5a2cf2fc4fa5e487f41dc5f10c25372ea76adb48af34a056d37dec8a4fe16'}}
GT_SHA = '6dfed88228ae0da00c2b09cdc744e9d2f92600059536f73c7bd6f1d5e54455d1'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def ap(gt, predictions, m):
    from pycocotools.coco import COCO
    from pycocotools.cocoeval import COCOeval
    with contextlib.redirect_stdout(io.StringIO()):
        base = COCO()
        base.dataset = gt
        base.createIndex()
        if predictions:
            dt = base.loadRes([dict(d) for d in predictions])
        else:
            dt = COCO()
            dt.dataset = dict(gt, annotations=[])
            dt.createIndex()
        ev = COCOeval(base, dt, "bbox")
        ev.params.maxDets = m["max_dets"]
        ev.evaluate()
        ev.accumulate()
        ev.summarize()
        return float(ev.stats[0]), float(ev.stats[1])


def iou(a, b):
    def overlap(i):
        return max(0, min(a[i]+a[i+2], b[i]+b[i+2])-max(a[i], b[i]))
    area = overlap(0)*overlap(1)
    return area/(a[2]*a[3]+b[2]*b[3]-area)


def ratio(n, d):
    return n/d if d else None


def metrics(gt, predictions, m):
    labels, detections = defaultdict(list), defaultdict(list)
    for a in gt["annotations"]:
        labels[a["image_id"]].append(a)
    for d in predictions:
        if d["score"] >= m["operating_score"]:
            detections[d["image_id"]].append(d)
    tp = fp = fn = small_tp = small = negatives = alarms = 0
    for image in gt["images"]:
        key = image["id"]
        remaining = labels[key][:]
        small += sum(a["small"] for a in remaining)
        ds = sorted(detections[key], key=lambda d: -d["score"])[:m["max_predictions"]]
        if not remaining:
            negatives += 1
            alarms += bool(ds)
        for d in ds:
            overlaps = [iou(d["bbox"], a["bbox"]) for a in remaining]
            if overlaps and max(overlaps) >= m["match_iou"]:
                small_tp += remaining.pop(overlaps.index(max(overlaps)))["small"]
                tp += 1
            else:
                fp += 1
        fn += len(remaining)
    ap95, ap50 = ap(gt, predictions, m)
    return dict(ap=ap95, ap50=ap50, tp=tp, fp=fp, fn=fn, precision=ratio(tp,tp+fp),
                recall=ratio(tp,tp+fn), f1=ratio(2*tp,2*tp+fp+fn), small_tp=small_tp,
                small_gt=small, small_recall=ratio(small_tp,small), negative_fp_images=alarms,
                negative_images=negatives)


def compare(pair, limits):
    da = abs(pair["pt"]["ap"]-pair["onnx"]["ap"])
    dr = abs(pair["pt"]["small_recall"]-pair["onnx"]["small_recall"])
    return dict(delta_ap=da, delta_small_recall=dr,
                passed=da <= limits["max_abs_delta_ap"] and dr <= limits["max_abs_delta_small_recall"])
