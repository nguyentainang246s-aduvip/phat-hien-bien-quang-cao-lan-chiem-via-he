"""Thử ONNX trên cùng ảnh valid. Chỉ dùng nhãn khi chấm, sau suy luận."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "muc_13_9"
sys.path.insert(0, str(PREV))
from runtime import DATA, build_tracker_from_settings, cpu_name, cv2, load_settings, manifest, np, paths, save, sha
from measure import ort, read, ultralytics

MODES = {"base640": 640, "base960": 960, "sharp960": 960, "large1280": 1280}
FLOOR = 0.001
WARMUP = 5


def run_once(tracker, image, mode):
    start = perf_counter()
    frame = tracker.preprocess_lowlight(image)
    if mode == "sharp960":
        blur = cv2.GaussianBlur(frame, (0, 0), 1.0)
        frame = cv2.addWeighted(frame, 1.5, blur, -0.5, 0)
    result, = tracker.model.predict(source=frame, imgsz=MODES[mode], device="cpu", batch=1,
                                    conf=FLOOR, iou=tracker.iou, rect=True, max_det=300,
                                    verbose=False, save=False, augment=False)
    ms = 1000 * (perf_counter() - start)
    boxes = result.boxes.data.cpu().numpy()
    assert tracker.model.predictor.model.end2end and not result.boxes.is_track
    assert boxes.shape[1] == 6 and np.all(boxes[:, 5] == 0) and np.isfinite(boxes).all()
    assert image.shape[:2] == result.orig_shape
    return dict(hw=list(image.shape[:2]), clahe=tracker.last_lowlight_applied,
                preds=boxes[:, :5].tolist(), inference_ms=result.speed["inference"], elapsed_ms=ms)


def describe(values):
    return dict(mean=float(np.mean(values)), p50=float(np.median(values)), p95=float(np.percentile(values, 95)))


def fingerprint(records):
    """Băm các hộp trên sàn điểm cũ, bỏ số đo thời gian."""
    stable = {name: [r["hw"], r["clahe"], [b for b in r["preds"] if b[4] > 0.08]]
              for name, r in records.items()}
    return hashlib.sha256(json.dumps(stable, sort_keys=True).encode()).hexdigest()


def main(out, previous=None):
    before = manifest()
    old = read(PREV / "runtime.json")
    assert before == old["manifest"]
    tracker = build_tracker_from_settings(load_settings(), model_path=str(paths()["onnx"]))
    assert not tracker.enable_roi_crop and tracker.activation_conf == 0.22 and tracker.iou == 0.5
    files = sorted((DATA / "valid/images").glob("*.jpg"))
    assert len(files) == 257
    out.mkdir(parents=True, exist_ok=True)
    raw = {k: {} for k in MODES}
    modes = list(MODES)
    for path in files[:WARMUP]:
        image = cv2.imread(str(path))
        for mode in modes:
            run_once(tracker, image, mode)
    print("Warm-up complete", flush=True)
    for i, path in enumerate(files):
        image = cv2.imread(str(path))
        assert image is not None
        j = i % len(modes)
        for mode in modes[j:] + modes[:j]:
            raw[mode][path.name] = run_once(tracker, image, mode)
        if i % 50 == 0:
            print(i+1, "of", len(files), flush=True)
    providers = tracker.model.predictor.model.session.get_providers()
    assert providers == ["CPUExecutionProvider"] and manifest() == before
    meta = dict(manifest=before, versions=dict(ort=ort.__version__, cv2=cv2.__version__,
                ultralytics=ultralytics.__version__), cpu=cpu_name(), providers=providers,
                floor=FLOOR, warmup=WARMUP, runs={})
    for mode, records in raw.items():
        file = out / f"{mode}.json"
        save(file, records)
        stats = dict(size=MODES[mode], count=len(records), clahe=sum(r["clahe"] for r in records.values()),
                     inference_ms=describe([r["inference_ms"] for r in records.values()]),
                     elapsed_ms=describe([r["elapsed_ms"] for r in records.values()]),
                     sha256=sha(file), predictions_over_008=fingerprint(records))
        if previous and mode.startswith("base"):
            size = str(MODES[mode])
            original = previous / "runtime" / f"onnx_{size}.json"
            assert sha(original) == old["results"][size]["files"]["onnx"]
            stats["same_as_13_9_over_008"] = fingerprint(read(original)) == stats["predictions_over_008"]
        meta["runs"][mode] = stats
        print(mode, stats, flush=True)
    save(out / "measurements.json", meta)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", required=True, type=Path)
    cli.add_argument("--previous", type=Path, help="Thư mục kết quả 13.9 chứa runtime/onnx_*.json")
    args = cli.parse_args()
    main(args.out, args.previous)
