# CHƯƠNG 7: THỰC NGHIỆM VÀ ĐÁNH GIÁ KẾT QUẢ HỆ THỐNG

## 7.1. Môi trường thực nghiệm và Cấu hình phần cứng

Hệ thống được kiểm thử và đánh giá hiệu năng thực tế trên môi trường máy tính với cấu hình như sau:

| Thông số | Chi tiết cấu hình |
| :--- | :--- |
| **Hệ điều hành** | Windows 11 (AMD64) |
| **Môi trường runtime** | Python 3.12.10 (64-bit) |
| **Bộ xử lý (CPU)** | Intel(R) Core(TM) i5-10300H CPU @ 2.50GHz |
| **Bộ nhớ RAM** | 15.8 GB |
| **Thiết bị xử lý (Device)** | CPU: Intel(R) Core(TM) i5-10300H CPU @ 2.50GHz |
| **Nguồn dữ liệu thực nghiệm** | data/videos\video test.mp4 (1280x720, FPS gốc: 24.0) |
| **Số lượng khung hình đánh giá** | 100 frames |

---

## 7.2. Kết quả đo đạc tốc độ xử lý và Độ trễ thời gian thực

Để chứng minh hệ thống đáp ứng tiêu chuẩn giám sát thời gian thực (Real-time Surveillance) trên luồng camera CCTV, thời gian xử lý của từng module trong pipeline đã được đo đạc chính xác qua từng khung hình:

### Bảng 7.1. Phân rã độ trễ từng thành phần (Latency Breakdown)

| STT | Thành phần chức năng | Thời gian trung bình (ms) | Tỷ trọng (%) | Ghi chú kỹ thuật |
| :---: | :--- | :---: | :---: | :--- |
| 1 | **Đọc khung hình (Camera Ingestion)** | 2.45 ms | 4.7% | StreamReader xử lý buffer flush |
| 2 | **AI Object Detection + ByteTrack** | **44.71 ms** | **85.5%** | **YOLO26n E2E + gán định danh track_id** |
| 3 | **Phán quyết hình học (Spatial Check)** | 2.21 ms | 4.2% | Tọa độ chân $P_{base} \in ROI$ & Overlap |
| 4 | **Bộ lọc thời gian (Temporal Verifier)** | 0.78 ms | 1.5% | Máy trạng thái 3 cấp độ (20 frames / 3.0s) |
| 5 | **Vẽ & Trực quan hóa (Rendering)** | 2.14 ms | 4.1% | Lớp phủ đa giác bán trong suốt + HUD |
| **—** | **TỔNG THỜI GIAN ĐẦU-CUỐI (E2E Latency)** | **52.29 ms** | **100%** | **Độ lệch chuẩn: ±8.44 ms** |

### Bảng 7.2. Tốc độ khung hình (Throughput FPS)

| Chỉ số FPS | Giá trị đạt được | Tiêu chuẩn đánh giá |
| :--- | :---: | :--- |
| **FPS Trung bình (Average FPS)** | **19.1 FPS** | Đạt chuẩn xử lý thời gian thực (>= 15 FPS) |
| **FPS Thấp nhất (Worst Case FPS)** | 10.2 FPS | Khung hình có mật độ vật thể phức tạp |
| **FPS Cao nhất (Peak FPS)** | 22.0 FPS | Khung hình ổn định |

> **Nhận xét chuyên môn:** 
> - Module **AI YOLO26n + ByteTrack** chiếm tỷ trọng tải tính toán lớn nhất (85.5%).
> - Thuật toán phán quyết hình học và bộ lọc thời gian do tác giả thiết kế hoạt động cực kỳ nhẹ (2.99 ms, chiếm < 5% tổng độ trễ), hầu như không làm giảm hiệu năng chung của hệ thống.
> - Tốc độ đạt **19.1 FPS** khẳng định hệ thống hoàn toàn vận hành mượt mà trên camera CCTV thực tế mà không gây trễ luồng (Zero Latency Accumulation).

---

## 7.3. Nghiên cứu bóc tách (Ablation Study) — Vai trò của Bộ lọc thời gian (Temporal Verification)

Để làm rõ đóng góp khoa học của giải pháp kiểm định thời gian nhiều khung hình, thực nghiệm so sánh hai kịch bản đã được thực hiện:
1. **Kịch bản cơ sở (Baseline - Không có Temporal Verifier):** Phán quyết vi phạm tức thời theo từng khung hình độc lập (Single-frame).
2. **Kịch bản đề xuất (Proposed System):** Tích hợp máy trạng thái xác thực 20 khung hình (3.0s) và cơ chế làm nguội (Cooldown 60.0s).

### Bảng 7.3. Kết quả so sánh khả năng giảm thiểu và loại trừ báo động giả

| Kịch bản đánh giá | Tổng số cảnh báo sinh ra | Số vụ vi phạm chốt lưu DB | Tỷ lệ giảm báo giả/spam |
| :--- | :---: | :---: | :---: |
| **Baseline (Từng frame đơn lẻ)** | 339 cảnh báo | 339 (bị spam liên tục mỗi frame) | 0% |
| **Proposed (Bộ lọc 20 frames + Cooldown)** | 3 sự kiện | 3 sự kiện | **99.1%** |

> **Kết luận:**
> Nhờ có bộ xác minh thời gian (Temporal Verifier), hệ thống đã loại bỏ được **99.1%** số lượng cảnh báo trùng lặp và các trường hợp người đi bộ mang biển hiệu ngang qua vỉa hè trong chốc lát, giảm đáng kể tình trạng tràn ngập dữ liệu (Alert Fatigue) cho trung tâm chỉ huy đô thị.
