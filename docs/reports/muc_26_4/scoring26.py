"""Validation only. COCOeval and project-specific fixed operating point (26.3)."""
import io
import contextlib
import json
from collections import defaultdict

import cv2
import numpy as np
import torch
from torchvision.ops import nms
from pycocotools.coco import COCO
from pycocotools.cocoeval import COCOeval


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def write(path, obj):
    temp = path.with_suffix(path.suffix + ".part")
    temp.write_text(json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2), "utf8")
    temp.replace(path)


def truth(data, sources, p):
    images, anns = [], []
    m = p["metrics"]
    for i, (name, (group, w, h)) in enumerate(sorted(sources.items()), 1):
        images.append(dict(id=i, file_name=name, width=w, height=h, source_id=group))
        label = (data / "valid/images" / name).with_suffix(".txt")
        for line in (data / "valid/labels" / label.name).read_text().splitlines():
            c, x, y, bw, bh = map(float, line.split())
            require(c == 0 and bw > 0 and bh > 0, name)
            box = [(x-bw/2)*w, (y-bh/2)*h, bw*w, bh*h]
            small = min(box[2:])*m["small_reference_size"]/max(w,h) < m["small_side_lt_px"]
            anns.append(dict(id=len(anns)+1, image_id=i, category_id=1, bbox=box,
                             area=box[2]*box[3], iscrowd=0, small=small))
    counts = [len(images), len(anns), len(images)-len({a["image_id"] for a in anns}),
              len({im["source_id"] for im in images}), sum(a["small"] for a in anns)]
    require(counts == p["dataset"]["counts"]["valid"], f"valid counts {counts}")
    return dict(images=images, annotations=anns, categories=[dict(id=1, name=p["dataset"]["names"][0])])


def ap(gt, predictions, m):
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


def letterbox(image, size, pad):
    h, w = image.shape[:2]
    gain = size/max(h,w)
    rw, rh = round(w*gain), round(h*gain)
    left, top = (size-rw)//2, (size-rh)//2
    canvas = np.full((size,size,3), pad, dtype=np.uint8)
    canvas[top:top+rh,left:left+rw] = cv2.resize(image,(rw,rh), interpolation=cv2.INTER_LINEAR)
    return np.ascontiguousarray(canvas[None,:,:,::-1].transpose(0,3,1,2), dtype=np.float32)/255, (gain,left,top)


def decode(output, e2e, meta, im, m):
    a = torch.as_tensor(output, device="cpu")
    require(a.ndim == 3 and a.shape[0] == 1 and torch.isfinite(a).all().item(), "output invalid")
    a = a[0]
    if e2e:
        require(a.shape[1] == 6 and (a[:,5] == 0).all(), "YOLO26 requires [1,N,6]")
        rows = a[a[:,4] >= m["ap_min_score"], :5]
    else:
        require(a.shape[0] == 5, "Raw head requires [1,5,N]")
        rows = a.T[a[4] >= m["ap_min_score"]].clone()
        rows[:,:2] -= rows[:,2:4]/2
        rows[:,2:4] += rows[:,:2]
        rows = rows[nms(rows[:,:4], rows[:,4], m["nms_iou"])]
    rows = rows[torch.argsort(rows[:,4], descending=True, stable=True)[:m["max_predictions"]]]
    gain, left, top = meta
    rows[:,[0,2]] = ((rows[:,[0,2]]-left)/gain).clamp(0,im["width"])
    rows[:,[1,3]] = ((rows[:,[1,3]]-top)/gain).clamp(0,im["height"])
    return [dict(image_id=im["id"], category_id=1, score=s, bbox=[x,y,r-x,b-y])
            for x,y,r,b,s in rows.tolist() if r > x and b > y]


def compare(pair, limits):
    da = abs(pair["pt"]["ap"]-pair["onnx"]["ap"])
    dr = abs(pair["pt"]["small_recall"]-pair["onnx"]["small_recall"])
    return dict(delta_ap=da, delta_small_recall=dr,
                passed=da <= limits["max_abs_delta_ap"] and dr <= limits["max_abs_delta_small_recall"])


@torch.inference_mode()
def evaluate(data, gt, out, run, p, model, session):
    m = p["metrics"]
    write(out/"valid_gt.json", gt)
    results = {}
    for size in run["eval"]:
        predictions = {"pt": [], "onnx": []}
        for im in gt["images"]:
            image = cv2.imread(str(data/"valid/images"/im["file_name"]))
            require(image is not None and image.shape[:2] == (im["height"],im["width"]), im["file_name"])
            x, meta = letterbox(image, size, m["letterbox_pad"])
            pt = model(torch.from_numpy(x))
            outputs = {"pt": pt[0] if isinstance(pt, tuple) else pt,
                       "onnx": session.run(None, {session.get_inputs()[0].name:x})[0]}
            for name, raw in outputs.items():
                predictions[name].extend(decode(raw, run["nms"] is False, meta, im, m))
        pair = {}
        for name, rows in predictions.items():
            write(out/f"valid_{size}_{name}.json", rows)
            pair[name] = metrics(gt, rows, m)
        pair["conversion"] = compare(pair, p["export"])
        results[str(size)] = pair
        print(run["id"], size, pair)
    return results


def grouped_sample(gt, predictions, sampled):
    """Keep each entire source, giving repeated images distinct COCO IDs."""
    groups, labels = defaultdict(list), defaultdict(list)
    for im in gt["images"]:
        groups[im["source_id"]].append(im)
    for a in gt["annotations"]:
        labels[a["image_id"]].append(a)
    ds = {key:defaultdict(list) for key in predictions}
    for key, rows in predictions.items():
        for d in rows:
            ds[key][d["image_id"]].append(d)
    images, anns, copies = [], [], {k:[] for k in predictions}
    for group in sampled:
        for im in groups[group]:
            i = len(images)+1
            images.append(dict(im,id=i))
            for a in labels[im["id"]]:
                anns.append(dict(a,image_id=i,id=len(anns)+1))
            for key in ds:
                copies[key].extend(dict(d,image_id=i) for d in ds[key][im["id"]])
    return dict(gt, images=images, annotations=anns), copies


def bootstrap(gt, predictions, p, group):
    from itertools import combinations
    m = p["metrics"]
    groups = sorted({im["source_id"] for im in gt["images"]})
    rng = np.random.default_rng(p["train"]["seed"])
    n = m["group_bootstrap_repetitions"]
    samples = group/"bootstrap_samples.json"
    series = json.loads(samples.read_text("utf8")) if samples.exists() else []
    for i in range(n):
        draw = rng.choice(groups, size=len(groups), replace=True)
        if i < len(series):
            continue
        subset, ds = grouped_sample(gt, predictions, draw)
        row = {}
        for key, detections in ds.items():
            v = metrics(subset,detections,m)
            row[key] = dict(ap=v["ap"] if v["ap"]>=0 else None, small_recall=v["small_recall"])
        series.append(row)
        if (i+1)%50 == 0 or i+1==n:
            print("Bootstrap",i+1,"/",n)
            write(samples,series)
    result = []
    for a,b in combinations(predictions,2):
        for metric in ("ap","small_recall"):
            diff = [row[a][metric]-row[b][metric] for row in series
                    if row[a][metric] is not None and row[b][metric] is not None]
            ci = np.percentile(diff,[2.5,97.5]).tolist() if diff else None
            result.append(dict(left=a, right=b, delta="left - right", metric=metric,
                               valid_samples=len(diff), ci95=ci))
    write(group/"bootstrap_640_onnx.json",result)
    print(result)

