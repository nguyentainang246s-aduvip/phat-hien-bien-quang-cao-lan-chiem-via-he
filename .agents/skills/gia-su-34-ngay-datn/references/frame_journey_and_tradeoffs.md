# Tài liệu tham chiếu — Hành trình Frame, Đánh đổi & Khuôn mẫu giải thích Code

## 1. Hành trình xuyên suốt của một frame 1280×720 (Bản v2.0 hiện hành)

Dùng một frame mẫu `1280×720` (24 FPS) và một biển hiệu minh họa có `Track ID` nhất quán (luôn đánh dấu là **ví dụ giả định**) làm trục xuyên suốt:

1. **Nguồn hình & Đọc luồng (`src/camera/stream_reader.py`):** Đọc file video hoặc luồng RTSP, xả frame cũ giữ frame mới nhất, chỉ cấp phát mỗi số thứ tự `_frame_seq` đúng 1 lần (chống khung đóng băng), tách ngưỡng tuổi frame (`MAX_FRAME_AGE_SECONDS`) với khoảng ngắt luồng nền (`MAX_CAPTURE_GAP_SECONDS`), tự kết nối lại theo Exponential Backoff (`2s → 30s`).
2. **Cấu hình thống nhất (`configs/settings.yaml`, `src/utils/config_loader.py`):** Mọi chế độ chạy nạp cùng một bộ tham số theo thứ tự ưu tiên `CLI → YAML → mặc định`.
3. **Nhận diện & Bám vết (`src/tracking/tracker.py`, `src/tracking/session_bytetrack.py`, `models/best.onnx`):**
   - Tiền xử lý ánh sáng: đo độ sáng khung hình, chỉ bật **CLAHE** khi `mean_luma < 65` (`0 ms` ban ngày).
   - Nhận diện **YOLO26n End-to-End Dynamic ONNX** ở `640px` và xác nhận đa tỉ lệ `960px` định kỳ mỗi 16 frame infer khi có đối tượng nghi vấn `conf < 0.42`.
   - **ByteTrack** với bộ đếm ID cô lập theo từng phiên (`SessionByteTracker`), ngưỡng kép Hysteresis (`0.22 / 0.08`), ngưỡng thích ứng không gian (`0.20` trong ROI / `0.45` ngoài ROI), làm mượt **EMA** (`alpha=0.45`), nối ID tĩnh (**Static Stitching**), đệm hiển thị (**Visual Coasting** suy giảm `0.94x`) và dọn rác bộ nhớ 24/7.
4. **Hình học Không gian (`src/roi/roi_manager.py`, `src/roi/geometry.py`, `src/violation/checker.py`):** Co giãn đa giác Multi-ROI tại chỗ khi đổi độ phân giải; kiểm tra 3 điểm đáy (`y2`, biên `15 px`) kết hợp tỷ lệ diện tích đè **Shapely Overlap ≥ 30%**.
5. **Chuyển động & Xác minh Thời gian (`src/tracking/motion_filter.py`, `src/tracking/verifier.py`):**
   - Kiểm tra thứ tự gọi thực tế trong `main.py` và `verifier.process_frame()` (nếu sơ đồ khái niệm đặt `MotionFilter` trước `Spatial Checker` nhưng code chạy `checker.check_multi()` và chặn `is_coasted` trước, phải chỉ rõ cả hai và giải thích vì sao).
   - Lọc đứng yên (`≤ 35 px/s`, `≤ 40 px`, đứng yên `≥ 2.0s`); tích lũy thời gian quan sát thật (`confirm_seconds = 3.0s`, `max_observation_gap_seconds = 1.5s`, `min_observation_ratio = 0.75`, `min_avg_confidence = 0.40`); chặn tuyệt đối hộp ảo `is_coasted=True`; cooldown phối cảnh thích ứng.
6. **Bằng chứng & Lưu trữ nguyên tử (`src/evidence/saver.py`, `src/evidence/recorder.py`, `src/database/db.py`, `src/incident.py`):**
   - Lưu 3 lớp ảnh (`raw/` nguyên bản sạch, `crops/` cận cảnh biển, `records/` toàn cảnh có ROI + khung đỏ + tem `RawSHA`) qua tệp tạm (dọn ảnh lỗi nếu ghi thất bại), khóa toàn vẹn **SHA-256** (`0.854 ms`/ảnh). *(Lưu ý bản hiện tại đã gỡ bỏ làm mờ khuôn mặt YuNet theo phạm vi đồ án).*
   - Ghi **SQLite WAL** (`BEGIN IMMEDIATE`, `busy_timeout=10000`, retry `1/2/4/8s`), khử trùng lặp kết hợp `IoU ≥ 0.40` và độ lệch tâm chuẩn hóa theo kích thước.
7. **Web Dashboard & Thẩm định (`src/dashboard/web_app.py`, `dashboard.css`, `review.js`):** Chạy 100% offline (không CDN), xác thực mật khẩu `Scrypt` + `HttpOnly Cookie`, phân quyền **RBAC 3 vai trò** (`ADMIN / OFFICER / SUPERVISOR`, Separation of Duties), chống ghi đè quyết định đồng thời, Nhật ký Kiểm toán bất biến (`audit_logs`) và chế độ khách xem Video AI không ghi bẩn DB.

---

## 2. Sáu cặp đánh đổi kỹ thuật cốt lõi

Trình bày theo cấu trúc 5 ý: **vì sao chọn A → vì sao không chọn B → được gì → đánh đổi gì → bằng chứng & giới hạn trong đồ án**.

1. **YOLO26n ONNX vs YOLOv8m / RT-DETR:** Nhẹ (`2.38M` fused params, `5.3 GFLOPs`, không DFL, ONNX CPU nhanh hơn PyTorch `+40.6%` FPS); đánh đổi độ chính xác tối đa trên vật thể siêu nhỏ/ban đêm; chưa đo trực tiếp trên Raspberry Pi 4.
2. **Đa giác ROI tĩnh Multi-ROI vs Semantic Segmentation:** Camera CCTV cố định, vẽ 1 lần tốn 0% CPU suy luận và phản ánh đúng ranh giới pháp lý vỉa hè công cộng vs sân riêng; đánh đổi phụ thuộc camera không bị xoay lệch góc.
3. **ByteTrack (`SessionByteTracker`) + Static Stitching tọa độ vs DeepSORT CNN Re-ID:** Biển quảng cáo đứng yên, không đan chéo quỹ đạo như người đi bộ nên Re-ID CNN nặng CPU 2–3× không cần thiết; đánh đổi có thể đổi ID nếu bị che khuất rất lâu vượt bộ nhớ stitching.
4. **Bằng chứng 3 lớp nguyên tử (`raw/crops/records`) + `SHA-256` cục bộ vs chỉ lưu 1 ảnh vẽ đè (hoặc PKI/TSA đầy đủ):** Có ảnh gốc sạch để đối chiếu khi khiếu nại và phát hiện sửa đổi dù chỉ 1 byte (`HASH_MISMATCH_TAMPERED`) trong `< 1 ms` không cần Internet; đánh đổi chưa có ký số chứng thư số CA/TSA và chưa tích hợp ẩn danh khuôn mặt/biển số xe.
5. **SQLite WAL + Python Monolith phân tầng vs Docker / Kafka / PostgreSQL:** Tối ưu RAM/CPU cho Edge Box 1–4 camera, truyền frame trực tiếp trên RAM, chạy 100% offline ổn định lúc bảo vệ; đánh đổi khi mở rộng hàng trăm camera cấp thành phố cần chuyển sang CSDL phân tán.
6. **Human-in-the-Loop (DSS) + RBAC 3 vai trò vs Tự động xuất biên bản phạt 100%:** AI không xác minh được giấy phép sử dụng tạm vỉa hè và Precision trên tập mô phỏng là `86.67%`; đánh đổi cần cán bộ vào duyệt nhưng bộ lọc thời gian giảm `99.1%` số lượt kích hoạt lặp theo khung hình (`439 → 4`) và RBAC + Audit Trail quy trách nhiệm rõ ràng.

---

## 3. Bốn thí nghiệm “Break-and-Observe” an toàn

1. **So sánh độ nhạy & độ phân giải:** Thử đổi `conf` (`25%` vs `30%`) và `imgsz` (`640px` vs `960px`) trên cùng 1 video (mỗi lần đổi đúng 1 biến), ghi quan sát biển xa rồi khôi phục về mặc định.
2. **Kiểm chứng toàn vẹn `SHA-256`:** Chỉ sửa đúng 1 byte trên **bản sao tạm hoặc fixture test** (tuyệt đối không đụng ảnh bằng chứng gốc) để quan sát chuyển từ `VERIFIED_INTACT` sang `HASH_MISMATCH_TAMPERED`.
3. **Kiểm chứng phân quyền RBAC 3 vai trò:** Đăng nhập lần lượt `admin`, `canbo`, `doitruong` trên **DB thử / hồ sơ mẫu**, quan sát hành vi bị chặn `HTTP 403` và giải thích *Separation of Duties*.
4. **Đọc test hồi quy như câu hỏi phản biện:** Kiểm tra số lượng test hiện hành bằng `pytest --collect-only -q` và đọc `tests/test_audit_regressions.py`, `tests/test_live_stream.py`, `tests/test_observation_time.py`, `tests/test_evidence_delivery.py` theo khung: *tình huống lỗi → điều kiện tái hiện → hành vi mong đợi → hàm bảo vệ → điều test chưa chứng minh được*.

---

## 4. Khuôn mẫu 9 bước giải thích đoạn code trọng tâm & Khung phản biện 4 bước

### Giải thích code (9 bước)
1. Vấn đề thực tế cần giải quyết.
2. Nguyên lý hoạt động bằng ngôn ngữ đời thường.
3. Đường dẫn tệp, lớp, hàm, khoảng dòng đã xác minh và từ khóa `Ctrl+F`.
4. Trích đoạn code ngắn vừa đủ.
5. Giải nghĩa bảng biến *(tên, kiểu, ví dụ, ý nghĩa, nguồn)* và từng dòng/cụm lệnh.
6. Input/output và hàm gọi trước/sau.
7. Tác động định tính nếu đổi tham số *(không bịa số liệu định lượng chưa đo)*.
8. 1 câu hỏi Hội đồng dễ hỏi + câu trả lời gợi ý + tệp/chứng cứ cần mở.
9. 1 tình huống nhỏ để người học tự suy luận.

### Khung trả lời phản biện 30–45 giây (4 bước)
1. **Kết luận trực tiếp** ngay câu đầu tiên.
2. **Đưa đúng 1 con số đã xác minh hoặc 1 cơ chế cụ thể trong code** (nêu nguồn).
3. **Thừa nhận trung thực 1 giới hạn** và cách đã khoanh vùng/giảm thiểu.
4. **Mời Hội đồng xem demo sống** (hoặc nêu phép đo tiếp theo nếu là nội dung chưa đo như Pi 4 / CCTV thực địa).
