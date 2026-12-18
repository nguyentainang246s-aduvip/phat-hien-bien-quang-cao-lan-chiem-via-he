"""Kiểm tra môi trường Python Windows của DATN20224083, không tự cài gói."""
import argparse
from importlib import import_module, metadata
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
PROFILES = {"demo": "requirements.txt", "test": "requirements-test.txt",
            "data": "requirements-data.txt"}
OPENCV = ("opencv-python", "opencv-python-headless", "opencv-contrib-python",
          "opencv-contrib-python-headless")
MODULES = {"pillow": "PIL", "pyyaml": "yaml", **dict.fromkeys(OPENCV, "cv2")}


def read_pins(path, parents=()):
    """Đọc hai dạng dòng dùng trong bộ cài, kể cả khi pip chưa hoạt động."""
    path = path.resolve()
    if path in parents:
        raise ValueError(f"Tham chiếu vòng tại {path.name}")
    pins = {}
    for index, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = line.partition("#")[0].strip()
        if not line:
            continue
        if line.startswith("-r "):
            entries = read_pins(path.parent / line[3:].strip(), parents + (path,))
        elif match := re.fullmatch(r"([\w.-]+)==([\w.+-]+)", line):
            entries = {re.sub(r"[-_.]+", "-", match[1]).lower(): match[2]}
        else:
            raise ValueError(f"{path.name} dòng {index} cần tên==phiên_bản hoặc -r tệp")
        for name, version in entries.items():
            if name in pins and pins[name] != version:
                raise ValueError(f"Hai phiên bản khác nhau của {name} trong {path.name}")
            pins[name] = version
    return pins


def installed(name):
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def check_packages(pins):
    errors = []
    variants = [name for name in OPENCV if installed(name)]
    if len(variants) > 1:
        errors.append("Nhiều gói cùng cung cấp cv2: " + ", ".join(variants))
    for name, expected in pins.items():
        actual = installed(name)
        if actual != expected:
            errors.append(f"{name} cần {expected}, hiện có {actual or 'chưa cài'}")
            continue
        try:
            module = import_module(MODULES.get(name, name))
            if name == "onnxruntime" and "CPUExecutionProvider" not in module.get_available_providers():
                errors.append("ONNX Runtime thiếu CPUExecutionProvider")
            elif name == "roboflow" and not hasattr(module, "Roboflow"):
                errors.append("Thiếu lớp Roboflow dùng để tải dữ liệu")
        except Exception as exc:
            errors.append(f"Không nạp được {name} ({type(exc).__name__}): {exc}")
    return errors


def verify_environment(profile="demo"):
    print(f"Python {sys.version.split()[0]} | {sys.executable} | {profile}")
    errors = []
    if sys.prefix == sys.base_prefix and not hasattr(sys, "real_prefix"):
        errors.append("Cần gọi Python trong môi trường ảo của bộ cài đã chọn.")
    if sys.maxsize <= 2**32:
        errors.append("Cần Python 64 bit.")
    if sys.version_info[:2] != (3, 12):
        print("[LƯU Ý] Bộ cài Windows đã được kiểm tra với Python 3.12.")
    try:
        pins = read_pins(ROOT / PROFILES[profile])
        if not pins:
            raise ValueError("Danh sách phụ thuộc trống")
        errors.extend(check_packages(pins))
        print(f"Đã đối chiếu {len(pins)} gói trong {PROFILES[profile]}.")
    except (OSError, ValueError) as exc:
        errors.append(str(exc))
    if profile == "test" and not shutil.which("node"):
        errors.append("Cần Node.js trên PATH để chạy đủ kiểm thử JavaScript.")
    try:
        result = subprocess.run([sys.executable, "-B", "-m", "pip", "check"],
                                capture_output=True, text=True, errors="replace", timeout=60)
        if result.returncode:
            errors.append("pip check thất bại\n" + (result.stdout + result.stderr).strip())
    except (OSError, subprocess.TimeoutExpired) as exc:
        errors.append(f"Không chạy được pip check: {exc}")
    for error in errors:
        print(f"[LỖI] {error}")
    if errors:
        print(f"Kiểm tra lại môi trường dành cho {PROFILES[profile]}. Xem README mục 2.")
        return False
    print("[OK] Đủ gói, nạp được các thư viện và pip check đạt.")
    return True


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    os.environ.update(YOLO_AUTOINSTALL="false", YOLO_OFFLINE="true", PIP_DISABLE_PIP_VERSION_CHECK="1")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=PROFILES, default="demo")
    sys.exit(0 if verify_environment(parser.parse_args().profile) else 1)
