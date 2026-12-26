# 26.6.42 · Kiểm toán Ground Truth và phép chấm video

**Kết luận cho YOLO11n, v15_1_final.** Trên 6 video mô phỏng đã dùng trong phát triển, cấu hình 640 px có kiểm tra lại ROI ở 2 Hz đạt **40 TP, 0 FP, 3 FN, 2 TN** theo quy ước hiện tại. Precision 100% là 40/40 cảnh báo đúng theo nhãn đã khóa. Recall 93,02% là 40/43 biển cần cảnh báo. F1 bằng 96,39%. Khi bắt buộc IoU trung vị ≥ 0,50, cả 45 kết quả và ID ghép đều giữ nguyên. Chưa đủ cơ sở kết luận hệ thống không báo nhầm trên cảnh mới.

[Mở trang đối chiếu trên máy kiểm toán](../../../artifacts/runs/audit_26_6_42/doi_chieu_gt_42.html) · [Quy trình gán nhãn và chấm độc lập](protocol.md) · [Nhận xét từng biển](notes.csv) · [Đối chiếu ID](matches.csv) · [Nhật ký sự kiện](events.csv) · [Mã băm](SHA256SUMS)

## 1. Phạm vi và cách kiểm chứng

[SỐ LIỆU THỰC NGHIỆM: configs/ground_truth/v1.1/labels.json, geometry.csv, notes.csv] Sáu video dài 10 giây mỗi video. Cả 45 nhãn bao phủ 0–10 giây, gồm 43 VIOLATION và 2 NORMAL. Kiểm tra ID, hộp, thời gian, danh sách loại trừ, mã băm nguồn video và ROI. Đối chiếu hình tại khung 1, 61, 121, 181 và 240 của mỗi video, tổng cộng 30 khung nguồn và 225 lượt xem theo biển. Trang HTML chỉ đọc. Bảy video hồi quy còn lại không được cộng vào mẫu 45 nhãn.

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_26_6_42/audit42.py:82–165, docs/reports/muc_26_6_42/protocol42.py:35–92] Chấm lại **36 bản ghi suy luận đã lưu** từ mục 26.6.37 và 26.6.40. Kiểm tra mã băm đầu vào, số khung, nhịp suy luận và cấu hình. Đối chiếu bộ chấm gốc với cách dựng lại ma trận ghép từ các quan sát trên từng track. Hai bên dùng cùng thuật toán gán của SciPy. Khớp cả 270 kết quả theo nhãn và ID ghép với bộ chấm gốc, khớp phân loại từng nhãn với bảng đã lưu. Không chạy lại suy luận 6 video trong bước này. 241 sự kiện thuộc nhiều lượt chạy trên 6 cảnh, không được coi là 241 mẫu độc lập.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] [Kiểm toán 26.6.41](../muc_26_6_41/README.md) tìm thấy nội dung chung giữa video 2, 3 và train, giữa video 1 và test. Chưa xác định chiều sao chép. Dùng cả 6 cảnh làm bộ hồi quy nội bộ. Không sử dụng 3 cảnh còn lại để công bố kết quả kiểm thử độc lập sau khi đã xem kết quả. Việc rà 5 mốc không chứng minh đã gán đủ mọi biển xuất hiện thoáng qua.

## 2. Chất lượng nhãn

[SỐ LIỆU THỰC NGHIỆM: geometry.csv, notes.csv, matches.csv] 30 nhãn chưa thấy vấn đề rõ tại các mốc kiểm tra, **14 nhãn cần người xem lại** do khó xác định chân, bị cắt hoặc có điểm chưa rõ, **1 nhãn cần quyết định về phạm vi**. Đây là phân loại ưu tiên rà soát. Không tự ý sửa hay loại nhãn nào.

| ID | Bằng chứng | Xử lý đề xuất |
|---|---|---|
| V3_OBJ_14 | Nhãn NORMAL ghi “Bảng lớn ốp mặt tiền”, giao ROI 0%. Không ghép track, trạng thái UNKNOWN vẫn tính TN. | Đối chiếu lại phạm vi. Nếu đúng là bảng ốp cố định, ghi là vật gây nhiễu ngoài phạm vi ở lần phát hành nhãn mới. |
| V1_OBJ_5 | Nhãn NORMAL còn lại bị cắt sát trái, giao ROI 24,3%. Track 4 NORMAL ở 2 Hz. | Xác minh phần chân. Bổ sung mẫu âm đặt đất nhìn trọn chân và rõ vị trí. |
| V4_OBJ_6 | Hộp chạm mép dưới, giao ROI 87,3%. Chỉ riêng nhãn này đổi kết quả hình học khi giảm dung sai từ 15 xuống 0 px. | Xem toàn cảnh và các khung liền kề trước khi xác nhận vị trí chân. |

[ĐÃ XÁC MINH TRONG CODE: src/violation/checker.py:67–84, src/roi/geometry.py:69–73] Đưa hộp GT qua điều kiện giao ít nhất 30% diện tích hộp và có ít nhất một trong ba điểm đáy nằm trong vùng hoặc trong dung sai 15 px cho kết quả phù hợp 45/45. Kiểm tra này chỉ cho biết nhãn nhất quán với quy tắc hình học của phần mềm. Phải dựa vào bối cảnh để xác nhận chân thật. Không dùng chính thuật toán để xác lập nhãn chuẩn hoặc kết luận vi phạm hành chính.

## 3. Quy tắc ghép và đếm

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:50–72,88–161] Hàm có chữ `best` tính **trung vị IoU** của các hộp quan sát trong khoảng nhãn. Tâm track lấy trung vị từng tọa độ. Cặp đủ điều kiện khi IoU ≥ 0,05 **hoặc** tâm track nằm trong hộp GT và cách tâm GT tối đa 150 px. Điểm ghép gồm 40% IoU, 30% thành phần khoảng cách, 30% thành phần thời gian và cộng 0,3 nếu tâm ở trong. Điểm tối thiểu 0,2. Điểm có thể vượt 1, không phải xác suất. Gán một-một trên toàn video bằng thuật toán Hungarian, kể cả track chưa xác nhận.

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:175–223,248–290, src/evaluation/evaluate_videos.py:276,316–331] Mỗi track đạt CONFIRMED được tính một lần. Trạng thái xét là mức cao nhất đã đạt trong clip. Sự kiện thông báo được lưu riêng.

| Tình huống | Kết quả |
|---|---|
| VIOLATION ghép track CONFIRMED | TP |
| VIOLATION không ghép hoặc ghép track chưa CONFIRMED | FN |
| NORMAL ghép track CONFIRMED | FP |
| NORMAL không ghép hoặc ghép track chưa CONFIRMED | TN |
| Track CONFIRMED không được gán cho nhãn nào | Cộng thêm một FP |

[SỐ LIỆU THỰC NGHIỆM: sweep.csv, events.csv] Kiểm tra TP + FN = 43 và TP + FP = số track CONFIRMED. Không có thông báo lặp trên cùng ID trong từng lượt đã chấm. TN ở đây đo việc không cảnh báo cho nhãn âm, kể cả khi không phát hiện được biển. Không dùng 2 TN để suy ra độ đặc hiệu đáng tin cậy. Khi có FP không ghép, tổng bốn ô có thể lớn hơn 45.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Với nhãn chỉ xuất hiện một phần clip, track có thể được ghép nhờ quan sát trong khoảng nhãn nhưng đạt CONFIRMED bên ngoài khoảng đó. Phải kiểm tra thời điểm sự kiện trước khi dùng cho ca này. Cả 45 nhãn hiện tại trải hết clip.

## 4. Kết quả theo cấu hình

[SỐ LIỆU THỰC NGHIỆM: sweep.csv, matches.csv, events.csv, artifacts/runs/sweep_26_6_40/installed/2/video_test.json] 640 là kích thước đầu vào cơ sở. Cấu hình đang dùng cho phép nâng lên 960 khi xác nhận. Hz là nhịp lấy mẫu theo thời gian video. Không suy ra tốc độ xử lý trên Pi 4.

| Chế độ | Hz | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 640 toàn khung, không kiểm tra lại | 2 và 8, mỗi lượt | 38 | 0 | 5 | 2 | 100% | 88,37% | 93,83% |
| 640 có kiểm tra lại ROI | 2 | 40 | 0 | 3 | 2 | 100% | 93,02% | 96,39% |
| 640 có kiểm tra lại ROI | 8 | 39 | 0 | 4 | 2 | 100% | 90,70% | 95,12% |
| 960 cố định có kiểm tra lại ROI | 2 và 8, mỗi lượt | 41 | 2 | 2 | 2 | 95,35% | 95,35% | 95,35% |

Ở 640 có kiểm tra lại ROI, 2 Hz, số TP trên nhãn dương theo thứ tự video 1–6 là **5/5, 4/5, 7/8, 9/9, 5/5, 10/11**. V2_OBJ_9 ghép track 6 và V6_OBJ_14 ghép track 11, cả hai dừng ở SUSPECTED. V3_OBJ_17 không ghép được track. Không thể suy ra chỉ từ kết quả này rằng bộ phát hiện chưa từng thấy biển. Ở 960 cố định, hai FP theo quy ước là cảnh báo không ghép ở video 5 và 6. Cần kiểm tra khung cảnh báo trước khi kết luận lỗi mô hình hay thiếu nhãn.

## 5. Hai biển kề nhau và độ nhạy

[SỐ LIỆU THỰC NGHIỆM: matches.csv, events.csv, sweep.csv, changes.csv] Ở 640 có kiểm tra lại ROI, 2 Hz, **8 nhãn** có nhiều ứng viên. V3_OBJ_15 và V3_OBJ_16 cùng có thể ghép các track 6, 7, 8, 10. Phép gán chọn 6 và 8 tương ứng, IoU trung vị 0,862069 và 0,601546. Không tìm thấy phương án khác cùng số cặp và cùng tổng điểm trong sai số 10⁻⁹. Cả 40 cảnh báo đều ghép đúng nhãn có IoU lớn nhất ngay tại khung cảnh báo, thấp nhất 0,53125. Ở 8 Hz, riêng V3_OBJ_16 tại khung 181 có IoU 0,48057. Cần phân biệt IoU tức thời và trung vị cả track.

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_26_6_42/protocol42.py:35–92, tests/test_audit_26642.py] Thử lại 11 ngưỡng IoU bắt buộc, bỏ ngoại lệ tâm, giữ cách tính điểm và giải lại phép gán. Trường hợp kiểm thử hộp 2×2 nằm giữa hộp 20×20 cho thấy quy tắc gốc có thể nhận cặp IoU 0,01. Trên dữ liệu đã lưu, mọi ngưỡng đã thử từ 0,05 đến 0,50 đều giữ nguyên ID và kết quả ở cả 6 cấu hình.

[SỐ LIỆU THỰC NGHIỆM: sweep.csv, changes.csv] Trích kết quả 640 có kiểm tra lại ROI, 2 Hz.

| Điều kiện ghép | TP | FP | FN | TN | F1 | Nhãn có nhiều ứng viên |
|---|---:|---:|---:|---:|---:|---:|
| Gốc v3 | 40 | 0 | 3 | 2 | 96,39% | 8 |
| ≥ 0,50 | 40 | 0 | 3 | 2 | 96,39% | 2 |
| ≥ 0,55 | 39 | 1 | 4 | 2 | 93,98% | 1 |
| ≥ 0,60 | 37 | 3 | 6 | 2 | 89,16% | 1 |
| ≥ 0,75 | 19 | 21 | 24 | 2 | 45,78% | 1 |

Cảnh báo vẫn giữ nguyên. Khi một cặp TP không còn được ghép, cùng một trường hợp có thể sinh một FP không ghép và một FN. Đây là thay đổi của phép chấm. Không thay ngưỡng phát hiện hay cấu hình chạy.

[SỐ LIỆU THỰC NGHIỆM: jitter.csv] Dịch từng hộp GT 2 px theo từng chiều của một trục, loại phép dịch vượt khung. Với 177 phép dịch hợp lệ mỗi quy tắc, v3 giữ nguyên mọi cặp. Ngưỡng 0,50 thay đổi hai liên kết, không đổi sang ID khác. Dịch V4_OBJ_4 xuống 2 px làm mất một TP và thêm một FP cùng một FN. Dịch V6_OBJ_14 sang phải 2 px đổi liên kết nhưng vẫn FN. Ưu tiên kiểm tra sai số vẽ hộp trước khi diễn giải các chênh lệch nhỏ.

## 6. Tái lập

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_26_6_42/audit42.py, docs/reports/muc_26_6_42/jitter42.py, docs/reports/muc_26_6_42/page42.py] Chạy từ gốc dự án trong môi trường Python 3.11+ có phụ thuộc dự án và SciPy. Cần bản gốc video, ROI, các tệp đối chiếu 26.6.37–40 và bản ghi cục bộ trong `artifacts/runs/sweep_26_6_37` và `artifacts/runs/sweep_26_6_40`. Sao lưu bảng nếu đã sửa vì hai lệnh đầu tái tạo CSV. HTML chứa hình nguồn, giữ ở máy kiểm toán.

```bash
python -B docs/reports/muc_26_6_42/audit42.py
python -B docs/reports/muc_26_6_42/jitter42.py
python -B docs/reports/muc_26_6_42/page42.py
python -B docs/reports/muc_26_6_42/smoke42.py
python -B -m pytest -q tests/test_audit_26642.py
```

[SỐ LIỆU THỰC NGHIỆM: pytest.txt] Bộ kiểm thử toàn dự án đạt 839 bài và 4 kiểm thử con. Phép thử video trống chỉ xác nhận công cụ hoạt động trên tín hiệu nhân tạo. Xem [quy trình riêng](protocol.md) trước khi đo khả năng báo nhầm.
