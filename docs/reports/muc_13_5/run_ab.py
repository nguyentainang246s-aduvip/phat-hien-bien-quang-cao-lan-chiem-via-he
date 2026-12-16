"""Chạy từ thư mục gốc DATN20224083. Ghi lại dự đoán trước và sau ByteTrack."""
from pathlib import Path
import hashlib
import json
import os
import platform
import sys
import importlib.metadata

os.environ.setdefault("YOLO_OFFLINE", "true")
os.environ.setdefault("YOLO_AUTOINSTALL", "false")
sys.path.insert(0, str(Path("src").resolve()))

import cv2
from roi.roi_manager import ROIManager
from utils.config_loader import (
    build_checker_from_settings, build_tracker_from_settings, build_verifier_from_settings,
    load_settings, pipeline_metadata, with_overrides,
)

OUT = Path(__file__).resolve().parent
PREVIOUS = Path("docs/reports/muc_13_4")


def read(path):
    return path.read_text(encoding="utf8")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2), encoding="utf8")


class Observations:
    """Chỉ đọc các hộp. Cả hai callback dùng tọa độ ảnh gốc."""

    def __init__(self, model):
        self.raw = self.byte = None
        model.add_callback("on_predict_postprocess_end", self.after_detection)
        model.add_callback("on_predict_end", self.after_association)

    def after_detection(self, predictor):
        result, = predictor.results
        assert result.boxes.id is None and result.orig_shape == self.shape
        self.raw = result.boxes.data.cpu().tolist()

    def after_association(self, predictor):
        result, = predictor.results
        self.byte = result.boxes.data.cpu().tolist() if result.boxes.id is not None else []


def track_data(obj):
    spatial = obj["spatial_res"]
    return dict(id=int(obj["track_id"]), b=list(map(int, obj["box"])), c=float(obj["conf"]),
                state=obj["temporal_status"], coast=bool(obj.get("is_coasted", False)),
                moving=bool(obj.get("is_moving", False)), sec=float(obj["violation_seconds"]),
                ratio=float(spatial["overlap_ratio"]), spatial=bool(spatial["is_violation"]),
                inside=bool(spatial["is_base_inside"]), alert=bool(obj.get("is_new_alert", False)))


def run_clip(case, cfg, tracker, observer):
    fps = case["fps"]
    stride = cfg["performance"]["frame_skip"] + 1
    roi = ROIManager(case["roi"])
    assert roi.validate_resolution(case["width"], case["height"]) and roi.polygons
    tracker.reset()
    tracker.set_roi_polygons(roi.polygons)
    tracker.adapt_to_effective_fps(fps / stride)
    checker = build_checker_from_settings(cfg)
    verifier = build_verifier_from_settings(cfg, source_fps=fps / stride)
    cap = cv2.VideoCapture(case["video"])
    assert cap.isOpened() and abs(cap.get(cv2.CAP_PROP_FPS) - fps) < 0.001
    frames, events = [], []
    try:
        for index in range(case["frames"]):
            ok, frame = cap.read()
            assert ok and frame.shape[:2] == (case["height"], case["width"])
            if index % stride:
                continue
            observer.shape = frame.shape[:2]
            observer.raw = observer.byte = None
            tracked = tracker.track(frame)
            assert observer.raw is not None and observer.byte is not None
            verified = verifier.process_frame(tracked, checker, roi.polygons, current_timestamp=(index+1)/fps)
            rows = [track_data(obj) for obj in verified]
            frames.append(dict(f=index+1, t=index/fps, size=tracker.last_infer_imgsz,
                               clahe=tracker.last_lowlight_applied, crop=tracker.last_roi_crop,
                               raw=observer.raw, byte=observer.byte, tracks=rows))
            for row in rows:
                if row["alert"]:
                    assert row["id"] > 0 and not row["coast"]
                    events.append(dict(frame=index+1, t=index/fps, id=row["id"], box=row["b"]))
        assert not cap.read()[0]
    finally:
        cap.release()
    return frames, events, pipeline_metadata(tracker, checker, verifier, stride-1)


def main():
    cv2.setNumThreads(1)
    manifest = json.loads(read(PREVIOUS / "inputs.json"))
    old = json.loads(read(PREVIOUS / "ket_qua.json"))
    checksums = {f: digest(f) for f in old["sha256"]}
    for source in checksums:
        if source != "src/dashboard/web_app.py":
            assert checksums[source] == old["sha256"][source], source
    for case in manifest["cases"]:
        assert digest(case["video"]) == case["sha"] and digest(case["roi"]) == case["roi_sha"]
    raw = OUT / "runs"
    raw.mkdir(exist_ok=True)
    summary = dict(python=platform.python_version(), cv2=cv2.__version__, inputs=manifest["cases"],
                   versions={p: importlib.metadata.version(p) for p in ["ultralytics","onnxruntime","torch","numpy","scipy"]},
                   sha256=checksums, runs={})
    for mode in "AB":
        cfg = with_overrides(load_settings(), roi_crop=(mode=="B"))
        tracker = build_tracker_from_settings(cfg, effective_fps=8)
        observer = Observations(tracker.model)
        for case in manifest["cases"]:
            key = f"{case['scene']:02d}_{mode}"
            frames, events, meta = run_clip(case, cfg, tracker, observer)
            prev = old["runs"][key]
            assert events == prev["events"], (key, events)
            assert len(frames) == prev["matched_steps"]
            assert all((list(f["crop"]) if f["crop"] else None) == prev["crop"] for f in frames)
            save(raw / (key + ".json"), frames)
            summary["runs"][key] = dict(steps=len(frames), crop=prev["crop"], events=events,
                                         config=meta, agrees_with_13_4=True)
            print(key, len(frames), len(events), "events matched", flush=True)
    assert all(digest(f) == h for f,h in checksums.items())
    save(OUT / "run_summary.json", summary)


if __name__ == "__main__":
    main()