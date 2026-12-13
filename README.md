# Hệ Thống Giám Sát Biển Hiệu / Biển Quảng Cáo Lấn Chiếm Vỉa Hè Qua CCTV Cố Định

> **Đồ án Tốt nghiệp Kỹ sư / Cử nhân Công nghệ Thông tin - Computer Vision & Edge AI**  
> **Mã sinh viên / Mã đề tài:** DATN20224083  
> **Phiên bản hệ thống:** Version 2.0 (Edge-Ready Architecture & Zero-Retraining Enhancements)  
> **Căn cứ pháp lý tham chiếu:** Nghị định 168/2024/NĐ-CP Điều 12 (Xử phạt vi phạm hành vi đặt, treo biển hiệu, biển quảng cáo lấn chiếm lòng đường, hè phố)

---

## 1. Giới thiệu & Kiến trúc Hệ thống

Hệ thống được thiết kế để tự động giám sát, phát hiện dấu hiệu nghi vấn lấn chiếm vỉa hè và lập hồ sơ hỗ trợ Cán bộ Đội Quản lý Trật tự Đô thị thẩm định phạt nguội thông qua hệ thống camera an ninh CCTV cố định.

```mermaid
flowchart TD
    A["Camera CCTV / Video RTSP"] --> B["StreamReader\n(Zero-Latency Frame Buffer)"]
    B --> C["Tầng 1: YOLO26n Detector (v13_clean)\nPhát hiện Bounding Box Biển hiệu"]
    C --> D["Tầng 2: Multi-Object Tracking\n(ByteTrack + Coasting + Static Stitching)"]
    D --> E["Tầng 3: Motion Filter\nLoại trừ Xe cộ & Người bưng bê biển (v > 35px/s)"]
    E --> F["Tầng 4: Spatial Reasoning (Hybrid Checker)\n① 3-Point Ground Contact + ② Overlap Ratio ≥ 30%"]
    F --> G["Tầng 5: Temporal Verification Streak\nĐứng yên liên tục ≥ 3.0s | Conf TB ≥ 40%"]
    G --> H["Lập Hồ Sơ Bằng Chứng Vi Phạm\n(3 lớp ảnh raw/crops/records + SHA-256)"]
    H --> I[("SQLite Database\n(surveillance.db)")]
    I --> J["Web Dashboard Phạt Nguội\n(Cán bộ Đô thị Duyệt / Bác bỏ Hồ sơ)"]
```

### 5 Tầng Phân Tách Trách Nhiệm Chặt Chẽ:
1. **Tầng AI Detection (YOLO26n End-to-End - v13_clean):** Nhận diện vị trí không gian của các vật thể biển hiệu (`signboard`) theo kiến trúc End-to-End NMS-Free. Mô hình **không tự ý kết luận vi phạm**, chỉ cung cấp hộp giới hạn chính xác ($mAP_{50} = 88.65\%$ trên tập Test @960px, $86.33\%$ @640px).
2. **Tầng Tracking Chống Chớp Tắt (Anti-Flicker Tracking):** Cấp phát `Track ID`, sử dụng **Visual Coasting** (đệm hiển thị khi bị che khuất ngắn) và **Spatial Static Stitching** (hàn gắn lại ID cũ cho biển tĩnh khi xuất hiện lại).
3. **Tầng Lọc Chuyển Động (Motion Filtering):** Đo đạc vận tốc tức thời và độ dời tâm trong cửa sổ trượt 1.0 giây để loại trừ triệt để xe buýt/xe tải dán quảng cáo và người bưng bê biển (`[BỎ QUA] DI CHUYỂN`).
4. **Tầng Hình Học Không Gian (Spatial Reasoning):** 
   - **Quy tắc tiếp đất 3 điểm (3-Point Ground Contact):** Chân đế phải cắm trên mặt vỉa hè (loại bỏ biển treo tầng 2 hoặc biển trong nhà).
   - **Tỷ lệ diện tích đè (Overlap Ratio):** $\frac{\text{Area}(\text{Box} \cap \text{ROI})}{\text{Area}(\text{Box})} \ge 30\%$.
5. **Tầng Xác Thực Thời Gian & Thẩm Định Người - Máy (Temporal & Human-in-the-Loop):**
   - Đòi hỏi hành vi lấn chiếm tĩnh liên tục $\ge 3.0$ giây thực.
   - Hồ sơ được lưu ở trạng thái **`PENDING` (Chờ duyệt)** để Cán bộ Trật tự Đô thị xem xét bằng chứng và ra quyết định xử phạt hành chính (`APPROVED` hoặc `REJECTED`).

---

## 2. Các Kỹ Thuật Nâng Cao Mới Tích Hợp (Zero-Retraining Pipeline)

Toàn bộ các giải pháp tối ưu được can thiệp trực tiếp vào tầng logic bám vết và xử lý thời gian thực, **tăng ngay 5 – 10% F1-Score thực nghiệm mà không cần tốn công gán nhãn hay train lại mô hình**:

* **Hysteresis Dual-Thresholding:** Ngưỡng kích hoạt cao ($0.22 - 0.25$) để lọc nhiễu ban đầu; ngưỡng duy trì thấp ($0.08$) để bám vết bền bỉ khi bị che khuất hoặc ánh sáng thay đổi.
* **Track Coasting & Visual Persistence:** Đệm hiển thị tối đa 16 khung hình suy luận (tự động co giãn theo `effective_fps`, suy giảm độ tin cậy $0.94\times$/frame) khi vật thể bị người/xe che khuất chớp nhoáng; hộp đệm ảo (`is_coasted=True`) bị chặn tuyệt đối tại `TemporalVerifier` để không cộng khống vào thời gian vi phạm.
* **Spatial Static Stitching & 24/7 Garbage Collection:** Lưu vết tọa độ biển tĩnh trong 180 frames (co giãn theo `effective_fps`), tự động hàn gắn lại đúng ID cũ sau che khuất và tự thu hồi bộ nhớ các track quá hạn để vận hành RTSP 24/7 không rò rỉ RAM.
* **Containment De-duplication:** Khử xung đột 2 bounding box lồng nhau trên cùng 1 biển ($IoS \ge 75\%$), đảm bảo mỗi biển chỉ có duy nhất 1 nhãn ổn định.
* **Memory-Aware Static Thresholding & Combo Zero-Retraining Nâng Cao:** Giữ bám vết ổn định biển ở hậu cảnh xa kết hợp **Temporal Box Smoothing (EMA $\alpha=0.45$)** ổn định cạnh đáy $y_2$, **Conditional Low-Light CLAHE** tự kích hoạt kênh `L` khi độ sáng `< 65` (`0 ms` ban ngày), **Adaptive Multi-Scale Confirmation (`640px -> 960px`)** định kỳ cho biển nghi vấn độ tin cậy thấp, và **Perspective-Adaptive Spatial Cooldown** (`clamp(0.45 * w, 18, 60)`).
* **Tự động bắt cầu môi trường ảo (`.venv`):** Tự động phát hiện và chuyển tiếp môi trường thực thi trong `main.py` và `src/dashboard/web_app.py`, ngăn chặn lỗi thiếu thư viện `ultralytics`.

---

## 3. Cấu Trúc Thư Mục Dự Án

```
DATN20224083/
├── src/                # Mã nguồn lõi của hệ thống (tách biệt với scripts/ và artifacts/)
│   ├── camera/         # Đọc luồng video/RTSP tự động kết nối lại & flush buffer
│   ├── dashboard/      # Web Dashboard (`web_app.py`) và Streamlit (`app.py`)
│   ├── database/       # SQLite Database Manager với schema migration tự động
│   ├── detection/      # Wrapper chuẩn hóa đầu ra YOLO26n (PyTorch & ONNX Dynamic E2E)
│   ├── evaluation/     # Đánh giá video mô phỏng, Sweep threshold & Benchmark
│   ├── evidence/       # Module trích xuất 3 lớp ảnh (raw/crops/records), đóng dấu và băm SHA-256
│   ├── roi/            # Quản lý đa giác vỉa hè (Multi-ROI, auto-scale resolution)
│   ├── tracking/       # ObjectTracker, TemporalVerifier và MotionFilter
│   ├── utils/          # Bộ đếm FPS, vẽ đồ họa bounding box và HUD badge
│   ├── violation/      # Engine phán quyết vi phạm không gian (3-point + Overlap)
│   └── roi_drawer.py   # Công cụ vẽ đa giác ROI OpenCV
├── configs/            # Tệp cấu hình đa giác vỉa hè (Multi-ROI) & tham số hệ thống
│   ├── settings.yaml          # Tham số toàn cục: tracking, motion, temporal, evidence
│   ├── bytetrack_custom.yaml  # Cấu hình tối ưu cho ByteTrack biển hiệu tĩnh
│   ├── video_ground_truth.json# 16 nhãn trên 3 clip AI
│   └── roi_*.json             # Tọa độ đa giác vỉa hè cho từng camera
├── data/
│   ├── datasets/       # Dữ liệu huấn luyện YOLO v13_clean (2.674 ảnh: 2.140 train, 267 val, 267 test)
│   ├── videos/         # 6 clip AI mô phỏng góc nhìn CCTV
│   ├── images/         # Ảnh mẫu kiểm thử tĩnh
│   └── surveillance.db # Cơ sở dữ liệu SQLite lưu trữ vết vi phạm
├── models/             # Trọng số mô hình đã huấn luyện (best.pt & best.onnx)
├── artifacts/          # Đầu ra sinh tự động & bằng chứng thực nghiệm
│   ├── evidence/       # Ảnh bằng chứng toàn cảnh & crop sinh ra khi chạy
│   ├── evaluation/     # JSON/CSV metrics, biểu đồ, ảnh crop đánh giá video
│   ├── experiments/    # Bộ thực nghiệm so sánh 4 mô hình YOLO & baseline benchmark
│   └── runs/           # Nhật ký/kết quả huấn luyện & kiểm định YOLO
├── docs/               # Tài liệu đồ án, kế hoạch, báo cáo tiến độ, tài liệu học tập
│   ├── overview/       # Tài liệu tổng quan dự án & giới hạn kỹ thuật
│   ├── plans/          # Kế hoạch đồ án, lộ trình & nhật ký tiến độ
│   ├── reports/        # Báo cáo thực nghiệm, báo cáo tuần (.docx/.md/.xlsx)
│   ├── study_guides/   # Tài liệu học tập & roadmap AI
│   └── prompts/        # Prompt đánh giá & phản biện AI
├── scripts/            # Script tiện ích (test_on_image, dataset/, demos/, exporters/)
├── tests/              # Bộ 35 unit test, integration test và regression test tự động (pytest)
├── trash_review/       # Các tệp cũ/trùng lặp/nháp tạm giữ lại để đối soát (kèm README.md)
├── pytest.ini          # Cấu hình `pythonpath = src` cho pytest
├── requirements.txt    # Danh mục thư viện phụ thuộc
└── main.py             # Điểm khởi chạy thống nhất (Unified Entry Point)
```

---

## 4. Hướng Dẫn Cài Đặt & Sử Dụng

### 4.1. Cài đặt Môi trường
Yêu cầu Python 3.10 – 3.12:
```bash
# 1. Tạo môi trường ảo
python -m venv .venv

# 2. Kích hoạt môi trường ảo
.\.venv\Scripts\activate      # Trên Windows
# source .venv/bin/activate   # Trên Linux/macOS

# 3. Cài đặt thư viện phụ thuộc
pip install -r requirements.txt
```

---

### 4.2. Khởi Chạy Web Dashboard Quản Lý Phạt Nguội (Khuyên dùng)
Khởi chạy bảng điều khiển trung tâm tại cổng 8501:
```bash
python main.py --mode dashboard --port 8501
```
* Mở trình duyệt truy cập: **`http://localhost:8501`**
* **Trình phát AI trực tiếp (Live AI Player):** Xem trực tiếp video/RTSP kèm nhận diện bounding box, bộ lọc chuyển động, HUD thống kê. Hỗ trợ tùy chỉnh tức thì:
  * **Tần suất (Frame Skip):** `Skip 0` (Mượt từng khung hình), `Skip 1` hoặc `Skip 2`.
  * **Độ nét suy luận:** `640px`, `960px` hoặc `1280px`.
  * **Độ nhạy AI:** `15% - Cao`, `25% - Chuẩn` hoặc `40% - Khắt khe`.
* **Hồ sơ Phạt nguội (Human-in-the-Loop) & Phân quyền RBAC 3 vai trò:** Tích hợp đăng nhập bằng `HttpOnly Session Cookie` (mật khẩu băm `scrypt`) với 3 vai trò tách bạch trách nhiệm (`admin / admin123`, `canbo / canbo123`, `doitruong / doitruong123`), tự động gắn danh tính cán bộ duyệt chống giả mạo, nút **Kiểm chứng SHA-256**, đối chiếu **Ảnh gốc (Raw)** và tab **Nhật ký Kiểm toán (Audit Trail)** bất biến.
* **Studio Vẽ ROI Vỉa Hè Trực Tuyến:** Vẽ và chỉnh sửa đa giác vỉa hè trực tiếp trên trình duyệt Web.

---

### 4.3. Giám Sát Trực Tiếp Qua Màn Hình OpenCV
```bash
# Giám sát video mẫu (độ nét chuẩn 960px, tối ưu hiển thị)
python main.py --mode monitor --source data/videos/videotesst2.mp4 --imgsz 960

# Giám sát luồng camera giao thông RTSP 24/7 ở chế độ nền (Headless)
python main.py --mode monitor --source "rtsp://admin:pass@192.168.1.10:554/stream1" --config configs/roi_cam1.json --headless
```

---

### 4.4. Cấu Hình Tối Ưu Cho Thiết Bị Biên Yếu (Raspberry Pi 4 / Jetson Nano)
Do biển hiệu là vật thể tĩnh, thiết bị biên không cần chạy 24 FPS liên tục. Sử dụng chiến lược **Suy luận ngắt quãng (1 – 2 FPS)** kết hợp **Độ phân giải cao 960px**:

```bash
python main.py \
  --mode monitor \
  --source rtsp://admin:pass@192.168.1.10:554/stream1 \
  --imgsz 960 \
  --skip-frames 11 \
  --onnx \
  --sync-fps \
  --headless
```
* **`--imgsz 960`**: Bắt trọn các biển hiệu nhỏ và mờ ở hậu cảnh xa.
* **`--skip-frames 11`**: Quét 2 lần/giây (ở video 24 FPS), giảm tần suất gọi suy luận AI đi $12\times$ để phù hợp ngân sách tính toán của CPU thiết bị biên *(lưu ý: tốc độ FPS, mức tải CPU và nhiệt độ thực tế trên Raspberry Pi 4 hiện là cấu hình đề xuất sơ bộ, cần đo kiểm trực tiếp khi có phần cứng thật)*.
* **`--onnx`**: Tăng tốc phần cứng bằng ONNX Runtime CPU AVX2/NEON.
* **`--headless`**: Tắt giao diện đồ họa để tiết kiệm bộ nhớ RAM và tài nguyên CPU.
* **Gói triển khai ARM64 & `systemd` 24/7 sẵn sàng cho Pi 4:** Xem hướng dẫn chi tiết, kịch bản cài đặt `setup_pi4.sh`, cấu hình `systemd` và script đo phần cứng thật `benchmark_pi4.py` tại [`deploy/pi4/README_PI4.md`](deploy/pi4/README_PI4.md).

---

## 5. Kết Quả Huấn Luyện & Đánh Giá Thực Nghiệm

### 5.1. Mô hình YOLO26n End-to-End (Bộ dữ liệu `v13_clean`)
* **Quy mô tập dữ liệu:** **2.674 ảnh** (2.140 train, 267 val, 267 test), **8.097 bounding box** (`signboard`).
* **Độ chính xác bản PyTorch (`models/best.pt`):**
  * **Tập Test (267 ảnh, 718 instances):** `@960px` đạt $mAP_{50} =$ **88.65%**, $mAP_{50-95} =$ **63.56%**, Precision **85.39%**, Recall **83.86%**, F1 **84.62%**; `@640px` đạt $mAP_{50} =$ **86.33%**, $mAP_{50-95} =$ **57.69%**, Precision **88.85%**, Recall **80.99%**, F1 **84.74%**.
  * **Tập Validation (267 ảnh):** `@960px` đạt $mAP_{50} =$ **88.05%**, $mAP_{50-95} =$ **62.58%**, Precision **86.67%**, Recall **82.65%**; `@640px` đạt $mAP_{50} =$ **85.38%**, $mAP_{50-95} =$ **57.05%**, Precision **86.75%**, Recall **79.28%**.
* **Kích thước & độ phức tạp:** **2.375.031 tham số** sau fuse (**2.38M**, **5.3 GFLOPs**; dung lượng **5.44 MB** bản PyTorch `models/best.pt`, **10.10 MB** bản ONNX Dynamic Shape End-to-End NMS-Free `['batch', 300, 6]` tại `models/best.onnx`).

### 5.2. Đánh giá trên video mô phỏng góc nhìn CCTV

Theo khai báo của tác giả, cả 6 clip được tạo bằng AI từ ảnh. **3 clip có nhãn** dùng để tính các chỉ số bên dưới. **3 clip thử tải** chỉ dùng để quan sát hiệu năng và số cảnh báo. Chưa có video thu trực tiếp từ camera ngoài đường. Kết quả không cho biết tỷ lệ báo sai mỗi camera mỗi ngày.

Chạy `python scripts/check_video_catalog.py` từ thư mục gốc để kiểm tra SHA-256, nhóm dữ liệu, tệp ROI và trạng thái 8 clip dự kiến. Xem [nguồn và quy trình nhận clip](docs/overview/nguon_video.md) và [báo cáo đánh giá](docs/reports/BAO_CAO_DANH_GIA_VIDEO_MO_PHONG.md). Các số bên dưới thuộc lần đo đã lưu.

* **Đánh giá toàn hệ thống (`src/evaluation/evaluate_videos.py`, `models/best.onnx` @640px + Zero-Retraining Combo, `frame_skip=2`, đồng bộ `configs/settings.yaml`, 720 frames / 30.0s, 18 dòng đối chiếu)** đạt **13 TP, 2 FP, 1 FN, 2 TN** — System Precision **86.67%** (Wilson 95% CI: `62.1% – 96.3%`), System Recall **92.86% (13/14)** (Wilson 95% CI: `68.5% – 98.7%`), System F1-Score **89.66%**; độ lặp lại trên cùng 3 clip qua 3 lượt chạy **100.0% (18/18 đối tượng)**; thông lượng pipeline **45.4 – 48.8 FPS** (**48.8 – 52.0 FPS** steady-state; độ trễ AI+Tracker trung bình **46.47 ms**; tổng thời gian khung hình infer trung bình **52.62 ms**).
* **Benchmark từng module & Ablation (`main.py --mode benchmark` / `src/evaluation/benchmark.py`, `models/best.onnx` @640px, `frame_skip=0` trên 100 frames `video test.mp4`):** Đạt **22.7 FPS** (Min `10.1`, Max `26.0`; tổng độ trễ E2E **44.04 ms ± 7.65 ms**, riêng AI + ByteTrack **34.97 ms**); Temporal Verifier giảm **99.1%** cảnh báo trùng lặp (từ 339 khung hình vi phạm đơn lẻ xuống 3 sự kiện chốt lưu DB).
* **Phụ lục Stress-Test Multi-ROI trên video mô phỏng tổng hợp (`src/evaluation/stress_test_synthetic.py`, 3 clip AI khác, không có nhãn đối chiếu):** Trên 3 clip mô phỏng đa làn/2 bên vỉa hè (`videotest4–6`, 720 frames / 30.0s, mật độ 5–12 biển/frame), hệ thống duy trì **42.1 – 52.7 FPS** (AI+Tracker mean **47.4 ms**, p50 **41.59 ms**), tăng số cảnh báo vật lý duy nhất từ **24 -> 26** nhờ Multi-Scale `960px` (`videotest4`: `8 -> 9`) và Adaptive Spatial Cooldown (`videotest5`: `4 -> 5`), chi tiết tại `docs/reports/BAO_CAO_STRESS_TEST_MULTI_ROI_SYNTHETIC.md`.

---

## 6. Chạy Kiểm Thử Tự Động (Automated Testing)

Toàn bộ hệ thống được bảo vệ bởi bộ kiểm thử tự động toàn diện:
```bash
pytest tests/
```
**Kết quả kiểm thử:** `33 passed, 1 skipped, 0 warnings (100% PASS)` bao gồm kiểm tra bám vết, lọc chuyển động, chặn hộp ảo Coasting, dọn rác RAM 24/7, lưu bằng chứng 3 lớp & kiểm chứng toàn vẹn `SHA-256`, đăng nhập RBAC 3 vai trò & Audit Trail, bộ 4 kỹ thuật Zero-Retraining, cơ sở dữ liệu SQLite và giao diện dòng lệnh CLI.

---

## 7. Căn Cứ Pháp Lý & Bản Quyền

* **Căn cứ pháp lý:** Tham chiếu Điều 12 Nghị định 168/2024/NĐ-CP của Chính phủ quy định xử phạt vi phạm hành chính trong lĩnh vực trật tự, an toàn giao thông đường bộ đối với hành vi sử dụng trái phép lòng đường, hè phố để đặt, treo biển hiệu, biển quảng cáo.
* **Toàn vẹn chứng cứ:** Hệ thống lưu đồng thời 3 lớp ảnh (`raw/` nguyên bản, `crops/` cận cảnh biển, `records/` toàn cảnh đóng dấu) kèm mã băm **`SHA-256`** trong cơ sở dữ liệu SQLite để phát hiện mọi hành vi chỉnh sửa bằng chứng.
* **Tác giả đề tài:** Nguyễn Đức Tài Năng (Mã SV: 20224083) — Đồ án Tốt nghiệp CNTT.
