# ĐÁNH GIÁ HỆ THỐNG TRÊN VIDEO MÔ PHỎNG GÓC NHÌN CCTV CÓ NHÃN

> Ba clip mô phỏng góc nhìn CCTV do AI tạo từ ảnh, có nhãn đối chiếu. Kết quả chỉ mô tả mẫu mô phỏng, chưa kiểm chứng bằng camera ngoài đường.

> **Thời gian chạy kiểm thử:** 2026-12-13 12:06:15
> **Người thực hiện:** Nguyễn Đức Tài Năng (ĐATN 20224083)
> **Cơ chế đo đạc:** Chạy tự động từ `src/evaluation/evaluate_videos.py`, đối chiếu với `configs/video_ground_truth.json` và trích xuất `artifacts/evaluation/system_eval_results.json`.

---

## 1. Cấu Hình Phần Cứng & Môi Trường Suy Luận

| Thông số | Giá trị thực nghiệm | Ghi chú kỹ thuật |
| :--- | :--- | :--- |
| **Hệ thống thử nghiệm** | CPU Intel64 Family 6 Model 165 Stepping 2, GenuineIntel (Windows-11-10.0.26300-SP0) | Tối ưu hóa suy luận trên CPU phổ thông |
| **Engine suy luận AI** | ONNX Runtime 1.30.0 (cpu) | `models/best.onnx`, imgsz=640, frame_skip=2 |
| **Bám vết** | ByteTrack (`configs/bytetrack_custom.yaml`) | conf=0.25, kích hoạt=0.22, duy trì=0.08 |
| **Quy tắc không gian** | Overlap ≥ 30.0% | Kiểm tra tiếp đất=True |
| **Bộ lọc thời gian** | confirm_seconds=3.0s, min_avg_confidence=0.4 | Đứng yên=True, cửa sổ=1.0s, độ dời=40.0px |
| **Mật độ quan sát** | Tối thiểu 75% lượt suy luận gần nhất | Mất dấu quá 1.5s thì bắt đầu lại. Ngưỡng 20 mẫu chỉ áp dụng nếu confirm_seconds=0. |
| **Mẫu đánh giá** | 3 clip mô phỏng có nhãn, 720 khung, 30.0 giây | Không gộp các clip thử tải |

---

## 2. Kết quả từng clip mô phỏng có nhãn

### Video: `data/videos/video test.mp4`
* **Độ dài:** 240 frames (10.0 giây) &bull; **Tốc độ thông lượng:** **72.2 FPS**
* **Phân tích độ trễ:** AI+Tracker Mean = 29.50 ms (p50: 28.20 ms, p95: 30.61 ms); Verifier Mean = 1.15 ms; Tổng khung hình infer = 33.91 ms (Frame khởi động: 183.31 ms)
* Track theo trạng thái cao nhất — 4 CONFIRMED, 1 SUSPECTED, 1 trạng thái khác.

| Track ID | Số frames | Độ tin cậy TB | % Lấn chiếm TB | Kết luận Hệ thống | File ảnh Crop |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **#1** | 80 | 88.2% | 100.0% | `CONFIRMED` | `track_1_conf92.jpg` |
| **#2** | 80 | 88.0% | 79.2% | `CONFIRMED` | `track_2_conf90.jpg` |
| **#3** | 80 | 84.1% | 100.0% | `CONFIRMED` | `track_3_conf89.jpg` |
| **#4** | 80 | 69.2% | 100.0% | `CONFIRMED` | `track_4_conf88.jpg` |
| **#5** | 80 | 55.8% | 10.3% | `NORMAL` | `track_5_conf79.jpg` |
| **#13** | 47 | 24.8% | 100.0% | `SUSPECTED` | `track_13_conf48.jpg` |

---

### Video: `data/videos/videotesst2.mp4`
* **Độ dài:** 240 frames (10.0 giây) &bull; **Tốc độ thông lượng:** **72.4 FPS**
* **Phân tích độ trễ:** AI+Tracker Mean = 29.56 ms (p50: 28.51 ms, p95: 31.24 ms); Verifier Mean = 1.08 ms; Tổng khung hình infer = 34.02 ms (Frame khởi động: 175.04 ms)
* Track theo trạng thái cao nhất — 5 CONFIRMED, 0 SUSPECTED, 0 trạng thái khác.

| Track ID | Số frames | Độ tin cậy TB | % Lấn chiếm TB | Kết luận Hệ thống | File ảnh Crop |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **#1** | 80 | 91.2% | 73.4% | `CONFIRMED` | `track_1_conf93.jpg` |
| **#2** | 80 | 83.6% | 94.8% | `CONFIRMED` | `track_2_conf89.jpg` |
| **#3** | 80 | 74.1% | 100.0% | `CONFIRMED` | `track_3_conf90.jpg` |
| **#4** | 80 | 73.1% | 100.0% | `CONFIRMED` | `track_4_conf86.jpg` |
| **#5** | 80 | 65.2% | 100.0% | `CONFIRMED` | `track_5_conf78.jpg` |

---

### Video: `data/videos/video test3.mp4`
* **Độ dài:** 240 frames (10.0 giây) &bull; **Tốc độ thông lượng:** **64.6 FPS**
* **Phân tích độ trễ:** AI+Tracker Mean = 32.68 ms (p50: 29.74 ms, p95: 59.03 ms); Verifier Mean = 1.67 ms; Tổng khung hình infer = 37.85 ms (Frame khởi động: 182.44 ms)
* Track theo trạng thái cao nhất — 6 CONFIRMED, 3 SUSPECTED, 1 trạng thái khác.

| Track ID | Số frames | Độ tin cậy TB | % Lấn chiếm TB | Kết luận Hệ thống | File ảnh Crop |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **#1** | 80 | 90.8% | 98.0% | `CONFIRMED` | `track_1_conf92.jpg` |
| **#2** | 80 | 89.9% | 100.0% | `CONFIRMED` | `track_2_conf92.jpg` |
| **#3** | 80 | 85.7% | 100.0% | `CONFIRMED` | `track_3_conf89.jpg` |
| **#4** | 80 | 86.2% | 67.9% | `CONFIRMED` | `track_4_conf94.jpg` |
| **#5** | 80 | 76.5% | 100.0% | `CONFIRMED` | `track_5_conf85.jpg` |
| **#6** | 80 | 84.8% | 100.0% | `CONFIRMED` | `track_6_conf92.jpg` |
| **#9** | 54 | 14.7% | 100.0% | `SUSPECTED` | `track_9_conf66.jpg` |
| **#10** | 67 | 50.3% | 0.0% | `NORMAL` | `track_10_conf80.jpg` |
| **#13** | 64 | 37.0% | 100.0% | `SUSPECTED` | `track_13_conf71.jpg` |
| **#16** | 17 | 28.2% | 100.0% | `SUSPECTED` | `track_16_conf42.jpg` |

---

## 3. Đối chiếu nhãn với track ở phiên bản B

Điểm ghép có thể đạt 1,3 do có phần thưởng 0,3 khi tâm nằm trong hộp. Đây là điểm xếp hạng. Dấu — ở cột track nghĩa là không ghép được.

| Clip | Mã dòng | Nhãn | Track | IoU không gian | Điểm ghép | Trạng thái | Kết quả | Giải thích |
|---|---|---|---:|---:|---:|---|---|---|
| video_test | `V1_OBJ_1` | VIOLATION | 2 | 0.981 | 1.288 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test | `V1_OBJ_2` | VIOLATION | 1 | 0.936 | 1.27 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test | `V1_OBJ_3` | VIOLATION | 3 | 0.961 | 1.28 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test | `V1_OBJ_4` | VIOLATION | 4 | 0.766 | 1.201 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test | `V1_OBJ_5` | NORMAL | 5 | 0.745 | 1.19 | NORMAL | **TN** | Có track nhưng không có cảnh báo. |
| videotesst2 | `V2_OBJ_1` | VIOLATION | 1 | 0.905 | 1.256 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotesst2 | `V2_OBJ_2` | VIOLATION | 3 | 0.732 | 1.185 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotesst2 | `V2_OBJ_3` | VIOLATION | 5 | 0.825 | 1.225 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotesst2 | `V2_OBJ_7` | VIOLATION | 2 | 0.5 | 1.06 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotesst2 | `V2_OBJ_8` | VIOLATION | — | — | — | UNKNOWN | **FN** | Không ghép được track cho nhãn vi phạm. Khoảng nhãn 2.63 s ngắn hơn ngưỡng 3 s. Vẫn chấm theo nhãn. |
| video_test3 | `V3_OBJ_1` | VIOLATION | 2 | 0.961 | 1.28 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test3 | `V3_OBJ_2` | VIOLATION | 4 | 0.931 | 1.268 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test3 | `V3_OBJ_3` | VIOLATION | 3 | 0.935 | 1.269 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test3 | `V3_OBJ_4` | VIOLATION | 1 | 0.96 | 1.28 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test3 | `V3_OBJ_11` | VIOLATION | 6 | 0.654 | 1.001 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test3 | `V3_OBJ_14` | NORMAL | — | — | — | UNKNOWN | **TN** | Không có cảnh báo ghép được. Không chứng minh đã nhận diện biển hợp lệ. |
| videotesst2 | `UNMATCHED_videotesst2_T4` | BACKGROUND | 4 | — | — | CONFIRMED | **FP** | FP theo quy ước. Cần kiểm tra độ đầy đủ của nhãn. |
| video_test3 | `UNMATCHED_video_test3_T5` | BACKGROUND | 5 | — | — | CONFIRMED | **FP** | FP theo quy ước. Cần kiểm tra độ đầy đủ của nhãn. |

### Đối chiếu hai ROI trên clip thứ nhất

* `V1_OBJ_1` chuyển từ FN (NORMAL) sang TP (CONFIRMED).

Hai ROI dùng cùng nhãn. Đây là so sánh trong mẫu, chưa có tập kiểm tra độc lập.

## 4. Đánh giá cảnh báo theo đối tượng

Một track được tính dương nếu từng đạt CONFIRMED. Ghép một-một trong từng clip. Mỗi nhãn tạo một dòng. Mỗi track dương chưa ghép tạo thêm một FP. TN chỉ cho biết không có cảnh báo ghép với nhãn NORMAL.

| Đại lượng | ROI A | ROI B | Diễn giải |
|---|---:|---:|---|
| Track | 21 | 21 | Tổng số ID theo từng clip, gồm cả track không được chấm |
| Nhãn | 16 | 16 | Mỗi đối tượng tính một lần |
| Nhãn ghép được | 14 | 14 | Đối sánh bằng vị trí và thời gian |
| Dòng đối chiếu | 18 | 18 | TP + FP + FN + TN |
| TP | 12 | 13 | Nhãn VIOLATION có track đã xác nhận |
| FP | 2 | 2 | Xác nhận trên nhãn NORMAL hoặc ngoài cặp ghép |
| Trong FP, số ngoài cặp ghép | 2 | 2 | Cần rà độ đầy đủ của nhãn |
| FN | 2 | 1 | Nhãn VIOLATION thiếu cảnh báo ghép được |
| Trong FN, số không có track ghép | 1 | 1 | Trạng thái UNKNOWN |
| TN | 2 | 2 | Nhãn NORMAL không có cảnh báo ghép được |
| Trong TN, số không có track ghép | 1 | 1 | Trạng thái UNKNOWN |
| Precision | 85.71% | **86.67%** | TP / (TP + FP) · Wilson 95% cho B 62.12% – 96.26% |
| Recall | 85.71% | **92.86%** | TP / (TP + FN) · Wilson 95% cho B 68.53% – 98.73% |
| F1 | 85.71% | **89.66%** | 2TP / (2TP + FP + FN) |

N/A nghĩa là mẫu số bằng 0. Khoảng Wilson chỉ tham khảo theo từng dòng. Các đối tượng trong cùng clip có thể phụ thuộc nhau. Chưa thể ước lượng báo sai theo camera/ngày từ các clip mô phỏng.

---

## 4.1. Độ lặp lại trên cùng bộ nhãn

Ba lượt chạy sử dụng lại cùng bộ clip mô phỏng. Tỷ lệ nhất quán đo khả năng lặp lại trên mẫu này, không tăng số mẫu độc lập. Mã ByteTrack có thể thay đổi nên dùng đối sánh theo vị trí và thời gian.

### Đối chiếu qua ba lượt chạy

| Video | Đối tượng Ground Truth | Label GT | Trial 1 (ID / Status) | Trial 2 (ID / Status) | Trial 3 (ID / Status) | Kết luận Độ Ổn Định |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| video_test | V1_OBJ_1 | VIOLATION | 2 (`CONFIRMED`) | 2 (`CONFIRMED`) | 2 (`CONFIRMED`) | Ổn định |
| video_test | V1_OBJ_2 | VIOLATION | 1 (`CONFIRMED`) | 1 (`CONFIRMED`) | 1 (`CONFIRMED`) | Ổn định |
| video_test | V1_OBJ_3 | VIOLATION | 3 (`CONFIRMED`) | 3 (`CONFIRMED`) | 3 (`CONFIRMED`) | Ổn định |
| video_test | V1_OBJ_4 | VIOLATION | 4 (`CONFIRMED`) | 4 (`CONFIRMED`) | 4 (`CONFIRMED`) | Ổn định |
| video_test | V1_OBJ_5 | NORMAL | 5 (`NORMAL`) | 5 (`NORMAL`) | 5 (`NORMAL`) | Ổn định |
| videotesst2 | V2_OBJ_1 | VIOLATION | 1 (`CONFIRMED`) | 1 (`CONFIRMED`) | 1 (`CONFIRMED`) | Ổn định |
| videotesst2 | V2_OBJ_2 | VIOLATION | 3 (`CONFIRMED`) | 3 (`CONFIRMED`) | 3 (`CONFIRMED`) | Ổn định |
| videotesst2 | V2_OBJ_3 | VIOLATION | 5 (`CONFIRMED`) | 5 (`CONFIRMED`) | 5 (`CONFIRMED`) | Ổn định |
| videotesst2 | V2_OBJ_7 | VIOLATION | 2 (`CONFIRMED`) | 2 (`CONFIRMED`) | 2 (`CONFIRMED`) | Ổn định |
| videotesst2 | V2_OBJ_8 | VIOLATION | — (`UNKNOWN`) | — (`UNKNOWN`) | — (`UNKNOWN`) | Ổn định |
| video_test3 | V3_OBJ_1 | VIOLATION | 2 (`CONFIRMED`) | 2 (`CONFIRMED`) | 2 (`CONFIRMED`) | Ổn định |
| video_test3 | V3_OBJ_2 | VIOLATION | 4 (`CONFIRMED`) | 4 (`CONFIRMED`) | 4 (`CONFIRMED`) | Ổn định |
| video_test3 | V3_OBJ_3 | VIOLATION | 3 (`CONFIRMED`) | 3 (`CONFIRMED`) | 3 (`CONFIRMED`) | Ổn định |
| video_test3 | V3_OBJ_4 | VIOLATION | 1 (`CONFIRMED`) | 1 (`CONFIRMED`) | 1 (`CONFIRMED`) | Ổn định |
| video_test3 | V3_OBJ_11 | VIOLATION | 6 (`CONFIRMED`) | 6 (`CONFIRMED`) | 6 (`CONFIRMED`) | Ổn định |
| video_test3 | V3_OBJ_14 | NORMAL | — (`UNKNOWN`) | — (`UNKNOWN`) | — (`UNKNOWN`) | Ổn định |

Trạng thái lặp lại trên 16/16 nhãn (100.0%). UNKNOWN cũng có thể lặp lại. Các cảnh báo ngoài nhãn được đếm riêng ở từng lượt.

* Lượt 1 — 13 TP, 2 FP, 1 FN, 2 TN. Có 2 FP ngoài cặp ghép.
* Lượt 2 — 13 TP, 2 FP, 1 FN, 2 TN. Có 2 FP ngoài cặp ghép.
* Lượt 3 — 13 TP, 2 FP, 1 FN, 2 TN. Có 2 FP ngoài cặp ghép.
* **Độ ổn định thông lượng xử lý:** Trial 1: 64.6–72.4 FPS (Ổn định 68.3–76.9 FPS), Trial 2: 68.4–73.0 FPS (Ổn định 72.3–77.5 FPS), Trial 3: 67.7–73.3 FPS (Ổn định 71.7–77.9 FPS).

---

## 5. Ảnh cắt từ clip mô phỏng có nhãn

Toàn bộ ảnh chụp cận cảnh biển hiệu tiêu biểu được lưu trữ tự động tại `artifacts/evaluation/video_eval_crops/`:
* `artifacts/evaluation/video_eval_crops/video_test/`: `track_1_conf92.jpg`, `track_2_conf90.jpg`, `track_3_conf89.jpg`, `track_4_conf88.jpg`, `track_5_conf79.jpg`, `track_13_conf48.jpg`
* `artifacts/evaluation/video_eval_crops/videotesst2/`: `track_1_conf93.jpg`, `track_2_conf89.jpg`, `track_3_conf90.jpg`, `track_4_conf86.jpg`, `track_5_conf78.jpg`
* `artifacts/evaluation/video_eval_crops/video_test3/`: `track_1_conf92.jpg`, `track_2_conf92.jpg`, `track_3_conf89.jpg`, `track_4_conf94.jpg`, `track_5_conf85.jpg`, `track_6_conf92.jpg`, `track_9_conf66.jpg`, `track_10_conf80.jpg`, `track_13_conf71.jpg`, `track_16_conf42.jpg`

---

## 6. Quản Lý Phiên Bản ROI & Mã Băm Toàn Vẹn Dữ Liệu (SHA-256)

Mã băm dùng đối chiếu phiên bản đầu vào của lần chạy này.

* `configs/bytetrack_custom.yaml` — `1c25c9903e64d62b5c77f49de3d62c2eca6c86b3ab4d6d07ebc9334524cc299a`
* `configs/roi_video_test.json` — `8c5840b81cd34eaa231a1ed9b7dfc2ad16b4668d8a4acb2c87b4d180bfb99c2c`
* `configs/roi_video_test3.json` — `529ee774742c5d8b5f6a7730dec484f85f0a72755f323e3f9e626b5ae00b9fd9`
* `configs/roi_video_test_version_a.json` — `a47cd6aefe3a88a71af2bf8ffea4b0d61a1b98fd5064e2f60d9e6e96d678500f`
* `configs/roi_video_test_version_b.json` — `8c5840b81cd34eaa231a1ed9b7dfc2ad16b4668d8a4acb2c87b4d180bfb99c2c`
* `configs/roi_video_test_version_c.json` — `eed72b3341b56109434e0b70e10c378542dddf0a7ed6436c72abd67af309766f`
* `configs/roi_videotesst2.json` — `79933d29cf75b569e929dbc1b04ecfd9694b8ff06cab3122b5da89599bbd8263`
* `configs/settings.yaml` — `7344cf0e65245453553ebc3b16892c08a8161da00a02820fc146723776b6e8a2`
* `configs/video_ground_truth.json` — `0fe2bc9d4c3f49f96210faac97c1f83e2622dbdef8b5ff77065907e5347bd380`
* `models/best.onnx` — `8c3b397d354b47a26cbb63239180bfaec616013ac0dd1e4ac58daf5f9f7ec958`

Danh mục `configs/video_catalog.json` có SHA-256 `bd70576fab39248e31dce5a39cf1e64f7c64ab3734c640d37c7b6b4fa68646b2`. Các mã băm nhận diện nội dung tệp, không chứng minh nguồn quay.
* `data/videos/video test.mp4` — `d37cb2f5605cebde85bb7b03213628753ed9305ba2626a5447e584608593e94e`
* `data/videos/videotesst2.mp4` — `497e1d9cb747747af8c4d09e2667a26e579192a244c33606628c4b300eddaccd`
* `data/videos/video test3.mp4` — `0375333d414cc16354f8eb66aa4742b852f72b790d8e720b764a71404900a755`
