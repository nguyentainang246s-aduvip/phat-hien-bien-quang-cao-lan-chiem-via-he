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
    G --> H["Lập Hồ Sơ Bằng Chứng Vi Phạm\n(Tự động làm mờ mặt + Watermark thời gian)"]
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
* **Track Coasting & Visual Persistence:** Đệm hiển thị 16 khung hình (~2.2 giây trên Web) khi vật thể bị người/xe che khuất chớp nhoáng, chấm dứt hoàn toàn hiện tượng biển bị chớp tắt.
* **Spatial Static Stitching:** Lưu vết tọa độ biển tĩnh trong 180 frames; tự động hàn gắn lại đúng ID cũ khi biển lộ ra sau che khuất dài, không làm reset bộ đếm thời gian vi phạm.
* **Containment De-duplication:** Khử xung đột 2 bounding box lồng nhau trên cùng 1 biển ($IoS \ge 75\%$), đảm bảo mỗi biển chỉ có duy nhất 1 nhãn ổn định.
* **Memory-Aware Static Thresholding:** Giữ bám vết ổn định cho cả các biển nhỏ ở hậu cảnh xa (như Track #12) ngay cả khi độ tin cậy dao động quanh ngưỡng kích hoạt.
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
│   ├── evaluation/     # Đánh giá video thực địa, Sweep threshold & Benchmark
│   ├── evidence/       # Module trích xuất, làm mờ mặt (Privacy) và đóng dấu ảnh vi phạm
│   ├── roi/            # Quản lý đa giác vỉa hè (Multi-ROI, auto-scale resolution)
│   ├── tracking/       # ObjectTracker, TemporalVerifier và MotionFilter
│   ├── utils/          # Bộ đếm FPS, vẽ đồ họa bounding box và HUD badge
│   ├── violation/      # Engine phán quyết vi phạm không gian (3-point + Overlap)
│   └── roi_drawer.py   # Công cụ vẽ đa giác ROI OpenCV
├── configs/            # Tệp cấu hình đa giác vỉa hè (Multi-ROI) & tham số hệ thống
│   ├── settings.yaml          # Tham số toàn cục: tracking, motion, temporal, evidence
│   ├── bytetrack_custom.yaml  # Cấu hình tối ưu cho ByteTrack biển hiệu tĩnh
│   ├── video_ground_truth.json# Nhãn chuẩn thực nghiệm 3 video CCTV
│   └── roi_*.json             # Tọa độ đa giác vỉa hè cho từng camera
├── data/
│   ├── datasets/       # Dữ liệu huấn luyện YOLO v13_clean (2.674 ảnh: 2.140 train, 267 val, 267 test)
│   ├── videos/         # Video CCTV thực tế kiểm thử (video test, videotesst2, ...)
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
├── tests/              # Bộ 21 unit test và integration test tự động (pytest)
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
* **Hồ sơ Phạt nguội (Human-in-the-Loop):** Xem chi tiết ảnh phóng to vi phạm, ảnh toàn cảnh có tem pháp lý; duyệt (`APPROVED`) hoặc bác bỏ (`REJECTED`) hồ sơ vi phạm.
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
* **`--skip-frames 11`**: Quét 2 lần/giây (ở video 24 FPS), giảm tải CPU $12\times$. Mức tải CPU Raspberry Pi 4 chỉ **~30%**, máy chạy mát mẻ ($<50^\circ\text{C}$) bền bỉ 24/7.
* **`--onnx`**: Tăng tốc phần cứng bằng ONNX Runtime CPU AVX2/NEON.
* **`--headless`**: Tắt giao diện đồ họa, tiết kiệm 20% RAM và CPU.

---

## 5. Kết Quả Huấn Luyện & Đánh Giá Thực Nghiệm

### 5.1. Mô hình YOLO26n End-to-End (Bộ dữ liệu `v13_clean`)
* **Quy mô tập dữ liệu:** **2.674 ảnh** (2.140 train, 267 val, 267 test), **8.097 bounding box** (`signboard`).
* **Độ chính xác bản PyTorch (`models/best.pt`):**
  * **Tập Test (267 ảnh, 718 instances):** `@960px` đạt $mAP_{50} =$ **88.65%**, $mAP_{50-95} =$ **63.56%**, Precision **85.39%**, Recall **83.86%**, F1 **84.62%**; `@640px` đạt $mAP_{50} =$ **86.33%**, $mAP_{50-95} =$ **57.69%**, Precision **88.85%**, Recall **80.99%**, F1 **84.74%**.
  * **Tập Validation (267 ảnh):** `@960px` đạt $mAP_{50} =$ **88.05%**, $mAP_{50-95} =$ **62.58%**, Precision **86.67%**, Recall **82.65%**; `@640px` đạt $mAP_{50} =$ **85.38%**, $mAP_{50-95} =$ **57.05%**, Precision **86.75%**, Recall **79.28%**.
* **Kích thước & độ phức tạp:** **2.375.031 tham số** sau fuse (**2.38M**, **5.3 GFLOPs**; dung lượng **5.44 MB** bản PyTorch `models/best.pt`, **10.10 MB** bản ONNX Dynamic Shape End-to-End NMS-Free `['batch', 300, 6]` tại `models/best.onnx`).

### 5.2. Đánh giá Thực nghiệm trên 3 Video CCTV Thực tế & Benchmark Pipeline
* **Đánh giá toàn hệ thống (`src/evaluation/evaluate_videos.py`, `models/best.onnx` @640px, 720 frames / 30.0s, 18 tracks):** Đạt **13 TP, 2 FP, 1 FN, 2 TN** — System Precision **86.67%**, System Recall **92.86% (13/14)**, System F1-Score **89.66%**; độ ổn định phán quyết qua 3 lần chạy **100.0% (18/18 đối tượng)**; thông lượng pipeline **59.4 – 62.7 FPS** (**62.7 – 67.4 FPS** steady-state).
* **Benchmark từng module & Ablation (`src/evaluation/benchmark.py`, `models/best.pt` @640px trên `video test.mp4`):** Đạt **19.1 FPS** (tổng độ trễ E2E **52.29 ms**); Temporal Verifier giảm **99.1%** cảnh báo trùng lặp (từ 339 khung hình vi phạm đơn lẻ xuống 3 sự kiện chốt lưu DB).

---

## 6. Chạy Kiểm Thử Tự Động (Automated Testing)

Toàn bộ hệ thống được bảo vệ bởi bộ kiểm thử tự động toàn diện:
```bash
pytest tests/
```
**Kết quả kiểm thử:** `21 passed, 1 skipped (100% PASS)` bao gồm kiểm tra bám vết, lọc chuyển động, khử trùng lặp, cơ sở dữ liệu SQLite và giao diện dòng lệnh CLI.

---

## 7. Căn Cứ Pháp Lý & Bản Quyền

* **Căn cứ pháp lý:** Tham chiếu Điều 12 Nghị định 168/2024/NĐ-CP của Chính phủ quy định xử phạt vi phạm hành chính trong lĩnh vực trật tự, an toàn giao thông đường bộ đối với hành vi sử dụng trái phép lòng đường, hè phố để đặt, treo biển hiệu, biển quảng cáo.
* **Quyền riêng tư:** Hệ thống tích hợp sẵn tính năng tự động làm mờ khuôn mặt người đi đường trên mọi ảnh chụp bằng chứng nhằm tuân thủ các quy định bảo vệ dữ liệu cá nhân.
* **Tác giả đề tài:** Nguyễn Đức Tài Năng (Mã SV: 20224083) — Đồ án Tốt nghiệp CNTT.
