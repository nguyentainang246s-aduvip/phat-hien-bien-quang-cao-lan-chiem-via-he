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
    I --> J["Web Dashboard\n(Cán bộ duyệt hoặc bác bỏ cảnh báo)"]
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

* **Ngưỡng bám vết** dùng mức kích hoạt 0,22 trong ROI và 0,45 ngoài ROI theo cấu hình mặc định. Ngưỡng duy trì là 0,08 cho track đủ điều kiện. Tùy chọn `--conf` đồng bộ ngưỡng kích hoạt với sàn trong ROI.
* **Track Coasting & Visual Persistence:** Đệm hiển thị tối đa 16 khung hình suy luận (tự động co giãn theo `effective_fps`, suy giảm độ tin cậy $0.94\times$/frame) khi vật thể bị người/xe che khuất chớp nhoáng; hộp đệm ảo (`is_coasted=True`) bị chặn tuyệt đối tại `TemporalVerifier` để không cộng khống vào thời gian vi phạm.
* **Spatial Static Stitching & 24/7 Garbage Collection:** Lưu vết tọa độ biển tĩnh trong 180 frames (co giãn theo `effective_fps`), tự động hàn gắn lại đúng ID cũ sau che khuất và tự thu hồi bộ nhớ các track quá hạn để vận hành RTSP 24/7 không rò rỉ RAM.
* **Containment De-duplication:** Khử xung đột 2 bounding box lồng nhau trên cùng 1 biển ($IoS \ge 75\%$), đảm bảo mỗi biển chỉ có duy nhất 1 nhãn ổn định.
* **Hậu xử lý** dùng EMA với hệ số 0,45. CLAHE chỉ chạy khi độ sáng trung bình lấy mẫu dưới 65. Tracker thường yêu cầu 640 px và định kỳ yêu cầu 960 px. Bán kính chống lặp thích ứng theo bề rộng hộp, trong khoảng 18–50 px theo cấu hình hiện tại.
* **Tự động bắt cầu môi trường ảo (`.venv`):** Tự động phát hiện và chuyển tiếp môi trường thực thi trong `main.py` và `src/dashboard/web_app.py`, ngăn chặn lỗi thiếu thư viện `ultralytics`.

---

## 3. Cấu Trúc Thư Mục Dự Án

```
DATN20224083/
├── src/                # Mã nguồn lõi của hệ thống (tách biệt với scripts/ và artifacts/)
│   ├── camera/         # Đọc luồng video/RTSP tự động kết nối lại & flush buffer
│   ├── dashboard/      # Dashboard cục bộ, CSS và JavaScript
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

### 4.2. Web Dashboard hỗ trợ duyệt hồ sơ

Chạy từ thư mục gốc rồi mở [Dashboard cục bộ](http://127.0.0.1:8501).

```bash
python main.py --mode dashboard --port 8501
```

Khi trình diễn, có thể tách riêng CSDL và ảnh để tránh trộn hồ sơ thử với lần chạy trước. Lệnh sau vẫn dùng chung cấu hình ROI. Không lưu thay đổi ROI nếu chỉ muốn xem.

```bash
python main.py --mode dashboard --port 8501 --db data/demo_dashboard.db --evidence-dir artifacts/demo_dashboard
```

- **Chỉ xem** cho phép xem hồ sơ và phát video. Luồng AI mở khi chưa đăng nhập sẽ không ghi hồ sơ. Xem [tài liệu tài khoản mẫu](taikhoan%26terminal/Tai_Khoan_RBAC_va_Lenh_Terminal_Trien_Khai.docx) nếu cần đăng nhập để trình diễn. Không công khai máy chủ demo có tài khoản mặc định.
- **Video AI** phát tệp trong `data/videos`. Chọn chế độ và thông số trước khi bấm vào tệp. Video gốc chỉ phát hình. Lớp phủ AI khi đã đăng nhập có thể ghi hồ sơ chờ duyệt. Tùy chọn **Ghi nhận lại** bỏ qua chống trùng, chỉ dùng khi chủ động thử trên dữ liệu tách riêng. Rời tab sẽ dừng trình phát. MJPEG không hỗ trợ tạm dừng tại cùng một khung như video gốc.
- **Cấu hình trình diễn** lấy mặc định từ YAML. Có thể thử bỏ qua 3 khung trên CPU theo mục 09. Các mức 0, 1, 2, 3, 5, 11 chỉ áp dụng cho trình phát. Chưa có phép đo xác nhận trên Pi 4.
- **Hồ sơ** cho phép lọc theo ngày và trạng thái. Gõ `#5` để tìm đúng mã hồ sơ hoặc nhập tên camera hay `track 5`. Ô tìm kiếm áp dụng cho tối đa 300 hồ sơ vừa tải, hiển thị 12 thẻ mỗi lượt. Bấm ảnh để phóng to, **So ảnh gốc** để đối chiếu và **Kiểm tra SHA-256** để so mã băm của ảnh có lớp phủ với CSDL.
- **Phân quyền** cho phép cán bộ và đội trưởng duyệt, bác bỏ hoặc đánh dấu đã xử lý. Chỉ đội trưởng được mở lại hồ sơ đã đóng. Quản trị viên quản lý tài khoản và lưu ROI, không duyệt hồ sơ. Nhật ký dành cho đội trưởng và quản trị viên. Khi có xung đột, hủy thao tác rồi làm mới để xem quyết định trước đó.
- **Tài nguyên ngoại tuyến** gồm `src/dashboard/dashboard.css` và `src/dashboard/review.js`. Giữ hai tệp này bên cạnh `web_app.py` khi sao chép dự án. Khởi động lại Dashboard sau khi cập nhật.

Xem [ảnh giao diện, kịch bản trình diễn và biên bản kiểm tra mục 10](docs/reports/muc_10_bd187e2/bao_cao.md).

---

### 4.3. Giám Sát Trực Tiếp Qua Màn Hình OpenCV
```bash
# Giám sát video mẫu (độ nét chuẩn 960px, tối ưu hiển thị)
python main.py --mode monitor --source data/videos/videotesst2.mp4 --imgsz 960

# Giám sát luồng camera giao thông RTSP 24/7 ở chế độ nền (Headless)
python main.py --mode monitor --source "rtsp://admin:pass@192.168.1.10:554/stream1" --config configs/roi_cam1.json --headless
```

---

### 4.4. Cấu hình thử trên CPU và thiết bị biên

Với clip 24 FPS, cấu hình mặc định `frame_skip=2` xử lý 8 mẫu/giây video. Để thử nhịp 6 mẫu/giây, thêm `--skip-frames 3` vào lệnh monitor. Ví dụ sau dùng clip mô phỏng và tách nơi lưu dữ liệu thử.

```bash
python main.py --mode monitor --source data/videos/videotesst2.mp4 --config configs/roi_videotesst2.json --onnx --imgsz 640 --skip-frames 3 --sync-fps --headless --db artifacts/demo09.db --evidence-dir artifacts/demo09_evidence
```

[Dịch vụ Pi 4](deploy/pi4/surveillance-monitor.service) dùng `--imgsz 640 --skip-frames 11`, tương ứng 2 mẫu/giây ở nguồn 24 FPS. Khi bật đa tỉ lệ, tracker có thể yêu cầu 960 px theo chu kỳ. Đặt `--imgsz 960` cố định là một cấu hình khác. Chưa đo tốc độ, nhiệt độ hay độ bền trên Pi 4. Xem [bộ triển khai ARM64](deploy/pi4/README_PI4.md).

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

* **Kết quả theo đối tượng ở ROI B** với `models/best.onnx` @640px, `frame_skip=2`, 720 khung trong 30 giây. Có **16 nhãn, 21 track và 18 dòng đối chiếu**. Từ **13 TP, 2 FP, 1 FN, 2 TN**, hệ thống đạt Precision **86,67%** (13/15), Recall **92,86%** (13/14) và F1 **89,66%** (26/29). Qua ba lượt, trạng thái của 16/16 nhãn lặp lại, kể cả hai trạng thái `UNKNOWN`. Hai cảnh báo ngoài cặp ghép được đếm riêng.
* **Cách đọc kết quả** — `V2_OBJ_8` vẫn là FN, có khoảng nhãn 2,63 giây và nghi vấn trùng vị trí. `V3_OBJ_14` là TN theo tiêu chí không báo, chưa ghép được track. Xem [kiểm toán mục 08](docs/reports/muc_08_ec61cf0/bao_cao.md) và [JSON đánh giá](artifacts/evaluation/system_eval_results.json). Tốc độ của các lần chạy được lưu theo từng cấu hình và thời điểm.
* **Benchmark từng module & Ablation (`main.py --mode benchmark` / `src/evaluation/benchmark.py`, `models/best.onnx` @640px, `frame_skip=0` trên 100 frames `video test.mp4`):** Đạt **22.7 FPS** (Min `10.1`, Max `26.0`; tổng độ trễ E2E **44.04 ms ± 7.65 ms**, riêng AI + ByteTrack **34.97 ms**); Temporal Verifier giảm **99.1%** cảnh báo trùng lặp (từ 339 khung hình vi phạm đơn lẻ xuống 3 sự kiện chốt lưu DB).
* **Thử tải đa ROI** dùng riêng `videotest4–6`. Các [kết quả lịch sử](docs/reports/BAO_CAO_STRESS_TEST_MULTI_ROI_SYNTHETIC.md) thuộc lần chạy cũ. Ở mục 09, cả cấu hình mặc định và lượt chỉ dùng 640 px đều tạo 26 cảnh báo trên ba clip này. Chưa thể quy riêng mức chênh lệch giữa các phiên bản trước đây cho bước 960 px.

### 5.3. So sánh cấu hình CPU không huấn luyện lại

Xem [báo cáo mục 09](docs/reports/muc_09_ec61cf0/bao_cao.md) để đối chiếu chi phí CPU, số lượt suy luận, vị trí và thời điểm cảnh báo. Muốn chạy lại, dùng tên tệp JSON mới cho từng lệnh. Công cụ chỉ đọc video và cấu hình, không lưu ảnh hay ghi dữ liệu vào SQLite.

```bash
python src/evaluation/compare_settings.py --output artifacts/evaluation/so_sanh_09.json
python src/evaluation/compare_settings.py --profiles skip_3 skip_5 skip_11 --repeats 3 --output artifacts/evaluation/lap_09.json
```

---

## 6. Chạy Kiểm Thử Tự Động (Automated Testing)

Chạy bộ kiểm thử bằng môi trường Python của dự án.

```bash
python -m pytest tests/
```

[Mục 10](docs/reports/muc_10_bd187e2/bao_cao.md) ghi nhận 224 kiểm thử đạt trên bản sao dự án, gồm 9 kiểm thử dành cho Dashboard. Các phép thử trình duyệt được ghi riêng.

---

## 7. Căn Cứ Pháp Lý & Bản Quyền

* **Căn cứ pháp lý:** Tham chiếu Điều 12 Nghị định 168/2024/NĐ-CP của Chính phủ quy định xử phạt vi phạm hành chính trong lĩnh vực trật tự, an toàn giao thông đường bộ đối với hành vi sử dụng trái phép lòng đường, hè phố để đặt, treo biển hiệu, biển quảng cáo.
* **Toàn vẹn chứng cứ:** Hệ thống lưu đồng thời 3 lớp ảnh (`raw/` nguyên bản, `crops/` cận cảnh biển, `records/` toàn cảnh đóng dấu) kèm mã băm **`SHA-256`** trong cơ sở dữ liệu SQLite để phát hiện mọi hành vi chỉnh sửa bằng chứng.
* **Tác giả đề tài:** Nguyễn Đức Tài Năng (Mã SV: 20224083) — Đồ án Tốt nghiệp CNTT.
