# DATN20224083 v2.0 · Mục 04 · Độ trễ xử lý, che khuất và chuyển động

**Kiểm chứng ngày 13/12/2026.** Khi đầu đọc vẫn nhận đủ 24 FPS, ba lần mô phỏng bên xử lý bận 0,667–0,875 giây đều giữ được chuỗi theo dõi. Khi biển chỉ xuất hiện ở giây 0 và 3, hệ thống không còn phát cảnh báo tại giây 3. Với biển tĩnh xuất hiện đều, cả 2 Hz và 8 Hz vẫn xác nhận đúng mốc 3 giây. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, mục probes]

[Mốc mục 03](../muc_03_61cee6d5/bao_cao.md) · [Số liệu và mã băm](kiem_chung.json) · [Nhật ký và mã tái hiện](nhat_ky.txt)

## 1. Phân biệt nguồn hình chậm và xử lý chậm

| Trường hợp mô phỏng | Mục 03 | Mục 04 |
|---|---|---|
| Đầu đọc cấp liên tục 24 FPS, bên xử lý nhận khung tiếp theo sau 16, 18 hoặc 21 chu kỳ | Cả ba lần đều báo gián đoạn | Không lần nào báo gián đoạn |
| Ngừng cấp 0,75 giây, sau đó có thêm ba ảnh trước khi vòng chính đọc lại | Báo gián đoạn | Báo đúng một lần |
| Ảnh cũ 0,8 giây trong bộ đệm | Bỏ ảnh | Bỏ ảnh |
| Chỉ cấp một ảnh, gọi đọc 22 lần với YOLO ONNX và SQLite tạm | 1 lần suy luận, 0 hồ sơ | 1 lần suy luận, 0 hồ sơ |

[SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, mục probes và frozen_capture, ../muc_03_61cee6d5/kiem_chung.json]

Trước đây, cùng một ngưỡng kiểm tra cả tuổi ảnh và khoảng cách giữa hai khung được vòng chính nhận. Mục 04 giữ riêng ngưỡng tuổi ảnh 0,6 giây và ngưỡng gián đoạn thu 0,6 giây. Luồng nền so sánh hai mốc giải mã liên tiếp, lưu dấu gián đoạn đến khi có ảnh mới được nhận. Đổi phiên kết nối và đổi kích thước vẫn khởi động lại theo dõi. [ĐÃ XÁC MINH TRONG CODE: src/camera/stream_reader.py:20–24, 139–151, 173–188] [ĐÃ XÁC MINH TRONG CODE: main.py:321–341]

## 2. Một biển được xác nhận khi nào?

- **Thời lượng.** Chỉ cộng khi hai lượt suy luận liên tiếp đều thấy thật cùng ID trong ROI, đủ điều kiện chuyển động. Một cặp được tính tối đa một chu kỳ theo nhịp suy luận danh nghĩa nếu biết nhịp. Hộp dự đoán, mẫu mất dấu và khoảng nối tới lần tái xuất không được cộng. Với tín hiệu đều, cần 7 mẫu ở 2 Hz hoặc 25 mẫu ở 8 Hz để đủ 3 giây, tính cả mốc đầu. [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:133–165, 218–247, 296–327]
- **Tính liên tục.** Mất quan sát vi phạm quá 1,5 giây làm chuỗi bằng chứng của ID đó bắt đầu lại. Nếu mất cả vị trí thật quá ngưỡng, lịch sử chuyển động cũng được xóa. Khoảng nghỉ ngắn không làm tăng thời gian đứng yên. Vận tốc và độ dời vẫn được tính trên mốc thu và tọa độ thực. [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:188–205, 249–260] [ĐÃ XÁC MINH TRONG CODE: src/tracking/motion_filter.py:74–143, 151–158]
- **Mật độ.** Cần ít nhất 75% lượt suy luận trong cửa sổ gần nhất có quan sát hợp lệ. Với cấu hình chuẩn, cửa sổ là 7 lượt ở 2 Hz hoặc 25 lượt ở 8 Hz. Kiểm tra này kết hợp với thời lượng tích lũy và độ tin cậy. Các khung bỏ qua có chủ đích không đi vào mẫu số. [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:133–165, 305–338]
- **Cấu hình.** Hai tham số mới là `temporal.max_observation_gap_seconds` và `temporal.min_observation_ratio`. Giữ ngưỡng xác nhận 3 giây, đứng yên 2 giây, 35 px/s, 40 px và độ tin cậy trung bình 0,40. Đặt `confirm_seconds=0` để chọn chế độ đếm mẫu thật theo `confirm_frames`. Các điều kiện về chuyển động và độ tin cậy vẫn áp dụng. Monitor hiển thị tiến độ theo đơn vị đang sử dụng. [ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:41–51, 66–75] [ĐÃ XÁC MINH TRONG CODE: src/utils/config_loader.py:66–72, 179–182, 270–285] [ĐÃ XÁC MINH TRONG CODE: main.py:186–188, 370–372, 416–419]

## 3. Kiểm tra riêng bộ xác minh

Trong bảng, mỗi ô ghi giây phát cảnh báo đầu tiên tính từ mốc 0. Dữ liệu là hộp giả lập, cùng ID, độ tin cậy 0,9 và đồng hồ mô phỏng. Phép thử này tách riêng hành vi của bộ xác minh. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, mục probes]

| Kịch bản | 2 Hz trước → sau | 8 Hz trước → sau |
|---|---|---|
| Biển đứng yên xuất hiện đều | 3 → 3 | 3 → 3 |
| Chỉ quan sát ở giây 0 và 3 | 3 → không báo | Không báo cả hai |
| Giữa hai mốc chỉ có hộp dự đoán, từ giây 3 thấy thật liên tục | 3 → 6 | 6 → 6 |
| Mất đúng một mẫu ở giây 1,5 hoặc thay bằng hộp dự đoán | 3 → 4 | 3 → 3,25 |
| Cứ ba lượt lại thiếu một, quan sát trong 6 giây | 3 → không báo | 3 → không báo |
| Biển dịch chuyển 50 px/s suốt 6 giây | Không báo cả hai | Không báo cả hai |

**Chi phí của quy tắc mới.** Nếu mọi lượt AI đều cách nhau 0,9 giây trong khi bộ lọc vẫn được cấu hình ở 2 Hz, thời điểm báo là 5,4 giây. Nếu cấu hình 8 Hz trong cùng tình huống, thời điểm báo là 21,6 giây. Hai phép thử cố ý tạo tải chậm kéo dài để chỉ ra tác động của nhịp danh nghĩa. Giữ chuỗi khi CPU bận vẫn có thể dẫn tới báo muộn. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, mục probes.after.2.slow và probes.after.8.slow]

## 4. Kiểm thử và kết quả trên sáu clip mô phỏng AI

- **pytest** thu thập 106 ca, 105 đạt, 1 bỏ qua, 0 lỗi và không ghi nhận cảnh báo. Thêm 34 ca. Lặp lại riêng 52 ca camera và thời gian đều đạt. Bài ảnh tĩnh cũ ở `tests/test_main_cli.py:26` vẫn thiếu ảnh. [SỐ LIỆU THỰC NGHIỆM: nhat_ky.txt]
- **Ba clip có nhãn.** 18/18 dòng chấm của ROI B khớp mục 03, gồm 16 nhãn và 2 phát hiện dư. 13 TP, 2 FP, 1 FN, 2 TN. Precision 86,67%, Recall 92,86%, F1 89,66%. ROI A giữ F1 85,71%. Ba lần lặp cho cùng số đếm. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, mục comparison, quality_after và trials]
- **Thời điểm xác nhận.** Trong 15 track được xác nhận trên ba clip có nhãn, 14 giữ nguyên khung đầu tiên. ID 6 ở video test3 (V3_OBJ_11) vẫn là TP. Lần xác nhận đầu tiên chuyển từ khung 73 sang 79, muộn thêm 0,25 giây ở 24 FPS. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, mục first_confirmation_frames]
- **Ba clip thử tải.** Cả hai bản đều có 27 track xác nhận và 26 cảnh báo sau khử trùng (9, 5, 12). Số track xác nhận ở clip 4/5/6 đổi từ 10/5/12 sang 9/5/13. Đối chiếu ID trong hai lần chạy, ID 10 của clip 4 chuyển từ 3,79 sang 5,17 giây. ID 3 và 5 của clip 5 chuyển từ 3,04 sang 3,54 giây. Bộ clip này chưa có nhãn nên không suy ra mức tăng hay giảm báo sai. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, mục stress]
- **Monitor và lưu ảnh.** Ở cả mức bỏ 2 và 11 khung, mỗi DB tạm có 15 hồ sơ chờ duyệt (4, 5, 6), đủ 45 ảnh và 15/15 SHA-256 ảnh records khớp. Kiểm tra toàn vẹn SQLite đều đạt. Các số đếm chưa thể hiện độ chính xác độc lập của mức bỏ 11 khung. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, mục db_checks]
- **Bảo toàn dữ liệu.** Các lần chạy dùng bản sao tách biệt. Giữ nguyên DB chính, trọng số, nhãn, video, ROI, các ảnh và kết quả thử cũ. Mục 03 còn ở dạng thay đổi trong workspace khi bắt đầu nên mốc đối chiếu dùng mã băm từng tệp. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, mục guard và comparison_runs]

## 5. Giới hạn

Hai giá trị 1,5 giây và 75% là lựa chọn ban đầu cần hiệu chỉnh. Chưa đo Raspberry Pi 4, RTSP thật, độ trễ thực của suy luận 960 px và ghi ba JPEG đồng thời. Bộ thử tạo độ trễ bằng đồng hồ mô phỏng. Nếu chính bộ giải mã liên tục trả khung mới với hình đóng băng, số thứ tự vẫn có thể tăng. Kết quả trên sáu video mô phỏng chưa cho biết tỷ lệ báo sai trên camera mỗi ngày. [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]
