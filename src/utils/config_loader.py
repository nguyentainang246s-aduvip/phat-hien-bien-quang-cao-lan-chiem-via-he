"""
Tiện ích nạp cấu hình tập trung (Single Source of Truth) từ configs/settings.yaml
và khởi tạo đồng nhất các thành phần Pipeline cho main.py, web_app.py,
evaluate_videos.py và benchmark.py.
"""

import os
import yaml


def load_settings(path: str = "configs/settings.yaml") -> dict:
    """Nạp cấu hình từ settings.yaml. Trả về dict rỗng nếu file không tồn tại."""
    if not path or not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def resolve_model_path(cfg: dict, requested_model: str = None, prefer_onnx: bool = None) -> str:
    """Xác định đường dẫn model ưu tiên ONNX Runtime khi use_onnx=True."""
    det_cfg = cfg.get("detector") or {}
    perf_cfg = cfg.get("performance") or {}
    default_pt = det_cfg.get("model_path", "models/best.pt")
    onnx_candidate = det_cfg.get("onnx_path", "models/best.onnx")

    use_onnx = perf_cfg.get("use_onnx", True) if prefer_onnx is None else bool(prefer_onnx)
    model_path = requested_model or default_pt

    if use_onnx and (requested_model is None or requested_model == default_pt):
        if os.path.exists(onnx_candidate):
            return onnx_candidate
        if os.path.exists("models/best.onnx"):
            return "models/best.onnx"

    if model_path and os.path.exists(model_path):
        return model_path
    if os.path.exists("models/best.onnx"):
        return "models/best.onnx"
    if os.path.exists("models/best.pt"):
        return "models/best.pt"
    return model_path or "yolo26n.pt"


def build_tracker_from_settings(
    cfg: dict,
    model_path: str = None,
    conf_threshold: float = None,
    imgsz: int = None,
    roi_polygons: list = None,
    effective_fps: float = None,
):
    """Khởi tạo ObjectTracker đồng bộ 100% với settings.yaml (gồm cả khối enhancements)."""
    from tracking.tracker import ObjectTracker

    det_cfg = cfg.get("detector") or {}
    trk_cfg = cfg.get("tracking") or {}
    enh_cfg = cfg.get("enhancements") or {}
    hyst_cfg = enh_cfg.get("hysteresis_tracking") or {}
    sa_cfg = enh_cfg.get("spatial_adaptive") or {}
    zr_cfg = enh_cfg.get("zero_retraining") or {}

    default_conf = float(det_cfg.get("conf_threshold", 0.25))
    conf_val = float(conf_threshold) if conf_threshold is not None else default_conf
    custom_conf_override = (conf_threshold is not None and abs(conf_val - default_conf) > 1e-6)

    hyst_enabled = bool(hyst_cfg.get("enabled", True))
    if custom_conf_override or not hyst_enabled:
        activation_conf = conf_val
    else:
        activation_conf = float(hyst_cfg.get("activation_conf", conf_val))

    track_low = float(trk_cfg.get("track_low_thresh", 0.08))
    retention_conf = float(hyst_cfg.get("retention_conf", track_low)) if hyst_enabled else conf_val

    sa_enabled = bool(sa_cfg.get("enabled", True))
    conf_in = float(sa_cfg.get("conf_inside_roi", 0.20))
    conf_out = float(sa_cfg.get("conf_outside_roi", 0.45))
    if custom_conf_override:
        conf_in = min(conf_in, conf_val)
        conf_out = max(conf_out, conf_val)

    enable_coasting = bool(hyst_cfg.get("enable_coasting", True))
    max_coast = int(hyst_cfg.get("max_coast_frames", 16))
    enable_stitching = bool(hyst_cfg.get("enable_stitching", True))
    stitch_frames = int(hyst_cfg.get("stitch_memory_frames", 180))

    resolved_model = model_path if model_path is not None else resolve_model_path(cfg)
    resolved_imgsz = int(imgsz) if imgsz is not None else int(det_cfg.get("imgsz", 640))
    tracker_yaml = trk_cfg.get("tracker_config", "configs/bytetrack_custom.yaml")
    iou_th = float(det_cfg.get("iou_threshold", 0.50))

    tracker = ObjectTracker(
        model_path=resolved_model,
        conf_threshold=conf_val,
        tracker_type=tracker_yaml,
        imgsz=resolved_imgsz,
        iou=iou_th,
        track_low_thresh=track_low,
        activation_conf=activation_conf,
        retention_conf=retention_conf,
        spatial_adaptive=sa_enabled,
        conf_inside_roi=conf_in,
        conf_outside_roi=conf_out,
        roi_polygons=roi_polygons,
        enable_coasting=enable_coasting,
        max_coast_frames=max_coast,
        enable_stitching=enable_stitching,
        stitch_memory_frames=stitch_frames,
        enable_box_smoothing=bool(zr_cfg.get("enable_box_smoothing", True)),
        box_ema_alpha=float(zr_cfg.get("box_ema_alpha", 0.45)),
        enable_lowlight_clahe=bool(zr_cfg.get("enable_lowlight_clahe", True)),
        lowlight_luma_threshold=float(zr_cfg.get("lowlight_luma_threshold", 65.0)),
        enable_multiscale_confirm=bool(zr_cfg.get("enable_multiscale_confirm", True)),
        confirm_imgsz=int(zr_cfg.get("confirm_imgsz", 960)),
        multiscale_interval=int(zr_cfg.get("multiscale_interval", 16)),
        multiscale_low_conf=float(zr_cfg.get("multiscale_low_conf", 0.42)),
    )
    if effective_fps and effective_fps > 0:
        tracker.adapt_to_effective_fps(effective_fps)
    return tracker


def build_checker_from_settings(
    cfg: dict,
    overlap_threshold: float = None,
    ground_contact_rule: bool = None,
):
    """Khởi tạo ViolationChecker đồng bộ với settings.yaml."""
    from violation.checker import ViolationChecker

    spat_cfg = cfg.get("spatial") or {}
    ov = float(overlap_threshold) if overlap_threshold is not None else float(spat_cfg.get("overlap_threshold", 0.30))
    gr = bool(spat_cfg.get("ground_contact_rule", True)) if ground_contact_rule is None else bool(ground_contact_rule)
    margin = float(spat_cfg.get("base_margin", 15.0))
    return ViolationChecker(threshold=ov, ground_contact_rule=gr, base_margin=margin)


def build_verifier_from_settings(
    cfg: dict,
    confirm_frames: int = None,
    confirm_seconds: float = None,
    cooldown_seconds: float = None,
    min_avg_confidence: float = None,
    require_stationary: bool = None,
    max_displacement_pixels: float = None,
    source_fps: float = None,
):
    """Khởi tạo TemporalVerifier đồng bộ với settings.yaml (gồm cả enhancements.motion_filter)."""
    from tracking.verifier import TemporalVerifier

    temp_cfg = cfg.get("temporal") or {}
    enh_cfg = cfg.get("enhancements") or {}
    mot_cfg = enh_cfg.get("motion_filter") or {}
    zr_cfg = enh_cfg.get("zero_retraining") or {}

    c_frames = int(confirm_frames) if confirm_frames is not None else int(temp_cfg.get("confirm_frames", 20))
    c_secs = float(confirm_seconds) if confirm_seconds is not None else float(temp_cfg.get("confirm_seconds", 3.0))
    cool_secs = float(cooldown_seconds) if cooldown_seconds is not None else float(temp_cfg.get("cooldown_seconds", 60.0))
    max_miss = int(temp_cfg.get("max_missing_frames", 45))
    tol_frames = int(temp_cfg.get("tolerance_frames", 5))
    min_conf = float(min_avg_confidence) if min_avg_confidence is not None else float(temp_cfg.get("min_avg_confidence", 0.40))
    rad = float(temp_cfg.get("spatial_cooldown_radius", 50.0))

    if require_stationary is None:
        req_stat = bool(mot_cfg.get("enabled", temp_cfg.get("require_stationary", True)))
    else:
        req_stat = bool(require_stationary)

    if max_displacement_pixels is not None:
        max_disp = float(max_displacement_pixels)
    else:
        max_disp = float(mot_cfg.get("max_displacement_pixels", temp_cfg.get("max_displacement_pixels", 40.0)))

    max_vel = float(mot_cfg.get("max_velocity_pixels_per_sec", 35.0))
    win_sec = float(mot_cfg.get("stationary_window_seconds", 1.0))
    adapt_persp = bool(mot_cfg.get("adaptive_perspective_scale", True))
    min_stat_sec = float(mot_cfg.get("min_stationary_seconds", temp_cfg.get("min_stationary_seconds", 2.0)))

    verifier = TemporalVerifier(
        confirm_frames=c_frames,
        confirm_seconds=c_secs,
        cooldown_seconds=cool_secs,
        max_missing_frames=max_miss,
        tolerance_frames=tol_frames,
        source_fps=source_fps,
        min_avg_confidence=min_conf,
        require_stationary=req_stat,
        max_displacement_pixels=max_disp,
        max_velocity_pixels_per_sec=max_vel,
        stationary_window_seconds=win_sec,
        spatial_cooldown_radius=rad,
        adaptive_perspective_scale=adapt_persp,
        min_stationary_seconds=min_stat_sec,
        adaptive_spatial_cooldown=bool(zr_cfg.get("adaptive_spatial_cooldown", True)),
        spatial_cooldown_width_ratio=float(zr_cfg.get("spatial_cooldown_width_ratio", 0.45)),
        min_spatial_cooldown_radius=float(zr_cfg.get("min_spatial_cooldown_radius", 18.0)),
    )
    if source_fps and source_fps > 0:
        verifier.adapt_to_effective_fps(source_fps)
    return verifier
