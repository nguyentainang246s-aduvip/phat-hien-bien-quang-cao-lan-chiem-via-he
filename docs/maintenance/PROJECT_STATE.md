# DATN20224083 · Trạng thái sau mục 21.4

[ĐÃ XÁC MINH TRONG CODE: scripts/launch_demo.py:59-109, main.py:94-178] Phiên bản v2.0 tại [25cf84c](https://github.com/nguyentainang246s-aduvip/phat-hien-bien-quang-cao-lan-chiem-via-he/commit/25cf84c962743528f0e4b65bdfc05f358089da00). Mục 21.4 bổ sung menu trình diễn Windows. Mục 21.5 chỉ kiểm toán và lập hồ sơ. [Bàn giao](HANDOVER.md) · [Phát hiện](AUDIT_FINDINGS.md) · [Kiểm thử](TEST_BASELINE.md) · [Kế hoạch](ROADMAP.md) · [Skill](SKILLS_INVENTORY.md).

[GIỚI HẠN PHẠM VI ĐỒ ÁN] Mục tiêu là hỗ trợ con người sàng lọc biển có dấu hiệu chiếm không gian đi bộ. Kết quả tự động là đề nghị xem xét. Không xác định giấy phép, ranh giới sử dụng đất hoặc quyết định xử phạt. 13 tệp MP4 mô phỏng không đủ để ước tính báo động giả mỗi camera mỗi ngày.

## Cơ chế ảnh hưởng trực tiếp tới bản demo

| Thành phần | Kết luận có thể kiểm tra |
|---|---|
| Cấu hình và nhịp chạy | [ĐÃ XÁC MINH TRONG CODE: src/utils/config_loader.py:173-264, configs/settings.yaml:18-30,59-61, scripts/launch_demo.py:59-79] Cấu hình nền đặt skip 2, crop tắt. Monitor trong menu dùng `--edge-roi`. Web yêu cầu ONNX, crop và skip 11. Benchmark có đường gọi khác. Phải ghi cấu hình thực của từng phép đo. |
| Đọc nguồn | [ĐÃ XÁC MINH TRONG CODE: src/camera/video_file.py:60-108, src/camera/stream_reader.py:135-197,208-230, src/utils/fps_tracker.py:6-17, src/utils/visualizer.py:7-18] Tệp có đồng hồ video. Nguồn trực tiếp dùng mốc đơn điệu sau giải mã. FPS xử lý và số lượt AI mỗi giây được tính riêng. |
| Suy luận và bám | [ĐÃ XÁC MINH TRONG CODE: configs/bytetrack_custom.yaml:5-11, src/tracking/session_bytetrack.py:10-30, src/tracking/tracker.py:141-151,183-199,311-333,428-454] ByteTrack có bộ đếm ID riêng theo phiên. Khoảng tìm lại và số mẫu giữ hộp được điều chỉnh theo nhịp suy luận. CLAHE phụ thuộc độ sáng. Duy trì hiển thị qua che khuất có cờ riêng. |
| Không gian và thời gian | [ĐÃ XÁC MINH TRONG CODE: src/roi/geometry.py:69-73, src/violation/checker.py:66-86, src/tracking/motion_filter.py:61-100, src/tracking/verifier.py:306-325, configs/settings.yaml:37-50] Xét diện tích giao và ba điểm đáy, theo dõi chuyển động. Mốc mặc định 30%, 3 giây quan sát và độ tin cậy trung bình 0,40. Các ngưỡng là quy tắc của mô hình. |
| Bằng chứng và duyệt | [ĐÃ XÁC MINH TRONG CODE: src/evidence/saver.py:77-102,142-198, src/evidence/recorder.py:21-72, src/database/db.py:109-117,255-265,359-395, src/dashboard/review.js:279-304] Có ba lớp ảnh và ba mã băm, thử lại khi ghi, kiểm tra trùng dưới khóa ghi. SQLite yêu cầu WAL. Đổi trạng thái và ghi nhật ký dùng chung giao dịch. Lưu ROI đi đường khác, xem A01. |
| Triển khai biên | [ĐÃ XÁC MINH TRONG CODE: deploy/pi4/surveillance-monitor.service:14-16, deploy/pi4/surveillance-dashboard.service:10-12, deploy/pi4/benchmark_pi4.py:194-195, deploy/pi4/README_PI4.md:1-4] Có dịch vụ khởi động lại khi lỗi và công cụ báo RAM, nhiệt, throttling. [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Chưa chạy ARM64 hoặc đo độ bền Pi 4. |

## Dữ liệu dùng được cho từng tuyên bố

- [SỐ LIỆU THỰC NGHIỆM: evidence/inventory.json, docs/reports/muc_17/clips/monitor.json] 13/13 MP4 khớp manifest M18. Ba clip có nhãn, ba clip stress và bảy clip bổ sung từng dùng để hiệu chỉnh. [ĐÃ XÁC MINH TRONG CODE: src/video_catalog.py:33-92, docs/reports/muc_18/snapshot.py:28-43] Danh mục đánh giá cố định chứa hai nhóm ba clip. Nguồn AI được ghi theo khai báo.
- [SỐ LIỆU THỰC NGHIỆM: evidence/coasts.json] Lần chạy mới trên ba clip có nhãn, ROI B, ONNX toàn khung, skip 2 có 16 đối tượng tham chiếu, 14 được ghép, 2 track xác nhận dư. Precision 86,67% và recall 92,86%. Khoảng Wilson 95% theo phép tính hiện có lần lượt 62,12–96,26% và 68,53–98,73%. Các đối tượng trong cùng cảnh có thể phụ thuộc nhau. Không coi đây là khoảng tin cậy cho các tuyến phố mới.
- [SỐ LIỆU THỰC NGHIỆM: artifacts/evaluation/synthetic_stress_test_results.json, docs/overview/known_limitations.md] Kết quả lưu trước đó có 26 cảnh báo sau cooldown trên ba clip stress. Bảy clip bổ sung có 16/16 vị trí dự kiến từng cảnh báo và 5 vị trí chưa rõ nhãn. Đây là hai phép đo khác nhau. Chưa đo lại hai nhóm đầy đủ ở mục 21.5.
- [GIỚI HẠN PHẠM VI ĐỒ ÁN] Không gán F1 của ba clip cho cấu hình demo cắt ROI. Chưa có căn cứ huấn luyện lại từ các lỗi tích hợp vừa phát hiện. Không thay trọng số, thêm làm mờ hoặc đưa dữ liệu thật vào kiểm toán này.

## Đánh giá kỹ thuật theo phạm vi cử nhân

[ĐỀ XUẤT CẢI TIẾN] Điểm dưới đây là nhận định kỹ thuật trên thang 10, không phải tỷ lệ chính xác. Mốc 5 là có luồng cơ bản, 8 là vận hành được và có kiểm tra lặp lại với giới hạn đã biết, 10 cần kiểm chứng độc lập toàn phạm vi tuyên bố. Mỗi dòng viện dẫn cơ chế trên hoặc phép đo cụ thể.

| Tiêu chí | Điểm | Căn cứ chính |
|---|---:|---|
| Kiến trúc | 8 | Tách thu nhận, kiểm tra và lưu. A01 cho thấy giới hạn giao dịch qua tệp và DB. |
| Mã nguồn | 7 | Bộ dựng cấu hình chung. Kiểm tra đầu vào còn phân tán ở A05–A06. |
| AI | 8 | Có ONNX CPU chạy thật. Mẫu kiểm chứng nhỏ, chưa có F1 độc lập cho crop. |
| Tracking | 8 | ID theo phiên, có phân biệt hộp tạm. A04 còn lẫn số liệu. |
| Nghiệp vụ | 8 | Có thời gian quan sát và duyệt. Phụ thuộc ROI 2D. |
| Bằng chứng | 8 | 12/12 ảnh qua kiểm tra. A03 tạo được hai hồ sơ cùng vị trí. |
| CSDL | 8 | Có giao dịch và xử lý xung đột khi duyệt. A01, A03 còn tồn tại. |
| Kiểm soát truy cập | 7 | Hồi quy ba vai trò đạt trên loopback. Chưa đánh giá triển khai mạng. |
| Dashboard | 8 | Đã kiểm tra duyệt, phát lại và ROI trên Edge. Cần xử lý A01. |
| Hiệu năng | 7 | Đo riêng FPS và Hz trên Windows, chưa đo phần cứng đích. |
| Kiểm thử | 9 | 544 ca chính và bốn chế độ chạy được. A07 cần tách phạm vi. |
| Tính khoa học | 7 | Có nhãn, SHA và Wilson. A04, cỡ mẫu nhỏ và hiệu chỉnh trên bảy clip giới hạn suy rộng. |
| Khả năng bảo vệ | 8 | Có kịch bản lặp lại và bằng chứng. Cần phòng A05 trước demo. |

[ĐỀ XUẤT CẢI TIẾN] **ĐATN 7,8/10** theo trung bình đều 13 tiêu chí, làm tròn một chữ số. **Sẵn sàng vận hành thực địa 3/10** theo đánh giá riêng về triển khai. Ba rào cản lớn nhất là thiếu tập CCTV độc lập, chưa đo tải dài trên thiết bị đích và còn rủi ro nhất quán hồ sơ/vùng khi đổi điều kiện. Cần mẫu được phép sử dụng để đo báo giả theo ngày, chạy thử trên phần cứng thật và xác nhận A01–A03. Đây là điều kiện mở rộng phạm vi sau đồ án.
