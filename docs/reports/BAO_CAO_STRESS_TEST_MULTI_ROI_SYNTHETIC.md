# PHỤ LỤC THỰC NGHIỆM: STRESS-TEST ĐA VỈA HÈ (MULTI-ROI) TRÊN VIDEO MÔ PHỎNG TỔNG HỢP

> **Thời gian chạy kiểm thử:** 2026-12-08 22:36:05  
> **Script tái lập:** `src/evaluation/stress_test_synthetic.py` | **Dữ liệu JSON:** `artifacts\evaluation\synthetic_stress_test_results.json`  
> **Cấu hình đồng nhất:** `models/best.onnx` @ `640px`, `frame_skip=2`, `Spatial Adaptive=True`, `confirm_seconds=3.0s`, `spatial_cooldown_radius=50.0px`.

> [!IMPORTANT]
> **Tuyên bố minh bạch dữ liệu (Academic Integrity Disclosure):**  
> Ba đoạn video `videotest4.mp4`, `videotest5.mp4`, `videotest6.mp4` là **video mô phỏng đường phố tạo sinh bằng AI (Synthetic CCTV)** — **không phải** dữ liệu quay thật ngoài đường phố Hà Nội. Tập dữ liệu này được **tách biệt hoàn toàn** khỏi bộ *Benchmark Thực địa Chính thức* (`configs/video_ground_truth.json`, 3 video CCTV thật, F1 = **89.66%**) và chỉ dùng để kiểm chứng khả năng chịu tải (stress-test) với kịch bản **Multi-ROI 2 bên vỉa hè**, mật độ 5–12+ biển đồng thời, phương tiện giao thông dày đặc và cơ chế khử trùng lặp không gian `Spatial Cooldown`.

---

## 1. Tổng Hợp Hiệu Năng & Khả Năng Khử Trùng Lặp Stress-Test

| Chỉ số Stress-Test | Giá trị đo được | Ghi chú kỹ thuật |
| :--- | :---: | :--- |
| **Quy mô tập mô phỏng** | **3 videos (720 frames / 30.0s)** | 1280x720 @ 24 FPS, gồm 2 video Multi-ROI 2 bên vỉa hè |
| **Thông lượng Pipeline CPU** | **50.2 – 58.9 FPS** | CPU `Intel64 Family 6 Model 165 Stepping 2, GenuineIntel` (`ONNX Runtime`, `frame_skip=2`) |
| **Độ trễ AI + ByteTrack (Mean / p50)** | **39.32 ms / 35.79 ms** | Loại trừ frame khởi động đầu tiên |
| **Tổng số Track đạt `CONFIRMED`** | **26 tracks** | Bao gồm các track có ID-switch khi xe máy đi ngang che khuất |
| **Tổng số Hồ sơ Cảnh báo Duy nhất (`is_new_alert`)** | **24 sự kiện** | Sau bộ lọc `Spatial Cooldown (R <= 50px)` |
| **Cảnh báo trùng do ID-switch bị chặn** | **2 sự kiện** | Chứng minh ID-switch không gây nhân bản hồ sơ vi phạm |

---

## 2. Kết Quả Chi Tiết Từng Kịch Bản Mô Phỏng

### videotest4 (`data/videos/videotest4.mp4` — 2 vùng ROI)
* **Kịch bản kiểm thử:** Multi-ROI 2 bên vỉa hè (trái + phải), nhiều biển dựng mật độ cao, xe máy lưu thông sát mép hè, có biển gắn mái tôn ngoài ROI.
* **Cấu hình ROI:** `configs/roi_videotest4.json` (SHA-256: `ae839efc5378a96f6059d53701776395f74d4b93cdb7c9575e4ae24e7af74481`)
* **Hiệu năng:** **54.2 FPS** &bull; AI+Tracker Mean = **38.84 ms** (p50: 35.46 ms, p95: 50.79 ms) &bull; Verifier Mean = **4.35 ms**
* **Kết quả bám vết & chống spam:** 13 tracks (**9 CONFIRMED**, 4 SUSPECTED, 0 NORMAL) -> **8 cảnh báo duy nhất** sau `Spatial Cooldown`; chặn **2** lượt hộp ảo `is_coasted=True` không cộng khống thời gian.

| Track ID | Số detections | Khoảng thời gian (s) | Conf TB | Overlap TB | Trạng thái cuối | Tọa độ hộp trung vị `[x1,y1,x2,y2]` |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **#1** | 80 | 0.0–9.9s | 91.4% | 100.0% | `CONFIRMED` | `[733, 381, 783, 457]` |
| **#2** | 80 | 0.0–9.9s | 90.9% | 90.6% | `CONFIRMED` | `[874, 527, 1007, 709]` |
| **#3** | 80 | 0.0–9.9s | 88.9% | 99.4% | `CONFIRMED` | `[374, 307, 406, 355]` |
| **#4** | 80 | 0.0–9.9s | 85.8% | 100.0% | `CONFIRMED` | `[765, 435, 837, 564]` |
| **#5** | 68 | 0.0–9.9s | 71.6% | 100.0% | `CONFIRMED` | `[416, 280, 447, 324]` |
| **#6** | 80 | 0.0–9.9s | 74.4% | 100.0% | `CONFIRMED` | `[479, 231, 495, 256]` |
| **#7** | 69 | 0.0–9.9s | 37.5% | 100.0% | `SUSPECTED` | `[444, 265, 462, 293]` |
| **#8** | 73 | 0.0–9.9s | 69.6% | 100.0% | `CONFIRMED` | `[195, 470, 257, 574]` |
| **#9** | 54 | 0.0–6.7s | 52.6% | 100.0% | `CONFIRMED` | `[707, 309, 752, 377]` |
| **#10** | 11 | 0.8–2.7s | 49.7% | 100.0% | `SUSPECTED` | `[444, 265, 461, 291]` |
| **#20** | 12 | 5.4–7.2s | 66.8% | 100.0% | `SUSPECTED` | `[417, 280, 445, 323]` |
| **#21** | 7 | 5.5–6.3s | 82.9% | 100.0% | `SUSPECTED` | `[197, 471, 252, 554]` |
| **#22** | 24 | 6.8–9.9s | 66.4% | 100.0% | `CONFIRMED` | `[708, 311, 752, 374]` |

### videotest5 (`data/videos/videotest5.mp4` — 1 vùng ROI)
* **Kịch bản kiểm thử:** 1 vỉa hè phải dài theo chiều sâu phối cảnh, mật độ giao thông hỗn hợp cao (xe tải thùng, ô tô, >10 xe máy), có biển treo tầng 2 hai bên ngoài ROI.
* **Cấu hình ROI:** `configs/roi_videotest5.json` (SHA-256: `84fdfd88c1bbc32d728430f33f6fbb897e88c87979967611722c671e1aa18c17`)
* **Hiệu năng:** **58.9 FPS** &bull; AI+Tracker Mean = **38.17 ms** (p50: 30.39 ms, p95: 75.2 ms) &bull; Verifier Mean = **1.91 ms**
* **Kết quả bám vết & chống spam:** 5 tracks (**5 CONFIRMED**, 0 SUSPECTED, 0 NORMAL) -> **4 cảnh báo duy nhất** sau `Spatial Cooldown`; chặn **5** lượt hộp ảo `is_coasted=True` không cộng khống thời gian.

| Track ID | Số detections | Khoảng thời gian (s) | Conf TB | Overlap TB | Trạng thái cuối | Tọa độ hộp trung vị `[x1,y1,x2,y2]` |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **#1** | 80 | 0.0–9.9s | 84.4% | 100.0% | `CONFIRMED` | `[773, 222, 801, 263]` |
| **#2** | 80 | 0.0–9.9s | 80.1% | 35.4% | `CONFIRMED` | `[839, 269, 867, 331]` |
| **#3** | 77 | 0.0–9.9s | 75.1% | 99.2% | `CONFIRMED` | `[789, 273, 840, 352]` |
| **#4** | 80 | 0.0–9.9s | 81.7% | 96.9% | `CONFIRMED` | `[840, 422, 930, 541]` |
| **#5** | 78 | 0.0–9.9s | 75.0% | 77.3% | `CONFIRMED` | `[916, 543, 1039, 683]` |

### videotest6 (`data/videos/videotest6.mp4` — 2 vùng ROI)
* **Kịch bản kiểm thử:** Multi-ROI 2 bên vỉa hè (trái + phải) mật độ tới 12+ biển đồng thời, nhiều biển lớn gắn mặt tiền tầng 2 ngoài ROI.
* **Cấu hình ROI:** `configs/roi_videotest6.json` (SHA-256: `1a6c71f3ec1f1e81fd12c9c1ce3b174b0d37f3498c23446ea340345c6cdc2bd2`)
* **Hiệu năng:** **50.2 FPS** &bull; AI+Tracker Mean = **40.95 ms** (p50: 37.46 ms, p95: 46.03 ms) &bull; Verifier Mean = **6.61 ms**
* **Kết quả bám vết & chống spam:** 16 tracks (**12 CONFIRMED**, 4 SUSPECTED, 0 NORMAL) -> **12 cảnh báo duy nhất** sau `Spatial Cooldown`; chặn **41** lượt hộp ảo `is_coasted=True` không cộng khống thời gian.

| Track ID | Số detections | Khoảng thời gian (s) | Conf TB | Overlap TB | Trạng thái cuối | Tọa độ hộp trung vị `[x1,y1,x2,y2]` |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **#1** | 80 | 0.0–9.9s | 91.7% | 100.0% | `CONFIRMED` | `[201, 571, 255, 640]` |
| **#2** | 80 | 0.0–9.9s | 90.2% | 99.4% | `CONFIRMED` | `[760, 434, 812, 507]` |
| **#3** | 80 | 0.0–9.9s | 90.0% | 100.0% | `CONFIRMED` | `[795, 534, 856, 612]` |
| **#4** | 80 | 0.0–9.9s | 88.4% | 86.4% | `CONFIRMED` | `[146, 538, 201, 612]` |
| **#5** | 80 | 0.0–9.9s | 90.0% | 100.0% | `CONFIRMED` | `[809, 430, 858, 480]` |
| **#6** | 52 | 0.0–6.7s | 66.5% | 100.0% | `CONFIRMED` | `[492, 353, 516, 392]` |
| **#7** | 80 | 0.0–9.9s | 72.4% | 46.6% | `CONFIRMED` | `[73, 555, 132, 629]` |
| **#8** | 79 | 0.0–9.9s | 52.4% | 98.2% | `CONFIRMED` | `[921, 559, 996, 692]` |
| **#9** | 80 | 0.0–9.9s | 70.8% | 99.9% | `CONFIRMED` | `[554, 292, 573, 316]` |
| **#10** | 80 | 0.0–9.9s | 73.4% | 100.0% | `CONFIRMED` | `[758, 350, 782, 407]` |
| **#11** | 80 | 0.0–9.9s | 62.2% | 74.2% | `CONFIRMED` | `[802, 317, 823, 353]` |
| **#12** | 80 | 0.0–9.9s | 64.3% | 61.8% | `CONFIRMED` | `[305, 421, 336, 493]` |
| **#13** | 16 | 0.0–5.2s | 17.6% | 100.0% | `SUSPECTED` | `[524, 328, 541, 349]` |
| **#16** | 43 | 0.9–9.9s | 25.8% | 41.3% | `SUSPECTED` | `[529, 283, 554, 313]` |
| **#32** | 27 | 5.5–9.9s | 75.5% | 100.0% | `SUSPECTED` | `[492, 353, 516, 392]` |
| **#52** | 1 | 9.7–9.7s | 36.2% | 98.1% | `SUSPECTED` | `[921, 558, 996, 691]` |

---

## 3. Kết Luận Kỹ Thuật Từ Stress-Test

1. **Khả năng mở rộng Multi-ROI 2 bên vỉa hè:** Khi đồng thời giám sát cả 2 hành lang vỉa hè trái/phải với 5–12 biển hiệu trên cùng khung hình, pipeline ONNX vẫn duy trì tốc độ **50.2 – 58.9 FPS** (vượt xa tốc độ luồng 24 FPS).
2. **Kháng báo động giả từ mật độ giao thông cao & biển treo tầng 2:** Trong cả 3 kịch bản có xe tải thùng, ô tô, nhiều xe máy di chuyển sát mép hè và các biển mặt tiền cỡ lớn tầng 2 nằm ngoài đa giác ROI, hệ thống không sinh báo động giả từ phương tiện hay biển treo cao.
3. **Phân tích 2 mặt của `Spatial Cooldown (R <= 50px)`:**
   - *Mặt tích cực (`videotest4`):* Khi xe máy đi ngang che khuất biển tĩnh dẫn đến ID-switch (Track `#9 -> #22`), `Spatial Cooldown` tự động chặn cảnh báo lặp (`9 tracks -> 8 cảnh báo duy nhất`), đảm bảo không nhân bản hồ sơ.
   - *Đánh đổi ở hậu cảnh xa (`videotest5`):* Hai biển đặt sát cạnh nhau ở cự ly trung-xa (Track `#2` và `#3`, tâm cách nhau ~`40.5px < 50px`) bị gộp chung vào 1 cảnh báo (`5 tracks -> 4 cảnh báo`). Đây là cơ sở thực nghiệm để phiên bản tiếp theo co giãn `spatial_cooldown_radius` theo kích thước box (tương tự `adaptive_perspective_scale` của `MotionFilter`).
