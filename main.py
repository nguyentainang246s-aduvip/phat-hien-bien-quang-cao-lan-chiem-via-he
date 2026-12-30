"""
==============================================================================
ĐỒ ÁN TỐT NGHIỆP: PHÁT HIỆN BIỂN HIỆU/BIỂN QUẢNG CÁO LẤN CHIẾM VỈA HÈ QUA CCTV
Chủ đề: Unified Surveillance Platform (Version 2.0)
TASK: 28 - ĐIỂM VÀO ĐIỀU HÀNH HỆ THỐNG TRUNG TÂM (UNIFIED ENTRY POINT - main.py)
==============================================================================
Hỗ trợ 4 chế độ hoạt động chính:
  1. --mode monitor   : Chạy pipeline giám sát thời gian thực (CCTV RTSP / Video / Webcam)
  2. --mode dashboard : Khởi chạy Web Dashboard để cán bộ kiểm tra và duyệt cảnh báo
  3. --mode roi       : Mở công cụ tương tác vẽ & hiệu chỉnh vỉa hè đa vùng (Multi-ROI)
  4. --mode benchmark : Thực nghiệm & đo đạc chỉ số Latency/Throughput
==============================================================================
"""

import os
import sys

# ==============================================================================
# TỰ ĐỘNG CHUYỂN SANG MÔI TRƯỜNG ẢO .venv NẾU CHẠY BẰNG PYTHON HỆ THỐNG
# ==============================================================================
_venv_subpath = (".venv", "Scripts", "python.exe") if os.name == "nt" else (".venv", "bin", "python")
_venv_py = os.path.abspath(os.path.join(os.path.dirname(__file__), *_venv_subpath))
if os.path.exists(_venv_py) and os.path.normcase(sys.executable) != os.path.normcase(_venv_py):
    try:
        import ultralytics
    except ImportError:
        import subprocess
        result = subprocess.run([_venv_py] + sys.argv)
        sys.exit(result.returncode)

import argparse
import time

import cv2
import numpy as np

_SRC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from utils.config_loader import (
    ConfigError, build_evidence_from_settings, load_settings, model_label, model_runtime,
    resolve_model_path, with_overrides, recheck_options,
)

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')


BANNER = r"""
==============================================================================
   ____ ____ _______     __  ____  _     _                 _ _                 
  / ___/ ___|_   _\ \   / / / ___|(_) __| | _____      ____| | | __ ___  _ __   
 | |  | |     | |  \ \ / /  \___ \| |/ _` |/ _ \ \ /\ / / _` | |/ // _ \| '_ \  
 | |__| |___  | |   \ V /    ___) | | (_| |  __/\ V  V / (_| |   <| (_) | | | | 
  \____\____| |_|    \_/    |____/|_|\__,_|\___| \_/\_/ \__,_|_|\_\\___/|_| |_| 
                                                                               
   HỆ THỐNG GIÁM SÁT & XỬ LÝ BIỂN QUẢNG CÁO LẤN CHIẾM VỈA HÈ QUA CAMERA CCTV
   Phiên bản: 2.0 (Hệ thống điều hành thống nhất - Unified Architecture)
==============================================================================
"""


def settings_for_cli(args):
    """Ưu tiên cờ tường minh, sau đó đến hồ sơ Edge và cấu hình YAML."""
    cfg = load_settings()
    sync = None
    if args.no_sync:
        sync = False
    elif args.sync_fps or args.edge or args.edge_roi:
        sync = True
    skip = args.skip_frames
    if args.edge_roi and skip is None:
        skip = cfg["performance"]["pi4_frame_skip"]
    cfg = with_overrides(
        cfg, conf=args.conf, imgsz=args.imgsz, skip_frames=skip,
        target_fps=args.target_fps, sync_playback=sync, overlap=args.overlap,
        confirm_frames=args.confirm_frames, cooldown=args.cooldown, min_avg_conf=args.min_avg_conf,
        require_stationary=False if args.allow_moving else None, max_displacement=args.max_displacement,
        roi_recheck=getattr(args, "roi_recheck", None),
        db=args.db, evidence_dir=args.evidence_dir, roi_crop=True if args.edge_roi else args.roi_crop,
    )
    if getattr(args, "fixed_640", False):
        cfg["fixed_640"] = True
        cfg["enhancements"]["zero_retraining"]["enable_multiscale_confirm"] = False
    if args.onnx or args.edge or args.edge_roi:
        cfg["performance"]["use_onnx"] = True
    if args.model is not None:
        # Giữ đường dẫn chỉ định kể cả khi đó là mô hình PT mặc định.
        cfg["requested_model"] = resolve_model_path(cfg, args.model)
    if args.edge_roi and not resolve_model_path(cfg).lower().endswith(".onnx"):
        raise ConfigError("--edge-roi cần trọng số ONNX. Kiểm tra detector.onnx_path hoặc --model.")
    return cfg


def run_monitor_mode(args):
    """
    Chế độ 1: Pipeline giám sát thông minh 24/7.
    Tích hợp:
      - StreamReader: Auto-reconnect cho RTSP & looping video
      - ROIManager: Đa giác vỉa hè đa vùng
      - ObjectTracker: ByteTrack gán track_id ổn định
      - TemporalVerifier: Bộ lọc xác nhận 3.0s & Cooldown 60s
      - EvidenceSaver: Đóng dấu mộc tư pháp & lưu ảnh bằng chứng
      - ViolationDatabase: SQLite ghi nhận lịch sử vi phạm
    """
    print(BANNER)
    print(">> ĐANG KHỞI ĐỘNG CHẾ ĐỘ GIÁM SÁT (MONITOR MODE)...")
    print("-" * 78)

    from camera import StreamReader
    from utils.fps_tracker import session_rates
    from utils.visualizer import visible_detections
    from roi.source import ROIError, resolve_roi
    from tracking import TrackState
    from database import ViolationDatabase
    from evidence.recorder import EvidenceRecorder
    from utils import (
        FPSTracker,
        draw_fps_badge,
        draw_detection,
        mask_source_url,
        build_tracker_from_settings,
        build_checker_from_settings,
        build_verifier_from_settings,
    )

    # 1. Khởi tạo nguồn Camera / Video
    source = args.source
    if source is None:
        video_dir = "data/videos"
        files = [f for f in os.listdir(video_dir) if f.lower().endswith(('.mp4', '.avi', '.mov'))] if os.path.exists(video_dir) else []
        if files:
            source = os.path.join(video_dir, files[0])
        else:
            print("[LỖI] Không tìm thấy video nào trong thư mục data/videos/!")
            return False

    is_stream = isinstance(source, str) and source.lower().startswith(("rtsp://", "http://", "https://"))
    is_webcam = (isinstance(source, int) or (isinstance(source, str) and source.isdigit()))
    is_live_stream = is_stream or is_webcam
    if not is_stream and not is_webcam and not os.path.exists(str(source)):
        print(f"[LỖI] Tệp tin nguồn không tồn tại: {mask_source_url(source)}")
        return False

    is_image = isinstance(source, str) and source.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.webp'))

    # 2. Quản lý cấu hình ROI vỉa hè
    if is_live_stream and not args.config:
        print(f"[LỖI CẤU HÌNH] Nguồn camera trực tiếp '{mask_source_url(source)}' chưa được chỉ định cấu hình ROI.")
        print("Vui lòng truyền tường minh tham số: --config configs/roi_<camera_id>.json")
        return False
    try:
        roi_manager = resolve_roi(source, args.config, live=is_live_stream, image=is_image)
    except (OSError, ROIError) as exc:
        mode = "--edge-roi" if args.edge_roi else "monitor"
        raise ConfigError(f"{mode} cần ROI đúng nguồn. {exc}") from exc
    config_path = roi_manager.config_path
    total_pts = sum(len(p) for p in roi_manager.polygons)

    cfg = settings_for_cli(args)
    perf = cfg["performance"]
    frame_skip = perf["frame_skip"]
    sync_playback = perf["sync_playback"] and not is_live_stream
    target_fps = perf["target_fps"]
    tracker = build_tracker_from_settings(
        cfg, roi_polygons=roi_manager.polygons,
        allow_roi_crop=roi_manager.has_resolution,
    )

    def track_frame(frame):
        objects = tracker.track(frame)
        if args.edge_roi and tracker.last_roi_crop is None:
            raise ConfigError("--edge-roi không cắt được ảnh. Kiểm tra đa giác, độ đệm và độ phân giải ROI.")
        return objects

    checker = build_checker_from_settings(cfg)
    verifier = build_verifier_from_settings(cfg)
    evidence_saver = build_evidence_from_settings(cfg)
    db = ViolationDatabase(db_path=cfg["database"]["db_path"])
    recorder = EvidenceRecorder(db, evidence_saver, roi_manager.camera_id)

    sync_str = "Đồng bộ" if sync_playback else "Không khóa nhịp"
    if is_live_stream:
        sync_str = "Camera trực tiếp"
    elif is_image:
        sync_str = "Ảnh tĩnh"
    print(f"[*] Nguồn cấp dữ liệu : {mask_source_url(source)}")
    print(f"[*] Cấu hình Vỉa hè   : {config_path} ({len(roi_manager.polygons)} vùng vỉa hè, {total_pts} đỉnh)")
    print(f"[*] Model AI Detector : {model_label(cfg, tracker.model_path)} | {tracker.model_path} (Imgsz: {tracker.imgsz})")
    if cfg["enhancements"]["roi_recheck"]["enabled"]:
        print("[*] Xác minh ROI 640 px" if tracker.enable_roi_recheck else
              "[*] Bỏ qua xác minh ROI do thiếu độ phân giải ROI hoặc tắt lọc chuyển động.")
    if cfg["enhancements"]["roi_crop"]["enabled"]:
        if tracker.enable_roi_crop:
            print(f"[*] Cắt ảnh theo ROI khi phù hợp, đệm {tracker.roi_crop_padding_ratio:.1%} mỗi bên")
        else:
            print("[*] Dùng toàn cảnh do thiếu ROI đúng nguồn, độ phân giải hoặc callback")
    print(f"[*] Cấu hình Edge AI  : {model_runtime(tracker.model_path)} | {tracker.device} | Frame Skip: {frame_skip} | Playback: {sync_str}")
    print(f"[*] Ngưỡng tin cậy AI : {tracker.conf_threshold:.1%} (Kích hoạt: {tracker.activation_conf:.1%}, Duy trì: {tracker.retention_conf:.1%})")
    if tracker.spatial_adaptive:
        inside = max(tracker.activation_conf, tracker.conf_inside_roi)
        outside = max(tracker.activation_conf, tracker.conf_outside_roi)
        print(f"[*] Kích hoạt ID mới  : Trong ROI: {inside:.1%} | Ngoài ROI: {outside:.1%}")
    print(f"[*] Ngưỡng đè vỉa hè  : {checker.threshold:.1%}")
    gate = (f"{verifier.confirm_seconds:g}s quan sát" if verifier.confirm_seconds > 0
            else f"{verifier.confirm_frames} mẫu thật")
    print(f"[*] Bộ lọc thời gian  : {gate} | Cooldown: {verifier.cooldown_seconds:g}s")
    print("-" * 78)

    # 4. XỬ LÝ ẢNH TĨNH
    if is_image:
        print(">> Đang xử lý ảnh tĩnh...")
        frame = cv2.imread(source)
        if frame is None:
            print(f"[LỖI] Không thể đọc tệp ảnh: {source}")
            return False

        fh, fw = frame.shape[:2]
        roi_manager.validate_resolution(fw, fh)
        tracker.set_roi_polygons(roi_manager.polygons)

        tracked_objs = track_frame(frame)
        clean_frame = frame.copy()
        roi_manager.draw_overlay(frame, alpha=0.25)
        base_roi_frame = frame.copy()

        suspected_count = 0
        for obj in tracked_objs:
            box = obj["box"]
            track_id = obj["track_id"]
            conf = obj["conf"]
            sp = checker.check_multi(box, roi_manager.polygons)
            is_viol = sp["is_violation"]

            if is_viol:
                suspected_count += 1
                sw_idx = sp.get("sidewalk_index", 1)
                lbl = f"NGHI VAN VH#{sw_idx}: {sp['overlap_pct']}% (Anh tinh)"
                status = TrackState.SUSPECTED

                recorder.record(dict(obj, spatial_res=sp), clean_frame, base_roi_frame)
            else:
                lbl = f"HOP LE: {sp['overlap_pct']}%"
                status = TrackState.NORMAL

            draw_detection(frame, box, lbl, is_violation=is_viol, track_id=track_id, status=status)

        hud_text = f"Tong bien: {len(tracked_objs)} | Nghi van: {suspected_count} | Da luu: {recorder.saved_count}"
        cv2.putText(frame, hud_text, (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255) if suspected_count else (0, 255, 0), 2)
        print(f"[ẢNH TĨNH] Nghi vấn: {suspected_count} | Đã lưu: {recorder.saved_count} | "
              f"Trùng: {recorder.duplicate_count} | Lỗi: {recorder.failed_count}")

        if not args.headless:
            window_name = "CCTV Sidewalk Surveillance 2.0"
            cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
            h, w = frame.shape[:2]
            cv2.resizeWindow(window_name, min(w, 1024), min(h, 768))
            cv2.imshow(window_name, frame)
            cv2.waitKey(0)
            cv2.destroyAllWindows()
        return recorder.failed_count == 0

    # 5. XỬ LÝ LUỒNG VIDEO / RTSP / WEBCAM LIÊN TỤC
    loop_video = getattr(args, "loop", False)
    reader = None
    frame_count = inference_count = 0
    started_at = None
    fps_tracker = FPSTracker(alpha=0.15)
    stream_failed = False
    rec_delay = cfg["camera"]["reconnect_delay"]
    max_ret = cfg["camera"]["max_retries"]
    try:
        reader = StreamReader(source=source, reconnect_delay=rec_delay, max_retries=max_ret, loop=loop_video)
        if not is_live_stream and reader.video:
            warning = reader.video.sampling_warning(frame_skip, verifier.max_observation_gap_seconds)
            if warning:
                print(f"[CẢNH BÁO VIDEO] {warning}")
            # Tốc độ phát chỉ điều khiển chờ. Không dùng nó để tính thời gian vi phạm.
            if args.target_fps is None:
                target_fps = min(target_fps, reader.fps)
            if sync_playback:
                print(f"[*] Tốc độ nguồn {reader.fps:g} FPS, nhịp phát {target_fps:g} FPS.")
        # Chờ khung hợp lệ đầu tiên trước khi lấy FPS, kể cả sau lỗi mở ban đầu.
        window_name = "CCTV Sidewalk Surveillance 2.0 (ByteTrack + Temporal Verifier)"

        if not args.headless:
            cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(window_name, min(reader.width, 1024), min(reader.height, 768))

        source_kind = "camera trực tiếp" if is_live_stream else "tệp video"
        controls = "Không mở cửa sổ video." if args.headless else "Nhấn 'q' hoặc 'ESC' trong cửa sổ video để dừng."
        print(f">> Đang xử lý {source_kind}. {controls}")
        roi_validated = False

        last_verified_render = []
        last_confirmed_count = 0
        last_suspected_count = 0
        last_moving_count = 0
        last_object_count = 0

        target_frame_interval = 1.0 / target_fps if target_fps > 0 else 0.04167

        session_frame = 0
        previous_status = None
        # Đo từ trước lần đọc đầu tiên. Lặp tệp và nối lại camera chỉ đặt lại EMA.
        started_at = time.perf_counter()
        while True:
            loop_start_time = time.perf_counter()
            ret, frame = reader.read()
            if not ret or frame is None:
                if reader.pending:
                    if previous_status != reader.status:
                        msg = "DANG KET NOI LAI CAMERA" if reader.status == "reconnecting" else "DANG CHO KHUNG HINH MOI"
                        if reader.status == "reconnecting":
                            print("[CẢNH BÁO MẤT LUỒNG] Đang kết nối lại camera.")
                        if not args.headless:
                            blank = np.zeros((reader.height, reader.width, 3), dtype=np.uint8)
                            cv2.putText(blank, msg, (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                                        (0, 190, 255), 2, cv2.LINE_AA)
                            cv2.imshow(window_name, blank)
                        previous_status = reader.status
                    if not args.headless and (cv2.waitKey(10) & 0xFF) in (ord('q'), 27):
                        break
                    continue
                if reader.status == "eof" and not loop_video:
                    if reader.video.count_verified:
                        print(">> Đã đọc hết tệp video, kết thúc giám sát.")
                    else:
                        print(">> Đã ngừng giải mã. Chưa xác minh được tổng số khung.")
                else:
                    stream_failed = True
                    detail = "Mất nguồn camera." if is_live_stream else reader.error_message
                    print(f"[LỖI] {detail}")
                break
            previous_status = reader.status

            if reader.looped or reader.discontinuity:
                tracker.reset()
                verifier.reset()
                recorder.reset_views()
                last_verified_render.clear()
                last_confirmed_count = last_suspected_count = last_moving_count = last_object_count = 0
                session_frame = 0
                fps_tracker = FPSTracker(alpha=0.15)
                print("[INFO] Luồng gián đoạn hoặc video lặp. Bắt đầu chuỗi quan sát mới.")

            if session_frame == 0:
                fh, fw = frame.shape[:2]
                if roi_validated:
                    # Co giãn từ đa giác gốc, cả khi camera trở về độ phân giải ban đầu.
                    roi_manager.adapt_to_resolution(fw, fh)
                else:
                    roi_manager.validate_resolution(fw, fh)
                    roi_validated = True
                tracker.set_roi_polygons(roi_manager.polygons)
                effective_fps = reader.fps / (frame_skip + 1)
                tracker.adapt_to_effective_fps(effective_fps)
                verifier.adapt_to_effective_fps(effective_fps)

            fps_val = fps_tracker.update()
            frame_count += 1
            is_infer_frame = session_frame % (frame_skip + 1) == 0
            session_frame += 1

            if is_infer_frame:
                tracked_objects = track_frame(frame)
                inference_count += 1
                clean_frame = frame.copy()
                roi_manager.draw_overlay(frame, alpha=0.25)
                base_roi_frame = frame.copy()
                # Thời gian quan sát độc lập với độ trễ xử lý và thay đổi đồng hồ hệ thống.
                current_ts = reader.captured_at
                verified_objects = verifier.process_frame(
                    tracked_objects, checker, roi_manager.polygons, current_timestamp=current_ts,
                    defer_alerts=True, **recheck_options(tracker, clean_frame),
                )
                verified_objects = visible_detections(verified_objects)
                recorder.observe(verified_objects, clean_frame, current_ts)

                current_frame_confirmed = 0
                current_frame_suspected = 0
                current_frame_moving = 0
                last_verified_render = []

                for item in verified_objects:
                    box = item["box"]
                    track_id = item["track_id"]
                    sp = item["spatial_res"]
                    temporal_status = item["temporal_status"]
                    progress = (f"{item['violation_seconds']:.1f}/{verifier.confirm_seconds:g}s"
                                if verifier.confirm_seconds > 0
                                else f"{item['violation_frames']}/{verifier.confirm_frames}")
                    is_new_alert = item["is_new_alert"]

                    if temporal_status == TrackState.CONFIRMED:
                        current_frame_confirmed += 1
                        sw_idx = sp.get("sidewalk_index", 1)
                        label = f"CANH BAO VH#{sw_idx} ({sp['overlap_pct']}%)"

                        if is_new_alert:
                            delivered = recorder.record(item, clean_frame, base_roi_frame)
                            had_unresolved = bool(verifier.unresolved_alerts)
                            verifier.finish_alert(track_id, delivered)
                            if not had_unresolved and verifier.unresolved_alerts:
                                print("[LƯU TRỮ GIÁN ĐOẠN] Chưa lưu đủ bằng chứng. "
                                      "Tiếp tục giám sát và thử lại khi còn theo dõi được biển.", flush=True)
                            elif had_unresolved and not verifier.unresolved_alerts:
                                print("[LƯU TRỮ PHỤC HỒI] Tất cả sự kiện đã có hồ sơ.", flush=True)

                    elif item.get("is_moving", False) or temporal_status == TrackState.MOVING:
                        current_frame_moving += 1
                        reason = item.get("suspect_reason", "DI CHUYEN")
                        label = f"[BO QUA] {reason}"
                        temporal_status = TrackState.MOVING
                    elif temporal_status == TrackState.SUSPECTED:
                        current_frame_suspected += 1
                        reason = item.get("suspect_reason", "")
                        detail = f" [{reason}]" if reason else ""
                        label = f"NGHI VAN{detail} ({progress})"
                    else:
                        label = f"HOP LE ({sp['overlap_pct']}%)"

                    draw_detection(frame, box, label, track_id=track_id, status=temporal_status)
                    last_verified_render.append((box, label, track_id, temporal_status))

                last_confirmed_count = current_frame_confirmed
                last_suspected_count = current_frame_suspected
                last_moving_count = current_frame_moving
                last_object_count = len(verified_objects)

            else:
                roi_manager.draw_overlay(frame, alpha=0.25)
                for (box, label, track_id, temporal_status) in last_verified_render:
                    draw_detection(frame, box, label, track_id=track_id, status=temporal_status)
                current_frame_confirmed = last_confirmed_count
                current_frame_suspected = last_suspected_count
                current_frame_moving = last_moving_count

            draw_fps_badge(frame, fps_val, reader.fps, estimated=reader.fps_estimated)

            obj_cnt = len(verified_objects) if is_infer_frame else last_object_count
            hud_text = f"Bien: {obj_cnt} | Nghi van: {current_frame_suspected} | Di chuyen: {current_frame_moving} | CANH BAO: {current_frame_confirmed}"
            hud_color = (0, 0, 255) if current_frame_confirmed > 0 else ((0, 165, 255) if current_frame_suspected > 0 else (0, 255, 0))
            cv2.putText(frame, hud_text, (max(10, reader.width - 560), 32),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.60, hud_color, 2, cv2.LINE_AA)
            if verifier.unresolved_alerts and not args.headless:
                cv2.putText(frame, f"CHUA LUU BANG CHUNG: {verifier.unresolved_alerts}", (15, 65),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 0, 255), 2, cv2.LINE_AA)

            if args.max_frames and frame_count >= args.max_frames:
                print(f"[INFO] Đã đạt giới hạn {args.max_frames} frames chỉ định. Dừng giám sát.")
                break

            proc_elapsed = time.perf_counter() - loop_start_time
            remaining_sleep = target_frame_interval - proc_elapsed

            if not args.headless:
                cv2.imshow(window_name, frame)
                if sync_playback and remaining_sleep > 0.001:
                    wait_ms = max(1, int(remaining_sleep * 1000))
                else:
                    wait_ms = 1
                key = cv2.waitKey(wait_ms) & 0xFF
                if key == ord('q') or key == 27:
                    break
            else:
                if sync_playback and remaining_sleep > 0.001:
                    time.sleep(remaining_sleep)

    finally:
        elapsed = time.perf_counter() - started_at if started_at is not None else 0.0
        rates = session_rates(frame_count, inference_count, elapsed)
        source_label = "chưa có khung"
        if reader is not None:
            if frame_count:
                source_label = f"{reader.fps:g} FPS"
                if reader.fps_estimated:
                    source_label += " (ước lượng)"
            reader.release()
        if not args.headless:
            cv2.destroyAllWindows()
        print("-" * 78)
        print("TỔNG KẾT PHIÊN GIÁM SÁT:")
        print(f"  • Tổng số khung hình đã xử lý            : {frame_count}")
        print(f"  • Nhịp phát                              : {sync_str}")
        print(f"  • FPS nguồn gần nhất                     : {source_label}")
        print(f"  • Thời gian đo toàn phiên                : {rates['elapsed_sec']:.6f} s")
        print(f"  • Tốc độ xử lý trung bình                : {rates['processing_fps']:.3f} FPS")
        print(f"  • Số lượt suy luận AI                    : {inference_count}")
        print(f"  • Tần suất suy luận AI                   : {rates['inference_hz']:.3f} Hz")
        print(f"  • Tổng số hồ sơ cảnh báo đã lưu  : {recorder.saved_count}")
        print(f"  • Lượt bỏ qua do trùng hồ sơ             : {recorder.duplicate_count}")
        print(f"  • Lượt lưu thất bại sau khi thử lại      : {recorder.failed_count}")
        print(f"  • Sự kiện chưa lưu được: {verifier.unresolved_alerts}")
        print("[INFO] Đã giải phóng tài nguyên.")
        print("=" * 78)

    if stream_failed:
        reason = "mất luồng camera" if is_live_stream else "không đọc trọn tệp video"
        print(f"[LỖI THOÁT] Dừng do {reason} (Exit Code: 1).")
    if verifier.unresolved_alerts:
        print(f"[LỖI THOÁT] Còn {verifier.unresolved_alerts} sự kiện chưa lưu được bằng chứng. "
              "Kiểm tra thư mục ảnh và cơ sở dữ liệu.")
    return not stream_failed and verifier.unresolved_alerts == 0


def run_dashboard_mode(args):
    """Chế độ 2: Khởi chạy Web Dashboard."""
    print(BANNER)
    print(">> ĐANG KHỞI ĐỘNG WEB DASHBOARD TRỰC QUAN...")
    from dashboard.web_app import run_dashboard
    run_dashboard(port=args.port, cfg=settings_for_cli(args), interactive=args.demo_web)


def run_roi_mode(args):
    """Chế độ 3: Khởi chạy công cụ vẽ & cấu hình vỉa hè đa vùng (Multi-ROI)."""
    print(BANNER)
    if getattr(args, "opencv", False):
        print(">> ĐANG KHỞI ĐỘNG CÔNG CỤ OPENCV VẼ VÙNG VỈA HÈ...")
        source = args.source
        if source is None:
            video_dir = "data/videos"
            files = [f for f in os.listdir(video_dir) if f.lower().endswith(('.mp4', '.avi', '.mov'))] if os.path.exists(video_dir) else []
            source = os.path.join(video_dir, files[0]) if files else "data/videos/sample_cctv.mp4"

        from roi_drawer import run_roi_tool
        return run_roi_tool(source, args.config)
    else:
        print(">> ĐANG KHỞI ĐỘNG WEB ROI STUDIO (TRỰC QUAN - QUẢN LÝ TẤT CẢ VIDEO)...")
        print(">> Chuyển đổi video và lưu cấu hình trực tiếp trên Web Dashboard mà không cần gõ lệnh terminal.")
        from dashboard.web_app import run_dashboard
        run_dashboard(port=args.port, initial_tab="roi", cfg=settings_for_cli(args),
                      interactive=args.demo_web)


def run_benchmark_mode(args):
    """Chế độ 4: Thực nghiệm & Đo đạc chỉ số (Benchmark & Latency Breakdown)."""
    print(BANNER)
    from evaluation import SystemBenchmark
    from camera.video_file import VideoReadError
    bench = SystemBenchmark(
        source=args.source,
        config_path=args.config,
        cfg=settings_for_cli(args),
        num_frames=SystemBenchmark.DEFAULT_FRAMES if args.max_frames is None else args.max_frames,
    )
    try:
        res = bench.run_benchmark(verbose=True)
        report_file = getattr(args, "report", None) or "artifacts/evaluation/benchmark_report.md"
        bench.export_markdown_report(res, output_file=report_file)
    except VideoReadError as exc:
        print(f"[LỖI VIDEO] {exc}")
        return False


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="CCTV Sidewalk Signboard Surveillance System (Version 2.0)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ví dụ sử dụng:
  # 1. Giám sát từ video mẫu hoặc camera RTSP:
  python main.py --mode monitor --source data/videos/videotesst2.mp4
  python main.py --mode monitor --source rtsp://192.168.1.10:554/stream1 --config configs/roi_cam1.json

  # 2. Khởi chạy Web Dashboard xem lịch sử & bằng chứng vi phạm:
  python main.py --mode dashboard --port 8501

  # 3. Vẽ cấu hình vỉa hè mới cho camera:
  python main.py --mode roi --opencv --source data/videos/sample_cctv.mp4
        """
    )

    parser.add_argument("--mode", choices=["monitor", "dashboard", "roi", "benchmark"], default="monitor",
                        help="Chế độ hoạt động của hệ thống (mặc định: monitor)")
    parser.add_argument("--source", type=str, default=None,
                        help="Nguồn camera: Đường dẫn video, URL RTSP, số webcam (0, 1) hoặc ảnh tĩnh")
    parser.add_argument("--config", type=str, default=None,
                        help="Đường dẫn tệp cấu hình tọa độ vỉa hè JSON (Mặc định tự động chọn)")
    parser.add_argument("--model", type=str, default=None,
                        help="Đường dẫn trọng số cụ thể, được ưu tiên hơn --onnx và --edge")
    parser.add_argument("--conf", type=float, default=None,
                        help="Ghi đè ngưỡng kích hoạt ID mới, vẫn áp dụng sàn ngoài ROI")
    parser.add_argument("--overlap", type=float, default=None,
                        help="Ghi đè spatial.overlap_threshold")
    parser.add_argument("--confirm-frames", type=int, default=None,
                        help="Số mẫu thật khi temporal.confirm_seconds = 0")
    parser.add_argument("--cooldown", type=float, default=None,
                        help="Ghi đè temporal.cooldown_seconds")
    parser.add_argument("--max-frames", type=int, default=None,
                        help="Giới hạn số khung. Benchmark yêu cầu số nguyên dương, mặc định 100.")
    parser.add_argument("--report", type=str, default="artifacts/evaluation/benchmark_report.md",
                        help="Đường dẫn file xuất báo cáo Markdown khi chạy benchmark")
    parser.add_argument("--evidence-dir", help="Ghi đè evidence.base_dir")
    parser.add_argument("--db", help="Ghi đè database.db_path")
    parser.add_argument("--port", type=int, default=8501,
                        help="Cổng mở Web Dashboard (mặc định: 8501)")
    parser.add_argument("--demo-web", action="store_true",
                        help="Mở trình duyệt và dừng máy chủ khi nhấn Enter trong cửa sổ demo")
    parser.add_argument("--edge", action="store_true",
                        help="Ưu tiên ONNX và đồng bộ nhịp video, giữ imgsz và frame_skip theo cấu hình")
    parser.add_argument("--edge-roi", action="store_true",
                        help="Monitor với ONNX, cắt ROI và performance.pi4_frame_skip. Đồng bộ khi phát tệp.")
    parser.add_argument("--onnx", action="store_true",
                        help="Ưu tiên detector.onnx_path khi có tệp ONNX")
    parser.add_argument("--fixed-640", action="store_true",
                        help="Giữ đầu vào ở 640 px, tắt pha xác nhận đa tỉ lệ")
    parser.add_argument("--imgsz", type=int, default=None,
                        help="Ghi đè detector.imgsz")
    parser.add_argument("--roi-recheck", action=argparse.BooleanOptionalAction, default=None,
                        help="Xác minh thêm biển tĩnh có độ tin cậy thấp bằng ROI 640 px (cần toàn khung)")
    parser.add_argument("--roi-crop", action=argparse.BooleanOptionalAction, default=None,
                        help="Bật/tắt cắt vùng vỉa hè trước suy luận cho phiên này")
    parser.add_argument("--skip-frames", type=int, default=None,
                        help="Ghi đè performance.frame_skip. Benchmark luôn đo từng khung (0)")
    parser.add_argument("--sync-fps", action="store_true",
                        help="Khóa nhịp FPS thời gian thực chuẩn 1.0x (tiết kiệm CPU, mặc định bật cho video)")
    parser.add_argument("--loop", action="store_true",
                        help="Tự động tua lại đầu video khi chạy hết (mặc định tắt: dừng khi hết video)")
    parser.add_argument("--no-sync", action="store_true",
                        help="Tắt khóa nhịp FPS để chạy hết công suất phần cứng (Benchmark mode)")
    parser.add_argument("--target-fps", type=float, default=None,
                        help="Đặt nhịp phát tệp khi đồng bộ, độc lập với đồng hồ xét vi phạm")
    parser.add_argument("--allow-moving", action="store_true",
                        help="Tắt bộ lọc đứng yên (cho phép bắt vi phạm ngay cả khi camera rung lắc/quay di động)")
    parser.add_argument("--max-displacement", type=float, default=None,
                        help="Độ dời tâm tối đa theo pixel, lấy từ enhancements.motion_filter")
    parser.add_argument("--min-avg-conf", type=float, default=None,
                        help="Ghi đè temporal.min_avg_confidence")
    parser.add_argument("--headless", action="store_true",
                        help="Chạy ở chế độ không mở cửa sổ giao diện OpenCV (cho server)")
    parser.add_argument("--opencv", action="store_true",
                        help="Dùng công cụ vẽ ROI bằng cửa sổ OpenCV cũ thay vì Web ROI Studio")

    args = parser.parse_args(argv)
    if args.fixed_640:
        if args.imgsz not in (None, 640):
            parser.error("--fixed-640 không dùng với kích thước khác 640")
        args.imgsz = 640

    if args.demo_web and (args.mode not in ("roi", "dashboard") or args.opencv):
        parser.error("--demo-web chỉ dùng với Dashboard hoặc ROI Studio trên Web")
    if args.edge_roi and (args.mode != "monitor" or args.roi_crop is False):
        parser.error("--edge-roi chỉ dùng cho monitor và không đi cùng --no-roi-crop")
    if args.mode == "benchmark" and args.skip_frames not in (None, 0):
        parser.error("Benchmark đo từng khung, chỉ hỗ trợ --skip-frames 0")
    if args.mode == "benchmark" and args.max_frames is not None and args.max_frames <= 0:
        parser.error("Benchmark yêu cầu --max-frames là số nguyên dương.")
    success = True
    try:
        if args.mode == "monitor":
            success = run_monitor_mode(args)
        elif args.mode == "dashboard":
            run_dashboard_mode(args)
        elif args.mode == "roi":
            success = run_roi_mode(args)
        elif args.mode == "benchmark":
            success = run_benchmark_mode(args)
    except ConfigError as exc:
        parser.error(f"Lỗi cấu hình - {exc}")

    if success is False:
        sys.exit(1)


if __name__ == "__main__":
    main()
