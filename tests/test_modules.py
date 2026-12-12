"""
Script kiểm thử tích hợp tất cả các module chuẩn hóa của Task 08
"""
import sys
import os

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

# Đảm bảo đường dẫn gốc của đồ án nằm trong sys.path
sys.path.insert(0, os.path.abspath("."))

def test_all_modules():
    print("=" * 60)
    print("KIỂM TRA TÍCH HỢP TOÀN BỘ MODULE (TASK 08)")
    print("=" * 60)
    
    # 1. Test Module Camera (v2.0 StreamReader)
    try:
        from camera import StreamReader
        assert StreamReader is not None
        print("[OK] Import Module 'camera.StreamReader' thành công.")
    except Exception as e:
        raise AssertionError(f"Lỗi module camera: {e}") from e
        
    # 2. Test Module ROI
    try:
        from roi import ROIManager
        roi = ROIManager("configs/roi_camera1.json")
        print(f"[OK] Import Module 'roi.ROIManager' thành công (Camera: {roi.camera_id}).")
    except Exception as e:
        raise AssertionError(f"Lỗi module roi: {e}") from e
        
    # 3. Test Module Violation
    try:
        from violation import ViolationChecker
        checker = ViolationChecker(threshold=0.3)
        # Test 1 phép tính giao nhau mẫu
        res = checker.check_multi((100, 760, 400, 900), roi.polygons)
        print(f"[OK] Import Module 'violation.ViolationChecker' thành công (Test overlap: {res['overlap_pct']}%).")
    except Exception as e:
        raise AssertionError(f"Lỗi module violation: {e}") from e
        
    # 4. Test Module Utils (v2.0 FPSTracker + Security + ConfigLoader)
    try:
        from utils import FPSTracker, mask_source_url, load_settings
        fps_tracker = FPSTracker()
        assert fps_tracker is not None
        assert "***@" in mask_source_url("rtsp://admin:secret@192.168.1.10/live")
        assert isinstance(load_settings(), dict)
        print("[OK] Import Module 'utils' (FPSTracker, security, config_loader) thành công.")
    except Exception as e:
        raise AssertionError(f"Lỗi module utils: {e}") from e

    print("=" * 60)
    print(">> KẾT QUẢ: TOÀN BỘ 4 MODULE ĐÃ KẾT NỐI ĐỒNG BỘ 100%!")
    print(">> HỆ THỐNG SẴN SÀNG ĐÓN NHẬN MÔ HÌNH AI YOLO Ở TASK 09.")
    print("=" * 60)

if __name__ == "__main__":
    test_all_modules()
    sys.exit(0)
