# 26.6.34.4 · Kiểm tra bộ lọc chuyển động

[Bảng tương tác và hình đối chiếu](index.html) · [120 tổ hợp](summary.csv) · [Các nhãn đổi kết quả](changes.csv) · [Biên bản](verification.txt)

**Giữ cấu hình hiện tại.** Không có phương án chỉnh riêng một ngưỡng nào làm tăng số biển đúng trên cả hai nhịp. Tắt bộ lọc giúp YOLO12n nhận thêm một biển đứng yên có hộp thay đổi chiều cao. Trong thử nghiệm giả lập đẩy biển rồi dừng, tắt lọc cũng làm ba trong sáu trường hợp báo khi chưa đủ 3 giây từ lúc dừng. Không triển khai thay đổi nào vào ứng dụng.

## 1. Đo gì và so với mốc nào?

[Thiết kế trước khi chạy](plan.json) dùng nhóm B huấn luyện trên v15_1_final. Trong 15 cấu hình có mốc gốc, 13 thay đổi riêng lẻ và một đối chứng tắt bộ lọc. Giữ thời gian xác nhận 3 giây, gián đoạn tối đa 1,5 giây, mật độ quan sát 75%, độ tin cậy trung bình 0,40 và ghép ByteTrack 0,80. Giữ ROI để kiểm tra vị trí, tắt cắt ảnh theo ROI. Dùng cùng chuỗi quan sát ở 640/960, giữ nhịp chính 2 Hz và đối chiếu ở 8 Hz. Các nhịp này biểu thị số lượt AI trên mỗi giây video.

| Tham số | Gốc | Thử riêng |
|---|---:|---|
| Vận tốc | 35 px/s | 25, 30, 40, 45 |
| Trần độ dời | 40 px | 25, 30, 50 |
| Cửa sổ chuyển động | 1 giây | 0,5 hoặc 1,5 hoặc 2 giây |
| Đứng yên tối thiểu | 2 giây | 1,5 hoặc 2,5 giây |
| Co ngưỡng theo kích thước hộp | Bật | Tắt |
| Toàn bộ bộ lọc | Bật | Tắt để đối chứng |

[MotionFilter](../../../src/tracking/motion_filter.py#L105) lấy khoảng cách lớn nhất giữa hai tâm trong cửa sổ, chia cho khoảng thời gian từ mẫu đầu đến mẫu cuối. Bộ lọc giữ tối thiểu hai điểm khi có đủ mẫu. Trần độ dời hiệu dụng bằng giá trị nhỏ hơn giữa 40 px và nửa đường chéo trung bình đã chặn dưới 15 px ở cấu hình gốc. Chỉ cần vượt một trong hai ngưỡng là có cờ di chuyển. Khi xét biển trong ROI, [bộ xác minh](../../../src/tracking/verifier.py#L393) xóa chuỗi tích lũy và trả trạng thái SUSPECTED với lý do DI CHUYEN. Người đọc cần phân biệt cờ MOVING của bộ lọc với trạng thái cuối của bộ xác minh.

## 2. Sáu video có nhãn

[Chấm từng biển](official.csv) · [Điểm từng mô hình](gt.csv) · [Các cảnh báo phát ra](events.csv)

Kết quả mỗi mô hình trên 43 biển dương và 2 biển âm giống nhau ở 2 Hz và 8 Hz. Bảng dùng TP / FP / FN theo nhãn.

| Mô hình | Gốc và 13 phương án điều chỉnh | Tắt lọc |
|---|---|---|
| YOLOv8n | 38 / 0 / 5 | 38 / 0 / 5 |
| YOLO11n | 38 / 0 / 5 | 38 / 0 / 5 |
| YOLO12n | 37 / 0 / 6 | 38 / 0 / 5 |
| YOLO26n | 36 / 1 / 7 | 36 / 1 / 7 |

Cộng bốn lần đo trên cùng nhãn, mốc gốc là 149 / 1 / 23 ở từng nhịp. FP của YOLO26n trên videotest6 vẫn còn. Chỉ đối chứng tắt lọc đổi kết quả V2_OBJ_7 ở cả hai nhịp. Không dùng phép cộng này như 172 biển độc lập hoặc như điểm của một mô hình triển khai.

### Ca biển Cơm cháo nền đen

Xem [khung 49](frame_49.jpg), [khung 61](frame_61.jpg) từ videotesst2.mp4 và [tọa độ theo bước](motion.csv). Hình trong bảng tương tác chồng hộp và tâm lên khung nguồn. ID 3 của YOLO12n ở 2 Hz bám biển phía sau bảng Hoa tươi.

| Khung | Hộp x1, y1, x2, y2 | Tâm | Thời gian tích lũy |
|---|---|---|---:|
| 49 | 602, 212, 694, 394 | 648, 303 | 2 giây |
| 61 | 605, 214, 687, 296 | 646, 255 | 0 giây |

Mép trên ổn định trong khi mép dưới co lên 98 px. Hai tâm cách nhau khoảng 48,04 px. Độ dời lớn nhất trong **toàn cửa sổ** là 48,09 px, vận tốc tính ra 48,09 px/s, đều vượt ngưỡng. Nới riêng một ngưỡng vẫn còn điều kiện kia. Với mốc gốc, bộ lọc đánh dấu di chuyển 6/20 lượt ở 2 Hz và 45/80 lượt ở 8 Hz. Tắt lọc giúp biển này được báo ở khung 73 tại cả hai nhịp. Đây là lỗi nhạy với hình dạng hộp đầu vào. Chưa tách riêng ảnh hưởng của detector, bám vết và làm mượt.

### Biển nhỏ và rung hộp

[Thống kê theo đối tượng](items.csv) dùng [cạnh ngắn quy đổi dưới 16 px ở đầu vào 640](../muc_26_6_26/score26.py#L185). V2_OBJ_7 có cạnh ngắn quy đổi 47 px nên nằm ngoài nhóm nhỏ. Trên 9 biển dương nhỏ của nhóm có nhãn, mốc gốc có 637 lượt quan sát ghép được ở 2 Hz và 2.574 ở 8 Hz khi cộng bốn mô hình. Cả hai nhịp đều có 0 lượt gắn cờ chuyển động và 26/36 lượt biển được báo đúng. Chưa có bằng chứng điều chỉnh MotionFilter sẽ cứu các biển nhỏ bị bỏ sót.

Trong [thử riêng](controls.csv), hộp 24 × 40 px luân phiên lệch ngang ±6 px mất xác nhận ở cả hai nhịp dù mốc gốc không gắn cờ chuyển động. Hai vị trí cách nhau 12 px, vượt 35% chiều rộng là 8,4 px. [Kiểm tra cùng vị trí](../../../src/incident.py#L4) khiến [bộ xác minh bắt đầu lại](../../../src/tracking/verifier.py#L332) trước khi tính chuyển động. Phải kiểm tra cả hai cơ chế khi phân tích video mới.

## 3. Bảy video kỹ thuật

[Thống kê kỹ thuật](regression.csv) tách riêng 16 biển trong vùng, 7 ngoài vùng, 1 di chuyển, 5 cần xem xét. Cả 15 cấu hình đều đạt 59/64 lượt đúng ở 2 Hz và 60/64 ở 8 Hz, cộng bốn mô hình. Không có cảnh báo thừa trong nhóm này.

- **S02, gemini_generated_video_1b48ceb7.mp4.** Biển Trà sữa 02.M được gắn cờ di chuyển ở 23/32 lượt thật ghép được tại 2 Hz và 128/149 tại 8 Hz ở mốc gốc. YOLO11n tại 2 Hz chỉ khớp 2/11 bước với hai ID khác nhau. Cả khi tắt lọc, thời gian tích lũy tối đa ghi nhận cho 02.M chỉ khoảng 0,62 giây trên các lượt ghép. Không mô hình nào phát cảnh báo cho 02.M. Cảnh báo trong clip thuộc biển Bánh mì 02.1. Clip này chưa đủ để chứng minh vai trò riêng của MotionFilter trong việc ngăn báo oan.
- **S03, gemini_generated_video_bb75d25e.mp4.** [Biển Sửa xe](truck.csv) giữ ID, có một cảnh báo mỗi lượt và không phát báo cho xe tải trong vùng đối chiếu. Ở 8 Hz, YOLOv8n xác nhận lại tại giây 9,125 ở mốc gốc, 9,5 với 25 px/s và 8,875 với 45 px/s. Cả ba vẫn phát cảnh báo đầu tiên ở giây 3. [Mốc theo khung](timeline.csv).

## 4. Thử riêng với quỹ đạo biết trước

[Chương trình](controls37.py) đưa hộp trực tiếp vào bộ xác minh, một ID, độ tin cậy 0,95, trong ROI, không qua YOLO hoặc ByteTrack. 15 cấu hình × 2 nhịp × 3 kích thước × 27 chuỗi = 2.430 ca, mỗi chuỗi 8 giây. Đây là phép thử giới hạn bằng tọa độ pixel, không ước lượng tỷ lệ báo sai ngoài đường.

| Trường hợp | Quy ước thử | Ca không đạt với mốc gốc |
|---|---|---:|
| Đứng yên, rung ngang | Biên độ 0, 1, 2, 4, 6, 8, 10 px, cần đúng một báo | 6/42 |
| Đứng yên, co hộp | Luân phiên toàn bộ và nửa chiều cao mỗi 0,5 giây, cần một báo | 4/6 |
| Trôi đều | 16 vận tốc từ 1 đến 90 px/s, quy ước không báo khi còn trôi | 34/96 |
| Khiêng | 60 hoặc 90 px/s kèm dao động dọc, không báo | 0/12 |
| Đẩy rồi dừng | 60 px/s trong 4 giây, chỉ báo một lần từ giây 7 trở đi | 0/6 |

Ví dụ hộp 96 × 180 px trôi 10 px/s, sau 3 giây tâm mới đi 30 px, dưới giới hạn cùng vị trí 33,6 px theo chiều ngang. Mức dịch trong cửa sổ 1 giây cũng dưới hai ngưỡng chuyển động. Hệ thống báo từ giây 3. Trôi 12 px/s khiến hộp đi 36 px trong cùng khoảng thời gian, bị đặt lại chuỗi và không báo. Các thông số này phụ thuộc kích thước hộp và phối cảnh. Ở đối chứng tắt lọc, 3/6 ca đẩy rồi dừng báo sớm theo quy ước trên.

**Giới hạn và hướng tiếp theo.** Chỉ có một biển di chuyển tham chiếu trong bảy clip kỹ thuật. Toàn bộ 13 clip là mô phỏng dùng để khảo sát. Chưa đo trên CCTV độc lập hoặc Pi 4. Nên thử riêng cơ chế phân biệt hộp co một cạnh với dịch chuyển cùng hướng nhiều bước, đồng thời giữ ca hai biển sát nhau để tránh gộp nhầm ID. Chưa có cơ sở đổi ngưỡng hoặc chọn mô hình chỉ từ mục này.

## 5. Kiểm chứng và tái lập

[Chương trình phát lại](sweep37.py) dùng hộp và mốc thời gian từ 26.6.34.1, kiểm tra lại 104 lượt mốc gốc với kết quả 26.6.30. Tổng 1.560 lượt và 76.800 bước. [Mã băm đầu vào và kết quả](proof.json) · [Lịch sử nén](history.json.gz). Bảng motion.csv chỉ lưu quan sát thật ghép được của 02.M, V2_OBJ_7, 03.1, 07.X1 và các đối tượng ghép khác bị đánh dấu chuyển động.

[Đối chiếu trực tiếp](monitor37.py) chạy main.py với ONNX trên các video nguồn, gồm đối chứng bật/tắt cho S02, các lượt YOLO12n trên video 2 và YOLOv8n trên S03. [25 lượt](monitor.csv) khớp 1.340 bước, 54 hồ sơ SQLite cách ly và 162 ảnh đúng SHA-256. [Thư mục đo](monitor.json) nằm trong artifacts trên máy đo. Chỉ các lượt này có kiểm chứng ghi đĩa. [173 kiểm thử liên quan](verification.txt) chạy trên cấu hình hiện hành. [Mã băm báo cáo](SHA256SUMS).

Chạy tại gốc dự án trong môi trường của 26.6.30 có đủ video, mô hình, báo cáo nguồn và thư viện. Chạy riêng verify37.py để kiểm tra bản đã lưu trên máy đo. Các lệnh tạo lại sẽ cập nhật tệp báo cáo, cần lập lại SHA256SUMS sau khi đo lại.

```powershell
$a = "docs/reports/muc_26_6_34_4"
foreach ($s in "sweep37", "controls37", "frames37", "monitor37", "page37", "verify37") {
    python -B -X utf8 "$a/$s.py"
    if ($LASTEXITCODE -ne 0) { throw $s }
}
python -m pytest -q tests/test_observation_time.py tests/test_temporal_verifier.py tests/test_video_time.py tests/test_configuration.py tests/test_tracker.py tests/test_tracking_identity.py
# Tùy chọn với Playwright và Chromium hoặc EDGE_PATH
node "$a/check_ui.cjs"
```
