"""Ràng buộc ROI với nội dung video, độc lập với danh mục dùng để chấm điểm."""
from dataclasses import dataclass
from functools import lru_cache
import hashlib
import json
from pathlib import Path

from video_catalog import sha256
from .roi_manager import ROIManager
from .storage import ROIError, parse_config


REFERENCES = Path(__file__).resolve().parents[2] / "configs/source_rois.json"


@lru_cache(maxsize=1)
def references():
    # Mỗi SHA video ánh xạ tới các SHA ROI được duyệt. Bản đầu là mặc định.
    try:
        rules = json.loads(REFERENCES.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise ROIError("Không đọc được danh mục configs/source_rois.json.") from exc
    if not isinstance(rules, dict) or not all(
        isinstance(group, dict) and group and all(Path(k).name == k and k.endswith(".json")
                                                  for k in group)
        for group in rules.values()
    ):
        raise ROIError("Danh mục configs/source_rois.json không hợp lệ.")
    return rules


def _is_reference(path):
    if path.resolve().parent != Path("configs").resolve():
        return False
    name = path.name.lower()
    return (name in {"roi_video_test.json", "roi_video_test_version_c.json", "roi_camera1.json"}
            or any(name in group for group in references().values()))


@lru_cache(maxsize=64)
def _preview_hash(path, size, mtime, ctime, inode):
    return sha256(path)


def preview_hash(path):
    """Chỉ dùng bộ nhớ đệm cho danh sách và ảnh thu nhỏ, không dùng để ghi."""
    path = Path(path).resolve()
    stat = path.stat()
    return _preview_hash(path, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_ino)


def local_roi_path(digest):
    return Path("configs/local_roi") / (digest + ".json")


@dataclass(frozen=True)
class FileROI:
    source: Path
    digest: str

    @classmethod
    def open(cls, source, *, preview=False):
        path = Path(source)
        return cls(path, preview_hash(path) if preview else sha256(path))

    @property
    def local(self):
        return local_roi_path(self.digest)

    @property
    def approved(self):
        return references().get(self.digest, {})

    def select(self, config=None):
        if config is not None:
            return Path(config)
        if self.local.exists() or not self.approved:
            return self.local
        return Path("configs") / next(iter(self.approved))

    def load(self, config=None):
        path = self.select(config)
        if not path.is_file():
            raise ROIError("Chưa có ROI đúng nguồn. Hãy mở ROI Studio để vẽ và lưu vùng cho video này.")
        raw = path.read_bytes()
        data = parse_config(raw)
        digest = hashlib.sha256(raw).hexdigest()
        if digest not in self.approved.values():
            if data.get("source_sha256") != self.digest:
                raise ROIError("ROI không khớp SHA-256 của nguồn. Hãy kiểm tra --config hoặc vẽ lại ROI.")
            if _is_reference(path):
                raise ROIError("Tệp ROI đối chứng đã thay đổi. Hãy kiểm tra lại bản gốc.")
        return ROIManager(str(path), data=data)

    def editor(self, target=None):
        """Nạp vùng để hiệu chỉnh. Mặc định chỉ ghi bản riêng, giữ bản đối chứng."""
        path = Path(target) if target else self.local
        if target and _is_reference(path):
            raise ROIError("Không ghi đè ROI gốc. Bỏ --config để lưu bản riêng cho nguồn này.")
        version = ""
        if path.exists():
            # Phiên bản và tọa độ phải được lấy từ cùng một lần đọc.
            raw = path.read_bytes()
            version = hashlib.sha256(raw).hexdigest()
            data = parse_config(raw)
            if data.get("source_sha256") != self.digest:
                raise ROIError("Tệp đích chưa gắn với nguồn này. Hãy chọn đường dẫn mới.")
            manager = ROIManager(str(path), data=data)
        elif self.approved:
            manager = self.load()
        else:
            manager = None
        camera = manager.camera_id if manager else f"{self.source.stem[:60]}_{self.digest[:12]}"
        return path, version, camera, manager


def resolve_roi(source, config=None, *, live=False, image=False):
    """Ảnh tĩnh và camera cho phép người vận hành chỉ định ROI thủ công."""
    if live or (image and config):
        if not config:
            raise ROIError("Camera trực tiếp cần --config chỉ định ROI.")
        data = parse_config(Path(config).read_bytes())
        if "source_sha256" in data and (live or data["source_sha256"] != sha256(source)):
            raise ROIError("ROI đã gắn với một nguồn khác.")
        return ROIManager(str(config), data=data)
    return FileROI.open(source).load(config)
