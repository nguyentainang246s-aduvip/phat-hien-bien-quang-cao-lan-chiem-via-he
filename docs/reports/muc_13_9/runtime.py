"""Đo bộ phát hiện trong ObjectTracker, lấy hộp trước ByteTrack, tránh nối ID giữa các ảnh."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform

from measure import DATA, SIZES, MODES, load_settings, manifest, paths, save, sha
from utils.config_loader import build_tracker_from_settings
import cv2
import numpy as np
import torch

WARMUP = 5


def cpu_name():
    if os.name == "nt":
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    return platform.processor() or platform.machine()


class Probe:
    def __init__(self, mode, cfg, model):
        self.mode = mode
        self.tracker = build_tracker_from_settings(cfg, model_path=str(model))
        assert not self.tracker.enable_roi_crop and self.tracker.device == "cpu"
        if mode == "pt_e2e":
            # Riêng đối chứng trong RAM. Giữ nguyên chế độ mặc định của hai mô hình gốc.
            self.tracker.model.overrides["nms"] = False
        self.handle = None
        self.tracker.model.add_callback("on_predict_start", self.install)
        self.tracker.model.add_callback("on_predict_postprocess_end", self.capture)

    def install(self, predictor):
        if self.handle is None:
            self.handle = predictor.model.register_forward_pre_hook(self.keep_input)

    def keep_input(self, model, args):
        self.tensor = args[0]

    def capture(self, predictor):
        # Callback đăng ký trước khi model.track thêm callback của ByteTrack.
        result, = predictor.results
        assert not result.boxes.is_track and self.boxes is None
        self.boxes = result.boxes.data.cpu().numpy().copy()

    def run(self, frame, size):
        t = self.tracker
        t.reset()
        self.tensor = self.boxes = None
        t.track(frame, imgsz=size)
        p = t.model.predictor
        assert p.model.end2end == (self.mode != "pt")
        assert t.last_infer_imgsz == size and p.args.iou == 0.5 and p.args.conf == 0.08
        assert tuple(self.tensor.shape[:2]) == (1, 3) and max(self.tensor.shape[2:]) == size
        assert self.boxes.shape[1] == 6 and (self.boxes[:, 5] == 0).all()
        x = self.tensor.cpu().contiguous().numpy()
        return dict(hw=list(frame.shape[:2]), shape="x".join(map(str, x.shape[2:])),
                    tensor_sha256=hashlib.sha256(x).hexdigest(), clahe=t.last_lowlight_applied,
                    preds=self.boxes[:, :5].tolist(), ms=dict(p.results[0].speed))


def timing(records):
    ms = np.array([r["ms"]["inference"] for r in records.values()])
    assert np.all(np.isfinite(ms)) and (ms > 0).all()
    return dict(n=len(ms), mean_ms=float(ms.mean()), p50_ms=float(np.median(ms)),
                p95_ms=float(np.percentile(ms, 95)), images_per_second=float(1000 / ms.mean()))


def main(out):
    before = manifest()
    cfg = load_settings()
    root = out / "runtime"
    root.mkdir(parents=True, exist_ok=True)
    files = sorted((DATA / "valid/images").glob("*.jpg"))
    assert len(files) == 257
    probes = {k: Probe(k, cfg, model) for k, model in paths().items()}
    info = dict(manifest=before, cpu=cpu_name(), logical_cpus=os.cpu_count(), warmup=WARMUP,
                conf=0.08, iou=0.5, results={})
    for size in SIZES:
        records = {k: {} for k in MODES}
        for path in files[:WARMUP]:
            frame = cv2.imread(str(path))
            for probe in probes.values():
                probe.run(frame, size)
        print("Warmed up", size, flush=True)
        for i, path in enumerate(files):
            frame = cv2.imread(str(path))
            shift = i % len(MODES)
            for k in MODES[shift:] + MODES[:shift]:
                records[k][path.name] = probes[k].run(frame, size)
            for key in ("shape", "tensor_sha256", "clahe"):
                assert len({records[k][path.name][key] for k in MODES}) == 1
        items = records["onnx"]
        stats = dict(shapes=dict(Counter(r["shape"] for r in items.values())),
                     clahe=sum(r["clahe"] for r in items.values()),
                     inputs_sha256=hashlib.sha256(json.dumps(
                         {n: r["tensor_sha256"] for n, r in items.items()}, sort_keys=True).encode()).hexdigest(),
                     speed={}, files={})
        for k, rows in records.items():
            file = root / f"{k}_{size}.json"
            save(file, rows)
            stats["speed"][k] = timing(rows)
            stats["files"][k] = sha(file)
        info["results"][size] = stats
        print(size, stats, flush=True)
    session = probes["onnx"].tracker.model.predictor.model.session
    assert session.get_providers() == ["CPUExecutionProvider"]
    info.update(torch_threads=torch.get_num_threads(), ort_providers=session.get_providers(),
                ort_intra_threads=session.get_session_options().intra_op_num_threads,
                ort_inter_threads=session.get_session_options().inter_op_num_threads)
    assert before == manifest()
    save(out / "runtime.json", info)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    main(parser.parse_args().out)
