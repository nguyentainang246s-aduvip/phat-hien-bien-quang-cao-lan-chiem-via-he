"""
==============================================================================
ĐỒ ÁN TỐT NGHIỆP: PHÁT HIỆN BIỂN HIỆU/BIỂN QUẢNG CÁO LẤN CHIẾM VỈA HÈ QUA CCTV
Module: src/evaluation/stress_test_synthetic.py

Phụ lục Kiểm thử Stress-Test Đa Vỉa Hè (Multi-ROI) trên 3 video mô phỏng tổng hợp
(videotest4.mp4, videotest5.mp4, videotest6.mp4).

Các clip thử tải và clip có nhãn đều mô phỏng góc nhìn CCTV bằng AI.
Chạy evaluate_videos.py để chấm F1 trên sáu clip với Ground Truth v1.1.
  - Mục đích: kiểm chứng khả năng xử lý Multi-ROI 2 bên vỉa hè, tốc độ suy luận CPU
    khi khung hình có 5–12 biển đồng thời, và khả năng chống spam cảnh báo của
    Spatial Cooldown (R <= 50px) khi xảy ra ID-switch do xe máy che khuất.
==============================================================================
"""

import hashlib
import json
import os
import platform
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC_DIR = os.path.join(ROOT_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

if __name__ == "__main__":
    from evaluation_cli import prepare_run, run_cli
    destination = prepare_run("stress", "Thử tải ba clip mô phỏng nhiều vùng ROI, xuất JSON và Markdown.")

import numpy as np

from camera.video_file import open_video
from roi.roi_manager import ROIManager
from tracking.verifier import TrackState
from utils.fps_tracker import session_rates
from utils.config_loader import (
    load_settings, pipeline_metadata, recheck_options,
    resolve_model_path,
    build_tracker_from_settings,
    build_checker_from_settings,
    build_verifier_from_settings,
)

from video_catalog import STRESS, metadata, verified_group

JSON_OUTPUT = os.path.join("artifacts", "evaluation", "synthetic_stress_test_results.json")
REPORT_OUTPUT = os.path.join("docs", "reports", "BAO_CAO_STRESS_TEST_MULTI_ROI_SYNTHETIC.md")

def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run_synthetic_stress_test(*, out_dir=None) -> dict:
    json_output, report_output = JSON_OUTPUT, REPORT_OUTPUT
    if out_dir is not None:
        json_output = os.path.join(out_dir, os.path.basename(json_output))
        report_output = os.path.join(out_dir, os.path.basename(report_output))
    group = verified_group(STRESS)
    cfg = load_settings()
    model_path = resolve_model_path(cfg)
    frame_skip = cfg["performance"]["frame_skip"]
    imgsz = cfg["detector"]["imgsz"]

    videos_out = []
    all_tracker_ms = []
    all_fps = []
    total_frames_all = 0
    total_duration_all = 0.0
    total_confirmed_tracks_all = 0
    total_unique_alerts_all = 0
    suppressed_all = 0

    for item in group:
        vid_id = item["video_id"]
        vpath = item["video_path"]
        rpath = item["roi_path"]
        if not os.path.exists(vpath) or not os.path.exists(rpath):
            raise FileNotFoundError(f"Thiếu video hoặc ROI: {vpath} / {rpath}")

        with open_video(vpath) as video:
            fps = video.fps
            w, h = video.width, video.height
            warning = video.sampling_warning(frame_skip, cfg["temporal"]["max_observation_gap_seconds"])
            if warning:
                print(f"[CẢNH BÁO VIDEO] {warning}")

            roi_mgr = ROIManager(rpath)
            roi_mgr.validate_resolution(w, h)
            eff_fps = fps / (frame_skip + 1) if frame_skip > 0 else fps

            tracker = build_tracker_from_settings(
                cfg,
                model_path=model_path,
                imgsz=imgsz,
                roi_polygons=roi_mgr.polygons,
                effective_fps=eff_fps, allow_roi_crop=roi_mgr.has_resolution,
            )
            checker = build_checker_from_settings(cfg)
            verifier = build_verifier_from_settings(cfg, source_fps=eff_fps)

            tracks = {}
            tracker_lat_ms = []
            verifier_lat_ms = []
            unique_alerts = []
            coasted_boxes_blocked = 0

            t_start = time.perf_counter()
            f_idx = inference_count = 0
            while True:
                ret, frame = video.read()
                if not ret or frame is None:
                    break
                f_idx = video.decoded
                if frame_skip > 0 and (f_idx % (frame_skip + 1) != 1):
                    continue

                sim_ts = video.timestamp
                t1 = time.perf_counter()
                tracked = tracker.track(frame, imgsz=imgsz, roi_polygons=roi_mgr.polygons)
                inference_count += 1
                t2 = time.perf_counter()
                verified = verifier.process_frame(tracked, checker, roi_mgr.polygons,
                                                  current_timestamp=sim_ts, **recheck_options(tracker, frame))
                t3 = time.perf_counter()

                # Loại bỏ frame khởi động đầu tiên khỏi thống kê latency ổn định
                if len(tracker_lat_ms) > 0 or f_idx > (frame_skip + 1):
                    tracker_lat_ms.append((t2 - t1) * 1000.0)
                    verifier_lat_ms.append((t3 - t2) * 1000.0)

                for obj in verified:
                    if obj.get("is_coasted", False):
                        coasted_boxes_blocked += 1
                        continue
                    tid = obj["track_id"]
                    if tid <= 0:
                        continue
                    sp = obj["spatial_res"]
                    st = obj["temporal_status"]
                    if obj.get("is_new_alert", False):
                        unique_alerts.append({
                            "track_id": tid,
                            "timestamp_sec": round(sim_ts, 2),
                            "box": list(obj["box"]),
                            "overlap_pct": sp["overlap_pct"],
                        })
                    if tid not in tracks:
                        tracks[tid] = {
                            "boxes": [],
                            "confs": [],
                            "overlaps": [],
                            "first_sec": round(sim_ts, 2),
                            "last_sec": round(sim_ts, 2),
                            "final_status": st,
                            "ever_confirmed": False,
                        }
                    rec = tracks[tid]
                    rec["boxes"].append(obj["box"])
                    rec["confs"].append(obj["conf"])
                    rec["overlaps"].append(sp["overlap_pct"])
                    rec["last_sec"] = round(sim_ts, 2)
                    if st == TrackState.CONFIRMED:
                        rec["ever_confirmed"] = True
                        rec["final_status"] = TrackState.CONFIRMED
                    elif not rec["ever_confirmed"]:
                        rec["final_status"] = st

            elapsed = time.perf_counter() - t_start
        total_frames = video.decoded
        duration_sec = round(video.timestamp, 2)

        rates = session_rates(total_frames, inference_count, elapsed)
        throughput_fps = round(rates["processing_fps"], 1)
        all_fps.append(throughput_fps)
        all_tracker_ms.extend(tracker_lat_ms)
        total_frames_all += total_frames
        total_duration_all += duration_sec

        track_rows = []
        confirmed_cnt = 0
        suspected_cnt = 0
        normal_cnt = 0
        for tid, rec in sorted(tracks.items()):
            med_box = [int(np.median([b[i] for b in rec["boxes"]])) for i in range(4)]
            st = rec["final_status"]
            if st == TrackState.CONFIRMED:
                confirmed_cnt += 1
            elif st == TrackState.SUSPECTED:
                suspected_cnt += 1
            else:
                normal_cnt += 1
            track_rows.append({
                "track_id": tid,
                "detections": len(rec["boxes"]),
                "time_range_sec": [rec["first_sec"], rec["last_sec"]],
                "avg_conf": round(float(np.mean(rec["confs"])), 3),
                "avg_overlap_pct": round(float(np.mean(rec["overlaps"])), 1),
                "final_status": st,
                "median_box_xyxy": med_box,
            })

        total_confirmed_tracks_all += confirmed_cnt
        total_unique_alerts_all += len(unique_alerts)
        suppressed_all += verifier.suppressed_count

        v_summary = {
            "video_id": vid_id,
            "source_type": item["source_type"],
            "purpose": STRESS,
            "video_sha256": item["sha256"],
            "video_path": vpath,
            "roi_path": rpath,
            "roi_regions": len(roi_mgr.polygons),
            "roi_sha256": _sha256_file(rpath),
            "scenario": item["scenario"],
            "resolution": f"{w}x{h}",
            "fps": round(fps, 2),
            "total_frames": total_frames,
            "video_timing": video.metadata(),
            "duration_sec": duration_sec,
            **rates,
            "sync_playback": False,
            "throughput_fps": throughput_fps,
            "tracker_mean_ms": round(float(np.mean(tracker_lat_ms)), 2) if tracker_lat_ms else 0.0,
            "tracker_p50_ms": round(float(np.median(tracker_lat_ms)), 2) if tracker_lat_ms else 0.0,
            "tracker_p95_ms": round(float(np.percentile(tracker_lat_ms, 95)), 2) if tracker_lat_ms else 0.0,
            "verifier_mean_ms": round(float(np.mean(verifier_lat_ms)), 2) if verifier_lat_ms else 0.0,
            "total_tracks": len(track_rows),
            "confirmed_tracks": confirmed_cnt,
            "suspected_tracks": suspected_cnt,
            "normal_tracks": normal_cnt,
            "unique_new_alerts_after_spatial_cooldown": len(unique_alerts),
            "duplicate_alerts_suppressed_by_spatial_cooldown": verifier.suppressed_count,
            "coasted_boxes_blocked": coasted_boxes_blocked,
            "unique_alerts": unique_alerts,
            "tracks": track_rows,
        }
        videos_out.append(v_summary)
        print(
            f"[STRESS-TEST] {vid_id}: {throughput_fps} FPS | AI {rates['inference_hz']:.2f} Hz | AI+Track mean={v_summary['tracker_mean_ms']}ms | "
            f"ROI={v_summary['roi_regions']} vùng | Confirmed tracks={confirmed_cnt} -> "
            f"Unique Alerts (sau Spatial Cooldown)={len(unique_alerts)} | Coasted blocked={coasted_boxes_blocked}"
        )

    result = {
        "metadata": {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            **metadata(STRESS),
            "hardware_cpu": platform.processor(),
            "platform": platform.platform(),
            "model_path": model_path,
            **pipeline_metadata(tracker, checker, verifier, frame_skip),
            "spatial_cooldown_radius_px": verifier.spatial_cooldown_radius,
        },
        "aggregate": {
            "num_videos": len(videos_out),
            "total_frames": total_frames_all,
            "total_duration_sec": round(total_duration_all, 2),
            "throughput_fps_min": round(min(all_fps), 1),
            "throughput_fps_max": round(max(all_fps), 1),
            "tracker_mean_ms": round(float(np.mean(all_tracker_ms)), 2) if all_tracker_ms else 0.0,
            "tracker_p50_ms": round(float(np.median(all_tracker_ms)), 2) if all_tracker_ms else 0.0,
            "total_confirmed_tracks": total_confirmed_tracks_all,
            "total_unique_alerts_after_spatial_cooldown": total_unique_alerts_all,
            "duplicate_alerts_suppressed_by_spatial_cooldown": suppressed_all,
        },
        "videos": videos_out,
    }

    os.makedirs(os.path.dirname(json_output), exist_ok=True)
    with open(json_output, "w", encoding="utf-8") as jf:
        json.dump(result, jf, ensure_ascii=False, indent=2)

    _export_markdown_report(result, report_output, json_output)
    print(f"[EXPORT] JSON: {json_output}")
    print(f"[EXPORT] Report: {report_output}")
    return result


def _export_markdown_report(data: dict, out_path: str, json_output: str):
    meta = data["metadata"]
    agg = data["aggregate"]
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("# PHỤ LỤC THỰC NGHIỆM: STRESS-TEST ĐA VỈA HÈ (MULTI-ROI) TRÊN VIDEO MÔ PHỎNG TỔNG HỢP\n\n")
        f.write(f"> **Thời gian chạy kiểm thử:** {meta['timestamp']}  \n")
        f.write(f"> **Script tái lập:** `src/evaluation/stress_test_synthetic.py` | **Dữ liệu JSON:** `{json_output}`  \n")
        f.write(f"> **Cấu hình đồng nhất:** `{meta['model_path']}` @ `{meta['imgsz']}px`, `frame_skip={meta['frame_skip']}`, `Spatial Adaptive={meta['spatial_adaptive_enabled']}`, `confirm_seconds={meta['confirm_seconds']}s`, `spatial_cooldown_radius={meta['spatial_cooldown_radius_px']}px`.\n\n")

        f.write("> [!IMPORTANT]\n")
        f.write("> **Tuyên bố minh bạch dữ liệu (Academic Integrity Disclosure):**  \n")
        f.write(f"> {meta['academic_disclosure']}\n\n")
        for v in data["videos"]:
            f.write(f"* `{v['video_path']}` — SHA-256 `{v['video_sha256']}`\n")
        f.write("\n")
        f.write("---\n\n")

        f.write("## 1. Tổng Hợp Hiệu Năng & Khả Năng Khử Trùng Lặp Stress-Test\n\n")
        f.write("| Chỉ số Stress-Test | Giá trị đo được | Ghi chú kỹ thuật |\n")
        f.write("| :--- | :---: | :--- |\n")
        f.write(f"| **Quy mô tập mô phỏng** | **{agg['num_videos']} videos ({agg['total_frames']} frames / {agg['total_duration_sec']}s)** | Đếm số khung giải mã thực tế của từng tệp |\n")
        f.write(f"| **Thông lượng Pipeline** | **{agg['throughput_fps_min']} – {agg['throughput_fps_max']} FPS** | {meta['runtime']} · {meta['device']} · frame_skip={meta['frame_skip']} |\n")
        f.write(f"| **Độ trễ AI + ByteTrack (Mean / p50)** | **{agg['tracker_mean_ms']} ms / {agg['tracker_p50_ms']} ms** | Loại trừ frame khởi động đầu tiên |\n")
        f.write(f"| **Tổng số Track đạt `CONFIRMED`** | **{agg['total_confirmed_tracks']} tracks** | Bao gồm các track có ID-switch khi xe máy đi ngang che khuất |\n")
        f.write(f"| **Tổng số Hồ sơ Cảnh báo Duy nhất (`is_new_alert`)** | **{agg['total_unique_alerts_after_spatial_cooldown']} sự kiện** | Sau bộ lọc `Spatial Cooldown (R <= {meta['spatial_cooldown_radius_px']:.0f}px)` |\n")
        f.write(f"| **Chuỗi bị chặn bởi cooldown** | **{agg['duplicate_alerts_suppressed_by_spatial_cooldown']} chuỗi** | Mỗi chuỗi tính một lần khi bị chặn, kể cả khi có thể phát cảnh báo sau đó |\n\n")

        f.write("---\n\n")
        f.write("## 2. Kết Quả Chi Tiết Từng Kịch Bản Mô Phỏng\n\n")
        for v in data["videos"]:
            f.write(f"### {v['video_id']} (`{v['video_path']}` — {v['roi_regions']} vùng ROI)\n")
            f.write(f"* **Kịch bản kiểm thử:** {v['scenario']}\n")
            f.write(f"* **Cấu hình ROI:** `{v['roi_path']}` (SHA-256: `{v['roi_sha256']}`)\n")
            f.write(
                f"* **Hiệu năng:** Nguồn {'~' if v['video_timing']['fps_estimated'] else ''}{v['fps']} FPS, xử lý không khóa nhịp **{v['throughput_fps']} FPS**, AI {v['inference_hz']:.2f} Hz ({v['inference_count']} lượt / {v['elapsed_sec']:.3f} s) &bull; "
                f"AI+Tracker Mean = **{v['tracker_mean_ms']} ms** (p50: {v['tracker_p50_ms']} ms, p95: {v['tracker_p95_ms']} ms) &bull; "
                f"Verifier Mean = **{v['verifier_mean_ms']} ms**\n"
            )
            f.write(
                f"* **Kết quả bám vết & chống spam:** {v['total_tracks']} tracks "
                f"(**{v['confirmed_tracks']} CONFIRMED**, {v['suspected_tracks']} SUSPECTED, {v['normal_tracks']} NORMAL) "
                f"-> **{v['unique_new_alerts_after_spatial_cooldown']} cảnh báo duy nhất** sau `Spatial Cooldown`; "
                f"chặn **{v['coasted_boxes_blocked']}** lượt hộp ảo `is_coasted=True` không cộng khống thời gian.\n\n"
            )
            f.write("| Track ID | Số detections | Khoảng thời gian (s) | Conf TB | Overlap TB | Trạng thái cuối | Tọa độ hộp trung vị `[x1,y1,x2,y2]` |\n")
            f.write("| :---: | :---: | :---: | :---: | :---: | :---: | :--- |\n")
            for tr in v["tracks"]:
                f.write(
                    f"| **#{tr['track_id']}** | {tr['detections']} | {tr['time_range_sec'][0]:.1f}–{tr['time_range_sec'][1]:.1f}s | "
                    f"{tr['avg_conf']*100:.1f}% | {tr['avg_overlap_pct']:.1f}% | `{tr['final_status']}` | `{tr['median_box_xyxy']}` |\n"
                )
            f.write("\n")

        f.write("---\n\n")
        f.write("## 3. Kết Luận Kỹ Thuật Từ Stress-Test\n\n")
        f.write(f"1. Với {meta['runtime']} và frame_skip={meta['frame_skip']}, thông lượng đạt {agg['throughput_fps_min']} – {agg['throughput_fps_max']} FPS.\n")
        f.write(f"2. Đa phân giải={meta['enable_multiscale_confirm']}, kích thước cơ sở {meta['imgsz']} px, kích thước xác nhận {meta['confirm_imgsz']} px.\n")
        f.write("3. Phép thử tải chỉ đo tải và cảnh báo. Dùng evaluate_videos.py để chấm theo GT v1.1.\n")


if __name__ == "__main__":
    raise SystemExit(run_cli(run_synthetic_stress_test, destination))
