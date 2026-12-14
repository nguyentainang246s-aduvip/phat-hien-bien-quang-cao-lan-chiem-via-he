# DATN20224083 · Phát hiện biển hiệu có dấu hiệu lấn chiếm vỉa hè

**Đồ án cử nhân CNTT · Nguyễn Đức Tài Năng · 20224083 · v2.0**

Hệ thống hỗ trợ cán bộ xem xét biển hiệu và biển quảng cáo từ một góc camera cố định. AI đề xuất hồ sơ `pending`. Người có thẩm quyền trong ứng dụng xem ảnh, đối chiếu hoàn cảnh và ghi quyết định. Hệ thống không tự xử phạt.

**Phạm vi đã thử** · Mục 12 dùng sáu clip do AI tạo từ ảnh theo khai báo của tác giả. Ba clip có nhãn, tổng cộng 30 giây. Ba clip còn lại dùng để thử tải. [Mục 13.4](docs/reports/muc_13_4/bao_cao.md) so sánh riêng hai cách suy luận trên bảy video AI, chưa có nhãn độc lập theo từng khung. Chưa đo camera ngoài đường hoặc Raspberry Pi 4. Ảnh lưu không tự che mặt hay biển số. Chỉ trình diễn cục bộ bằng dữ liệu mô phỏng.

[Biên bản mục 12](docs/reports/muc_12_6f5cbfe/bao_cao.md) · [Kịch bản bảo vệ](docs/reports/muc_12_6f5cbfe/bao_ve.md) · [Demo dự phòng ngoại tuyến](docs/reports/muc_12_6f5cbfe/demo_du_phong.html) · [Giới hạn](docs/overview/known_limitations.md)

## 1. Kiến trúc và nơi kiểm tra

```mermaid
flowchart LR
  Y["settings.yaml và tham số phiên"] --> C["config_loader"]
  V["Tệp hoặc camera cố định"] --> I["Đọc khung và thời điểm"]
  I --> T["YOLO26n + ByteTrack"]
  C --> T
  R["ROI theo nguồn"] --> T
  R --> S["Đáy hộp và diện tích giao"]
  T --> S
  S --> F["Chuyển động và thời gian quan sát"]
  C --> F
  F --> D{"Cảnh báo mới và cho phép ghi?"}
  D -->|Có| E["Ghi raw, crops, records"]
  E --> B["SQLite WAL · pending và SHA-256 của records"]
  B --> H["Dashboard · người duyệt và nhật ký"]
  D -->|Không| P["Hiển thị"]
  F --> P
```

CLI và trình phát AI của Dashboard là hai điểm vào. Mỗi phiên có trạng thái riêng. Phép đánh giá tệp ghép kết quả với nhãn, còn benchmark đo thời gian theo khung. [Lưu đồ và quy tắc chi tiết](docs/overview/AI_PROJECT_OVERVIEW.md) · [Bảng tra mã nguồn](docs/overview/Bang_tra_cuu_kien_thuc.md).

| Vị trí | Vai trò |
|---|---|
| `main.py`, `configs/settings.yaml`, `configs/bytetrack_custom.yaml` | Điểm chạy, cấu hình chung, tham số bám vết |
| `models/best.pt`, `models/best.onnx` | Trọng số đã có. Các bước hậu xử lý không yêu cầu huấn luyện lại |
| `data/videos/`, `configs/roi_*.json` | Tệp và đa giác tương ứng. Giữ nguyên tên `videotesst2.mp4` |
| `src/camera/`, `src/tracking/`, `src/roi/`, `src/violation/` | Thu hình, phát hiện, bám vết, kiểm tra vùng và thời gian |
| `src/evidence/`, `src/database/`, `src/dashboard/` | Ảnh, hồ sơ, quyền truy cập, giao diện |
| `src/evaluation/`, `tests/`, `deploy/pi4/` | Đánh giá, hồi quy và công cụ thử trên thiết bị biên |

[ĐÃ XÁC MINH TRONG CODE: main.py:66–87,328–365, src/utils/config_loader.py:171–258, src/dashboard/web_app.py:4071–4105,4303, src/evidence/recorder.py:17–75]

## 2. Chạy từ thư mục gốc

Dùng môi trường đã cài nếu có. Lượt kiểm chứng dùng Windows 11, Python 3.12.10 x64 và CPU i5-10300H. Với môi trường mới trên PowerShell, chạy các lệnh sau. `pytest` là phụ thuộc để kiểm thử.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install pytest==9.1.1
```

Khi không kích hoạt môi trường, thay `python` trong các lệnh sau bằng `.\.venv\Scripts\python.exe`. Kiểm tra đủ hai mô hình, sáu video và [danh mục nguồn](configs/video_catalog.json) trước khi tái lập toàn bộ kết quả.

### Chạy một clip với hồ sơ riêng

```powershell
python main.py --mode monitor --source data/videos/videotesst2.mp4 --config configs/roi_videotesst2.json --onnx --skip-frames 2 --sync-fps --headless --db data/demo_cli.db --evidence-dir artifacts/demo_cli
python main.py --mode dashboard --port 8501 --db data/demo_cli.db --evidence-dir artifacts/demo_cli
```

Sau khi monitor kết thúc, mở Dashboard tại `http://127.0.0.1:8501`. Dùng cùng cặp đường dẫn để xem kết quả vừa ghi. Trong lần chạy mới có thể chọn cặp đường dẫn trống khác để tránh chống trùng với hồ sơ cũ. Bỏ `--headless` nếu muốn xem cửa sổ kết quả monitor. Lệnh `python main.py --mode roi --port 8501` mở giao diện ROI. Không lưu đè đa giác của bộ đối chiếu khi tập demo.

### Thử trực tiếp trên Dashboard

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

### Cấu hình thử trên CPU và thiết bị biên

Với clip 24 FPS, cấu hình mặc định `frame_skip=2` xử lý 8 mẫu/giây video. Để thử nhịp 6 mẫu/giây, thêm `--skip-frames 3` vào lệnh monitor. Ví dụ sau dùng clip mô phỏng và tách nơi lưu dữ liệu thử.

```bash
python main.py --mode monitor --source data/videos/videotesst2.mp4 --config configs/roi_videotesst2.json --onnx --imgsz 640 --skip-frames 3 --sync-fps --headless --db artifacts/demo09.db --evidence-dir artifacts/demo09_evidence
```

#### Thử phát hiện biển nhỏ bằng cách cắt theo ROI

Trong **Video AI → Lớp Phủ AI**, chọn một video rồi dùng công tắc **Cắt ROI** ngay dưới khung hình. Tắt để xem kết quả trên toàn khung. Bật để ưu tiên biển nhỏ. Khi đổi chế độ trong lúc phát, video chạy lại từ đầu và AI bắt đầu bám vết lại. Chọn **Chỉ xem** khi so sánh để tránh ghi thêm hồ sơ.

Khi có dòng **Đang cắt ROI**, AI thực sự đang dùng phần ảnh cắt. Nếu hiện **Đang dùng toàn khung · Kiểm tra ROI**, hãy kiểm tra đa giác và độ phân giải trong cấu hình của video. Công tắc bị khóa khi xem **Video Gốc (MP4)**. Lựa chọn chỉ có hiệu lực trong tab đang mở. Tải lại trang sẽ lấy lại mặc định của máy chủ.

Mặc định `enhancements.roi_crop.enabled` trong `configs/settings.yaml` là `false`. Cả `monitor`, `dashboard` và `benchmark` đều nhận `--roi-crop` để bật hoặc `--no-roi-crop` để tắt cho lần chạy hiện tại. Ví dụ, `python main.py --mode dashboard --roi-crop` khởi động với công tắc bật sẵn.

Khi cần xử lý thiếu sáng, hệ thống áp dụng CLAHE trên toàn khung trước khi cắt. YOLO dùng một hình chữ nhật bao mọi ROI, đệm mỗi phía theo `padding_ratio` (mặc định 8% chiều rộng hoặc chiều cao ảnh gốc). Hộp được đưa về tọa độ gốc trước ByteTrack. Vùng xét vi phạm và cách lưu ảnh giữ nguyên.

Tracker dùng toàn khung nếu vùng cắt không hợp lệ, vượt biên hoặc phủ toàn ảnh. Thiếu độ phân giải gốc cũng vô hiệu hóa việc cắt khi nạp ROI. Chế độ `monitor` vẫn cần đa giác để xét vi phạm. Biển ngoài phần ảnh cắt có thể mất dấu. Xem [kết quả thử 7 video mô phỏng và chi phí CPU](docs/reports/muc_13_4/bao_cao.md) trước khi bật thường xuyên.

#### Raspberry Pi 4

[Bộ triển khai Pi 4](deploy/pi4/README_PI4.md) lấy kích thước cơ sở và mức bỏ khung từ `detector.imgsz` và `performance.pi4_frame_skip` trong YAML. Mặc định là 640 px, skip 11, tương ứng 2 lượt AI/giây ở nguồn 24 FPS. Tracker có thể tăng lên 960 px. Cấu hình 960 px cố định được đo riêng.

```bash
python deploy/pi4/run_pi4.py check
python deploy/pi4/benchmark_pi4.py --max-frames 240
python deploy/pi4/benchmark_pi4.py --duration-seconds 300 --profile pi4
```

Chế độ thời lượng tự lặp clip tại cuối tệp. Để tạo video MP4 5 phút riêng, dùng `python deploy/pi4/prepare_loop.py --minutes 5` khi đã có FFmpeg. Tệp được lưu ngoài danh mục đánh giá trong `artifacts/pi4/`. [Kết quả mục 11](docs/reports/muc_11_6f5cbfe/bao_cao.md) là phép thử Windows với dữ liệu mô phỏng. Chưa có số đo nhiệt độ, tốc độ hay độ bền trên Pi 4.

## 3. Đọc kết quả theo đúng đơn vị

| Phép đo | Kết quả | Giới hạn |
|---|---|---|
| Đánh giá đối tượng, ROI B | 16 nhãn, 21 track, 18 dòng chấm. TP 13, FP 2, FN 1, TN 2 | 3 clip mô phỏng có nhãn, skip 2. Một TN không ghép được track |
| Precision, Recall, F1 | 86,67% · 92,86% · **89,66%** | F1 bằng mốc 01. ROI A đạt 85,71% trên cùng bộ chấm |
| Thử tải nhiều ROI | 26 track xác nhận, 26 cảnh báo mới | 3 clip khác, không có nhãn |
| CLI và Dashboard | Mỗi đường chạy tạo 15 hồ sơ, 45 JPEG. Kiểm tra được cả 15 ảnh có lớp phủ | Đã đăng nhập khi phát AI, hai CSDL thử riêng |
| Benchmark CPU | PyTorch 20,5 FPS · ONNX 26,8 FPS | 100 khung của clip đầu, skip 0, kích thước cơ sở 640. Không gồm ghi hồ sơ hoặc truyền MJPEG |
| Hồi quy mục 12 | 247 đạt, 0 bỏ qua | Bản sao cô lập ngày 13/12/2026 |
| Hồi quy mục 13.4 | [276 đạt](docs/reports/muc_13_4/kiem_thu_dashboard.txt) | Gồm 9 trường hợp bổ sung cho công tắc Cắt ROI trên Dashboard |

[SỐ LIỆU THỰC NGHIỆM: [kết quả video](docs/reports/muc_12_6f5cbfe/ket_qua_video.json), [CLI và Dashboard](docs/reports/muc_12_6f5cbfe/cli_dashboard.json), [kiểm chứng](docs/reports/muc_12_6f5cbfe/kiem_chung.json)]

### Phát hiện trên ảnh tĩnh

Đếm trực tiếp trong `data/datasets/v13_clean` được **2.674 ảnh** (2.140 train, 267 valid, 267 test) và **8.097 dòng nhãn** thuộc một lớp. Mỗi ảnh có tệp nhãn tương ứng. Số ảnh không đại diện cho số cảnh độc lập.

Trọng số `models/best.pt` có cùng SHA-256 với `yolo26n_960/weights/best.pt` trong thí nghiệm so sánh. Mô hình hiện tại có 2.375.031 tham số sau fuse. ONNX có đầu vào động và đầu ra `[batch, 300, 6]`. Bảng ghi kết quả PyTorch đã lưu. Mục 12 kiểm tra lại nguồn số và trọng số, không chạy lại đánh giá ảnh.

| Tập · kích thước | Precision | Recall | mAP@50 | mAP@50–95 |
|---|---:|---:|---:|---:|
| Test · 640 px | 88,85% | 80,99% | 86,33% | 57,69% |
| Test · 960 px | 85,39% | 83,86% | 88,65% | 63,56% |
| Validation · 640 px | 86,75% | 79,28% | 85,38% | 57,05% |
| Validation · 960 px | 86,67% | 82,65% | 88,05% | 62,58% |

[SỐ LIỆU THỰC NGHIỆM: [test 267 ảnh, 718 hộp](artifacts/experiments/model_comparison/results/all_models_test_direct.json), [validation, khóa val640 và val960](artifacts/experiments/model_comparison/results/all_models_val_direct.json), [đối chiếu mô hình](docs/reports/muc_12_6f5cbfe/kiem_chung.json)]

Xem [phiếu đối chiếu báo cáo](docs/reports/muc_12_6f5cbfe/doi_chieu_tai_lieu.md) trước khi trích số liệu. Nhật ký cũ ở 1280 px ghi số tham số khác với mô hình hiện hành.

## 4. Tái lập và kiểm thử

Các lệnh đánh giá có thể cập nhật đầu ra chung ở `artifacts/evaluation/` và `docs/reports/`. Dùng bản sao nếu muốn giữ nguyên lần chạy trước. Mục 12 giữ [bản trích số liệu riêng](docs/reports/muc_12_6f5cbfe/ket_qua_video.json).

```powershell
python -m pytest tests/ -v
python src/evaluation/evaluate_videos.py
python src/evaluation/stress_test_synthetic.py
python src/evaluation/benchmark.py --source "data/videos/video test.mp4" --config configs/roi_video_test.json --frames 100 --model models/best.pt --report artifacts/evaluation/final_pt.md
python main.py --mode benchmark --onnx --source "data/videos/video test.mp4" --config configs/roi_video_test.json --max-frames 100 --report artifacts/evaluation/final_onnx.md
```

Xem [nguồn video](docs/overview/nguon_video.md), [đối chiếu từng nhãn](docs/reports/muc_08_ec61cf0/bao_cao.md), [thử nhịp xử lý](docs/reports/muc_09_ec61cf0/bao_cao.md) và [nhật ký kiểm thử](docs/reports/muc_12_6f5cbfe/nhat_ky.txt). Khi trình bày, dùng đúng kết quả của từng cấu hình. Không suy ra tỷ lệ giảm FP từ số lượt hộp theo khung.
