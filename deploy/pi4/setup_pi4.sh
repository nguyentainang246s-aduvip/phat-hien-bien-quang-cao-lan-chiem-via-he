#!/usr/bin/env bash
# ==============================================================================
# KỊCH BẢN CÀI ĐẶT TỰ ĐỘNG CHO RASPBERRY PI 4 (64-bit ARM64 / Raspberry Pi OS)
# Chạy từ thư mục gốc repo: bash deploy/pi4/setup_pi4.sh
# ==============================================================================
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_DIR"

echo "=================================================================="
echo "  CÀI ĐẶT HỆ THỐNG GIÁM SÁT VỈA HÈ (YOLO26n ONNX) - RASPBERRY PI 4"
echo "=================================================================="

ARCH="$(uname -m)"
echo "[1/5] Kiểm tra kiến trúc CPU: $ARCH"
if [[ "$ARCH" != "aarch64" && "$ARCH" != "arm64" ]]; then
    echo "[CẢNH BÁO] Hệ điều hành hiện tại không phải ARM64 (aarch64)."
    echo "           Trên Raspberry Pi 4, BẮT BUỘC cài Raspberry Pi OS 64-bit để có wheel onnxruntime & torch!"
fi

echo "[2/5] Cài đặt gói hệ thống tối thiểu qua apt..."
sudo apt-get update -y
sudo apt-get install -y --no-install-recommends \
    python3 python3-venv python3-pip python3-dev \
    libopenblas-dev libgeos-dev libglib2.0-0 ffmpeg v4l-utils

echo "[3/5] Tạo môi trường ảo .venv và cài thư viện tối ưu ARM64..."
if [[ ! -d ".venv" ]]; then
    python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install --upgrade pip setuptools wheel
pip install -r deploy/pi4/requirements-pi4.txt

echo "[4/5] Kiểm tra trọng số mô hình AI & YuNet Face Blur..."
for f in "models/best.onnx" "models/face_detection_yunet_2023mar.onnx" "configs/settings.yaml"; do
    if [[ ! -f "$f" ]]; then
        echo "[LỖI] Thiếu tệp bắt buộc: $f"
        exit 1
    fi
done

echo "[5/5] Kiểm thử khởi động nhanh (ONNX Runtime + YuNet + ROI + SQLite WAL)..."
.venv/bin/python -c "
import cv2, onnxruntime as ort, sys
sys.path.insert(0, 'src')
from evidence.saver import EvidenceSaver
print('  • OpenCV      :', cv2.__version__)
print('  • ONNXRuntime :', ort.__version__, '| Providers:', ort.get_available_providers())
saver = EvidenceSaver(base_dir='/tmp/pi4_sanity_ev', blur_faces=True)
assert saver._face_detector is not None, 'YuNet ONNX load failed!'
print('  • YuNet Face  : OK (cv2.FaceDetectorYN loaded)')
"

echo ""
echo "=================================================================="
echo "  [HOÀN TẤT] CÀI ĐẶT RASPBERRY PI 4 THÀNH CÔNG!"
echo "=================================================================="
echo "Các bước tiếp theo:"
echo "  1. Đo hiệu năng thật (FPS, CPU%, RAM, nhiệt độ SoC):"
echo "       .venv/bin/python deploy/pi4/benchmark_pi4.py"
echo "  2. Chạy thử giám sát headless trên video mẫu:"
echo "       .venv/bin/python main.py --mode monitor --source data/videos/videotesst2.mp4 --config configs/roi_videotesst2.json --onnx --imgsz 640 --skip-frames 11 --headless"
echo "  3. Cài đặt chạy tự động 24/7 khi bật nguồn (systemd):"
echo "       bash deploy/pi4/install_services.sh"
echo "=================================================================="
