"""Kiểm tra phần cứng, ONNX CPU và bằng chứng dùng chung cho Pi 4."""
import math
from contextlib import closing
from pathlib import Path
import platform
import re
import struct
import subprocess

import cv2
import psutil

from utils.config_loader import resolve_model_path


def read_board_model():
    for filename in ("/proc/device-tree/model", "/sys/firmware/devicetree/base/model"):
        try:
            name = Path(filename).read_bytes().rstrip(b"\0").decode(errors="replace").strip()
            if name:
                return name
        except OSError:
            pass
    return ""


def is_raspberry_pi_host(board_model):
    """Chỉ Pi 4 Model B chạy Linux ARM64 và Python 64 bit được nhận nhãn Pi 4."""
    return bool(
        re.fullmatch(r"Raspberry Pi 4 Model B(?: Rev [\d.]+)?", board_model or "", re.I)
        and platform.system() == "Linux"
        and platform.machine().lower() in {"aarch64", "arm64"}
        and struct.calcsize("P") == 8
    )


def cpu_model(cfg):
    detector = cfg["detector"]
    path = resolve_model_path(cfg, requested_model=detector["onnx_path"])
    if Path(path).suffix.lower() != ".onnx" or detector["device"].lower() != "cpu":
        raise ValueError("Hồ sơ Pi 4 yêu cầu detector.onnx_path và device=cpu")
    return path


def cpu_providers(tracker):
    model = tracker.model.predictor.model
    session = getattr(getattr(model, "backend", model), "session", None)
    providers = session.get_providers() if session is not None else []
    if providers != ["CPUExecutionProvider"]:
        raise RuntimeError(f"Phiên ONNX không chạy riêng trên CPU: {providers}")
    return providers


def verify_records(db, expected):
    """Kiểm tra sau phép đo để I/O đọc lại không làm sai thông lượng."""
    with closing(db.get_connection()) as conn:
        wal = conn.execute("PRAGMA journal_mode").fetchone()[0]
        rows = conn.execute("SELECT id, raw_image_path, crop_image_path, full_image_path FROM violations").fetchall()
    if wal.lower() != "wal" or len(rows) != expected:
        raise RuntimeError(f"SQLite {wal}: có {len(rows)} hồ sơ, dự kiến {expected}")
    reference_images = 0
    for row in rows:
        paths = [row[key] for key in ("raw_image_path", "crop_image_path", "full_image_path")]
        images = [cv2.imread(p) if p else None for p in paths]
        if len(set(paths)) != 3 or any(img is None for img in images):
            raise RuntimeError(f"Bộ ảnh không đầy đủ hoặc không đọc được ở hồ sơ #{row['id']}")
        if not db.verify_evidence_integrity(row["id"])["valid"]:
            raise RuntimeError(f"SHA-256 không khớp ở hồ sơ #{row['id']}")
        # ReferenceViews adds a band below the annotated frame only.
        raw, _, annotated = images
        reference_images += int(annotated.shape[0] > raw.shape[0])
    return {"journal_mode": wal, "verified_records": len(rows), "decoded_images": len(rows) * 3,
            "reference_images": reference_images}


def vcgencmd(command):
    try:
        result = subprocess.run(["vcgencmd", command], capture_output=True, text=True,
                                timeout=1, check=True)
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def read_soc_temp_c():
    try:
        value = float(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000
        if math.isfinite(value):
            return round(value, 1)
    except (OSError, ValueError):
        pass
    match = re.fullmatch(r"temp=(-?\d+(?:\.\d+)?)'?C", vcgencmd("measure_temp"))
    return float(match[1]) if match else None


def read_throttled_hex():
    match = re.fullmatch(r"throttled=(0x[0-9a-fA-F]+)", vcgencmd("get_throttled"))
    return match[1] if match else None


class ResourceLog:
    """Mẫu theo thời gian thực. CPU toàn máy, RSS riêng của tiến trình."""
    def __init__(self, pi4):
        self.pi4 = pi4
        self.process = psutil.Process()
        self.samples = []
        psutil.cpu_percent(interval=None)  # Khởi tạo khoảng đo, bỏ giá trị đầu.
        self.take(0, 0, 0)

    def take(self, seconds, frames, calls, *, final=False):
        if self.samples and not final and seconds - self.samples[-1]["time_s"] < 5:
            return
        self.samples.append({
            "time_s": round(seconds, 3), "frames": frames, "inferences": calls,
            "cpu_percent": psutil.cpu_percent(interval=None) if self.samples else None,
            "rss_mib": round(self.process.memory_info().rss / 2**20, 2),
            "soc_temp_c": read_soc_temp_c() if self.pi4 else None,
            "throttled": read_throttled_hex() if self.pi4 else None,
        })

    def summary(self):
        rss = [s["rss_mib"] for s in self.samples]
        temps = [s["soc_temp_c"] for s in self.samples if s["soc_temp_c"] is not None]
        flags = [s["throttled"] for s in self.samples if s["throttled"] is not None]
        cpu = [s["cpu_percent"] for s in self.samples[1:]]
        durations = [b["time_s"] - a["time_s"] for a, b in zip(self.samples, self.samples[1:])]
        total = sum(durations)
        nonzero = any(int(f, 16) for f in flags)
        return {
            "cpu_percent_mean": round(sum(c * d for c, d in zip(cpu, durations)) / total, 2) if total else None,
            "cpu_percent_peak": max(cpu, default=None),
            "rss_start_mib": rss[0], "rss_peak_mib": max(rss), "rss_end_mib": rss[-1],
            "soc_temp_start_c": self.samples[0]["soc_temp_c"], "soc_temp_peak_c": max(temps, default=None),
            "soc_temp_end_c": self.samples[-1]["soc_temp_c"],
            "throttled_before": self.samples[0]["throttled"], "throttled_after": self.samples[-1]["throttled"],
            "throttled_nonzero": nonzero if nonzero or len(flags) == len(self.samples) else None,
            "samples": self.samples,
        }
