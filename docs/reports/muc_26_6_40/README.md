# 26.6.40 — Vì sao YOLO11n bỏ sót ba biển trên video mô phỏng?

**Hoàn thành phân tích ngoại tuyến trên v15_1_final. Giữ cấu hình vận hành hiện tại.** Cố định 960 px tìm lại biển đỏ cạnh ô tô nhưng tạo thêm hai cảnh báo ngoài nhãn ở mỗi tần suất. Tắt `fuse_score` chỉ giúp thêm một biển khác ở video 4 tại 8 Hz. Cả hai phương án vẫn bỏ sót biển cam ở video 3 và biển xanh ở video 6.

[SỐ LIỆU THỰC NGHIỆM: [tổng hợp](summary.csv), [các kết quả thay đổi](changes.csv), [từng nhãn](scores.csv)]

## 1. Điều kiện so sánh

- Sáu video mô phỏng có [nhãn v1.1](../../../configs/ground_truth/v1.1/labels.json) gồm 43 biển dương và 2 biển âm. Chấm riêng từng nhịp bằng bộ ghép một-một theo không gian và thời gian. Một track đã xác nhận ngoài các cặp ghép được tính là FP. Bảy video hồi quy chỉ dùng kiểm tra tình huống, không cộng vào F1.
- Cả ba cấu hình dùng cùng YOLO11n ONNX trên CPU, cùng video và ROI, **bật xác minh ROI 640 px** và tắt cắt ROI cho lượt chính. Dashboard mặc định tắt xác minh ROI. Muốn tái hiện mốc tham chiếu, bật riêng công tắc này.
- `installed` dùng 640 px và thỉnh thoảng xác nhận ở 960 px. `no_fusion` chỉ tắt kết hợp điểm tin cậy trong ByteTrack. `fixed960` giữ kết hợp điểm và chạy mọi lượt chính ở 960 px. Không thử kết hợp hai thay đổi.
- Video gốc 24 khung/giây. 2 Hz và 8 Hz tương ứng bỏ qua 11 và 2 khung giữa hai lượt. Đây là nhịp lấy mẫu trên video, không phải FPS đo được trên thiết bị. Hai lần xem cùng video không tạo thêm mẫu độc lập.

[ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:61–76, docs/reports/muc_26_6_40/capture40.py:39–85, src/evaluation/scoring.py:109–161,175–213, docs/reports/muc_26_6_40/score40.py:12–31,90–159]

## 2. Kết quả trên sáu video có nhãn

| Nhịp | Cấu hình | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2 Hz | Tham chiếu | 40 | 0 | 3 | 2 | 100% | 93,02% | **96,39%** |
| 2 Hz | Tắt fuse_score | 40 | 0 | 3 | 2 | 100% | 93,02% | **96,39%** |
| 2 Hz | Cố định 960 | 41 | 2 | 2 | 2 | 95,35% | 95,35% | 95,35% |
| 8 Hz | Tham chiếu | 39 | 0 | 4 | 2 | 100% | 90,70% | 95,12% |
| 8 Hz | Tắt fuse_score | 40 | 0 | 3 | 2 | 100% | 93,02% | **96,39%** |
| 8 Hz | Cố định 960 | 41 | 2 | 2 | 2 | 95,35% | 95,35% | 95,35% |

F1 = 2TP / (2TP + FP + FN). Không mất TP nào của mốc tham chiếu. Hai FP tại 960 px nằm ngoài 45 nhãn, nên TN vẫn bằng 2. Tại 8 Hz, F1 của 960 px tăng nhẹ so với tham chiếu nhưng vi phạm điều kiện không phát sinh FP của [giao thức](protocol.json).

[SỐ LIỆU THỰC NGHIỆM: [summary.csv](summary.csv), [changes.csv](changes.csv), [mốc 26.6.39](../muc_26_6_39/scores.csv)]

## 3. Theo dấu từng biển

![Tiến trình quan sát năm biển ở cả hai nhịp](timeline.svg)

Bảng sau chỉ xét **tham chiếu**. Mỗi bộ ba là số lượt có hộp YOLO sau lọc → số lượt có đầu ra ByteTrack → số lượt có quan sát thật tại vị trí biển. Mỗi lượt chỉ đếm một lần ở từng tầng. Hộp gần được gán cho nhãn có IoU cao nhất nếu đạt 0,30. Thời gian và điểm trung bình theo ID do bộ chấm chính thức ghép. Dấu gạch ngang nghĩa là không có ID ghép được.

| Biển | 2 Hz · 20 lượt | Giây tối đa / điểm TB | 8 Hz · 80 lượt | Giây tối đa / điểm TB |
|---|---|---|---|---|
| V2_OBJ_9 | 14 → 8 → 8 | 3,00 / 0,227 | 57 → 7 → 7 | 0,62 / 0,401 |
| V3_OBJ_17 | 1 → 0 → 0 | — | 4 → 0 → 0 | — |
| V6_OBJ_14 | 20 → 14 → 14 | 4,50 / 0,183 | 78 → 54 → 54 | 5,50 / 0,203 |
| V4_OBJ_4 | 17 → 10 → 10 | 4,00 / 0,214 | 72 → 43 → 43 | 3,50 / 0,254 |
| V1_OBJ_6 | 20 → 14 → 14 | 6,50 / 0,366 | 80 → 60 → 60 | 7,37 / 0,365 |

[SỐ LIỆU THỰC NGHIỆM: [diagnostics.csv](diagnostics.csv), [frames.csv](frames.csv), [timeline.svg](timeline.svg)]

**Cách đọc.** Thời gian chỉ tăng giữa hai lần quan sát thật liên tiếp, hiển thị làm tròn hai chữ số. Phải đủ 3 giây và ít nhất 75% lượt quan sát trong cửa sổ xét. Nếu điểm trung bình chuỗi đang xét dưới 0,40, nhánh phụ cần hai lần ghép hợp lệ trong 2,5 giây, cách nhau ít nhất 1 giây, tối đa ba lần thử. Hộp phụ phải đúng lớp, đúng vùng, đạt điểm 0,40 và IoU với track ≥ 0,50. Điểm TB cả track trong bảng có thể khác `candidate_mean` tại lúc bỏ phiếu. IoU 0,30 chỉ dùng chẩn đoán vị trí.

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_13_5/run_ab.py:37–62, docs/reports/muc_13_5/measure.py:18,42–45, src/tracking/verifier.py:168–188,250–268,438–475,523, src/tracking/tracker.py:143–190, docs/reports/muc_26_6_40/score40.py:34–87]

### V2_OBJ_9 · Biển đỏ cạnh ô tô trắng, 43 × 66 px

- **2 Hz.** ID 6 đủ 3 giây ở khung 181 nhưng trung bình chuỗi chỉ 0,227. Lượt phụ không có hộp giao với track. Sau đó chỉ còn dự đoán vị trí đến hết clip.
- **8 Hz.** ID 11 quan sát liên tục từ khung 79 đến 94, tương ứng 0,625 giây. Tại khung 97, hộp có điểm 0,2013 nhưng chi phí ghép nhỏ nhất là 0,8487, vượt ngưỡng 0,80. Hệ thống giữ vị trí dự đoán, không cộng thời gian. Lần thấy lại ở khung 190 chưa đủ tạo chuỗi mới. Điểm TB 0,401 không thay thế điều kiện thời gian.
- Tắt kết hợp điểm giúp tích lũy 4 giây ở cả hai nhịp nhưng điểm TB chỉ 0,225 và không có phiếu khớp. Cố định 960 px tạo cảnh báo ngay khung 73 ở cả hai nhịp, điểm TB lần lượt 0,514 và 0,531.

[SỐ LIỆU THỰC NGHIỆM: [frames.csv](frames.csv), [diagnostics.csv](diagnostics.csv), [video 2](../../../data/videos/videotesst2.mp4)]

### V3_OBJ_17 · Biển cam sau biển Nghỉ trọ, 61 × 51 px

- Bộ nhãn ghi chú chỉ thấy phần trên. Ở 2 Hz chỉ có một lượt đạt IoU chẩn đoán với điểm 0,0839, dưới ngưỡng khởi tạo 0,20. Ở 8 Hz có bốn lượt, chỉ khung 190 đạt 0,2666 và xuất hiện vết tạm. Cả hai nhịp đều không có ID đầu ra tại vị trí này.
- Cố định 960 px cho ID 7 với 17/20 và 69/80 lượt quan sát. Điểm TB 0,333 và 0,326. Cả ba lần thử phụ ở mỗi nhịp đều không khớp. Tại khung 217 ở 2 Hz, hộp phụ giao tốt với track (IoU 0,920) nhưng điểm chỉ 0,091. Đây là ví dụ cụ thể của việc đã có ID mà vẫn thiếu bằng chứng xác nhận.

[SỐ LIỆU THỰC NGHIỆM: [frames.csv](frames.csv), [diagnostics.csv](diagnostics.csv), [video 3](../../../data/videos/video%20test3.mp4)]

### V6_OBJ_14 · Biển xanh xa bên trái, 23 × 31 px

- ID 11 qua kiểm tra không gian ở cả 14 và 54 lần quan sát, không bị đánh dấu di chuyển. Điểm TB thấp. Lượt phụ ở các khung 193, 217 tại 2 Hz và 79, 103, 127 tại 8 Hz đều không có hộp giao với ID 11.
- Vùng xác minh rộng 1.198 px trên ảnh rộng 1.280 px. Ở cùng kích thước đầu vào 640, bề rộng biển quy đổi chỉ tăng từ khoảng 11,5 lên 12,3 px. Mức tăng này không bảo đảm đủ chi tiết. Tắt kết hợp điểm kéo dài quan sát nhưng không có phiếu khớp.
- Cố định 960 px còn 15/20 và 56/80 lượt có hộp gần, không có đầu ra ByteTrack ở vị trí đó. Tại 8 Hz, khung 40 có chi phí ghép vết tạm nhỏ nhất 0,7691, vượt 0,70. Cảnh báo ID 8 ở video 6 là vị trí khác.

[SỐ LIỆU THỰC NGHIỆM: [diagnostics.csv](diagnostics.csv), [frames.csv](frames.csv), [video 6](../../../data/videos/videotest6.mp4), [phiếu và vùng cắt](votes.csv)]

### Kiểm tra đối chứng

**V4_OBJ_4** là FN thứ tư riêng ở 8 Hz. Tại 2 Hz có hai phiếu ở khung 73 và 97. Tại 8 Hz chỉ nhận một phiếu ở khung 124. Các khung 136, 139, 142 thiếu mật độ quan sát, sau đó mất quan sát thật đến khung 190. Chuỗi sau chỉ đạt 0,87 giây. Tắt `fuse_score` đưa số lượt quan sát thật từ 43 lên 69 và có đủ hai phiếu ở khung 73, 97. **V1_OBJ_6** vẫn xác nhận bằng hai phiếu ở cả hai nhịp tham chiếu.

[SỐ LIỆU THỰC NGHIỆM: [frames.csv](frames.csv), [diagnostics.csv](diagnostics.csv)]

**Vì sao thay đổi ghép vết có tác dụng khác nhau?** Ở vòng đầu, chi phí ghép bằng 1 − IoU × điểm phát hiện khi bật `fuse_score`. Khi tắt, chi phí bằng 1 − IoU, nên mức 0,80 cho phép xét cả cặp IoU xấp xỉ 0,20. Vòng ghép hộp điểm thấp chỉ xét vết đang hoạt động. Vết tạm dùng ngưỡng chi phí riêng 0,70. `pool_min` và `new_min` là cực tiểu theo cột trong ma trận ghép, không cho biết cặp nào thật sự được chọn. Giá trị trống nghĩa là không có chi phí tương ứng được ghi.

[ĐÃ XÁC MINH TRONG CODE: configs/bytetrack_custom.yaml:6–12, src/tracking/session_bytetrack.py:10–24, docs/reports/muc_26_6_40/capture40.py:71–86, ultralytics 8.4.152 trackers/byte_tracker.py:375–376,417–460,509–512, trackers/utils/matching.py:161–168]

## 4. Hai cảnh báo cần đối chiếu khi cố định 960 px

| Video | ID | 2 Hz · khung và hộp xyxy | 8 Hz · khung và hộp xyxy | Cách xác nhận |
|---|---:|---|---|---|
| [Video 5](../../../data/videos/videotest5.mp4) | 6 | 145 · [767,145,784,174] | 130 · [767,146,784,174] | Hai phiếu ROI ở 121, 145 hoặc 106, 130 |
| [Video 6](../../../data/videos/videotest6.mp4) | 8 | 73 · [527,326,540,349] | 73 · [526,326,540,349] | Trực tiếp, không gọi xác minh ROI |

Các khung đánh số từ 1. Vị trí thứ nhất ở xa, phía trên biển vàng V5_OBJ_5 trong ảnh. Vị trí thứ hai ở bảng đỏ nhỏ bên trái đường, lệch xuống dưới và sang trái so với V6_OBJ_14. Cả hai đều không có cặp ghép trong bộ nhãn. Khung hình không đủ rõ để xác nhận chân biển có đặt trên hè. Giữ FP theo quy ước và giữ nguyên nhãn. Không kết luận đây là hai vật thể nền chắc chắn bị nhận dạng nhầm.

[SỐ LIỆU THỰC NGHIỆM: [events.csv](events.csv), [scores.csv](scores.csv), [lịch sử phiếu](votes.csv)]

## 5. Bảy video hồi quy và chi phí xử lý

- Tham chiếu và tắt kết hợp điểm đạt 15/16 mốc cần cảnh báo, còn thiếu biển đỏ xa `01.7`. Cố định 960 đạt 16/16. Không có sự kiện thừa hoặc trùng trong nhóm hồi quy. Không có cảnh báo trùng trong nhóm có nhãn.
- Tại S03, tham chiếu còn một hộp gần xe tải ở 2 Hz và hai hộp ở 8 Hz theo vùng kiểm tra riêng của clip. Không hộp nào thành cảnh báo xe. Cả sáu lượt đều tìm lại ID 1 của biển 03.1 và chỉ báo một lần. Tại 8 Hz, tắt kết hợp điểm dời cảnh báo từ 8,5 sang 9,0 giây. Không suy rộng điều này cho tất cả phương tiện.
- Bảng dưới cộng thời gian **13 video** trong từng lượt có ghi chẩn đoán. Giây CPU là tổng thời gian xử lý của tiến trình trên các luồng. Giây trôi qua là thời gian đo thực tế của các lượt xử lý. Số lượt phụ tính theo khung hình, nhiều biển có thể dùng chung một lượt.

| Nhịp | Cấu hình | Lượt chính 640 / 960 | Lượt phụ | Giây CPU | Giây trôi qua |
|---|---|---:|---:|---:|---:|
| 2 Hz | Tham chiếu | 253 / 3 | 9 | 128,30 | 18,65 |
| 2 Hz | Tắt fuse_score | 253 / 3 | 9 | 140,98 | 21,26 |
| 2 Hz | Cố định 960 | 0 / 256 | 9 | 216,66 | 33,01 |
| 8 Hz | Tham chiếu | 991 / 33 | 9 | 350,52 | 52,02 |
| 8 Hz | Tắt fuse_score | 987 / 37 | 12 | 365,44 | 55,64 |
| 8 Hz | Cố định 960 | 0 / 1.024 | 9 | 634,23 | 96,26 |

Cố định 960 tốn thêm 68,9% và 80,9% giây CPU so với tham chiếu ở 2 Hz và 8 Hz trong lần đo này. Chỉ có một lần đo mỗi tổ hợp, gồm cả chi phí ghi chẩn đoán. Không quy mọi khác biệt thời gian cho thay đổi thuật toán.

[SỐ LIỆU THỰC NGHIỆM: [summary.csv](summary.csv), [timing.csv](timing.csv), [truck.csv](truck.csv), [events.csv](events.csv), [biến động ID theo vị trí](continuity.csv)]

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:217,368, docs/reports/muc_26_6_26/score26.py:38–122, docs/reports/muc_26_6_40/score40.py:107–159]

## 6. Quyết định

- Giữ YOLO11n, kích thước thích ứng, ngưỡng và trạng thái mặc định của xác minh ROI. Không áp dụng 960 cố định. Tắt `fuse_score` không cải thiện ba mục tiêu chính và làm rộng điều kiện ghép cho cả các biển cạnh nhau.
- Nếu thử tiếp, ưu tiên **xác minh vùng nhỏ quanh từng ứng viên yếu đã có ID và đủ thời gian**. Thử trước trên V2 ở 2 Hz và V6, giữ nguyên ngân sách lượt phụ, điều kiện hai phiếu và kiểm tra biển lân cận. Không kỳ vọng bước này tự cứu V3 khi chưa có ID hay V2 ở 8 Hz khi thiếu thời gian. Chưa triển khai thay đổi đó.
- [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Đây là dữ liệu mô phỏng đã dùng khi phát triển, chỉ có 2 nhãn âm. Chưa có cơ sở để ước lượng báo sai theo camera/ngày, hiệu năng CCTV thật hoặc nhiệt độ, RAM, FPS trên Raspberry Pi 4. Chưa đủ bằng chứng để quyết định huấn luyện lại chỉ từ ba biển này.

## 7. Tái kiểm tra từ thư mục gốc

Dữ liệu gốc cục bộ ở `artifacts/runs/sweep_26_6_40/<mode>/<hz>/<scene>.json`, không được Git lưu. Danh mục SHA-256 gồm [tham chiếu](installed.json), [tắt kết hợp điểm](no_fusion.json) và [cố định 960](fixed960.json). Cần đủ tệp gốc để đối chiếu. Kiểm tra bằng Python chuẩn, không sửa bảng và không chạy AI.

```powershell
python docs/reports/muc_26_6_40/verify40.py
```

Để chấm lại, dùng môi trường đã ghi trong danh mục (Python 3.12.16, Ultralytics 8.4.152, ONNX Runtime 1.30.0). Lệnh đầu dưới đây kiểm tra môi trường, đầu vào, mã băm và chuyển khóa ID trong JSON về số nguyên trước khi ghép nhãn. Lệnh ghi lại các CSV và SVG.

```powershell
python docs/reports/muc_26_6_40/score40.py
python docs/reports/muc_26_6_40/verify40.py
```

Nếu thiếu tệp gốc, [capture40.py](capture40.py) nhận các đối số `installed no_fusion fixed960` để chạy lại suy luận. Chỉ làm trên bản sao vì chương trình ghi lại cả danh mục mã băm, số đo thời gian sẽ thay đổi. Không dùng cách này thay cho đối chiếu tệp đã đo.

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_26_6_40/capture40.py:39–58,123–146, score40.py:12–31,90–106,239–257, verify40.py:22–112]