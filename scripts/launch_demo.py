"""Menu trình diễn Windows. Mọi chế độ chạy main.py trong tiến trình riêng."""
import argparse
from datetime import datetime
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
DEMO = Path("artifacts/demo")
SAMPLE = Path("data/videos/gemini_generated_video_144e1ad8.mp4")
BENCH = Path("data/videos/video test.mp4")
BENCH_ROI = Path("configs/roi_video_test.json")

MENU = """
  DATN20224083   |   Giám sát vỉa hè   |   Video mô phỏng
  ---------------------------------------------------------
  1   Demo nhanh     Chạy cảnh 01 rồi mở hồ sơ trên Web
  2   Dashboard      Duyệt hồ sơ và phát video
  3   Monitor        Xem cảnh 01 trong cửa sổ OpenCV
  4   ROI Studio     Vẽ và lưu vùng vỉa hè
  5   Benchmark      Đo 100 khung và xuất báo cáo
  0   Thoát
"""


def require_file(path):
    if not path.is_file() or not path.stat().st_size:
        raise ValueError(f"Thiếu hoặc trống tệp {path}. Kiểm tra lại bản sao dự án.")


def check_inputs(mode):
    from roi.source import resolve_roi
    from utils.config_loader import load_settings

    require_file(Path("main.py"))
    cfg = load_settings()
    model = Path(cfg["detector"]["onnx_path"])
    require_file(model)
    if model.suffix.lower() != ".onnx":
        raise ValueError("Kiểm tra detector.onnx_path trong configs/settings.yaml.")
    if mode in ("dashboard", "roi"):
        for name in ("dashboard.css", "review.js"):
            require_file(Path("src/dashboard") / name)
        if not any(Path("data/videos").glob("*.mp4")):
            raise ValueError("Cần video MP4 trong data/videos để trình diễn.")
    elif mode == "monitor":
        require_file(SAMPLE)
        roi = resolve_roi(str(SAMPLE))
        print(f"Vùng dùng cho cảnh 01 → {roi.config_path}")
    elif mode == "benchmark":
        require_file(BENCH)
        require_file(BENCH_ROI)
        resolve_roi(str(BENCH), str(BENCH_ROI))
    return cfg


def run_mode(mode, *, headless=False):
    cfg = check_inputs(mode)
    DEMO.mkdir(parents=True, exist_ok=True)
    args = [sys.executable, "-B", "-X", "utf8", "main.py", "--mode", mode,
            "--db", str(DEMO / "demo.db"), "--evidence-dir", str(DEMO / "evidence")]
    if mode == "monitor":
        args += ["--edge-roi", "--source", str(SAMPLE)]
        if headless:
            args.append("--headless")
        else:
            print("Nhấn q hoặc Esc trong cửa sổ video để dừng sớm.")
    elif mode in ("dashboard", "roi"):
        args += ["--demo-web", "--port", "0", "--onnx", "--roi-crop",
                 "--skip-frames", str(cfg["performance"]["pi4_frame_skip"])]
    elif mode == "benchmark":
        report = DEMO / datetime.now().strftime("benchmark_%Y%m%d_%H%M%S_%f.md")
        args += ["--onnx", "--source", str(BENCH), "--config", str(BENCH_ROI),
                 "--max-frames", "100", "--report", str(report)]
    else:
        raise ValueError("Chế độ không hợp lệ.")
    print(f"Đang chạy {mode}…", flush=True)
    result = subprocess.run(args, cwd=ROOT)
    if result.returncode:
        print(f"[LỖI] {mode} kết thúc với mã {result.returncode}. Xem thông báo phía trên.")
        return False
    if mode == "benchmark":
        require_file(report)
        print(f"[OK] Báo cáo → {report.resolve()}")
    return True


def menu():
    print(f"Dữ liệu demo được giữ lại giữa các lần chạy tại {DEMO.resolve()}")
    print("Lưu trong ROI Studio sẽ cập nhật vùng cục bộ dùng chung với ứng dụng.")
    modes = {"2": "dashboard", "3": "monitor", "4": "roi", "5": "benchmark"}
    while True:
        print(MENU)
        choice = input("Chọn 0–5, nhấn Enter để demo nhanh > ").strip() or "1"
        if choice == "0":
            return
        try:
            if choice == "1":
                check_inputs("dashboard")
                if run_mode("monitor", headless=True):
                    run_mode("dashboard")
            elif choice in modes:
                run_mode(modes[choice])
            else:
                print("Vui lòng chọn số từ 0 đến 5.")
        except (OSError, ValueError, ImportError) as exc:
            print(f"[LỖI] {exc}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Chỉ kiểm tra các đầu vào của demo.")
    options = parser.parse_args()
    os.chdir(ROOT)
    if Path(sys.prefix).resolve() != (ROOT / ".venv-demo").resolve():
        print("[LỖI] Hãy mở CHAY_DEMO.cmd để dùng .venv-demo của dự án.")
        return 1
    os.environ.update(YOLO_OFFLINE="true", YOLO_AUTOINSTALL="false",
                      PIP_DISABLE_PIP_VERSION_CHECK="1", PYTHONIOENCODING="utf-8")
    print("Đang kiểm tra môi trường demo, vui lòng chờ…", flush=True)
    check = subprocess.run([sys.executable, "-B", "-X", "utf8", "scripts/check_env.py",
                            "--profile", "demo"], cwd=ROOT)
    if check.returncode:
        return 1
    sys.path.insert(0, str(ROOT / "src"))
    if options.check:
        try:
            for mode in ("monitor", "dashboard", "roi", "benchmark"):
                check_inputs(mode)
        except (OSError, ValueError, ImportError) as exc:
            print(f"[LỖI] {exc}")
            return 1
        print("[OK] Đã kiểm tra cấu hình, tệp ONNX, tài nguyên Web và hai cặp video/ROI.")
    else:
        menu()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        print("\nĐã đóng menu demo.")
