# 26.6.34.3 · Xác nhận vi phạm khi biển bị che khuất

[Bảng tương tác](index.html) · [Kết quả theo mô hình](summary.csv) · [Thay đổi theo biển](changes.csv) · [Biên bản kiểm tra](verification.txt)

**Đề nghị giữ 3 giây quan sát, khoảng gián đoạn tối đa 1,5 giây và tỷ lệ quan sát 75%.** Nới khoảng gián đoạn đến 2,5 giây giúp ba mô hình xác nhận lại sớm hơn nửa giây ở cảnh xe tải tại 2 Hz. Thời điểm phát cảnh báo của cả bốn mô hình vẫn giữ nguyên. Mức 3 giây cải thiện thêm YOLO11n nhưng vi phạm yêu cầu bắt đầu đếm lại sau gián đoạn dài. Chưa thay cấu hình, trọng số hay mã chạy.

## Thiết kế

[Phương án đo](plan.json) giữ cố định nhóm B huấn luyện trên v15_1_final, ngưỡng tin cậy trung bình 0,40, ghép ByteTrack 0,80, đứng yên 2 giây, ROI dùng để xét vị trí, tắt cắt ảnh theo ROI, suy luận thích ứng 640/960. Mỗi lượt chỉ thay một tham số so với mốc gốc. Chưa phối hợp với thay đổi ở 26.6.34.1–2. Nhịp 2 Hz là nhịp chính, 8 Hz kiểm tra độ nhạy. Đây là số lần xử lý mỗi giây video, không đo tốc độ thiết bị.

- [Sáu video có nhãn](gt.csv) dùng 43 biển dương và 2 biển âm. [Kết quả theo nhãn](official.csv) tính cả track đã xác nhận không ghép được. [Cảnh báo phát ra](events.csv) được đối chiếu riêng theo vị trí và thời điểm.
- [Bảy video kỹ thuật](regression.csv) gồm 16 biển trong vùng, 7 ngoài vùng, 1 di chuyển và 5 trường hợp xem xét riêng. [Từng đối tượng](items.csv) giúp truy vết các ca bỏ sót. Không cộng nhóm này vào F1.
- Cả 13 video là mô phỏng và đã dùng để khảo sát cấu hình. Số liệu có tính thăm dò, chưa kiểm chứng trên CCTV độc lập hay Pi 4. Không dùng tập test ảnh để chọn ngưỡng.

## Kết quả theo nhãn

Mỗi ô là TP / FP / FN cộng bốn mô hình trên cùng sáu video. Mẫu số dương là 4 × 43 lượt, không phải 172 biển độc lập. Cột cuối đếm FP trong cảnh báo đã phát.

| Tham số thay đổi | 2 Hz | 8 Hz | FP phát ra ở 2 / 8 Hz |
|---|---|---|---|
| Gốc | 149 / 1 / 23 | 149 / 1 / 23 | 1 / 1 |
| Gián đoạn 1, 2, 2,5 hoặc 3 giây | 149 / 1 / 23 | 149 / 1 / 23 | 1 / 1 |
| Tỷ lệ quan sát 85% | 149 / 1 / 23 | 149 / 1 / 23 | 1 / 1 |
| Tỷ lệ quan sát 2/3 | 149 / 1 / 23 | 149 / 2 / 23 | 1 / 1 |
| Xác nhận 2 giây | 151 / 1 / 21 | 151 / 2 / 21 | 1 / 1 |
| Xác nhận 2,5 giây | 151 / 1 / 21 | 149 / 1 / 23 | 1 / 1 |
| Xác nhận 3,5 giây | 147 / 1 / 25 | 148 / 1 / 24 | 1 / 1 |
| Xác nhận 4 giây | 146 / 1 / 26 | 148 / 1 / 24 | 1 / 1 |

Ở mốc gốc, YOLOv8n và YOLO11n cùng đạt 38 / 0 / 5, YOLO12n đạt 37 / 0 / 6, YOLO26n đạt 36 / 1 / 7 ở cả hai nhịp. FP của YOLO26n tại videotest6, ID 10 vẫn còn. Ở 8 Hz, giảm mật độ còn 2/3 hoặc xác nhận sau 2 giây khiến ID 7 của YOLO11n trên video_test3 bị tính thêm FP theo track. Danh sách cảnh báo không có thêm FP tương ứng.

Ở 2 Hz, mức 2,5 giây giúp YOLO12n nhận thêm V2_OBJ_7 tại khung 157 và YOLO26n nhận thêm V6_OBJ_14 tại khung 61. Cả hai mức 2 và 2,5 giây đều báo trong ca biển chỉ dừng 2,5 giây, trái mục tiêu đợi đủ 3 giây. [Cửa sổ quan sát](../../../src/tracking/verifier.py#L145) cũng thay đổi khi đổi thời gian xác nhận. Với 3 giây và cửa sổ đầy, tỷ lệ tối thiểu 75% đòi 6/7 lượt hợp lệ ở 2 Hz và 19/25 ở 8 Hz.

Nhóm kỹ thuật đạt 59/64 lượt ở 2 Hz và 60/64 ở 8 Hz. Ngoại lệ duy nhất là mức xác nhận 4 giây ở 8 Hz khiến YOLOv8n bỏ sót biển Sửa xe, còn 59/64. Không có cảnh báo thừa trên nhóm kỹ thuật.

## Cảnh xe tải che biển Sửa xe

[Chi tiết S03](truck.csv) · [Dòng thời gian](timeline.csv) · [Kiểm tra khi giữ ID](credits.csv)

Trên gemini_generated_video_bb75d25e.mp4, cả bốn mô hình thấy lại biển 03.1 ở khung 133, giây 5,5 tính từ khung đầu. ID trước và sau trùng nhau trong từng lượt. Không có cảnh báo gán cho xe tải ở các lượt này. Kết quả chỉ áp dụng cho bốn mô hình nhóm B và cấu hình đã đo.

| Gián đoạn cho phép | Xác nhận lại ở 2 Hz | Báo đầu tiên ở 2 Hz | Xác nhận lại ở 8 Hz |
|---|---|---|---|
| Gốc 1,5 giây | 8,5 cả bốn | 8,5 với 11n, còn lại 3 | 9,125 với v8n, còn lại 8,5 |
| 2,5 giây | 8,5 với 11n, còn lại 8 | Giữ nguyên | 7,75 với 26n, còn lại như gốc |
| 3 giây | 8 cả bốn | 8 với 11n, còn lại 3 | 9,125 với v8n, còn lại 7,75 |

Các mốc trong bảng là giây từ đầu video. Ở 2 Hz, hai quan sát thật hai bên xe tải cách nhau 3 giây với YOLO11n và 2,5 giây với ba mô hình còn lại. Hộp dự đoán có thể giữ ID và trạng thái cũ. [Bộ xác minh](../../../src/tracking/verifier.py#L164) không cộng thời gian ở lượt bị che và lượt đầu trở lại sau bước thiếu. Khi đủ ngưỡng lần nữa, cơ chế chống trùng vẫn có thể ngăn tạo hồ sơ mới. Mỗi cấu hình trong bảng chỉ phát một cảnh báo cho biển này trên mỗi lượt.

## Vì sao không chọn mức 3 giây cho gián đoạn?

Trong nhóm vẫn giữ yêu cầu xác nhận 3 giây và không làm xấu số đếm, mức gián đoạn 3 giây phục hồi nhanh nhất ở S03 tại 2 Hz. Đối chiếu thêm với [kiểm thử hiện có](../../../tests/test_observation_time.py#L34) cho thấy ngưỡng này giữ lại lịch sử cũ ở đúng biên 3 giây. [Sáu ca không tương thích](boundary.csv) gồm giữ ID, mất biển và không gọi bộ xử lý ở cả hai nhịp. Bốn ngưỡng 1, 1,5, 2 và 2,5 giây qua đủ 24 ca.

[572 chuỗi kiểm tra riêng](controls.csv) dùng hộp giả lập, không cộng vào kết quả video. Ở 2 Hz với ngưỡng gián đoạn 3 giây, nếu đã tích lũy 2,5 giây rồi trong 3 giây tiếp theo chỉ nhận hộp dự đoán hoặc danh sách rỗng, lúc thấy lại vẫn là 2,5 giây và chưa báo. Nếu không có lần gọi nào ở giữa, chỉ số bước vẫn liên tiếp. Bộ xác minh cộng tối đa một chu kỳ 0,5 giây và báo ngay lúc trở lại. Ở 8 Hz, tình huống tương tự cộng 0,125 giây. Đây là phép thử trực tiếp trên bộ xác minh. [Luồng camera](../../../src/camera/stream_reader.py#L191) và [vòng chính](../../../main.py#L332) còn có cơ chế đặt lại khi phát hiện gián đoạn. Chưa đo tình huống mất luồng thực tế.

## Tái kiểm tra

[Sweep](sweep36.py) phát lại các hộp và thời gian đã ghi từ 26.6.34.1 qua bộ xác minh, đối chiếu 104 lượt mốc gốc với 26.6.30. Tổng 1.144 lượt phát lại, 56.320 bước, 13.827 hộp giữ ID qua các cấu hình. [Dấu vết đầu vào và đầu ra](proof.json) · [Lịch sử nén](history.json.gz).

[Đối chiếu chạy trực tiếp](monitor36.py) dùng main.py, mô hình ONNX và video gốc cho [34 lượt chọn lọc](monitor.csv), gồm những video đổi kết quả theo nhãn. Đã đối chiếu 1.280 bước với phát lại, kiểm tra 175 hồ sơ chờ duyệt trong SQLite cách ly và SHA-256 của 525 ảnh. [Danh mục kho cục bộ](monitor.json) trỏ đến thư mục artifacts trên máy đo. Chỉ 34 lượt này được kiểm chứng ghi đĩa. 94 kiểm thử liên quan đạt với cấu hình hiện tại. [Kết quả kiểm tra](verification.txt) · [Mã băm báo cáo](SHA256SUMS).

Chạy từ thư mục gốc trong môi trường đo 26.6.30 có đủ thư viện, video, gói ONNX và dữ liệu 26.6.34.1. Dùng riêng verify36.py để đối chiếu bản đã lưu trên máy đo. Tái tạo toàn bộ sẽ cập nhật tệp kết quả và tạo thư mục SQLite riêng mới, cần lập lại danh sách mã băm sau đó.

```powershell
$a = "docs/reports/muc_26_6_34_3"
foreach ($s in "sweep36", "controls36", "boundary36", "monitor36", "page36", "verify36") {
    python -B -X utf8 "$a/$s.py"
    if ($LASTEXITCODE -ne 0) { throw $s }
}
python -m pytest -q tests/test_observation_time.py tests/test_temporal_verifier.py tests/test_video_time.py
# Tùy chọn với Playwright và Chromium hoặc EDGE_PATH
node "$a/check_ui.cjs"
```
