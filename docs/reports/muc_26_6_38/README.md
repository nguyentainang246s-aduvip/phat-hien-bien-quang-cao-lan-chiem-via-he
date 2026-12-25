# 26.6.38 — Xác minh bổ sung cho biển có độ tin cậy thấp

**YOLO11n · v15_1_final · ONNX Runtime CPU**

**Đề xuất thử tích hợp xác minh chọn lọc bằng vùng ROI ở 640 px.** Giữ ngưỡng tin cậy trung bình 0,40 cho luồng chính. Ở 2 Hz, phương án này tìm lại hai biển. Ở 8 Hz, tìm lại một biển. Cả hai nhịp đều giữ được 38 biển đã phát hiện đúng và chưa phát sinh cảnh báo sai trên bộ nhãn hiện tại. Đây là kết quả thí nghiệm. Cấu hình vận hành chưa thay đổi.

[SỐ LIỆU THỰC NGHIỆM: [Tổng hợp](summary.csv), [Thay đổi theo từng biển](changes.csv)]

## 1. Phạm vi và cách đo

13 video mô phỏng dài tổng cộng 128 giây, nguồn 24 khung hình/giây. Chạy lại cùng video ở hai nhịp lấy mẫu 2 và 8 Hz. Các nhịp này là số khung hình lấy từ mỗi giây video nguồn, không thể dùng để kết luận tốc độ xử lý thời gian thực. Chỉ 6 video có 43 nhãn dương và 2 nhãn âm được dùng tính Precision, Recall và F1. Bảy video còn lại kiểm tra hồi quy riêng. Không cộng gộp hai nhịp lấy mẫu.

Đã chạy 26 lượt nhận diện chính, ghi 1.280 lần gọi bộ bám vết. Dùng lại cùng quan sát cho 8 cấu hình, tổng cộng 208 lượt xác minh và 10.240 bước. So khớp đầu vào, mã nguồn, video và ROI bằng SHA-256. Mỗi cấu hình phải giảm số biển bỏ sót ở cả hai nhịp, giữ tất cả biển đúng, không thêm FP, cảnh báo ngoài mục tiêu, cảnh báo trùng hoặc cảnh báo xe tải. Đây là tiêu chí sàng lọc trên tập đã xem trong quá trình phát triển.

[SỐ LIỆU THỰC NGHIỆM: [Giao thức](protocol.json), [Đầu vào](../muc_26_6_37/inputs.json), [Dấu kiểm dữ liệu](primary.json), [Kiểm tra](verification.txt)]

## 2. Kết quả theo biển

Mỗi ô đếm theo thứ tự **TP / FP / FN**. Cả 16 tổ hợp đều có 2 TN. FP phát sinh do một cảnh báo không ghép được với nhãn. F1 = 2TP / (2TP + FP + FN).

| Phương án | 2 Hz | F1 ở 2 Hz | 8 Hz | F1 ở 8 Hz | Đạt cả hai nhịp |
|---|---:|---:|---:|---:|---|
| Mặc định 0,40 | 38 / 0 / 5 | 93,83% | 38 / 0 / 5 | 93,83% | Mốc đối chiếu |
| 0,375 | 39 / 0 / 4 | 95,12% | 39 / 0 / 4 | 95,12% | Có |
| 0,35 | 39 / 0 / 4 | 95,12% | 39 / 0 / 4 | 95,12% | Có |
| 0,30 | 39 / 1 / 4 | 93,98% | 39 / 1 / 4 | 93,98% | Không |
| 0,25 | 39 / 1 / 4 | 93,98% | 39 / 1 / 4 | 93,98% | Không |
| 0,20 | 41 / 1 / 2 | 96,47% | 41 / 1 / 2 | 96,47% | Không |
| 0,40 + toàn khung 960 px | 40 / 0 / 3 | 96,39% | 39 / 0 / 4 | 95,12% | Có |
| **0,40 + ROI 640 px** | **40 / 0 / 3** | **96,39%** | **39 / 0 / 4** | **95,12%** | **Có** |

- Với ROI 640 px, Recall tăng từ 88,37% lên 93,02% ở 2 Hz và 90,70% ở 8 Hz. Precision quan sát được là 100% ở cả hai nhịp.
- Ngưỡng 0,20 có F1 cao nhất nhưng tạo thêm cảnh báo T10 trong video 6, cũng gặp ở 0,25 và 0,30. Giữ nguyên nhãn, tính FP theo quy tắc ghép. Cần phân biệt cảnh báo không khớp nhãn với kết luận về vật thể ngoài đời.
- Nếu ngân sách tính toán hạn chế, 0,375 là phương án dự phòng không cần suy luận thêm. Ngưỡng 0,35 cho cùng kết quả. Hai ngưỡng chỉ tìm lại V1_OBJ_6.
- Trên 7 video hồi quy, cả 8 cấu hình ở cả hai nhịp đều khớp 15/16 mục tiêu trong vùng, không phát sinh cảnh báo thừa, trùng hoặc cảnh báo xe tải. Vẫn còn một mục tiêu chưa khớp.

[SỐ LIỆU THỰC NGHIỆM: [Tổng hợp](summary.csv), [Kết quả từng nhãn](scores.csv), [Cảnh báo](alerts.csv), [Hồi quy](regression.csv), [Xe tải](truck.csv)]

## 3. Vì sao xác minh bổ sung có tác dụng

Luồng chính nhận diện toàn khung theo cơ chế 640/960 px hiện có. Chỉ thử lại khi có quan sát thật, biển đứng yên trong vùng, đủ thời gian và mật độ quan sát, chưa phát cảnh báo, nhưng độ tin cậy trung bình dưới 0,40. Bản thử nghiệm thay duy nhất nhánh xét độ tin cậy trong bộ nhớ. Không ghi phát hiện bổ sung vào ByteTrack hay cộng thời gian quan sát.

Hai phương án dùng cùng trọng số qua bộ dự đoán riêng. Một phương án chạy lại toàn khung ở 960 px, bỏ qua khung đã chạy ở 960 px. Phương án kia cắt hình chữ nhật bao ROI kèm lề cấu hình, chạy ở 640 px rồi quy đổi tọa độ về ảnh gốc. Một lần suy luận dùng chung cho các biển cần kiểm tra trên cùng khung hình.

Mỗi ứng viên được thử tối đa 3 lần, cách nhau ít nhất 1 giây. Cần 2 lần khớp trong 2,5 giây. Mỗi lần phải cùng lớp, đạt độ tin cậy từ 0,40 và IoU từ 0,50, qua kiểm tra không gian và ghép một đối một. Cơ chế này khác tùy chọn cắt ROI cho toàn bộ video.

[ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:164–183,307–324,405–454, [experiment38.py](experiment38.py):47–126, [monitor38.py](monitor38.py):12–51]

**Hai trường hợp cần xem khi bảo vệ**

- V1_OBJ_6 được xác nhận bổ sung ở cả hai nhịp. V4_OBJ_4 chỉ được xác nhận thêm ở 2 Hz. Với ROI 640 px, hai khung 73 và 97 của video 4 đạt lần lượt 0,496 và 0,438, IoU 0,637 và 0,613.
- Ở 8 Hz, V4_OBJ_4 được một lần khớp tại khung 124. Khung 127 và 130 chưa cách đủ một giây. Các khung 136, 139 và 142 thiếu mật độ quan sát. Không có lần thứ hai đạt yêu cầu. Hiện tượng này chưa đủ để kết luận nhịp thấp tốt hơn.

V2_OBJ_9, V3_OBJ_17 và V6_OBJ_14 vẫn bị bỏ sót ở cả hai nhịp với ROI 640 px. Riêng V3_OBJ_17 không ghép được với đối tượng bám vết nên không thể được cứu bởi bước xác minh này.

[SỐ LIỆU THỰC NGHIỆM: [Lần xác minh](votes.csv), [Thay đổi](changes.csv), [Quan sát theo khung hình](../muc_26_6_37/frames.csv), [Kết quả từng nhãn](scores.csv)]

## 4. Chi phí trên máy kiểm thử

| Nhịp | Xác minh | Lượt chính | Lượt thêm | Thời gian thực trung bình mỗi lượt thêm | Tổng thời gian CPU bổ sung |
|---|---|---:|---:|---:|---:|
| 2 Hz | Toàn khung 960 px | 256 | 8 | 75,45 ms | 4.062,50 ms |
| 2 Hz | ROI 640 px | 256 | 9 | 32,30 ms | 1.875,00 ms |
| 8 Hz | Toàn khung 960 px | 1.024 | 9 | 66,96 ms | 4.296,88 ms |
| 8 Hz | ROI 640 px | 1.024 | 9 | 29,17 ms | 1.718,75 ms |

Trên CPU Intel Core i5-10300H, tổng thời gian CPU của riêng bước xác minh ROI thấp hơn khoảng 54% ở 2 Hz và 60% ở 8 Hz so với xác minh toàn khung. Hai phương án có kết quả theo nhãn như nhau. Thời gian CPU cộng trên các luồng của tiến trình, còn thời gian thực đo từ lúc bắt đầu xử lý ảnh đến khi ghép xong. Đã làm nóng bộ dự đoán phụ. Cột cpu_extra_pct lấy thời gian CPU bổ sung chia cho thời gian CPU của các lần bám vết chính đo riêng. Không quy đổi con số này thành tỷ lệ giảm FPS toàn ứng dụng.

[SỐ LIỆU THỰC NGHIỆM: [Chi phí](cost.csv), [Lượt bổ sung](calls.csv), [Lượt chính](primary_cost.csv), [Bước xác minh](timings.csv)]

## 5. Đối chứng bằng Monitor và SQLite

Chạy Monitor không giao diện với cơ sở dữ liệu riêng cho từng lượt. Đối chiếu ID, hộp, khung phát cảnh báo và số lần gọi bổ sung với kết quả phát lại. Kiểm tra trạng thái chờ duyệt và SHA-256 của ba ảnh trên mỗi hồ sơ.

| Cấu hình | Phạm vi | Lượt | Hồ sơ | JPEG |
|---|---|---:|---:|---:|
| ROI 640 px | 13 video × 2 nhịp | 26 | 109 | 327 |
| Ngưỡng 0,375 | Video 1 và 6 × 2 nhịp | 4 | 30 | 90 |

139 hồ sơ là tổng số bản ghi kiểm thử, gồm các lần chạy lại cùng cảnh. Tuyệt đối không dùng số này làm số biển độc lập. Dữ liệu thử lưu riêng dưới `artifacts/runs/sweep_26_6_38/`.

[SỐ LIỆU THỰC NGHIỆM: [Nhật ký Monitor](monitor.csv), [Kết quả kiểm tra](verification.txt)]

## 6. Giới hạn và hướng triển khai

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Chỉ có hai nhãn âm, video ngắn và tổng hợp bằng AI. Chưa chứng minh tỷ lệ cảnh báo sai ngoài thực địa hoặc hiệu năng Raspberry Pi 4. Mỗi phép đo chỉ có 8–9 lượt xác minh bổ sung. Chưa đo RAM của bộ dự đoán thứ hai, nhiệt độ, độ trễ khi nhiều biển cùng xuất hiện hay độ ổn định giao diện sau khi xác nhận. Cần thử dưới tùy chọn mặc định tắt, kiểm tra trạng thái ở các khung sau cảnh báo, giới hạn bộ nhớ lịch sử và đo lại trên Pi 4 trước khi quyết định bật mặc định.

## 7. Tái lập

Dùng Python của dự án từ thư mục gốc, giữ nguyên dữ liệu cục bộ, mô hình, ROI và môi trường đã ghi ở [tệp đầu vào](../muc_26_6_37/inputs.json). Chạy không kèm `-O`. Nếu cần giữ nguyên kết quả đo hiện tại, hãy chạy trong bản sao workspace vì các lệnh ghi lại tệp kết quả. Nếu thiếu dữ liệu đệm toàn khung của mục 26.6.37, chạy [capture37.py](../muc_26_6_37/capture37.py) trước rồi chạy đủ bốn lệnh.

```powershell
python docs/reports/muc_26_6_38/capture38.py
python docs/reports/muc_26_6_38/experiment38.py
python docs/reports/muc_26_6_38/monitor38.py
python docs/reports/muc_26_6_38/verify38.py
```

Khi còn đủ tệp cục bộ, chỉ cần lệnh cuối để kiểm tra lại bộ kết quả đã tạo. Tệp SQLite, ảnh và dữ liệu đệm nằm ngoài thư mục báo cáo. Thời gian, đường dẫn từng lần chạy và mã băm tệp sinh lại có thể thay đổi.
