"""Read-only preflight. Run with the project's Python from any working directory."""
import csv
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PROTOCOL = HERE / "protocol.yaml"
LOCK = HERE / "lock.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(data)
    return h.hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8-sig"))


def validate_plan(p):
    d, t, m = p["dataset"], p["train"], p["metrics"]
    require((d["fit"], d["selection"], d["final_once"]) == ("train", "valid", "test"), "split roles")
    require(t["batch"] == t["nbs"] == 8 and t["seed"] == 42, "batch or seed")
    require(t["epochs"] > t["patience"] > 0 and t["val"], "stopping rule")
    require(0 < m["ap_min_score"] < m["operating_score"] < 1, "AP and operating thresholds")
    require(m["small_reference_size"] == 640 and m["small_side_lt_px"] == 16, "fixed small bin")
    require(p["export"]["yolo_dynamic"] and p["export"]["batch"] == 1, "edge export")
    runs = {r["id"]: r for r in p["runs"]}
    expected = {
        "A_ssdlite": "SSDLite320_MobileNet_V3_Large_Weights.COCO_V1",
        "A_26n": "yolo26n.pt", "B_v8n": "yolov8n.pt", "B_11n": "yolo11n.pt",
        "B_12n": "yolo12n.pt", "B_26n": "yolo26n.pt",
    }
    require(len(p["runs"]) == len(runs) == 6 and runs.keys() == expected.keys(), "six unique runs")
    require(p["selection"]["ranking"] == [
        "video_f1_desc", "valid_small_recall_desc", "valid_ap_desc", "worst_pi_p95_ms_asc", "run_id_asc"
    ], "ranking order")
    candidates = p["selection"]["deployable_runs"]
    require(len(candidates) == 5 and set(candidates) == set(runs)-{"A_26n"}, "deployment candidates")
    for key, r in runs.items():
        control = key.startswith("A_")
        ssd = key == "A_ssdlite"
        require(r["weights"] == expected[key], f"{key} initialization")
        require(r["family"] == ("torchvision" if ssd else "ultralytics"), f"{key} family")
        require(r["size"] == (320 if control else 960), f"{key} train size")
        require(r["eval"] == ([320] if control else [640, 960]), f"{key} eval size")
        require(r["recipe"] == ("control" if control else "edge"), f"{key} recipe")
        if ssd:
            require(r["nms"] == "internal" and p["ssdlite"]["num_classes"] == 2, "SSD head")
        else:
            require(r["nms"] is (False if key.endswith("_26n") else None), f"{key} head")
    require(not any(p["augment"]["control"].values()), "control augmentation")


def validate_data(p):
    d = p["dataset"]
    approval = read_json(ROOT / "docs/reports/v14_final/approval.json")
    manifest = ROOT / "docs/reports/kiem_toan_v13_7/manifest.csv"
    path = ROOT / "data/datasets" / (d["id"] + ".zip")
    require(approval["pending"] == 0, "approval incomplete")
    require(digest(path) == approval["zip_sha256"] == d["sha256"], "ZIP hash")
    require(digest(manifest) == approval["manifest_sha256"] == d["manifest_sha256"], "manifest hash")
    with manifest.open(encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if r["action"] == "keep"]
    stats = {}
    groups = defaultdict(set)
    with ZipFile(path) as z:
        cfg = yaml.safe_load(z.read("data.yaml"))
        require(cfg["nc"] == 1 and cfg["names"] == {0: d["names"][0]}, "class mismatch")
        for s, counts in d["counts"].items():
            require(cfg["val" if s == "valid" else s] == s+"/images", "yaml paths")
            subset = [r for r in rows if r["split"] == s]
            boxes = empty = small = 0
            for r in subset:
                groups[r["source_id"]].add(s)
                w, h = int(r["width"]), int(r["height"])
                name = s+"/labels/"+Path(r["filename"]).stem+".txt"
                raw = z.read(name)
                require(hashlib.sha256(raw).hexdigest() == r["new_label_sha256"], name)
                labels = raw.decode().splitlines()
                empty += int(not labels)
                boxes += len(labels)
                for line in labels:
                    cls, _, _, bw, bh = map(float, line.split())
                    require(cls == 0, name)
                    small += int(min(bw*w, bh*h)*640/max(w, h) < 16)
            n = len({r["source_id"] for r in subset})
            stats[s] = [len(subset), boxes, empty, n, small]
            require(stats[s] == counts, f"{s} counts {stats[s]}")
    require(len(groups) == 732 and all(len(s) == 1 for s in groups.values()), "source leakage")
    return stats


def validate_inputs(p):
    video, edge = p["video"], p["edge"]
    gt = read_json(ROOT / video["ground_truth"])
    sources = gt["video_sources"]
    require(gt["metadata"]["status"] == "frozen" and gt["metadata"]["version"] == "1.1", "GT")
    require(len(sources) == video["expected_sources"], "clip count")
    labels = Counter(r["ground_truth_label"] for r in gt["ground_truth_items"])
    require(labels == video["split_counts"], "video class counts")
    for row in sources.values():
        require(digest(ROOT / row["path"]) == row["sha256"], row["path"])
        require(digest(ROOT / row["roi_path"]) == row["roi_sha256"], row["roi_path"])
        require(row["fps"] == edge["fps"], "source rate")
    require(any(r["path"] == edge["source"] and r["roi_path"] == edge["roi"]
                for r in sources.values()), "Pi source and ROI do not match")
    settings = read_yaml(ROOT / "configs/settings.yaml")
    profile = edge["yolo_profile"]
    zr = settings["enhancements"]["zero_retraining"]
    require(settings["performance"]["pi4_frame_skip"] == edge["skip"], "Pi skip")
    require(settings["detector"]["imgsz"] == profile["base"], "base size")
    require(zr["enable_multiscale_confirm"] == profile["adaptive"]
            and zr["confirm_imgsz"] == profile["confirm"], "adaptive resolution")
    require(settings["enhancements"]["roi_crop"]["enabled"] == video["primary_roi_crop"], "ROI crop")
    hz = edge["fps"] / (edge["skip"] + 1)
    return {"videos": len(sources), "gt": dict(labels), "target_hz": hz, "budget_ms": 1000/hz}


def validate_libraries(p):
    os.environ.update(YOLO_OFFLINE="true", YOLO_AUTOINSTALL="false", YOLO_VERBOSE="false")
    import torch
    import torchvision
    import ultralytics
    from ultralytics.cfg import get_cfg
    from torchvision.models import detection
    torch.set_num_threads(2)
    versions = {m.__name__: m.__version__ for m in (torch, torchvision, ultralytics)}
    for k, v in versions.items():
        require(v.split("+")[0] == p["runtime"][k], k+" version "+v)
    m = p["metrics"]
    for r in p["runs"]:
        if r["family"] != "ultralytics":
            continue
        args = dict(p["train"], **p["augment"][r["recipe"]], imgsz=r["size"], nms=r["nms"],
                    model=r["weights"], task="detect", mode="train", name=r["id"],
                    conf=m["ap_min_score"], iou=m["nms_iou"], max_det=m["max_predictions"])
        cfg = get_cfg(overrides=args)
        require(cfg.nms is r["nms"] and cfg.imgsz == r["size"], r["id"])
    ss = p["ssdlite"]
    enum, value = next(r["weights"] for r in p["runs"] if r["id"] == "A_ssdlite").split(".")
    require(value in getattr(detection, enum).__members__, "COCO preset")
    # Offline schema check only. Do not download weights or call fit().
    model = getattr(detection, ss["builder"])(
        weights=None, weights_backbone=None, num_classes=ss["num_classes"],
        score_thresh=m["ap_min_score"], nms_thresh=m["nms_iou"],
        detections_per_img=m["max_predictions"], topk_candidates=ss["topk_candidates"])
    require(tuple(model.transform.fixed_size) == (320, 320)
            and model.head.classification_head.num_columns == 2, "SSD class/size")
    # Check default hard-negative behavior with artificial logits and a fully empty target.
    with torch.no_grad():
        loss = model.compute_loss(
            [{"boxes": torch.zeros((0,4)), "labels": torch.zeros(0,dtype=torch.long)}],
            {"bbox_regression": torch.zeros(1, 2, 4), "cls_logits": torch.zeros(1, 2, 2)},
            [torch.tensor([[0.,0.,10.,10.],[1.,1.,20.,20.]])],
            [torch.full((2,), -1, dtype=torch.long)])
    require(float(loss["classification"]) == 0.0, "reassess SSD negative sampling")
    return {"versions": versions, "yolo_argument_sets": 5, "ssd_classes_including_background": 2,
            "ssd_empty_target_classification_loss_probe": float(loss["classification"])}


def fingerprints(p):
    paths = ["protocol.yaml", "README.md", "verify_protocol.py", "test_protocol.py", "decision.py"]
    files = [HERE / f for f in paths]
    files += [ROOT / f for f in [
        "configs/settings.yaml", "configs/bytetrack_custom.yaml", "src/tracking/tracker.py",
        "deploy/pi4/pi_runtime.py", "docs/reports/v14_final/approval.json", p["edge"]["benchmark"],
        *[p["video"][k] for k in ("ground_truth", "scoring", "truck", "truck_roi", "development_scenes")]]]
    return {f.relative_to(ROOT).as_posix(): digest(f) for f in files}


def main():
    p = read_yaml(PROTOCOL)
    validate_plan(p)
    hashes = fingerprints(p)
    if sys.argv[1:] == ["--seal"]:
        require(not LOCK.exists(), "existing lock; use a new version")
    else:
        require(not sys.argv[1:], "expected no arguments")
        frozen = read_json(LOCK)["sha256"]
        require(frozen == hashes, "drift "+str([k for k in hashes if frozen.get(k) != hashes[k]]))
    result = {"status":"PREFLIGHT_ONLY", "sha256":hashes, "splits":validate_data(p),
              "inputs":validate_inputs(p), "checks":validate_libraries(p)}
    if sys.argv[1:]:
        with LOCK.open("x", encoding="utf8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
            f.write("\n")
    print(json.dumps({k:v for k,v in result.items() if k != "sha256"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
