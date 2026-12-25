# 26.6.36 · Tích hợp YOLO11n trong hệ thống v15

**YOLO11n là bộ phát hiện mặc định của hệ thống hỗ trợ xét duyệt biển quảng cáo đặt trên vỉa hè.** Mô hình được huấn luyện trên `v15_1_final`. Cán bộ xem xét hồ sơ ở trạng thái chờ duyệt. Hệ thống chỉ đề xuất cảnh báo. Biển gắn trên cao nằm ngoài phạm vi gán nhãn cảnh báo.

## Cấu hình sử dụng

[ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:17–29, src/utils/config_loader.py:148–189, main.py:184–191] Hệ thống ưu tiên ONNX trên CPU. Bộ phát hiện dùng kích thước cơ sở 640 px và có thể tăng lên 960 px để xác nhận. ByteTrack nối các lượt quan sát. Hệ thống xét vị trí chân biển, diện tích giao với ROI, chuyển động và thời gian quan sát trước khi lập hồ sơ. Mốc xác nhận là 3 giây. Bước tích hợp giữ nguyên ngưỡng xử lý và ROI.

| Trọng số | SHA-256 |
|---|---|
| [ONNX](../../../models/best.onnx) | `3314083d49cd96a08f1a98ca0d76d707540422118a04d4bbb064ffe03582cfef` |
| [PyTorch](../../../models/best.pt) | `ad2e59fa89055495ceaf021f127e725c52f2b49908e805aa26f9c5efd8557608` |

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:73–90,4074–4103,4836–4848] Khi mở lại trang đánh giá, dashboard đối chiếu mã băm trọng số, bộ nhãn và giao thức chấm trước khi nạp lại kết quả sáu video từ đĩa. Tên tệp giống nhau chưa đủ để xác định mô hình.

## Kết quả phát hiện trên tập xác thực

[SỐ LIỆU THỰC NGHIỆM: [training.json](training.json), [validation.csv](validation.csv)] Dữ liệu dưới đây trích từ kết quả huấn luyện và đánh giá đã lưu của đúng cặp trọng số trên. Mô hình học 100 epoch ở 960 px trên Tesla T4, checkpoint được chọn tại epoch 75. Tập xác thực có 198 ảnh, 598 khung nhãn, gồm 127 biển nhỏ. Có 17 ảnh không chứa biển. Tập kiểm thử độc lập không được dùng để tính bảng này.

| Cạnh đầu vào | Precision | Recall | F1 | AP50 | AP50–95 | Biển nhỏ tìm được |
|---|---:|---:|---:|---:|---:|---:|
| 640 px | 83,54% | 80,60% | 82,04% | 84,93% | 55,29% | 77/127 |
| 960 px | 82,71% | 84,78% | 83,73% | 88,82% | 60,89% | 99/127 |

Bảng ghi chỉ số ONNX. Precision, Recall và F1 dùng ngưỡng tin cậy 0,25 và IoU ghép từ 0,50. AP được tính theo COCO. Nhóm biển nhỏ có cạnh ngắn dưới 16 px sau khi quy cạnh dài của ảnh về 640 px. Ở 640 px, mô hình phát hiện nhầm trên 3/17 ảnh âm. Khi xử lý video, một hộp phát hiện còn phải qua các điều kiện không gian và thời gian mới tạo cảnh báo.

## Đánh giá cảnh báo trên sáu video có nhãn

[SỐ LIỆU THỰC NGHIỆM: [scores.csv](scores.csv), [web.json](web.json), [nhãn chuẩn](../../../configs/ground_truth/v1.1/labels.json)] Sáu video mô phỏng có 43 biển cần cảnh báo và 2 biển đối chứng. Mỗi track đã xác nhận được ghép tối đa với một nhãn theo vị trí và thời gian. Cảnh báo không ghép được tính vào FP. TN là nhãn đối chứng không có cảnh báo ghép được. Phép chấm sử dụng toàn khung và ROI cố định.

| Mẫu AI/giây video | Bỏ qua | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | 11 khung | 38 | 0 | 5 | 2 | 100% | 88,37% | 93,83% |
| 8 | 2 khung | 38 | 0 | 5 | 2 | 100% | 88,37% | 93,83% |

F1 tính trên tổng sáu video bằng 2 × 38 / (2 × 38 + 0 + 5). Hai nhịp dùng cùng 45 nhãn nên không cộng số mẫu. Bộ chấm dashboard chạy ba lần ở 8 mẫu/giây video và cho cùng bốn số đếm. Các lần lặp chỉ kiểm tra độ lặp lại.

Cả hai nhịp cùng bỏ sót **V1_OBJ_6, V2_OBJ_9, V3_OBJ_17, V4_OBJ_4 và V6_OBJ_14**. Đây là các trường hợp chưa tạo được cảnh báo đúng. Muốn quy nguyên nhân cho bộ phát hiện, bám vết hay bước xác nhận cần đối chiếu từng lượt quan sát. Hai nhãn âm và thời lượng ngắn chưa đủ để ước tính báo động giả trên mỗi camera mỗi ngày.

## Kiểm tra tích hợp và ghi hồ sơ

[SỐ LIỆU THỰC NGHIỆM: [monitor.csv](monitor.csv), [monitor.json](monitor.json), [web.json](web.json), [kiểm chứng](verification.txt)] Tổng cộng 13 video do AI tạo, dài 128 giây nguồn ở 24 FPS. Sáu video dùng để chấm ở trên và bảy video kiểm tra tình huống được thống kê riêng. Mỗi lượt Monitor dùng SQLite và thư mục ảnh riêng. Mã track, khung phát cảnh báo và tọa độ hộp khớp dữ liệu đối chiếu của YOLO11n.

| Lấy mẫu toàn khung | Lượt suy luận | Hồ sơ từ 6 clip có nhãn | Hồ sơ từ 7 clip tình huống | Ảnh đã kiểm tra |
|---|---:|---:|---:|---:|
| 2 mẫu/giây video | 256 | 38 | 15 | 159 |
| 8 mẫu/giây video | 1.024 | 38 | 15 | 159 |

Cả 106 hồ sơ ở hai lượt đều ở trạng thái chờ duyệt. Kiểm tra đủ ảnh gốc, ảnh cắt và ảnh có lớp phủ bằng giải mã ảnh và đối chiếu SHA-256. Số hồ sơ bao gồm các lần phát lại cùng nguồn, không đại diện cho 106 vi phạm độc lập.

[SỐ LIỆU THỰC NGHIỆM: [đối chiếu cảnh 01](crop.json), [mốc kỹ thuật](regression.csv)] Với bảy video tình huống, toàn khung ghép được 15/16 mốc trong vùng ở mỗi nhịp. Mốc còn thiếu là biển đỏ phía xa `01.7`. Trong phép thử riêng ở cảnh 01, bật cắt ROI theo menu demo và bỏ 11 khung, Monitor và trình phát MJPEG cùng ghi 4 hồ sơ với tọa độ hộp khớp nhau. Hộp bổ sung khớp mốc `01.7` với IoU 0,64. Đây là một cảnh thử riêng. Không gộp vào F1 của sáu video.

## Điều kiện để chốt mô hình trên Raspberry Pi 4

[SỐ LIỆU THỰC NGHIỆM: [validation.csv](validation.csv)] Phép đo bộ phát hiện trên Intel Core i5-10300H, Windows, ONNX Runtime CPU cho độ trễ P95 lần lượt 51,88 ms ở 640 px và 133,31 ms ở 960 px. Các số này chỉ mô tả bộ phát hiện trên máy phát triển.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] YOLO11n được chọn để triển khai bản v15. Cần đo trên Raspberry Pi 4 ARM64 để xác nhận lựa chọn phần cứng. Cấu hình lấy một trong 12 khung của nguồn 24 FPS đặt mục tiêu 2 lần suy luận mỗi giây video. Nhịp thực tế còn phụ thuộc vào giải mã, bám vết, mã hóa ảnh, SQLite, tải dashboard và nhiệt độ thiết bị.

Khi có thiết bị, thực hiện [quy trình Pi 4](../../../deploy/pi4/README_PI4.md) với video, ROI và cấu hình cố định. Ghi Hz thực, độ trễ P95 toàn chuỗi, RSS đỉnh, nhiệt độ, trạng thái giảm xung, số hồ sơ thiếu hoặc trùng và lỗi ghi ảnh. Lặp lại sau khi máy đã nóng, sau đó thử bền với camera thật. Chỉ chốt cấu hình khi duy trì được nhịp yêu cầu và đối chiếu được chất lượng cảnh báo.

## Cách tái lập

Từ thư mục gốc, dùng môi trường kiểm thử của dự án. Các phép thử tích hợp cần 13 tệp video, ROI và dữ liệu kiểm chứng trong workspace. Chạy lại sẽ cập nhật các bảng kiểm chứng trong thư mục này. Dữ liệu thử được ghi riêng dưới `artifacts/runs/sweep_26_6_36/`.

```powershell
python scripts/launch_demo.py --check
python scripts/analyze_training_results.py
python docs/reports/muc_26_6_36/score36.py
python docs/reports/muc_26_6_36/monitor36.py
python docs/reports/muc_26_6_36/web36.py
python -m pytest -q
```

[Danh sách mã băm](SHA256SUMS) dùng đường dẫn tương đối từ thư mục gốc. Lần chạy mới có đường dẫn thử nghiệm, thời điểm và mã băm cơ sở dữ liệu riêng. Khi tái lập, so sánh mã trọng số, phân loại từng nhãn, tọa độ và số hồ sơ.
