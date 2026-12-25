# 26.6.9 · Đối chứng phát hiện biển ở 320 × 320

[Bản Word](Doi_chung_320.docx) · [PDF](Doi_chung_320.pdf) · [Bảng A](valid_A.csv) · [Bảng B](valid_B.csv) · [Sáu lượt](runs.csv) · [Trạng thái triển khai](selection.json)

**YOLO26n có lợi thế về chất lượng phát hiện trên tập valid của v14_final.** SSDLite có tệp nhỏ hơn và suy luận nhanh hơn trong lần đo CPU này. Hệ thống hiện vẫn giữ mô hình demo. [Mốc 26.6.8](../muc_26_6_8/README.md) được giữ nguyên để truy vết. Hai lượt A còn thiếu tại mốc đó nay đã có kết quả ảnh.

| ONNX 320, 137 ảnh | YOLO26n | SSDLite320 MobileNetV3-Large |
|---|---:|---:|
| mAP50–95 | 35,82% | 18,38% |
| F1 trên ảnh | 71,10% | 52,04% |
| TP / FP / FN | 251 / 60 / 144 | 166 / 77 / 229 |
| Biển nhỏ tìm thấy | 19/89 | 3/89 |
| Ảnh âm có dự đoán sai | 3/9 | 4/9 |
| Trung vị / P95 lệnh ONNX (ms) | 11,67 / 15,73 | 10,82 / 14,05 |

## Căn cứ để bảo vệ

Ở cùng cỡ ảnh, YOLO26n tăng 17,45 điểm phần trăm mAP50–95 và 17,98 điểm phần trăm Recall biển nhỏ so với SSDLite. [Khoảng 95%](bootstrap_320_onnx.json) theo thứ tự đã đăng ký **SSDLite trừ YOLO26n** lần lượt là [−20,99 đến −14,14] và [−28,40 đến −7,21] điểm phần trăm. Tính trên số chưa làm tròn. Lấy mẫu ghép cặp theo 73 nhóm nguồn, seed 42. Đã kiểm tra 12 lần lấy mẫu bằng bộ chấm đầy đủ, sai số lớn nhất bằng 0. [Dữ liệu 2.000 lần](bootstrap_samples.json).

Hai lượt A có cùng ngân sách tối đa nhưng dừng ở epoch 32 và 70 sau 25 epoch không cải thiện. SSDLite chọn epoch 7, YOLO26n chọn epoch 45. Cả hai đã hoàn tất. Khác biệt về EMA, loss, NMS và cách chọn checkpoint giới hạn kết luận ở hai quy trình này. Một seed chưa phản ánh độ biến thiên khi huấn luyện lại. Chín ảnh âm chưa đủ để suy ra số cảnh báo sai mỗi ngày.

Khi trả lời hội đồng, có thể nói “Em ưu tiên khảo sát tiếp họ YOLO vì tìm thấy nhiều biển hơn, đặc biệt với nhóm biển nhỏ. Đổi lại, ở 320 px, trung vị suy luận trên CPU laptop cao hơn 0,85 ms. Cả hai còn bỏ sót nhiều biển nhỏ. Kết quả này chưa quyết định phiên bản YOLO nào phù hợp nhất với Pi 4.”

A_26n chỉ là đối chứng. B_26n học ở 960 với phép tăng cường khác. Bốn lượt B có kết quả video riêng. SSDLite chưa tích hợp vào ByteTrack và chưa chấm cảnh xe hoặc sáu video. Chưa có ba lượt Pi hợp lệ cho từng ứng viên. [Bộ chọn](../muc_26_3/decision.py) vẫn trả về giá trị rỗng. Không mở tập test để chọn mô hình.

## Kiểm chứng và tái lập

[Danh mục](manifest.json) ghi tên và mã băm sáu ZIP, nguồn đã khóa, dự đoán, mô hình và bảng CSV. Hai ZIP mới lần lượt có đuôi 172928Z (A_26n) và 172940Z (A_ssdlite). Chương trình chỉ đọc dữ liệu và mô hình ONNX trong ZIP, không chạy mã Python bên trong hoặc nạp checkpoint PT. Việc chấm lại PT dùng dự đoán đã lưu. Mã băm giúp truy vết, không xác thực độc lập phần cứng huấn luyện.

[Đo cục bộ](timing_320.json) dùng ONNX Runtime 1.30.0 CPU trên i5-10300H, batch 1, 2 luồng nội bộ. Đảo thứ tự hai mạng mỗi ảnh, làm nóng 10 lần rồi đo 137 ảnh mỗi mạng. Toàn bộ chỉ số tổng hợp của từng ONNX khớp kết quả Colab. Chỉ dùng lệnh chạy đồ thị để so độ trễ. Không quy đổi ra FPS video hoặc tốc độ Pi.

Từ thư mục gốc dự án, dùng Python có các thư viện của mục 26.4, gồm pycocotools 2.0.11. Thư mục mặc định chứa sáu ZIP là thư mục cha của dự án. Có thể truyền đường dẫn khác sau audit.py.

```powershell
$env:PYTHONPATH=(Resolve-Path 'artifacts/runs/verify_26_4_local').Path
$python='.venv-demo/Scripts/python.exe'
$d='docs/reports/muc_26_6_9'
& $python -B -X utf8 "$d/verify.py"
& $python -B -X utf8 "$d/audit.py"
& $python -B -X utf8 "$d/audit.py" --measure --bootstrap
```

Lệnh đầu kiểm tra các bảng Word, mã băm, số liệu, khoảng tin cậy và quyết định. Lệnh thứ hai chấm lại cả sáu ZIP bằng bộ kiểm tra 26.6.3. Lệnh cuối chạy thêm ONNX từ bộ v14_final.zip và bootstrap, lưu vào thư mục mới trong artifacts/runs. Thời gian có thể thay đổi theo tải máy. Các bảng trong phụ lục dùng số thứ tự cục bộ.