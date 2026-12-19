# Bảng tra nhanh khi phản biện

Các liên kết trỏ vào bản phát triển đã tổng duyệt ở mục 21.7.5. Khi bảo vệ, phân biệt [số liệu gói M18](../reports/muc_18/bao_cao.md) với [kết quả thử giao diện và hồ sơ](../maintenance/TEST_BASELINE.md).

[ĐÃ XÁC MINH TRONG CODE: main.py:66–91,328–405, src/utils/config_loader.py:97–285, src/evaluation/scoring.py:71–115]

| Câu hỏi | Mã nguồn | Kiểm thử đi kèm |
|---|---|---|
| Giá trị YAML hay tham số phiên? | [load_settings, with_overrides và các hàm build](../../src/utils/config_loader.py#L97) · [settings_for_cli](../../main.py#L66) | [Cấu hình](../../tests/test_configuration.py) |
| Đứt luồng hay xử lý chậm? | [Khoảng giữa hai khung được giải mã](../../src/camera/stream_reader.py#L158) | [Luồng live](../../tests/test_live_stream.py) |
| Khi nào chuyển 640 lên 960? | [_select_infer_imgsz](../../src/tracking/tracker.py#L202) | [Hậu xử lý](../../tests/test_enhancements_pipeline.py) |
| Hai phiên có dùng chung ID? | [SessionByteTracker](../../src/tracking/session_bytetrack.py#L10) · [_assign_ids](../../src/tracking/tracker.py#L269) | [Định danh](../../tests/test_tracking_identity.py) |
| Đáy chạm mà giao ít thì sao? | [Điều kiện kép](../../src/violation/checker.py#L67) | [Hình học](../../tests/test_violation_checker.py) |
| Khi nào được cộng giây? | [_credit](../../src/tracking/verifier.py#L163) · [Chặn hộp tạm](../../src/tracking/verifier.py#L306) · [Độ dời](../../src/tracking/motion_filter.py#L114) | [Thời gian quan sát](../../tests/test_observation_time.py) |
| Chặn trùng ở đâu? | [same_sign_box](../../src/incident.py#L4) · [_incident_match](../../src/database/db.py#L355) | [SQLite](../../tests/test_database.py) |
| Ghi lỗi có thể thử lại? | [record](../../src/evidence/recorder.py#L21) · [finish_alert](../../src/tracking/verifier.py#L221) | [Giao nhận hồ sơ](../../tests/test_evidence_delivery.py) |
| Ảnh nào được kiểm tra? | [Tạo mã băm](../../src/evidence/saver.py#L142) · [verify_evidence_integrity](../../src/database/db.py#L338) | [Ảnh](../../tests/test_evidence_saver.py) |
| Ai được ghi và duyệt? | [Phiên khi phát](../../src/dashboard/web_app.py#L4581) · [Trước khi ghi](../../src/dashboard/web_app.py#L4331) · [Quyền duyệt](../../src/dashboard/web_app.py#L5004) | [Dashboard](../../tests/test_dashboard_review.py) |
| Vì sao từ chối quyết định? | [Chuyển trạng thái](../../src/dashboard/web_app.py#L131) · [Đối chiếu ảnh và trạng thái trước khi ghi](../../src/database/db.py#L405) | [Duyệt hồ sơ](../../tests/test_dashboard_review.py) |
| ROI nào được dùng khi đổi tên clip? | [Chọn tệp ROI](../../src/roi/source.py#L74) · [Xác minh theo nội dung](../../src/roi/source.py#L81) | [Lưu và nạp lại vùng](../maintenance/evidence/21_7_2_roi.json) |
| Vì sao menu và CLI cho kết quả khác? | [Cờ do menu truyền](../../scripts/launch_demo.py#L91) · [Giá trị theo phiên](../../main.py#L66) | [Menu](../../tests/test_launch_demo.py) |
| Ghép nhãn và tính FP thế nào? | [Ghép một-một](../../src/evaluation/scoring.py#L71) · [Cảnh báo ngoài cặp](../../src/evaluation/scoring.py#L166) | [Chấm điểm](../../tests/test_evaluation_scoring.py) |
| 439 và 4 đếm gì? | [Cộng bộ đếm](../../src/evaluation/benchmark.py#L258) · [Xuất báo cáo](../../src/evaluation/benchmark.py#L392) | [Benchmark](../../tests/test_benchmark.py) |
| Tách video thử tải thế nào? | [Danh mục đầu vào](../../configs/video_catalog.json) · [Nguồn và quy tắc](nguon_video.md) | [Xuất xứ](../../tests/test_video_provenance.py) |
| Đã thử Pi 4 chưa? | [Hướng dẫn](../../deploy/pi4/README_PI4.md) · [Phép thử Windows](../reports/muc_11_6f5cbfe/bao_cao.md) | [Kiểm tra công cụ triển khai](../../tests/test_pi4_deployment.py) |

[SỐ LIỆU THỰC NGHIỆM: [thử công cụ Pi trên Windows](../reports/muc_11_6f5cbfe/bao_cao.md)] Kiểm thử mã triển khai và chạy cấu hình Pi trên Windows chưa xác nhận hiệu năng ARM64.
