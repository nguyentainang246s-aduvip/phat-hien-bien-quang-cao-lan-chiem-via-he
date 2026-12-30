"""
==============================================================================
ĐỒ ÁN TỐT NGHIỆP: PHÁT HIỆN BIỂN HIỆU/BIỂN QUẢNG CÁO LẤN CHIẾM VỈA HÈ QUA CCTV
Chủ đề: Computer Vision & Fixed Camera Surveillance
TASK: 06 - Công cụ thiết lập và lưu Đa giác Vỉa hè (Multi-ROI) ra file JSON
==============================================================================
Cách sử dụng:
  1. Vẽ ROI tuần tự cho TẤT CẢ các ảnh trong thư mục data/images:
     python roi_drawer.py --all
     python roi_drawer.py --dir data/images

  2. Vẽ ROI cho 1 ảnh cụ thể:
     python roi_drawer.py "data/images/ChatGPT Image Sep 30, 2026, 09_49_42 PM.png"
     python roi_drawer.py "data/images/ChatGPT Image Sep 30, 2026, 09_51_43 PM.png"
     python roi_drawer.py "data/images/Screenshot 2026-09-30 214856.png"

Thao tác chuột & bàn phím:
  • Click CHUỘT TRÁI : Chấm các đỉnh của vỉa hè (tối thiểu 3 điểm)
  • Click CHUỘT PHẢI : Xóa điểm vừa chấm (Undo)
  • Nhấn phím 'n'    : Chốt vỉa hè hiện tại, vẽ tiếp vỉa hè khác (Multi-ROI hai bên đường)
  • Nhấn phím 's'    : LƯU TẤT CẢ VÙNG VỈA HÈ RA FILE JSON
  • Nhấn phím 'c'    : Xóa làm lại
  • Nhấn phím 'q'    : Thoát / Chuyển sang ảnh tiếp theo
==============================================================================
"""

import os
import sys
from pathlib import Path
import argparse
import cv2
import numpy as np

from roi.source import FileROI
from roi.storage import ROIError, parse_config, write_roi

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

# Danh sách tất cả các đa giác vỉa hè đã chốt: [ [[x, y], ...], [[x, y], ...] ]
all_polygons = []
# Đa giác hiện tại đang chấm dở
current_polygon = []


def mouse_handler(event, x, y, flags, param):
    """Bắt sự kiện click chuột để thêm đỉnh hoặc xóa đỉnh của đa giác."""
    global current_polygon
    
    # Click chuột trái: Thêm 1 đỉnh mới cho đa giác đang vẽ
    if event == cv2.EVENT_LBUTTONDOWN:
        current_polygon.append([x, y])
        print(f"[ĐỈNH MỚI] Vỉa hè #{len(all_polygons)+1} - Đỉnh #{len(current_polygon)}: ({x}, {y})")
        
    # Click chuột phải: Xóa đỉnh gần nhất (Undo)
    elif event == cv2.EVENT_RBUTTONDOWN:
        if current_polygon:
            removed = current_polygon.pop()
            print(f"[UNDO] Đã xóa đỉnh: {removed}. Còn lại: {len(current_polygon)} đỉnh.")
        elif all_polygons:
            current_polygon = all_polygons.pop()
            print(f"[UNDO] Mở lại Vỉa hè #{len(all_polygons)+1} để sửa tiếp.")


def draw_multi_roi_overlay(frame, completed_polys, active_pts):
    """
    Vẽ tất cả các đa giác vỉa hè (đã chốt và đang vẽ) với lớp phủ bán trong suốt.
    """
    vis_frame = frame.copy()
    overlay = vis_frame.copy()

    # 1. Vẽ các vỉa hè ĐÃ CHỐT trước đó (Xanh cyan / Vàng)
    for idx, poly in enumerate(completed_polys):
        if len(poly) >= 3:
            pts_arr = np.array(poly, np.int32).reshape((-1, 1, 2))
            cv2.fillPoly(overlay, [pts_arr], (0, 200, 255))
            cv2.polylines(vis_frame, [pts_arr], isClosed=True, color=(0, 255, 255), thickness=2)
            first_pt = tuple(poly[0])
            cv2.putText(vis_frame, f"[VIA HE #{idx+1}]", (first_pt[0] + 5, max(25, first_pt[1] - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2, cv2.LINE_AA)

    # 2. Vẽ vỉa hè ĐANG CHẤM DỞ
    if len(active_pts) > 0:
        for idx, (px, py) in enumerate(active_pts):
            cv2.circle(vis_frame, (px, py), 6, (0, 0, 255), -1)      # Chấm đỏ
            cv2.circle(vis_frame, (px, py), 7, (255, 255, 255), 2)  # Viền trắng
            cv2.putText(vis_frame, f"P{idx+1}", (px + 8, py - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)

        if len(active_pts) >= 3:
            pts_arr = np.array(active_pts, np.int32).reshape((-1, 1, 2))
            cv2.fillPoly(overlay, [pts_arr], (255, 180, 0))
            cv2.polylines(vis_frame, [pts_arr], isClosed=True, color=(0, 200, 255), thickness=2)
        elif len(active_pts) == 2:
            cv2.line(vis_frame, tuple(active_pts[0]), tuple(active_pts[1]), (0, 200, 255), 2)

    cv2.addWeighted(overlay, 0.35, vis_frame, 0.65, 0, vis_frame)
    return vis_frame


def save_roi_config(polygons_list, width, height, camera_id="camera_01", target_path=None,
                    *, source_sha256=None, expected_revision=None):
    """Cùng quy tắc hình học và ghi tệp với Web ROI Studio."""
    if not target_path:
        raise ROIError("Cần chọn tệp đích cho ROI.")
    return write_roi(target_path, polygons_list, width, height, camera_id,
                     source_sha256=source_sha256, expected_revision=expected_revision)


def run_roi_tool(source_path: str = None, output_config: str = None):
    """Khởi chạy công cụ vẽ ROI tương tác bằng chuột cho 1 ảnh hoặc 1 video."""
    global all_polygons, current_polygon
    all_polygons = []
    current_polygon = []
    if not source_path or not Path(source_path).is_file():
        print("[LỖI] Cần chọn tệp nguồn có thật để vẽ ROI.")
        return False

    try:
        source = FileROI.open(source_path)
        target, version, camera, manager = source.editor(output_config)
    except (OSError, ROIError) as exc:
        print(f"[LỖI ROI] {exc}")
        return False

    is_image = source_path.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.webp'))

    if is_image:
        base_frame = cv2.imread(source_path)
        if base_frame is None:
            print(f"[LỖI] Không thể đọc ảnh: {source_path}")
            return False
        height, width = base_frame.shape[:2]
    else:
        cap = cv2.VideoCapture(source_path)
        try:
            ret, base_frame = cap.read()
        finally:
            cap.release()
        if not ret or base_frame is None:
            print("[LỖI] Không thể đọc frame từ video.")
            return False
        height, width = base_frame.shape[:2]

    if manager:
        manager.validate_resolution(width, height)
        all_polygons = manager.polygons
        print(f"[TẢI LẠI] Đã nạp {len(all_polygons)} vùng từ {manager.config_path}")

    window_name = f"ROI Tool - {os.path.basename(source_path)} (Nhan 's' de luu, 'q' de thoat)"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window_name, min(width, 1050), min(height, 750))
    cv2.setMouseCallback(window_name, mouse_handler)

    print("=" * 70)
    print("CÔNG CỤ THIẾT LẬP ĐA VÙNG VỈA HÈ (MULTI-ROI TOOL)")
    print(f"  Nguồn dữ liệu : {source_path} ({width}x{height})")
    print(f"  File cấu hình : {target}")
    print("=" * 70)
    print("HƯỚNG DẪN SỬ DỤNG:")
    print(" 1. Click CHUỘT TRÁI : Chấm các đỉnh của vỉa hè (tối thiểu 3 điểm)")
    print(" 2. Click CHUỘT PHẢI : Xóa điểm vừa bấm (Undo)")
    print(" 3. Nhấn phím 'n'    : CHỐT VỈA HÈ HIỆN TẠI VÀ CHUYỂN SANG VẼ VỈA HÈ TIẾP THEO")
    print(" 4. Nhấn phím 's'    : LƯU TẤT CẢ CÁC VÙNG VỈA HÈ VÀO FILE CONFIG JSON")
    print(" 5. Nhấn phím 'c'    : Xóa đa giác hiện tại để vẽ lại")
    print(" 6. Nhấn phím 'q'    : Thoát công cụ (hoặc chuyển sang ảnh tiếp theo)")
    print("-" * 70)

    save_failed = False

    while True:
        display_frame = draw_multi_roi_overlay(base_frame, all_polygons, current_polygon)
        
        info_text = f"Da chot: {len(all_polygons)} via he | Dang ve: {len(current_polygon)} pts | [N] Them via he | [S] Luu | [Q] Thoat"
        cv2.rectangle(display_frame, (0, 0), (width, 40), (20, 20, 20), -1)
        cv2.putText(display_frame, info_text, (15, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.60, (0, 255, 0), 2, cv2.LINE_AA)

        cv2.imshow(window_name, display_frame)
        key = cv2.waitKey(30) & 0xFF

        # Phím 'n' hoặc 'N': Chốt vỉa hè hiện tại, chuyển sang vẽ vỉa hè mới
        if key == ord('n') or key == ord('N'):
            if len(current_polygon) < 3:
                print("[CẢNH BÁO] Vỉa hè hiện tại chưa đủ 3 điểm để chốt!")
            else:
                all_polygons.append(list(current_polygon))
                current_polygon.clear()
                print(f"[+] ĐÃ CHỐT VỈA HÈ #{len(all_polygons)}! Hãy tiếp tục chấm chuột để vẽ vỉa hè tiếp theo.")

        # Phím 's' hoặc 'S': Lưu cấu hình JSON
        elif key == ord('s') or key == ord('S'):
            to_save = list(all_polygons)
            if current_polygon:
                to_save.append(list(current_polygon))
            try:
                if FileROI.open(source_path).digest != source.digest:
                    raise ROIError("Nguồn đã thay đổi, hãy mở lại trước khi lưu.")
                saved = save_roi_config(to_save, width, height, camera_id=camera,
                                        target_path=target, source_sha256=source.digest,
                                        expected_revision=version)
                version = saved["revision"]
                save_failed = False
                print(f"[THÀNH CÔNG] Đã lưu {len(to_save)} vùng vào {target}.")
            except (ROIError, OSError) as exc:
                save_failed = True
                print(f"[LỖI ROI] {exc}")

        elif key == ord('c') or key == ord('C'):
            if current_polygon:
                current_polygon.clear()
                print("[THÔNG BÁO] Đã xóa điểm của vỉa hè đang vẽ dở.")
            elif all_polygons:
                all_polygons.clear()
                print("[THÔNG BÁO] Đã xóa toàn bộ tất cả các vỉa hè.")

        # Phím 'q' hoặc ESC: Thoát
        elif key == ord('q') or key == 27:
            # Chỉ phím S xác nhận ghi. Không tự lưu lại vùng lỗi khi thoát.
            break

    cv2.destroyAllWindows()
    return not save_failed


def export_live_roi(source, target, camera_id):
    """Chuyển vùng đã vẽ trên ảnh hiệu chuẩn thành tệp mới cho camera cùng góc."""
    if not camera_id.strip() or Path(target).suffix.lower() != ".json":
        raise ROIError("Cần mã camera và tệp đích .json mới.")
    data = parse_config(Path(source).read_bytes())
    res = data["resolution"]
    width, height = (res["width"], res["height"]) if isinstance(res, dict) else res
    return write_roi(target, data["polygons"], width, height, camera_id.strip(), expected_revision="")


def run_batch_roi_drawer(img_dir: str = "data/images"):
    """Duyệt lần lượt tất cả các ảnh trong thư mục để người dùng vẽ ROI liên tục."""
    if not os.path.exists(img_dir):
        print(f"[LỖI] Không tìm thấy thư mục: {img_dir}")
        return

    images = [f for f in sorted(os.listdir(img_dir)) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
    if not images:
        print(f"[!] Không có ảnh trong {img_dir}")
        return

    print("=" * 70)
    print(f"BẮT ĐẦU VẼ ROI TUẦN TỰ CHO {len(images)} ẢNH TRONG '{img_dir}'")
    print("  • Mỗi ảnh sẽ được mở lên lần lượt.")
    print("  • Bạn chấm chuột vẽ vỉa hè -> Nhấn 's' để lưu -> Nhấn 'q' để sang ảnh kế tiếp!")
    print("=" * 70)

    for idx, img_name in enumerate(images, start=1):
        img_path = os.path.join(img_dir, img_name)
        print(f"\n [ẢNH {idx}/{len(images)}]: {img_name}")
        run_roi_tool(img_path)

    print("\n" + "=" * 70)
    print(" ĐÃ HOÀN TẤT VẼ ROI CHO TẤT CẢ CÁC ẢNH!")
    print("Bây giờ bạn có thể chạy: python test_on_image.py --gui để xem kết quả kiểm tra vi phạm!")
    print("=" * 70)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Công cụ vẽ đa giác ROI vỉa hè bằng chuột")
    parser.add_argument("source", nargs="?", default=None, help="Ảnh hoặc video cụ thể cần vẽ ROI")
    parser.add_argument("output", nargs="?", default=None, help="Đường dẫn file JSON cấu hình đích")
    parser.add_argument("--all", action="store_true", help="Duyệt lần lượt tất cả các ảnh trong data/images")
    parser.add_argument("--dir", type=str, default="data/images", help="Thư mục chứa các ảnh cần vẽ ROI tuần tự")

    parser.add_argument("--export-live", metavar="CAMERA_ID",
                        help="Xuất ROI từ tệp JSON hiệu chuẩn sang tệp mới cho camera cùng góc")
    args = parser.parse_args()

    if args.export_live is not None:
        if not args.source or not args.output or args.all:
            parser.error("Cần tệp JSON nguồn, tệp đích mới và --export-live CAMERA_ID")
        try:
            export_live_roi(args.source, args.output, args.export_live)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        print(f"Đã xuất ROI cho camera {args.export_live} tại {args.output}")
    elif args.all or (args.source is None and len(sys.argv) == 1):
        run_batch_roi_drawer(args.dir)
    elif args.source and os.path.isdir(args.source):
        run_batch_roi_drawer(args.source)
    else:
        if not run_roi_tool(args.source, args.output):
            sys.exit(1)
