#!/usr/bin/env bash
# Mặc định chỉ kiểm tra. --install nhận đường dẫn tệp JSON, không nhận URL.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
if [[ $# -eq 2 && $1 == --install ]]; then
    camera=$2
    [[ -f "$camera" ]] || { echo "Thiếu tệp cấu hình camera." >&2; exit 1; }
elif [[ $# -eq 0 || ( $# -eq 1 && $1 == --check ) ]]; then
    camera=''
else
    echo "Cách chạy: bash deploy/pi4/install_services.sh [--check | --install camera.json]" >&2
    exit 2
fi

user=$(id -un)
if [[ "$user" == root || ! "$user" =~ ^[a-zA-Z_][a-zA-Z0-9_-]*$ ]]; then
    echo "Chạy bằng tài khoản thường sở hữu dự án. Script chỉ gọi sudo cho bước cài." >&2
    exit 1
fi
tmp=$(mktemp -d)
trap 'rm -f -- "$tmp/surveillance-monitor.service" "$tmp/surveillance-dashboard.service"; rmdir -- "$tmp"' EXIT
.venv/bin/python - "$tmp" "$user" "$camera" <<'PY'
from pathlib import Path
import sys
from deploy.pi4.run_pi4 import read_camera, cpu_model, load_settings

dest, user, camera = sys.argv[1:]
root = Path.cwd().as_posix()
if any(ord(c) < 32 or c in '"\\$' for c in root):
    raise SystemExit('Đường dẫn dự án chứa ký tự không hỗ trợ')
cpu_model(load_settings())
if camera:
    read_camera(camera)
for mode in ('monitor', 'dashboard'):
    unit = f'surveillance-{mode}.service'
    template = (Path('deploy/pi4') / unit).read_text(encoding='utf8')
    rendered = template.replace('__USER__', user).replace('__WORKDIR__', root.replace('%', '%%'))
    (Path(dest) / unit).write_text(rendered, encoding='utf8')
PY
units=(surveillance-monitor.service surveillance-dashboard.service)
systemd-analyze verify "$tmp/surveillance-monitor.service" "$tmp/surveillance-dashboard.service"
if [[ -z "$camera" ]]; then
    echo "Đã kiểm tra hai unit. Chưa cài hoặc khởi động dịch vụ."
    exit 0
fi
sudo install -d -m 0700 /etc/datn20224083
sudo install -m 0600 -- "$camera" /etc/datn20224083/camera.json
for unit in "${units[@]}"; do
    sudo install -m 0644 "$tmp/$unit" "/etc/systemd/system/$unit"
done
sudo systemctl daemon-reload
sudo systemctl enable "${units[@]}"
sudo systemctl restart "${units[@]}"
for unit in "${units[@]}"; do
    sudo systemctl is-active --quiet "$unit" || { echo "Dịch vụ chưa chạy: $unit" >&2; exit 1; }
done
echo "Hai dịch vụ đang hoạt động. Kiểm tra luồng và nhật ký trước khi sử dụng."
