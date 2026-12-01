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
| `main.py` | Điểm khởi nhập (Entry Point) hợp nhất: hỗ trợ các mode `--mode monitor`, `--mode dashboard`, `--mode roi`, `--mode benchmark`. Tự động nạp `configs/settings.yaml` và thêm `src/` vào `sys.path`. |
| `src/camera/stream_reader.py` | Đọc luồng video/RTSP/Webcam đa luồng (Multi-threaded buffer flush), tự động phục hồi kết nối (Auto-reconnect), xử lý lặp video mượt mà. |
| `src/detection/detector.py` | Bọc mô hình YOLO26n (End-to-End NMS-Free) suy luận qua ONNX Runtime (CPU AVX2) hoặc PyTorch. |
| `src/tracking/tracker.py` | Tích hợp thuật toán ByteTrack (Kalman Filter + liên kết 2 tầng) để duy trì định danh `track_id` ổn định. |
| `src/roi/roi_manager.py` | Quản lý đa giác vỉa hè đa vùng (Multi-ROI), tự động co giãn ma trận tọa độ theo độ phân giải (Resolution Auto-Scaling 720p/1080p/4K). Chạy 0% GPU runtime. |
| `src/roi_drawer.py` | Công cụ đồ họa tương tác cho phép người vận hành click chuột vẽ ROI tĩnh một lần duy nhất cho mỗi camera. |
| `src/violation/checker.py` | **Engine phán quyết hình học kép**: (1) Chân tiếp đất 3 điểm (Left, Center, Right) với dung sai mép 15px; (2) Tỷ lệ đè vỉa hè Shapely $\ge 30\%$. |
| `src/tracking/verifier.py` | **Bộ lọc chuỗi thời gian (Temporal Verifier)**: Cửa sổ trượt vị trí (Sliding Window $\le 80\text{px}$) loại bỏ người đi bộ khiêng biển đi ngang; xác nhận vi phạm sau 15 frames (~3.0s); khử trùng lặp cảnh báo theo bán kính không gian ($R \le 50\text{px}$) và Cooldown 60s. |
| `src/evidence/saver.py` | Lưu trữ bằng chứng phạt nguội 2 cấp độ vào `artifacts/evidence/`: Ảnh toàn cảnh (đóng tem Watermark + làm mờ mặt tự động bằng Haar Cascade) và Ảnh crop riêng tấm biển. |
| `src/database/db.py` | Cơ sở dữ liệu SQLite quản lý bảng `violations` có lưu `status` (pending, confirmed, dismissed, resolved), `reviewed_by`, `dismiss_reason`. Kích hoạt **SQLite WAL Mode**. |
| `src/dashboard/web_app.py` | **Trung tâm Điều hành Web Tất-cả-trong-Một (Unified Web Application)**: Chạy trên `ThreadingHTTPServer` thuần Python, tích hợp 3 phân hệ chính:<br>1. **Hồ Sơ Vi Phạm & Phạt Nguội**: Quy trình duyệt/bác bỏ Human-in-the-Loop, thống kê KPI, lọc theo trạng thái.<br>2. **Studio Vẽ ROI Vỉa Hè Tương Tác**: Cho phép chọn video, click chuột vẽ đa giác vỉa hè trực tiếp trên trình duyệt, lưu tự động sang JSON, kiểm thử tức thì.<br>3. **Studio Phát & Kiểm Thử Video AI Trực Tiếp**: Playlist video click-to-play, truyền phát luồng MJPEG thời gian thực kèm lớp phủ YOLO + ByteTrack + đa giác ROI, HUD đo FPS/vi phạm, điều chỉnh độ nhạy (conf 10%–30%) và độ phân giải (640–1280px) trực tiếp. |
| `models/best.onnx` | Mô hình YOLO26n End-to-End NMS-Free tối ưu hóa suy luận CPU qua ONNX Runtime (FP32, Dynamic Shape `['batch', 300, 6]`), chuẩn hóa benchmark thực nghiệm tại độ phân giải 640px và hỗ trợ đa phân giải (640/960/1280px). |
| `src/evaluation/evaluate_videos.py`| Script đánh giá tự động toàn chuỗi pipeline trên 3 video CCTV thực tế ngoài đời, trích xuất metrics vào `artifacts/evaluation/` và báo cáo vào `docs/reports/`. |
| `configs/settings.yaml` | Tệp cấu hình tập trung toàn bộ tham số kỹ thuật (ngưỡng conf, overlap, temporal, privacy, edge performance). |
| `docs/` & `artifacts/` | Toàn bộ báo cáo Word (.docx), kế hoạch, tài liệu học tập (`docs/`) và kết quả đánh giá, ảnh crop, thực nghiệm so sánh (`artifacts/`). |

---

## 3. Căn Cứ Pháp Lý & Kết Quả Thực Nghiệm Toàn Hệ Thống

* **Căn cứ pháp lý hiện hành:** Điều 12 Nghị định 168/2024/NĐ-CP (hiệu lực từ 01/01/2025) quy định mức xử phạt 2.000.000đ – 3.000.000đ (cá nhân) và 4.000.000đ – 6.000.000đ (tổ chức) đối với hành vi đặt, treo biển hiệu, biển quảng cáo trên lòng đường, hè phố trái quy định.
* **Định vị bài toán:** Hệ thống đóng vai trò Hỗ trợ Ra Quyết định (DSS - Human-in-the-Loop) vì máy không thể tự động xác minh tính "trái phép" (giấy phép kinh doanh, đề án cho thuê vỉa hè từng địa phương).

Kiểm chứng thực nghiệm trên **3 đoạn video camera giám sát thực địa (720 frames, 30.0 giây, 18 tracks đánh giá gồm 14 vi phạm GT, 2 hợp lệ GT, 2 unmatched FP)** tại Hà Nội bằng **YOLO26n ONNX (`models/best.onnx`)**:
* **True Positives (TP):** **13 vụ vi phạm** được hệ thống bắt chính xác (Version B).
* **False Positives (FP):** **2 vụ** (`UNMATCHED_videotesst2_T4` và `UNMATCHED_video_test3_T5` nằm ngoài danh sách Ground Truth 16 đối tượng; không phát sinh báo động giả từ người đi bộ hay xe cộ).
* **False Negatives (FN):** **1 vụ** (`V2_OBJ_8` — biển hiệu cửa hàng ở góc phải cuối khung hình `videotesst2.mp4`, chưa ghép được track).
* **True Negatives (TN):** **2 biển hiệu** (Track #5 thụt sâu trong nhà ở Video 1 với overlap 10.1%; biển gắn tường `V3_OBJ_14` ở Video 3).
* **Độ chính xác toàn hệ thống (System Precision):** **86.67%** (Wilson 95% CI: 62.1%–96.3%)
* **Độ thu hồi toàn hệ thống (System Recall - Version B):** **92.86%** (13/14 vi phạm thực tế, Wilson 95% CI: 68.5%–98.7%)
* **Độ thu hồi toàn hệ thống (System Recall - Version A baseline):** **85.71%** (12/14 vi phạm thực tế, Wilson 95% CI: 60.1%–96.0%; Precision 85.71%, F1-Score 85.71% — hiệu chuẩn ROI Version B nâng Recall từ 85.71% lên 92.86%).
* **F1-Score toàn hệ thống (Version B):** **89.66%**
* **Tốc độ xử lý (Pipeline Throughput):** **59.4 – 62.7 FPS** trên CPU Intel (với `frame_skip=2`, thông lượng ổn định loại trừ frame khởi động: **62.7 – 67.4 FPS**; tần suất suy luận AI: **~19.8 – 20.9 Hz**; độ trễ suy luận AI mean: **33.68 ms**; tổng thời gian khung hình infer mean: **39.3 ms**).
* **Lịch sử Hiệu chuẩn Vùng ROI (Camera Calibration History) & Mã băm toàn vẹn SHA-256:**
  - **Bản chất khoa học:** Việc khoanh vùng ROI vỉa hè là bước hiệu chuẩn camera (Camera Calibration) bắt buộc khi triển khai thực địa cho từng góc máy cố định. Sự thay đổi giữa các phiên bản là bằng chứng khoa học cho thấy hệ thống nhạy cảm với chất lượng hiệu chuẩn không gian, không phải hành vi điều chỉnh để làm đẹp số liệu.
  - **Version A** (`configs/roi_video_test_version_a.json`, 7 đỉnh, SHA-256: `a47cd6aefe3a88a71af2bf8ffea4b0d61a1b98fd5064e2f60d9e6e96d678500f`): Tái dựng ngày 11/10 (từ ghi chép ban đầu ngày 05/10), vẽ hẹp sát mép trong tường nhà (ghi nhận lịch sử trước hiệu chuẩn; `evaluate_videos.py` hiện tại đo Version A baseline đạt Recall 85.71% — 12/14).
  - **Version B** (`configs/roi_video_test_version_b.json` & `roi_video_test.json`, 8 đỉnh, SHA-256: `8c5840b81cd34eaa231a1ed9b7dfc2ad16b4668d8a4acb2c87b4d180bfb99c2c`): Hoàn thành và đóng băng ngày 08/10 (22:23:56) làm tiêu chuẩn benchmark chính thức; bao trùm toàn bộ không gian vỉa hè thực tế nơi đặt biển; Standee #3 đạt overlap 100.0% và chân đế trong vỉa hè -> xác nhận CONFIRMED (TP) tại Frame 73 (3.04s), Recall đạt 92.86% (13/14).
  - **Version C** (`configs/roi_video_test_version_c.json`, 6 đỉnh, SHA-256: `eed72b3341b56109434e0b70e10c378542dddf0a7ed6436c72abd67af309766f`): Sinh ngày 12/10 (14:27:30) trong phiên thử nghiệm tính năng vẽ ROI trên Web Studio; việc giản lược bớt đỉnh làm sai lệch góc vỉa hè, khiến overlap của Standee #3 giảm xuống 63.1%; phiên bản này đã được lưu trữ độc lập và loại bỏ để bảo toàn tính đóng băng của Version B.
  - **Ground Truth** (`configs/video_ground_truth.json`, 16 đối tượng, SHA-256: `a0c788cb7c638b47177c1f995f268c901b29c816ac13446701b852e54229f292`): Đóng băng độc lập, không thay đổi qua các phiên bản ROI.
* **Quy chuẩn đánh giá Benchmark so với Tính năng Web Studio mở rộng:**
  - **Chuẩn hóa Benchmark:** Mọi chỉ số đánh giá chính thức của đề tài (Precision 86.67%, Recall 92.86%, F1 89.66%, 59.4–62.7 FPS) đều được kiểm chứng và đo đạc nghiêm ngặt ở cấu hình chuẩn: `imgsz=640`, `conf_threshold=0.25`, `overlap_threshold=0.30`, `confirm_seconds=3.0s` trên mô hình YOLO26n ONNX (`models/best.onnx`, Dynamic E2E) chạy CPU.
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
