#!/usr/bin/env bash
# ==============================================================================
# CÀI ĐẶT DỊCH VỤ SYSTEMD CHẠY 24/7 TRÊN RASPBERRY PI 4
# Cách dùng:
#   bash deploy/pi4/install_services.sh [CAMERA_SOURCE] [ROI_CONFIG]
# Ví dụ với camera RTSP thật:
#   bash deploy/pi4/install_services.sh "rtsp://admin:pass@192.168.1.10:554/stream1" "configs/roi_cam1.json"
# ==============================================================================
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
RUN_USER="${SUDO_USER:-$USER}"
CAM_SRC="${1:-$REPO_DIR/data/videos/videotesst2.mp4}"
ROI_CFG="${2:-$REPO_DIR/configs/roi_videotesst2.json}"

render_unit() {
    local src_tpl="$1"
    local dst_unit="$2"
    sed \
        -e "s|__USER__|$RUN_USER|g" \
        -e "s|__WORKDIR__|$REPO_DIR|g" \
        -e "s|__CAMERA_SOURCE__|$CAM_SRC|g" \
        -e "s|__ROI_CONFIG__|$ROI_CFG|g" \
        "$src_tpl" | sudo tee "$dst_unit" > /dev/null
}

echo "[1/3] Tạo systemd unit cho Monitor và Web Dashboard..."
render_unit "$REPO_DIR/deploy/pi4/surveillance-monitor.service" "/etc/systemd/system/surveillance-monitor.service"
render_unit "$REPO_DIR/deploy/pi4/surveillance-dashboard.service" "/etc/systemd/system/surveillance-dashboard.service"

echo "[2/3] Nạp lại cấu hình systemd và bật tự khởi động cùng hệ thống..."
sudo systemctl daemon-reload
sudo systemctl enable surveillance-monitor.service surveillance-dashboard.service

echo "[3/3] Khởi động dịch vụ..."
sudo systemctl restart surveillance-monitor.service surveillance-dashboard.service
sudo systemctl --no-pager status surveillance-monitor.service surveillance-dashboard.service || true

echo ""
echo "[OK] Đã cài đặt dịch vụ 24/7 thành công!"
echo "  • Xem log Monitor   : journalctl -u surveillance-monitor -f"
echo "  • Xem log Dashboard : journalctl -u surveillance-dashboard -f"
echo "  • Xem Web từ Laptop : ssh -L 8501:127.0.0.1:8501 ${RUN_USER}@<IP_RASPBERRY_PI>"
echo "                        rồi mở trình duyệt tại http://127.0.0.1:8501"
