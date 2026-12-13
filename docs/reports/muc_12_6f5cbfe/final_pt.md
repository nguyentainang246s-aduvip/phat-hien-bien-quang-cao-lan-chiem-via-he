# CHƯƠNG 7: THỰC NGHIỆM VÀ ĐÁNH GIÁ KẾT QUẢ HỆ THỐNG

## 7.1. Môi trường thực nghiệm và Cấu hình phần cứng

Môi trường, mô hình và nguồn đầu vào của lượt đo được ghi trong bảng dưới đây.

| Thông số | Chi tiết cấu hình |
| :--- | :--- |
| **Hệ điều hành** | Windows 11 (AMD64) |
| **Môi trường runtime** | Python 3.12.10 (64-bit) |
| **Bộ xử lý (CPU)** | Intel(R) Core(TM) i5-10300H CPU @ 2.50GHz |
| **Bộ nhớ RAM** | 15.8 GB |
| **Thiết bị xử lý (Device)** | CPU: Intel(R) Core(TM) i5-10300H CPU @ 2.50GHz |
| **Mô hình và runtime** | `models/best.pt` · PyTorch 2.14.0 · cpu |
| **Tham số đo** | imgsz=640, frame_skip=0, conf cấu hình=0.25, kích hoạt trong/ngoài ROI=0.22/0.45, overlap=0.3 |
| **ByteTrack** | `configs/bytetrack_custom.yaml` |
| **Nguồn dữ liệu thực nghiệm** | data/videos/video test.mp4 (1280x720, FPS gốc: 24.0) |
| **Nguồn gốc** | Video mô phỏng góc nhìn CCTV bằng AI |
| **Số lượng khung hình đánh giá** | 100 frames |

---

## 7.2. Thông lượng và độ trễ của vòng xử lý

Mỗi khung được suy luận một lần. Bảng tách thời gian đọc, nhận diện và bám vết, kiểm tra không gian, xác minh thời gian và vẽ ROI.

### Bảng 7.1. Phân rã độ trễ từng thành phần (Latency Breakdown)

| STT | Thành phần chức năng | Thời gian trung bình (ms) | Tỷ trọng (%) | Ghi chú kỹ thuật |
| :---: | :--- | :---: | :---: | :--- |
| 1 | **Đọc khung hình (Camera Ingestion)** | 1.98 ms | 4.1% | Đọc khung từ StreamReader |
| 2 | **AI Object Detection + ByteTrack** | **43.62 ms** | **89.3%** | **YOLO26n E2E + gán định danh track_id** |
| 3 | **Phán quyết hình học (Spatial Check)** | 0.81 ms | 1.7% | Tọa độ chân $P_{base} \in ROI$ & Overlap |
| 4 | **Bộ lọc thời gian (Temporal Verifier)** | 0.48 ms | 1.0% | Ngưỡng 3s quan sát |
| 5 | **Vẽ & Trực quan hóa (Rendering)** | 1.95 ms | 4.0% | Vẽ lớp phủ ROI |
| **—** | **TỔNG THỜI GIAN ĐẦU-CUỐI (E2E Latency)** | **48.84 ms** | **100%** | **Độ lệch chuẩn: ±9.43 ms** |

### Bảng 7.2. Tốc độ khung hình (Throughput FPS)

| Chỉ số | Kết quả | Cách tính |
| :--- | :---: | :--- |
| **FPS trung bình** | **20.5 FPS** | 1.000 chia độ trễ trung bình (ms) |
| **FPS thấp nhất** | 10.3 FPS | Theo khung có độ trễ lớn nhất |
| **FPS cao nhất** | 25.7 FPS | Theo khung có độ trễ nhỏ nhất |

Đây là thông lượng trong điều kiện đo trên. Chưa đo độ trễ mạng, thời gian ghi hồ sơ hoặc độ ổn định 24/7.

## 7.3. Từ lượt thỏa điều kiện không gian đến sự kiện mới

Trong cùng lượt chạy, một đối tượng có thể thỏa điều kiện không gian trên nhiều khung.
Bộ xác minh dùng ngưỡng 3s quan sát, tỷ lệ hiện diện tối thiểu 75%,
giới hạn khoảng cách quan sát 1.5 s và thời gian chờ 60 s.

| Đại lượng | Số đếm |
| :--- | ---: |
| Lượt hộp thỏa điều kiện không gian theo khung | 439 |
| Sự kiện mới do bộ xác minh phát ra | 4 |

Chênh lệch số đếm so với lượt thỏa điều kiện không gian là 99.1%.
Hai đại lượng có đơn vị đếm khác nhau. Phép đo không ghi hồ sơ vào SQLite và không đối chiếu nhãn.
Không dùng tỷ lệ này để kết luận mức giảm báo sai hoặc thời gian làm việc của cán bộ.
Để tính FP theo đối tượng, dùng báo cáo đánh giá trên video có nhãn.
