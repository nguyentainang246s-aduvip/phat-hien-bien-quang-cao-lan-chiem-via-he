# 26.6.18 · v14_final đại diện cho sáu cảnh CCTV mô phỏng đến đâu?

[Mở giao diện đối chiếu](review.html) · [Kết quả tổng hợp](summary.json) · [Danh sách cảnh](scenes.csv) · [Từng hộp](boxes.csv) · [Ảnh đã xem](sample.csv) · [Kết quả theo nhóm](breakdown.csv) · [Từng biển video](diagnostics.csv)

**Đề xuất giữ nguyên D_26n và tập dữ liệu hiện hành.** Nếu bổ sung dữ liệu sau khi đánh giá D, ưu tiên cảnh có góc cao nhìn dọc đường, nhiều biển và ánh sáng chạng vạng hoặc ban đêm. Tách nguồn khi đánh giá. Tỷ lệ biển nhỏ chung trong train khá sát sáu video, nhưng hình ảnh dày biển trong ánh sáng chiều tối xuất hiện ít hơn đáng kể.

## 1. Phạm vi và mức tin cậy

[ĐÃ XÁC MINH TRONG CODE: audit18.py:132–239] Đọc trực tiếp các tệp ảnh và nhãn YOLO ở train, valid, đối chiếu mã băm với inventory của 26.6.13. Đối chiếu SHA-256 video, nhãn đóng băng và cấu hình với đầu vào của 26.6.17. Không đọc ảnh hoặc nhãn test. Chỉ có một lớp biển quảng cáo. Không xem biển gắn cao là đối tượng cần bổ sung.

[SỐ LIỆU THỰC NGHIỆM: ../../../configs/ground_truth/v1.1/labels.json, scenes.csv] Sáu video AI có hỗ trợ gán nhãn, mỗi video 240 khung trong 10 giây. Mỗi biển dùng một hộp xấp xỉ xuyên suốt clip. Đếm 45 đối tượng một lần, gồm 43 trường hợp dương và 2 âm về lấn chiếm. Phân tích phát hiện biển tính cả hai loại. Recall cảnh báo chỉ tính trên 43 dương. Số biển là số nhãn trong phạm vi đã duyệt, có thể khác số bảng hiệu nhìn thấy trong phố.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Đây là kiểm toán mức tương đồng với sáu cảnh phát triển. Không có mẫu camera thực địa được xác nhận, chưa thể ước lượng hiệu năng theo phường, mùa, loại camera hoặc số cảnh báo sai mỗi ngày. Không coi 1.440 khung là 1.440 bối cảnh độc lập.

## 2. Kích thước và mật độ

[SỐ LIỆU THỰC NGHIỆM: summary.json, scenes.csv, boxes.csv]

| Đại lượng | Train | Valid | 6 video |
|---|---:|---:|---:|
| Ảnh hoặc cảnh | 1.030 | 137 | 6 |
| Nguồn ước lượng theo nhóm mở rộng hoặc mã video | 572 | 73 | 6 mã |
| Tổng hộp | 3.200 | 395 | 45 |
| Biển trung bình mỗi ảnh hoặc cảnh | 3,11 | 2,88 | 7,50 |
| Từ 5 biển trở lên | 243 (23,6%) | 29 (21,2%) | 6/6 |
| Từ 9 biển trở lên | 39 | 5 | 3/6 |
| Dưới 8 px tại 640 | 85 | 12 | 0 |
| Từ 8 đến dưới 16 px tại 640 | 592 | 77 | 9 |
| Từ 16 đến dưới 32 px tại 640 | 1.053 | 118 | 15 |
| Từ 32 px tại 640 | 1.470 | 188 | 21 |
| Dưới 16 px tại 640 | 677 (21,16%) | 89 (22,53%) | 9 (20,00%) |
| Dưới 16 px sau quy đổi lên 960 | 242 (7,56%) | 32 (8,10%) | 2 (4,44%) |
| Trung vị cạnh ngắn tại 640 | 29,67 | 31,26 | 31,00 |

[ĐÃ XÁC MINH TRONG CODE: audit18.py:84–99,144–176] Cạnh ngắn quy đổi bằng cạnh ngắn của hộp gốc nhân 640 hoặc 960 rồi chia cạnh dài ảnh. Tính theo độ rộng và chiều cao YOLO trước khi làm tròn. Hộp đúng 16 px nằm ngoài nhóm nhỏ. Các bảng so sánh mô hình giữ cùng nhóm nhỏ đã xác định ở 640 khi chạy cả hai cỡ.

[SỐ LIỆU THỰC NGHIỆM: scenes.csv] Mức 5 là số nhãn thấp nhất trong sáu cảnh. Kiểm tra thêm ở mức 9 vẫn thấy chênh lệch. Sáu video thiếu hẳn cảnh 0–4 biển và không có hộp dưới 8 px tại 640. Trong train có 94 ảnh nền không nhãn. Video có nhiều biển thuận lợi cho kiểm tra bám đồng thời nhưng ít cơ hội kiểm tra báo nhầm trên cảnh vắng.

## 3. Góc nhìn, bối cảnh và ánh sáng

[SỐ LIỆU THỰC NGHIỆM: sample.csv, visual_codes.txt, dense_codes.txt] Phân loại trực quan một lượt trên ảnh thu nhỏ. Mẫu ban đầu lấy theo thứ tự SHA-256 của chuỗi 260618/tập/tên_tệp, chọn 150 ảnh train thuộc 137 nhóm và 48 ảnh valid thuộc 34 nhóm. Xem thêm 204 ảnh train và 18 valid để phủ đủ mọi ảnh có từ 5 biển. Tổng cộng 420 ảnh riêng biệt và khung đầu của 6 clip. Chỉ dùng mẫu ban đầu khi ước lượng tỷ lệ góc nhìn tổng quát.

| Góc nhìn | Mẫu train | Mẫu valid | Video |
|---|---:|---:|---:|
| H · Nhìn cao xuống, thấy rõ mặt trên, mặt đường hoặc mái che | 107/150 (71,3%) | 33/48 (68,8%) | 6/6 |
| M · Hơi cao hoặc độ dốc chưa rõ | 37/150 | 11/48 | 0/6 |
| L · Gần tầm mắt, phối cảnh ngang | 6/150 | 4/48 | 0/6 |
| H và W · Nhìn cao dọc đường có chiều sâu | 62/150 | 20/48 | 6/6 |

Mã bối cảnh chủ đạo gồm W dọc đường, F mặt tiền, P vỉa hè cận cảnh và J giao lộ. Mã ánh sáng gồm D ban ngày, T chạng vạng và N đêm. Mỗi dòng mẫu có một mã ba ký tự. Ví dụ HWT là góc cao dọc đường lúc chạng vạng. Có thể tra ảnh bằng số thứ tự trong từng tập. Mã bổ sung theo cùng thứ tự sau khi loại mẫu ban đầu và lọc ảnh nhiều biển. Nhãn trực quan có tính chủ quan, chưa được người thứ hai xác nhận. Không suy ra chiều cao theo mét hay góc nghiêng theo độ. Khoảng Wilson trong summary.json chỉ có tính tham khảo vì các ảnh có thể cùng nhóm nguồn.

[SỐ LIỆU THỰC NGHIỆM: summary.json, trường dense_census] Đã duyệt đủ cả 272 ảnh train/valid có tối thiểu 5 hộp nên các hàng sau tính trên toàn tập theo quy ước trực quan đã nêu.

| Điều kiện cộng dồn | Train | Valid | Video |
|---|---:|---:|---:|
| Từ 5 biển | 243 | 29 | 6 |
| Thêm góc cao | 161 | 25 | 6 |
| Thêm đường có chiều sâu | 127 | 17 | 6 |
| Thêm ít nhất một biển nhỏ tại 640 | 110 | 16 | 4 |
| Thêm cảnh chạng vạng hoặc đêm | **31/1.030** | **2/137** | **4/6** |

31 ảnh train thuộc 31 nhóm nguồn mở rộng, gồm 16 cảnh chạng vạng và 15 cảnh đêm. Hai ảnh valid là #44 và #120. Bốn video tương ứng là 3, 4, 5, 6. Đây là nhóm thăm dò sau khi xem dữ liệu. Không dùng 4/6 làm tỷ lệ mục tiêu cho một bộ train mới.

[ĐÃ XÁC MINH TRONG CODE: ../../../src/tracking/tracker.py:189–204, ../../../configs/settings.yaml:92–93, audit18.py:69–70] Đo mức xám trên lưới cách 4 pixel giống nhánh CLAHE của tracker ở cấu hình toàn khung. Đêm quan sát bằng mắt và độ sáng trung bình dưới 65 là hai thuộc tính riêng.

[SỐ LIỆU THỰC NGHIỆM: lighting.csv, summary.json] 104/1.030 ảnh train và 19/137 ảnh valid dưới 65. Trong mẫu 150 train có 35 ảnh nhìn như đêm, chỉ 17 ảnh dưới 65. Cả 1.440 khung video đều từ 84,32 trở lên. Đối chiếu vết xử lý của từng mô hình cho thấy 0/480 lần bật CLAHE. Không dùng sáu video để kết luận CLAHE hiệu quả hoặc vô hiệu.

## 4. Kiểm tra tương đồng và ảnh hưởng tới điểm

[SỐ LIỆU THỰC NGHIỆM: similarity.csv, local_pairs.csv, points.csv, review_pairs.csv] So 1.167 ảnh với 6 video. Dò tương quan xám chuẩn hóa toàn ảnh 160 × 90 ở khung 1, 61, 121, 181 và 238 theo cả hai hướng. NCC lớn nhất 0,653. Kiểm tra thêm SIFT trên khung 1, lật hai hướng, cạnh dài 720 px, tối đa 650 đặc trưng, tỷ số khoảng cách 0,75. Ước lượng biến đổi affine một phần với RANSAC, sai số 4 px khi có ít nhất 6 ghép. Chỉ vẽ điểm nếu có ít nhất 5 điểm phù hợp. Dùng hai cách để tìm ứng viên và xem ảnh. Chữ in, họa tiết chung hay dấu thời gian cũng có thể khớp.

| Video | Ảnh train trong review.html | Chi tiết cần lưu ý |
|---|---|---|
| videotesst2.mp4 | #937 và #296 | 47 và 40 điểm phù hợp. Cụm Cơm cháo – Phở, Hoa tươi, tán cây, vị trí nhiều biển rất giống nhau. |
| video test3.mp4 | #640 và #848 | 11 và 6 điểm. Cụm biển Sông Hồng, Sofa và Nghỉ trọ tương tự. Bằng chứng hình học yếu hơn video 2. |

[ĐÃ XÁC MINH TRONG CODE: build18.py:27–86] Bốn ảnh trên cũng xuất hiện cùng tên và mã băm trong train v13_clean. Cần xác minh nguồn ảnh đầu vào nếu muốn khẳng định độc lập. Thiếu lịch sử tạo ảnh để chứng minh sao chép. Không kết luận bốn video còn lại hoàn toàn độc lập.

[SỐ LIỆU THỰC NGHIỆM: sensitivity.csv, ../muc_26_6_17/objects.csv] Chấm lại theo bảng đối tượng đã khóa, giữ FP của video 6. Không sửa nhãn hay loại clip khỏi kết quả chính.

| Tập phân tích | Demo TP / FP / FN | Demo F1 | B_26n TP / FP / FN | B_26n F1 |
|---|---|---:|---|---:|
| Đủ 6 video | 40 / 1 / 3 | 95,24% | 35 / 0 / 8 | 89,74% |
| Tạm bỏ video 2 | 35 / 1 / 3 | 94,59% | 30 / 0 / 8 | 88,24% |
| Tạm bỏ video 3 | 34 / 1 / 1 | 97,14% | 29 / 0 / 6 | 90,62% |
| Tạm bỏ cả 2 và 3 | 29 / 1 / 1 | 96,67% | 24 / 0 / 6 | 88,89% |

Thứ tự F1 giữ nguyên trong các cách tính này. Việc thay đổi tập con đồng thời đổi độ khó và số đối tượng, do đó chênh lệch điểm không định lượng trực tiếp tác động của trùng nguồn.

## 5. Khả năng bắt biển và điểm mất cảnh báo

[ĐÃ XÁC MINH TRONG CODE: probe18.py:11–46,48–132] Dùng dự đoán valid đã khóa ở 26.6.17, ghép một-một theo điểm giảm dần, điểm ≥ 0,25 và IoU ≥ 0,50. Chạy mới 2 mô hình ONNX × 2 cỡ cố định × 6 video × 80 khung = 1.920 lượt CPU. Dùng ảnh gốc, toàn khung, không CLAHE, không bám vết. Với video, mẫu số là số hộp tham chiếu nhân 80, kể cả lúc che khuất. Tỷ lệ khớp theo khung chỉ là chỉ số chẩn đoán vì hộp tham chiếu không được gán lại ở từng khung.

[SỐ LIỆU THỰC NGHIỆM: breakdown.csv, detector.csv]

| Nhóm | Demo 640 | Demo 960 | B_26n 640 | B_26n 960 |
|---|---:|---:|---:|---:|
| Biển nhỏ valid, ảnh dưới 5 biển | 22/29 | 25/29 | 16/29 | 19/29 |
| Biển nhỏ valid, ảnh từ 5 biển | 34/60 | 51/60 | 30/60 | 45/60 |
| Biển dưới 8 px valid | 2/12 | 6/12 | 1/12 | 4/12 |
| 9 biển nhỏ video × 80 khung | 609/720 | 705/720 | 500/720 | 632/720 |
| 36 biển còn lại × 80 khung | 2.646/2.880 | 2.591/2.880 | 2.516/2.880 | 2.626/2.880 |

[SỐ LIỆU THỰC NGHIỆM: diagnostics.csv, ../muc_26_6_12/cases.csv] Trong ba FN của Demo ở chế độ thích ứng, V1_OBJ_6 thiếu mật độ quan sát theo thời gian, V3_OBJ_16 và V3_OBJ_17 thiếu thời gian đạt điều kiện. Cả ba từng có hộp phát hiện. Tại 640 cố định, V3_OBJ_16 khớp 33/80 khung, lên 80/80 ở 960. Với B_26n, 8 FN gồm 3 thiếu thời gian, 3 thiếu độ tin cậy, 1 không có hộp khớp và 1 không có mẫu được chấp nhận. V6_OBJ_14 của B giảm từ 69 xuống 36 khung khi tăng cỡ. Không thể quy mọi FN cho việc thiếu ảnh nhỏ hay kết luận luôn chạy 960 sẽ khắc phục hệ thống. Chưa đo chi phí Pi 4.

## 6. Quyết định và cách tái lập

[ĐỀ XUẤT CHƯA ĐO] Giữ D_26n làm đối chứng. Khi có ZIP thật, đánh giá theo 26.6.17 và báo cáo thêm phân tích nhạy cảm bỏ 2/3 riêng biệt. Ưu tiên kiểm chứng cảnh mới độc lập có biển xa, nhiều biển sát nhau, ngược sáng, che khuất và ánh sáng hỗn hợp. Bổ sung riêng cảnh ít biển hoặc không có biển với xe qua lại, khung dưới 65 và biển dưới 8 px để đo giới hạn. Nếu dùng AI tạo thêm cảnh, lưu ảnh nguồn, mã băm, mã cảnh và mọi biến thể trong cùng nhóm trước khi chia. Không đưa khung của sáu video vào train. Chưa cần thay ngưỡng hay tăng cường mờ hàng loạt.

Dùng môi trường cục bộ của 26.6.17 từ thư mục gốc. Kiểm tra nhanh bằng verify18.py trước. Khi tái lập, bốn lệnh đầu ghi lại các bảng trong thư mục này. Mã trực quan đã được lưu riêng, không tự suy ra từ tên tệp. Mã băm là mốc của lần đo này, có thể khác khi đổi phiên bản OpenCV hoặc thư viện số.

```powershell
$py = ".venv-demo/Scripts/python.exe"
$d = "docs/reports/muc_26_6_18"
& $py -B -X utf8 "$d/audit18.py"
& $py -B -X utf8 "$d/local18.py"
& $py -B -X utf8 "$d/probe18.py"
& $py -B -X utf8 "$d/build18.py"
& $py -B -X utf8 "$d/verify18.py"
```

Giao diện cần ảnh train/valid và khung xem cục bộ do 26.6.17 tạo. Các bảng có thể đọc độc lập. Không đưa ảnh hoặc video gốc vào báo cáo. Không thay mô hình đang chạy, không mở tập test.
