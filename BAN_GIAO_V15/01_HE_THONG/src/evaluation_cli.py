"""Điểm vào dòng lệnh cho hai phép đánh giá. Chỉ dùng thư viện chuẩn."""

import argparse
from datetime import datetime
from pathlib import Path
import sys
from tempfile import mkdtemp


def prepare_run(name: str, description: str, *, allow_legacy=False):
    """Đọc tham số và dành riêng thư mục trước khi tải thư viện AI."""
    parser = argparse.ArgumentParser(description=description, allow_abbrev=False)
    parser.add_argument("--out-dir", type=Path, help=(
        "Thư mục mới, chưa tồn tại. Mặc định tạo riêng từng lượt trong "
        "artifacts/runs/evaluation/. Chỉ dùng kết quả có tệp COMPLETE."
    ))
    if allow_legacy:
        parser.add_argument("--legacy", action="store_true",
                            help="Chấm đối chứng 3 video với 16 nhãn cũ của v2.0.")
    args = parser.parse_args()
    path = args.out_dir
    try:
        if path is None:
            parent = Path("artifacts/runs/evaluation")
            parent.mkdir(parents=True, exist_ok=True)
            prefix = f"{name}-{datetime.now():%Y%m%d-%H%M%S}-"
            path = Path(mkdtemp(prefix=prefix, dir=parent))
        else:
            # mkdir độc quyền, kể cả khi hai tiến trình cùng chọn một tên.
            path.mkdir(parents=True, exist_ok=False)
    except FileExistsError as exc:
        parser.error(f"Đường dẫn đã tồn tại. Hãy chọn thư mục mới: {exc.filename}")
    except OSError as exc:
        parser.exit(1, f"Không thể tạo thư mục kết quả: {exc}\n")
    print(f"Thư mục lần chạy: {path}", flush=True)
    return (path, args.legacy) if allow_legacy else path


def run_cli(evaluate, out_dir: Path) -> int:
    try:
        evaluate(out_dir=out_dir)
        # Chỉ công bố hoàn tất sau khi cả báo cáo và nhật ký đã đóng thành công.
        (out_dir / "COMPLETE").touch(exist_ok=False)
    except KeyboardInterrupt:
        print(f"Đã dừng. Kết quả dở dang ở {out_dir}.", file=sys.stderr)
        return 130
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Đánh giá thất bại ở {out_dir}. {exc}", file=sys.stderr)
        return 1
    print(f"Đã hoàn tất: {out_dir}")
    return 0
