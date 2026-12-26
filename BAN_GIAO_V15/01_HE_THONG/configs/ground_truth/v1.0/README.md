# Ground Truth v1.0 · Mục 22.1

Chốt ngày 20/12/2026 theo sáu bản xuất người dùng đã duyệt. Tệp `labels.json` chứa 46 đối tượng. `sources/` giữ nguyên từng byte của sáu bản xuất. `SHA256SUMS` ghi SHA-256 của cả bảy tệp. Phiên bản này tách riêng với `configs/video_ground_truth.json` và cách chia ba video chấm điểm, ba video thử tải đang dùng trong v2.0.

| Video | Tên tệp | Cần báo | Không báo | Đã loại |
|---|---|---:|---:|---:|
| 01 | video test.mp4 | 5 | 1 | 0 |
| 02 | videotesst2.mp4 | 5 | 0 | 1 |
| 03 | video test3.mp4 | 8 | 1 | 1 |
| 04 | videotest4.mp4 | 9 | 0 | 3 |
| 05 | videotest5.mp4 | 5 | 0 | 3 |
| 06 | videotest6.mp4 | 12 | 0 | 5 |
| **Tổng** | | **44** | **2** | **13** |

## Phạm vi và quy ước

- Chấm theo từng biển quảng cáo đặt dưới đất trên hoặc gần vỉa hè. Biển gắn trên cao, biển treo và biển cố định trên mặt tiền nằm ngoài phạm vi. Giữ nguyên 13 mục tác giả loại khi duyệt. Mã lưu ở `metadata.excluded_object_ids`. Việc loại một đề xuất không tạo vùng miễn chấm cảnh báo sai.
- `VIOLATION` là cần cảnh báo theo kịch bản, `NORMAL` là không cần cảnh báo. Đây là nhãn cho hệ thống hỗ trợ duyệt, không xác lập vi phạm pháp lý.
- Mỗi hộp xyxy tham chiếu theo pixel ảnh 1280 × 720. Góc phải và cạnh dưới có thể bằng 1280 và 720. Mỗi biển được duyệt trong khoảng 0–10 giây. Khoảng này bao gồm lúc bị che tạm thời. Không dùng hộp tĩnh này để suy diễn nhãn chính xác ở từng khung.
- Người dùng duyệt các đề xuất có YOLO hỗ trợ. Chỉ chuẩn hóa mô tả và lý do, giữ nguyên mã video, mã biển, tọa độ, thời gian và phân loại. Không tái phân loại theo kết quả mô hình.
- Sáu cảnh do AI tạo, mỗi cảnh 240 khung ở 24 FPS. Cả sáu đã được xem và chấm trước khi chốt. Mẫu có hai nhãn âm và có thể chịu thiên lệch từ khâu đề xuất. Phạm vi kết luận giới hạn ở bộ mô phỏng này.

## Các điểm đã rà

Đã giải mã 1.440 khung và xem 46 hộp ở các khung 1, 61, 121, 181, 240 của từng clip, tổng cộng 230 lượt đối chiếu hình. Số khung bắt đầu từ 1. Kiểm tra 173 cặp hộp cùng video. Tỷ lệ giao lớn nhất tính trên diện tích hộp nhỏ hơn là 37,61% giữa V2_OBJ_2 và V2_OBJ_7. Hai bảng Hoa tươi và Cơm cháo nằm ở hai độ sâu khác nhau. Không có cặp hộp giống hệt.

- **V1_OBJ_5** giữ NORMAL. Hộp bị cắt ở mép trái và giao ROI 24,3%, thấp hơn mức 30%.
- **V3_OBJ_14** giữ NORMAL. Bảng Sông Hồng nằm thấp phía sau đệm trưng bày. Phần chân bị che, không đủ cơ sở để khẳng định bảng gắn tường. Diện tích hộp giao ROI là 0,0%. Vết bám không ghép được với nhãn này nên TN chỉ phản ánh không có cảnh báo ghép được.
- **Video 06, T11** là mã vết bám của lần đo trước. Hộp [802, 317, 823, 353] nằm cạnh dây điện, phía trên bảng trắng V6_OBJ_6 đã loại. Không thấy đủ căn cứ để thêm biển đặt trên hè. Giữ FP ngoài nhãn khi chấm lại đầu ra đã lưu. Không dùng mã vết làm mã nhãn.
- Một số chân đế ở xa hoặc bị che, đáng chú ý V3_OBJ_16, V3_OBJ_17, V5_OBJ_4 và V6_OBJ_13. V6_OBJ_13 là bảng xa cạnh bảng xanh. Bảng đỏ thấp hơn trước xe máy là vị trí khác, không tự thêm vào sáu bản duyệt.

## Kiểm tra từ thư mục gốc dự án

```powershell
.venv-demo\Scripts\python.exe -X utf8 scripts/check_frozen_gt.py
.venv-demo\Scripts\python.exe -X utf8 -m pytest -q tests/test_frozen_gt.py
```

Trình kiểm tra chỉ đọc. Nó kiểm tra danh sách băm, sáu bản duyệt, mã biển, nhãn, hộp, thời gian, nguồn video và ROI. Bản chốt có thể kiểm tra độc lập với bản nháp trên giao diện. Nếu có thay đổi về nhãn hoặc ROI, tạo phiên bản mới và ghi lý do trước khi so sánh lại. SHA-256 giúp phát hiện thay đổi so với mốc đã lưu. Đây không phải chữ ký số.

SHA-256 của `labels.json` là `0cc1735921b3d436658362fd913997d0d358b5fd797f871c047896aa0fc8ed34`.

