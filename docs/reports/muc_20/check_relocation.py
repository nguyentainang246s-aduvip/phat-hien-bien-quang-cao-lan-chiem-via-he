"""Mục 20.5. Đối chiếu quỹ đạo giả lập, hồ sơ SQLite và sự kiện trên 13 clip AI."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

from check import ROOT, relocate, sample_pairs


def replay(cfg):
    from evaluation.evaluate_videos import evaluate_single_video
    from utils.config_loader import with_overrides

    preset = json.loads((ROOT / "docs/reports/muc_18/preset/monitor.json").read_text(encoding="utf8"))
    edge = {item["video"] for item in preset["inputs"]}
    rows = {}
    for video, roi in sample_pairs().items():
        crop = video in edge
        skip = cfg["performance"]["pi4_frame_skip" if crop else "frame_skip"]
        settings = with_overrides(cfg, skip_frames=skip, roi_crop=crop)
        diagnostics = {}
        result = evaluate_single_video(video, roi, cfg=settings, crop_dir=None, diagnostics=diagnostics)
        if not result["video_timing"]["frame_count_verified"]:
            raise RuntimeError(video)
        rows[Path(video).name] = dict(
            frames=result["total_frames"], skip=skip, cropped=diagnostics["roi_crop_count"],
            alerts=diagnostics["alerts"], confirmed_tracks=result["confirmed_count"],
        )
    if len(rows) != 13:
        raise RuntimeError("Thiếu clip đối chứng")
    return rows


def record_route(cfg, folder):
    """A → B → A trong 80 giây, giữ một ID. Sau cooldown kiểm tra trùng tại SQLite."""
    import numpy as np
    from database import ViolationDatabase
    from evidence import EvidenceSaver
    from evidence.recorder import EvidenceRecorder
    from utils import build_checker_from_settings, build_verifier_from_settings

    db = ViolationDatabase(str(folder / "probe.db"))
    recorder = EvidenceRecorder(db, EvidenceSaver(str(folder / "ev")), "test_205")
    verifier = build_verifier_from_settings(cfg, source_fps=8)
    checker = build_checker_from_settings(cfg)
    roi = [[[0, 0], [639, 0], [639, 239], [0, 239]]]
    events = []
    for i in range(641):
        x = 50 + 12 * (min(25, max(0, i - 48)) - min(25, max(0, i - 528)))
        obj = dict(track_id=7, conf=.96, box=(x, 30, x + 100, 175))
        result, = verifier.process_frame([obj], checker, roi, current_timestamp=i / 8, defer_alerts=True)
        if result["is_new_alert"]:
            frame = np.full((240, 640, 3), 100, np.uint8)
            frame[30:175, x:x + 100] = 220
            delivered = recorder.record(result, frame)
            verifier.finish_alert(7, delivered)
            events.append(dict(t=i / 8, x=x, saved=recorder.saved_count, duplicates=recorder.duplicate_count))
    cases = db.get_violations()
    checks = [db.verify_evidence_integrity(row["id"]) for row in cases]
    return dict(events=events, pending=sum(row["status"] == "pending" for row in cases),
                boxes=sorted([row["bbox_x1"] for row in cases]),
                jpegs=len(list(folder.rglob("*.jpg"))), unresolved=verifier.unresolved_alerts,
                verified={k: sum(v["layers"][k]["valid"] for v in checks) for k in ("full", "raw", "crop")})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Hãy chọn tệp đầu ra mới")
    with tempfile.TemporaryDirectory(prefix="datn205_") as d, contextlib.chdir(ROOT):
        folder = Path(d).resolve()
        with patch.dict(os.environ, YOLO_CONFIG_DIR=str(folder / "yolo"), YOLO_OFFLINE="true",
                        YOLO_AUTOINSTALL="false"), contextlib.redirect_stdout(sys.stderr):
            from utils import load_settings
            cfg = load_settings()
            result = dict(
                verifier_sha256=hashlib.sha256(Path("src/tracking/verifier.py").read_bytes()).hexdigest(),
                same_id=relocate(cfg, False), new_id=relocate(cfg, True),
                sqlite=record_route(cfg, folder), clips=replay(cfg),
            )
    with args.out.open("x", encoding="utf8", newline="\n") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
