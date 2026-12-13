"""
==============================================================================
ĐỒ ÁN TỐT NGHIỆP: PHÁT HIỆN BIỂN HIỆU/BIỂN QUẢNG CÁO LẤN CHIẾM VỈA HÈ QUA CCTV
Chủ đề: Spatial Reasoning & Violation Decision Engine
TASK: 18 - Xây dựng Module Quyết định Vi phạm Lai (Hybrid Violation Checker)
==============================================================================
"""

import time
if __package__ == "src.violation":
    from ..roi.geometry import ground_contact, normalized_box, region
else:
    from roi.geometry import ground_contact, normalized_box, region
import shapely.geometry as sg


class ViolationChecker:
    """
    Bộ phán quyết vi phạm hành vi lấn chiếm vỉa hè.
    Áp dụng thuật toán lai kép (Dual-Condition Logic):
      1. Tọa độ chân đế tiếp xúc mặt đất (Ground Contact Point) nằm trong vỉa hè.
      2. Tỷ lệ diện tích giao nhau 2D (Overlap Ratio) >= Ngưỡng Threshold (mặc định 30%).
    """
    def __init__(self, threshold: float = 0.30, ground_contact_rule: bool = True, base_margin: float = 15.0):
        """
        Args:
            threshold (float): Tỷ lệ diện tích lấn chiếm tối thiểu để cảnh báo (0.30 = 30%).
            ground_contact_rule (bool): Bắt buộc điểm chân đế phải tiếp đất trong ROI vỉa hè.
            base_margin (float): Dung sai tiếp đất tính bằng pixels (mặc định 15.0px).
        """
        self.threshold = threshold
        self.ground_contact_rule = ground_contact_rule
        self.base_margin = base_margin

    def check(self, box: tuple, polygon_points: list) -> dict:
        """
        Kiểm tra trạng thái vi phạm của một vật thể biển hiệu.
        
        Args:
            box: Tọa độ Bounding Box (x1, y1, x2, y2)
            polygon_points: Danh sách các đỉnh của đa giác vỉa hè [[x, y], ...]
            
        Returns:
            dict: Kết quả phân tích chi tiết:
                  {
                      "is_violation": bool,
                      "overlap_ratio": float (0.0 -> 1.0),
                      "overlap_pct": float (0.0% -> 100.0%),
                      "base_point": (x, y),
                      "is_base_inside": bool,
                      "status_text": str
                  }
        """
        bounds = normalized_box(box)
        roi = region(polygon_points)
        if bounds is None or roi is None:
            return {
                "is_violation": False,
                "overlap_ratio": 0.0,
                "overlap_pct": 0.0,
                "base_point": (0, 0),
                "is_base_inside": False,
                "status_text": "HỘP KHÔNG HỢP LỆ" if bounds is None else "CHƯA CÓ VÙNG VỈA HÈ HỢP LỆ"
            }

        sidewalk_poly, contour = roi
        points, inside = ground_contact(bounds, contour, self.base_margin)
        pt_left, pt_center, pt_right = [(int(x), int(y)) for x, y in points]
        left_inside, center_inside, right_inside = inside
        is_base_inside = any(inside)

        try:
            box_poly = sg.box(*bounds)
            # Mẫu số là diện tích hộp. Kiểm tra từng ROI riêng, không cộng chồng.
            overlap_ratio = float(sidewalk_poly.intersection(box_poly).area / box_poly.area)
        except Exception as e_geom:
            overlap_ratio = 0.0
            if not hasattr(self, '_last_geom_warn') or (time.time() - getattr(self, '_last_geom_warn', 0) > 10.0):
                print(f"[CẢNH BÁO HÌNH HỌC] Lỗi tính diện tích giao cắt Shapely: {e_geom}")
                self._last_geom_warn = time.time()

        # Dù người dùng đặt threshold=0, chỉ chạm biên vẫn chưa lấn diện tích.
        is_violation = (overlap_ratio > 0 and overlap_ratio >= self.threshold
                        and (is_base_inside or not self.ground_contact_rule))

        overlap_pct = round(overlap_ratio * 100, 1)
        if is_violation:
            status_text = f"VI PHAM LAN CHIEM ({overlap_pct}%)"
        elif is_base_inside:
            status_text = f"CHAM MEP VIA HE ({overlap_pct}%)"
        else:
            status_text = f"HOP LE (NGOAI VIA HE)"

        return {
            "is_violation": is_violation,
            "overlap_ratio": round(overlap_ratio, 3),
            "overlap_pct": overlap_pct,
            "base_point": pt_center,
            "base_points": {
                "left": pt_left,
                "center": pt_center,
                "right": pt_right
            },
            "points_inside": {
                "left": left_inside,
                "center": center_inside,
                "right": right_inside
            },
            "is_base_inside": is_base_inside,
            "status_text": status_text
        }

    def check_multi(self, box: tuple, list_of_polygons: list) -> dict:
        """
        Kiểm tra vi phạm trên danh sách nhiều đa giác vỉa hè (Multi-ROI).
        Chỉ cần lấn chiếm BẤT KỲ vỉa hè nào (vỉa hè trái hoặc vỉa hè phải) -> KẾT LUẬN VI PHẠM.
        """
        if not list_of_polygons:
            return self.check(box, [])

        best_viol_result = None
        max_viol_overlap = -1.0
        best_any_result = None
        max_any_overlap = -1.0

        for idx, pts in enumerate(list_of_polygons):
            res = self.check(box, pts)
            res["sidewalk_index"] = idx + 1
            if res["is_violation"] and res["overlap_ratio"] > max_viol_overlap:
                max_viol_overlap = res["overlap_ratio"]
                best_viol_result = res
            if res["overlap_ratio"] > max_any_overlap:
                max_any_overlap = res["overlap_ratio"]
                best_any_result = res

        return best_viol_result or best_any_result or self.check(box, [])

