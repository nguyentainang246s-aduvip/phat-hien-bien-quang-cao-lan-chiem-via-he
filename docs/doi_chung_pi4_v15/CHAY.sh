#!/usr/bin/env bash
# Linux ARM64. Không cài thư viện và không sửa môi trường đã có.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
mode="${1:-do}"
case "$mode" in
    do|thu) ;;
    *) echo 'Dùng bash CHAY.sh hoặc bash CHAY.sh thu' >&2; exit 2 ;;
esac
sha256sum --check --quiet SHA256SUMS
if [[ -n "${PI_PY:-}" ]]; then
    py="$PI_PY"
else
    py=''
    for p in "$PWD/.venv/bin/python" "$HOME/datn-pi4-0a008802/.venv/bin/python" "$HOME/DATN_PI4/.venv/bin/python" "${VIRTUAL_ENV:-/nonexistent}/bin/python"; do
        if [[ -x "$p" ]]; then py="$p"; break; fi
    done
fi
if [[ ! -x "$py" ]]; then
    echo 'Không tìm thấy Python đợt ABC. Xem BAT_DAU.txt, phần môi trường.' >&2
    exit 1
fi
echo "Dùng $py"
"$py" -B -c 'import sys; sys.exit(0 if sys.version_info>=(3,11) else "Cần Python 3.11 trở lên")'
exec "$py" -B -u deploy/pi4/compare_scales.py "$mode"
