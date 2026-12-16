"""Chạy main.main cho 7 clip × 2 chế độ. Chỉ thêm bộ đếm và callback quan sát."""
import argparse
import csv
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import sys
from time import perf_counter
from unittest.mock import patch

os.environ.setdefault("YOLO_OFFLINE", "true")
os.environ.setdefault("YOLO_AUTOINSTALL", "false")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REF = HERE.parent / "muc_13_5"
LAST = HERE.parent / "muc_13_6"
sys.path[:0] = [str(ROOT), str(ROOT/"src"), str(REF)]

import cv2
import main as app
import utils
from camera import StreamReader
from evidence.recorder import EvidenceRecorder
from roi import ROIManager
from run_ab import Observations, digest, track_data
from tracking import TemporalVerifier


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf8")


def csv_file(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v
                             for k, v in row.items()})


def inputs():
    manifest = read_json(HERE.parent/"muc_13_4/inputs.json")
    assert manifest["source_type"] == "AI_GENERATED"
    cases = manifest["cases"]
    assert [c["scene"] for c in cases] == list(range(1, 8))
    for c in cases:
        assert digest(c["video"]) == c["sha"] and digest(c["roi"]) == c["roi_sha"]
        roi = ROIManager(c["roi"])
        assert roi.camera_id == Path(c["video"]).stem and roi.has_resolution
        assert roi.validate_resolution(c["width"], c["height"]) and roi.polygons
        cap = cv2.VideoCapture(c["video"])
        try:
            assert cap.isOpened() and int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) == c["frames"]
            assert abs(cap.get(cv2.CAP_PROP_FPS)-c["fps"]) < 0.001
        finally:
            cap.release()
        c.update(camera=roi.camera_id, polygons=roi.polygons)
    assert len({c["camera"] for c in cases}) == len(cases)
    return cases


def sources():
    keys = list(read_json(LAST/"ket_qua.json")["sha256"])
    keys += ["src/camera/stream_reader.py", "src/database/db.py", "src/evidence/recorder.py",
             "src/evidence/saver.py", "src/utils/visualizer.py", "docs/reports/muc_13_5/references.json",
             "docs/reports/muc_13_4/anchors.json", "docs/reports/muc_13_6/canh_bao.csv"]
    return {k: digest(k) for k in keys}


def run(case, mode, out, *, skip=None, monitor_args=None):
    key = f"{case['scene']:02d}_{mode}"
    dest = out / mode
    trace, deliveries = [], []
    predicted_crop = read_json(REF/"run_summary.json")["runs"][key]["crop"]
    original_read, original_build = StreamReader.read, utils.build_tracker_from_settings
    original_process, original_record = TemporalVerifier.process_frame, EvidenceRecorder.record
    cnt, clock, tracker, observer = 0, {}, None, None

    def read(reader):
        nonlocal cnt
        clock.setdefault("start", perf_counter())
        ok, frame = original_read(reader)
        if ok:
            cnt += 1
            assert frame.shape[:2] == (case["height"], case["width"])
            assert not reader.discontinuity and not reader.looped
        else:
            clock.update(end=perf_counter(), eof=reader.status == "eof")
        return ok, frame

    def build(*args, **kwargs):
        nonlocal tracker, observer
        tracker = original_build(*args, **kwargs)
        assert Path(tracker.model_path).resolve() == Path("models/best.onnx").resolve()
        assert tracker.device == "cpu"
        observer = Observations(tracker.model)
        observer.shape = (case["height"], case["width"])
        return tracker

    def process(verifier, *args, **kwargs):
        verified = original_process(verifier, *args, **kwargs)
        assert kwargs["defer_alerts"] and abs(kwargs["current_timestamp"] - cnt/case["fps"]) < 1e-6
        assert observer.raw is not None and observer.byte is not None
        crop = list(tracker.last_roi_crop) if tracker.last_roi_crop else None
        assert crop == predicted_crop
        trace.append(dict(f=cnt, t=(cnt-1)/case["fps"], size=tracker.last_infer_imgsz,
                          clahe=tracker.last_lowlight_applied, crop=crop, raw=observer.raw,
                          byte=observer.byte, tracks=[track_data(x) for x in verified]))
        observer.raw = observer.byte = None
        return verified

    def record(recorder, item, *args, **kwargs):
        assert not recorder.force_save and recorder.camera_id == case["camera"]
        saved, duplicates = recorder.saved_count, recorder.duplicate_count
        delivered = original_record(recorder, item, *args, **kwargs)
        deliveries.append(dict(f=cnt, track=int(item["track_id"]), delivered=bool(delivered),
                               saved=recorder.saved_count-saved, duplicate=recorder.duplicate_count-duplicates))
        return delivered

    if monitor_args is None:
        monitor_args = ["--onnx", "--no-sync", "--roi-crop" if mode == "B" else "--no-roi-crop"]
        if skip is not None:
            monitor_args.extend(["--skip-frames", str(skip)])
    params = ["--mode", "monitor", "--source", case["video"], "--config", case["roi"],
              "--headless", *monitor_args,
              "--db", str(dest / "events.db"), "--evidence-dir", str(dest / "evidence")]
    start = perf_counter()
    with patch.object(StreamReader, "read", read), patch.object(utils, "build_tracker_from_settings", build), \
         patch.object(TemporalVerifier, "process_frame", process), patch.object(EvidenceRecorder, "record", record):
        app.main(params)
    total = perf_counter()-start
    elapsed = clock["end"]-clock["start"]
    assert clock["eof"] and cnt == case["frames"]
    stride = 3 if skip is None else skip + 1
    assert [f["f"] for f in trace] == list(range(1, cnt+1, stride))
    assert [(d["f"], d["track"]) for d in deliveries] == [
        (f["f"], x["id"]) for f in trace for x in f["tracks"] if x["alert"]]
    save(out/"traces"/(key+".json"), trace)
    return dict(frames=cnt, steps=len(trace), loop_s=elapsed, total_s=total, fps=cnt/elapsed,
                steps_s=len(trace)/elapsed, at960=sum(f["size"] == 960 for f in trace),
                clahe=sum(f["clahe"] for f in trace), crop=predicted_crop, deliveries=deliveries,
                trace_sha256=digest(out/"traces"/(key+".json")))


def main(out):
    assert Path.cwd().resolve() == ROOT
    cv2.setNumThreads(1)
    cfg = utils.load_settings()
    assert cfg["performance"]["frame_skip"] == 2 and cfg["performance"]["use_onnx"]
    cases, hashes = inputs(), sources()
    for name in ("A", "B", "traces"):
        if (out/name).exists():
            raise FileExistsError(f"Chọn thư mục kết quả mới để tách hồ sơ cũ: {out/name}")
    for name in ("A", "B", "traces"):
        (out/name).mkdir(parents=True)
    info = dict(inputs=cases, source_type="AI_GENERATED", sha256=hashes, python=platform.python_version(),
                packages={k: importlib.metadata.version(k) for k in ("ultralytics","onnxruntime","numpy")},
                opencv=cv2.__version__, runs={})
    for case in cases:
        for mode in ("AB" if case["scene"] % 2 else "BA"):
            key = f"{case['scene']:02d}_{mode}"
            info["runs"][key] = r = run(case, mode, out)
            save(out/"monitor.json", info)
            print("RESULT", key, r["steps"], round(r["fps"], 2), len(r["deliveries"]), flush=True)
    assert inputs() == cases and sources() == hashes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    main(parser.parse_args().out.resolve())
