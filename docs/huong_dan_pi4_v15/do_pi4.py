"""DATN20224083 • Pi 4 • Chạy từ thư mục có tệp này. Không sửa mã hoặc YAML."""
import csv
import hashlib
import json
import os
import platform
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
os.environ.update(YOLO_OFFLINE="true", YOLO_AUTOINSTALL="false", MPLBACKEND="Agg",
                  PYTHONUNBUFFERED="1", PYTHONDONTWRITEBYTECODE="1")
V1 = ["--video", "data/videos/video test.mp4", "--roi", "configs/roi_video_test_version_b.json"]


def check_files():
    for line in Path("SHA256SUMS").read_text("utf8").splitlines():
        expected, name = line.split("  ", 1)
        if hashlib.sha256(Path(name).read_bytes()).hexdigest() != expected:
            raise RuntimeError("Sai SHA-256: "+name)


def job(folder, enabled, args):
    # Mỗi lượt chạy trong tiến trình riêng, cùng cài đặt và cùng giới hạn tài nguyên.
    from deploy.pi4 import benchmark_pi4 as bench
    from utils.config_loader import with_overrides
    cfg = bench.load_settings()
    if cfg["enhancements"]["roi_crop"]["enabled"] or cfg["enhancements"]["roi_recheck"]["enabled"]:
        raise RuntimeError("Cần dùng đúng YAML mặc định")
    if enabled:
        bench.load_settings = lambda: with_overrides(cfg, roi_crop=False, roi_recheck=True)
    original = bench.build_tracker_from_settings
    used = []

    def observe(*a, **kw):
        obj = original(*a, **kw)
        used.append(obj)
        return obj

    bench.build_tracker_from_settings = observe
    rc = bench.main([*args, "--out-dir", folder])
    tracker, = used
    data = dict(roi_recheck_requested=enabled, roi_recheck_calls=tracker.roi_recheck_calls,
                roi_recheck_failed=tracker.roi_recheck_failed, args=args)
    (Path(folder)/"roi.json").write_text(json.dumps(data, indent=2), encoding="utf8")
    if data["roi_recheck_failed"]:
        raise RuntimeError("Lỗi suy luận phụ")
    return rc


def run(stage):
    check_files()
    if stage != "dry":
        model = Path("/proc/device-tree/model")
        if (not model.exists() or not model.read_bytes().startswith(b"Raspberry Pi 4 Model B")
                or platform.machine().lower() not in ("aarch64", "arm64") or sys.maxsize <= 2**32):
            raise RuntimeError("Cần Raspberry Pi 4 Model B, Linux ARM64, Python 64 bit.")
    plans = []
    profiles = ["pi4", "standard", "highres"]
    if stage in ("ngan", "dry"):
        for i in range(1 if stage == "dry" else 3):
            for prof in profiles[i:]+profiles[:i]:
                plans.append((f"{i+1}_{prof}", False, ["--profile", prof, "--max-frames", "240"]))
        for enabled in (False, True):
            plans.append(("video1_"+("on" if enabled else "off"), enabled,
                          ["--profile","pi4","--max-frames","240",*V1]))
    if stage in ("ben", "dry"):
        for enabled in (False, True):
            plans.append(("paced_"+("on" if enabled else "off"), enabled,
                          ["--profile","pi4","--duration-seconds","300" if stage == "ben" else "5",*V1]))
    base = Path("ket_qua")/(stage+"_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    base.mkdir(parents=True)
    output = base.with_suffix(".zip")
    print("Thư mục kết quả:", base, flush=True)
    status = "CHUA_XONG"
    rows = []
    try:
        (base/"PHIEN_BAN.txt").write_bytes(Path("PHIEN_BAN.txt").read_bytes())
        (base/"SHA256SUMS").write_bytes(Path("SHA256SUMS").read_bytes())
        with (base/"packages.txt").open("w", encoding="utf8") as fp:
            from importlib.metadata import PackageNotFoundError, version
            for line in Path("deploy/pi4/requirements-pi4.txt").read_text("utf8").splitlines():
                if "==" not in line:
                    continue
                name = line.split("==")[0]
                try:
                    print(name+"=="+version(name), file=fp)
                except PackageNotFoundError:
                    print(name+": unavailable", file=fp)
        with (base/"check.log").open("w", encoding="utf8") as fp:
            subprocess.run([sys.executable, "deploy/pi4/run_pi4.py", "check"], stdout=fp,
                           stderr=subprocess.STDOUT, check=True)
        for i, (label, enabled, args) in enumerate(plans,1):
            directory = base/label
            directory.mkdir()
            print(f"[{i}/{len(plans)}] {label} ...", flush=True)
            with (directory/"run.log").open("w",encoding="utf8") as fp:
                subprocess.run([sys.executable, __file__, "_job", str(directory), str(int(enabled)), *args],
                               stdout=fp, stderr=subprocess.STDOUT, check=True)
            report = json.loads((directory/"pi4_hardware_benchmark.json").read_text("utf8"))
            roi = json.loads((directory/"roi.json").read_text("utf8"))
            p, = report["profiles"]
            if stage != "dry" and report["label"] != "MEASURED_ON_PI4":
                raise RuntimeError("Thiết bị không nhận đúng Pi 4")
            if p["configuration"]["roi_recheck_enabled"] != enabled or p["providers"] != ["CPUExecutionProvider"]:
                raise RuntimeError("Sai cấu hình ROI hoặc CPU")
            if p["save_failures"] or p["verified_records"] != p["confirmed_alerts_saved"] or \
                    p["decoded_images"] != p["verified_records"]*3:
                raise RuntimeError("Kiểm tra hồ sơ thất bại")
            fields = ("imgsz frame_skip frames_processed inference_count actual_infer_hz target_infer_hz "
                      "first_infer_ms infer_latency_p50_ms infer_latency_p95_ms meets_file_rate "
                      "cpu_percent_mean rss_peak_mib soc_temp_peak_c throttled_nonzero "
                      "verified_records decoded_images save_failures").split()
            rows.append(dict(job=label, host=report["label"], roi_on=enabled, calls=roi["roi_recheck_calls"],
                             **{k:"NA" if p[k] is None else p[k] for k in fields}))
            print("Hz", p["actual_infer_hz"], "p95 (ms)", p["infer_latency_p95_ms"],
                  "theo kịp", p["meets_file_rate"], "lượt ROI", roi["roi_recheck_calls"], flush=True)
            if enabled and not roi["roi_recheck_calls"]:
                print("Lưu ý: chưa có lượt gọi ROI thực tế.")
            if p["throttled_nonzero"] is not False:
                print("Kiểm tra cờ nguồn/nhiệt trong JSON:", p["throttled_nonzero"])
        check_files()
        status = "DA_DO_XONG" if stage != "dry" else "DRY_RUN_ONLY"
    finally:
        if rows:
            with (base/"tong_hop.csv").open("w",encoding="utf-8-sig",newline="") as f:
                writer = csv.DictWriter(f,fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
        (base/"trang_thai.txt").write_text(f"{status} {len(rows)}/{len(plans)}\n",encoding="utf8")
        with zipfile.ZipFile(output,"x",zipfile.ZIP_DEFLATED) as archive:
            for f in base.rglob("*"):
                if f.is_file():
                    archive.write(f, f.relative_to(base.parent))
        print(status, output, flush=True)


if __name__ == "__main__":
    if len(sys.argv) >= 5 and sys.argv[1] == "_job":
        sys.exit(job(sys.argv[2], bool(int(sys.argv[3])), sys.argv[4:]))
    if len(sys.argv) != 2 or sys.argv[1] not in ("ngan","ben","dry"):
        sys.exit("Chọn: .venv/bin/python do_pi4.py ngan | ben")
    run(sys.argv[1])
