# BÁO CÁO ĐÁNH GIÁ CHẤT LƯỢNG TOÀN HỆ THỐNG (SYSTEM-LEVEL METRICS)
## Giai đoạn: Tuần 9–11 | Mô hình: YOLOv8n (v13_clean) + ByteTrack + Temporal Verifier
### Số liệu lịch sử ngày 03/11/2026 trên ba clip AI có nhãn

---

> Chạy pipeline trên 720 khung hình mô phỏng, có vùng vỉa hè được vẽ cho từng clip. Các tên phố trong bản cũ chưa được xác minh và đã được bỏ.
> 
> **Phân biệt với Model-level Metrics:** mAP/Precision/Recall từ Ultralytics chỉ đo khả năng **phát hiện vật thể "biển hiệu"** trong ảnh tĩnh. Các chỉ số dưới đây đo khả năng **phán quyết đúng "LẤN CHIẾM VỈA HÈ" theo chuỗi thời gian** — bao gồm cả logic hình học chân đế tiếp đất, tỷ lệ đè vỉa hè, và bộ lọc thời gian loại bỏ người đi bộ/rung lắc.

### 1. Cấu hình thực nghiệm

| Thông số | Giá trị |
| :--- | :--- |
| **Nguồn dữ liệu đánh giá** | 3 clip tạo bằng AI từ ảnh theo khai báo của tác giả |
| **Tổng số frames kiểm thử** | 720 frames (30.0 giây) |
| **Tổng số đối tượng theo dõi** | 18 lượt đối tượng (Track IDs) — gồm 14 nhãn vi phạm (GT) và 2 biển hiệu hợp lệ (GT) |
| **Ngưỡng diện tích đè vỉa hè (Threshold)** | 30% |
| **Ngưỡng độ tin cậy AI Detector** | 25% (đồng bộ theo `configs/settings.yaml`) |
| **Thời gian xác nhận liên tục** | `confirm_seconds = 3.0s` (kèm bộ lọc đứng yên liên tục $\ge 2.0s$) |
| **Mô hình AI** | `models/best.onnx` (ONNX Runtime 1.30.0 CPU AVX2, `frame_skip = 2`) |

---

## 2. KẾT QUẢ ĐÁNH GIÁ CHẤT LƯỢNG TOÀN HỆ THỐNG (A/B COMPARISON)

| Chỉ số Đánh giá | Phiên bản B (Chính thức - Mở rộng ROI) | Phiên bản A (Baseline ROI) | Ý nghĩa thực nghiệm & Căn cứ đối chiếu |
| :--- | :---: | :---: | :--- |
| **True Positives (TP)** | **12** | **11** | Số nhãn vi phạm được phát hiện đúng |
| **False Positives (FP)** | **2** | **2** | Cảnh báo sai (Clip 3: Track #6 conf 59.6% và Track #7 conf 41.5% ngoài GT) |
| **False Negatives (FN)** | **2** | **3** | Bỏ sót (Clip 2: Track #23 và #33 ở xa, conf thấp < 40%, giữ `SUSPECTED`) |
| **True Negatives (TN)** | **2** | **2** | Số biển hiệu hợp lệ ngoài mép vỉa hè / gắn tường được phán quyết đúng |
| **System Precision** | **85.71%** | **84.62%** | Tỷ lệ cảnh báo của hệ thống là vi phạm theo nhãn: $\frac{TP}{TP + FP}$ |
| **System Recall** | **85.71%** | **78.57%** | Tỷ lệ vi phạm theo nhãn được phát hiện: $\frac{TP}{TP + FN}$ |
| **System F1-Score** | **85.71%** | **81.48%** | Điểm cân bằng điều hòa tối ưu sau toàn bộ chuỗi lọc |
| **Throughput bình quân** | **36.1 – 51.2 FPS** | **36.1 – 51.2 FPS** | Tốc độ thông lượng toàn pipeline trên CPU Intel Core i5 |

---

## 3. KẾT QUẢ TỪNG CLIP MÔ PHỎNG (PHIÊN BẢN B)

| Clip mô phỏng | Nhãn vi phạm (GT) | Phát hiện đúng (TP) | Báo sai (FP) | Bỏ sót (FN) | Precision | Recall |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Clip 1** (`video test.mp4`) | 4 vụ | 4 vụ | 0 vụ | 0 vụ | **100.0%** | **100.0%** |
| **Clip 2** (`videotesst2.mp4`) | 5 vụ | 3 vụ | 0 vụ | 2 vụ | **100.0%** | **60.00%** |
| **Clip 3** (`video test3.mp4`) | 5 vụ | 5 vụ | 2 vụ | 0 vụ | **71.43%** | **100.0%** |
| **TỔNG HỢP TOÀN HỆ THỐNG (Version B)** | **14 vụ** | **12 vụ** | **2 vụ** | **2 vụ** | **85.71%** | **85.71%** |

*Bản ngày 14/10/2026 ghi nhận TP=11/FN=3/FP=0 trên ROI cũ. Bảng trên thuộc lần đo 03/11 cùng [CSV lịch sử](ground_truth_events_cctv.csv). Xem [kết quả tháng 12](system_eval_results.json) cho lần đo sau.*
