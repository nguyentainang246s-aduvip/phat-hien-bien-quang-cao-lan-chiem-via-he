# Mục 08 · Kiểm toán phép chấm cảnh báo theo đối tượng

**DATN20224083 · 13/12/2026 · Phạm vi 3 clip mô phỏng AI có nhãn**

**Kết luận.** Giữ F1 **89,66%** trên bộ nhãn hiện có. Có một nhãn dương cần xem lại vị trí và thời gian. Trong hai nhãn âm không phát sinh cảnh báo ghép được, chỉ một nhãn có track nhận diện. Cả hai cảnh báo ngoài cặp ghép vẫn tính FP. Không sửa nhãn, ngưỡng, ROI hoặc mô hình.

[SỐ LIỆU THỰC NGHIỆM: [kiểm chứng 08](kiem_chung.json), [báo cáo lần chạy](../BAO_CAO_DANH_GIA_VIDEO_MO_PHONG.md), [CSV từng dòng](../../../artifacts/evaluation/ground_truth_events_simulated.csv)]

## 1. Vì sao có 16 nhãn, 21 track và 18 dòng?

| Tệp | Nhãn | Track | Dòng | TP | FP | FN | TN |
|---|---:|---:|---:|---:|---:|---:|---:|
| `video test.mp4` | 5 | 6 | 5 | 4 | 0 | 0 | 1 |
| `videotesst2.mp4` | 5 | 5 | 6 | 4 | 1 | 1 | 0 |
| `video test3.mp4` | 6 | 10 | 7 | 5 | 1 | 0 | 1 |
| **Tổng ROI B** | **16** | **21** | **18** | **13** | **2** | **1** | **2** |

- Có 14 cặp nhãn–track. Hai nhãn còn lại không có track ghép được. Mỗi nhãn vẫn tạo một dòng.
- Trong 7 track chưa ghép, có 2 track đạt CONFIRMED. Mỗi track này thêm một dòng FP. Năm track còn lại không tạo cảnh báo, không được cộng thêm vào TN.
- Precision = 13/15 = **86,67%**. Recall = 13/14 = **92,86%**. F1 = 26/29 = **89,66%**. Hai TN không tham gia các mẫu số trên. Khoảng Wilson 95% tham khảo lần lượt là 62,12%–96,26% cho Precision và 68,53%–98,73% cho Recall.
- ROI A có 12 TP, 2 FP, 2 FN, 2 TN và F1 **85,71%**. Khi chuyển sang B, `V1_OBJ_1` chuyển từ FN sang TP. Không xem hai ROI trên cùng clip là hai tập kiểm tra độc lập.

[SỐ LIỆU THỰC NGHIỆM: [kết quả A/B](../../../artifacts/evaluation/system_eval_results.json), [đối chiếu từng clip](kiem_chung.json) mục `per_clip_single`]

## 2. Các trường hợp Hội đồng có thể hỏi

### `V2_OBJ_8` vẫn là FN

Khoảng nhãn 7,29–9,92 giây dài 2,63 giây, ngắn hơn ngưỡng xác nhận 3 giây. Tọa độ `[571, 300, 626, 424]` nằm hoàn toàn trong hộp `[569, 297, 663, 458]` của `V2_OBJ_2`. Ở lần chạy đối chứng, IoU trung vị của track 3 với `V2_OBJ_8` là 0,5452. Track này đã ghép với `V2_OBJ_2` với IoU trung vị 0,732 và xuất hiện từ khung 1 tới khung 238. Không dùng cùng track để nhận hai TP.

Xem trực tiếp khung 1, 175, 211 và 238 của `videotesst2.mp4` cho thấy vùng hộp có biển màu vàng từ đầu clip, về cuối có người đi ngang. Chưa xác định được một biển riêng chỉ xuất hiện ở đoạn cuối. Hộp gần giữa ảnh cũng chưa khớp với mô tả “góc phải”. Nhãn cần được xem lại về cả vị trí, thời điểm và khả năng trùng đối tượng. Không khẳng định nguyên nhân duy nhất là cắt cụt cuối clip. Giữ FN và gắn cờ `short_positive_window`.

[ĐÃ XÁC MINH TRONG CODE: configs/video_ground_truth.json:109, configs/video_ground_truth.json:139, src/evaluation/scoring.py:138]

[SỐ LIỆU THỰC NGHIỆM: [kiểm chứng 08](kiem_chung.json) mục `diagnostics_before` và `comparison`]

### `V3_OBJ_14` là TN theo tiêu chí không có cảnh báo

Nhãn gốc là NORMAL ở vùng biển bên phải. Xem khung 120 và 220 cho thấy vùng biển vẫn hiện diện. Trong lượt đối chứng, IoU lớn nhất giữa hộp nhãn và các hộp track đã lưu của clip 3 là 0. Không ghép được track, nên trạng thái thực tế là UNKNOWN. Theo tiêu chí cảnh báo, không có cảnh báo ghép với nhãn âm được tính TN. Không thể diễn giải là mô hình đã nhận ra biển hợp lệ. ID 8 trong nhãn chỉ dùng tham khảo. TN còn lại là `V1_OBJ_5`, ghép được track 5 với trạng thái NORMAL.

[ĐÃ XÁC MINH TRONG CODE: configs/video_ground_truth.json:200, src/evaluation/scoring.py:131, src/evaluation/scoring.py:233]

[SỐ LIỆU THỰC NGHIỆM: [kiểm chứng 08](kiem_chung.json), [bảng chấm](../../../artifacts/evaluation/ground_truth_events_simulated.csv)]

### Hai FP là cảnh báo chưa ghép

Track 4 của clip 2 và track 5 của clip 3 đều đạt CONFIRMED, nhưng không có nhãn ghép một-một. Giữ cả hai FP. Để phân biệt lỗi mô hình với thiếu nhãn, cần một lần duyệt nhãn độc lập. Nếu sửa nhãn sau này, tạo phiên bản mới và chấm lại cả A và B.

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:166, src/evaluation/scoring.py:218]

## 3. Các lỗi đã tái hiện và cách sửa

| Phát hiện | Sau khi sửa | Bằng chứng |
|---|---|---|
| Chỉ truyền kết quả clip 1 nhưng hàm chung chấm 16 nhãn | Giới hạn vào clip đã xử lý, phân biệt không có track với thiếu kết quả. Clip 1 có 5 nhãn. | [ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:182] |
| Cùng hộp nhưng track kết thúc trước khi nhãn bắt đầu vẫn có thể được ghép | Loại cặp không giao thời gian trước phân công. Track một mẫu phải nằm trong khoảng nhãn. | [ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:88] |
| Cặp yếu có thể tham gia phân công rồi mới bị loại | Áp ngưỡng không gian và điểm ghép trước thuật toán Hungarian. Dùng SciPy đã khai báo, không tự đổi sang ghép tham lam. | [ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:96] |
| Điểm ghép có thể lớn hơn 1 | Ghi rõ thang 0–1,3. Trường mới là `match_score`. Giữ `match_confidence` để đọc tương thích. | [ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:96] |
| Nhầm dòng chấm với số track, đưa FP chưa ghép vào tổng nhãn | Giao thức `object_alert_v2` dùng `total_tracks` cho số track, `evaluation_row_count` cho số dòng, `total_ground_truth_objects` cho số nhãn. Khi đọc JSON cũ, `total_tracks` từng chỉ số dòng. | [ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:218] |
| Gọi UNKNOWN là NORMAL, FN là SUSPECTED và hiển thị ID kỳ vọng | Cả chế độ nhóm và từng clip hiện trạng thái thật cùng `matched_track_id`. Không có track thì để trống các số đo. | [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4618, scripts/generate_ground_truth_csv.py:22] |
| Tỷ lệ thiếu mẫu số được báo bằng 0 | Dùng `null` trong JSON, N/A trong báo cáo. | [ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:13, src/evaluation/scoring.py:237] |

## 4. Kiểm chứng và giới hạn

[SỐ LIỆU THỰC NGHIỆM: [nhật ký](nhat_ky.txt), [đối chiếu mục 07](../muc_07_2bdafb0/kiem_chung.json), [biên bản máy đọc](kiem_chung.json)]

- **197 kiểm thử đạt**, gồm 22 ca mới. Chạy trên bản sao tách biệt. Chạy riêng từng clip cho cùng kết quả ghép và phân loại như lúc chấm chung.
- Toàn bộ 18 dòng ở ROI B khớp 9 trường đối chiếu mục 07. Giữ 15 thời điểm xác nhận lần đầu ở khung 73. Ba lượt lặp cùng đầu vào cho trạng thái nhất quán trên **16/16 nhãn**, kể cả UNKNOWN. Mỗi lượt có hai cảnh báo ngoài cặp ghép.
- Đã kiểm tra cú pháp và hàm hiển thị Dashboard bằng Node.js với DOM mô phỏng, gồm kết quả cũ, kết quả mới, clip có nhãn, clip không nhãn và mẫu số bằng 0. Chưa kiểm tra trực quan trên trình duyệt.
- Tệp nhãn có SHA-256 `0fe2bc9d4c3f49f96210faac97c1f83e2622dbdef8b5ff77065907e5347bd380`. [Bản lưu trước mục 08](truoc_muc_08.zip) gồm JSON, CSV, báo cáo và nhật ký cũ. Mã băm từng tệp nằm trong `archived_sha256`.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Phép chấm dùng trạng thái cao nhất từng track trong clip, không đo số hồ sơ sau cooldown. Giao thời gian dùng khoảng từ quan sát đầu tới cuối, chưa mô tả hết khoảng mất dấu bên trong. Chỉ có ba clip mô phỏng, các đối tượng cùng clip có thể phụ thuộc nhau. Không suy rộng thành báo sai theo ngày, năng lực trên CCTV thực địa hoặc tốc độ Pi 4.

## 5. Cách trả lời ngắn khi bảo vệ

> Em chấm khả năng phát cảnh báo theo đối tượng trên ba clip mô phỏng. Có 16 nhãn và hai cảnh báo chưa ghép nên bảng có 18 dòng. Em giữ một FN dù khoảng nhãn ngắn và có nghi vấn trùng vị trí. Trong hai TN, một trường hợp không có track, nên chỉ kết luận hệ thống không cảnh báo trên nhãn đó. F1 là 89,66% theo bộ nhãn hiện tại. Muốn đánh giá khả năng tổng quát cần duyệt lại nhãn và thử trên dữ liệu độc lập.
