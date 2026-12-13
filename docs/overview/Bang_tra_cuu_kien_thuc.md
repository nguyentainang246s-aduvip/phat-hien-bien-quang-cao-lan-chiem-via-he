# Bảng tra nhanh khi phản biện

Các dòng bên dưới theo mã nguồn dùng cho [lượt kiểm chứng mục 12](../reports/muc_12_6f5cbfe/bao_cao.md). Dùng tên hàm để tìm lại nếu số dòng đã thay đổi.

[ĐÃ XÁC MINH TRONG CODE: main.py:66–87,328–365, src/utils/config_loader.py:96–258, src/evaluation/scoring.py:71–115]

| Câu hỏi | Mã nguồn | Kiểm thử đi kèm |
|---|---|---|
| Giá trị YAML hay tham số phiên? | [load_settings, with_overrides và các hàm build](../../src/utils/config_loader.py#L96) · [settings_for_cli](../../main.py#L66) | [Cấu hình](../../tests/test_configuration.py) |
| Đứt luồng hay xử lý chậm? | [Khoảng giữa hai khung được giải mã](../../src/camera/stream_reader.py#L146) | [Luồng live](../../tests/test_live_stream.py) |
| Khi nào chuyển 640 lên 960? | [_select_infer_imgsz](../../src/tracking/tracker.py#L191) | [Hậu xử lý](../../tests/test_enhancements_pipeline.py) |
| Hai phiên có dùng chung ID? | [SessionByteTracker](../../src/tracking/session_bytetrack.py#L10) · [_assign_ids](../../src/tracking/tracker.py#L250) | [Định danh](../../tests/test_tracking_identity.py) |
| Đáy chạm mà giao ít thì sao? | [Điều kiện kép](../../src/violation/checker.py#L67) | [Hình học](../../tests/test_violation_checker.py) |
| Khi nào được cộng giây? | [_credit](../../src/tracking/verifier.py#L155) · [Chặn hộp tạm](../../src/tracking/verifier.py#L269) · [Độ dời](../../src/tracking/motion_filter.py#L114) | [Thời gian quan sát](../../tests/test_observation_time.py) |
| Chặn trùng ở đâu? | [same_sign_box](../../src/incident.py#L4) · [_has_incident](../../src/database/db.py#L316) | [SQLite](../../tests/test_database.py) |
| Ghi lỗi có thể thử lại? | [record](../../src/evidence/recorder.py#L21) · [finish_alert](../../src/tracking/verifier.py#L194) | [Giao nhận hồ sơ](../../tests/test_evidence_delivery.py) |
| Ảnh nào được kiểm tra? | [Tạo mã băm](../../src/evidence/saver.py#L186) · [verify_evidence_integrity](../../src/database/db.py#L253) | [Ảnh](../../tests/test_evidence_saver.py) |
| Ai được ghi và duyệt? | [Quyền ghi khi phát](../../src/dashboard/web_app.py#L4303) · [Quyền phía máy chủ](../../src/dashboard/web_app.py#L4507) | [Dashboard](../../tests/test_dashboard_review.py) |
| Ghép nhãn và tính FP thế nào? | [Ghép một-một](../../src/evaluation/scoring.py#L71) · [Cảnh báo ngoài cặp](../../src/evaluation/scoring.py#L166) | [Chấm điểm](../../tests/test_evaluation_scoring.py) |
| 439 và 4 đếm gì? | [Cộng bộ đếm](../../src/evaluation/benchmark.py#L270) · [Xuất báo cáo](../../src/evaluation/benchmark.py#L399) | [Benchmark](../../tests/test_benchmark.py) |
| Tách video thử tải thế nào? | [Danh mục đầu vào](../../configs/video_catalog.json) · [Nguồn và quy tắc](nguon_video.md) | [Xuất xứ](../../tests/test_video_provenance.py) |
| Đã thử Pi 4 chưa? | [Hướng dẫn](../../deploy/pi4/README_PI4.md) · [Phép thử Windows](../reports/muc_11_6f5cbfe/bao_cao.md) | [Kiểm tra công cụ triển khai](../../tests/test_pi4_deployment.py) |

[SỐ LIỆU THỰC NGHIỆM: [nhật ký 247 bài kiểm thử](../reports/muc_12_6f5cbfe/nhat_ky.txt)] Kiểm thử mã triển khai và chạy cấu hình Pi trên Windows chưa xác nhận hiệu năng ARM64.
