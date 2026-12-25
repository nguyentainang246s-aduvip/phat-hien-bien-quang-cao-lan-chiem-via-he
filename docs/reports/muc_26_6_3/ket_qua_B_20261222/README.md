# Kiểm chứng bốn lượt YOLO nhóm B trên v14_final

**Cả bốn lượt đủ hồ sơ.** Bản YOLO12n dùng ZIP có mốc 162428Z, đủ dự đoán 640 và 960. Đã kiểm CRC bốn ZIP, đối chiếu mã băm tệp theo [bộ kiểm tra 26.6.3](../review.py) và chấm lại 16 tổ hợp từ dự đoán gốc. Kết quả khớp cả metrics.json và các CSV của Colab với dung sai tuyệt đối 10⁻¹⁰. Đây là báo cáo riêng nhóm B. Chưa đánh giá test, video hoặc Pi 4.

## Nhật ký huấn luyện

Cấu hình chung ghi nhận Tesla T4, ảnh train 960, batch 8, seed 42, AdamW, AMP. Bốn tệp args.yaml ghi thiết bị 0, tương ứng cuda:0 trong yêu cầu. Không thấy khác biệt khác trong các tham số được đối chiếu ngoài đường dẫn. Chuỗi AP nội bộ khớp với results.csv, mọi giá trị số hữu hạn. Mỗi lượt kết thúc đúng 25 epoch sau mốc tốt nhất, phù hợp patience 25. Thời gian lấy từ elapsed_gpu_session_s. VRAM là đỉnh cấp phát PyTorch.

| Mã | Epoch tốt nhất / đã chạy | Bước cập nhật | Phút | VRAM đỉnh (MiB) |
|---|---:|---:|---:|---:|
| B_v8n | 60/85 | 10958 | 48.33 | 2112 |
| B_11n | 69/94 | 12117 | 56.42 | 2482 |
| B_12n | 73/98 | 12633 | 78.91 | 4397 |
| B_26n | 67/92 | 11858 | 66.35 | 2743 |

## Kết quả ONNX từ dự đoán gốc

Tập valid có 137 ảnh, 395 khung biển, 89 biển nhỏ và 9 ảnh âm. AP là mAP50–95 một lớp theo COCOeval. Các chỉ số tại điểm vận hành dùng ngưỡng điểm 0,25 và IoU 0,50. Cột cuối đếm ảnh âm có ít nhất một báo nhầm. Các tỷ lệ trong bảng tính theo phần trăm.

| Cỡ | Mã | AP | AP50 | Precision | Recall | F1 | TP / FP / FN | Bắt được biển nhỏ | Ảnh âm báo nhầm |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 640 | B_v8n | 54.37 | 85.46 | 88.60 | 78.73 | 83.38 | 311 / 40 / 84 | 46/89 | 2/9 |
| 640 | B_11n | 53.72 | 86.71 | 82.64 | 80.76 | 81.69 | 319 / 67 / 76 | 48/89 | 2/9 |
| 640 | B_12n | 51.71 | 84.16 | 83.87 | 78.99 | 81.36 | 312 / 60 / 83 | 43/89 | 3/9 |
| 640 | B_26n | 55.47 | 84.78 | 83.56 | 78.48 | 80.94 | 310 / 61 / 85 | 46/89 | 2/9 |
| 960 | B_v8n | 58.24 | 90.41 | 85.07 | 86.58 | 85.82 | 342 / 60 / 53 | 70/89 | 3/9 |
| 960 | B_11n | 59.92 | 91.62 | 83.61 | 89.11 | 86.27 | 352 / 69 / 43 | 73/89 | 4/9 |
| 960 | B_12n | 57.27 | 88.75 | 81.24 | 86.58 | 83.82 | 342 / 79 / 53 | 65/89 | 3/9 |
| 960 | B_26n | 60.01 | 89.28 | 83.50 | 84.56 | 84.03 | 334 / 66 / 61 | 64/89 | 1/9 |

Ở 640, YOLOv8n cho F1 cao nhất và ít FP nhất, YOLO11n bắt nhiều biển nhỏ nhất. Ở 960, YOLO11n đạt F1 và Recall biển nhỏ cao nhất. YOLO26n dẫn về AP ở cả hai cỡ. Tại 960, AP chỉ hơn YOLO11n khoảng 0,09 điểm phần trăm, trong khi phát hiện ít hơn 9 biển nhỏ. Chưa kiểm định chênh lệch theo nhóm nguồn. Số FP theo ảnh không thể quy đổi trực tiếp thành số hồ sơ cảnh báo sai.

## Kiểm tra chéo

- PT và ONNX đạt ngưỡng chuyển đổi ở cả 8 cặp. Chênh lệch AP lớn nhất 0.000006258 trên thang 0–1. Chênh lệch Recall biển nhỏ lớn nhất 0.000000000.
- Đã chạy lại 1.096 lượt ảnh trên CPU bằng ONNX Runtime 1.30.0, dùng đúng best.onnx trong mỗi ZIP, ảnh valid từ ZIP đã khóa và cách tiền xử lý, giải mã của mục 26.4. Số lượt ảnh khác số hộp ở ngưỡng 0,25 là 0/1.096. Chênh lệch AP tuyệt đối lớn nhất so với dự đoán gốc là 1.229924336e-07. Tệp onnx_cpu.csv ghi riêng số liệu cục bộ. PT được chấm lại từ dự đoán đã lưu, chưa suy luận lại từ best.pt.
- Giữ nguyên mô hình demo. Quyết định triển khai còn cần kiểm tra video, trường hợp xe che biển và hiệu năng thiết bị theo [giao thức 26.3](../../muc_26_3/README.md).

[16 dòng PT và ONNX](valid_B.csv) · [Nhật ký huấn luyện](runs_B.csv) · [Kết quả chạy lại ONNX](onnx_cpu.csv) · [Mã băm và đối chiếu](kiem_chung.json)
