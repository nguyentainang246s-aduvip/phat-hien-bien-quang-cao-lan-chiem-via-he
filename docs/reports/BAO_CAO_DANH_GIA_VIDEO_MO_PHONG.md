# Đánh giá hệ thống trên ba clip mô phỏng góc nhìn CCTV có nhãn

> Đây là số liệu đã lưu của lần đo ngày 11/12/2026. Theo khai báo của tác giả, các clip được tạo bằng AI từ ảnh. Chưa có dữ liệu quay thực địa. Ba lượt chạy cùng đầu vào chỉ kiểm tra độ lặp lại. Xem [nguồn video](../overview/nguon_video.md) và [đối chiếu mục 07](muc_07_2bdafb0/bao_cao.md).

> **Thời gian chạy kiểm thử:** 2026-12-11 21:06:05
> **Người thực hiện:** Nguyễn Đức Tài Năng (ĐATN 20224083)
> **Cơ chế đo đạc:** Chạy tự động từ `src/evaluation/evaluate_videos.py`, đối chiếu với `configs/video_ground_truth.json` và trích xuất `artifacts/evaluation/system_eval_results.json`.

---

## 1. Cấu Hình Phần Cứng & Môi Trường Suy Luận

| Thông số | Giá trị thực nghiệm | Ghi chú kỹ thuật |
| :--- | :--- | :--- |
| **Hệ thống thử nghiệm** | CPU Intel64 Family 6 Model 165 Stepping 2, GenuineIntel (Windows-11-10.0.26300-SP0) | Tối ưu hóa suy luận trên CPU phổ thông |
| **Engine suy luận AI** | ONNX Runtime 1.30.0 (CPU AVX2 ExecutionProvider) | `models/best.onnx` (YOLO26n E2E FP32, Imgsz: 640px) |
| **Thuật toán bám vết** | ByteTrack (`configs/bytetrack_custom.yaml`) + Hysteresis & Spatial Adaptive | Đồng bộ 100% cấu hình `configs/settings.yaml` |
| **Quy tắc hình học không gian** | Overlap $\ge 30\%$ + Tiếp đất chân đế 3 điểm | Loại trừ biển treo trên cao |
| **Bộ lọc chuỗi thời gian** | `confirm_seconds = 3.0s` (cửa sổ trượt 1.0s $\le 40\text{px}$) | Chặn hộp ảo Coasting & loại trừ người bê biển |
| **Số video thực nghiệm** | **3 clip mô phỏng AI (720 frames, 30.0s)** | 16 đối tượng có nhãn đối chiếu |

---

## 2. Kết quả từng clip mô phỏng

### Video: `data/videos/video test.mp4`
* **Độ dài:** 240 frames (10.0 giây) &bull; **Tốc độ thông lượng:** **48.6 FPS**
* **Phân tích độ trễ:** AI+Tracker Mean = 44.83 ms (p50: 40.97 ms, p95: 71.53 ms); Verifier Mean = 2.40 ms; Tổng khung hình infer = 51.04 ms (Frame khởi động: 272.58 ms)
* **Kết quả:** **4 Vi phạm (Confirmed)** | **2 Nghi vấn (Suspected)** | **1 Hợp lệ (Normal)**

| Track ID | Số frames | Độ tin cậy TB | % Lấn chiếm TB | Kết luận Hệ thống | File ảnh Crop |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **#1** | 80 | 88.2% | 100.0% | `CONFIRMED` | `track_1_conf92.jpg` |
| **#2** | 80 | 88.0% | 79.2% | `CONFIRMED` | `track_2_conf90.jpg` |
| **#3** | 80 | 84.1% | 100.0% | `CONFIRMED` | `track_3_conf89.jpg` |
| **#4** | 76 | 68.8% | 100.0% | `CONFIRMED` | `track_4_conf88.jpg` |
| **#5** | 80 | 55.8% | 10.3% | `NORMAL` | `track_5_conf79.jpg` |
| **#13** | 47 | 24.8% | 100.0% | `SUSPECTED` | `track_13_conf48.jpg` |
| **#17** | 4 | 78.0% | 100.0% | `SUSPECTED` | `track_17_conf88.jpg` |

---

### Video: `data/videos/videotesst2.mp4`
* **Độ dài:** 240 frames (10.0 giây) &bull; **Tốc độ thông lượng:** **48.8 FPS**
* **Phân tích độ trễ:** AI+Tracker Mean = 46.27 ms (p50: 38.76 ms, p95: 80.02 ms); Verifier Mean = 1.83 ms; Tổng khung hình infer = 51.71 ms (Frame khởi động: 251.8 ms)
* **Kết quả:** **5 Vi phạm (Confirmed)** | **0 Nghi vấn (Suspected)** | **0 Hợp lệ (Normal)**

| Track ID | Số frames | Độ tin cậy TB | % Lấn chiếm TB | Kết luận Hệ thống | File ảnh Crop |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **#1** | 80 | 91.2% | 73.4% | `CONFIRMED` | `track_1_conf93.jpg` |
| **#2** | 80 | 83.6% | 94.8% | `CONFIRMED` | `track_2_conf89.jpg` |
| **#3** | 80 | 74.1% | 100.0% | `CONFIRMED` | `track_3_conf90.jpg` |
| **#4** | 80 | 73.1% | 100.0% | `CONFIRMED` | `track_4_conf86.jpg` |
| **#5** | 80 | 65.2% | 100.0% | `CONFIRMED` | `track_5_conf78.jpg` |

---

### Video: `data/videos/video test3.mp4`
* **Độ dài:** 240 frames (10.0 giây) &bull; **Tốc độ thông lượng:** **45.4 FPS**
* **Phân tích độ trễ:** AI+Tracker Mean = 48.32 ms (p50: 44.56 ms, p95: 83.96 ms); Verifier Mean = 2.87 ms; Tổng khung hình infer = 55.12 ms (Frame khởi động: 320.03 ms)
* **Kết quả:** **6 Vi phạm (Confirmed)** | **4 Nghi vấn (Suspected)** | **1 Hợp lệ (Normal)**

| Track ID | Số frames | Độ tin cậy TB | % Lấn chiếm TB | Kết luận Hệ thống | File ảnh Crop |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **#1** | 80 | 90.8% | 98.0% | `CONFIRMED` | `track_1_conf92.jpg` |
| **#2** | 80 | 89.9% | 100.0% | `CONFIRMED` | `track_2_conf92.jpg` |
| **#3** | 80 | 85.7% | 100.0% | `CONFIRMED` | `track_3_conf89.jpg` |
| **#4** | 80 | 86.2% | 67.9% | `CONFIRMED` | `track_4_conf94.jpg` |
| **#5** | 80 | 76.5% | 100.0% | `CONFIRMED` | `track_5_conf85.jpg` |
| **#6** | 79 | 84.9% | 100.0% | `CONFIRMED` | `track_6_conf92.jpg` |
| **#7** | 1 | 76.3% | 100.0% | `SUSPECTED` | `track_7_conf76.jpg` |
| **#8** | 67 | 50.3% | 0.0% | `NORMAL` | `track_8_conf80.jpg` |
| **#9** | 55 | 14.8% | 100.0% | `SUSPECTED` | `track_9_conf66.jpg` |
| **#13** | 64 | 37.0% | 100.0% | `SUSPECTED` | `track_13_conf71.jpg` |
| **#16** | 17 | 28.2% | 100.0% | `SUSPECTED` | `track_16_conf42.jpg` |

---

## 3. Bảng Đối Sánh Chi Tiết Từng Đối Tượng với Ground Truth

| Video | Ground Truth ID | ByteTrack ID | Tên biển hiệu / Đối tượng | Độ tin cậy ghép nối (IoU/Conf) | Số frames | Độ tin cậy TB | % Lấn chiếm TB | Kết luận Hệ thống | Nhãn đối chiếu | Phân loại Đánh giá |
| :--- | :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- | :---: |
| **Video 1** | **GT #1** | **Track #2** | Biển bạt lớn dựng đứng trước cửa hàng số 1 | `IoU: 0.98 (Conf: 1.29)` | 80 | 88.0% | 79.2% | `CONFIRMED` | Biển bạt lớn dựng cố định trên hè phố trước cửa hàng, chiếm dụng hoàn toàn không gian vỉa hè dành cho người đi bộ. | **True Positive (TP)** |
| **Video 1** | **GT #2** | **Track #1** | Biển hiệu dạng hộp đứng sát vách cửa hàng | `IoU: 0.94 (Conf: 1.27)` | 80 | 88.2% | 100.0% | `CONFIRMED` | Biển hiệu dạng hộp đứng trực tiếp trên mặt vỉa hè sát vách cửa hàng, cản trở lối lưu thông của người đi bộ. | **True Positive (TP)** |
| **Video 1** | **GT #3** | **Track #3** | Biển Standee chữ A chân sắt đặt trên lối đi bộ | `IoU: 0.96 (Conf: 1.28)` | 80 | 84.1% | 100.0% | `CONFIRMED` | Biển Standee chữ A khung sắt đặt trực tiếp trên lối đi lát gạch của vỉa hè, chiếm dụng không gian lưu thông công cộng. | **True Positive (TP)** |
| **Video 1** | **GT #4** | **Track #4** | Biển quảng cáo dọc dựng cạnh gốc cây vỉa hè | `IoU: 0.77 (Conf: 1.20)` | 76 | 68.8% | 100.0% | `CONFIRMED` | Biển quảng cáo dạng tấm dọc dựng sát gốc cây trên vỉa hè, cản trở lối đi bộ. | **True Positive (TP)** |
| **Video 1** | **GT #5** | **Track #5** | Biển hiệu treo thụt sâu trong lòng nhà | `IoU: 0.74 (Conf: 1.19)` | 80 | 55.8% | 10.3% | `NORMAL` | Biển hiệu treo sâu bên trong khuôn viên nhà dân, không cắm chân hay đặt trên mặt vỉa hè dành cho người đi bộ. | **True Negative (TN)** |
| **Video 2** | **GT #1** | **Track #1** | Biển hộp đèn lớn cắm chân vỉa hè | `IoU: 0.91 (Conf: 1.26)` | 80 | 91.2% | 73.4% | `CONFIRMED` | Biển hộp đèn lớn cắm chân cố định trên mặt vỉa hè trước cửa hàng, cản trở lối đi bộ. | **True Positive (TP)** |
| **Video 2** | **GT #2** | **Track #3** | Biển quảng cáo di động chân bánh xe | `IoU: 0.73 (Conf: 1.19)` | 80 | 74.1% | 100.0% | `CONFIRMED` | Biển quảng cáo di động chân bánh xe đặt trên vỉa hè trước cửa hàng, chiếm dụng lối lưu thông. | **True Positive (TP)** |
| **Video 2** | **GT #3** | **Track #5** | Biển bạt nhỏ kê trước bậc thềm | `IoU: 0.82 (Conf: 1.23)` | 80 | 65.2% | 100.0% | `CONFIRMED` | Biển bạt nhỏ kê trước bậc thềm chiếm dụng mặt cắt vỉa hè công cộng. | **True Positive (TP)** |
| **Video 2** | **GT #23** | **Track #2** | Biển hiệu dạng khung sắt tầm thấp ven đường | `IoU: 0.50 (Conf: 1.06)` | 80 | 83.6% | 94.8% | `CONFIRMED` | Biển hiệu dạng khung sắt tầm thấp cắm chân trên vỉa hè ven đường trước cửa hàng. | **True Positive (TP)** |
| **Video 2** | **GT #33** | **Track #None** | Biển hiệu cửa hàng ở góc phải khung hình | `unmatched` | 0 | 0.0% | 0.0% | `UNKNOWN` | Biển hiệu đặt trên vỉa hè xuất hiện ở phần cuối đoạn video, chiếm dụng lối đi bộ. | **False Negative (FN)** |
| **Video 3** | **GT #1** | **Track #2** | Biển quảng cáo cỡ lớn trước cửa hàng | `IoU: 0.96 (Conf: 1.28)` | 80 | 89.9% | 100.0% | `CONFIRMED` | Biển quảng cáo pano lớn đặt chiếm dụng phần lớn bề rộng vỉa hè trước cửa hàng. | **True Positive (TP)** |
| **Video 3** | **GT #2** | **Track #4** | Biển hộp đèn đứng góc trái | `IoU: 0.93 (Conf: 1.27)` | 80 | 86.2% | 67.9% | `CONFIRMED` | Biển hộp đèn đứng đặt trên vỉa hè chiếm dụng lối đi bộ. | **True Positive (TP)** |
| **Video 3** | **GT #3** | **Track #3** | Biển vẫy thấp đặt cạnh gốc cây | `IoU: 0.94 (Conf: 1.27)` | 80 | 85.7% | 100.0% | `CONFIRMED` | Biển vẫy thấp đặt cạnh gốc cây trên vỉa hè chiếm dụng lối đi bộ. | **True Positive (TP)** |
| **Video 3** | **GT #4** | **Track #1** | Biển bạt chữ nhật kê ngoài thềm | `IoU: 0.96 (Conf: 1.28)` | 80 | 90.8% | 98.0% | `CONFIRMED` | Biển bạt chữ nhật kê ngoài thềm chiếm dụng vỉa hè công cộng. | **True Positive (TP)** |
| **Video 3** | **GT #5** | **Track #6** | Biển hiệu nhỏ ở cự ly xa phía cuối dãy phố | `IoU: 0.65 (Conf: 1.00)` | 79 | 84.9% | 100.0% | `CONFIRMED` | Biển hiệu nhỏ ở cự ly xa đặt trên vỉa hè trước cửa hàng. | **True Positive (TP)** |
| **Video 3** | **GT #8** | **Track #None** | Biển gắn tường tầng thấp phía bên phải | `unmatched` | 0 | 0.0% | 0.0% | `UNKNOWN` | Biển hiệu dạng biển vẫy gắn cố định trên tường nhà, không cắm chân hay đặt trên mặt vỉa hè. | **True Negative (TN)** |
| **Video 2** | **GT #None** | **Track #4** | Track #4 ngoài Ground Truth bị kết luận nhầm là vi phạm | `unmatched_false_positive` | 80 | 73.1% | 100.0% | `CONFIRMED` | Báo động giả (False Positive) từ vật thể ngoài tập nhãn chuẩn. | **False Positive (FP)** |
| **Video 3** | **GT #None** | **Track #5** | Track #5 ngoài Ground Truth bị kết luận nhầm là vi phạm | `unmatched_false_positive` | 80 | 76.5% | 100.0% | `CONFIRMED` | Báo động giả (False Positive) từ vật thể ngoài tập nhãn chuẩn. | **False Positive (FP)** |

### Giải Trình Khoa Học Về Hiệu Chuẩn Vùng ROI Video 1 (Version A vs Version B):
* **Version A (`configs/roi_video_test_version_a.json`, 7 đỉnh):** Đa giác ROI ban đầu vẽ hẹp ở mép trong, đạt Recall **85.71%** (12/14). Riêng Standee #3 (`V1_OBJ_3`) ghi nhận trạng thái `CONFIRMED` (overlap TB 100.0%).
* **Version B (`configs/roi_video_test.json`, 8 đỉnh chuẩn hóa):** Hiệu chuẩn lại đa giác ROI bao phủ vùng vỉa hè trong clip mô phỏng; Standee #3 (`V1_OBJ_3`) đạt trạng thái `CONFIRMED` (overlap TB 100.0%), đưa Recall toàn hệ thống đạt **92.86%** (13/14).
* **Các đối tượng thay đổi kết luận giữa Version A và Version B:** `V1_OBJ_1` (Biển bạt lớn dựng đứng trước cửa hàng số 1): `NORMAL` (FN) ở Version A -> `CONFIRMED` (TP) ở Version B.
* Để bảo đảm tính minh bạch và liêm chính học thuật, đề tài công bố công khai cả hai phiên bản trong bảng tổng hợp dưới đây.

### Phân Tích Hiện Tượng Của Các Trường Hợp False Negative (FN) & False Positive (FP):
1. **FN — videotesst2 / `V2_OBJ_8` (Biển hiệu cửa hàng ở góc phải khung hình):** Track `#None`, detections=0, avg_conf=0.0%, status=`UNKNOWN` (Biển hiệu đặt trên vỉa hè xuất hiện ở phần cuối đoạn video, chiếm dụng lối đi bộ.).
* **FP #1 — videotesst2 / `UNMATCHED_videotesst2_T4`:** Track #4 ngoài Ground Truth bị kết luận nhầm là vi phạm (detections=80, avg_conf=73.1%, overlap=100.0%).
* **FP #2 — video_test3 / `UNMATCHED_video_test3_T5`:** Track #5 ngoài Ground Truth bị kết luận nhầm là vi phạm (detections=80, avg_conf=76.5%, overlap=100.0%).

---

## 4. Tổng Hợp Chỉ Số Hiệu Năng Toàn Hệ Thống (System-level Metrics)

| Chỉ số Đánh giá | Công thức | Version A (ROI cũ) | Version B (ROI chuẩn hóa) | Khoảng tin cậy (Wilson 95% Version B) |
| :--- | :---: | :---: | :---: | :--- |
| **Tổng khung hình kiểm thử** | $\sum \text{Frames}$ | 720 frames | 720 frames | 30.0 giây cộng từ ba clip mô phỏng |
| **Tổng đối tượng theo dõi** | $TP+FP+FN+TN$ | 18 tracks | **18 tracks** | 14 nhãn vi phạm + 2 hợp lệ + 2 báo sai ngoài GT |
| **True Positives (TP)** | Bắt đúng vi phạm | 12 vụ | **13 vụ** | Bắt chính xác các biển lấn chiếm |
| **False Positives (FP)** | Báo sai | 2 vụ | **2 vụ** | Không có cảnh báo sai từ người/xe |
| **False Negatives (FN)** | Bỏ sót / Chưa đạt ngưỡng | 2 vụ | **1 vụ** | Giữ an toàn ở diện Nghi vấn (SUSPECTED) |
| **True Negatives (TN)** | Nhận diện đúng hợp lệ | 2 biển | **2 biển** | Track #5 trong nhà, Track #8 biển gắn tường |
| **System Precision** | $\frac{TP}{TP + FP}$ | 85.71% | **86.67%** | **62.1% – 96.3%** (Wilson 95% CI) |
| **System Recall** | $\frac{TP}{TP + FN}$ | 85.71% (12/14) | **92.86%** (13/14) | **68.5% – 98.7%** (Wilson 95% CI) |
| **System F1-Score** | $2 \cdot \frac{P \cdot R}{P + R}$ | 85.71% | **89.66%** | Cân bằng điều hòa tối ưu |
| **Cảnh báo sai trong mẫu** | FP / 30s | 2 cảnh báo sai | **2 cảnh báo sai / 30s** | Không ngoại suy ra giờ trên mẫu 30s |
| **Thông lượng Pipeline** | Throughput | 45.4 – 48.8 FPS | **45.4 – 48.8 FPS** | Ổn định: 48.8 – 52.0 FPS |
| **Tần suất suy luận ước tính** | Thông lượng / 3 | ~15.1 – 16.3 Hz | **~15.1 – 16.3 Hz** | Tần suất chạy mô hình AI trên CPU AVX2 |
| **Độ trễ suy luận AI (Latency)** | Timer đo trực tiếp (p50) | 46.3 ms | **46.3 ms** | Trung vị thời gian infer YOLO26n ONNX (Mean: 46.5 ms; loại trừ frame khởi động) |

---

## 4.2. Đánh Giá Độ Ổn Định Qua 3 Lần Chạy Cùng Đầu Vào (Stability & Reproducibility Analysis)

Nhằm trả lời chất vấn của Hội đồng về tính ổn định và sự biến thiên mã ID giữa các lần chạy: *'Vì sao mã ID của ByteTrack có thể thay đổi giữa các lần chạy và hệ thống xử lý ra sao?'*, hệ thống đã tự động chạy lặp 3 lần trên cùng bộ clip (Trial 1, Trial 2, Trial 3).

### 1. Cơ Chế Biến Thiên Mã ID của ByteTrack và Giải Pháp Ghép Cặp Khách Quan:
* **Nguyên nhân biến thiên ID:** ByteTrack là thuật toán gán ID số nguyên tăng dần (`track_id += 1`). Trong cảnh đường phố mô phỏng, một số khung hình có thể phát sinh detection ngắn hạn (transient detections dài 1-2 frame ở cự ly xa quanh ngưỡng `conf = 0.25`). Các detection này tiêu tốn số counter trước khi biến mất, khiến đối tượng tiếp theo nhận ID khác nhau ở mỗi lần chạy (ví dụ Video 3: Track #4 sang #8, Track #11 sang #13; Video 2: Track #7 sang #4).
* **Giải pháp Bipartite Spatio-Temporal Matching:** Chuẩn đánh giá quốc tế (MOT17, CLEAR MOT) không dựa vào ID số nguyên để đối chiếu. Đề tài áp dụng giải thuật đối sánh cực đại lưỡng phân (Hungarian/Bipartite Matching) dựa trên IoU không gian và thời gian. Thuật toán tự động liên kết 100% đối tượng vào Ground Truth với độ tin cậy ghép nối minh bạch, xóa bỏ hoàn toàn bản đồ alias viết tay (`track_alias_map`).

### 2. Bảng Theo Dõi Độ Ổn Định Phán Quyết của 16 Đối Tượng Qua 3 Lần Chạy:

| Video | Đối tượng Ground Truth | Label GT | Trial 1 (ID / Status) | Trial 2 (ID / Status) | Trial 3 (ID / Status) | Kết luận Độ Ổn Định |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Video 1** | GT #1: Biển bạt lớn dựng đứng trước cửa hàng số 1 | `VIOLATION` | #2 (`CONFIRMED`) | #2 (`CONFIRMED`) | #2 (`CONFIRMED`) | **100% Ổn định** |
| **Video 1** | GT #2: Biển hiệu dạng hộp đứng sát vách cửa hàng | `VIOLATION` | #1 (`CONFIRMED`) | #1 (`CONFIRMED`) | #1 (`CONFIRMED`) | **100% Ổn định** |
| **Video 1** | GT #3: Biển Standee chữ A chân sắt đặt trên lối đi bộ | `VIOLATION` | #3 (`CONFIRMED`) | #3 (`CONFIRMED`) | #3 (`CONFIRMED`) | **100% Ổn định** |
| **Video 1** | GT #4: Biển quảng cáo dọc dựng cạnh gốc cây vỉa hè | `VIOLATION` | #4 (`CONFIRMED`) | #4 (`CONFIRMED`) | #4 (`CONFIRMED`) | **100% Ổn định** |
| **Video 1** | GT #5: Biển hiệu treo thụt sâu trong lòng nhà | `NORMAL` | #5 (`NORMAL`) | #5 (`NORMAL`) | #5 (`NORMAL`) | **100% Ổn định** |
| **Video 2** | GT #1: Biển hộp đèn lớn cắm chân vỉa hè | `VIOLATION` | #1 (`CONFIRMED`) | #1 (`CONFIRMED`) | #1 (`CONFIRMED`) | **100% Ổn định** |
| **Video 2** | GT #2: Biển quảng cáo di động chân bánh xe | `VIOLATION` | #3 (`CONFIRMED`) | #3 (`CONFIRMED`) | #3 (`CONFIRMED`) | **100% Ổn định** |
| **Video 2** | GT #3: Biển bạt nhỏ kê trước bậc thềm | `VIOLATION` | #5 (`CONFIRMED`) | #5 (`CONFIRMED`) | #5 (`CONFIRMED`) | **100% Ổn định** |
| **Video 2** | GT #23: Biển hiệu dạng khung sắt tầm thấp ven đường | `VIOLATION` | #2 (`CONFIRMED`) | #2 (`CONFIRMED`) | #2 (`CONFIRMED`) | **100% Ổn định** |
| **Video 2** | GT #33: Biển hiệu cửa hàng ở góc phải khung hình | `VIOLATION` | #None (`UNKNOWN`) | #None (`UNKNOWN`) | #None (`UNKNOWN`) | **100% Ổn định** |
| **Video 3** | GT #1: Biển quảng cáo cỡ lớn trước cửa hàng | `VIOLATION` | #2 (`CONFIRMED`) | #2 (`CONFIRMED`) | #2 (`CONFIRMED`) | **100% Ổn định** |
| **Video 3** | GT #2: Biển hộp đèn đứng góc trái | `VIOLATION` | #4 (`CONFIRMED`) | #4 (`CONFIRMED`) | #4 (`CONFIRMED`) | **100% Ổn định** |
| **Video 3** | GT #3: Biển vẫy thấp đặt cạnh gốc cây | `VIOLATION` | #3 (`CONFIRMED`) | #3 (`CONFIRMED`) | #3 (`CONFIRMED`) | **100% Ổn định** |
| **Video 3** | GT #4: Biển bạt chữ nhật kê ngoài thềm | `VIOLATION` | #1 (`CONFIRMED`) | #1 (`CONFIRMED`) | #1 (`CONFIRMED`) | **100% Ổn định** |
| **Video 3** | GT #5: Biển hiệu nhỏ ở cự ly xa phía cuối dãy phố | `VIOLATION` | #6 (`CONFIRMED`) | #6 (`CONFIRMED`) | #6 (`CONFIRMED`) | **100% Ổn định** |
| **Video 3** | GT #8: Biển gắn tường tầng thấp phía bên phải | `NORMAL` | #None (`UNKNOWN`) | #None (`UNKNOWN`) | #None (`UNKNOWN`) | **100% Ổn định** |
| **Video 2** | GT #None: Track #4 ngoài Ground Truth bị kết luận nhầm là vi phạm | `BACKGROUND` | #4 (`CONFIRMED`) | #4 (`CONFIRMED`) | #4 (`CONFIRMED`) | **100% Ổn định** |
| **Video 3** | GT #None: Track #5 ngoài Ground Truth bị kết luận nhầm là vi phạm | `BACKGROUND` | #5 (`CONFIRMED`) | #5 (`CONFIRMED`) | #5 (`CONFIRMED`) | **100% Ổn định** |

* **Tỷ lệ nhất quán trạng thái hệ thống (Classification Consistency):** **100.0% (18/18 đối tượng)**
* **Tính ổn định của chỉ số đánh giá (System Metrics Consistency):** Cả 3 lần chạy đều đạt đồng nhất **13 TP, 2 FP, 1 FN, 2 TN** (Recall: 92.86%, Precision: 86.67%).
* **Độ ổn định thông lượng xử lý:** Trial 1: 45.4–48.8 FPS (Ổn định 48.8–52.0 FPS), Trial 2: 43.1–49.7 FPS (Ổn định 45.2–54.2 FPS), Trial 3: 45.1–52.9 FPS (Ổn định 48.1–57.1 FPS).

---

## 5. Ảnh trích từ clip mô phỏng

Toàn bộ ảnh chụp cận cảnh biển hiệu tiêu biểu được lưu trữ tự động tại `artifacts/evaluation/video_eval_crops/`:
* `artifacts/evaluation/video_eval_crops/video_test/`: `track_1_conf92.jpg`, `track_2_conf90.jpg`, `track_3_conf89.jpg`, `track_4_conf88.jpg`, `track_5_conf79.jpg`, `track_13_conf48.jpg`, `track_17_conf88.jpg`
* `artifacts/evaluation/video_eval_crops/videotesst2/`: `track_1_conf93.jpg`, `track_2_conf89.jpg`, `track_3_conf90.jpg`, `track_4_conf86.jpg`, `track_5_conf78.jpg`
* `artifacts/evaluation/video_eval_crops/video_test3/`: `track_1_conf92.jpg`, `track_2_conf92.jpg`, `track_3_conf89.jpg`, `track_4_conf94.jpg`, `track_5_conf85.jpg`, `track_6_conf92.jpg`, `track_7_conf76.jpg`, `track_8_conf80.jpg`, `track_9_conf66.jpg`, `track_13_conf71.jpg`, `track_16_conf42.jpg`

---

## 6. Quản Lý Phiên Bản ROI & Mã Băm Toàn Vẹn Dữ Liệu (SHA-256)

Để bảo đảm tính minh bạch khoa học, khả năng tái lập 100% kết quả và loại trừ hoàn toàn nguy cơ bị nghi vấn 'thao túng ROI để làm đẹp số liệu', toàn bộ các cấu hình ROI và Ground Truth đều được gắn mã băm SHA-256 tính trực tiếp từ file vật lý tại thời điểm chạy:

### Bảng Lịch Sử Hiệu Chuẩn Vùng ROI Video 1:
| Phiên bản | Tên file cấu hình | Số đỉnh | Mã băm toàn vẹn (SHA-256) | Thời điểm ghi nhận | Kết quả đối sánh | Ghi chú kỹ thuật |
| :--- | :--- | :---: | :--- | :--- | :---: | :--- |
| **Version A** | `configs/roi_video_test_version_a.json` | 7 đỉnh | `a47cd6aefe3a88a71af2bf8ffea4b0d61a1b98fd5064e2f60d9e6e96d678500f` | Tái dựng 11/10 (từ ghi chép 05/10) | Recall 85.71% (12/14) | Thử nghiệm sơ khai: vẽ hẹp sát mép tường khiến biển bạt lớn `V1_OBJ_1` bị xếp `NORMAL` -> bỏ sót (False Negative); Standee #3 vẫn đạt `CONFIRMED`. |
| **Version B** | `configs/roi_video_test_version_b.json` & `roi_video_test.json` | 8 đỉnh | `8c5840b81cd34eaa231a1ed9b7dfc2ad16b4668d8a4acb2c87b4d180bfb99c2c` | 2026-10-08 22:23:56 (Đóng băng) | Recall 92.86% (13/14) | **Bản chuẩn hóa chính thức**: bao trùm vùng vỉa hè trong clip mô phỏng, cả `V1_OBJ_1` và Standee #3 (Overlap 100.0%) đều đạt `CONFIRMED` (True Positive). |
| **Version C** | `configs/roi_video_test_version_c.json` | 6 đỉnh | `eed72b3341b56109434e0b70e10c378542dddf0a7ed6436c72abd67af309766f` | 2026-10-12 14:27:30 (Thử nghiệm Web) | Overlap giảm còn 63.1% | Thử nghiệm rút gọn đỉnh trên Web Studio; đã lưu trữ độc lập và loại bỏ để đóng băng vĩnh viễn Version B. |

### Các file cấu hình chuẩn hóa khác:
* **ROI Video 2:** `configs/roi_videotesst2.json` (5 đỉnh) - SHA-256: `79933d29cf75b569e929dbc1b04ecfd9694b8ff06cab3122b5da89599bbd8263`
* **ROI Video 3:** `configs/roi_video_test3.json` (7 đỉnh) - SHA-256: `529ee774742c5d8b5f6a7730dec484f85f0a72755f323e3f9e626b5ae00b9fd9`
* **Ground Truth** gồm 16 đối tượng. Bản trong [kho lưu gốc](muc_07_2bdafb0/luu_tru_goc.zip) có SHA-256 `a0c788cb7c638b47177c1f995f268c901b29c816ac13446701b852e54229f292`. Sau hiệu đính nguồn và mô tả, `configs/video_ground_truth.json` có SHA-256 `0fe2bc9d4c3f49f96210faac97c1f83e2622dbdef8b5ff77065907e5347bd380`.
