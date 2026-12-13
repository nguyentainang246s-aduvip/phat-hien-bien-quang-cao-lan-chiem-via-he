# Mục 05 • Bám vết biển hiệu và ranh giới vỉa hè

**DATN20224083 v2.0 · 13/12/2026 · mốc đối chiếu `2bdafb0`**

**Kết luận.** Đã khắc phục ca ID mới lọt qua ngưỡng thấp, lỗi cấp trùng ID giữa hai phiên và các trường hợp nối nhầm tái hiện được. Tổng số cảnh báo sau lọc trùng trên ba clip thử tải giữ ở 26. F1 trên ba clip gắn nhãn giữ ở 0,8966. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, probes, stress, quality_after]

## 1. Điều kiện nhận và nối ID

- Một ID ByteTrack mới phải đạt mức kích hoạt của ứng dụng. Mặc định lấy giá trị lớn hơn giữa ngưỡng chung 0,22 và sàn theo vùng 0,20 hoặc 0,45. Trong ROI, chỉ ID đã được chấp nhận và còn phù hợp về lớp, vị trí mới được duy trì ở 0,08. Ngoài ROI vẫn áp dụng sàn 0,45. Hộp chưa có ID dương không được nối vào lịch sử. [ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:59–81, src/tracking/tracker.py:209–254,369–386]
- `--conf` ghi đè mức kích hoạt cả khi nhập đúng giá trị mặc định 0,25 của detector. Trình phát web luôn gửi tùy chọn mặc định nên giá trị mặc định của web giữ nguyên cấu hình YAML. Việc hạ ngưỡng ứng dụng không bảo đảm ByteTrack tạo ID dưới ngưỡng riêng của nó. [ĐÃ XÁC MINH TRONG CODE: src/utils/config_loader.py:117–131, src/dashboard/web_app.py:80–89, main.py:182–186,563–566, configs/bytetrack_custom.yaml:6–9]
- ID cùng nguồn cần IoU tối thiểu 0,15 giữa hai quan sát liên tiếp hoặc 0,35 sau gián đoạn. Khi có dấu hiệu hai ID đổi chỗ, xét lại vị trí. Nối ID khác nguồn đòi hỏi cùng lớp, ít nhất hai lần thấy, IoU từ 0,35 và chênh lệch tối thiểu 0,10 giữa hai ứng viên tốt nhất. Nếu hai hộp cùng tranh một ID với điểm gần bằng nhau, hệ thống mở vết mới. Đây là lựa chọn bảo thủ để giảm nguy cơ kế thừa nhầm thời gian. [ĐÃ XÁC MINH TRONG CODE: src/tracking/tracker.py:209–283]
- Mỗi phiên có bộ đếm riêng. Khi đổi ID chỉ giữ ánh xạ hiện hành. Một ID được dùng lại ở nơi khác không được kế thừa chuỗi cũ khi hộp mất tính liên tục. Không thay đổi gói Ultralytics đã cài. [ĐÃ XÁC MINH TRONG CODE: src/tracking/session_bytetrack.py:10–31, src/tracking/tracker.py:125–126,278–282,369–386,415–436]
- Tracker và checker cùng xét ba điểm trên đáy hộp sau làm mượt EMA và cùng dùng `spatial.base_margin` mặc định 15 px. Tracker dùng tiếp xúc đáy để chọn ngưỡng. Checker mặc định yêu cầu thêm tỷ lệ giao từ 30% diện tích hộp trong cùng một đa giác. Kể cả đặt ngưỡng bằng 0, chỉ chạm biên vẫn không đủ. Đa giác tự cắt bị loại, cần vẽ lại nếu gặp cảnh báo. Khi trở về độ phân giải gốc, tọa độ được khôi phục tại chỗ. [ĐÃ XÁC MINH TRONG CODE: src/roi/geometry.py:13–60, src/roi/roi_manager.py:46–69,91–125, src/violation/checker.py:54–85,113–136, src/utils/config_loader.py:228–230,250–255]

## 2. Các phép thử tái hiện

Các ca dùng hộp giả lập, trừ ca hai phiên dùng hai mô hình PT, khung đầu của `video test.mp4` và bộ cấp ID thật. Có thêm kiểm thử gọi trực tiếp ByteTrack với hai bộ hộp qua nhiều lần cập nhật. [ĐÃ XÁC MINH TRONG CODE: tests/test_tracking_identity.py:60–244] [SỐ LIỆU THỰC NGHIỆM: nhat_ky.txt, kiem_chung.json, probes]

| Tình huống | Mục 04 | Mục 05 |
|---|---|---|
| ID mới điểm 0,12 trong ROI | Nhận | Loại |
| Đặt 0,65, ID mới điểm 0,30 | Nhận | Loại |
| Sau che khuất, hộp trở lại đúng vị trí ID 1 cạnh ID 2 | ID 2 | ID 1 |
| ID đổi ngay giữa hai khung liên tiếp | ID 5 | Giữ ID 1 |
| Một biển đổi ID nguồn 2.100 lần | 2.100 ánh xạ | 1 ánh xạ |
| Phiên B có ID 1–5, reset phiên A | B cấp lại 1 | B cấp 6 |
| Đáy sau EMA tại y = 113 px | Tracker ngoài, checker trong | Cả hai trong |
| Diện tích giao bằng 0, tắt tiếp đất và đặt ngưỡng 0 | Báo vi phạm | Loại |

Trong ca 8 Hz có tám lần che khuất, các hộp hiển thị tạm và lần đầu thấy lại không tăng thời gian. Tích lũy đủ 3 giây ở lượt số 33, chỉ báo một lần ở lượt 38 khi đạt mật độ 19/25, đánh số từ 0. [ĐÃ XÁC MINH TRONG CODE: tests/test_tracking_identity.py:204–218, src/tracking/verifier.py:147–166] [SỐ LIỆU THỰC NGHIỆM: nhat_ky.txt]

## 3. Đối chiếu trên sáu clip mô phỏng

Ba clip có nhãn dùng bộ chấm hiện hành. Có 16 đối tượng gắn nhãn và 2 dòng báo thừa. Tất cả 18 dòng giữ nguyên kết luận. Khi so 9 trường của từng dòng, chỉ dòng V1_OBJ_4 có chỉ số ghép thay đổi, IoU không gian từ 0,768 xuống 0,766 và IoU thời gian từ 0,975 lên 0,988. ID 6 ở video 3 xác nhận tại F073 thay cho F079, sớm 6 khung, tức 0,25 giây ở 24 FPS. Nhật ký ghi nhận 25 mẫu ở thời điểm xác nhận. 14 mốc còn lại giữ nguyên. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, comparison, first_confirmation_frames]

| Cấu hình | TP | FP | FN | TN | Precision | Recall | F1 mục 04 → 05 |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 12 | 2 | 2 | 2 | 0,8571 | 0,8571 | 0,8571 → 0,8571 |
| B | 13 | 2 | 1 | 2 | 0,8667 | 0,9286 | 0,8966 → 0,8966 |

[SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, quality_previous, quality_after]

Ba clip thử tải được chạy lại cả trên mã mục 04 và bản sửa. Các số đếm dưới đây mô tả đầu ra của hệ thống. Chưa có nhãn định danh độc lập để tính độ chính xác bám vết. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, stress.details] [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]

| Clip | Số vết trước → sau | Vết CONFIRMED | Cảnh báo sau lọc trùng |
|---|---:|---:|---:|
| videotest4 | 13 → 9 | 9 → 9 | 9 → 9 |
| videotest5 | 5 → 5 | 5 → 5 | 5 → 5 |
| videotest6 | 16 → 14 | 13 → 12 | 12 → 12 |

- Video 4 có một cảnh báo chuyển từ ID 10 tại 5,17 giây sang ID 7 tại 3,04 giây, ở vị trí gần trùng nhau. Cần xem lại vùng biển nhỏ này khi có nhãn theo khung. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, stress.details.videotest4]
- Video 6 trước đây có ID 6 và 33 với 51 và 27 lần phát hiện, hai hộp trung vị chỉ lệch 1 px ở đáy. Lần này ID 6 có 78 lần phát hiện. Cả 12 bản ghi cảnh báo của video 6 trùng với lần chạy lại mục 04. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, stress.details.videotest6]

## 4. Kiểm thử và bảo toàn dữ liệu

- Riêng mục 05 đạt 33/33. Toàn bộ đạt 138, bỏ qua 1 ca CLI ảnh do thiếu tệp gốc. Lần chạy đầu có hai lỗi kiểm thử. Ca hai lớp nay kiểm tra từng cặp lớp và ID độc lập với thứ tự. Ca lỗi Shapely xóa bộ nhớ đệm trước khi ép lỗi dựng đa giác và xác nhận lời gọi đã xảy ra. Có thêm ca lỗi tạo hộp khi đa giác đã nằm trong bộ nhớ đệm. [ĐÃ XÁC MINH TRONG CODE: tests/test_tracking_identity.py:142–160,315–324, tests/test_violation_checker.py:49–59, tests/test_main_cli.py:26–31] [SỐ LIỆU THỰC NGHIỆM: nhat_ky.txt, kiem_chung.json, first_attempt, tests, tracking_tests]
- Lệnh monitor dùng hai SQLite mới, bỏ 2 hoặc 11 khung. Mỗi mức có 15 hồ sơ chờ duyệt (4, 5, 6), 45 tệp ảnh thuộc ba lớp và 15/15 SHA-256 ảnh records khớp CSDL. Cả hai kiểm tra toàn vẹn SQLite trả về `ok`. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, db_checks]
- Trên CPU Intel Core i5-10300H, lần đo lại mục 04 đạt 21,7 FPS với PT và 26,9 FPS với ONNX. Bản cuối mục 05 lần lượt đạt 18,6 và 26,8 FPS. Mỗi phép đo 100 khung, 439 lần đạt điều kiện không gian và 4 sự kiện. Các lượt đo ngắn dao động, chưa thể kết luận bản vá làm tăng hoặc giảm tốc độ ổn định. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, benchmark_runs]
- Chạy trong bản sao tách biệt và so SHA-256 với bản chuyển vào workspace. Giữ nguyên trọng số, nhãn, video, các tệp ROI, DB chính, ảnh bằng chứng và báo cáo cũ. Tệp JSON kèm theo lưu danh sách thay đổi và lệnh thực nghiệm. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, guard, checks_in_isolated_copy]

## 5. Giới hạn

Hai biển cùng lớp bị che lẫn nhau, biển bị thay thế đúng vị trí cũ hoặc biển di chuyển nhanh có thể dẫn đến ghép nhầm hoặc tách vết. Các ngưỡng IoU và biên 0,10 là lựa chọn kỹ thuật ban đầu. Khi đổi phiên bản Ultralytics cần kiểm tra lại callback cấp ID. Mẫu thử không đủ để suy ra tỷ lệ báo sai theo camera mỗi ngày, độ bền 24/7, hiệu năng Pi 4 hay kết quả CCTV ngoài đường. Mức bỏ 11 khung chỉ là thử nghiệm trên máy Windows. [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]
