"""
Tiện ích nạp cấu hình tập trung (Single Source of Truth) từ configs/settings.yaml
và khởi tạo đồng nhất các thành phần Pipeline cho main.py, web_app.py,
evaluate_videos.py và benchmark.py.
"""

import hashlib
import math
import os
from copy import deepcopy
from functools import partial
from importlib.metadata import version

import yaml


class ConfigError(ValueError):
    """Lỗi tham số cần báo trước khi mở camera hoặc ghi dữ liệu."""


def _mapping(path):
    try:
        with open(path, encoding="utf-8-sig") as stream:
            content = yaml.safe_load(stream)
    except (OSError, yaml.YAMLError) as exc:
        raise ConfigError(f"Không đọc được {path} ({exc})") from exc
    if not isinstance(content, dict):
        raise ConfigError(f"{path} phải chứa bảng cấu hình YAML")
    return content


def _section(parent, key):
    section = parent.setdefault(key, {})
    if not isinstance(section, dict):
        raise ConfigError(f"{key} phải là một bảng cấu hình")
    return section


def _validate(key, value, default, low=None, high=None):
    if isinstance(default, (int, float)) and not isinstance(default, bool):
        types = (int,) if type(default) is int else (int, float)
        if (type(value) not in types or (isinstance(value, float) and not math.isfinite(value))
                or (low is not None and value < low) or (high is not None and value > high)):
            raise ConfigError(f"{key} không hợp lệ ({value!r})")
    elif not isinstance(value, type(default)) or (isinstance(value, str) and not value.strip()):
        raise ConfigError(f"{key} không hợp lệ ({value!r})")


def _check(section, **rules):
    for key, rule in rules.items():
        default, *limits = rule if isinstance(rule, tuple) else (rule,)
        _validate(key, section.setdefault(key, default), default, *limits)


def _validate_settings(cfg):
    """Điền giá trị dự phòng cho khóa thiếu, từ chối sai kiểu và số ngoài miền."""
    _check(_section(cfg, "camera"), reconnect_delay=(2.0, 0), max_retries=(10, 0))
    _check(_section(cfg, "detector"), model_path="models/best.pt", onnx_path="models/best.onnx",
           device="cpu", imgsz=(640, 1), conf_threshold=(0.25, 0, 1), iou_threshold=(0.5, 0, 1))
    _check(_section(cfg, "performance"), use_onnx=True, frame_skip=(2, 0), pi4_frame_skip=(11, 0),
           sync_playback=True, target_fps=(24.0, 0))
    if not cfg["performance"]["target_fps"]:
        raise ConfigError("target_fps phải lớn hơn 0")
    _check(_section(cfg, "spatial"), overlap_threshold=(0.3, 0, 1), ground_contact_rule=True,
           base_margin=(15.0, 0))
    _check(_section(cfg, "evidence"), base_dir="artifacts/evidence", save_crop=True, save_full=True)
    _check(_section(cfg, "database"), db_path="data/surveillance.db")
    temporal = _section(cfg, "temporal")
    _check(temporal, confirm_frames=(20, 1), confirm_seconds=(3.0, 0), cooldown_seconds=(60.0, 0),
           max_missing_frames=(45, 1), tolerance_frames=(5, 0), min_avg_confidence=(0.4, 0, 1),
           spatial_cooldown_radius=(50.0, 0), max_observation_gap_seconds=(1.5, 0),
           min_observation_ratio=(0.75, 0, 1))
    if not temporal["max_observation_gap_seconds"] or not temporal["min_observation_ratio"]:
        raise ConfigError("max_observation_gap_seconds và min_observation_ratio phải lớn hơn 0")
    enh = _section(cfg, "enhancements")
    _check(_section(enh, "roi_crop"), enabled=False, padding_ratio=(0.08, 0, 1))
    _check(_section(enh, "roi_recheck"), enabled=False)
    if enh["roi_recheck"]["enabled"] and enh["roi_crop"]["enabled"]:
        raise ConfigError("Xác minh ROI cần luồng chính toàn khung. Hãy tắt Cắt ROI.")
    motion = _section(enh, "motion_filter")
    # Tương thích YAML cũ. Giá trị trong motion_filter luôn có ưu tiên cao hơn.
    for name, legacy in (("enabled", "require_stationary"), ("max_displacement_pixels", "max_displacement_pixels"),
                         ("min_stationary_seconds", "min_stationary_seconds")):
        if legacy in temporal:
            motion.setdefault(name, temporal[legacy])
    _check(motion, enabled=True, max_displacement_pixels=(40.0, 0), min_stationary_seconds=(2.0, 0),
           stationary_window_seconds=(1.0, 0), max_velocity_pixels_per_sec=(35.0, 0),
           adaptive_perspective_scale=True)
    _check(_section(enh, "hysteresis_tracking"), enabled=True,
           activation_conf=(float(cfg["detector"]["conf_threshold"]), 0, 1),
           retention_conf=(float(cfg["tracking"]["track_low_thresh"]), 0, 1),
           enable_coasting=True, max_coast_frames=(16, 0), enable_stitching=True, stitch_memory_frames=(180, 0))
    _check(_section(enh, "spatial_adaptive"), enabled=True,
           conf_inside_roi=(0.2, 0, 1), conf_outside_roi=(0.45, 0, 1))
    _check(_section(enh, "zero_retraining"), enable_box_smoothing=True, box_ema_alpha=(0.45, 0.1, 1),
           enable_lowlight_clahe=True, lowlight_luma_threshold=(65.0, 0, 255),
           enable_multiscale_confirm=True, confirm_imgsz=(960, 1), multiscale_interval=(16, 1),
           multiscale_low_conf=(0.42, 0, 1), adaptive_spatial_cooldown=True,
           spatial_cooldown_width_ratio=(0.45, 0), min_spatial_cooldown_radius=(18.0, 0))


def load_settings(path: str = "configs/settings.yaml") -> dict:
    """Đọc một lần cho mỗi phiên CLI, Dashboard hoặc phép đo độc lập."""
    cfg = _mapping(path)
    tracking = _section(cfg, "tracking")
    _check(tracking, tracker_config="configs/bytetrack_custom.yaml")
    # Ultralytics đọc trực tiếp tệp này. Ưu tiên nó so với bản sao trong YAML cũ.
    bt = _mapping(tracking["tracker_config"])
    if bt.get("tracker_type") != "bytetrack":
        raise ConfigError("tracker_config phải trỏ tới cấu hình ByteTrack")
    for key in ("track_low_thresh", "track_high_thresh", "new_track_thresh", "match_thresh"):
        _validate(key, bt.get(key), 0.0, 0, 1)
    _validate("track_buffer", bt.get("track_buffer"), 0, 0)
    _validate("fuse_score", bt.get("fuse_score"), True)
    if bt["track_low_thresh"] > bt["track_high_thresh"]:
        raise ConfigError("track_low_thresh vượt track_high_thresh")
    tracking.update({k: bt[k] for k in ("track_low_thresh", "track_high_thresh", "new_track_thresh",
                                      "match_thresh", "track_buffer", "fuse_score")})
    _validate_settings(cfg)
    return cfg


def with_overrides(cfg, *, conf=None, imgsz=None, skip_frames=None, target_fps=None,
                   sync_playback=None, overlap=None, confirm_frames=None, confirm_seconds=None,
                   cooldown=None, min_avg_conf=None, require_stationary=None, max_displacement=None,
                   db=None, evidence_dir=None, roi_crop=None, roi_recheck=None):
    """Tạo cấu hình cho một lần chạy. Chỉ None mang nghĩa chưa chỉ định."""
    out = deepcopy(cfg)
    enh = out["enhancements"]
    if conf is not None:
        _validate("conf", conf, 0.0, 0, 1)
        enh["hysteresis_tracking"]["activation_conf"] = conf
        spatial = enh["spatial_adaptive"]
        spatial["conf_inside_roi"] = conf
        spatial["conf_outside_roi"] = max(spatial["conf_outside_roi"], conf)
    groups = [
        (out["detector"], dict(conf_threshold=conf, imgsz=imgsz)),
        (out["performance"], dict(frame_skip=skip_frames, target_fps=target_fps, sync_playback=sync_playback)),
        (out["spatial"], dict(overlap_threshold=overlap)),
        (out["temporal"], dict(confirm_frames=confirm_frames, confirm_seconds=confirm_seconds,
                               cooldown_seconds=cooldown, min_avg_confidence=min_avg_conf)),
        (enh["motion_filter"], dict(enabled=require_stationary, max_displacement_pixels=max_displacement)),
        (enh["roi_crop"], dict(enabled=roi_crop)),
        (enh.setdefault("roi_recheck", {}), dict(enabled=roi_recheck)),
        (out["database"], dict(db_path=db)),
        (out["evidence"], dict(base_dir=evidence_dir)),
    ]
    for group, values in groups:
        group.update({k: v for k, v in values.items() if v is not None})
    _validate_settings(out)
    return out


def resolve_model_path(cfg: dict, requested_model: str = None, prefer_onnx: bool = None) -> str:
    """Đường dẫn chỉ định được giữ nguyên. Chỉ tự dự phòng khi chọn theo YAML."""
    if requested_model is None:
        requested_model = cfg.get("requested_model")
    if requested_model is not None:
        if not isinstance(requested_model, (str, os.PathLike)) or not os.path.isfile(requested_model):
            raise ConfigError(f"Không tìm thấy mô hình đã chỉ định {requested_model}")
        return os.fspath(requested_model)
    detector = cfg.get("detector", {})
    pt = detector.get("model_path", "models/best.pt")
    onnx = detector.get("onnx_path", "models/best.onnx")
    if prefer_onnx is None:
        prefer_onnx = cfg.get("performance", {}).get("use_onnx", True)
    for path in ((onnx, pt) if prefer_onnx else (pt, onnx)):
        if os.path.isfile(path):
            return path
    raise ConfigError(f"Không tìm thấy trọng số tại {pt} hoặc {onnx}")


def model_sha256(model_path):
    with open(model_path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def model_label(cfg, model_path, *, require_match=False):
    """Chỉ gắn nhãn bản phát hành khi nội dung tệp khớp. Gọi ngoài vòng xử lý ảnh."""
    release = cfg.get("detector", {}).get("release", {})
    suffix = os.path.splitext(os.fspath(model_path))[1].lower()
    if isinstance(release, dict) and suffix in (".pt", ".onnx"):
        expected = release.get(suffix[1:] + "_sha256")
        label = release.get("label")
        if expected and isinstance(label, str) and label:
            try:
                if model_sha256(model_path) == expected:
                    return label
            except OSError:
                pass
    if require_match:
        raise ConfigError(f"Không xác minh được SHA-256 của trọng số {model_path}")
    return "YOLO"


def model_runtime(model_path):
    if str(model_path).lower().endswith(".onnx"):
        return f"ONNX Runtime {version('onnxruntime')}"
    return f"PyTorch {version('torch')}"


def pipeline_metadata(tracker, checker, verifier, frame_skip):
    """Chụp giá trị trên các đối tượng thực sự tham gia phép đo."""
    return {
        "model": tracker.model_path, "runtime": model_runtime(tracker.model_path),
        "device": tracker.device, "tracker_config": tracker.tracker_type,
        "imgsz": tracker.imgsz, "frame_skip": frame_skip, "conf_threshold": tracker.conf_threshold,
        "activation_conf": tracker.activation_conf, "retention_conf": tracker.retention_conf,
        "overlap_threshold": checker.threshold, "ground_contact_rule": checker.ground_contact_rule,
        "base_margin": checker.base_margin,
        "activation_inside_roi": max(tracker.activation_conf, tracker.conf_inside_roi),
        "activation_outside_roi": max(tracker.activation_conf, tracker.conf_outside_roi),
        "confirm_frames": verifier.confirm_frames, "confirm_seconds": verifier.confirm_seconds,
        "max_observation_gap_seconds": verifier.max_observation_gap_seconds,
        "min_observation_ratio": verifier.min_observation_ratio,
        "cooldown_seconds": verifier.cooldown_seconds, "min_avg_confidence": verifier.min_avg_confidence,
        "require_stationary": verifier.require_stationary,
        "max_displacement_pixels": verifier.max_displacement_pixels,
        "stationary_window_seconds": verifier.stationary_window_seconds,
        "spatial_adaptive_enabled": tracker.spatial_adaptive,
        "hysteresis_coasting_enabled": tracker.enable_coasting,
        "confirm_imgsz": tracker.confirm_imgsz, "enable_multiscale_confirm": tracker.enable_multiscale_confirm,
        "roi_recheck_enabled": getattr(tracker, "enable_roi_recheck", False) is True,
        "roi_crop_enabled": tracker.enable_roi_crop, "roi_crop_padding_ratio": tracker.roi_crop_padding_ratio,
    }


def build_evidence_from_settings(cfg, base_dir=None):
    from evidence import EvidenceSaver
    ev = cfg["evidence"]
    return EvidenceSaver(base_dir=base_dir if base_dir is not None else ev["base_dir"],
                         save_crop=ev["save_crop"], save_full=ev["save_full"])


def recheck_options(tracker, clean_frame):
    """Bind the clean image only for this verifier call, never store it on a track."""
    if getattr(tracker, "enable_roi_recheck", False) is True:
        return {"roi_recheck": partial(tracker.match_roi, clean_frame)}
    return {}


def build_tracker_from_settings(
    cfg: dict,
    model_path: str = None,
    conf_threshold: float = None,
    imgsz: int = None,
    roi_polygons: list = None,
    effective_fps: float = None,
    allow_roi_crop: bool = True,
):
    """Khởi tạo tracker từ cấu hình đã nạp, không thay đổi cấu hình dùng chung."""
    from tracking.tracker import ObjectTracker

    if conf_threshold is not None or imgsz is not None:
        cfg = with_overrides(cfg, conf=conf_threshold, imgsz=imgsz)
    det, trk = cfg["detector"], cfg["tracking"]
    enh = cfg["enhancements"]
    hyst = enh["hysteresis_tracking"]
    sa = enh["spatial_adaptive"]
    zr = enh["zero_retraining"]
    tracker = ObjectTracker(
        model_path=resolve_model_path(cfg, model_path),
        conf_threshold=det["conf_threshold"], tracker_type=trk["tracker_config"],
        imgsz=det["imgsz"], iou=det["iou_threshold"], device=det["device"],
        track_low_thresh=trk["track_low_thresh"],
        activation_conf=hyst["activation_conf"] if hyst["enabled"] else det["conf_threshold"],
        retention_conf=hyst["retention_conf"] if hyst["enabled"] else det["conf_threshold"],
        spatial_adaptive=sa["enabled"], conf_inside_roi=sa["conf_inside_roi"],
        conf_outside_roi=sa["conf_outside_roi"], roi_polygons=roi_polygons,
        enable_roi_crop=enh["roi_crop"]["enabled"] and allow_roi_crop,
        enable_roi_recheck=(enh["roi_recheck"]["enabled"] and allow_roi_crop
                            and enh["motion_filter"]["enabled"]),
        roi_crop_padding_ratio=enh["roi_crop"]["padding_ratio"],
        base_margin=cfg["spatial"]["base_margin"],
        enable_coasting=hyst["enable_coasting"], max_coast_frames=hyst["max_coast_frames"],
        enable_stitching=hyst["enable_stitching"], stitch_memory_frames=hyst["stitch_memory_frames"],
        enable_box_smoothing=zr["enable_box_smoothing"], box_ema_alpha=zr["box_ema_alpha"],
        enable_lowlight_clahe=zr["enable_lowlight_clahe"], lowlight_luma_threshold=zr["lowlight_luma_threshold"],
        enable_multiscale_confirm=zr["enable_multiscale_confirm"], confirm_imgsz=zr["confirm_imgsz"],
        multiscale_interval=zr["multiscale_interval"], multiscale_low_conf=zr["multiscale_low_conf"],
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

    spatial = cfg["spatial"]
    return ViolationChecker(
        threshold=spatial["overlap_threshold"] if overlap_threshold is None else overlap_threshold,
        ground_contact_rule=spatial["ground_contact_rule"] if ground_contact_rule is None else ground_contact_rule,
        base_margin=spatial["base_margin"],
    )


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

    temporal = cfg["temporal"]
    motion = cfg["enhancements"]["motion_filter"]
    zr = cfg["enhancements"]["zero_retraining"]
    verifier = TemporalVerifier(
        confirm_frames=temporal["confirm_frames"] if confirm_frames is None else confirm_frames,
        confirm_seconds=temporal["confirm_seconds"] if confirm_seconds is None else confirm_seconds,
        cooldown_seconds=temporal["cooldown_seconds"] if cooldown_seconds is None else cooldown_seconds,
        max_missing_frames=temporal["max_missing_frames"], tolerance_frames=temporal["tolerance_frames"],
        source_fps=source_fps,
        max_observation_gap_seconds=temporal["max_observation_gap_seconds"],
        min_observation_ratio=temporal["min_observation_ratio"],
        min_avg_confidence=temporal["min_avg_confidence"] if min_avg_confidence is None else min_avg_confidence,
        require_stationary=motion["enabled"] if require_stationary is None else require_stationary,
        max_displacement_pixels=(motion["max_displacement_pixels"] if max_displacement_pixels is None
                                 else max_displacement_pixels),
        max_velocity_pixels_per_sec=motion["max_velocity_pixels_per_sec"],
        stationary_window_seconds=motion["stationary_window_seconds"],
        spatial_cooldown_radius=temporal["spatial_cooldown_radius"],
        adaptive_perspective_scale=motion["adaptive_perspective_scale"],
        min_stationary_seconds=motion["min_stationary_seconds"],
        adaptive_spatial_cooldown=zr["adaptive_spatial_cooldown"],
        spatial_cooldown_width_ratio=zr["spatial_cooldown_width_ratio"],
        min_spatial_cooldown_radius=zr["min_spatial_cooldown_radius"],
    )
    if source_fps and source_fps > 0:
        verifier.adapt_to_effective_fps(source_fps)
    return verifier
