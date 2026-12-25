# 26.6.12 · Vì sao hệ thống bỏ sót biển?

[Mở ảnh và dòng thời gian](doi_chieu.html) · [Bảng đối chiếu](cases.csv) · [Từng lần suy luận](frames.csv) · [Ghép vết](association.csv) · [Ảnh valid](paired_valid.csv)

**Giữ Demo toàn khung trên laptop.** Chưa thay mô hình, hạ ngưỡng, sửa nhãn hay thay ROI. Trên 6 video AI với nhãn v1.1, Demo đạt 40 TP, 1 FP, 3 FN (F1 95,24%). B_26n đạt 35 TP, 0 FP, 8 FN (89,74%). Bản mới mất thêm 5 biển mà Demo đã cảnh báo đúng lúc 3 giây, đồng thời hết 1 cảnh báo dư. Hai mẫu âm có nhãn đều được chấm TN ở cả hai bản.

[SỐ LIỆU THỰC NGHIỆM: ../muc_26_6_11/objects.csv, cases.csv, states.zip] Chạy lại hai mô hình ONNX trên CPU, mỗi mô hình chạy toàn khung và cắt ROI trên cả 6 clip. Tất cả 1.920 lần suy luận trong 24 lượt khớp dấu vết cũ, gồm kích thước, thời điểm, hộp, trạng thái và cờ báo. Nguồn 24 FPS, lấy 1 trong 3 khung, 80 lượt mỗi clip. 640 px và 960 px được chọn thích ứng. Các bảng dưới dùng toàn khung có kiểm tra ROI.

## 1. Ba biển bản Demo bỏ sót

[SỐ LIỆU THỰC NGHIỆM: cases.csv, frames.csv, association.csv] Mỗi cột đếm số lượt trong 80 lượt. Cột cuối là điều kiện chưa đạt tại chính các lượt xét. Tất cả mẫu thật của ba ID qua kiểm tra không gian và không bị đánh dấu di chuyển.

| Biển và ID | Detector | ByteTrack | Mẫu hợp lệ | Tích lũy cao nhất | Điều kiện còn thiếu |
|---|---:|---:|---:|---:|---|
| V1_OBJ_6 · biển xanh phía sau · ID 13 | 54 | 34 | 34 | 3,625 s | Khi đủ 3 s, tốt nhất 11/25, cần 19/25 |
| V3_OBJ_16 · biển nhỏ sát biển trắng · ID 13 | 77 | 39 | 39 | 2,625 s | Thiếu 0,375 s tích lũy |
| V3_OBJ_17 · biển cam sau bảng Nghỉ trọ · ID 9 | 57 | 26 | 25 | 0,875 s | Thiếu 2,125 s tích lũy |

[ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:164–182,407–440] Một cặp mẫu thật liền nhau được cộng tối đa 0,125 s. Khoảng đứt và lượt đầu khi xuất hiện lại không được cộng. Thời gian có thể tích lũy qua nhiều đoạn. Sau 3 s còn cần ít nhất 75% trong cửa sổ 25 lượt, rồi kiểm tra độ tĩnh và trung bình điểm trên chuỗi mẫu. Ví dụ V1_OBJ_6 ở giây 8,375 đã tích lũy 3 s nhưng chỉ có 7 mẫu gần nhất trong 25 lượt. **Hạ riêng ngưỡng điểm 0,40 không khôi phục được ba biển này** trên các chuỗi đã ghi.

[ĐÃ XÁC MINH TRONG CODE: configs/bytetrack_custom.yaml:6–11, src/tracking/tracker.py:233–272, association.py:12–55] Phát lại chính các hộp sau detector qua ByteTrack cài trên máy, đối chiếu cả tọa độ, ID, lớp và điểm với đầu ra cũ sau giới hạn biên ảnh. Điểm dưới 0,20 chỉ được dùng ở vòng ghép thấp với vết đang hoạt động đủ điều kiện. Hộp mới cần đạt 0,22 để vào hệ thống, vết có sẵn có thể giữ đến 0,08. Hộp dự đoán khi mất dấu không được tính là mẫu thật.

[SỐ LIỆU THỰC NGHIỆM: association.csv, frames.csv] Với V1_OBJ_6, 20 lượt có hộp nhưng không có đầu ra ByteTrack tại vị trí này gồm 17 lượt điểm thấp thiếu vết khớp và 3 lượt tạo vết mới. Với V3_OBJ_16, phân bố tương ứng là 22 và 16. Với V3_OBJ_17, cả 31 lượt mất ở bước này đều thuộc nhóm điểm thấp. Lượt đầu khung 1 có điểm 0,20765, được ByteTrack trả về nhưng dưới 0,22 khi khởi tạo. Vì vậy chỉ còn 25 mẫu. Tạo vết mới tại một lượt không đồng nghĩa có thêm một ID xuất hiện trên giao diện.

## 2. Cảnh báo dư ở video 6

[SỐ LIỆU THỰC NGHIỆM: frames.csv, doi_chieu.html, configs/ground_truth/v1.1/labels.json] ID 11 phát cảnh báo tại khung 73, giây 3,000. Hộp (802,317)–(823,353) có IoU lớn nhất bằng 0 với cả 11 hộp tham chiếu trong video 6, tính lại trực tiếp. Có 76 mẫu thật trong 80 lượt, đủ 25/25 khi báo, điểm trung bình lúc báo 0,541748, phần giao ROI 74,8%. Đây là một vật thể ổn định, không có biểu hiện cảnh báo thoáng qua do xe chạy ngang.

[ĐÃ XÁC MINH TRONG CODE: src/violation/checker.py:67–84] Điều kiện chân và phần giao được tính trên ảnh 2D. [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Quan sát ở khung 1, 73 và 205 thấy một mảng dọc màu nâu nhạt ngay trên bảng trắng, cạnh cột và dây điện. Chưa thấy chân đế độc lập trên hè. Hình chiếu có thể nằm trong ROI dù vật ở trên cao. Chưa đủ chứng cứ kết luận loại vật thể hoặc sai nhãn. **Giữ FP theo v1.1**, không xóa vùng đó để cải thiện điểm. Ghi chú gốc của cả ba biển FN cũng nêu khó khăn khi quan sát chân hoặc có che khuất. Khi trình bày nên phân biệt nhãn tham chiếu và kết luận nghiệp vụ.

## 3. Năm biển B_26n mất thêm

[SỐ LIỆU THỰC NGHIỆM: cases.csv, association.csv] B_26n cũng bỏ sót V1_OBJ_6 (0/80 hộp khớp), V3_OBJ_16 (2,250 s), V3_OBJ_17 (2,125 s). Với năm biển còn lại, số liệu sau giải thích từng lỗi.

| Biển | Cạnh ngắn quy về 640 | Detector → ByteTrack → mẫu thật | Nguyên nhân trực tiếp |
|---|---:|---:|---|
| V4_OBJ_4 | 10,5 px | 59 → 47 → 47 | 9 lượt đủ thời gian và mật độ, trung bình tốt nhất 0,333 |
| V4_OBJ_5 | 10 px | 80 → 65 → 65 | 24 lượt đủ, trung bình tốt nhất 0,289 |
| V6_OBJ_5 | 13,5 px | 75 → 9 → 9 | 49 lượt điểm thấp thiếu vết khớp, 17 lượt tạo vết mới chưa có đầu ra, chỉ tích lũy 0,875 s |
| V6_OBJ_11 | 19 px | 2 → 0 → 0 | Điểm cao nhất 0,14631, dưới mức mở vết 0,20 |
| V6_OBJ_14 | 11,5 px | 80 → 78 → 78 | 54 lượt đủ, trung bình tốt nhất 0,349 |

[SỐ LIỆU THỰC NGHIỆM: ../muc_26_6_11/objects.csv, cases.csv] Cắt ROI giúp Demo tìm lại V3_OBJ_17 nhưng mất V4_OBJ_4. Cảnh báo dư chuyển sang video 5. B_26n tìm lại V3_OBJ_17, V4_OBJ_5, V6_OBJ_5, V6_OBJ_14 nhưng mất V5_OBJ_4 và phát sinh một FP ở video 5. Kết quả tương ứng 40/1/3 và 38/1/5 theo TP/FP/FN. Cắt ảnh làm thay đổi tỷ lệ và ngữ cảnh đầu vào. Việc tìm lại biển khi cắt chưa chứng minh đa giác gốc sai.

## 4. Đối chiếu độc lập với bước bám vết

[SỐ LIỆU THỰC NGHIỆM: paired_valid.csv, valid_objects.csv, ../muc_26_6_11/images.csv] Ghép dự đoán lưu sẵn với cùng 395 hộp của 137 ảnh valid v14_final theo thứ tự điểm giảm dần, một đối một, điểm ≥ 0,25 và IoU ≥ 0,50. Nhóm nhỏ cố định theo nhãn có cạnh ngắn quy về đầu vào 640 dưới 16 px. Cùng một hộp được kiểm tra ở cả hai kích thước.

| Đầu vào | Nhóm | Cả hai đúng | Chỉ Demo đúng | Chỉ B_26n đúng | Cùng sót |
|---|---|---:|---:|---:|---:|
| 640 | 89 nhỏ | 41 | 15 | 5 | 28 |
| 640 | 306 còn lại | 248 | 16 | 16 | 26 |
| 960 | 89 nhỏ | 61 | 15 | 3 | 10 |
| 960 | 306 còn lại | 253 | 10 | 17 | 26 |

Ở 640, Demo đúng nhiều hơn 10 hộp nhỏ, hai bên hòa về tổng số hộp còn lại. Ở 960, Demo hơn 12 hộp nhỏ, B_26n hơn 7 hộp khác. B_26n còn có nhiều FP ảnh hơn (61 so với 41 ở 640, 66 so với 48 ở 960). FP ảnh và FP cảnh báo có đơn vị khác nhau. Mức giảm ở nhóm nhỏ xuất hiện ngay khi chấm detector, trước ByteTrack và bộ xác minh.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Không thể quy mức giảm cho riêng số ảnh train, quá trình lọc nhãn hay một tham số huấn luyện. Hai tập huấn luyện khác nhau, có 34 ảnh valid có khả năng liên quan nguồn train cũ theo [phân tích độ nhạy](../muc_26_6_11/sensitivity.json). Hai bản đều dùng YOLO26n. Đây là so sánh hai bộ trọng số, chưa đủ để kết luận về họ mô hình. Các clip do AI tạo, hộp GT cố định, 80 lượt cùng clip có tương quan. Không ngoại suy thành tỷ lệ báo giả ngoài phố hoặc FPS trên Pi 4.

## 5. Cách đọc và tái lập

[ĐÃ XÁC MINH TRONG CODE: probe.py:13–57, audit.py:83–182, association.py:12–55] Các chỉ số detector đếm đầu ra sau hậu xử lý trước ByteTrack, không có dữ liệu dưới sàn suy luận. Mỗi lượt chỉ tính một lần nếu có hộp tại vị trí tham chiếu với IoU ≥ 0,30. Đây là phép dò vị trí để chẩn đoán, không chấm lại TP/FP. Với toàn bộ 11 trường hợp FN toàn khung, số lượt detector giữ nguyên khi thay ngưỡng dò thành 0,20 hoặc 0,50. Có thể có nhiều hộp cùng vị trí. Hai cột sau ByteTrack truy ID chuẩn mà mục 26.6.11 đã ghép. Với FP dùng hộp tại lúc báo làm mốc. Cột trống nghĩa là không có dữ liệu ở bước đó.

- [cases.csv](cases.csv) gồm 9 vị trí từng bị sót × 4 tổ hợp và 3 FP. [frames.csv](frames.csv) gồm 3.120 dòng đối chiếu có dùng chung khung. Cột ready ghi đạt thời gian và mật độ, peak_ready_mean lấy giá trị trung bình cao nhất tại các lượt đó. Mốc thời gian tính từ 0, số khung tính từ 1.
- [association.csv](association.csv) gồm 11 trường hợp FN toàn khung × 80 lượt. empty là không có hộp tại vị trí, low_no_match là hộp thấp thiếu vết hợp lệ với IoU ít nhất 0,50 ở vòng hai, new_no_output là có khởi tạo vết nhưng chưa có đầu ra tại vị trí, output là có đầu ra.
- [states.zip](states.zip) lưu trạng thái sau mỗi lượt trong 24 lần chạy. [verify.py](verify.py) kiểm tra dữ liệu, kết luận chính và trang HTML. Cần giữ dữ liệu cục bộ của mục 26.6.11 và môi trường tương ứng để chạy lại toàn bộ.

Từ thư mục gốc, chạy lệnh cuối để kiểm tra gói hiện có. Muốn đo lại hãy chạy đủ các lệnh trong bản sao dự án. Không dùng tập test, CSDL vận hành hoặc sửa cấu hình.

```powershell
$env:PYTHONPATH = (Resolve-Path 'artifacts/runs/verify_26_4_local').Path
$py = '.venv-demo/Scripts/python.exe'
$d = 'docs/reports/muc_26_6_12'
& $py -B -X utf8 "$d/probe.py"
& $py -B -X utf8 "$d/audit.py" --pack
& $py -B -X utf8 "$d/association.py"
& $py -B -X utf8 "$d/review.py"
& $py -B -X utf8 "$d/verify.py"
```

**Đề xuất 26.6.13 nếu được duyệt** — thử riêng việc phát hiện lại trong vùng nhỏ quanh vết tĩnh vừa mất trên Demo. Chỉ tính khi có hộp đo mới khớp. Giữ 3 s, mật độ, ngưỡng điểm và nhãn. Đối chiếu lại vị trí sót, mọi FP, trùng ID, 7 cảnh thử thách và độ trễ CPU trước khi cân nhắc tích hợp. Nếu không cải thiện hoặc tăng báo dư thì giữ nguyên bản hiện tại.
