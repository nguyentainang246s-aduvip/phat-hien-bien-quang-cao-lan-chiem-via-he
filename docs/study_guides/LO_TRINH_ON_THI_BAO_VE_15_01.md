# LỘ TRÌNH 5 TUẦN LÀM CHỦ TOÀN DIỆN ĐỒ ÁN ĐỂ BẢO VỆ NGÀY 15/01/2027

> **Đề tài:** Hệ thống phát hiện biển hiệu / biển quảng cáo lấn chiếm vỉa hè qua CCTV cố định (DATN20224083 — Version 2.0)  
> **Thời gian ôn luyện:** 12/12/2026 – 14/01/2027 (**34 ngày = 5 tuần**, bảo vệ chính thức ngày **15/01/2027**)  
> **Mục tiêu:** Không chỉ "chạy được demo", mà **hiểu thấu từ công thức toán, từng dòng code, từng con số thực nghiệm, giới hạn kỹ thuật đến cách phản biện sắc bén** trước Hội đồng.

---

## BẢN ĐỒ TỔNG QUAN 5 TUẦN (TỪ 12/12 ĐẾN 15/01)

```mermaid
flowchart LR
    W1["Tuần 1 (12–18/12)\nKiến trúc 5 Tầng +\nYOLO26n & Dataset"] --> W2["Tuần 2 (19–25/12)\nByteTrack, Hình học,\nThời gian & 8 Zero-Retrain"]
    W2 --> W3["Tuần 3 (26/12–01/01)\n24/7 Edge, YuNet,\nSHA-256, RBAC & Pi 4"]
    W3 --> W4["Tuần 4 (02–08/01)\nSố liệu Thực nghiệm,\nĐồng bộ Word & Slide"]
    W4 --> W5["Tuần 5 (09–14/01)\n12 Câu Phản biện +\nDiễn tập Demo 5 phút"]
```

---

## TUẦN 1 (12/12 – 18/12): LÀM CHỦ KIẾN TRÚC TỔNG THỂ, DỮ LIỆU & TẦNG AI DETECTION

**Mục tiêu tuần 1:** Nhìn bất kỳ sơ đồ hay câu hỏi nào về bài toán, tập dữ liệu và mô hình YOLO26n đều giải thích trôi chảy trong 1 phút.

| Ngày | Nội dung cần nắm chắc | Tệp cần mở đọc / Tự thực hành |
| :--- | :--- | :--- |
| **12–13/12** | **Định vị bài toán & Kiến trúc 5 tầng:** Vì sao đây là hệ thống **Hỗ trợ Ra Quyết định (DSS — Human-in-the-Loop)** chứ không tự động ra biên bản phạt? Căn cứ pháp lý Điều 12 Nghị định **168/2024/NĐ-CP** (`2–3 triệu` cá nhân, `4–6 triệu` tổ chức). | [README.md](file:///c:/Users/Admin/Downloads/DATN20224083/README.md), [AI_PROJECT_OVERVIEW.md](file:///c:/Users/Admin/Downloads/DATN20224083/docs/overview/AI_PROJECT_OVERVIEW.md) |
| **14–15/12** | **Dữ liệu `v13_clean` & Chống rò rỉ dữ liệu:** Quy mô **2.674 ảnh** (`2.140 train / 267 val / 267 test`, **8.097 bbox** 1 lớp `signboard`). Hiểu cách kiểm soát chống data leakage theo gốc tên ảnh (base stem) và tỷ lệ ảnh thực vs ảnh tổng hợp/tăng cường. | `data/datasets/v13_clean/data.yaml`, `scripts/dataset/` |
| **16–17/12** | **Mô hình YOLO26n End-to-End NMS-Free:** Tại sao chọn **YOLO26n** (`2.38M` params sau fuse, `5.3 GFLOPs`, `best.pt 5.44 MB`, `best.onnx 10.10 MB Dynamic Shape ['batch', 300, 6]`) thay vì YOLOv8m/l hay RT-DETR-L? Thuộc kết quả tập Test độc lập: `@960px` ($mAP_{50}=88.65\%$, $mAP_{50-95}=63.56\%$, $F1=84.62\%$); `@640px` ($mAP_{50}=86.33\%$, $F1=84.74\%$). | [detector.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/detection/detector.py), `docs/reports/bao_cao_so_sanh_v2.docx` |
| **18/12** | **Kiến trúc Single Source of Truth:** Hiểu cách `main.py`, `web_app.py`, `evaluate_videos.py`, `benchmark.py` cùng nạp `configs/settings.yaml` qua `config_loader.py` (không bị lệch cấu hình *Split-Brain*). | [settings.yaml](file:///c:/Users/Admin/Downloads/DATN20224083/configs/settings.yaml), [config_loader.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/utils/config_loader.py), [main.py](file:///c:/Users/Admin/Downloads/DATN20224083/main.py) |

**Bài kiểm tra cuối Tuần 1:** Tự vẽ sơ đồ kiến trúc 5 tầng ra giấy A4 và nói lưu loát vai trò từng tầng trong 2 phút không nhìn tài liệu.

---

## TUẦN 2 (19/12 – 25/12): LÀM CHỦ "BỘ NÃO" THUẬT TOÁN (TRACKING, KHÔNG GIAN, THỜI GIAN & 8 KỸ THUẬT ZERO-RETRAINING)

**Mục tiêu tuần 2:** Khi Hội đồng mở trực tiếp code `tracker.py`, `checker.py`, `verifier.py` hỏi *"Hàm này tính cái gì? Tại sao đặt ngưỡng này?"*, bạn trả lời được ngay công thức và ý nghĩa vật lý.

| Ngày | Nội dung cần nắm chắc | Tệp cần mở đọc / Tự thực hành |
| :--- | :--- | :--- |
| **19–20/12** | **Tầng Tracking & 4 kỹ thuật chống nhấp nháy:** ByteTrack 2 vòng (`0.22` kích hoạt / `0.08` duy trì), **Spatial Adaptive** (`0.20` trong ROI tăng Recall / `0.45` ngoài ROI chặn báo giả), **Visual Coasting** (suy giảm `0.94x/frame`, **bị chặn tuyệt đối tại `TemporalVerifier` không cộng khống giờ vi phạm**), **Spatial Static Stitching** (`180f`), **24/7 Garbage Collection** (xóa `track_memory` & `id_mapping` quá hạn), **co giãn theo `effective_fps`**. | [tracker.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/tracking/tracker.py), [bytetrack_custom.yaml](file:///c:/Users/Admin/Downloads/DATN20224083/configs/bytetrack_custom.yaml) |
| **21–22/12** | **Combo 4 kỹ thuật Zero-Retraining nâng cao:** (1) **EMA Box Smoothing** ($\alpha=0.45$, tự tắt khi dịch chuyển $>20\text{px}$); (2) **Conditional Low-Light CLAHE** (chỉ bật kênh `L` không gian LAB khi độ sáng `<65`, ban ngày `0 ms`); (3) **Adaptive Multi-Scale `640 -> 960`** định kỳ mỗi 16 frame infer khi có biển `conf < 0.42`; (4) **Perspective-Adaptive Spatial Cooldown** (`clamp(0.45 * box_width, 18, 50)`). | [tracker.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/tracking/tracker.py), [verifier.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/tracking/verifier.py) |
| **23/12** | **Tầng Hình học Không gian (ROI & Ground Contact):** Vì sao dùng đa giác ROI tĩnh (`0% CPU`) thay vì Semantic Segmentation? Công thức 2 điều kiện đồng thời: (1) Tiếp đất 3 điểm đáy (`left/center/right`, `base_margin=15px`) bằng `cv2.pointPolygonTest`; (2) `Overlap Ratio = Area(Box ∩ ROI) / Area(Box) >= 30%` bằng Shapely. Hiểu cơ chế tự co giãn độ phân giải in-place (`self.polygons[:] = scaled_polys`). | [roi_manager.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/roi/roi_manager.py), [checker.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/violation/checker.py) |
| **24/12** | **Tầng Lọc Chuyển động & Thời gian:** `MotionFilter` (`v <= 35 px/s`, `disp <= 40 px`, cửa sổ `1.0s`, co giãn theo phối cảnh hộp) loại bỏ xe buýt/xe tải dán quảng cáo và người bưng biển. Máy trạng thái `NORMAL -> SUSPECTED -> CONFIRMED` (`confirm_seconds = 3.0s` trên clip mẫu, `30–60s` thực địa 24/7) + Occlusion Decay. | [motion_filter.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/tracking/motion_filter.py), [verifier.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/tracking/verifier.py) |
| **25/12** | **Thực hành đọc hiểu toàn bộ 13 bài test hồi quy:** Chạy `.venv\Scripts\python.exe -m pytest tests/test_audit_regressions.py -v` và đọc từng hàm test để nhớ mọi edge-case kỹ thuật đã xử lý. | [test_audit_regressions.py](file:///c:/Users/Admin/Downloads/DATN20224083/tests/test_audit_regressions.py) |

**Bài kiểm tra cuối Tuần 2:** Giải thích rõ bằng lời 3 tình huống: *(1) Người bê biển đi qua vỉa hè 2 giây rồi biến mất*; *(2) Biển treo tầng 2 chiếu đè lên đa giác ROI*; *(3) Hai biển đặt sát nhau ở xa 40px và 1 biển bị xe máy chắn gây ID-switch*.

---

## TUẦN 3 (26/12 – 01/01): LÀM CHỦ VẬN HÀNH 24/7, PHÁP LÝ CHỨNG CỨ, BẢO MẬT RBAC & THIẾT BỊ BIÊN

**Mục tiêu tuần 3:** Trả lời sắc bén mọi câu hỏi về *"Triển khai thực tế ngoài đời có chạy bền 24/7 không? Có đảm bảo pháp lý và bảo mật không?"*.

| Ngày | Nội dung cần nắm chắc | Tệp cần mở đọc / Tự thực hành |
| :--- | :--- | :--- |
| **26–27/12** | **Đọc luồng Camera & Độ bền 24/7:** Cơ chế luồng nền *Zero-Latency Buffer Flush* (chỉ giữ khung hình mới nhất, không bị tích tụ độ trễ RTSP) và *Exponential Backoff Auto-Reconnect* (`2.0s * 1.5^(k-1)` trần `30.0s`, hỗ trợ retry vô hạn). | [stream_reader.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/camera/stream_reader.py) |
| **28/12** | **Chuỗi Toàn vẹn Chứng cứ & Quyền riêng tư:** Tại sao bỏ Haar Cascade (thiếu XML trên OpenCV 5.0, kém mặt nghiêng) chuyển sang **YuNet ONNX (`cv2.FaceDetectorYN`, 232 KB)**? Quy trình lưu 3 lớp ảnh (`records/` đóng dấu + ROI, `crops/` cận cảnh, `raw/` nguyên bản) + tính mã băm **`SHA-256`** lưu SQLite và kiểm chứng phát hiện sửa 1 byte (`VERIFIED_INTACT` vs `HASH_MISMATCH_TAMPERED`). | [saver.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/evidence/saver.py), [db.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/database/db.py) |
| **29–30/12** | **SQLite WAL, RBAC 3 vai trò & Bảo mật Web:** Hiểu vì sao chọn **SQLite WAL (`busy_timeout=10000`)** + Python monolith thay vì Microservices/Kafka. Hiểu nguyên tắc **Separation of Duties** giữa `ADMIN` (sửa ROI/tài khoản, cấm duyệt phạt), `OFFICER` (duyệt/bác bỏ, cấm mở lại hồ sơ đã đóng & cấm sửa ROI), `SUPERVISOR` (xem Audit Log bất biến, mở lại hồ sơ khiếu nại). Băm mật khẩu `scrypt`, `HttpOnly Cookie`, chặn `HTTP 413` (`>1MB`), `HTTP 403` (Path Traversal & DNS Rebinding), đa tab MJPEG cô lập `ObjectTracker` theo `sid`. | [db.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/database/db.py), [web_app.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/dashboard/web_app.py) |
| **31/12–01/01** | **Kiến trúc triển khai Thiết bị biên (Raspberry Pi 4):** Hiểu gói `deploy/pi4/` (`opencv-python-headless`, `onnxruntime` ARM64 NEON, chiến lược `--skip-frames 11` = `2 Hz` giảm 12x tải AI, `systemd` tự hồi phục + `MemoryMax=1536M`, truy cập LAN qua SSH Tunnel). **Ghi nhớ nguyên tắc trung thực:** khẳng định rõ đây là *gói triển khai & cấu hình thiết kế sẵn sàng*, chưa đo trực tiếp trên bo mạch Pi 4 thật (nếu trước 15/1 chưa có máy). | [README_PI4.md](file:///c:/Users/Admin/Downloads/DATN20224083/deploy/pi4/README_PI4.md), [benchmark_pi4.py](file:///c:/Users/Admin/Downloads/DATN20224083/deploy/pi4/benchmark_pi4.py) |

**Bài kiểm tra cuối Tuần 3:** Tự chạy Web Dashboard (`main.py --mode dashboard`), đăng nhập lần lượt 3 vai trò `canbo` -> `admin` -> `doitruong`, thử cố tình bấm thao tác trái quyền để thấy hệ thống khóa đúng thiết kế.

---

## TUẦN 4 (02/01 – 08/01): LÀM CHỦ SỐ LIỆU THỰC NGHIỆM, HOÀN THIỆN QUYỂN BÁO CÁO WORD & SLIDE

**Mục tiêu tuần 4:** Toàn bộ số liệu trong **Code = JSON = Báo cáo Word = Slide = Lời nói** khớp nhau 100%, không còn 1 con số mâu thuẫn nào.

### Bảng "Số Liệu Vàng" cần thuộc lòng (Phiên bản chốt v2.0)

| Nhóm chỉ số | Con số chính xác (đo thật) | Nguồn đối chiếu trong repo |
| :--- | :--- | :--- |
| **Dataset `v13_clean`** | **2.674 ảnh** (`2.140 / 267 / 267`), **8.097 bbox** | `data/datasets/v13_clean/data.yaml` |
| **Model YOLO26n (Test 267 ảnh)** | `@960px`: **$mAP_{50}=88.65\%$**, $mAP_{50-95}=63.56\%$; `@640px`: **$mAP_{50}=86.33\%$** (`2.38M` params, `5.3 GFLOPs`) | `README.md`, `models/best.onnx` |
| **3 clip AI có nhãn (`evaluate_videos.py`)** | `18 tracks` (`13 TP, 2 FP, 1 FN, 2 TN`), **Precision `86.67%`**, **Recall `92.86%` (`13/14`)**, **F1 `89.66%`**, ổn định **`100%` (3 trials)** | `artifacts/evaluation/system_eval_results.json` |
| **Hiệu chuẩn ROI Video 1 (A vs B)** | Version A (7 đỉnh): Recall **`85.71%` (12/14)** (bỏ sót `V1_OBJ_1`); Version B (8 đỉnh đóng băng): Recall **`92.86%` (13/14)** | `docs/reports/BAO_CAO_DANH_GIA_VIDEO_MO_PHONG.md` |
| **Thông lượng & Độ trễ CPU (i5-10300H)** | `frame_skip=2`: **`45.4 – 48.8 FPS`** (steady `48.8 – 52.0 FPS`, AI+Track mean `46.47 ms`); `frame_skip=0` (`benchmark.py` ONNX): **`22.7 FPS`** (E2E `44.04 ms`, AI `34.97 ms`, giảm spam **`99.1%`**) | `artifacts/evaluation/benchmark_report.md` |
| **Phụ lục Stress-Test Multi-ROI (Synthetic)** | `videotest4–6` (mô phỏng AI, không dùng để tính F1): **`42.1 – 52.7 FPS`**, Combo Zero-Retraining nâng cảnh báo duy nhất từ **`24 -> 26`** (`videotest4: 8->9`, `videotest5: 4->5`) | `docs/reports/BAO_CAO_STRESS_TEST_MULTI_ROI_SYNTHETIC.md` |
| **Kiểm thử tự động (`pytest`)** | **`34 passed, 1 skipped, 0 warnings`** | `tests/` |

### Lịch làm việc Tuần 4
- **02–04/01:** Soát & hoàn thiện **Quyển Báo cáo ĐATN (.docx)**. Dùng Ctrl+F tìm và xóa sạch các cụm cũ nếu còn sót: `YOLOv8n` (khi nói về bản chính thức), `81.4%`, `78.57%`, `Haar Cascade`, `~30% CPU Pi 4`, `<50°C`, `Standee #3 NORMAL`, `Sliding Window 80px`, `15 frames`.
- **05–06/01:** Thiết kế **Slide bảo vệ (.pptx)** gọn sắc nét (~15–18 slide, thời lượng trình bày 10–12 phút):
  1. Đặt vấn đề & Căn cứ pháp lý NĐ 168/2024 (1–2 slide)
  2. Kiến trúc hệ thống 5 tầng & Lý do chọn YOLO26n + ROI tĩnh + SQLite WAL (2–3 slide)
  3. Điểm nhấn kỹ thuật: Quy tắc 3 điểm tiếp đất + Overlap, Motion Filter & 8 kỹ thuật Zero-Retraining (3–4 slide)
  4. Chuỗi chứng cứ pháp lý (YuNet + Raw + `SHA-256`) & Phân quyền RBAC 3 vai trò (2 slide)
  5. Thực nghiệm: Dataset `v13_clean`, 3 clip AI có nhãn (`F1 89.66%`), Ablation (`-99.1%` spam), Stress-Test Multi-ROI (`24->26`) & Gói biên Pi 4 (3–4 slide)
  6. Hạn chế minh bạch & Hướng phát triển (1–2 slide)
- **07–08/01:** Đọc kỹ [known_limitations.md](file:///c:/Users/Admin/Downloads/DATN20224083/docs/overview/known_limitations.md) để nắm chắc mọi giới hạn kỹ thuật (chưa che biển số xe, hình học 2D, cỡ mẫu 30s ban ngày, Pi 4 chưa đo phần cứng thật).

---

## TUẦN 5 (09/01 – 14/01): LUYỆN PHẢN BIỆN & DIỄN TẬP DEMO 5 PHÚT

### 1. Kịch bản Demo 5 Phút "Ăn Điểm Tuyệt Đối" (Luyện chạy mượt ít nhất 5 lần)

| Mốc thời gian | Thao tác trực tiếp trên màn hình | Câu chốt ghi điểm với Hội đồng |
| :---: | :--- | :--- |
| **0:00 – 1:15** | Mở `http://127.0.0.1:8501/?tab=eval` -> Đăng nhập nhanh **`canbo`** -> Chạy **`videotesst2.mp4`** (hoặc `videotest4.mp4` Multi-ROI 2 bên). | *"Hệ thống chạy thuần CPU đạt >45 FPS, áp dụng 8 lớp tối ưu không cần retrain, lọc chuyển động xe máy đi ngang và chỉ chốt `CONFIRMED` sau đủ 3.0s liên tục."* |
| **1:15 – 2:30** | Chuyển sang tab **Hồ sơ vi phạm** -> Mở 1 hồ sơ mới sinh -> Bấm **"Ảnh gốc (Raw)"** so song song với Ảnh đóng dấu -> Bấm **"Kiểm chứng SHA-256"** (hiện **Xanh — Nguyên vẹn 100%**). | *"Mỗi hồ sơ tự động làm mờ mặt bằng YuNet ONNX, lưu song song ảnh gốc nguyên bản và mã băm SHA-256."* |
| **2:30 – 3:30** | Mở 1 cửa sổ PowerShell nhỏ, sửa đúng 1 byte cuối của ảnh bằng chứng đó (hoặc dùng 1 dòng Python đã chuẩn bị sẵn) -> Quay lại Web bấm lại **"Kiểm chứng SHA-256"** -> Hiện **Đỏ `HASH_MISMATCH_TAMPERED`!** | *"Chỉ cần 1 pixel bị chỉnh sửa ngoài hệ thống, kiểm chứng SHA-256 phát hiện ngay lập tức — đảm bảo tính toàn vẹn chứng cứ phạt nguội."* |
| **3:30 – 4:30** | Ở tài khoản **`canbo`**: duyệt/bác bỏ 1 hồ sơ (tên tự đóng dấu `@canbo`, nút *Mở lại* bị khóa). Đăng xuất -> Đăng nhập **`admin`**: chỉ ra nút duyệt bị khóa (*Separation of Duties*) nhưng mở được **Studio ROI** & quản lý tài khoản. Đăng nhập **`doitruong`**: mở lại hồ sơ + mở tab **Kiểm Toán & Phân Quyền** cho Hội đồng thấy toàn bộ vết **Audit Trail**. | *"Hệ thống phân tách chặt quyền kỹ thuật (`ADMIN`), quyền thẩm định (`OFFICER`) và quyền giám sát/mở lại (`SUPERVISOR`) kèm nhật ký kiểm toán bất biến."* |
| **4:30 – 5:00** | (Nếu Hội đồng hỏi kiểm thử) Chạy nhanh `pytest tests/test_audit_regressions.py -v` (~3 giây -> `13 passed`). | *"Toàn bộ 34 bài kiểm thử tự động đều vượt qua với 0 warnings."* |

### 2. Top 12 Câu Hỏi Phản Biện Khó Nhất & Khung Trả Lời Chuẩn 30 Giây

1. ***"Vì sao em chọn YOLO26n thay vì YOLOv8m/l hay RT-DETR có mAP cao hơn?"***
   -> Bài toán hướng đến thiết bị biên CPU giá rẻ (Raspberry Pi 4). YOLO26n kiến trúc End-to-End NMS-Free chỉ `2.38M` params (`5.3 GFLOPs`), đã đạt `mAP50 = 88.65%` (@960) và `F1 toàn hệ thống = 89.66%`. Nút thắt thực tế nằm ở che khuất chân đế, ánh sáng đêm và logic thời gian — không phải dung lượng backbone.
2. ***"Tại sao không dùng Semantic Segmentation tự động tách vỉa hè mà lại vẽ đa giác ROI thủ công?"***
   -> Camera CCTV lắp cố định, vẽ đa giác 1 lần chỉ tốn 30 giây trên Web ROI Studio, chạy runtime `0% CPU`, và quan trọng nhất: **ranh giới pháp lý giữa phần sân nhà dân và hè phố công cộng** cần con người xác định chính xác, mô hình segmentation thường nhầm 2 vùng này.
3. ***"Tại sao không nhúng OCR đọc chữ biển hiệu hay VLM vào luồng thời gian thực?"***
   -> Phạt nguội lấn chiếm vỉa hè chỉ cần chứng minh *vị trí tiếp đất & thời gian chiếm dụng*, ảnh cận cảnh `crop` đã lưu cho cán bộ đọc bằng mắt trong 1 giây. Nhúng OCR/VLM vào CPU biên làm sập tốc độ xuống `<1 FPS` và tăng 1–4 GB RAM không cần thiết.
4. ***"Nếu người bưng biển đi ngang vỉa hè dừng 1 giây rồi đi mất, Visual Coasting có làm phạt oan trên vỉa hè trống không?"***
   -> Không. Hộp ảo `is_coasted=True` chỉ dùng để chống nhấp nháy giao diện và bị suy giảm độ tin cậy `0.94x/frame`; tại `TemporalVerifier`, mọi hộp `is_coasted=True` **bị chặn tuyệt đối** không được tăng thời gian vi phạm hay kích hoạt `CONFIRMED`, và đã có unit test hồi quy ở cả `8 Hz` và `2 Hz`.
5. ***"Xe tải dán quảng cáo dừng đèn đỏ hoặc giao hàng 10–30 giây trên mép hè thì ngưỡng 3.0 giây xử lý thế nào?"***
   -> Ngưỡng `confirm_seconds = 3.0s` dùng để kiểm chứng trên tập clip ngắn 10 giây; ngoài thực địa 24/7 cấu hình `settings.yaml` cho phép nâng lên `30–60s` (biển lấn chiếm thật đứng hàng giờ), đồng thời cơ chế **Human-in-the-Loop** bắt buộc cán bộ `OFFICER` kiểm tra ảnh toàn cảnh trước khi lập biên bản.
6. ***"Hệ thống chạy 24/7 trên luồng RTSP nhiều ngày có bị tràn RAM hay đứt mạng là chết tiến trình không?"***
   -> Không: `ObjectTracker` có **Garbage Collection** thu hồi `track_memory` và `id_mapping` khi track quá hạn; `StreamReader` có **Exponential Backoff** (`2s -> 30s`, hỗ trợ retry vô hạn); SQLite dùng **WAL Mode + `busy_timeout=10000`** chống khóa DB và chống trùng xuyên qua `00:00` nửa đêm; trên Pi 4 có thêm `systemd` (`Restart=always`, `MemoryMax=1536M`).
7. ***"Hai trường hợp FP ở Video 2 (`Track #4`) và Video 3 (`Track #5`) thực chất là vật gì? Và 1 FN ở Video 2 (`V2_OBJ_8`) vì sao bị bỏ sót?"***
   -> Kiểm tra trực tiếp ảnh crop cho thấy `Track #4` và `Track #5` thực chất là **2 biển quảng cáo thật ở hậu cảnh xa nằm trong ROI** mà YOLO26n bắt được nhưng chưa có trong Ground Truth đóng băng từ giai đoạn trước (giữ nguyên GT đóng băng để đảm bảo minh bạch khoa học). Còn `V2_OBJ_8` xuất hiện từ `7.29s – 9.92s` (`2.63s < 3.0s`), tức bị cắt cụt do clip kết thúc sớm (*right-censoring*).
8. ***"Vì sao Version A đạt Recall 85.71% còn Version B đạt 92.86%? Có phải em sửa ROI để làm đẹp số liệu không?"***
   -> Hiệu chuẩn ROI là bước lắp đặt camera bắt buộc. Đề tài công bố minh bạch cả hai phiên bản kèm mã băm **`SHA-256`** đóng băng của từng file ROI và GT (GT không hề đổi). Sự thay đổi nằm ở biển `V1_OBJ_1` (`NORMAL` ở Ver A -> `CONFIRMED` ở Ver B), chứng minh hệ thống nhạy với chất lượng hiệu chuẩn ranh giới vỉa hè.
9. ***"Sáu video có nguồn gốc thế nào và em dùng chúng để đo gì?"***
   -> Cả sáu clip đều được tạo từ ảnh bằng AI theo góc nhìn CCTV. Ba clip có 16 đối tượng gán nhãn, cho F1 89,66% trên mẫu mô phỏng. Ba clip `videotest4–6` chỉ dùng thử tải, ghi nhận 26 cảnh báo sau cooldown. Ba lượt chạy lại cùng clip giúp kiểm tra độ lặp lại. Em chưa có dữ liệu quay trực tiếp để kết luận về hiệu quả ngoài đường.
10. ***"Em đã đo thực tế trên Raspberry Pi 4 chưa? Tốc độ trên Pi 4 bao nhiêu?"***
    -> Trả lời trung thực 100%: Toàn bộ số liệu FPS hiện tại (`45.4–48.8 FPS` skip=2, `22.7 FPS` skip=0) được đo trực tiếp trên CPU laptop `Intel Core i5-10300H`. Với Pi 4, do chưa có phần cứng thật để đo trực tiếp, đề tài đã chuẩn bị hoàn chỉnh gói triển khai ARM64 (`deploy/pi4/` gồm `requirements-pi4.txt`, `setup_pi4.sh`, `systemd` và `benchmark_pi4.py` tự đo FPS/CPU/RAM/nhiệt độ `vcgencmd`) với chiến lược `--skip-frames 11` (`2 Hz`), sẵn sàng đo nghiệm thu ngay khi có bo mạch.
11. ***"Chứng cứ ảnh lưu trên máy tính có thể bị ai đó sửa bằng Photoshop không? Bảo vệ quyền riêng tư thế nào?"***
    -> Khi lưu hồ sơ, hệ thống dùng **YuNet ONNX** làm mờ khuôn mặt người đi đường (không phụ thuộc Haar XML), lưu kèm ảnh gốc `raw/` và tính ngay mã băm **`SHA-256`** ghi vào SQLite. Chỉ cần 1 byte bị sửa trên đĩa, nút *Kiểm chứng SHA-256* trên Web sẽ báo đỏ `HASH_MISMATCH_TAMPERED`. *(Thẳng thắn thừa nhận hạn chế: hiện mới làm mờ khuôn mặt, chưa làm mờ biển số xe).*
12. ***"Nếu triển khai cho UBND Phường/Đội TTĐT, làm sao chống cán bộ tự xóa/bác bỏ hộ hồ sơ cho người quen?"***
    -> Hệ thống áp dụng **RBAC 3 vai trò theo nguyên tắc Separation of Duties**: `ADMIN` chỉ cấu hình ROI/tài khoản (cấm duyệt phạt); `OFFICER` duyệt/bác bỏ nhưng danh tính `@username` được server đóng dấu cứng từ phiên đăng nhập (không sửa được), bắt buộc ghi lý do bác bỏ và không được mở lại/xóa hồ sơ; mọi thao tác đều ghi vào bảng **`audit_logs` bất biến** để `SUPERVISOR` (Đội trưởng) kiểm toán và phát hiện bất thường.

### 3. Checklist Chống Sự Cố Ngày 13–14/01 (48 Giờ Trước Giờ Bảo Vệ)
- [ ] **Đóng băng mã nguồn từ tối 12/01:** Không sửa code mới trong 48 giờ cuối.
- [ ] **Diễn tập nói trọn bài 10 phút + demo 5 phút** với bấm giờ (quay video màn hình 1 bản demo dự phòng 3 phút để đề phòng máy chiếu/máy tính trục trặc đột xuất).
- [ ] **Kiểm tra chạy 100% OFFLINE (tắt Wi-Fi):** Xác nhận Web Dashboard (chú ý biểu tượng FontAwesome nếu phòng bảo vệ mất Wi-Fi vẫn dùng được bình thường), Live AI, kiểm chứng SHA-256, đăng nhập 3 vai trò chạy trơn tru không cần Internet.
- [ ] **Chuẩn bị sẵn 1 hồ sơ mẫu sạch trong DB hôm 14/01** + lệnh PowerShell mở nhanh Web Dashboard.
- [ ] **Ngủ đủ giấc tối 14/01** — bạn đã xây dựng một hệ thống rất bài bản, trung thực và có chiều sâu kỹ thuật thật!

---

## PHỤ LỤC: BẢN ĐỒ PHỦ 100% MÃ NGUỒN DỰ ÁN (CODEBASE COVERAGE CHECKLIST)

Để chắc chắn bạn không bị "hở sườn" khi Hội đồng mở bất kỳ thư mục nào trong repo, toàn bộ tệp Python được chia làm **3 mức độ ưu tiên học**:

### Mức 1 — PHẢI HIỂU SÂU TỪNG HÀM (15 tệp lõi trực tiếp chạy sản phẩm & bảo vệ)
- [ ] [main.py](file:///c:/Users/Admin/Downloads/DATN20224083/main.py) — Điểm vào thống nhất 4 chế độ (`monitor`, `dashboard`, `roi`, `benchmark`), tự động bắt cầu `.venv` Windows/Linux.
- [ ] [src/utils/config_loader.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/utils/config_loader.py) — Single Source of Truth nạp `configs/settings.yaml` đồng nhất cho mọi pipeline.
- [ ] [src/detection/detector.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/detection/detector.py) — Wrapper chuẩn hóa đầu ra YOLO26n (PyTorch & ONNX Dynamic E2E).
- [ ] [src/tracking/tracker.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/tracking/tracker.py) — ByteTrack + Hysteresis + Spatial Adaptive + Coasting + Stitching + 24/7 GC + EMA + CLAHE + Multi-Scale `640->960`.
- [ ] [src/tracking/motion_filter.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/tracking/motion_filter.py) — Lọc vận tốc (`<=35 px/s`) & độ dời (`<=40 px`) theo cửa sổ trượt `1.0s`.
- [ ] [src/tracking/verifier.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/tracking/verifier.py) — Máy trạng thái 3 cấp, chặn hộp ảo `is_coasted=True`, Occlusion Decay, Adaptive Spatial Cooldown.
- [ ] [src/roi/roi_manager.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/roi/roi_manager.py) — Quản lý Multi-ROI & tự co giãn độ phân giải in-place (`self.polygons[:] = scaled_polys`).
- [ ] [src/violation/checker.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/violation/checker.py) — Phán quyết kép 3 điểm tiếp đất (`pointPolygonTest`) + Overlap $\ge 30\%$ (Shapely).
- [ ] [src/camera/stream_reader.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/camera/stream_reader.py) — Luồng nền Zero-Latency Buffer Flush & Exponential Backoff Auto-Reconnect.
- [ ] [src/evidence/saver.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/evidence/saver.py) — Làm mờ khuôn mặt YuNet ONNX (`cv2.FaceDetectorYN`), lưu 3 lớp ảnh (`records/`, `crops/`, `raw/`), tính `SHA-256`.
- [ ] [src/database/db.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/database/db.py) — SQLite WAL, chống trùng xuyên nửa đêm, `verify_evidence_integrity()`, RBAC (`users` + `scrypt`), `audit_logs` bất biến.
- [ ] [src/dashboard/web_app.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/dashboard/web_app.py) — Web Dashboard thuần Python (`ThreadingHTTPServer`), RBAC 3 vai trò (`ADMIN`/`OFFICER`/`SUPERVISOR`), Audit Trail, Live AI MJPEG đa tab, Studio ROI, kiểm chứng `SHA-256` & đối chiếu Raw.
- [ ] [src/evaluation/evaluate_videos.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/evaluation/evaluate_videos.py) — Đánh giá 3 clip AI có nhãn (Hungarian Bipartite Matching, 3 trials, Wilson 95% CI, SHA-256 ROI/GT).
- [ ] [src/evaluation/benchmark.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/evaluation/benchmark.py) — Đo latency từng tầng & Ablation Study (`-99.1%` cảnh báo spam).
- [ ] [src/evaluation/stress_test_synthetic.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/evaluation/stress_test_synthetic.py) — Phụ lục Stress-Test Multi-ROI tách biệt cho `videotest4–6`.

### Mức 2 — CẦN BIẾT VAI TRÒ & LUỒNG CHÍNH (10 tệp còn lại trong `src/` + `deploy/` + 6 script dữ liệu/đo kiểm)
- **Tiện ích lõi trong `src/utils/` & `src/camera/`:**
  - [src/utils/visualizer.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/utils/visualizer.py) — Vẽ khung màu theo trạng thái (`NORMAL`/`SUSPECTED`/`CONFIRMED`/`MOVING`) & HUD góc màn hình.
  - [src/utils/fps_tracker.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/utils/fps_tracker.py) — Tính FPS làm mượt EMA tránh nhảy số hỗn loạn trên HUD.
  - [src/utils/security.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/utils/security.py) — Hàm `mask_source_url()` che mật khẩu luồng `rtsp://user:***@ip` khi ghi log.
  - [src/camera/video_reader.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/camera/video_reader.py) — Lớp đọc tệp video gọn nhẹ cho các bài test và script kiểm thử.
- **Công cụ giao diện phụ & đánh giá bổ trợ trong `src/`:**
  - [src/roi_drawer.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/roi_drawer.py) — Công cụ OpenCV vẽ Multi-ROI bằng chuột (`--mode roi --opencv`).
  - [src/dashboard/app.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/dashboard/app.py) — Giao diện phụ bằng Streamlit (bản chính thức dùng `web_app.py`).
  - [src/evaluation/sweep_threshold.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/evaluation/sweep_threshold.py), [eval_system.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/evaluation/eval_system.py), [run_system_eval.py](file:///c:/Users/Admin/Downloads/DATN20224083/src/evaluation/run_system_eval.py) — Kịch bản quét ngưỡng (`conf`/`overlap`) chứng minh lý do chọn `conf=0.25`, `overlap=0.30`.
- **Triển khai biên Pi 4 & Kiểm thử tự động:**
  - `deploy/pi4/` (`setup_pi4.sh`, `requirements-pi4.txt`, `surveillance-*.service`, `install_services.sh`, `benchmark_pi4.py`).
  - `tests/` (12 tệp = 35 test cases: `test_audit_regressions.py`, `test_enhancements_pipeline.py`, `test_main_cli.py`, `test_temporal_verifier.py`, `test_violation_checker.py`, `test_tracker.py`, `test_detector.py`, `test_database.py`, `test_evidence_saver.py`, `test_stream_reader.py`, `test_benchmark.py`, `test_modules.py`).
- **6 script quan trọng về dữ liệu & huấn luyện trong `scripts/`:**
  - `scripts/train_colab.py` (kịch bản train trên Colab), `scripts/eval_test_set.py` (đánh giá tập Test 267 ảnh), `scripts/verify_perceptual_hash.py` (kiểm tra chống trùng/rò rỉ dữ liệu), `scripts/dataset/{clean_dataset.py, validate_dataset.py, verify_annotations.py}` (làm sạch & xác thực nhãn YOLO).

### Mức 3 — CHỈ CẦN BIẾT TỒN TẠI, KHÔNG CẦN HỌC THUỘC CODE (Script phụ trợ & lịch sử)
- `scripts/demos/*` (8 bài demo học OpenCV/YOLO giai đoạn khởi động đồ án).
- `scripts/exporters/*` (các script Python dùng để xuất nhanh báo cáo Word theo tuần trong quá trình làm đồ án).
- Các script tiện ích một lần (`check_env.py`, `create_sample_video.py`, `seed_today_violations.py`, `reorganize_dataset.py`, ...).
