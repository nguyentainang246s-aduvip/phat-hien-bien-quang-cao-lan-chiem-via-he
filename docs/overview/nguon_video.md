# Nguồn video và cách tiếp nhận clip mới

Theo khai báo của tác giả, **13 tệp video mô phỏng CCTV được tạo bằng AI**. Chưa xác minh địa điểm, ảnh nguồn hoặc công cụ tạo của từng tệp. Mã SHA-256 giúp phát hiện tệp thay đổi. Mã băm không chứng minh xuất xứ ảnh hoặc cách tạo video.

## Bộ đối chiếu v2.0

| Vai trò | Tên tệp | Có thể báo cáo |
|---|---|---|
| Có nhãn | `video test.mp4`, `videotesst2.mp4`, `video test3.mp4` | Đối chiếu 16 đối tượng, tính chỉ số trong phạm vi 3 clip |
| Thử tải | `videotest4.mp4`, `videotest5.mp4`, `videotest6.mp4` | Thời gian xử lý, số cảnh báo và hành vi khi có nhiều ROI |

Mỗi clip có 240 khung hình ở 24 FPS, dài 10 giây. Phần có nhãn chỉ gồm 30 giây. Ba lần chạy lại trên cùng dữ liệu dùng kiểm tra độ lặp lại. Chưa thể suy ra tỷ lệ báo sai trên mỗi camera mỗi ngày, độ tin cậy ngoài đường hay tốc độ trên Raspberry Pi 4.

- [Danh mục](../../configs/video_catalog.json) lưu tên tệp, mã clip, nguồn khai báo, nhóm, đường dẫn ROI và SHA-256. `location` trong [nhãn đối chiếu](../../configs/video_ground_truth.json) để trống vì chưa xác minh.
- Mục 21.8.4 lưu riêng [bộ có nhãn](../maintenance/evidence/21_8_4/system_eval_results.json) và [bộ thử tải](../maintenance/evidence/21_8_4/synthetic_stress_test_results.json). Dùng hai tệp này khi trích kết quả chạy lại. Cả hai ghi `field_recording=false`.
- Các tệp trong `artifacts/evaluation/` thuộc những lần chạy trước. [CSV mô phỏng](../../artifacts/evaluation/ground_truth_events_simulated.csv) lấy từ phiên bản B của [kết quả có nhãn cũ](../../artifacts/evaluation/system_eval_results.json). [Bộ thử tải cũ](../../artifacts/evaluation/synthetic_stress_test_results.json) có 27 track xác nhận và 26 cảnh báo. [CSV lịch sử](../../artifacts/evaluation/ground_truth_events_cctv.csv) đi cùng [báo cáo tháng 11](../../artifacts/evaluation/system_eval_report.md).
- [Biên bản 07](../reports/muc_07_2bdafb0/bao_cao.md) ghi phần đã hiệu đính và cách kiểm tra lại số liệu gốc. Các biên bản cũ phản ánh trạng thái ở từng lần kiểm tra.

## Bộ bảy cảnh hồi quy và video thử bền

[SỐ LIỆU THỰC NGHIỆM: [danh sách bảy đầu vào và ROI](../reports/muc_18/preset/monitor.json), [nhóm đối chiếu](../reports/muc_17/clips/signs.csv), [ba tệp khôi phục](../reports/muc_18/restored.json)]

- Bảy tệp riêng dài tổng cộng 68 giây. Dùng 16 vị trí dự kiến có cảnh báo, 7 ngoài vùng, 1 di chuyển và 5 cần xem xét. Giữ riêng bộ này khi tính F1 trên ba clip có nhãn. Cảnh 07 chỉ được mô tả theo hình ảnh quan sát được, chưa xác nhận có mưa.
- Tệp thử bền lặp cảnh 01 trong 60 vòng. Tổng thời lượng nguồn là 600 giây, không thêm cảnh độc lập. Tệp dài nằm ngoài gói trình diễn.
- Mục 18 khôi phục `video test3.mp4`, `videotest5.mp4` và `videotest6.mp4` từ Git tại `c2eb662`. Cả ba trùng SHA-256 trong danh mục sáu clip.

## Khi có thêm video

Các tên `01_…` đến `08_…` bên dưới thuộc kế hoạch tiếp nhận. Trạng thái `pending` của tên dự kiến không có nghĩa là thiếu các cảnh `gemini_generated_video_…` đã dùng ở M18. Với clip mới, giữ bản xuất gốc và lưu ROI bằng ROI Studio. Đổi tên giữ nguyên mã băm, mã hóa lại có thể cần đối chiếu và lưu vùng mới. [ĐÃ XÁC MINH TRONG CODE: scripts/check_video_catalog.py:10–17, src/roi/source.py:52–93]

Từ thư mục gốc, chạy `python scripts/check_video_catalog.py`. Lệnh chỉ đọc. Nó kiểm tra danh mục, liên kết nhãn, mã băm sáu tệp và sự tồn tại của các tệp ROI. Không cần có đủ tám video dự kiến. Lệnh không giải mã nội dung clip mới.

| Tệp dự kiến trong `data/videos/` | Thời lượng mục tiêu | Mục đích |
|---|---|---|
| `01_chuan_ban_ngay.mp4` | 10 giây | Biển tĩnh trong ROI. Kiểm tra thời gian xác nhận, ba lớp ảnh và SHA-256. |
| `02_bien_di_chuyen.mp4` | 10–15 giây | Biển được di chuyển liên tục trong ROI 4–6 giây. Kiểm tra bộ lọc chuyển động. |
| `03_che_khuat_dong_xe.mp4` | 10–12 giây | Che biển 1–1,5 giây. Theo dõi chuyển ID, thời gian quan sát và số hồ sơ. |
| `04_bien_hop_le_ngoai_roi.mp4` | 10–20 giây | Biển ngoài ROI hoặc tỷ lệ giao dưới 30%. Kiểm tra cảnh báo sai. |
| `05_toi_thieu_sang.mp4` | 10–20 giây | Đo độ sáng và so sánh bật/tắt CLAHE. Nếu chỉnh sáng, ghi rõ phép biến đổi. |
| `06_nang_gat_bong_do.mp4` | 10–20 giây | Đo độ rung hộp khi bật/tắt EMA dưới bóng đổ. |
| `07_mua_gio_cao_diem.mp4` | 15–20 giây | Ghi nhận che khuất và độ tin cậy trong mưa mô phỏng. Chỉ tính FP/FN khi có nhãn. |
| `08_thuc_te_pi4_ben_bi.mp4` | 300–600 giây | Lặp clip 01 hoặc 03. Kiểm tra FPS, RAM, nhiệt và số hồ sơ trên thiết bị được ghi nhận. Không dùng để tính F1. |

1. Đặt tệp theo [danh sách dự kiến](../../configs/video_intake_plan.json). Giữ nguyên bản xuất ban đầu. Nếu đổi sáng, cắt hoặc lặp, ghi lại tệp gốc, mã băm, thao tác và thông số đã dùng.
2. Chạy lệnh kiểm kê. `pending` là chưa có tệp. `needs_review` là đã có tệp cần xem lại. `duplicate` là trùng từng byte với một tệp đã gặp. Hai bản xuất khác mã băm vẫn có thể cùng cảnh.
3. Ghi lại nguồn ảnh, công cụ tạo, ngày tạo và tham số khi có. Để trống thông tin chưa xác minh. Xem hết clip, kiểm tra thời lượng, góc máy, ROI, vật thể và thời điểm che khuất trước khi gán nhãn.
4. Nếu cần chấm điểm, lập phiên bản đánh giá riêng có nhãn và quy tắc đối chiếu. Giữ cố định bộ ba clip có nhãn của v2.0 để so sánh các lần chạy. Tải thêm tệp không tự đưa tệp vào phép tính F1.
5. Clip 08 là bản lặp từ 01 hoặc 03. Ghi rõ thiết bị thực chạy, thời lượng và cấu hình. Chỉ gọi là số đo Pi 4 sau khi chạy trên Pi 4. Không tính các vòng lặp thành mẫu độc lập.
