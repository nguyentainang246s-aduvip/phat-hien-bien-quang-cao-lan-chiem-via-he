"""Dùng chung hệ tọa độ của hộp và phép thử ba điểm đáy cho tracker và checker."""

from functools import lru_cache
import logging
import math

import cv2
import numpy as np
import shapely.geometry as sg
from shapely.errors import ShapelyError


def normalized_box(box):
    x1, y1, x2, y2 = map(float, box)
    if not all(map(math.isfinite, (x1, y1, x2, y2))) or x1 == x2 or y1 == y2:
        return None
    return min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)


@lru_cache(maxsize=64)
def _region(vertices):
    # Khóa theo tọa độ, tránh tái sử dụng đa giác cũ khi ROI co giãn tại chỗ.
    shape = sg.Polygon(vertices)
    if not shape.is_valid or shape.is_empty or shape.area <= 0:
        return None
    return shape, np.asarray(vertices, dtype=np.float32)


def region(points):
    try:
        if points is None or len(points) < 3:
            return None
        vertices = tuple((float(x), float(y)) for x, y in points)
    except (TypeError, ValueError, OverflowError):
        return None
    if not all(math.isfinite(v) for p in vertices for v in p):
        return None
    try:
        return _region(vertices)
    except (ShapelyError, RuntimeError, ValueError, OverflowError) as exc:
        logging.getLogger(__name__).warning("Không thể dựng đa giác ROI: %s", exc)
        return None


def inference_crop(polygons, width, height, padding_ratio):
    """Bao trọn mọi ROI bằng một lát cắt xyxy. None giữ toàn cảnh."""
    if polygons is None or not len(polygons):
        return None
    left, top, right, bottom = width, height, 0, 0
    for poly in polygons:
        roi = region(poly)
        if roi is None:
            return None
        x1, y1, x2, y2 = roi[0].bounds
        if x1 < 0 or y1 < 0 or x2 > width or y2 > height:
            return None
        left, top = min(left, x1), min(top, y1)
        right, bottom = max(right, x2), max(bottom, y2)

    # Điểm vẽ ROI có thể nằm trên pixel cuối. Chỉ số cuối của lát cắt là cận mở.
    dx, dy = round(width * padding_ratio), round(height * padding_ratio)
    x1, y1 = max(0, math.floor(left) - dx), max(0, math.floor(top) - dy)
    x2, y2 = min(width, math.floor(right) + 1 + dx), min(height, math.floor(bottom) + 1 + dy)
    if (x1, y1, x2, y2) == (0, 0, width, height) or min(x2 - x1, y2 - y1) < 2:
        return None
    return x1, y1, x2, y2


def ground_contact(bounds, contour, margin):
    x1, _, x2, y2 = bounds
    points = ((x1, y2), ((x1 + x2) / 2, y2), (x2, y2))
    inside = tuple(cv2.pointPolygonTest(contour, pt, True) >= -margin for pt in points)
    return points, inside


def touches_any_region(box, polygons, margin):
    bounds = normalized_box(box)
    if bounds is None:
        return False
    for poly in polygons or ():
        roi = region(poly)
        if roi is not None and any(ground_contact(bounds, roi[1], margin)[1]):
            return True
    return False
