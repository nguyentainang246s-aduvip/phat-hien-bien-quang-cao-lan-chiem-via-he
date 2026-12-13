# TÀI LIỆU TỔNG QUAN DỰ ÁN DÀNH CHO AI REVIEW & ĐÁNH GIÁ PHẢN BIỆN
## ĐỒ ÁN TỐT NGHIỆP: HỆ THỐNG PHÁT HIỆN BIỂN QUẢNG CÁO LẤN CHIẾM VỈA HÈ QUA CCTV CỐ ĐỊNH

> **Sinh viên thực hiện:** Nguyễn Đức Tài Năng — MSSV: 20224083  
> **Đơn vị:** Đại học Bách Khoa Hà Nội  
> **Thời gian cập nhật:** Tháng 10/2026 (Phiên bản tích hợp Version 2.0)  
> **Mục đích tài liệu:** Hướng dẫn tóm tắt để mô hình AI (Claude, ChatGPT, Gemini,...) nắm bắt nhanh cấu trúc dự án, luồng xử lý và cung cấp nhận xét phản biện khách quan, sâu sắc.

---

## 1. Mục Tiêu & Bản Chất Cốt Lõi Của Đề Tài
* **Bài toán thực tế:** Biển hiệu, biển quảng cáo (standee, biển hộp đèn, biển chân sắt) đặt tràn lan chiếm dụng lối đi bộ trên vỉa hè đô thị tại Việt Nam.
* **Định vị hệ thống:** Đây là **Hệ thống Hỗ trợ Ra Quyết định (Decision Support System - Human-in-the-Loop)**, không phải hệ thống phạt tự động hoàn toàn (do AI không có độ chính xác 100% ngoài thực tế và cần con người có thẩm quyền ký duyệt pháp lý).
* **Mục tiêu kỹ thuật:**
  1. Chạy thời gian thực mượt mà (Real-time $\ge 25\text{ FPS}$) trực tiếp trên **CPU thiết bị biên** (không đòi hỏi GPU đắt tiền).
  2. Giảm thiểu tối đa báo động giả (False Alarms) từ người đi bộ khiêng biển đi ngang, xe cộ, cây cối, hoặc rung lắc camera.
  3. Đảm bảo bảo vệ quyền riêng tư cá nhân (tự động làm mờ mặt người đi đường trên ảnh bằng chứng).
  4. Cung cấp Web Dashboard trực quan cho cán bộ Đội Quản lý Trật tự Đô thị xem xét ảnh toàn cảnh/cận cảnh và duyệt/bác bỏ hồ sơ (kèm lý do phục vụ kiểm toán và tái huấn luyện AI).

---

## 2. Bản Đồ Cấu Trúc Mã Nguồn (Codebase Map)

| Thư mục / File | Vai trò kỹ thuật chính |
| :--- | :--- |
| `main.py` | Điểm khởi nhập (Entry Point) hợp nhất: hỗ trợ các mode `--mode monitor`, `--mode dashboard`, `--mode roi`, `--mode benchmark`. Nạp cấu hình tập trung qua `src/utils/config_loader.py` từ `configs/settings.yaml`. |
| `src/camera/stream_reader.py` | Đọc luồng video/RTSP/Webcam đa luồng (Multi-threaded buffer flush), tự động phục hồi kết nối với **Exponential Backoff** (tối đa 30s/lần, hỗ trợ retry vô hạn 24/7), xử lý lặp video mượt mà. |
| `src/detection/detector.py` | Bọc mô hình YOLO26n (End-to-End NMS-Free) suy luận qua ONNX Runtime (CPU AVX2) hoặc PyTorch. |
| `src/tracking/tracker.py` | Tích hợp ByteTrack (`configs/bytetrack_custom.yaml`) + Spatial Adaptive Thresholding (`0.20` trong ROI / `0.45` ngoài ROI) + Visual Coasting + Static Stitching + co giãn theo `effective_fps` + Garbage Collection 24/7 chống rò rỉ RAM. |
| `src/roi/roi_manager.py` | Quản lý đa giác vỉa hè đa vùng (Multi-ROI), tự động co giãn ma trận tọa độ theo độ phân giải (Resolution Auto-Scaling 720p/1080p/4K) và đồng bộ lại vào `ObjectTracker`. Chạy 0% GPU runtime. |
| `src/roi_drawer.py` | Công cụ đồ họa tương tác cho phép người vận hành click chuột vẽ ROI tĩnh một lần duy nhất cho mỗi camera. |
| `src/violation/checker.py` | **Engine phán quyết hình học kép**: (1) Chân tiếp đất 3 điểm (Left, Center, Right) với dung sai mép `base_margin = 15.0px`; (2) Tỷ lệ đè vỉa hè Shapely $\ge 30\%$. |
| `src/tracking/verifier.py` | **Bộ lọc chuyển động & chuỗi thời gian (`MotionFilter` + `TemporalVerifier`)**: Cửa sổ trượt 1.0s kiểm tra vận tốc ($\le 35.0\text{ px/s}$) và độ dời tâm ($\le 40.0\text{ px}$) để loại bỏ người đi bộ khiêng biển/xe cộ; chặn hoàn toàn hộp ảo `is_coasted=True`; xác nhận vi phạm sau `confirm_seconds = 3.0s` thực; khử trùng lặp không gian ($R \le 50.0\text{px}$) và Cooldown 60s. |
| `src/evidence/saver.py` | Lưu trữ bằng chứng phạt nguội 3 cấp độ vào `artifacts/evidence/`: (1) `records/` ảnh toàn cảnh đóng tem pháp lý + làm mờ khuôn mặt tự động bằng **YuNet ONNX (`cv2.FaceDetectorYN`)**, (2) `crops/` ảnh cận cảnh biển hiệu, và (3) `raw/` khung hình gốc nguyên bản kèm mã băm **`SHA-256`**. |
| `src/database/db.py` | Cơ sở dữ liệu SQLite quản lý bảng `violations` (`status`, `reviewed_by`, `dismiss_reason`, `raw_image_path`, `evidence_sha256`), hàm `verify_evidence_integrity()`, chống trùng lặp xuyên nửa đêm cho hồ sơ `pending`/`confirmed`, kích hoạt **SQLite WAL + `busy_timeout=10000ms`**. |
| `src/dashboard/web_app.py` | **Trung tâm Điều hành Web Tất-cả-trong-Một (Unified Web Application)**: Chạy trên `ThreadingHTTPServer` thuần Python, cấp phát `ObjectTracker` riêng cho từng phiên stream (thread-safe), giới hạn `Content-Length <= 1 MB`, tích hợp API kiểm chứng `GET /api/violations/<id>/verify` cùng 3 phân hệ: Hồ Sơ Phạt Nguội Human-in-the-Loop, Studio Vẽ ROI Vỉa Hè và Studio Phát Video AI Trực Tiếp. |
| `models/best.onnx` | Mô hình YOLO26n End-to-End NMS-Free tối ưu hóa suy luận CPU qua ONNX Runtime (FP32, Dynamic Shape `['batch', 300, 6]`), chuẩn hóa benchmark thực nghiệm tại độ phân giải 640px và hỗ trợ đa phân giải (640/960/1280px). |
| `src/evaluation/evaluate_videos.py`| Script đánh giá tự động toàn chuỗi pipeline trên 3 clip mô phỏng AI có nhãn, trích xuất metrics vào `artifacts/evaluation/` và báo cáo vào `docs/reports/`. |
| `configs/settings.yaml` | Tệp cấu hình tập trung toàn bộ tham số kỹ thuật (ngưỡng conf, overlap, temporal, privacy, edge performance). |
| `docs/` & `artifacts/` | Toàn bộ báo cáo Word (.docx), kế hoạch, tài liệu học tập (`docs/`) và kết quả đánh giá, ảnh crop, thực nghiệm so sánh (`artifacts/`). |

---

## 3. Căn Cứ Pháp Lý & Kết Quả Thực Nghiệm Toàn Hệ Thống

* **Căn cứ pháp lý hiện hành:** Điều 12 Nghị định 168/2024/NĐ-CP (hiệu lực từ 01/01/2025) quy định mức xử phạt 2.000.000đ – 3.000.000đ (cá nhân) và 4.000.000đ – 6.000.000đ (tổ chức) đối với hành vi đặt, treo biển hiệu, biển quảng cáo trên lòng đường, hè phố trái quy định.
* **Định vị bài toán:** Hệ thống đóng vai trò Hỗ trợ Ra Quyết định (DSS - Human-in-the-Loop) vì máy không thể tự động xác minh tính "trái phép" (giấy phép kinh doanh, đề án cho thuê vỉa hè từng địa phương).

Ba clip mô phỏng góc nhìn CCTV do AI tạo từ ảnh có tổng cộng **720 khung hình trong 30,0 giây**. Đối chiếu bằng **YOLO26n ONNX (`models/best.onnx`)** cho 18 dòng gồm 14 nhãn vi phạm, 2 nhãn hợp lệ và 2 dự đoán dư. Ba clip thử tải không tham gia phép tính. Xem [nguồn video](nguon_video.md).
* **Tổng số** gồm 16 nhãn, 21 track, 14 cặp ghép. Có 18 dòng đối chiếu gồm 16 nhãn và 2 cảnh báo chưa ghép.
* **TP** gồm 13 nhãn VIOLATION có track đạt CONFIRMED.
* **FP** gồm 2 cảnh báo không ghép được với nhãn. Cần xem lại độ đầy đủ của nhãn trước khi quy nguyên nhân cho mô hình.
* **FN** là `V2_OBJ_8`. Khoảng nhãn 2,63 giây ngắn hơn ngưỡng 3 giây. Hộp nằm trong `V2_OBJ_2`, chưa xác định được đây là hai biển khác nhau.
* **TN** gồm `V1_OBJ_5` có track NORMAL và `V3_OBJ_14` không ghép được track, trạng thái UNKNOWN. Cả hai đều không có cảnh báo ghép được.
* **Precision** đạt 86,67% (13/15). Wilson 95% tham khảo 62,12%–96,26%.
* **Recall B** đạt 92,86% (13/14). Wilson 95% tham khảo 68,53%–98,73%.
* **Recall A** đạt 85,71% (12/14). Precision và F1 cùng đạt 85,71%.
* **F1-Score toàn hệ thống (Version B):** **89.66%**
* Qua 3 lượt, trạng thái 16/16 nhãn lặp lại. Các track CONFIRMED ngoài cặp ghép được đếm riêng, mỗi lượt có 2. Xem [biên bản](../reports/muc_08_ec61cf0/bao_cao.md) và [số đo CPU từng lượt](../../artifacts/evaluation/system_eval_results.json).
* **Lịch sử Hiệu chuẩn Vùng ROI (Camera Calibration History) & Mã băm toàn vẹn SHA-256:**
  - **Bản chất khoa học:** Việc khoanh vùng ROI vỉa hè là bước hiệu chuẩn camera (Camera Calibration) bắt buộc khi triển khai thực địa cho từng góc máy cố định. Sự thay đổi giữa các phiên bản là bằng chứng khoa học cho thấy hệ thống nhạy cảm với chất lượng hiệu chuẩn không gian, không phải hành vi điều chỉnh để làm đẹp số liệu.
  - **Version A** (`configs/roi_video_test_version_a.json`, 7 đỉnh, SHA-256: `a47cd6aefe3a88a71af2bf8ffea4b0d61a1b98fd5064e2f60d9e6e96d678500f`): Tái dựng ngày 11/10 (từ ghi chép ban đầu ngày 05/10), vẽ hẹp sát mép trong tường nhà khiến biển bạt lớn `V1_OBJ_1` bị xếp `NORMAL` (False Negative) trên YOLO26n (trong khi Standee #3 `V1_OBJ_3` vẫn đạt `CONFIRMED`), đạt Recall baseline **85.71% (12/14)**.
  - **Version B** (`configs/roi_video_test_version_b.json` & `roi_video_test.json`, 8 đỉnh, SHA-256: `8c5840b81cd34eaa231a1ed9b7dfc2ad16b4668d8a4acb2c87b4d180bfb99c2c`): Hoàn thành và đóng băng ngày 08/10 (22:23:56) làm tiêu chuẩn benchmark chính thức; bao trùm đúng không gian vỉa hè thực tế nơi đặt biển, cả `V1_OBJ_1` và Standee #3 (`V1_OBJ_3`, overlap 100.0%) đều đạt `CONFIRMED` (TP), nâng Recall toàn hệ thống lên **92.86% (13/14)**.
  - **Version C** (`configs/roi_video_test_version_c.json`, 6 đỉnh, SHA-256: `eed72b3341b56109434e0b70e10c378542dddf0a7ed6436c72abd67af309766f`): Sinh ngày 12/10 (14:27:30) trong phiên thử nghiệm tính năng vẽ ROI trên Web Studio; việc giản lược bớt đỉnh làm sai lệch góc vỉa hè, khiến overlap của Standee #3 giảm xuống 63.1%; phiên bản này đã được lưu trữ độc lập và loại bỏ để bảo toàn tính đóng băng của Version B.
  - **Ground Truth** (`configs/video_ground_truth.json`, 16 đối tượng) có SHA-256 `0fe2bc9d4c3f49f96210faac97c1f83e2622dbdef8b5ff77065907e5347bd380` sau khi sửa nguồn và mô tả. Mã băm tại thời điểm đo được giữ trong `integrity_hashes` của JSON gốc. Xem [biên bản mục 07](../reports/muc_07_2bdafb0/bao_cao.md).
* **Quy chuẩn đánh giá Benchmark so với Tính năng Web Studio mở rộng:**
  - **Điều kiện đối chiếu** dùng chung tệp nhãn và cấu hình hệ thống cho ROI A và B. Số đo FPS trong các báo cáo lịch sử tùy thuộc lần chạy. Phiên bản mã chấm `object_alert_v2` dùng `total_tracks` cho số track và `evaluation_row_count` cho số dòng.
  - **Tính năng Web Studio mở rộng:** Giao diện Web Dashboard cho phép người dùng thử nghiệm các mức phân giải khác nhau (640px, 960px, 1280px) nhờ mô hình ONNX Dynamic Shape (`['batch', 3, 'height', 'width']`) và điều chỉnh ngưỡng conf (0.10–0.30) để quan sát trực quan mà không làm lỗi runtime.

---

## 4. Gợi Ý Câu Hỏi Cho AI Đánh Giá & Phản Biện (Prompts For AI Reviewer)

Bạn có thể copy một trong các câu hỏi sau để yêu cầu AI nhận xét:

1. **Về Tính Học Thuật & Đề Tài ĐATN:**
   > *"Dựa trên mã nguồn và tài liệu trong gói nén, hãy đóng vai một Giảng viên phản biện Đồ án Tốt nghiệp ngành Khoa học Máy tính / Trí tuệ Nhân tạo. Hãy nhận xét khách quan về tính mới, tính thực tiễn, điểm mạnh và điểm yếu còn tồn đọng của đề tài này."*

2. **Về Khả Năng Phòng Thủ Trước Hội Đồng:**
   > *"Những câu hỏi phản biện hóc búa nhất mà Hội đồng chấm thi có thể đặt ra cho sinh viên trong đề tài này là gì? Đưa ra gợi ý câu trả lời tối ưu nhất cho từng câu hỏi."*

3. **Về Khả Năng Triển Khai Thiết Bị Biên (Edge AI Deployment):**
   > *"Đánh giá tính khả thi khi mang toàn bộ pipeline này lên các thiết bị phần cứng nhúng (như NVIDIA Jetson Orin Nano, Raspberry Pi 5 + Hailo-8 NPU). Cần tối ưu thêm những gì về mặt pipeline và phần mềm?"*

4. **Về Mã Nguồn & Kiến Trúc Phần Mềm:**
   > *"Rà soát các module mã nguồn chính (`checker.py`, `verifier.py`, `web_app.py`, `db.py`, `tracker.py`), chỉ ra các edge cases tiềm ẩn hoặc các điểm có thể tái cấu trúc (refactor) để code đạt chuẩn công nghiệp (Production-ready)."*
