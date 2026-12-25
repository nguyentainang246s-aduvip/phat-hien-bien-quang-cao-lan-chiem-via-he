# 26.6.4 · So sánh bốn mô hình ONNX ở 640 px bằng bootstrap ghép cặp

**YOLO26n đạt mAP50–95 cao nhất trên valid, nhưng chưa đủ bằng chứng để xếp trên YOLOv8n hoặc YOLO11n.** Khoảng tin cậy 95% của chênh lệch mAP chỉ loại trừ 0 ở hai cặp, YOLOv8n so với YOLO12n và YOLO26n so với YOLO12n. Với Recall biển nhỏ, cả sáu khoảng đều chứa 0.

[Bảng chi tiết CSV](ci95_B.csv) · [Biểu đồ SVG cho Word](ci95_B.svg) · [Bốn lượt huấn luyện](../muc_26_6_3/ket_qua_B_20261222/README.md) · [Giao thức 26.3, mục 4](../muc_26_3/README.md)

## Dữ liệu và cách đo

[Số liệu thực nghiệm từ valid_B.csv](../muc_26_6_3/ket_qua_B_20261222/valid_B.csv) và các tệp dự đoán valid_640_onnx.json gốc. Tập valid của v14_final có 137 ảnh, 395 khung biển và 89 biển nhỏ. Biển nhỏ có cạnh ngắn dưới 16 px khi quy về cỡ tham chiếu 640. Recall biển nhỏ dùng ngưỡng điểm 0,25 và IoU 0,50. mAP50–95 dùng COCOeval trên một lớp.

| Mô hình | mAP50–95 | Biển nhỏ phát hiện | Recall biển nhỏ |
|---|---:|---:|---:|
| YOLOv8n | 54,37% | 46/89 | 51,69% |
| YOLO11n | 53,72% | 48/89 | 53,93% |
| YOLO12n | 51,71% | 43/89 | 48,31% |
| YOLO26n | 55,47% | 46/89 | 51,69% |

Mỗi lần lấy 73 nhóm nguồn có hoàn lại, giữ tất cả ảnh và nhãn trong nhóm. Các bản sao của cùng ảnh có ID riêng. Bốn mô hình dùng chung thứ tự nhóm đã chọn. Cách ghép cặp này giúp so sánh các mô hình trên cùng cảnh, đồng thời giữ các ảnh chung nguồn đi cùng nhau. Seed 42, 2.000 lần lấy mẫu. Số ảnh dao động từ 103 đến 169, số biển nhỏ từ 49 đến 151 do kích thước nhóm khác nhau. Cả 12 phép so sánh đều có đủ 2.000 kết quả hợp lệ.

## Chênh lệch và khoảng tin cậy

Đơn vị là **điểm phần trăm**. Mỗi ô ghi chênh lệch quan sát trên valid gốc, tiếp theo là khoảng 95% từ phân vị 2,5% và 97,5% của chênh lệch ghép cặp. Hiệu được tính trên số chưa làm tròn, lấy mô hình đứng trước trừ mô hình đứng sau. Dấu âm có lợi cho mô hình đứng sau.

| Cặp so sánh | Δ mAP50–95 [cận dưới đến cận trên] | Δ Recall biển nhỏ [cận dưới đến cận trên] |
|---|---:|---:|
| YOLOv8n − YOLO11n | +0,65 [−2,00 đến +2,85] | −2,25 [−10,10 đến +5,56] |
| YOLOv8n − YOLO12n | **+2,65 [+0,65 đến +4,50]** | +3,37 [−3,80 đến +11,01] |
| YOLOv8n − YOLO26n | −1,10 [−3,53 đến +1,18] | 0,00 [−8,05 đến +9,09] |
| YOLO11n − YOLO12n | +2,01 [−0,13 đến +4,51] | +5,62 [−2,57 đến +15,38] |
| YOLO11n − YOLO26n | −1,75 [−4,30 đến +1,09] | +2,25 [−5,00 đến +10,71] |
| YOLO12n − YOLO26n | **−3,76 [−6,26 đến −1,10]** | −3,37 [−10,47 đến +3,90] |

![Chênh lệch mAP và Recall biển nhỏ cùng khoảng tin cậy 95%](ci95_B.png)

## Diễn giải cho báo cáo

Ở kích thước 640 px, YOLO26n có mAP50–95 cao hơn YOLOv8n 1,10 điểm phần trăm. Khoảng tin cậy 95% của hiệu YOLO26n trừ YOLOv8n trải từ −1,18 đến +3,53 điểm, nên dữ liệu vẫn tương thích với cả hai hướng chênh lệch. YOLO11n phát hiện nhiều hơn YOLO26n hai trong số 89 biển nhỏ. Khoảng của chênh lệch Recall biển nhỏ là −5,00 đến +10,71 điểm. Vì vậy chưa thể khẳng định ưu thế ổn định của YOLO11n trong phát hiện biển nhỏ. Khoảng chứa 0 cũng chưa chứng minh hai mô hình tương đương.

**Giới hạn.** Đây là khoảng 95% riêng cho từng phép so sánh, chưa hiệu chỉnh cho nhiều phép so sánh đồng thời. Nhóm nguồn được ước tính từ dữ liệu hiện có. Kết quả phản ánh độ bất định khi lấy lại nhóm valid với các checkpoint đã chọn. Mỗi mô hình chỉ có một lượt train và valid từng dùng để chọn checkpoint. Các khoảng này không bao quát biến thiên giữa các seed huấn luyện hoặc hiệu quả trên camera thực địa. Cỡ 960 dùng cho xác nhận, nằm ngoài so sánh chính đã đăng ký. Chưa mở test, đo Pi 4, kiểm tra F1 cảnh báo video hoặc thay mô hình demo.

## Kiểm tra và tái lập

- [Mã băm, nguồn và tham số](manifest.json) liên kết bốn tệp ZIP, mốc giao thức và bộ chấm đã dùng. YOLO12n dùng bản 162428Z. Các tệp ZIP được đọc trực tiếp, không chạy mã từ tệp tải về.
- [2.000 mẫu](bootstrap_samples.json) lưu điểm theo từng mô hình. [12 khoảng tin cậy](bootstrap_640_onnx.json) dùng thang 0–1. Bảng CSV dùng điểm phần trăm.
- [Chương trình tính](bootstrap_B.py) lưu tạm kết quả ghép hộp từng ảnh và tính lại đường precision–recall trên mỗi mẫu bằng COCOeval. So sánh trực tiếp 12 mẫu với grouped_sample và metrics của [bộ chấm 26.4](../muc_26_4/scoring26.py). [Chương trình kiểm tra](verify.py) đối chiếu thêm 6 mẫu khác, tính lại các phân vị bằng statistics.quantiles và kiểm tra mã băm. Sai lệch lớn nhất của hai chỉ số trên 18 mẫu đối chiếu là 0. Cả 12 khoảng và số mẫu hợp lệ đều khớp.
- Dùng môi trường Python của dự án với NumPy 2.5.3, pycocotools 2.0.11 và các thư viện của scoring26.py. Từ thư mục dự án, truyền đường dẫn chứa bốn ZIP gốc. Lệnh đầu tính lại tệp kết quả tại thư mục này. Chỉ chạy lệnh thứ hai nếu muốn kiểm tra mà không ghi lại số liệu.

```powershell
$py = '.venv-demo/Scripts/python.exe'
& $py -B -X utf8 docs/reports/muc_26_6_4/bootstrap_B.py "$HOME/Downloads"
& $py -B -X utf8 docs/reports/muc_26_6_4/verify.py "$HOME/Downloads"
```

