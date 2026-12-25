# 26.6.32 · Đánh giá mô hình kế thừa trên valid v15_1_final

[Báo cáo tương tác](index.html) · [Bảng để trích dẫn](results.md) · [Số liệu](scores.csv) · [Truy nguồn ảnh](lineage.csv) · [Kiểm chứng](verification.txt)

**Không xếp YOLO26n cũ cùng bốn ứng viên v15_1_final theo điểm trên 198 ảnh.** Có 149 ảnh valid trùng byte với train trong ZIP v13_clean lưu tại dự án. Khi bỏ cả các nhóm có liên hệ nguồn, còn 29 ảnh, 14 nhóm và 92 biển. Kết quả trên nhóm nhỏ này chưa xác lập mô hình tốt nhất. Giữ bản cũ làm mốc vận hành riêng. Chưa có bằng chứng từ phép đo này để kết luận v13_clean tốt hơn v15_1_final.

## 1. Nguồn dữ liệu

- [Hồ sơ 26.6.13](../muc_26_6_13/README.md) liên hệ lượt yolo26n_960 với v13_clean. models/best.onnx có SHA-256 bắt đầu 8c3b397d, khớp [mã băm checkpoint và ONNX](../muc_26_6_13/training.csv) và [mốc CPU](../muc_26_6_31/baseline/inputs.json). Thiếu mã băm ZIP tại thời điểm huấn luyện Colab. Mức trùng xác định được là giữa hai bộ tệp lưu trong dự án.
- [screen32.py](screen32.py) kiểm tra mã băm hai ZIP, 2.140 ảnh train cũ và 198 ảnh valid hiện tại, đối chiếu mã ảnh, nhãn, tệp nguồn, source_id, nhóm cảnh và giá trị trong manifest. Kiểm tra riêng train v15_1_final và valid v15_1_final không có giao theo SHA-256 ảnh hoặc mã nhóm trong [manifest](../muc_26_6_22_2/manifest.csv).
- Đã quét 423.720 cặp ảnh theo cả chiều gốc và lật ngang bằng tương quan chuẩn hóa ảnh xám 256 × 160, ngưỡng 0,85 kế thừa 26.6.13. Bổ sung liên kết tên họ ảnh, nhóm nguồn cũ và nhóm mở rộng. Khi một ảnh có liên hệ với train cũ, loại cả nhóm cảnh hiện tại khỏi phần chưa thấy liên hệ. Dấu hiệu tương đồng không chứng minh hai ảnh cùng camera. Không phát hiện liên hệ cũng không chứng minh độc lập.
- Không mở gói test hay reserve của v15_1_final. Trường prior_split trong lineage.csv mô tả lịch sử ảnh. 14 ảnh trong valid hiện nay từng mang nhãn phân tập test cũ. Đã đọc ảnh này từ valid của gói fit mới. Không chấm riêng tập test cũ.

| Phân tầng loại trừ nhau | Ảnh | Nhóm | Biển | Biển nhỏ | Ảnh âm |
|---|---:|---:|---:|---:|---:|
| Trùng SHA-256 với train cũ | 149 | 83 | 425 | 92 | 17 |
| Có liên hệ nguồn, không trùng byte | 20 | 11 | 81 | 7 | 0 |
| Chưa tìm thấy liên hệ với train cũ | 29 | 14 | 92 | 28 | 0 |
| Tổng | 198 | 108 | 598 | 127 | 17 |

Trong 20 ảnh có liên hệ, 19 ảnh trùng mã nguồn ảnh với train cũ. A02046.jpg được loại theo nhóm 92 cùng A02146.jpg. Trong 29 ảnh còn lại, 18 từng là valid cũ nên có thể liên quan việc chọn checkpoint. Cách lọc bổ sung chỉ giữ 11 ảnh (5 nhóm, 46 biển). Không gọi 11 ảnh này là tập kiểm thử độc lập. Các cách lọc 198, 49, 29 và 11 ảnh lồng nhau.

## 2. Cách đo

[infer32.py](infer32.py) chạy mới YOLO26n cũ trên 198 ảnh ở 640 và 960 px. Bốn bản mới dùng lại dự đoán CPU có SHA-256 khớp [lần chạy 26.6.29](../muc_26_6_29/group_b/replay.json). Giữ cùng đầu vào, tiền xử lý, giải mã, FP32, batch 1, ONNX Runtime CPU 4 luồng. Không dùng mô hình PT.

[score32.py](score32.py) chấm lại cả năm mô hình trên cùng danh sách ảnh ở từng cách lọc bằng [bộ chấm 26.6.24](../muc_26_6_24/reference24.py). AP50 và AP50–95 dùng COCOeval, pycocotools 2.0.11, ngưỡng đầu ra tối thiểu 0,001 và maxDets 1/10/100. Precision, recall và F1 dùng điểm từ 0,25, tối đa 300 dự đoán, ghép một-một theo điểm giảm dần với IoU từ 0,50. Biển nhỏ có cạnh ngắn dưới 16 px khi quy cạnh dài ảnh về 640 px ở cả hai cấu hình. Chỉ tiêu trên ảnh khác F1 cảnh báo video tại mục 26.6.30.

## 3. Diễn giải

- Trên toàn bộ 198 ảnh, YOLO26n cũ đạt F1 88,83% ở 640 và 91,18% ở 960. Trên 29 ảnh còn lại, F1 là 84,39% và 89,50%. Các phần khác nhau về cảnh, độ khó và tỷ trọng biển nhỏ. Không được quy toàn bộ thay đổi điểm cho việc trùng dữ liệu.
- Trên 29 ảnh ở 640 px, YOLO11n dẫn đầu F1 với 87,78%. YOLO26n mới nhận 18/28 biển nhỏ so với 14/28 của bản cũ. Ở 960 px, cả hai bản YOLO26n nhận đúng 81/92 biển. Bản cũ có 8 FP và bản mới có 9 FP. Trên 11 ảnh lọc thêm, YOLOv8n có F1 cao nhất ở 960 px, 88,66% so với 87,64% của bản cũ.
- [Bootstrap](bootstrap.csv) lấy mẫu có hoàn lại 14 nhóm nguồn 10.000 lần, seed 42. Mỗi lần chọn cùng nhóm cho cả năm mô hình, cộng TP/FP/FN rồi tính F1 và hiệu F1 cũ trừ mới. Cả tám khoảng phân vị 2,5–97,5% đều chứa 0. Không kết luận hai mô hình tương đương. Chỉ có 14 nhóm ước tính và mỗi cấu hình dùng một lần huấn luyện.
- Cả 17 ảnh âm đều nằm trong nhóm trùng. Vẫn đếm được hộp FP trên ảnh có biển, nhưng không ước lượng được tỷ lệ báo nhầm trên ảnh hoàn toàn không có biển sau lọc.

## 4. Tái kiểm tra

Dự đoán nén và Ground Truth ở [predictions](predictions/capture.json). [per_image.csv](per_image.csv) lưu các số đếm theo ảnh. [scoring.json](scoring.json) ghi hàm băm, ngưỡng và phiên bản thư viện. Lệnh kiểm tra từ thư mục dự án cần các tệp nguồn 26.6.13–31 và môi trường Python tương ứng.

```powershell
$a = "docs/reports/muc_26_6_32"
python -B -X utf8 "$a/verify32.py"
node "$a/check_ui.cjs"
```

Để chấm lại từ dự đoán có sẵn, chạy score32.py với pycocotools 2.0.11 rồi render32.py và hai lệnh trên. Muốn quét nguồn lại, chạy screen32.py trước khi chấm. Muốn chạy lại suy luận, tạo một bản sao thư mục báo cáo bên cạnh, bỏ qua thư mục predictions khi sao chép rồi chạy infer32.py trong bản sao. Công cụ từ chối ghi đè dự đoán gốc. Cần có gói pack_b và thư mục onnx2 ở artifacts/runs/audit_26_6_29 cho bước này.
