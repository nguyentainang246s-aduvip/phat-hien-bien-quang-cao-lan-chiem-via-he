# ĐÁNH GIÁ HỆ THỐNG TRÊN VIDEO MÔ PHỎNG GÓC NHÌN CCTV CÓ NHÃN

> GT v1.1 · 6 video mô phỏng AI, 45 nhãn do người dùng duyệt với hỗ trợ của YOLO. Đã sửa nhãn sau khi xem kết quả v1.0. Chưa kiểm chứng ngoài thực địa.

> **Thời gian chạy kiểm thử:** 2026-12-21 20:41:43  
> **Người thực hiện:** Nguyễn Đức Tài Năng (ĐATN 20224083)  
> **Cơ chế đo đạc:** Chạy tự động từ `src/evaluation/evaluate_videos.py`, đối chiếu với `configs/ground_truth/v1.1/labels.json` và trích xuất `artifacts\evaluation\gt_v1_1\verified\system_eval_results.json`.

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
| **Mẫu đánh giá** | 6 clip mô phỏng có nhãn, 1440 khung, 60.0 giây | Bộ nhãn 1.1 |

---

## 2. Kết quả từng clip mô phỏng có nhãn

Quy tắc `observed_only_v1` chỉ dùng hộp quan sát có ID dương để tính trung bình, chọn ảnh và ghép nhãn. Hộp tạm khi mất dấu được đếm riêng. Một khung hình có thể chứa nhiều hộp.

| Video | Nhãn | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| video_test | 6 | 4 | 0 | 1 | 1 | 100.00% | 80.00% | 88.89% |
| videotesst2 | 5 | 5 | 0 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| video_test3 | 9 | 6 | 0 | 2 | 1 | 100.00% | 75.00% | 85.71% |
| videotest4 | 9 | 9 | 0 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| videotest5 | 5 | 5 | 0 | 0 | 0 | 100.00% | 100.00% | 100.00% |
| videotest6 | 11 | 11 | 1 | 0 | 0 | 91.67% | 100.00% | 95.65% |

### Video: `data/videos/video test.mp4`
* Có 430 lượt quan sát và 17 lượt hộp tạm.
* **Độ dài:** 240 frames (10.0 giây) &bull; Nguồn 24 FPS, xử lý không khóa nhịp **71.2 FPS**, AI 23.72 Hz (80 lượt / 3.373 s)
* **Phân tích độ trễ:** AI+Tracker Mean = 29.85 ms (p50: 28.73 ms, p95: 32.16 ms); Verifier Mean = 1.43 ms; Tổng khung hình infer = 34.18 ms (Frame khởi động: 188.27 ms)
* Track theo trạng thái cao nhất — 4 CONFIRMED, 1 SUSPECTED, 1 trạng thái khác.

| Track ID | Quan sát | Hộp tạm | Độ tin cậy TB | % Lấn chiếm TB | Kết luận Hệ thống | File ảnh Crop |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **#1** | 80 | 0 | 88.2% | 100.0% | `CONFIRMED` | `track_1_conf92.jpg` |
| **#2** | 80 | 0 | 88.0% | 79.2% | `CONFIRMED` | `track_2_conf90.jpg` |
| **#3** | 80 | 0 | 84.1% | 100.0% | `CONFIRMED` | `track_3_conf89.jpg` |
| **#4** | 76 | 4 | 72.3% | 100.0% | `CONFIRMED` | `track_4_conf88.jpg` |
| **#5** | 80 | 0 | 55.8% | 10.3% | `NORMAL` | `track_5_conf79.jpg` |
| **#13** | 34 | 13 | 29.7% | 100.0% | `SUSPECTED` | `track_13_conf48.jpg` |

---

### Video: `data/videos/videotesst2.mp4`
* Có 400 lượt quan sát và 0 lượt hộp tạm.
* **Độ dài:** 240 frames (10.0 giây) &bull; Nguồn 24 FPS, xử lý không khóa nhịp **61.0 FPS**, AI 20.34 Hz (80 lượt / 3.932 s)
* **Phân tích độ trễ:** AI+Tracker Mean = 38.00 ms (p50: 28.56 ms, p95: 77.39 ms); Verifier Mean = 1.12 ms; Tổng khung hình infer = 41.84 ms (Frame khởi động: 175.25 ms)
* Track theo trạng thái cao nhất — 5 CONFIRMED, 0 SUSPECTED, 0 trạng thái khác.

| Track ID | Quan sát | Hộp tạm | Độ tin cậy TB | % Lấn chiếm TB | Kết luận Hệ thống | File ảnh Crop |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **#1** | 80 | 0 | 91.2% | 73.4% | `CONFIRMED` | `track_1_conf93.jpg` |
| **#2** | 80 | 0 | 83.6% | 94.8% | `CONFIRMED` | `track_2_conf89.jpg` |
| **#3** | 80 | 0 | 74.1% | 100.0% | `CONFIRMED` | `track_3_conf90.jpg` |
| **#4** | 80 | 0 | 73.1% | 100.0% | `CONFIRMED` | `track_4_conf86.jpg` |
| **#5** | 80 | 0 | 65.2% | 100.0% | `CONFIRMED` | `track_5_conf78.jpg` |

---

### Video: `data/videos/video test3.mp4`
* Có 587 lượt quan sát và 95 lượt hộp tạm.
* **Độ dài:** 240 frames (10.0 giây) &bull; Nguồn 24 FPS, xử lý không khóa nhịp **68.1 FPS**, AI 22.70 Hz (80 lượt / 3.525 s)
* **Phân tích độ trễ:** AI+Tracker Mean = 31.45 ms (p50: 29.21 ms, p95: 58.92 ms); Verifier Mean = 1.65 ms; Tổng khung hình infer = 36.10 ms (Frame khởi động: 217.01 ms)
* Track theo trạng thái cao nhất — 6 CONFIRMED, 3 SUSPECTED, 1 trạng thái khác.

| Track ID | Quan sát | Hộp tạm | Độ tin cậy TB | % Lấn chiếm TB | Kết luận Hệ thống | File ảnh Crop |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **#1** | 80 | 0 | 90.8% | 98.0% | `CONFIRMED` | `track_1_conf92.jpg` |
| **#2** | 80 | 0 | 89.9% | 100.0% | `CONFIRMED` | `track_2_conf92.jpg` |
| **#3** | 80 | 0 | 85.7% | 100.0% | `CONFIRMED` | `track_3_conf89.jpg` |
| **#4** | 80 | 0 | 86.2% | 67.9% | `CONFIRMED` | `track_4_conf94.jpg` |
| **#5** | 80 | 0 | 76.5% | 100.0% | `CONFIRMED` | `track_5_conf85.jpg` |
| **#6** | 80 | 0 | 84.8% | 100.0% | `CONFIRMED` | `track_6_conf92.jpg` |
| **#9** | 25 | 29 | 19.5% | 100.0% | `SUSPECTED` | `track_9_conf66.jpg` |
| **#10** | 31 | 36 | 59.7% | 0.0% | `NORMAL` | `track_10_conf80.jpg` |
| **#13** | 39 | 25 | 34.3% | 100.0% | `SUSPECTED` | `track_13_conf71.jpg` |
| **#16** | 12 | 5 | 30.3% | 100.0% | `SUSPECTED` | `track_16_conf42.jpg` |

---

### Video: `data/videos/videotest4.mp4`
* Có 714 lượt quan sát và 6 lượt hộp tạm.
* **Độ dài:** 240 frames (10.0 giây) &bull; Nguồn 24 FPS, xử lý không khóa nhịp **66.4 FPS**, AI 22.13 Hz (80 lượt / 3.615 s)
* **Phân tích độ trễ:** AI+Tracker Mean = 32.64 ms (p50: 29.90 ms, p95: 62.03 ms); Verifier Mean = 2.69 ms; Tổng khung hình infer = 38.28 ms (Frame khởi động: 185.68 ms)
* Track theo trạng thái cao nhất — 9 CONFIRMED, 0 SUSPECTED, 0 trạng thái khác.

| Track ID | Quan sát | Hộp tạm | Độ tin cậy TB | % Lấn chiếm TB | Kết luận Hệ thống | File ảnh Crop |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **#1** | 79 | 1 | 89.9% | 100.0% | `CONFIRMED` | `track_1_conf92.jpg` |
| **#2** | 80 | 0 | 91.0% | 90.6% | `CONFIRMED` | `track_2_conf91.jpg` |
| **#3** | 80 | 0 | 89.0% | 99.4% | `CONFIRMED` | `track_3_conf92.jpg` |
| **#4** | 80 | 0 | 85.9% | 100.0% | `CONFIRMED` | `track_4_conf87.jpg` |
| **#5** | 80 | 0 | 72.2% | 100.0% | `CONFIRMED` | `track_5_conf90.jpg` |
| **#6** | 80 | 0 | 74.2% | 100.0% | `CONFIRMED` | `track_6_conf79.jpg` |
| **#7** | 77 | 3 | 39.4% | 100.0% | `CONFIRMED` | `track_7_conf66.jpg` |
| **#8** | 80 | 0 | 71.6% | 100.0% | `CONFIRMED` | `track_8_conf92.jpg` |
| **#9** | 78 | 2 | 58.7% | 100.0% | `CONFIRMED` | `track_9_conf86.jpg` |

---

### Video: `data/videos/videotest5.mp4`
* Có 395 lượt quan sát và 5 lượt hộp tạm.
* **Độ dài:** 240 frames (10.0 giây) &bull; Nguồn 24 FPS, xử lý không khóa nhịp **65.0 FPS**, AI 21.67 Hz (80 lượt / 3.692 s)
* **Phân tích độ trễ:** AI+Tracker Mean = 33.79 ms (p50: 31.83 ms, p95: 42.84 ms); Verifier Mean = 1.26 ms; Tổng khung hình infer = 38.25 ms (Frame khởi động: 195.09 ms)
* Track theo trạng thái cao nhất — 5 CONFIRMED, 0 SUSPECTED, 0 trạng thái khác.

| Track ID | Quan sát | Hộp tạm | Độ tin cậy TB | % Lấn chiếm TB | Kết luận Hệ thống | File ảnh Crop |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **#1** | 80 | 0 | 84.2% | 100.0% | `CONFIRMED` | `track_1_conf89.jpg` |
| **#2** | 80 | 0 | 79.2% | 35.3% | `CONFIRMED` | `track_2_conf85.jpg` |
| **#3** | 77 | 3 | 75.5% | 99.2% | `CONFIRMED` | `track_3_conf89.jpg` |
| **#4** | 80 | 0 | 81.9% | 96.9% | `CONFIRMED` | `track_4_conf90.jpg` |
| **#5** | 78 | 2 | 75.3% | 77.4% | `CONFIRMED` | `track_5_conf92.jpg` |

---

### Video: `data/videos/videotest6.mp4`
* Có 1014 lượt quan sát và 52 lượt hộp tạm.
* **Độ dài:** 240 frames (10.0 giây) &bull; Nguồn 24 FPS, xử lý không khóa nhịp **55.0 FPS**, AI 18.33 Hz (80 lượt / 4.365 s)
* **Phân tích độ trễ:** AI+Tracker Mean = 38.80 ms (p50: 34.33 ms, p95: 70.45 ms); Verifier Mean = 4.52 ms; Tổng khung hình infer = 46.35 ms (Frame khởi động: 180.54 ms)
* Track theo trạng thái cao nhất — 12 CONFIRMED, 2 SUSPECTED, 0 trạng thái khác.

| Track ID | Quan sát | Hộp tạm | Độ tin cậy TB | % Lấn chiếm TB | Kết luận Hệ thống | File ảnh Crop |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **#1** | 80 | 0 | 91.6% | 100.0% | `CONFIRMED` | `track_1_conf92.jpg` |
| **#2** | 80 | 0 | 90.1% | 99.4% | `CONFIRMED` | `track_2_conf90.jpg` |
| **#3** | 80 | 0 | 90.0% | 100.0% | `CONFIRMED` | `track_3_conf93.jpg` |
| **#4** | 80 | 0 | 88.6% | 86.4% | `CONFIRMED` | `track_4_conf92.jpg` |
| **#5** | 80 | 0 | 89.8% | 100.0% | `CONFIRMED` | `track_5_conf91.jpg` |
| **#6** | 78 | 2 | 69.3% | 100.0% | `CONFIRMED` | `track_6_conf84.jpg` |
| **#7** | 80 | 0 | 73.0% | 46.7% | `CONFIRMED` | `track_7_conf86.jpg` |
| **#8** | 80 | 0 | 54.3% | 98.2% | `CONFIRMED` | `track_8_conf88.jpg` |
| **#9** | 80 | 0 | 69.3% | 99.9% | `CONFIRMED` | `track_9_conf78.jpg` |
| **#10** | 80 | 0 | 73.9% | 100.0% | `CONFIRMED` | `track_10_conf87.jpg` |
| **#11** | 76 | 4 | 62.1% | 74.2% | `CONFIRMED` | `track_11_conf70.jpg` |
| **#12** | 78 | 2 | 63.0% | 61.9% | `CONFIRMED` | `track_12_conf83.jpg` |
| **#13** | 16 | 17 | 17.6% | 100.0% | `SUSPECTED` | `track_13_conf25.jpg` |
| **#16** | 46 | 27 | 28.1% | 41.5% | `SUSPECTED` | `track_16_conf62.jpg` |

---

## 3. Đối chiếu nhãn với track ở phiên bản B

Quy tắc `object_alert_v3` dùng các lượt chạy AI trong khoảng nhãn, kể cả hai đầu. IoU thời gian bằng số lượt thấy track trong khoảng nhãn chia cho số lượt thuộc nhãn hoặc thấy track. Chỉ tính hình học trên các hộp quan sát trong khoảng nhãn. Điểm ghép có thể đạt 1,3 do có phần thưởng 0,3 khi tâm nằm trong hộp. Đây là điểm xếp hạng. Dấu — ở cột track nghĩa là không ghép được.

| Clip | Mã dòng | Mô tả | Nhãn | Track | IoU không gian | IoU thời gian | Điểm ghép | Trạng thái | Kết quả | Giải thích |
|---|---|---|---|---:|---:|---:|---:|---|---|---|
| video_test | `V1_OBJ_1` | Tóc nam nữ · sát đường | VIOLATION | 2 | 0.979 | 1.0 | 1.292 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test | `V1_OBJ_2` | Tóc nam nữ · cạnh xe máy | VIOLATION | 1 | 0.943 | 1.0 | 1.277 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test | `V1_OBJ_3` | Cơm bình dân | VIOLATION | 3 | 0.974 | 1.0 | 1.289 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test | `V1_OBJ_4` | Thảo · cạnh cây | VIOLATION | 4 | 0.754 | 0.95 | 1.185 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test | `V1_OBJ_5` | Biển đỏ sát mép trái | NORMAL | 5 | 0.707 | 1.0 | 1.178 | NORMAL | **TN** | Có track nhưng không có cảnh báo. |
| video_test | `V1_OBJ_6` | Biển xanh phía sau | VIOLATION | 13 | 0.897 | 0.425 | 1.085 | SUSPECTED | **FN** | Track chưa xác nhận. |
| videotesst2 | `V2_OBJ_1` | Cơm cháo · Phở | VIOLATION | 1 | 0.959 | 1.0 | 1.283 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotesst2 | `V2_OBJ_2` | Hoa tươi | VIOLATION | 3 | 0.775 | 1.0 | 1.207 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotesst2 | `V2_OBJ_3` | Biển trắng sau Hoa tươi | VIOLATION | 5 | 0.796 | 1.0 | 1.218 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotesst2 | `V2_OBJ_7` | Cơm cháo · nền đen | VIOLATION | 2 | 0.886 | 1.0 | 1.252 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotesst2 | `V2_OBJ_9` | Biển đỏ cạnh ô tô trắng | VIOLATION | 4 | 0.745 | 1.0 | 1.197 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test3 | `V3_OBJ_1` | Chăn ga gối đệm | VIOLATION | 2 | 0.953 | 1.0 | 1.281 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test3 | `V3_OBJ_2` | Tổng đại lý đệm | VIOLATION | 4 | 0.892 | 1.0 | 1.256 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test3 | `V3_OBJ_3` | Sofa giá rẻ | VIOLATION | 3 | 0.935 | 1.0 | 1.273 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test3 | `V3_OBJ_4` | Nghỉ trọ | VIOLATION | 1 | 0.716 | 1.0 | 1.182 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test3 | `V3_OBJ_11` | Gối đệm · số 100 | VIOLATION | 6 | 0.527 | 1.0 | 1.102 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test3 | `V3_OBJ_14` | Sông Hồng · mặt tiền | NORMAL | — | — | — | — | UNKNOWN | **TN** | Không có cảnh báo ghép được. Không chứng minh đã nhận diện biển hợp lệ. |
| video_test3 | `V3_OBJ_15` | Biển trắng nhỏ phía xa | VIOLATION | 5 | 0.755 | 1.0 | 1.201 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| video_test3 | `V3_OBJ_16` | Biển xanh nhỏ phía xa | VIOLATION | 13 | 0.531 | 0.487 | 0.956 | SUSPECTED | **FN** | Track chưa xác nhận. |
| video_test3 | `V3_OBJ_17` | Biển cam sau Nghỉ trọ | VIOLATION | 9 | 0.889 | 0.312 | 1.049 | SUSPECTED | **FN** | Track chưa xác nhận. |
| videotest4 | `V4_OBJ_1` | Bún bò Huế · bên trái | VIOLATION | 8 | 0.919 | 1.0 | 1.267 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest4 | `V4_OBJ_2` | Bảng vàng sáng bên trái | VIOLATION | 3 | 0.807 | 1.0 | 1.222 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest4 | `V4_OBJ_3` | Bún · bảng vàng phía sau | VIOLATION | 5 | 0.696 | 1.0 | 1.177 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest4 | `V4_OBJ_4` | Biển trắng sau bảng bún | VIOLATION | 7 | 0.418 | 0.963 | 1.052 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest4 | `V4_OBJ_5` | Biển sáng ở cuối phố | VIOLATION | 6 | 0.741 | 1.0 | 1.196 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest4 | `V4_OBJ_6` | Nhà nghỉ · nền vàng | VIOLATION | 2 | 0.887 | 1.0 | 1.253 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest4 | `V4_OBJ_7` | Hải sản | VIOLATION | 4 | 0.937 | 1.0 | 1.274 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest4 | `V4_OBJ_8` | Phở gà | VIOLATION | 1 | 0.599 | 0.988 | 1.132 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest4 | `V4_OBJ_9` | Phở · nền vàng | VIOLATION | 9 | 0.698 | 0.975 | 1.17 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest5 | `V5_OBJ_1` | Cháo gà · nền vàng | VIOLATION | 5 | 0.741 | 0.975 | 1.185 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest5 | `V5_OBJ_2` | Vịt gà · nền trắng | VIOLATION | 4 | 0.714 | 1.0 | 1.183 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest5 | `V5_OBJ_3` | Biển chữ đỏ lớn | VIOLATION | 3 | 0.797 | 0.963 | 1.207 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest5 | `V5_OBJ_4` | Bún · biển hẹp | VIOLATION | 2 | 0.785 | 1.0 | 1.213 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest5 | `V5_OBJ_5` | Biển vàng phía xa | VIOLATION | 1 | 0.797 | 1.0 | 1.218 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest6 | `V6_OBJ_1` | Laptop giá rẻ | VIOLATION | 8 | 0.873 | 1.0 | 1.249 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest6 | `V6_OBJ_2` | Bảng giá trước cột điện | VIOLATION | 3 | 0.725 | 1.0 | 1.187 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest6 | `V6_OBJ_3` | Biển sáng cạnh xe máy | VIOLATION | 2 | 0.644 | 1.0 | 1.156 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest6 | `V6_OBJ_4` | Biển vàng cạnh cột | VIOLATION | 5 | 0.589 | 1.0 | 1.132 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest6 | `V6_OBJ_5` | Biển vàng xa bên phải | VIOLATION | 10 | 0.832 | 1.0 | 1.232 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest6 | `V6_OBJ_7` | Biển đỏ sát lòng đường | VIOLATION | 1 | 0.691 | 1.0 | 1.174 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest6 | `V6_OBJ_8` | Biển vàng bên trái | VIOLATION | 4 | 0.677 | 1.0 | 1.169 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest6 | `V6_OBJ_9` | Biển đỏ sau xe máy | VIOLATION | 7 | 0.806 | 1.0 | 1.221 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest6 | `V6_OBJ_11` | Biển trắng trước cửa hàng | VIOLATION | 12 | 0.691 | 0.975 | 1.167 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest6 | `V6_OBJ_12` | Hộp đèn xanh bên trái | VIOLATION | 6 | 0.766 | 0.975 | 1.198 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest6 | `V6_OBJ_14` | Biển xanh xa bên trái | VIOLATION | 9 | 0.61 | 1.0 | 1.143 | CONFIRMED | **TP** | Ghép được track đã xác nhận. |
| videotest6 | `UNMATCHED_videotest6_T11` | Track #11 đã xác nhận, ngoài các cặp ghép | BACKGROUND | 11 | — | — | — | CONFIRMED | **FP** | FP theo quy ước. Cần kiểm tra độ đầy đủ của nhãn. |

### Đối chiếu hai ROI trên clip thứ nhất

* `V1_OBJ_1` chuyển từ FN (NORMAL) sang TP (CONFIRMED).

Hai ROI dùng cùng nhãn. Đây là so sánh trong mẫu, chưa có tập kiểm tra độc lập.

## 4. Đánh giá cảnh báo theo đối tượng

Một track được tính dương nếu từng đạt CONFIRMED. Ghép một-một trong từng clip. Mỗi nhãn tạo một dòng. Mỗi track dương chưa ghép tạo thêm một FP. TN chỉ cho biết không có cảnh báo ghép với nhãn NORMAL.

| Đại lượng | ROI A | ROI B | Diễn giải |
|---|---:|---:|---|
| Track | 49 | 49 | Tổng số ID theo từng clip, gồm cả track không được chấm |
| Nhãn | 45 | 45 | Mỗi đối tượng tính một lần |
| Nhãn ghép được | 44 | 44 | Đối sánh bằng vị trí và thời gian |
| Dòng đối chiếu | 46 | 46 | TP + FP + FN + TN |
| TP | 39 | 40 | Nhãn VIOLATION có track đã xác nhận |
| FP | 1 | 1 | Xác nhận trên nhãn NORMAL hoặc ngoài cặp ghép |
| Trong FP, số ngoài cặp ghép | 1 | 1 | Cần rà độ đầy đủ của nhãn |
| FN | 4 | 3 | Nhãn VIOLATION thiếu cảnh báo ghép được |
| Trong FN, số không có track ghép | 0 | 0 | Trạng thái UNKNOWN |
| TN | 2 | 2 | Nhãn NORMAL không có cảnh báo ghép được |
| Trong TN, số không có track ghép | 1 | 1 | Trạng thái UNKNOWN |
| Precision | 97.50% | **97.56%** | TP / (TP + FP) · Wilson 95% cho B 87.40% – 99.57% |
| Recall | 90.70% | **93.02%** | TP / (TP + FN) · Wilson 95% cho B 81.39% – 97.60% |
| F1 | 93.98% | **95.24%** | 2TP / (2TP + FP + FN) |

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
| video_test | V1_OBJ_6 | VIOLATION | 13 (`SUSPECTED`) | 13 (`SUSPECTED`) | 13 (`SUSPECTED`) | Ổn định |
| videotesst2 | V2_OBJ_1 | VIOLATION | 1 (`CONFIRMED`) | 1 (`CONFIRMED`) | 1 (`CONFIRMED`) | Ổn định |
| videotesst2 | V2_OBJ_2 | VIOLATION | 3 (`CONFIRMED`) | 3 (`CONFIRMED`) | 3 (`CONFIRMED`) | Ổn định |
| videotesst2 | V2_OBJ_3 | VIOLATION | 5 (`CONFIRMED`) | 5 (`CONFIRMED`) | 5 (`CONFIRMED`) | Ổn định |
| videotesst2 | V2_OBJ_7 | VIOLATION | 2 (`CONFIRMED`) | 2 (`CONFIRMED`) | 2 (`CONFIRMED`) | Ổn định |
| videotesst2 | V2_OBJ_9 | VIOLATION | 4 (`CONFIRMED`) | 4 (`CONFIRMED`) | 4 (`CONFIRMED`) | Ổn định |
| video_test3 | V3_OBJ_1 | VIOLATION | 2 (`CONFIRMED`) | 2 (`CONFIRMED`) | 2 (`CONFIRMED`) | Ổn định |
| video_test3 | V3_OBJ_2 | VIOLATION | 4 (`CONFIRMED`) | 4 (`CONFIRMED`) | 4 (`CONFIRMED`) | Ổn định |
| video_test3 | V3_OBJ_3 | VIOLATION | 3 (`CONFIRMED`) | 3 (`CONFIRMED`) | 3 (`CONFIRMED`) | Ổn định |
| video_test3 | V3_OBJ_4 | VIOLATION | 1 (`CONFIRMED`) | 1 (`CONFIRMED`) | 1 (`CONFIRMED`) | Ổn định |
| video_test3 | V3_OBJ_11 | VIOLATION | 6 (`CONFIRMED`) | 6 (`CONFIRMED`) | 6 (`CONFIRMED`) | Ổn định |
| video_test3 | V3_OBJ_14 | NORMAL | — (`UNKNOWN`) | — (`UNKNOWN`) | — (`UNKNOWN`) | Ổn định |
| video_test3 | V3_OBJ_15 | VIOLATION | 5 (`CONFIRMED`) | 5 (`CONFIRMED`) | 5 (`CONFIRMED`) | Ổn định |
| video_test3 | V3_OBJ_16 | VIOLATION | 13 (`SUSPECTED`) | 13 (`SUSPECTED`) | 13 (`SUSPECTED`) | Ổn định |
| video_test3 | V3_OBJ_17 | VIOLATION | 9 (`SUSPECTED`) | 9 (`SUSPECTED`) | 9 (`SUSPECTED`) | Ổn định |
| videotest4 | V4_OBJ_1 | VIOLATION | 8 (`CONFIRMED`) | 8 (`CONFIRMED`) | 8 (`CONFIRMED`) | Ổn định |
| videotest4 | V4_OBJ_2 | VIOLATION | 3 (`CONFIRMED`) | 3 (`CONFIRMED`) | 3 (`CONFIRMED`) | Ổn định |
| videotest4 | V4_OBJ_3 | VIOLATION | 5 (`CONFIRMED`) | 5 (`CONFIRMED`) | 5 (`CONFIRMED`) | Ổn định |
| videotest4 | V4_OBJ_4 | VIOLATION | 7 (`CONFIRMED`) | 7 (`CONFIRMED`) | 7 (`CONFIRMED`) | Ổn định |
| videotest4 | V4_OBJ_5 | VIOLATION | 6 (`CONFIRMED`) | 6 (`CONFIRMED`) | 6 (`CONFIRMED`) | Ổn định |
| videotest4 | V4_OBJ_6 | VIOLATION | 2 (`CONFIRMED`) | 2 (`CONFIRMED`) | 2 (`CONFIRMED`) | Ổn định |
| videotest4 | V4_OBJ_7 | VIOLATION | 4 (`CONFIRMED`) | 4 (`CONFIRMED`) | 4 (`CONFIRMED`) | Ổn định |
| videotest4 | V4_OBJ_8 | VIOLATION | 1 (`CONFIRMED`) | 1 (`CONFIRMED`) | 1 (`CONFIRMED`) | Ổn định |
| videotest4 | V4_OBJ_9 | VIOLATION | 9 (`CONFIRMED`) | 9 (`CONFIRMED`) | 9 (`CONFIRMED`) | Ổn định |
| videotest5 | V5_OBJ_1 | VIOLATION | 5 (`CONFIRMED`) | 5 (`CONFIRMED`) | 5 (`CONFIRMED`) | Ổn định |
| videotest5 | V5_OBJ_2 | VIOLATION | 4 (`CONFIRMED`) | 4 (`CONFIRMED`) | 4 (`CONFIRMED`) | Ổn định |
| videotest5 | V5_OBJ_3 | VIOLATION | 3 (`CONFIRMED`) | 3 (`CONFIRMED`) | 3 (`CONFIRMED`) | Ổn định |
| videotest5 | V5_OBJ_4 | VIOLATION | 2 (`CONFIRMED`) | 2 (`CONFIRMED`) | 2 (`CONFIRMED`) | Ổn định |
| videotest5 | V5_OBJ_5 | VIOLATION | 1 (`CONFIRMED`) | 1 (`CONFIRMED`) | 1 (`CONFIRMED`) | Ổn định |
| videotest6 | V6_OBJ_1 | VIOLATION | 8 (`CONFIRMED`) | 8 (`CONFIRMED`) | 8 (`CONFIRMED`) | Ổn định |
| videotest6 | V6_OBJ_2 | VIOLATION | 3 (`CONFIRMED`) | 3 (`CONFIRMED`) | 3 (`CONFIRMED`) | Ổn định |
| videotest6 | V6_OBJ_3 | VIOLATION | 2 (`CONFIRMED`) | 2 (`CONFIRMED`) | 2 (`CONFIRMED`) | Ổn định |
| videotest6 | V6_OBJ_4 | VIOLATION | 5 (`CONFIRMED`) | 5 (`CONFIRMED`) | 5 (`CONFIRMED`) | Ổn định |
| videotest6 | V6_OBJ_5 | VIOLATION | 10 (`CONFIRMED`) | 10 (`CONFIRMED`) | 10 (`CONFIRMED`) | Ổn định |
| videotest6 | V6_OBJ_7 | VIOLATION | 1 (`CONFIRMED`) | 1 (`CONFIRMED`) | 1 (`CONFIRMED`) | Ổn định |
| videotest6 | V6_OBJ_8 | VIOLATION | 4 (`CONFIRMED`) | 4 (`CONFIRMED`) | 4 (`CONFIRMED`) | Ổn định |
| videotest6 | V6_OBJ_9 | VIOLATION | 7 (`CONFIRMED`) | 7 (`CONFIRMED`) | 7 (`CONFIRMED`) | Ổn định |
| videotest6 | V6_OBJ_11 | VIOLATION | 12 (`CONFIRMED`) | 12 (`CONFIRMED`) | 12 (`CONFIRMED`) | Ổn định |
| videotest6 | V6_OBJ_12 | VIOLATION | 6 (`CONFIRMED`) | 6 (`CONFIRMED`) | 6 (`CONFIRMED`) | Ổn định |
| videotest6 | V6_OBJ_14 | VIOLATION | 9 (`CONFIRMED`) | 9 (`CONFIRMED`) | 9 (`CONFIRMED`) | Ổn định |

Trạng thái lặp lại trên 45/45 nhãn (100.0%). UNKNOWN cũng có thể lặp lại. Các cảnh báo ngoài nhãn được đếm riêng ở từng lượt.

* Lượt 1 — 40 TP, 1 FP, 3 FN, 2 TN. Có 1 FP ngoài cặp ghép.
* Lượt 2 — 40 TP, 1 FP, 3 FN, 2 TN. Có 1 FP ngoài cặp ghép.
* Lượt 3 — 40 TP, 1 FP, 3 FN, 2 TN. Có 1 FP ngoài cặp ghép.
* **Độ ổn định thông lượng xử lý:** Trial 1: 55.0–71.2 FPS (Ổn định 57.5–76.3 FPS), Trial 2: 43.2–64.5 FPS (Ổn định 45.5–68.4 FPS), Trial 3: 52.2–59.0 FPS (Ổn định 54.7–62.5 FPS).

---

## 5. Ảnh cắt từ clip mô phỏng có nhãn

Ảnh cắt tiêu biểu của lần chạy này nằm trong `artifacts\evaluation\gt_v1_1\verified\video_eval_crops`.
* `artifacts\evaluation\gt_v1_1\verified\video_eval_crops\video_test`: `track_1_conf92.jpg`, `track_2_conf90.jpg`, `track_3_conf89.jpg`, `track_4_conf88.jpg`, `track_5_conf79.jpg`, `track_13_conf48.jpg`
* `artifacts\evaluation\gt_v1_1\verified\video_eval_crops\videotesst2`: `track_1_conf93.jpg`, `track_2_conf89.jpg`, `track_3_conf90.jpg`, `track_4_conf86.jpg`, `track_5_conf78.jpg`
* `artifacts\evaluation\gt_v1_1\verified\video_eval_crops\video_test3`: `track_1_conf92.jpg`, `track_2_conf92.jpg`, `track_3_conf89.jpg`, `track_4_conf94.jpg`, `track_5_conf85.jpg`, `track_6_conf92.jpg`, `track_9_conf66.jpg`, `track_10_conf80.jpg`, `track_13_conf71.jpg`, `track_16_conf42.jpg`
* `artifacts\evaluation\gt_v1_1\verified\video_eval_crops\videotest4`: `track_1_conf92.jpg`, `track_2_conf91.jpg`, `track_3_conf92.jpg`, `track_4_conf87.jpg`, `track_5_conf90.jpg`, `track_6_conf79.jpg`, `track_7_conf66.jpg`, `track_8_conf92.jpg`, `track_9_conf86.jpg`
* `artifacts\evaluation\gt_v1_1\verified\video_eval_crops\videotest5`: `track_1_conf89.jpg`, `track_2_conf85.jpg`, `track_3_conf89.jpg`, `track_4_conf90.jpg`, `track_5_conf92.jpg`
* `artifacts\evaluation\gt_v1_1\verified\video_eval_crops\videotest6`: `track_1_conf92.jpg`, `track_2_conf90.jpg`, `track_3_conf93.jpg`, `track_4_conf92.jpg`, `track_5_conf91.jpg`, `track_6_conf84.jpg`, `track_7_conf86.jpg`, `track_8_conf88.jpg`, `track_9_conf78.jpg`, `track_10_conf87.jpg`, `track_11_conf70.jpg`, `track_12_conf83.jpg`, `track_13_conf25.jpg`, `track_16_conf62.jpg`

---

## 6. Quản Lý Phiên Bản ROI & Mã Băm Toàn Vẹn Dữ Liệu (SHA-256)

Mã băm dùng đối chiếu phiên bản đầu vào của lần chạy này.

* `configs/bytetrack_custom.yaml` — `1c25c9903e64d62b5c77f49de3d62c2eca6c86b3ab4d6d07ebc9334524cc299a`
* `configs/ground_truth/v1.1/labels.json` — `5f63d014a9e773bb29325ff4a2d9a3cff3e1118df728d1029e761f90f0abf50a`
* `configs/roi_video_test.json` — `8c5840b81cd34eaa231a1ed9b7dfc2ad16b4668d8a4acb2c87b4d180bfb99c2c`
* `configs/roi_video_test3.json` — `529ee774742c5d8b5f6a7730dec484f85f0a72755f323e3f9e626b5ae00b9fd9`
* `configs/roi_video_test_version_a.json` — `a47cd6aefe3a88a71af2bf8ffea4b0d61a1b98fd5064e2f60d9e6e96d678500f`
* `configs/roi_video_test_version_b.json` — `8c5840b81cd34eaa231a1ed9b7dfc2ad16b4668d8a4acb2c87b4d180bfb99c2c`
* `configs/roi_video_test_version_c.json` — `eed72b3341b56109434e0b70e10c378542dddf0a7ed6436c72abd67af309766f`
* `configs/roi_videotesst2.json` — `79933d29cf75b569e929dbc1b04ecfd9694b8ff06cab3122b5da89599bbd8263`
* `configs/roi_videotest4.json` — `ae839efc5378a96f6059d53701776395f74d4b93cdb7c9575e4ae24e7af74481`
* `configs/roi_videotest5.json` — `84fdfd88c1bbc32d728430f33f6fbb897e88c87979967611722c671e1aa18c17`
* `configs/roi_videotest6.json` — `1a6c71f3ec1f1e81fd12c9c1ce3b174b0d37f3498c23446ea340345c6cdc2bd2`
* `configs/settings.yaml` — `aa7ad8d9d81f022f3ca4876fb693a95f4ee59eef550274814c7a86db553bea66`
* `models/best.onnx` — `8c3b397d354b47a26cbb63239180bfaec616013ac0dd1e4ac58daf5f9f7ec958`

Danh mục `configs/video_catalog.json` có SHA-256 `bd70576fab39248e31dce5a39cf1e64f7c64ab3734c640d37c7b6b4fa68646b2`. Các mã băm nhận diện nội dung tệp, không chứng minh nguồn quay.
* `data/videos/video test.mp4` — `d37cb2f5605cebde85bb7b03213628753ed9305ba2626a5447e584608593e94e`
* `data/videos/videotesst2.mp4` — `497e1d9cb747747af8c4d09e2667a26e579192a244c33606628c4b300eddaccd`
* `data/videos/video test3.mp4` — `0375333d414cc16354f8eb66aa4742b852f72b790d8e720b764a71404900a755`
* `data/videos/videotest4.mp4` — `156fa7d47972ab0e2c0bb01a35d99fabceb4bbeb3653bda1b569c4be555b2b4f`
* `data/videos/videotest5.mp4` — `901a3af1c6a73e008b6e5e48cf592ade7f34510ef509953618bdaf5883b6dd99`
* `data/videos/videotest6.mp4` — `3188aa577f963cbc9bc023ce00edab93082dcc36713e8f01c29fc516063cd6b2`
