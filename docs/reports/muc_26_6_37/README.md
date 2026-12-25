# 26.6.37 · Vì sao YOLO11n bỏ sót biển và khi nào nên cắt ROI?

**Khuyến nghị cho v15** · Giữ suy luận toàn khung làm mặc định. Cắt ROI tìm lại hai biển, đồng thời làm mất hai biển khác và phát sinh một cảnh báo ngoài nhãn. Số biển được cảnh báo đúng trên sáu video giữ nguyên ở 38/43. [SỐ LIỆU THỰC NGHIỆM: [Bảng kết quả](summary.csv), [thay đổi từng biển](changes.csv)]

[Mở trang đối chiếu tám trường hợp](index.html) · [Kết quả từng nhãn](scores.csv) · [Chẩn đoán từng bước](diagnostics.csv) · [Chi tiết theo khung](frames.csv)

## Phạm vi và phương pháp

[SỐ LIỆU THỰC NGHIỆM: [Đầu vào và mã băm](inputs.json), [nhật ký từng clip](clips.csv)] Mô hình YOLO11n huấn luyện trên v15_1_final, chạy ONNX Runtime CPU Windows. Thử 13 video mô phỏng ở 24 FPS, với hai nhịp lấy mẫu và hai chế độ, được 52 lượt chạy và 2.560 lượt suy luận. Từng cặp dùng cùng tệp, khung lấy mẫu, đa giác, trọng số và ngưỡng. Mỗi lượt khởi tạo tracker riêng. Tất cả lượt toàn khung khớp sự kiện tham chiếu về khung hình, ID và tọa độ. Ở các lượt bật cắt, cả 1.280 mẫu đều thực sự được cắt.

[ĐÃ XÁC MINH TRONG CODE: src/tracking/tracker.py:207–231,331–351, src/tracking/roi_crop.py:9–34] Cả hai chế độ đều xét lấn chiếm bằng cùng đa giác. Cắt ROI thay đổi ảnh đưa vào detector, dùng hình chữ nhật bao vùng có đệm 8%, rồi đưa tọa độ về khung gốc trước ByteTrack. Kích thước cơ sở 640 và xác nhận 960 được chọn tự động. Lịch tăng độ phân giải có thể thay đổi theo kết quả các khung trước.

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:109–165,229–286, docs/reports/muc_26_6_37/score37.py:21–55] Bộ chấm chính thức ghép một-một theo không gian và thời gian. Riêng để chẩn đoán, một hộp sau hậu xử lý được gán cho vị trí khớp nhất nếu IoU ≥ 0,30. Mỗi vị trí tính tối đa một lần mỗi lượt suy luận ở mỗi bước. Thời gian và lý do chặn được đọc theo ID ghép chính thức, bỏ qua hộp dự đoán khi mất quan sát. Vì hai cách ghép khác nhau nên số lượt có hộp gần vị trí và số mẫu của một ID có thể khác nhau.

## Kết quả cảnh báo trên sáu video có nhãn

[SỐ LIỆU THỰC NGHIỆM: [summary.csv](summary.csv), [scores.csv](scores.csv)] Có 43 nhãn cần cảnh báo và 2 nhãn đối chứng. FP bao gồm track đã xác nhận mà không ghép được với nhãn. Hai nhịp quan sát cùng bộ đối tượng nên không cộng dồn.

| Mẫu/giây video | Đầu vào | TP | FP | FN | TN | Precision | Recall | F1 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 2 | Toàn khung | 38 | 0 | 5 | 2 | 100% | 88,37% | 93,83% |
| 2 | Cắt ROI | 38 | 1 | 5 | 2 | 97,44% | 88,37% | 92,68% |
| 8 | Toàn khung | 38 | 0 | 5 | 2 | 100% | 88,37% | 93,83% |
| 8 | Cắt ROI | 38 | 1 | 5 | 2 | 97,44% | 88,37% | 92,68% |

## Năm trường hợp bỏ sót khi dùng toàn khung

[ĐÃ XÁC MINH TRONG CODE: configs/bytetrack_custom.yaml:5–8, configs/settings.yaml:40–54, src/tracking/verifier.py:164–183,307–322,409–466] ByteTrack có ngưỡng khởi tạo 0,20. Khi xét xác nhận, hệ thống yêu cầu tích lũy 3 giây, đủ 75% quan sát hợp lệ trong cửa sổ xét và điểm tin cậy trung bình từ 0,40. Khoảng bị che không được cộng bù. Điểm trung bình toàn track trong bảng mô tả cả phiên. Cột lý do dựa trên trạng thái tại từng thời điểm ra quyết định.

[SỐ LIỆU THỰC NGHIỆM: [diagnostics.csv](diagnostics.csv), [frames.csv](frames.csv)] Mỗi dòng dưới đây xét 80 lượt suy luận toàn khung ở 8 Hz. Cột YOLO đếm các lượt có hộp khớp vị trí sau hậu xử lý, trước bám vết.

| Biển | YOLO | Mẫu thật của ID | Giây tích lũy tối đa | Điểm TB | Điều gì đã xảy ra? |
|---|---:|---:|---:|---:|---|
| V1_OBJ_6 · xanh phía sau | 80 | 60 | 7,37 | 0,365 | Có 36 lượt bị chặn do điểm trung bình thấp. Cắt ROI giúp đạt 0,570 và tạo cảnh báo. |
| V2_OBJ_9 · đỏ cạnh ô tô trắng | 57 | 7 | 0,62 | 0,401 | Chưa tích lũy đủ thời gian. Khi cắt chỉ còn 3 lượt có hộp khớp, không có ID ghép được. |
| V3_OBJ_17 · cam sau biển Nghỉ trọ | 4 | 0 | 0 | — | Chỉ 1 lượt có hộp đạt 0,20. ByteTrack không trả ID khớp. Cắt giúp có 7 mẫu thật, mới tích lũy 0,75 giây. |
| V4_OBJ_4 · trắng sau bảng bún | 72 | 43 | 3,50 | 0,254 | Có 3 lượt thiếu tỷ lệ quan sát và 3 lượt không đạt điểm tin cậy. Cắt giúp đạt 0,445 và tạo cảnh báo. |
| V6_OBJ_14 · xanh xa bên trái | 78 | 54 | 5,50 | 0,203 | Có 19 lượt không đạt điểm tin cậy và 4 lượt thiếu quan sát. Cắt làm mất ID ghép được. |

[SỐ LIỆU THỰC NGHIỆM: [diagnostics.csv](diagnostics.csv)] Ở 2 Hz, V2_OBJ_9 đạt đúng 3 giây với 8 mẫu thật, nhưng điểm trung bình 0,227 khiến bước xác nhận chặn cảnh báo. V1_OBJ_6, V4_OBJ_4 và V6_OBJ_14 cũng bị chặn do điểm thấp. V3_OBJ_17 chỉ có một lượt khớp với điểm 0,0839. Trong cả hai nhịp toàn khung, các quan sát thật của những ID ghép được cho năm biển đều qua kiểm tra không gian, không có lượt bị đánh dấu di chuyển.

## Các tình huống cần lưu ý

- [SỐ LIỆU THỰC NGHIỆM: [changes.csv](changes.csv), [diagnostics.csv](diagnostics.csv)] **Hai biển bị mất sau khi cắt** là V3_OBJ_16 và V4_OBJ_5. Cả hai vẫn nằm trong hình chữ nhật cắt. Ở 8 Hz, V3_OBJ_16 có 43 lượt khớp YOLO nhưng không có ID khớp. V4_OBJ_5 có 79 mẫu thật và 9,62 giây tích lũy, điểm trung bình 0,355. Có 54 lượt bị chặn do điểm thấp.
- [SỐ LIỆU THỰC NGHIỆM: [Video 5, ID 6](index.html#case8), [scores.csv](scores.csv)] **Cảnh báo ngoài nhãn** ở video 5 xuất hiện tại khung 133 khi lấy mẫu 2 Hz và 136 ở 8 Hz. Hộp 8 Hz là [767, 146, 785, 181] px. Bảng vàng ở xa, chưa đủ căn cứ xác định chân biển trong ảnh. Bộ chấm ghi FP. Giữ nguyên nhãn đã duyệt và không kết luận đây là biển đặt dưới đất.
- [SỐ LIỆU THỰC NGHIỆM: [regression_events.csv](regression_events.csv), [truck.csv](truck.csv)] **Bảy clip tình huống** được xét riêng. Ở mỗi nhịp, toàn khung ghép 15/16 mốc trong vùng, cắt ROI ghép 16/16 với mốc bổ sung 01.7. Cảnh S03 không tạo cảnh báo xe theo vùng kiểm tra đã định. Toàn khung vẫn có 1 và 2 hộp tại vùng xe trước bám vết ở 2 và 8 Hz. Các mốc kỹ thuật này không tham gia tính F1.

## Quyết định và giới hạn

[ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:62–66, scripts/launch_demo.py:96–106] Giữ toàn khung cho phép chấm chuẩn. Menu demo Windows dùng cắt ROI và bỏ 11 khung. Công tắc của trình phát chỉ điều khiển phiên xem. Bộ chấm Web lấy cấu hình máy chủ. Để chấm toàn khung ở 8 mẫu/giây video, khởi động Dashboard bằng `python main.py --mode dashboard --no-roi-crop --skip-frames 2` rồi chạy lại đánh giá sáu video. [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:107–125,4135–4143]

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Chưa có căn cứ để bật cắt cho mọi camera, hạ ngưỡng 0,40 toàn hệ thống hay yêu cầu huấn luyện lại. Chênh lệch F1 trong mẫu đến từ một cảnh báo ngoài nhãn. Đáng ưu tiên nhất là xác minh độc lập vị trí ID 6 của video 5, sau đó thử riêng cơ chế xác minh bổ sung cho track tĩnh có điểm thấp. Cần dùng dữ liệu độc lập trước khi kết luận khả năng tổng quát hóa. Nhịp lấy mẫu theo video không phải tốc độ trên Pi 4. Thí nghiệm chỉ kiểm tra quyết định cảnh báo, không ghi hồ sơ vận hành.

## Tái lập

Chạy từ thư mục gốc với môi trường Python của dự án, các tệp video, ROI, nhãn và công cụ kiểm chứng đang có trong workspace. Lệnh đầu sẽ ghi lại dữ liệu quan sát trong `artifacts/runs/sweep_26_6_37`. Các lệnh tiếp theo tạo lại bảng và trang HTML. Mã băm nhật ký có thể thay đổi vì chứa thời gian xử lý.

```powershell
python docs/reports/muc_26_6_37/capture37.py
python docs/reports/muc_26_6_37/score37.py
python docs/reports/muc_26_6_37/review37.py
python docs/reports/muc_26_6_37/verify37.py
```
