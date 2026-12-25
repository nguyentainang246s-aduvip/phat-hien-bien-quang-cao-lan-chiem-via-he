#!/usr/bin/env bash
# Chạy từ bản sao dự án trên Pi 4. Không cài gói nếu sai môi trường đích.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."

if [[ $(uname -s) != Linux || ! $(uname -m) =~ ^(aarch64|arm64)$ ]] ||
    [[ $(getconf LONG_BIT) != 64 || ! -r /proc/device-tree/model ]] ||
    ! grep -aqE '^Raspberry Pi 4 Model B( |$)' /proc/device-tree/model; then
    echo "Cần Raspberry Pi 4 Model B chạy Linux ARM64 64 bit." >&2
    exit 1
fi

for file in configs/settings.yaml configs/bytetrack_custom.yaml configs/roi_videotesst2.json models/best.onnx \
            data/videos/videotesst2.mp4 src/dashboard/dashboard.css src/dashboard/review.js; do
    [[ -s $file ]] || { echo "Thiếu tệp $file" >&2; exit 1; }
done
sudo apt-get update
sudo apt-get install -y --no-install-recommends python3 python3-venv python3-pip \
    libopenblas0 libglib2.0-0 ffmpeg
if [[ -d .venv && ! -x .venv/bin/python ]]; then
    echo "Thư mục .venv không dùng được trên Linux. Dùng bản sao không kèm .venv cũ." >&2
    exit 1
fi
if [[ ! -x .venv/bin/python ]]; then
    python3 -m venv .venv
fi
py=.venv/bin/python
"$py" -c 'import sys; sys.exit(0 if sys.maxsize > 2**32 and sys.version_info >= (3, 11) else "Cần Python 64 bit từ 3.11")'
"$py" -m pip install --upgrade pip
"$py" -m pip install --only-binary=:all: -r deploy/pi4/requirements-pi4.txt
"$py" -m pip check
"$py" - <<'PY'
from importlib.metadata import distributions
names = {d.name.lower().replace("_", "-") for d in distributions() if d.name}
if names & {"ultralytics", "opencv-python", "opencv-contrib-python", "opencv-contrib-python-headless"}:
    raise SystemExit("Có nhiều gói cùng cung cấp cv2 hoặc ultralytics. Dùng môi trường ảo sạch.")
PY
export YOLO_OFFLINE=true YOLO_AUTOINSTALL=false
"$py" deploy/pi4/run_pi4.py check
echo "Đã kiểm tra ONNX CPU, ROI, Dashboard, SQLite WAL, ba ảnh và SHA-256."
echo "Đo thử bằng .venv/bin/python deploy/pi4/benchmark_pi4.py"
