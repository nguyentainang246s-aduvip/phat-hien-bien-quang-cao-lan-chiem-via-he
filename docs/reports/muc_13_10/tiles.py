"""Đối chứng hai phần ảnh 640 px với toàn khung 960 px, không dùng tọa độ nhãn để cắt."""
import argparse
from pathlib import Path
from time import perf_counter

from experiment import (DATA, FLOOR, WARMUP, build_tracker_from_settings, cv2, describe, fingerprint,
                        load_settings, manifest, paths, read, run_once, save, sha)


def windows(height, width):
    """Cắt dọc cạnh dài. Vùng chung rộng khoảng 12% cạnh dài."""
    length = max(height, width)
    offset = int(length * 0.44)
    if width >= height:
        return [(0, 0, width-offset, height), (offset, 0, width, height)]
    return [(0, 0, width, height-offset), (0, offset, width, height)]


def restore(box, rect, side, height, width):
    """Chọn nửa sở hữu tâm của hộp và dịch tọa độ về toàn ảnh."""
    x, y = rect[:2]
    l, t, r, b, score = box[:5]
    l, r, t, b = l+x, r+x, t+y, b+y
    right_or_below = (l+r >= width) if width >= height else (t+b >= height)
    if int(right_or_below) == side:
        return [l, t, r, b, score]


def split_infer(tracker, image):
    start = perf_counter()
    frame = tracker.preprocess_lowlight(image)
    h, w = image.shape[:2]
    predictions, inference = [], 0.0
    for side, rect in enumerate(windows(h, w)):
        x, y, u, v = rect
        result, = tracker.model.predict(source=frame[y:v, x:u], imgsz=640, device="cpu", batch=1,
                                        conf=FLOOR, iou=tracker.iou, rect=True, max_det=300,
                                        verbose=False, save=False, augment=False)
        inference += result.speed["inference"]
        for box in result.boxes.data.cpu().tolist():
            mapped = restore(box, rect, side, h, w)
            if mapped is not None:
                predictions.append(mapped)
    return dict(hw=[h, w], clahe=tracker.last_lowlight_applied, preds=predictions,
                inference_ms=inference, elapsed_ms=1000*(perf_counter()-start))


def main(out):
    meta = read(out / "measurements.json")
    assert manifest() == meta["manifest"]
    tracker = build_tracker_from_settings(load_settings(), model_path=str(paths()["onnx"]))
    files = sorted((DATA / "valid/images").glob("*.jpg"))
    runs = {"control960": {}, "tiles640": {}}
    for i, path in enumerate(files[:WARMUP] + files):
        image = cv2.imread(str(path))
        for mode in (list(runs) if i % 2 else reversed(runs)):
            sample = split_infer(tracker, image) if mode == "tiles640" else run_once(tracker, image, "base960")
            if i >= WARMUP:
                runs[mode][path.name] = sample
    assert fingerprint(runs["control960"]) == meta["runs"]["base960"]["predictions_over_008"]
    assert manifest() == meta["manifest"]
    stats = {}
    for mode, records in runs.items():
        file = out / f"{mode}.json"
        save(file, records)
        stats[mode] = dict(sha256=sha(file), images=len(records),
                           inference_ms=describe([r["inference_ms"] for r in records.values()]),
                           elapsed_ms=describe([r["elapsed_ms"] for r in records.values()]))
    save(out / "tiles_timing.json", stats)
    print(stats)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", required=True, type=Path)
    main(cli.parse_args().out)
