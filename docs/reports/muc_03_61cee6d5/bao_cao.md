# DATN20224083 v2.0 · Mục 03 · Khung mới và thời gian quan sát

**Đạt kiểm thử hồi quy ngày 13/12/2026.** Với cùng một khung duy nhất do nguồn giả lập cấp, số hồ sơ phát sinh giảm từ **4 xuống 0**. Khi có đủ khung độc lập của cảnh tĩnh, bộ xác minh vẫn tạo đúng một cảnh báo ở mốc 3 giây. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, nhat_ky.txt]

[Mục 02](../muc_02_16e2e2d0/bao_cao.md) · [Số đo, lệnh chạy và mã băm](kiem_chung.json) · [Nhật ký và mã phép thử](nhat_ky.txt)

## 1. Tái hiện lỗi trên luồng giám sát

Từ phiên bản `61cee6d5`, lấy khung đầu của `video test.mp4` và ROI phiên bản B. Thay đầu đọc OpenCV bằng nguồn chỉ cấp đúng khung đó rồi đứng chờ. Chạy monitor ở chế độ headless, bỏ hai khung, dùng YOLO ONNX, ByteTrack, bộ xác minh, bộ lưu ảnh và SQLite của dự án. Mỗi lượt có DB trống riêng. Đếm 22 lần gọi đọc, gồm cả lần chờ. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, mục frozen_capture]

| Phép đo | Trước sửa | Sau sửa |
|---|---:|---:|
| Số khung nguồn cấp | 1 | 1 |
| Số lần đọc thành công trên 22 lần gọi | 22 | 1 |
| Thời gian từ lần đọc đầu đến cuối | 3,86 s | 3,50 s |
| Lần gọi tracker và verifier | 8 mỗi bộ | 1 mỗi bộ |
| Thời gian vi phạm lớn nhất được tính | 3,65 s | 0 s |
| Cảnh báo mới / hồ sơ SQLite / ảnh JPEG | 4 / 4 / 12 | 0 / 0 / 0 |

Nguyên nhân nằm ở nhánh trả lại khung đã dùng khi hết hạn chờ. Đồng hồ xử lý của máy tiếp tục chạy ngay cả khi camera không cấp thêm ảnh. Bốn hồ sơ ở phép thử này thiếu thời gian quan sát cần thiết. [ĐÃ XÁC MINH TRONG CODE: src/camera/stream_reader.py:198–219, phiên bản 61cee6d5] [ĐÃ XÁC MINH TRONG CODE: main.py:343–346, phiên bản 61cee6d5]

## 2. Quy tắc sau sửa

| Vấn đề | Hành vi hiện tại |
|---|---|
| Bộ đệm luồng trực tiếp | Mỗi lần đọc thành công của backend cấp một số thứ tự. Chỉ giữ khung mới nhất và chỉ trả một lần. Sau 150 ms chưa có khung mới, caller nhận trạng thái chờ. Khung đợi quá 0,6 s bị bỏ. [ĐÃ XÁC MINH TRONG CODE: src/camera/stream_reader.py:20–24, 120–186] |
| Mất luồng | Backend báo lỗi hoặc không cấp khung mới trong 5 s sẽ chuyển sang kết nối lại. Lần mở đầu chờ tối đa 3 s. Thời gian chờ thử lại tăng dần, tối đa 30 s mỗi lần. Tôn trọng số lần thử trong YAML. [ĐÃ XÁC MINH TRONG CODE: src/camera/stream_reader.py:68–106, 182–225] |
| Luồng cũ bị kẹt | Mỗi luồng nền giữ kết nối và tín hiệu dừng riêng. Chỉ luồng sở hữu đóng kết nối khi lệnh đọc kết thúc. Không chờ luồng kết thúc trong khóa công bố ảnh. Giới hạn hai luồng nền còn sống trên mỗi reader, kể cả luồng đang kẹt. [ĐÃ XÁC MINH TRONG CODE: src/camera/stream_reader.py:82–154, 227–235] |
| Đồng hồ và chuyển phiên | Camera dùng mốc đơn điệu ngay sau giải mã. Video tệp dùng số khung trong vòng phát chia cho FPS. Khi đổi kết nối, đổi kích thước, gián đoạn quá 0,6 s hoặc lặp video, monitor xóa lịch sử bám vết và xác minh, tính lại nhịp và suy luận từ khung đầu. Thời gian chờ không tăng bộ đếm. [ĐÃ XÁC MINH TRONG CODE: main.py:291–355] |
| Benchmark | Đợi khung mới trước khi đếm mẫu, tính cả thời gian chờ đọc, dùng cùng mốc thu với monitor cho nguồn trực tiếp. Đóng reader trong `finally`. [ĐÃ XÁC MINH TRONG CODE: src/evaluation/benchmark.py:191–210, 247–280] |

## 3. Kiểm chứng độc lập

[SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, nhat_ky.txt]

- **pytest** thu thập 72 ca, 71 đạt, 1 bỏ qua, 0 lỗi và không báo cảnh báo. Chạy lại riêng 18 ca mới đều đạt. Bài ảnh tĩnh cũ thiếu ảnh vẫn bị bỏ qua tại `tests/test_main_cli.py:26`.
- **Đối chứng cảnh tĩnh** dùng 26 lần nhận khung mới có điểm ảnh giống nhau, đồng hồ mô phỏng 8 Hz và hộp cố định. Bộ xác minh thật cảnh báo lần đầu tại khung thứ 25, tức 3,0 s kể từ khung đầu. Ca này dùng hộp dựng sẵn. [ĐÃ XÁC MINH TRONG CODE: tests/test_live_stream.py:262–281]
- **Ba video mô phỏng có nhãn** khớp 18/18 dòng chấm với mục 02, gồm 16 nhãn và 2 phát hiện dư. ROI B có 13 TP, 2 FP, 1 FN, 2 TN. F1 giữ ở 89,66% và số đếm lặp lại qua ba lượt. ROI A giữ F1 ở 85,71%.
- **Ba video mô phỏng thử tải** có 27 track xác nhận, 26 cảnh báo sau khử trùng, lần lượt 9, 5 và 12. Ba video này chưa có nhãn để tính F1.
- **Monitor trên ba clip** ở cả hai mức bỏ 2 và 11 khung. Mỗi mức có 15 hồ sơ chờ duyệt (4, 5, 6), 45 ảnh, 15/15 SHA-256 của ảnh records khớp DB. Hai DB riêng đều qua kiểm tra toàn vẹn SQLite. Thử thêm PT và ONNX, mỗi mô hình 100 khung, mỗi lượt ghi nhận 4 cảnh báo mới.
- **Bảo toàn dự án** đối chiếu mã băm trước và sau. Giữ nguyên các tệp cấu hình, trọng số, video, nhãn, DB chính, ảnh bằng chứng và kết quả đánh giá cũ. Chi tiết ở mục `guard` trong JSON.

## 4. Giới hạn cần nêu khi bảo vệ

- Cơ chế ngăn đọc lại bộ đệm của ứng dụng. Nếu camera hoặc bộ giải mã liên tục trả ảnh đóng băng dưới dạng các lần đọc thành công mới, hệ thống vẫn coi là khung mới. So sánh pixel đơn thuần dễ loại cả biển đứng yên. Thời điểm nhận tại máy được dùng làm mốc quan sát, chưa có dấu thời gian phơi sáng từ camera. [ĐÃ XÁC MINH TRONG CODE: src/camera/stream_reader.py:132–146, 156–181] [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]
- Chọn 0,6 s làm ngưỡng thận trọng cho khoảng cách giữa hai khung trực tiếp được nhận, trước bước bỏ khung suy luận. Nếu xử lý quá chậm hoặc nguồn có tốc độ rất thấp, chuỗi có thể phải bắt đầu lại nhiều lần. Chưa hiệu chỉnh ngưỡng này trên Pi 4. [ĐÃ XÁC MINH TRONG CODE: src/camera/stream_reader.py:23, 167–178] [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]
- Thử trên Windows bằng nguồn mô phỏng, chưa thử ngắt mạng RTSP thật, đo Pi 4 hay chạy bền 24 giờ. Luồng native kẹt vĩnh viễn có thể giữ tài nguyên cho tới khi tiến trình kết thúc. Khi hết lượt kết nối lại, monitor trả mã lỗi để trình giám sát có thể khởi động lại. [ĐÃ XÁC MINH TRONG CODE: src/camera/stream_reader.py:84–90, 210–235] [ĐÃ XÁC MINH TRONG CODE: main.py:479–482] [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]

Mục này xử lý tính liên tục của **nguồn hình**. Cách tính thời gian khi **riêng vật thể bị che khuất** trong một luồng vẫn cấp ảnh đều thuộc mục 04. [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:192–213, 286–309]
