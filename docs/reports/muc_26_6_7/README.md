# 26.6.7 · Loại phiên ONNX chỉ dùng để đọc tên lớp

**Từ 2 phiên xuống 1 phiên ONNX cho mỗi tracker trong đường xử lý đã đo.** Trước khi sửa, phiên mở lúc dựng tracker có 0 lần suy luận và phiên mở khi nhận khung đầu có 20 lần. Sau khi sửa, một phiên duy nhất xử lý đủ 20 lần. Kiểm chứng trên 16 cặp chạy độc lập của 4 mô hình. Không thay trọng số, cấu hình 640/960, ROI, ByteTrack hoặc tiêu chí xác nhận.

## Nguyên nhân

- [Dấu vết trước khi sửa](raw/before/B_v8n_full_1.json) cho thấy ở tracker.py dòng 131 cũ, hàm khởi tạo đọc thuộc tính names của YOLO. Trong Ultralytics 8.4.152, engine/model.py dòng 1004–1008 tạo predictor tạm nếu mô hình xuất ONNX chưa có predictor. Lần gọi track đầu tiên đi qua predict ở dòng 540–541 và tạo một predictor dùng cho suy luận. Hai lần mở có cùng tệp ONNX và CPUExecutionProvider. Một phiên tạm không đồng nghĩa hai bản mô hình cùng nằm trong RAM suốt phiên.
- [Thay đổi trong ObjectTracker](../../../src/tracking/tracker.py#L137) dùng cached_property, tra tên lớp khi xử lý hộp đầu tiên và giữ kết quả theo từng tracker. Tại thời điểm đó predictor của track đã có sẵn. [Dấu vết sau khi sửa](raw/after/B_v8n_full_1.json) không còn lần tạo phiên từ names. Chưa chia sẻ trạng thái giữa các camera.
- **Giới hạn của cách sửa.** Nếu một thành phần mới chủ động đọc tracker.class_names trước lần track đầu, Ultralytics vẫn có thể mở phiên tạm. Luồng hiện tại không đọc sớm. Kiểm tra đường dẫn tệp vẫn diễn ra khi dựng tracker. Lỗi khởi tạo backend của một tệp ONNX hỏng có thể xuất hiện muộn hơn, ở lần suy luận đầu. [Kiểm thử hồi quy](../../../tests/test_tracker_startup.py) bao gồm trường hợp lọc theo tên và dùng mô hình demo sau reset.

## Chi phí trước và sau

[Số liệu từng lượt](comparison.csv) · [Mã đo](measure.py) · [Cấu hình máy và model](../muc_26_6_6/raw/inputs.json)

Máy tính Intel Core i5-10300H, ONNX Runtime 1.30.0 CPU, 4 luồng nội bộ, batch 1. Cùng clip videotesst2.mp4 và đa giác đã khóa. Chạy 240 khung nguồn, skip 11, 20 bước AI. Mỗi lượt bắt đầu trong tiến trình Python mới. Mỗi phiên bản gồm 3 lượt toàn khung và 1 lượt cắt ROI cho mỗi mô hình. Chạy toàn bộ bản cũ trước khi sửa, sau đó đo lại theo đúng thứ tự. Cắt ROI dùng để kiểm tra tính nhất quán. Các bảng sau chỉ lấy trung vị 3 lượt toàn khung.

**Thời gian khởi động** là tổng thời gian tạo tracker và gọi track lần đầu trên từng lượt, tính bằng ms. Phép đo loại thời gian import Python, mở video, tạo SQLite và đọc khung. Cột dựng và cột khung đầu là các trung vị riêng nên tổng hai cột có thể lệch trung vị của tổng. Bảng này khác mốc xử lý đầu trong mục 26.6.6 vốn bắt đầu sau khi tạo tracker.

| Mô hình | Dựng tracker trước → sau | Gọi track đầu trước → sau | Tổng trước → sau | Giảm |
|---|---:|---:|---:|---:|
| YOLOv8n | 194,73 → 1,25 | 2.125,20 → 2.252,35 | 2.358,16 → 2.253,79 | 4,43% |
| YOLO11n | 246,51 → 1,23 | 2.217,37 → 2.313,81 | 2.467,29 → 2.314,96 | 6,17% |
| YOLO12n | 414,04 → 1,09 | 2.365,74 → 2.520,85 | 2.779,79 → 2.521,91 | 9,28% |
| YOLO26n | 311,47 → 1,18 | 246,48 → 325,19 | 559,38 → 326,30 | 41,67% |

Một phần chi phí được chuyển sang lần gọi track đầu. Cả 16 cặp đều giảm tổng thời gian khởi động trong phép đo này. Chênh lệch vài phần trăm có thể bị ảnh hưởng bởi các tiến trình nền hoặc bộ nhớ đệm của hệ điều hành. Chưa đo thời gian từ lúc mở ứng dụng tới lúc màn hình hiển thị.

| Mô hình | Tăng RSS khi dựng tracker (MiB) trước → sau | RSS lớn nhất lấy mẫu sau track (MiB) trước → sau | Trung vị mỗi lần track tiếp theo (ms) trước → sau |
|---|---:|---:|---:|
| YOLOv8n | 11,69 → 0,05 | 432,62 → 432,96 | 41,09 → 42,22 |
| YOLO11n | 11,38 → 0,06 | 439,00 → 440,18 | 39,52 → 39,12 |
| YOLO12n | 13,09 → 0,06 | 457,97 → 456,14 | 42,40 → 45,72 |
| YOLO26n | 11,16 → 0,04 | 368,14 → 366,07 | 32,13 → 36,70 |

RSS là bộ nhớ cả tiến trình tại thời điểm lấy mẫu. Phần RAM tăng khi khởi tạo giảm, nhưng RSS khi xử lý thay đổi ít. Với 19 bước sau bước đầu mỗi lượt, thời gian track có cả tăng và giảm. Chưa có căn cứ kết luận tăng FPS chạy liên tục, giảm rò bộ nhớ hay đạt chỉ tiêu trên Pi 4.

## Kiểm tra đầu ra

- Trên 16 cặp chạy, ghép 320 bước xử lý theo cùng khung. So sánh chính xác tọa độ, ID, độ tin cậy mà tracker trả về, lớp và tên lớp, cờ giữ tạm, trạng thái, thời gian vi phạm và cờ cảnh báo. Mỗi phiên bản có 76 lượt cảnh báo, 73 hồ sơ đã xác minh, 3 lượt chặn trùng, 0 lỗi lưu. Các ảnh được kiểm tra tính toàn vẹn trong từng phiên. Không yêu cầu hai bản JPEG có cùng dấu thời gian hoặc cùng mã băm.
- [Chạy lại bộ video](replay.json) đối chiếu với [truy vết mục 26.6.5](../muc_26_6_5/traces.zip) trên 6 clip có GT và 7 cảnh hồi quy, mỗi clip với 4 mô hình ở 2 chế độ ROI. Đối chiếu theo từng bước, gồm các hộp YOLO, đầu ra ByteTrack, thông tin track, cảnh báo mới và kích thước đầu vào. Kiểm tra hồi quy thực hiện riêng sau đo tốc độ.
- [Kết quả pytest](pytest.txt) ghi kết quả bộ kiểm thử dự án. Hai kiểm thử mới đã được chạy trước và sau khi sửa.

## Đối chứng và phiên bản

Mốc 26.3 khóa cả tệp tracker.py. Vì vậy kiểm tra nguyên trạng 26.3 sẽ báo khác tệp này nếu chạy trực tiếp trên mã mới. Giữ nguyên [khóa ban đầu](../muc_26_3/lock.json), [bản thay đổi](tracker.patch) và [mã băm phiên bản](revision.json). Dùng revision.py để kiểm tra chính xác các tệp theo 26.3 với duy nhất mã băm tracker được cập nhật. Các báo cáo lịch sử vẫn thuộc mã cũ. Khi cần tái lập bản cũ, dùng bản sao riêng của dự án với tracker.py từ commit ghi trong revision.json.

Từ thư mục dự án, kiểm tra các phiên bản và số liệu bằng môi trường có các tệp đầu vào gốc.

```powershell
.venv-demo/Scripts/python.exe -B -X utf8 docs/reports/muc_26_6_7/verify.py
```

Để đo mới, dùng bản sao dự án có thư mục kết quả raw trống. Chạy measure.py before với mã cũ, sau đó measure.py after với mã mới rồi compare.py. [replay.py](replay.py) sử dụng các video và ONNX của mục 26.6.5, tái sử dụng các lượt đã khớp trong replay.json nếu có. Dùng bản sao chưa có replay.json để chạy suy luận lại toàn bộ. Không ghi đè kết quả đã đóng gói.
