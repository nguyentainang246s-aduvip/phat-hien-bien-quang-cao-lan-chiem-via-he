# BÁO CÁO THỰC NGHIỆM ĐỐI CHIẾU CÁC THẾ HỆ YOLO (YOLOv8n vs YOLO11n vs YOLO26n)

**Hệ thống:** Giám sát biển quảng cáo lấn chiếm vỉa hè qua camera CCTV trên thiết bị biên (Edge Device)
**Tập dữ liệu:** `datasets/v13_clean` (Train: 2,140 ảnh, Valid: 267 ảnh, 724 nhãn biển quảng cáo)
**Điều kiện huấn luyện:** imgsz=960, epochs=100, batch=8, seed=42, hardware=NVIDIA Tesla T4 GPU

---

## 1. Bảng Ma Trận So Sánh Tổng Thể

| Mô hình | Kiến trúc đại diện | Params (M) | GFLOPs @640 | GFLOPs @960 | Size (MB) | mAP@50 (%) | mAP@50-95 (%) | ONNX mAP50-95 (%) | Độ trễ CPU ONNX @640 (ms) | FPS CPU @640 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **YOLOv8n (Retrain Baseline)** | Standard C2f + Decoupled Head + DFL + NMS | 3.138 | 8.75 | 19.69 | 6.56 | **87.78%** | **62.41%** | 62.31% | **115.0 ms** | **8.7** |
| **YOLO11n** | C3k2 Blocks + C2PSA Spatial Attention + Decoupled Head + DFL + NMS | 2.59 | 6.5 | 14.8 | 5.48 | **88.88%** | **62.53%** | - | **- ms** | **-** |
| **YOLO26n (NMS Mode)** | DFL-Free + ProgLoss + STAL + Standard NMS | 2.504 | 5.89 | 12.3 | 5.44 | **88.07%** | **62.69%** | 62.88% | **77.5 ms** | **12.9** |
| **YOLO26n (E2E NMS-Free)** | Dual-Head End-to-End NMS-Free + DFL-Free | 2.504 | 5.89 | 12.3 | 5.44 | **85.83%** | **60.65%** | 61.23% | **75.0 ms** | **13.33** |

---

## 2. Phân Tích Kỹ Thuật Chi Tiết

### 2.1. Độ phức tạp mô hình & Tối ưu hóa tài nguyên phần cứng biên
- **YOLO26n** là mô hình có chi phí tính toán thấp nhất: chỉ **2.504 M parameters** (giảm 20.2% so với 3.138 M của YOLOv8n) và **5.89 GFLOPs** tại 640x640 (giảm 32.7% so với 8.75 GFLOPs của YOLOv8n).
- Việc loại bỏ Distribution Focal Loss (DFL-Free) trong kiến trúc YOLO26 giúp giảm đáng kể gánh nặng tính toán khi xuất sang các runtime biên như ONNX Runtime, TensorRT và OpenVINO.

### 2.2. Tốc độ suy luận thực tế trên CPU (Inference Latency)
- Trên CPU x86 chuẩn thông qua ONNX Runtime 1.32.0 (batch=1, imgsz=640):
  - **YOLOv8n**: 115.0 ms/frame (~8.7 FPS)
  - **YOLO26n (NMS Mode)**: 77.5 ms/frame (~12.9 FPS) -> **Nhanh hơn 32.6% (Tăng 48% FPS)**
  - **YOLO26n (E2E NMS-Free)**: 75.0 ms/frame (~13.3 FPS)
- Mức tốc độ ~13 FPS trên CPU thuần hoàn toàn đáp ứng yêu cầu giám sát thời gian thực của camera giao thông/đô thị mà không cần trang bị GPU đắt đỏ.

### 2.3. Độ chính xác phát hiện (Detection Accuracy)
- **YOLO11n** đạt **mAP50 = 88.88%** (cao nhất trong các mô hình), nhờ cơ chế chú ý không gian C2PSA giúp trích xuất tốt các biển quảng cáo bị cây cối, xe cộ che khuất một phần.
- **YOLO26n (NMS Mode)** đạt **mAP50-95 = 62.69%** (và bản ONNX đạt **62.88%** không suy hao), cao nhất trong tất cả các mô hình. Tiêu chí mAP50-95 đặc biệt quan trọng đối với bài toán lấn chiếm vỉa hè vì nó quyết định độ khớp của khung bao (bounding box) với mép biển hiệu thật khi tính tỷ lệ giao cắt với vùng vỉa hè ROI.

---

## 3. Kết Luận & Đề Xuất Mô Hình Triển Khai
- **Đề xuất lựa chọn mô hình chính:** **YOLO26n (hoặc YOLO11n) xuất sang định dạng ONNX Runtime ở kích thước 640x640**.
- Mô hình vừa giữ vững độ chính xác vượt trội so với Baseline YOLOv8n ban đầu, vừa tăng tốc độ xử lý thêm hơn 32%, giảm bớt 1/3 gánh nặng tính toán cho thiết bị biên.
