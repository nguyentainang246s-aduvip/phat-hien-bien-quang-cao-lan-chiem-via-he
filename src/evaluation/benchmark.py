"""
==============================================================================
ĐỒ ÁN TỐT NGHIỆP: PHÁT HIỆN BIỂN HIỆU/BIỂN QUẢNG CÁO LẤN CHIẾM VỈA HÈ QUA CCTV
Chủ đề: Evaluation & Benchmarking Suite (Phục vụ Chương 7 Báo cáo Đồ án)
TASK: 29 - Module đo đạc hiệu năng (FPS, Latency Breakdown) & Nghiên cứu bóc tách (Ablation Study)
==============================================================================
"""

import os
import sys
import time
import platform
import statistics
import cv2

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from camera import StreamReader
from camera.video_file import VideoReadError
from evaluation.observations import OBSERVATION_PROTOCOL, is_observation
from roi.source import ROIError, resolve_roi
from video_catalog import identify_video
from utils.fps_tracker import session_rates
from utils.config_loader import ConfigError, model_label, pipeline_metadata, recheck_options
from utils import (
    mask_source_url,
    load_settings,
    resolve_model_path,
    build_tracker_from_settings,
    build_checker_from_settings,
    build_verifier_from_settings,
)


class SystemBenchmark:
    """
    Bộ đo đạc hiệu năng và đánh giá thực nghiệm toàn diện cho hệ thống giám sát.
    Thu thập:
      1. Thời gian xử lý từng thành phần (Latency breakdown: Camera, AI Track, Spatial, Temporal, Render).
      2. Tốc độ khung hình (FPS) trung bình, Min, Max, Độ lệch chuẩn.
      3. Đếm số lần hộp thỏa điều kiện không gian và số sự kiện mới trong cùng một lượt.
    """

    DEFAULT_FRAMES = 100

    def __init__(
        self,
        source: str = None,
        config_path: str = None,
        model_path: str = None,
        num_frames: int = DEFAULT_FRAMES,
        cfg: dict = None,
    ):
        if type(num_frames) is not int or num_frames <= 0:
            raise ConfigError("Số khung benchmark phải là số nguyên dương.")
        if source is None:
            video_dir = "data/videos"
            files = sorted(f for f in os.listdir(video_dir)
                           if f.lower().endswith((".mp4", ".avi", ".mov"))) if os.path.isdir(video_dir) else []
            if not files:
                raise ConfigError("Không có video để đo.")
            source = os.path.join(video_dir, files[0])
        self.source = source
        self.config_path = config_path
        self.cfg = cfg if cfg is not None else load_settings()
        self.model_path = resolve_model_path(self.cfg, model_path)
        self.num_frames = num_frames

    def get_hardware_info(self) -> dict:
        """Thu thập thông tin phần cứng môi trường thực nghiệm."""
        # ISSUE 22 FIX: Bổ sung thông số CPU/RAM cụ thể
        cpu_name = platform.processor() or "Unknown"
        
        # Thử lấy tên CPU chi tiết hơn trên Windows (hỗ trợ wmic và PowerShell Get-CimInstance)
        try:
            import subprocess
            result = subprocess.run(
                ['wmic', 'cpu', 'get', 'name'],
                capture_output=True, text=True, timeout=5
            )
            lines = [l.strip() for l in result.stdout.strip().split('\n') if l.strip() and l.strip() != 'Name']
            if lines:
                cpu_name = lines[0]
            else:
                raise Exception("Empty wmic output")
        except Exception:
            try:
                import subprocess
                ps_cmd = 'powershell -NoProfile -Command "(Get-CimInstance Win32_Processor).Name"'
                res = subprocess.run(ps_cmd, shell=True, capture_output=True, text=True, timeout=5)
                out = res.stdout.strip()
                if out:
                    cpu_name = out
            except Exception:
                pass
        
        # Thử lấy RAM
        ram_gb = "Unknown"
        try:
            import psutil
            ram_gb = f"{psutil.virtual_memory().total / (1024**3):.1f} GB"
        except ImportError:
            try:
                import subprocess
                result = subprocess.run(
                    ['wmic', 'memorychip', 'get', 'capacity'],
                    capture_output=True, text=True, timeout=5
                )
                caps = [int(l.strip()) for l in result.stdout.strip().split('\n') if l.strip().isdigit()]
                if caps:
                    ram_gb = f"{sum(caps) / (1024**3):.1f} GB"
                else:
                    raise Exception("Empty wmic capacity")
            except Exception:
                try:
                    import subprocess
                    ps_cmd = 'powershell -NoProfile -Command "(Get-CimInstance Win32_PhysicalMemory | Measure-Object -Property Capacity -Sum).Sum / 1GB"'
                    res = subprocess.run(ps_cmd, shell=True, capture_output=True, text=True, timeout=5)
                    out = res.stdout.strip().replace(',', '.')
                    if out:
                        ram_gb = f"{float(out):.1f} GB"
                except Exception:
                    pass

        info = {
            "os": f"{platform.system()} {platform.release()} ({platform.machine()})",
            "python_version": platform.python_version(),
            "cpu_name": cpu_name,
            "cpu_architecture": platform.machine(),
            "ram": ram_gb,
            "cuda_available": False,
            "device_name": "CPU"
        }

        try:
            import torch
            info["cuda_available"] = torch.cuda.is_available()
            if info["cuda_available"] and self.cfg["detector"]["device"].startswith("cuda"):
                info["device_name"] = f"GPU: {torch.cuda.get_device_name(self.cfg['detector']['device'])}"
            else:
                info["device_name"] = f"CPU: {cpu_name}"
        except Exception:
            info["device_name"] = f"CPU: {cpu_name}"

        return info

    def run_benchmark(self, verbose: bool = True) -> dict:
        """
        Thực hiện đo đạc chi tiết trên số lượng num_frames khung hình.
        """
        live = str(self.source).isdigit() or str(self.source).lower().startswith(("rtsp://", "http://", "https://"))
        try:
            roi_mgr = resolve_roi(self.source, self.config_path, live=live)
        except (OSError, ROIError) as exc:
            raise ConfigError(f"Benchmark cần ROI đúng nguồn. {exc}") from exc
        if verbose:
            print("=" * 78)
            print(" BẮT ĐẦU ĐO ĐẠC HIỆU NĂNG THỰC NGHIỆM (SYSTEM BENCHMARK)")
            print(f"   • Nguồn kiểm thử     : {mask_source_url(self.source)}")
            print(f"   • Cấu hình ROI       : {roi_mgr.config_path}")
            print(f"   • Mô hình AI         : {self.model_path}")
            print(f"   • Số khung hình đo   : {self.num_frames} frames")
            print("=" * 78)

        # Khởi tạo các module đồng bộ 100% chuẩn settings.yaml
        cfg = self.cfg
        reader = StreamReader(self.source, reconnect_delay=cfg["camera"]["reconnect_delay"],
                              max_retries=cfg["camera"]["max_retries"])
        try:
            return self._measure(reader, verbose, roi_mgr)
        finally:
            reader.release()

    def _measure(self, reader, verbose, roi_mgr):
        cfg = self.cfg

        def next_frame():
            # Tính cả thời gian chờ trong độ trễ đọc, chỉ đếm khung thực nhận.
            while True:
                ok, image = reader.read()
                if not ok and not reader.is_live_stream and reader.status == "failed":
                    raise VideoReadError(reader.error_message)
                if ok or not reader.pending:
                    return ok, image

        roi_ready = roi_mgr.validate_resolution(reader.width, reader.height)
        tracker = build_tracker_from_settings(
            cfg,
            model_path=self.model_path,
            roi_polygons=roi_mgr.polygons,
            allow_roi_crop=roi_ready,
            effective_fps=reader.fps,
        )
        checker = build_checker_from_settings(cfg)
        verifier = build_verifier_from_settings(cfg, source_fps=reader.fps)

        # Danh sách chứa thời gian từng công đoạn (miliseconds)
        latencies_read = []
        latencies_yolo_track = []
        latencies_spatial = []
        latencies_temporal = []
        latencies_render = []
        latencies_total = []

        # Chỉ số so sánh Ablation (Single-frame raw vs Temporal confirmed)
        raw_violation_alerts_count = 0
        coasted_spatial_hits = 0
        temporal_confirmed_alerts_count = 0

        # Khởi động (Warmup) 3 frames trước khi tính giờ
        for _ in range(3):
            ret, frame = next_frame()
            if not ret or frame is None:
                break
            _ = tracker.track(frame)

        # Rewind video offline và làm sạch trạng thái tracker/verifier sau warmup
        if not reader.is_live_stream:
            reader.rewind()
        tracker.reset()
        verifier.reset()

        processed_frames = 0
        started_at = time.perf_counter()

        while processed_frames < self.num_frames:
            t0 = time.perf_counter()

            # 1. Đọc frame
            ret, frame = next_frame()
            if not ret or frame is None:
                break
            t1 = time.perf_counter()

            if reader.is_live_stream and (processed_frames == 0 or reader.discontinuity):
                tracker.reset()
                verifier.reset()
                roi_mgr.adapt_to_resolution(reader.width, reader.height)
                tracker.set_roi_polygons(roi_mgr.polygons)
                tracker.adapt_to_effective_fps(reader.fps)
                verifier.adapt_to_effective_fps(reader.fps)
            # 2. AI Detect + ByteTrack
            tracked_objs = tracker.track(frame)
            t2 = time.perf_counter()

            # 3. Phán quyết hình học không gian (Spatial Checker)
            spatial_results = []
            for obj in tracked_objs:
                sp = checker.check_multi(obj["box"], roi_mgr.polygons)
                spatial_results.append(sp)
                if sp["is_violation"]:
                    if is_observation(obj):
                        raw_violation_alerts_count += 1
                    else:
                        coasted_spatial_hits += 1
            t3 = time.perf_counter()

            # 4. Bộ lọc xác minh thời gian (Temporal Verifier)
            simulated_ts = reader.captured_at
            verified_objs = verifier.process_frame(
                tracked_objs, checker, roi_mgr.polygons, current_timestamp=simulated_ts,
                precomputed_spatial=spatial_results, **recheck_options(tracker, frame),
            )
            for item in verified_objs:
                if is_observation(item) and item.get("is_new_alert"):
                    temporal_confirmed_alerts_count += 1
            t4 = time.perf_counter()

            # 5. Vẽ overlay hiển thị (Render)
            roi_mgr.draw_overlay(frame, alpha=0.25)
            t5 = time.perf_counter()

            # Ghi nhận thời gian (chuyển sang ms)
            latencies_read.append((t1 - t0) * 1000)
            latencies_yolo_track.append((t2 - t1) * 1000)
            latencies_spatial.append((t3 - t2) * 1000)
            latencies_temporal.append((t4 - t3) * 1000)
            latencies_render.append((t5 - t4) * 1000)
            latencies_total.append((t5 - t0) * 1000)

            processed_frames += 1

        if not processed_frames:
            raise VideoReadError("Không có khung hình nào để đo sau bước khởi động. Không xuất báo cáo.")
        rates = session_rates(processed_frames, len(latencies_yolo_track), time.perf_counter() - started_at)

        # Tính toán thống kê
        total_lat_avg = statistics.mean(latencies_total) if latencies_total else 0.0
        fps_avg = rates["processing_fps"]
        fps_max = 1000.0 / min(latencies_total) if latencies_total and min(latencies_total) > 0 else 0.0
        fps_min = 1000.0 / max(latencies_total) if latencies_total and max(latencies_total) > 0 else 0.0

        hw = self.get_hardware_info()

        results = {
            "model_label": model_label(self.cfg, self.model_path),
            "hardware": hw,
            "configuration": pipeline_metadata(tracker, checker, verifier, frame_skip=0),
            "source_info": {
                "source_type": ((identify_video(self.source) or {}).get("source_type", "UNVERIFIED")
                                if isinstance(self.source, str) and os.path.isfile(self.source)
                                else "UNVERIFIED"),
                "source": mask_source_url(self.source),
                "resolution": f"{reader.width}x{reader.height}",
                "stream_fps": reader.fps,
                "fps_estimated": reader.fps_estimated,
                "frames_evaluated": processed_frames
            },
            "latency_breakdown_ms": {
                "camera_read_avg": round(statistics.mean(latencies_read), 2) if latencies_read else 0.0,
                "yolo_track_avg": round(statistics.mean(latencies_yolo_track), 2) if latencies_yolo_track else 0.0,
                "spatial_check_avg": round(statistics.mean(latencies_spatial), 2) if latencies_spatial else 0.0,
                "temporal_verifier_avg": round(statistics.mean(latencies_temporal), 2) if latencies_temporal else 0.0,
                "render_overlay_avg": round(statistics.mean(latencies_render), 2) if latencies_render else 0.0,
                "total_end_to_end_avg": round(total_lat_avg, 2),
                "total_std_dev": round(statistics.stdev(latencies_total), 2) if len(latencies_total) > 1 else 0.0
            },
            "throughput_fps": {
                **rates,
                "sync_playback": False,
                "fps_average": round(fps_avg, 1),
                "fps_min": round(fps_min, 1),
                "fps_max": round(fps_max, 1),
                # Cờ tương thích chỉ so sánh với nhịp nguồn của mẫu.
                "is_realtime_ready": bool(not reader.fps_estimated and 0 < reader.fps <= fps_avg)
            },
            "ablation_study": {
                "observation_protocol": OBSERVATION_PROTOCOL,
                "coasted_spatial_hits": coasted_spatial_hits,
                "raw_single_frame_alerts": raw_violation_alerts_count,
                "temporal_verified_alerts": temporal_confirmed_alerts_count,
                "false_alarm_reduction_pct": round(
                    ((raw_violation_alerts_count - temporal_confirmed_alerts_count) / raw_violation_alerts_count * 100)
                    if raw_violation_alerts_count > 0 else 0.0, 1
                )
            },
            "verifier_config": {
                "confirm_frames": verifier.confirm_frames,
                "confirm_seconds": verifier.confirm_seconds,
                "cooldown_seconds": verifier.cooldown_seconds,
            }
        }

        if verbose:
            self._print_summary(results)

        return results

    def _print_summary(self, res: dict):
        lat = res["latency_breakdown_ms"]
        fps = res["throughput_fps"]
        abl = res["ablation_study"]
        v_cfg = res.get("verifier_config", {})
        c_frames = v_cfg.get("confirm_frames", 20)
        c_secs = v_cfg.get("confirm_seconds", 3.0)
        gate = f"{c_secs:g}s quan sát" if c_secs > 0 else f"{c_frames} mẫu thật"

        print("\n" + "=" * 78)
        print(" BẢNG TỔNG HỢP HIỆU NĂNG THỰC NGHIỆM (BENCHMARK SUMMARY)")
        print("=" * 78)
        print(f"1. Thiết bị kiểm thử    : {res['hardware']['device_name']} | Python {res['hardware']['python_version']}")
        print(f"2. Độ phân giải video   : {res['source_info']['resolution']} | FPS nguồn: {'~' if res['source_info']['fps_estimated'] else ''}{res['source_info']['stream_fps']:.1f}")
        print(f"3. Tốc độ hệ thống (FPS): {fps['fps_average']} FPS (Min: {fps['fps_min']}, Max: {fps['fps_max']})")
        print(f"   AI {fps['inference_hz']:.2f} Hz ({fps['inference_count']} lượt trong {fps['elapsed_sec']:.3f} s).")
        print("   Không khóa nhịp, loại phần khởi động và chưa tính thời gian lưu hồ sơ.")
        print("-" * 78)
        print("4. Phân rã độ trễ (Latency Breakdown):")
        print(f"   • Đọc khung hình (Camera/Video Read) : {lat['camera_read_avg']:6.2f} ms")
        print(f"   • AI {res.get('model_label', 'YOLO')} + ByteTrack     : {lat['yolo_track_avg']:6.2f} ms  <-- Thành phần chiếm tải chính")
        print(f"   • Phán quyết hình học (Spatial Check): {lat['spatial_check_avg']:6.2f} ms")
        print(f"   • Bộ lọc thời gian (Temporal Verifier): {lat['temporal_verifier_avg']:6.2f} ms")
        print(f"   • Vẽ trực quan (Render Overlay)      : {lat['render_overlay_avg']:6.2f} ms")
        print(f"   => TỔNG ĐỘ TRỄ KHUNG HÌNH (Latency)  : {lat['total_end_to_end_avg']:6.2f} ms (±{lat['total_std_dev']} ms)")
        print("-" * 78)
        print("5. Từ lượt thỏa điều kiện không gian đến sự kiện mới")
        print(f"   • Lượt quan sát thỏa điều kiện: {abl['raw_single_frame_alerts']}")
        print(f"   • Hộp tạm thỏa điều kiện đã loại: {abl['coasted_spatial_hits']}")
        print(f"   • Sự kiện mới sau ngưỡng {gate}: {abl['temporal_verified_alerts']}")
        print(f"   • Chênh lệch hai số đếm: {self._count_difference(abl)}. Không đo FP hoặc số hồ sơ SQLite.")
        print("=" * 78)

    @staticmethod
    def _count_difference(ablation):
        """Giữ tên khóa JSON cũ để các công cụ đọc kết quả tiếp tục hoạt động."""
        if not ablation["raw_single_frame_alerts"]:
            return "N/A (không có lượt đầu vào)"
        return f"{ablation['false_alarm_reduction_pct']:.1f}%"

    def export_markdown_report(self, results: dict, output_file: str = "artifacts/evaluation/benchmark_report.md") -> str:
        """
        Tự động xuất báo cáo thực nghiệm định dạng Markdown chuẩn học thuật
        để nạp trực tiếp vào Chương 7 Báo cáo Đồ án tốt nghiệp.
        """
        # Benchmark chạy AI trên từng khung. Kiểm tra trước khi tạo thư mục hoặc mở báo cáo cũ.
        src = results.get("source_info", {})
        fps = results.get("throughput_fps", {})
        counts = (src.get("frames_evaluated"), fps.get("frames_processed"), fps.get("inference_count"))
        if any(type(n) is not int or n <= 0 for n in counts) or len(set(counts)) != 1:
            raise VideoReadError("Thiếu mẫu hoặc số khung và số lượt suy luận không khớp. Không xuất báo cáo.")

        hw = results["hardware"]
        run = results["configuration"]
        lat = results["latency_breakdown_ms"]
        abl = results["ablation_study"]
        v_cfg = results.get("verifier_config", {})
        c_frames = v_cfg.get("confirm_frames", 20)
        c_secs = v_cfg.get("confirm_seconds", 3.0)
        gate = f"{c_secs:g}s quan sát" if c_secs > 0 else f"{c_frames} mẫu thật"
        cool_secs = v_cfg.get("cooldown_seconds", 60.0)
        reduction = self._count_difference(abl)
        md_content = f"""# CHƯƠNG 7: THỰC NGHIỆM VÀ ĐÁNH GIÁ KẾT QUẢ HỆ THỐNG

## 7.1. Môi trường thực nghiệm và Cấu hình phần cứng

Môi trường, mô hình và nguồn đầu vào của lượt đo được ghi trong bảng dưới đây.

| Thông số | Chi tiết cấu hình |
| :--- | :--- |
| **Hệ điều hành** | {hw['os']} |
| **Môi trường runtime** | Python {hw['python_version']} (64-bit) |
| **Bộ xử lý (CPU)** | {hw.get('cpu_name', hw['device_name'])} |
| **Bộ nhớ RAM** | {hw.get('ram', 'N/A')} |
| **Thiết bị xử lý (Device)** | {hw['device_name']} |
| **Mô hình và runtime** | `{run['model']}` · {run['runtime']} · {run['device']} |
| **Tham số đo** | imgsz={run['imgsz']}, frame_skip={run['frame_skip']}, conf cấu hình={run['conf_threshold']}, kích hoạt trong/ngoài ROI={run['activation_inside_roi']}/{run['activation_outside_roi']}, overlap={run['overlap_threshold']} |
| **ByteTrack** | `{run['tracker_config']}` |
| **Nguồn dữ liệu thực nghiệm** | {mask_source_url(src['source'])} ({src['resolution']}, FPS nguồn: {'~' if src['fps_estimated'] else ''}{src['stream_fps']:.1f}) |
| **Nguồn gốc** | {"Video mô phỏng góc nhìn CCTV bằng AI" if src.get("source_type") == "AI_GENERATED" else "Nguồn chưa đối chiếu với danh mục"} |
| **Số lượng khung hình đánh giá** | {src['frames_evaluated']} frames |

---

## 7.2. Thông lượng và độ trễ của vòng xử lý

Mỗi khung được suy luận một lần. Bảng tách thời gian đọc, nhận diện và bám vết, kiểm tra không gian, xác minh thời gian và vẽ ROI.

### Bảng 7.1. Phân rã độ trễ từng thành phần (Latency Breakdown)

| STT | Thành phần chức năng | Thời gian trung bình (ms) | Tỷ trọng (%) | Ghi chú kỹ thuật |
| :---: | :--- | :---: | :---: | :--- |
| 1 | **Đọc khung hình (Camera Ingestion)** | {lat['camera_read_avg']} ms | {round(lat['camera_read_avg']/lat['total_end_to_end_avg']*100, 1) if lat['total_end_to_end_avg'] else 0}% | Đọc khung từ StreamReader |
| 2 | **AI Object Detection + ByteTrack** | **{lat['yolo_track_avg']} ms** | **{round(lat['yolo_track_avg']/lat['total_end_to_end_avg']*100, 1) if lat['total_end_to_end_avg'] else 0}%** | **{results.get('model_label', 'YOLO')} + gán định danh track_id** |
| 3 | **Phán quyết hình học (Spatial Check)** | {lat['spatial_check_avg']} ms | {round(lat['spatial_check_avg']/lat['total_end_to_end_avg']*100, 1) if lat['total_end_to_end_avg'] else 0}% | Tọa độ chân $P_{{base}} \\in ROI$ & Overlap |
| 4 | **Bộ lọc thời gian (Temporal Verifier)** | {lat['temporal_verifier_avg']} ms | {round(lat['temporal_verifier_avg']/lat['total_end_to_end_avg']*100, 1) if lat['total_end_to_end_avg'] else 0}% | Ngưỡng {gate} |
| 5 | **Vẽ & Trực quan hóa (Rendering)** | {lat['render_overlay_avg']} ms | {round(lat['render_overlay_avg']/lat['total_end_to_end_avg']*100, 1) if lat['total_end_to_end_avg'] else 0}% | Vẽ lớp phủ ROI |
| **—** | **TỔNG THỜI GIAN ĐẦU-CUỐI (E2E Latency)** | **{lat['total_end_to_end_avg']} ms** | **100%** | **Độ lệch chuẩn: ±{lat['total_std_dev']} ms** |

### Bảng 7.2. Tốc độ khung hình (Throughput FPS)

| Chỉ số | Kết quả | Cách tính |
| :--- | :---: | :--- |
| **FPS nguồn** | {src['stream_fps']:g} FPS | {'Ước lượng' if src['fps_estimated'] else 'Nhịp danh định của đầu vào'} |
| **FPS trung bình** | **{fps['fps_average']} FPS** | {fps['frames_processed']} khung / {fps['elapsed_sec']:.6f} giây |
| **Tần suất AI** | {fps['inference_hz']:.2f} Hz | {fps['inference_count']} lượt gọi tracker trong cùng thời gian |
| **FPS thấp nhất** | {fps['fps_min']} FPS | Theo khung có độ trễ lớn nhất |
| **FPS cao nhất** | {fps['fps_max']} FPS | Theo khung có độ trễ nhỏ nhất |

Vòng đo không khóa nhịp phát và loại các khung khởi động. Chưa đo độ trễ mạng, thời gian ghi hồ sơ hoặc độ ổn định 24/7.

## 7.3. Từ lượt thỏa điều kiện không gian đến sự kiện mới

Quy tắc `{abl['observation_protocol']}` đếm riêng hộp tạm khi mất dấu.
Trong cùng lượt chạy, một đối tượng có thể thỏa điều kiện không gian trên nhiều khung.
Bộ xác minh dùng ngưỡng {gate}, tỷ lệ hiện diện tối thiểu {run['min_observation_ratio']:.0%},
giới hạn khoảng cách quan sát {run['max_observation_gap_seconds']:g} s và thời gian chờ {cool_secs:g} s.

| Đại lượng | Số đếm |
| :--- | ---: |
| Lượt quan sát thỏa điều kiện không gian | {abl['raw_single_frame_alerts']} |
| Hộp tạm thỏa điều kiện không gian đã loại khỏi phép tính | {abl['coasted_spatial_hits']} |
| Sự kiện mới do bộ xác minh phát ra | {abl['temporal_verified_alerts']} |

Chênh lệch số đếm so với lượt thỏa điều kiện không gian là {reduction}.
Hai đại lượng có đơn vị đếm khác nhau. Phép đo không ghi hồ sơ vào SQLite và không đối chiếu nhãn.
Không dùng tỷ lệ này để kết luận mức giảm báo sai hoặc thời gian làm việc của cán bộ.
Để tính FP theo đối tượng, dùng báo cáo đánh giá trên video có nhãn.
"""
        os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(md_content)

        print(f"\n[+] ĐÃ XUẤT BÁO CÁO THỰC NGHIỆM RA FILE: {output_file}")
        return output_file


def main():
    import argparse
    parser = argparse.ArgumentParser(description="System Evaluation & Benchmark Tool (Thesis Chapter 7)")
    parser.add_argument("--source", type=str, default=None, help="Nguồn video để benchmark")
    parser.add_argument("--config", type=str, default=None, help="File cấu hình ROI")
    parser.add_argument("--model", default=None, help="Trọng số cụ thể, mặc định chọn theo settings.yaml")
    parser.add_argument("--frames", type=int, default=SystemBenchmark.DEFAULT_FRAMES,
                        help="Số khung hình đo, số nguyên dương (mặc định: %(default)s)")
    parser.add_argument("--report", type=str, default="artifacts/evaluation/benchmark_report.md", help="File xuất báo cáo Markdown")
    args = parser.parse_args()

    if args.frames <= 0:
        parser.error("--frames phải là số nguyên dương.")
    try:
        bench = SystemBenchmark(
            source=args.source,
            config_path=args.config,
            model_path=args.model,
            num_frames=args.frames,
        )
        res = bench.run_benchmark(verbose=True)
        bench.export_markdown_report(res, output_file=args.report)
    except ConfigError as exc:
        parser.error(str(exc))
    except VideoReadError as exc:
        parser.exit(1, f"[LỖI VIDEO] {exc}\n")


if __name__ == "__main__":
    main()
