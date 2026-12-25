"""Paired source bootstrap on the four fixed ONNX outputs, validation 640 only."""
import contextlib
import csv
import hashlib
import io
import json
import math
import sys
import zipfile
from collections import defaultdict
from copy import deepcopy
from importlib.metadata import version
from itertools import combinations
from pathlib import Path

import numpy as np
import yaml
from pycocotools.coco import COCO
from pycocotools.cocoeval import COCOeval

HERE = Path(__file__).resolve().parent
PREV = HERE.parent/"muc_26_6_3/ket_qua_B_20261222"
sys.path.insert(0, str(HERE.parent/"muc_26_4"))
import scoring26 as sc

KEYS = ["B_v8n","B_11n","B_12n","B_26n"]
METRICS = ["ap","small_recall"]
REF = [0,1,2,49,293,500,999,1204,1499,1720,1998,1999]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inputs(folder):
    meta = json.loads((PREV/"kiem_chung.json").read_bytes())
    raw = (HERE.parent/"muc_26_3/protocol.yaml").read_bytes()
    lock = json.loads((HERE.parent/"muc_26_3/lock.json").read_bytes())
    sc.require(sha(raw)==lock["sha256"]["docs/reports/muc_26_3/protocol.yaml"],"Protocol mismatch")
    p = yaml.safe_load(raw)
    sc.require(version("pycocotools")=="2.0.11","Expected pycocotools 2.0.11")
    sc.require(p["metrics"]["group_bootstrap_repetitions"]==2000 and p["train"]["seed"]==42,"Protocol")
    csv_path = PREV/"valid_B.csv"
    sc.require(sha(csv_path.read_bytes())==meta["hashes"][csv_path.name],"CSV mismatch")
    with csv_path.open(encoding="utf-8-sig") as stream:
        expected = {r["run"]:r for r in csv.DictReader(stream) if r["size"]=="640" and r["backend"]=="onnx"}
    gt, preds, provenance = None, {}, {}
    scorer_sha = sha(Path(sc.__file__).read_text("utf8").encode())
    for s in meta["training"]:
        k = s["run"]
        sc.require(s["status"]=="VERIFIED" and s["batch"]==8 and k in KEYS,"Unexpected input")
        f = folder/s["file_info"]["file"]
        with f.open("rb") as fp:
            digest = hashlib.file_digest(fp,"sha256").hexdigest()
        sc.require(digest==s["file_info"]["sha256"],f.name)
        with zipfile.ZipFile(f) as z:
            info = json.loads(z.read(k+"/run.json"))
            sc.require(info["files"]["scoring26.py"]==scorer_sha and info["files"]["protocol.yaml"]==sha(raw)
                       and info["dataset"]==p["dataset"]["sha256"] and info["split"]=="valid",k)
            def load(name):
                b = z.read(k+"/"+s["directory"]+"/"+name)
                sc.require(sha(b)==s["prediction_hashes"][name],name)
                return json.loads(b)
            truth = load("valid_gt.json")
            sc.require(gt is None or gt==truth,"Different GT")
            gt = truth
            preds[k] = load("valid_640_onnx.json")
        provenance[k] = dict(zip=f.name,zip_sha256=digest,onnx_sha256=s["onnx_sha256"],
                             prediction_sha256=s["prediction_hashes"]["valid_640_onnx.json"],
                             gt_sha256=s["prediction_hashes"]["valid_gt.json"])
    sc.require(list(preds)==KEYS and len(gt["images"])==137 and len(gt["annotations"])==395
               and sum(a["small"] for a in gt["annotations"])==89,"Expected all four runs and validation labels")
    baseline = {}
    for k in KEYS:
        result = sc.metrics(deepcopy(gt),preds[k],p["metrics"])
        sc.require(all(abs(result[m]-float(expected[k][m]))<1e-12 for m in METRICS),k+" original scores")
        baseline[k] = {m:result[m] for m in METRICS}
    return gt,preds,p,baseline,dict(data=provenance,protocol_sha256=sha(raw),scorer_sha256_lf=scorer_sha)


def matched_small(labels, detections, m):
    remaining = labels[:]
    hits = 0
    candidates = [d for d in detections if d["score"]>=m["operating_score"]]
    for d in sorted(candidates,key=lambda x:-x["score"])[:m["max_predictions"]]:
        overlaps = [sc.iou(d["bbox"],a["bbox"]) for a in remaining]
        if overlaps and max(overlaps)>=m["match_iou"]:
            hits += remaining.pop(overlaps.index(max(overlaps)))["small"]
    return hits


class PerImage:
    """Cache within-image matches only. Recompute global COCO precision for every draw."""
    def __init__(self,gt,preds,m):
        anns,ds = defaultdict(list),defaultdict(list)
        for a in gt["annotations"]:
            anns[a["image_id"]].append(a)
        for d in preds:
            ds[d["image_id"]].append(d)
        self.hits = {im["id"]:matched_small(anns[im["id"]],ds[im["id"]],m) for im in gt["images"]}
        with contextlib.redirect_stdout(io.StringIO()):
            base = COCO()
            base.dataset = deepcopy(gt)
            base.createIndex()
            ev = COCOeval(base, base.loadRes(deepcopy(preds)), "bbox")
            ev.params.maxDets = [m["max_dets"][-1]]
            ev.params.areaRng = ev.params.areaRng[:1]
            ev.params.areaRngLbl = ["all"]
            ev.evaluate()
        sc.require(ev.params.catIds==[1] and len(ev.evalImgs)==len(gt["images"]),"Single class required")
        self.rows = dict(zip(ev.params.imgIds,ev.evalImgs))
        self.ev = ev

    def score(self,ids,small):
        # Repeated images occupy distinct positions in the precise order of grouped_sample.
        ev = self.ev
        ev.params.imgIds = list(range(1,len(ids)+1))
        ev._paramsEval.imgIds = ev.params.imgIds[:]
        ev.evalImgs = [dict(self.rows[i],image_id=j) if self.rows[i] is not None else None
                       for j,i in enumerate(ids,1)]
        with contextlib.redirect_stdout(io.StringIO()):
            ev.accumulate()
        precision = ev.eval["precision"]
        ap = float(precision[precision>-1].mean()) if np.any(precision>-1) else None
        return dict(ap=ap,small_recall=sc.ratio(sum(self.hits[i] for i in ids),small))


def main(folder):
    gt,preds,p,baseline,meta = inputs(folder)
    m = p["metrics"]
    n = m["group_bootstrap_repetitions"]
    rng = np.random.default_rng(p["train"]["seed"])
    images,small = defaultdict(list),defaultdict(int)
    for im in gt["images"]:
        images[im["source_id"]].append(im["id"])
    for a in gt["annotations"]:
        small[a["image_id"]] += a["small"]
    groups = sorted(images)
    sc.require(len(groups)==73,"Expected 73 source groups")
    cache = {k:PerImage(gt,preds[k],m) for k in KEYS}
    series,draws = [],[]
    largest_error = 0.
    for i in range(n):
        draw = rng.choice(groups,size=len(groups),replace=True)
        ids = [image for group in draw for image in images[group]]
        total = sum(small[j] for j in ids)
        row = {k:cache[k].score(ids,total) for k in KEYS}
        if i in REF:
            subset,ds = sc.grouped_sample(gt,preds,draw)
            sc.require([im["file_name"] for im in subset["images"]]==
                       [gt["images"][idx-1]["file_name"] for idx in ids],"Image order")
            for key in KEYS:
                ref = sc.metrics(subset,ds[key],m)
                for metric in METRICS:
                    error = abs(ref[metric]-row[key][metric])
                    sc.require(error<1e-12, f"Mismatch {i} {key} {metric} {error}")
                    largest_error = max(error,largest_error)
        series.append(row)
        draws.append([len(set(draw)),len(ids),total])
        if (i+1)%250==0:
            print("Bootstrap",i+1,"/",n,flush=True)
    result = []
    for a,b in combinations(KEYS,2):
        for metric in METRICS:
            values = [r[a][metric]-r[b][metric] for r in series
                      if r[a][metric] is not None and r[b][metric] is not None]
            ci = np.percentile(values,[2.5,97.5]).tolist()
            result.append(dict(left=a,right=b,metric=metric,delta=baseline[a][metric]-baseline[b][metric],
                               valid_samples=len(values),ci95=ci))
    meta.update(seed=p["train"]["seed"],draws=n,groups=len(groups),baseline=baseline,
                numpy=np.__version__,pycocotools=version("pycocotools"),reference_draws_1_based=[x+1 for x in REF],
                max_reference_abs_error=largest_error,
                resampled_ranges={key:[int(min(x)),int(max(x))] for key,x in
                                  zip(["distinct_sources","images","small_boxes"],zip(*draws))})
    sc.write(HERE/"bootstrap_samples.json",series)
    sc.write(HERE/"bootstrap_640_onnx.json",result)
    with (HERE/"ci95_B.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        w = csv.writer(stream)
        w.writerow(["left","right","metric","delta_pp","lower95_pp","upper95_pp","valid_samples"])
        for r in result:
            w.writerow([r["left"],r["right"],r["metric"],r["delta"]*100,
                        *(v*100 for v in r["ci95"]),r["valid_samples"]])
    meta["sha256"] = {name:sha((HERE/name).read_bytes()) for name in
                      ["bootstrap_B.py","bootstrap_samples.json","bootstrap_640_onnx.json","ci95_B.csv"]}
    sc.write(HERE/"manifest.json",meta)
    print("Max reference error",largest_error,meta["resampled_ranges"])


if __name__=="__main__":
    main(Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/"Downloads")
