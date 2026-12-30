"""Menu trình diễn Windows. Mọi chế độ chạy main.py trong tiến trình riêng."""
import argparse
from datetime import datetime
from itertools import count
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory, mkdtemp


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
  6   Bảo vệ         Web · Toàn khung + xác minh ROI · Hồ sơ mới
  0   Thoát
"""


def require_file(path):
    if not path.is_file() or not path.stat().st_size:
        raise ValueError(f"Thiếu hoặc trống tệp {path}. Kiểm tra lại bản sao dự án.")


def check_monitor_crop(roi, padding):
    """Kiểm tra hình học của --edge-roi trên khung đầu như Monitor, không chạy AI."""
    import cv2
    from camera.video_file import VideoReadError, open_video
    from roi.geometry import inference_crop

    try:
        with open_video(SAMPLE) as video:
            _, frame = video.read()
            height, width = frame.shape[:2]
    except (VideoReadError, cv2.error) as exc:
        raise ValueError(f"Không đọc được khung đầu của {SAMPLE}. {exc}") from exc

    roi.validate_resolution(width, height)
    crop = inference_crop(roi.polygons, width, height, padding)
    if crop is None:
        if padding and inference_crop(roi.polygons, width, height, 0) is not None:
            reason = f"Phần đệm {padding:.1%} mỗi bên làm vùng cắt phủ kín ảnh."
        else:
            reason = "Khung bao chung của các vùng đã phủ kín ảnh hoặc vùng quá nhỏ sau co giãn."
        raise ValueError(
            f"Monitor --edge-roi không cắt được cảnh 01 ({width}x{height}). {reason} "
            f"Tệp ROI: {roi.config_path}. Chọn 4 (ROI Studio), mở {SAMPLE.name}, "
            "chỉnh vùng vỉa hè, lưu rồi chạy lại."
        )
    x1, y1, x2, y2 = crop
    print(f"Cảnh 01 → {width}x{height}, vùng cắt {x2-x1}x{y2-y1}, đệm {padding:.1%} mỗi bên.")


def check_inputs(mode):
    from roi.source import resolve_roi
    from utils.config_loader import load_settings, model_label

    require_file(Path("main.py"))
    cfg = load_settings()
    model = Path(cfg["detector"]["onnx_path"])
    require_file(model)
    if model.suffix.lower() != ".onnx":
        raise ValueError("Kiểm tra detector.onnx_path trong configs/settings.yaml.")
    if model == Path("models/best.onnx"):
        print("[AI]", model_label(cfg, model, require_match=True))
    if mode in ("dashboard", "roi"):
        for name in ("dashboard.css", "review.js"):
            require_file(Path("src/dashboard") / name)
        if not any(Path("data/videos").glob("*.mp4")):
            raise ValueError("Cần video MP4 trong data/videos để trình diễn.")
    elif mode == "monitor":
        require_file(SAMPLE)
        roi = resolve_roi(str(SAMPLE))
        print(f"Vùng dùng cho cảnh 01 → {roi.config_path}")
        check_monitor_crop(roi, cfg["enhancements"]["roi_crop"]["padding_ratio"])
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
        args += ["--onnx", "--source", str(BENCH), "--config", str(BENCH_ROI), "--max-frames", "100"]
        with TemporaryDirectory(dir=DEMO, prefix=".bench-") as folder:
            pending = Path(folder) / "report.md"
            if not run_command(mode, [*args, "--report", str(pending)]):
                return False
            report = publish_report(pending)
            print(f"[OK] Báo cáo → {report.resolve()}")
            return True
    else:
        raise ValueError("Chế độ không hợp lệ.")
    return run_command(mode, args)


def run_command(mode, args):
    print(f"Đang chạy {mode}…", flush=True)
    result = subprocess.run(args, cwd=ROOT)
    if result.returncode:
        print(f"[LỖI] {mode} kết thúc với mã {result.returncode}. Xem thông báo phía trên.")
        return False
    return True


def publish_report(pending):
    """Chỉ công bố báo cáo hoàn tất. Không ghi đè kể cả khi hai menu chạy đồng thời."""
    require_file(pending)
    stem = datetime.now().strftime("benchmark_%Y%m%d_%H%M%S_%f")
    for index in count():
        report = DEMO / (f"{stem}_{index}.md" if index else f"{stem}.md")
        try:
            # Windows từ chối rename khi đích đã có. POSIX cần tạo liên kết độc quyền.
            if os.name == "nt":
                pending.rename(report)
            else:
                os.link(pending, report)
        except FileExistsError:
            continue
        return report


def run_defense():
    """Mỗi lần chọn là một phiên độc lập. Không xóa hồ sơ của lần trước."""
    check_inputs("dashboard")
    DEMO.mkdir(parents=True, exist_ok=True)
    folder = Path(mkdtemp(dir=DEMO, prefix="gt14-"))
    print(f"Phiên bảo vệ · Hồ sơ riêng tại {folder.resolve()}")
    print("Toàn khung · Xác minh ROI · 640 → 960 · 1/12 khung")
    if any(Path("configs/local_roi").glob("*.json")):
        print("[LƯU Ý] Trình phát ưu tiên vùng đã vẽ tại máy. GT14 dùng riêng vùng đã chốt.")
    return run_command("dashboard", [
        sys.executable, "-B", "-X", "utf8", "main.py", "--mode", "dashboard",
        "--demo-web", "--port", "0", "--onnx", "--imgsz", "640",
        "--skip-frames", "11", "--no-roi-crop", "--roi-recheck",
        "--db", str(folder / "demo.db"), "--evidence-dir", str(folder / "evidence"),
    ])


def menu():
    print(f"Các mục 1–5 dùng lại dữ liệu tại {DEMO.resolve()}")
    print("Lưu trong ROI Studio sẽ cập nhật vùng cục bộ dùng chung với ứng dụng.")
    modes = {"2": "dashboard", "3": "monitor", "4": "roi", "5": "benchmark"}
    while True:
        print(MENU)
        choice = input("Chọn 0–6, nhấn Enter để demo nhanh > ").strip() or "1"
        if choice == "0":
            return
        try:
            if choice == "1":
                check_inputs("dashboard")
                if run_mode("monitor", headless=True):
                    run_mode("dashboard")
            elif choice == "6":
                run_defense()
            elif choice in modes:
                run_mode(modes[choice])
            else:
                print("Vui lòng chọn số từ 0 đến 6.")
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
