# Đối chứng SSDLite320 trên v15_1_final

[Bảng và đường cong](report.html) · [Điểm valid](valid.csv) · [Lịch sử](training.csv) · [Mã băm](sources.json) · [Chạy lại ONNX](replay.json) · [Lệnh đo bổ sung trên Pi 4](DO_ANH.txt)

**Giữ YOLO11n trong hệ thống.** Đối chứng trực tiếp ở cùng 320 px cho thấy lợi thế của YOLO26n trước SSDLite trên bộ valid này. Chưa kiểm tra tốc độ Pi 4 và chưa dùng kết quả này để chọn lại mô hình triển khai.

## Kết quả trên ảnh

[SỐ LIỆU THỰC NGHIỆM: valid.csv, training.csv, sources.json]

| ONNX · nhóm A | AP50–95 | AP50 | Precision | Recall | F1 | TP / FP / FN | Biển nhỏ đúng | Ảnh âm có FP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SSDLite320 MobileNetV3 Large | 16,64% | 36,72% | 39,06% | 41,81% | 40,39% | 250 / 390 / 348 | 2/127 | 9/17 |
| YOLO26n 320 | 34,77% | 60,75% | 74,41% | 58,36% | 65,42% | 349 / 120 / 249 | 34/127 | 3/17 |

Cùng 198 ảnh, 598 hộp, một lớp. F1 tính tại điểm ≥ 0,25 và IoU ≥ 0,50. Biển nhỏ có cạnh ngắn dưới 16 px khi quy cạnh dài ảnh về 640 px. Đây là quy ước riêng, không phải AP small của COCO. AP dùng COCOeval với ngưỡng dự đoán đầu vào 0,001. FP đếm hộp trên ảnh, không phải hồ sơ vi phạm. 16 hàng nhóm B trùng với bảng 26.6.29. Nhóm B huấn luyện ở 960 px, đánh giá 640 và 960 px theo công thức khác. Không quy chênh lệch giữa hai nhóm chỉ cho kiến trúc.

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_26_6_23/protocol.json, docs/reports/muc_26_6_23/scoring26.py, docs/reports/ssdlite_v15/publish.py]

## Điểm bất thường khi huấn luyện

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_26_6_23/train23.py:190–204,298–334,362–382,393–411]

Vòng lặp SSDLite tính điều kiện dừng, ghi trạng thái rồi tiếp tục vì thiếu lệnh thoát. Lần đầu đủ patience 25 ở epoch 31. Lượt đã chạy đến 100, thêm 69 epoch. Epoch 6 vẫn là đỉnh cả trước mốc 31 lẫn trên toàn bộ lịch sử. Mã băm best.pt khớp checkpoint tốt nhất. Không cần train lại để giữ kết quả valid của checkpoint này. Nếu chạy lại trong tương lai, sửa vòng lặp trong phiên bản giao thức mới và kiểm thử dừng, tiếp tục, xuất trọng số. Không sửa ô Colab đã khóa. Không trình bày hai lượt có số cập nhật bằng nhau. SSDLite thực hiện 11.594 bước, YOLO26n nhóm A thực hiện 8.924 bước và dừng ở epoch 77.

[SỐ LIỆU THỰC NGHIỆM: sources.json, training.csv, replay.json] AP50–95 SSDLite cuối lượt 15,20%, tốt nhất 16,64%. Chấm lại dự đoán PT và ONNX từ ZIP, sau đó chạy suy luận ONNX CPU riêng cho hai lượt A, mỗi lượt 198 ảnh. Số đếm và F1 đều khớp. AP50–95 ONNX SSDLite trên CPU lệch khoảng +0,000140 điểm phần trăm so với Colab, chưa xác định nguyên nhân. YOLO26n 320 khớp toàn bộ chỉ số. Không nạp checkpoint PT để chạy lại.

## Phạm vi và cách tái lập

Khóa 26.6.27 phát hiện configs/settings.yaml, src/tracking/tracker.py và src/tracking/verifier.py đã đổi sau khi tích hợp. Không thay khóa, không áp dụng bảng xếp hạng video 26.6.27. Công cụ riêng kiểm tra mã đo ảnh theo SHA256SUMS của 26.6.23, 24, 25 và 29, dùng bộ chấm 24 với cách đọc cột L1 của 29. Hai cờ ignore tạm của COCOeval trong GT SSDLite được kiểm tra đúng giá trị rồi bỏ trong bộ nhớ trước khi đối chiếu SHA-256 chuẩn như audit24.py:245–252. Không chỉnh nhãn.

Từ gốc dự án, dùng môi trường đánh giá có pycocotools, torch, torchvision, OpenCV, NumPy, PyYAML và ONNX Runtime. Cần v15_1_final_fit.zip đúng mã băm cùng sáu ZIP trong Downloads. Chọn thư mục đầu ra mới. Gói ZIP đo Pi được tạo cục bộ, Git bỏ qua ZIP.

~~~powershell
$dst="docs/reports/ssdlite_v15"
$inbox=Join-Path $HOME "Downloads"
$files=(Get-Content "$dst/sources.json" -Raw | ConvertFrom-Json).PSObject.Properties.Value | ForEach-Object { Join-Path $inbox $_.name }
$out="artifacts/runs/ssdlite_v15/recheck"
python -B "$dst/validate.py" @files --out "$out"
python -B "$dst/publish.py" "$out"
~~~

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Đã chạy kiểm tra nhanh 10 cấu hình trên máy phát triển. Tốc độ bộ phát hiện trên ảnh, tốc độ pipeline video, chất lượng cảnh báo và độ bền phần cứng cần được báo cáo riêng. Chưa đánh giá tập test.
