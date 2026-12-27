"""Dùng chính Monitor đọc lại MP4. Thư mục mới, DB riêng, không cần tài khoản Web."""
import argparse
import contextlib
import csv
import hashlib
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
APP = HERE.parent / "01_HE_THONG"
SOURCE = HERE / "du_lieu/tinh_huong/doi_chieu.json"


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run(out, name, scene, profile):
    import main
    from database import ViolationDatabase
    from tracking import TemporalVerifier
    from evidence.recorder import EvidenceRecorder
    from roi.source import resolve_roi

    src = scene["source"]
    if digest(src["video"]) != src["sha"] or digest(resolve_roi(src["video"]).config_path) != src["roi_sha"]:
        raise ValueError(f"{name} không khớp video hoặc ROI, kiểm tra cả vùng tự vẽ trên máy.")
    folder = out / name / profile
    folder.mkdir(parents=True)
    replay = profile == "replay"
    db = folder.parent / ("monitor" if replay else profile) / "check.db"
    if replay and not db.is_file():
        raise FileNotFoundError(db)
    args = ["--mode", "monitor", "--source", src["video"], "--db", str(db),
            "--evidence-dir", str(folder / "images"), "--no-sync", "--headless",
            "--onnx", "--imgsz", "640", "--skip-frames", "11"]
    args += ["--roi-crop" if profile in ("monitor", "replay") else "--no-roi-crop",
             "--roi-recheck" if profile == "demo" else "--no-roi-recheck"]
    observations, saved = [], []
    process, record = TemporalVerifier.process_frame, EvidenceRecorder.record
    ticks = 0

    def collect(verifier, *a, **kw):
        nonlocal ticks
        result = process(verifier, *a, **kw)
        for obj in result:
            observations.append(dict(frame=1 + 12 * ticks, id=obj["track_id"], box=list(obj["box"]),
                conf=obj["conf"], overlap_pct=obj["spatial_res"]["overlap_pct"],
                coast=obj.get("is_coasted", False), moving=obj.get("is_moving", False),
                status=obj["temporal_status"], event=obj["is_new_alert"]))
        ticks += 1
        return result

    def watch(recorder, *a, **kw):
        ok = record(recorder, *a, **kw)
        saved.append((recorder.saved_count, recorder.duplicate_count, recorder.failed_count))
        return ok

    with (folder / "journal.txt").open("w", encoding="utf8") as log:
        with contextlib.redirect_stdout(log), patch.object(TemporalVerifier, "process_frame", collect), \
                patch.object(EvidenceRecorder, "record", watch):
            main.main(args)
    database = ViolationDatabase(str(db))
    rows = database.get_violations()
    verified = 0
    for row in rows:
        result = database.verify_evidence_integrity(row["id"])
        if result["valid"] and set(result["layers"]) == {"raw", "full", "crop"}:
            verified += 3
    target = scene["monitor" if replay else profile]
    count = target["alerts"]
    sums = saved[-1] if saved else (0, 0, 0)
    expected = (0, count, 0) if replay else (count, 0, 0)
    ok = (ticks * 12 == src["frames"] and verified == 3 * count and len(rows) == count
          and sums == expected and observations == target["objects"])
    (folder / "observations.json").write_text(json.dumps(observations, ensure_ascii=False), encoding="utf8")
    return [name, profile, ticks, sum(int(v["event"]) for v in observations), *sums, verified, ok]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Thư mục mới để lưu kết quả")
    parser.add_argument("--scene", help="Chỉ chạy một cảnh, ví dụ S03")
    args = parser.parse_args()
    out = args.output.resolve()
    spec = json.loads(SOURCE.read_text(encoding="utf8"))
    scenes = spec["scenes"]
    if args.scene:
        if args.scene not in scenes:
            parser.error("Chọn S01 đến S07")
        scenes = {args.scene: scenes[args.scene]}
    if out.exists():
        parser.error("Thư mục kết quả đã tồn tại. Chọn thư mục mới để giữ nguyên dữ liệu.")
    for key, value in json.loads((HERE / "khoa.json").read_text(encoding="utf8"))["files"].items():
        if digest(APP / key) != value:
            raise ValueError(f"Sai mã băm tệp {key}")
    os.environ.update(YOLO_OFFLINE="true", YOLO_AUTOINSTALL="false", MPLBACKEND="Agg")
    sys.path[:0] = [str(APP), str(APP / "src")]
    os.chdir(APP)
    out.mkdir(parents=True, exist_ok=False)
    passed = True
    with (out / "kiem_tra.csv").open("x", encoding="utf-8-sig", newline="") as log:
        writer = csv.writer(log)
        writer.writerow(["Cảnh", "Chế độ", "Lượt AI", "Cảnh báo", "Mới", "Trùng", "Lỗi", "Ảnh khớp", "Khớp vết"])
        for name, scene in scenes.items():
            for profile in ("monitor", "replay", "full", "demo"):
                result = run(out, name, scene, profile)
                writer.writerow(result)
                log.flush()
                print(*result, flush=True)
                passed &= result[-1]
    if not passed:
        raise SystemExit("Có sai khác, đối chiếu observations.json và journal.txt trước khi diễn giải.")


if __name__ == "__main__":
    main()
