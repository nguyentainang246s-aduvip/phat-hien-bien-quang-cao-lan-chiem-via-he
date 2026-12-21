# DATN20224083 · Phát hiện biển hiệu có dấu hiệu lấn chiếm vỉa hè

**Đồ án cử nhân CNTT · Nguyễn Đức Tài Năng · 20224083 · v2.1**

Hệ thống hỗ trợ cán bộ xem xét biển hiệu và biển quảng cáo từ một góc camera cố định. AI đề xuất hồ sơ `pending`. Người có thẩm quyền trong ứng dụng xem ảnh, đối chiếu hoàn cảnh và ghi quyết định. Hệ thống không tự xử phạt.

**Tính năng mới** · Đăng nhập quản trị rồi vào **Video AI** hoặc **Vùng ROI** và chọn **＋ Thêm video** để tải MP4 trực tiếp từ máy.

**[Tải bộ demo Windows v2.1 · ZIP 148,50 MB](https://github.com/nguyentainang246s-aduvip/phat-hien-bien-quang-cao-lan-chiem-via-he/releases/download/v2.1/DATN20224083_v2.1.zip)** · [SHA-256](https://github.com/nguyentainang246s-aduvip/phat-hien-bien-quang-cao-lan-chiem-via-he/releases/download/v2.1/DATN20224083_v2.1.zip.sha256) · [Bản phát hành](https://github.com/nguyentainang246s-aduvip/phat-hien-bien-quang-cao-lan-chiem-via-he/releases/tag/v2.1)

Gói v2.1 gồm mô hình, 13 video mô phỏng, cấu hình ROI và mã nguồn. Giải nén, mở thư mục có `CHAY_DEMO.cmd` rồi làm theo **Cài lần đầu** trong README của gói. Cần Python 3.12 x64 và mạng để tải các thư viện chưa có trên máy. [Biên bản nghiệm thu](docs/maintenance/TEST_BASELINE.md) ghi lại phạm vi kiểm thử.

**Trình diễn trên Windows** · Sau khi cài `.venv-demo` theo mục 2, nhấp đúp [CHAY_DEMO.cmd](CHAY_DEMO.cmd) ở thư mục gốc. Để xem nhanh, nhấn **Enter** cho Monitor chạy cảnh 01 rồi mở Dashboard. Để trình diễn lần đầu lưu hồ sơ ngay trên Web, xem [kịch bản 4 phút](docs/maintenance/DEMO_21_7_5.html) và chọn **4 → 2** trước khi chạy Monitor. Hồ sơ cũ có thể chặn ghi trùng.

**Gói đối chứng v2.0 · Mục 18** [Hướng dẫn chạy](docs/reports/muc_18/HUONG_DAN.md) · [Báo cáo](docs/reports/muc_18/bao_cao.md) · [Xem ngoại tuyến](docs/reports/muc_18/report.html) · [Bảng số liệu](docs/reports/muc_18/so_lieu.csv) · [Tái lập](docs/reports/muc_18/tai_lap.md)

**Phạm vi đã thử** · 13 tệp video AI. Sáu clip có 45 nhãn GT v1.1 để chấm F1, trong đó ba clip cũng dùng để thử tải. Bảy clip khác dùng để theo dõi 29 vị trí đã rà. Video 10 phút lặp lại cảnh 01. Chưa đo camera ngoài đường hoặc Raspberry Pi 4. Ảnh lưu không tự che mặt hay biển số. Chỉ trình diễn cục bộ bằng dữ liệu mô phỏng.

[Biên bản mục 12](docs/reports/muc_12_6f5cbfe/bao_cao.md) · [Kịch bản mục 12](docs/reports/muc_12_6f5cbfe/bao_ve.md) · [Demo ngoại tuyến mục 12](docs/reports/muc_12_6f5cbfe/demo_du_phong.html) · [Giới hạn](docs/overview/known_limitations.md)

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
  E --> B["SQLite WAL · pending và SHA-256 từng lớp ảnh"]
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

[ĐÃ XÁC MINH TRONG CODE: main.py:66–87,328–365, src/utils/config_loader.py:173–285, src/dashboard/web_app.py:4049–4110,4196–4255,4321–4334, src/evidence/recorder.py:17–75]

## 2. Chạy từ thư mục gốc

### Menu trình diễn trên Windows · Tổng duyệt 21.7.5

[Kịch bản bảo vệ 4 phút](docs/maintenance/DEMO_21_7_5.html) · Để thấy AI tạo hồ sơ trực tiếp trên Web, mở mục **4** xem ROI rồi về menu chọn **2** và đăng nhập cán bộ. Nếu chỉ cần xem nhanh kết quả, nhấn **Enter** ngay ở menu. Trình diễn chống trùng trước khi đánh dấu hồ sơ đã xử lý.

Mở `CHAY_DEMO.cmd` bằng File Explorer. Tệp này tự chuyển đến thư mục dự án, chọn Python từ `.venv-demo` và kiểm tra các gói trước khi hiện menu. Nếu chưa có môi trường, thực hiện phần **Bộ cài Windows** bên dưới. Menu không tự tải hay cài thư viện.

| Phím | Cách sử dụng |
|---|---|
| **Enter** hoặc **1** | Chạy Monitor trên cảnh 01 mô phỏng, không mở cửa sổ video. Khi Monitor thành công, Dashboard tự mở. Chọn **Chỉ xem** để xem hồ sơ hoặc đăng nhập để duyệt. |
| **2** | Mở Dashboard xem lại hồ sơ hoặc chọn **Video AI** để phát clip khác. |
| **3** | Xem Monitor trực tiếp trên cảnh 01 bằng OpenCV. Nhấn **q** hoặc **Esc** trong cửa sổ video để dừng sớm. |
| **4** | Mở ROI Studio. Đăng nhập quản trị nếu cần lưu vùng mới. |
| **5** | Đo 100 khung của `video test.mp4` bằng ONNX. Khi đo thành công, lưu báo cáo Markdown trong `artifacts/demo/`. Nếu trùng dấu thời gian, thêm hậu tố `_1`, `_2`… để giữ các báo cáo cũ. |
| **0** | Thoát menu. |

**Trở về menu từ Web** · Dừng video, lưu hoặc hoàn tất thao tác trên Web, sau đó nhấn **Enter** trong cửa sổ lệnh. Đóng tab riêng lẻ vẫn để máy chủ chạy. Mỗi lượt dùng một cổng trống trên `127.0.0.1`. Nếu trình duyệt không tự mở, dùng địa chỉ vừa in trong cửa sổ lệnh.

**Dữ liệu** · Các chế độ dùng chung `artifacts/demo/demo.db` và `artifacts/demo/evidence/`. Hồ sơ được giữ lại giữa các lượt. Chạy lại cùng clip có thể bị chặn lưu trùng. Vùng lưu từ ROI Studio tại `configs/local_roi/` dùng chung với ứng dụng. Monitor ưu tiên vùng đã lưu theo nội dung video và chạy `--edge-roi`. Dashboard khởi động với cắt ROI và mức bỏ khung theo `performance.pi4_frame_skip`. Benchmark dùng tệp đối chứng `configs/roi_video_test.json` và đo từng khung.

Để kiểm tra trước buổi bảo vệ mà không tạo hồ sơ, chạy `.\.venv-demo\Scripts\python.exe -B -X utf8 scripts/launch_demo.py --check`. Ngoài kiểm tra môi trường, cấu hình, tệp ONNX, tài nguyên Web và hai cặp video/ROI, lệnh này đọc khung đầu của cảnh 01 để tính kích thước vùng cắt sau khi thêm đệm. Chọn **1** để kiểm chứng suy luận và ghi ảnh thực tế.

**Nếu menu báo không cắt được cảnh 01**, chọn **4 → ROI Studio**, mở `gemini_generated_video_144e1ad8.mp4`, chỉnh vùng cho sát vỉa hè rồi lưu và thử lại **1** hoặc **3**. Khi vẽ nhiều vùng, hệ thống cắt theo một hình chữ nhật bao tất cả các vùng. Nếu khung bao cộng đệm phủ kín ảnh, hai lựa chọn này sẽ dừng trước khi chạy AI. Bạn vẫn có thể giữ vùng đó và dùng **2 → Dashboard** để xem toàn cảnh, tắt cắt ROI trong trình phát. [ĐÃ XÁC MINH TRONG CODE: scripts/launch_demo.py:35–83,91–104,145–164, src/roi/geometry.py:45–66]

### Bộ cài Windows từ mục 21.2

**Cài lần đầu để trình diễn** · Chỉ cần bộ demo ở khối lệnh đầu tiên. Sau khi kiểm tra môi trường đạt, mở `CHAY_DEMO.cmd` và nhấn **Enter**. Bộ kiểm thử và bộ tải dữ liệu là tùy chọn. Nên có mạng để pip lấy những gói chưa lưu đệm. [Biên bản cài mới 21.9.2](docs/maintenance/TEST_BASELINE.md) ghi kết quả trên Windows 11 với hai môi trường Python mới.

Dùng **Python 3.12 64 bit** trong PowerShell. Máy kiểm tra dùng Python 3.12.10. Tạo môi trường riêng cho demo và tải dữ liệu để mỗi môi trường chỉ có một gói cung cấp `cv2`. Trên máy đã có `.venv-demo`, bắt đầu bằng lệnh kiểm tra ở dòng cuối.

```powershell
py -3.12 -m venv .venv-demo
.\.venv-demo\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv-demo\Scripts\python.exe scripts/check_env.py --profile demo
```

Khi thấy `[OK]`, chạy `.\.venv-demo\Scripts\Activate.ps1` để dùng các lệnh `python` bên dưới. Nếu PowerShell chặn kích hoạt, thay `python` bằng `.\.venv-demo\Scripts\python.exe`. Gọi trực tiếp đường dẫn này cũng tránh chọn nhầm `.venv` cũ. Công cụ kiểm tra trả mã 1 khi thiếu gói, sai phiên bản, lỗi nạp thư viện hoặc `pip check` thất bại. Xem [biên bản kiểm tra bộ cài](docs/reports/muc_21_2/bao_cao.md).

**Kiểm thử** dùng chung môi trường demo. Cài thêm pytest và kiểm tra Node.js trên PATH để chạy cả các bài JavaScript. Máy thử dùng Node.js 24.18.0.

```powershell
.\.venv-demo\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-test.txt
.\.venv-demo\Scripts\python.exe scripts/check_env.py --profile test
```

**Tải dữ liệu Roboflow** là bước tùy chọn. Chỉ cài bộ này trong `.venv-data`. Roboflow 1.4.2 yêu cầu NumPy dưới 2.4 và OpenCV headless, trong khi demo dùng NumPy 2.5.3 cùng OpenCV có giao diện. Lệnh cuối chỉ hiện trợ giúp. Khi cần tải thật, đặt biến môi trường `ROBOFLOW_API_KEY` và thay `--help` bằng `--version 13`.

```powershell
py -3.12 -m venv .venv-data
.\.venv-data\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-data.txt
.\.venv-data\Scripts\python.exe scripts/check_env.py --profile data
.\.venv-data\Scripts\python.exe scripts/dataset/download_dataset.py --help
```

Các tiện ích xuất Word cũ trong `artifacts/experiments/model_comparison/` cần thêm `python-docx==1.2.0` khi sử dụng. Raspberry Pi 4 có [bộ cài riêng](deploy/pi4/README_PI4.md).

**Tệp cần có** · `scripts/launch_demo.py --check` kiểm tra `models/best.onnx`, tài nguyên Web, cảnh 01 (`gemini_generated_video_144e1ad8.mp4`) và `video test.mp4` cùng ROI tương ứng. Phép so sánh PT cần thêm `models/best.pt`. Dùng `python scripts/check_video_catalog.py` để kiểm kê [sáu clip chấm và thử tải](configs/video_catalog.json). Đối chiếu riêng [bảy cảnh hồi quy](docs/reports/muc_18/preset/monitor.json) theo [nguồn dữ liệu](docs/overview/nguon_video.md).

### Phân biệt lệnh chạy và menu

| Điểm vào, khi chưa ghi đè | Phạm vi suy luận | Bỏ khung | Nơi lưu |
|---|---|---|---|
| `main.py --mode monitor` với nguồn hợp lệ hoặc `--mode dashboard` | Toàn khung | 2 | `data/surveillance.db`, `artifacts/evidence/` |
| Monitor có `--edge-roi` | Bắt buộc cắt được ROI | 11 | Theo YAML nếu không chỉ định đường dẫn |
| Menu **1**, **3** | Monitor có `--edge-roi` | 11 | `artifacts/demo/demo.db`, `artifacts/demo/evidence/` |
| Menu **2**, **4** và Web sau **1** | Web mở với cắt ROI bật sẵn, có thể đổi trên trình phát | 11 | Cùng nơi lưu với Monitor của menu |
| Menu **5** | Benchmark ONNX toàn khung, ROI đối chứng | 0 | Báo cáo riêng trong `artifacts/demo/` |

Với tệp 24 FPS, bỏ 2 hoặc 11 khung tương ứng 8 hoặc 2 lượt AI mỗi giây **video**. Xem Hz đo được để biết tốc độ trên máy. `--edge` riêng bật ONNX và đồng bộ theo mặc định, vẫn giữ mức bỏ khung chung. `--edge-roi` chỉ dùng cho Monitor. 640 và 960 px là hai mức suy luận tự động mặc định. Trình phát Web còn cho chọn thủ công 1280 px. Các giá trị này độc lập với độ phân giải video nguồn.

[ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:17–109, scripts/launch_demo.py:64–109, main.py:66–91,168–171,627–632, src/tracking/tracker.py:202–225, src/dashboard/web_app.py:68–108]

### Chạy một clip với hồ sơ riêng

```powershell
python main.py --mode monitor --source data/videos/videotesst2.mp4 --config configs/roi_videotesst2.json --onnx --skip-frames 2 --sync-fps --headless --db data/demo_cli.db --evidence-dir artifacts/demo_cli
$LASTEXITCODE
python main.py --mode dashboard --port 8501 --db data/demo_cli.db --evidence-dir artifacts/demo_cli
```

Sau khi monitor kết thúc, mở Dashboard tại `http://127.0.0.1:8501`. Dùng cùng cặp đường dẫn để xem kết quả vừa ghi. Trong lần chạy mới có thể chọn cặp đường dẫn trống khác để tránh chống trùng với hồ sơ cũ. Bỏ `--headless` nếu muốn xem cửa sổ kết quả monitor. Lệnh `python main.py --mode roi --port 8501` mở giao diện ROI. Nếu muốn dùng chung tài khoản và nhật ký với hai lệnh trên, thêm `--db data/demo_cli.db --evidence-dir artifacts/demo_cli` vào lệnh ROI. Các bản lưu vùng nằm trong `configs/local_roi/`, dùng chung theo nội dung video ngay cả khi chọn DB khác.

**Kết quả lưu bằng chứng từ mục 20.1.** Xem `$LASTEXITCODE` ngay sau lệnh monitor. Nếu kết thúc mà còn sự kiện chưa lưu được, chương trình trả mã `1` và in số sự kiện còn thiếu. Nhiều lần thử lỗi cho cùng một cảnh báo chỉ tính một sự kiện. Nếu thử lại thành công trong cùng chuỗi quan sát và phiên kết thúc bình thường, mã thoát là `0`. Khi có lỗi, kiểm tra thư mục ảnh và SQLite trước khi chạy lại clip. [ĐÃ XÁC MINH TRONG CODE: main.py:393–403,486–496,633–647, src/tracking/verifier.py:221–243]

### Thử trực tiếp trên Dashboard

```bash
python main.py --mode dashboard --port 8501 --db data/demo_dashboard.db --evidence-dir artifacts/demo_dashboard
```

- **Chỉ xem** cho phép xem hồ sơ và phát video. Luồng AI mở khi chưa đăng nhập sẽ không ghi hồ sơ. [Hướng dẫn Word](taikhoan%26terminal/Tai_Khoan_RBAC_va_Lenh_Terminal_Trien_Khai.docx) trình bày quyền từng tài khoản (trang 1), lệnh PowerShell (trang 2), kịch bản demo và kiểm tra SHA-256 của ba lớp ảnh (trang 3), cách chạy trên Pi 4 (trang 4). Không công khai máy chủ demo có tài khoản mặc định.
- **Video AI** phát tệp trong `data/videos`. Chọn chế độ và thông số trước khi bấm vào tệp. Video gốc chỉ phát hình. Lớp phủ AI khi đã đăng nhập có thể ghi hồ sơ chờ duyệt. Tùy chọn **Ghi nhận lại** bỏ qua chống trùng, chỉ dùng khi chủ động thử trên dữ liệu tách riêng. Rời tab sẽ dừng trình phát. MJPEG không hỗ trợ tạm dừng tại cùng một khung như video gốc.
- **Cấu hình trình diễn** lấy giá trị phiên sau khi áp dụng cờ khởi động vào YAML. Có thể thử bỏ qua 3 khung trên CPU theo mục 09. Các mức 0, 1, 2, 3, 5, 11 chỉ áp dụng cho trình phát. Chưa có phép đo xác nhận trên Pi 4.
- **Hồ sơ** cho phép lọc theo ngày và trạng thái. Gõ `#5` để tìm đúng mã hồ sơ hoặc nhập tên camera hay `track 5`. Ô tìm kiếm áp dụng cho tối đa 300 hồ sơ vừa tải, hiển thị 12 thẻ mỗi lượt. Bấm ảnh để phóng to, **So ảnh gốc** để đối chiếu và **Kiểm tra SHA-256** để đối chiếu từng lớp ảnh đã lưu. Hồ sơ bổ sung và hồ sơ ban đầu hiển thị mã của nhau để tra cứu bằng ô tìm kiếm.
- **Phân quyền** cho phép cán bộ và đội trưởng duyệt, bác bỏ hoặc đánh dấu đã xử lý. Chỉ đội trưởng được mở lại hồ sơ đã đóng. Quản trị viên quản lý tài khoản và lưu ROI, không duyệt hồ sơ. Nhật ký dành cho đội trưởng và quản trị viên. Khi có xung đột, hủy thao tác rồi làm mới để xem quyết định trước đó.
- **Khóa tài khoản** thu hồi các phiên của người đó trong tiến trình Dashboard. Sau khi mở khóa, cần đăng nhập lại. Phiên có thời hạn 8 giờ. Nếu phiên không còn hiệu lực khi luồng AI chuẩn bị lưu cảnh báo, trình phát dừng trước khi ghi hồ sơ đó. Nếu có cấu hình PIN tương thích cho công cụ cũ, PIN chỉ mang quyền cán bộ. Xem [kịch bản diễn tập phân quyền](docs/maintenance/check_21_7_4.py).
- **Tài nguyên ngoại tuyến** gồm `src/dashboard/dashboard.css` và `src/dashboard/review.js`. Giữ hai tệp này bên cạnh `web_app.py` khi sao chép dự án. Khởi động lại Dashboard sau khi cập nhật.

Xem [ảnh giao diện, kịch bản trình diễn và biên bản kiểm tra mục 10](docs/reports/muc_10_bd187e2/bao_cao.md).

#### Duyệt hồ sơ từ mục 20.2

Khi bấm **Xác nhận** hoặc **Đánh dấu đã xử lý**, máy chủ kiểm tra lại từng ảnh đã đăng ký. Nếu thiếu ảnh, thiếu mã băm hoặc nội dung ảnh đã đổi, hồ sơ giữ nguyên trạng thái. Khi ghi nhật ký thất bại, SQLite cũng hoàn tác quyết định. Người duyệt vẫn có thể bác bỏ hồ sơ không đủ bằng chứng và phải ghi lý do. Đội trưởng mở lại hồ sơ đã bác bỏ về **Chờ duyệt**, hồ sơ đã xử lý về **Đã xác nhận**. [ĐÃ XÁC MINH TRONG CODE: src/database/db.py:313–350,405–441] [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:131–136,4999–5077]

**Hồ sơ cũ.** Khi mở CSDL, chương trình bổ sung các cột còn thiếu. Ảnh gốc và ảnh cắt cũ có đường dẫn nhưng thiếu SHA-256 sẽ cần bằng chứng bổ sung. Khi hệ thống phát hiện lại tại cùng vị trí và hồ sơ đang chờ hoặc đã xác nhận bị lỗi, nó lưu một hồ sơ mới chờ duyệt và liên kết về bản cũ. Ảnh và quyết định cũ được giữ nguyên. [ĐÃ XÁC MINH TRONG CODE: src/database/db.py:149–176,226–267,311–347] [SỐ LIỆU THỰC NGHIỆM: [đối chứng mục 20.2](docs/reports/muc_20/ket_qua_20_2.json)]

#### Chọn và lưu vùng vỉa hè từ mục 20.3

- **13 clip có sẵn.** Monitor và Dashboard nhận dạng nội dung video bằng SHA-256, kể cả khi đổi tên. Nếu chưa chỉnh sửa, chương trình lấy ROI từ [danh mục đối chiếu](configs/source_rois.json). Clip `video test.mp4` mặc định dùng B, có thể truyền tường minh ROI A. Danh mục có thêm mã của bản lặp 10 phút đã kiểm ở mục 15. [ĐÃ XÁC MINH TRONG CODE: src/roi/source.py:52–89]
- **Thêm video trên Dashboard (v2.1).** Đăng nhập **Quản trị**, mở **Video AI** hoặc **Vùng ROI**, bấm **＋ Thêm video** rồi chọn một tệp MP4 trên máy. Giới hạn 512 MiB mỗi tệp, ưu tiên H.264 để trình duyệt phát được video gốc. Trong Video AI, bấm **Mở trong ROI Studio**. Trong Vùng ROI, video mới tự mở nếu không có bản vẽ dở. Chấm ít nhất 3 đỉnh, chọn **Lưu Cấu Hình ROI** rồi **Thử ROI với AI**. Khi cần, vẫn có thể chép tệp vào `data/videos/` và quét lại danh sách.
- **Tệp tải lên** nằm trong `data/videos/uploads/` trên máy chạy Dashboard. Video được giữ qua các lần mở, hiển thị cho người có thể xem Dashboard và bị loại khỏi Git. Mỗi lần nhận một tệp, kiểm tra định dạng và giải mã khung đầu. Hệ thống từ chối trùng tên và ghi nhật ký `VIDEO_UPLOAD` khi thành công. Video mới không tự tham gia bộ chấm điểm. Tệp có cùng nội dung dùng chung ROI theo SHA-256. Khi chưa có ROI, có thể xem Video Gốc. Monitor trả mã `2` và luồng AI có quyền ghi trả HTTP `422` nếu ROI không khớp nguồn.
- **Muốn dùng vùng đã chỉnh.** Bỏ `--config` để tự chọn `configs/local_roi/<SHA-256 của video>.json`. Sao chép thư mục này khi chuyển sang máy khác vì Git bỏ qua nó. Dùng `--config` với tệp đối chứng đúng nguồn để chạy lại vùng gốc. Phép đánh giá từng clip có nhãn vẫn dùng bản quy định trong danh mục chấm. Camera trực tiếp cần chỉ định ROI thủ công bằng `--config`. [ĐÃ XÁC MINH TRONG CODE: src/roi/source.py:62–122, src/evaluation/evaluate_videos.py:926–941]
- **Vẽ bằng OpenCV.** Chạy `python main.py --mode roi --opencv --source "data/videos/gemini_generated_video_144e1ad8.mp4"` cho cảnh 01. Thay tên tệp nếu cần. Bấm **S** để ghi, **Q** hoặc **Esc** để thoát. Vùng vẽ dở, đỉnh trùng, vùng tự cắt hoặc vượt biên đều bị từ chối. Nếu một tab khác đã lưu, mở lại video trước khi sửa tiếp. [ĐÃ XÁC MINH TRONG CODE: src/roi_drawer.py:191–218, src/roi/storage.py:25–44,70–105]

Xem [kết quả kiểm tra mục 20.3](docs/reports/muc_20/bao_cao.md) và [dữ liệu đối chứng](docs/reports/muc_20/ket_qua_20_3.json).

#### Thời gian và độ đầy đủ của video từ mục 20.4

- **Chọn nhịp suy luận theo FPS nguồn.** Với clip 4 FPS, dùng `--skip-frames 2` để lấy một mẫu mỗi 0,75 giây. Nếu bỏ 11 khung, mỗi lần lấy mẫu cách nhau 3 giây, vượt giới hạn 1,5 giây. Khi thấy cảnh báo, giảm số khung bỏ qua. Đổi `--target-fps` chỉ thay nhịp phát. [ĐÃ XÁC MINH TRONG CODE: src/camera/video_file.py:28–86, main.py:261–271,350–358]
- **Kiểm tra khi video dừng.** Nếu tệp khai báo nhiều khung hơn số đọc được, monitor báo lỗi và thoát với mã `1`. Hãy kiểm tra tệp gốc và bộ giải mã trước khi dùng kết quả. Nếu thiếu tổng số khung, Web AI dừng sau một lượt và thông báo chưa xác minh được. Dừng chủ động bằng Q, Esc hoặc `--max-frames` chỉ kiểm tra phần đã đọc. [ĐÃ XÁC MINH TRONG CODE: src/camera/video_file.py:88–116, main.py:304–330,442–463, src/dashboard/web_app.py:4273–4284,4437–4469]

Xem [báo cáo mục 20.4](docs/reports/muc_20/bao_cao.md) và [kết quả đối chứng trên 13 clip](docs/reports/muc_20/ket_qua_20_4.json).

#### Biển được dời sang chỗ khác từ mục 20.5

Khi một biển đã có cảnh báo di chuyển rồi dừng ở vị trí khác trong cùng vùng vỉa hè, hệ thống xét lại từ đầu dù mã bám vết (Track ID) vẫn giữ nguyên. Với cấu hình mặc định, cần tích đủ 3 giây quan sát hợp lệ tại chỗ mới. Hộp dự đoán khi bị che khuất không được cộng thời gian. Nếu biển trở về vị trí đã có hồ sơ chờ duyệt còn đủ bằng chứng, SQLite chặn ghi trùng trong chế độ thông thường. [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:187–218,306–325,379–446, src/database/db.py:343–390]

Từ mục 21.6.3, khi cùng camera đổi độ phân giải nhưng giữ nguyên trường nhìn, hệ thống quy đổi tọa độ hộp cũ sang kích thước toàn khung hiện tại để so trùng. Tọa độ trên ảnh gốc và các mã băm vẫn giữ nguyên. Hồ sơ cũ thiếu kích thước tiếp tục được so theo pixel, nên có thể cần người duyệt đối chiếu khi nguồn đổi độ phân giải. [ĐÃ XÁC MINH TRONG CODE: src/evidence/recorder.py:21–41,56–68, src/database/db.py:165–187,354–390]

Trên Web, **cảnh báo** tính theo sự kiện trong phiên phát AI, bao gồm các lượt phát lại. Mỗi lần thử lưu lại sau lỗi thuộc cùng sự kiện chỉ tính một lần. **Lưu mới** đếm hồ sơ đã ghi thành công. [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4273–4284,4321–4334,4358–4362, src/tracking/verifier.py:435–446,489–496] Xem [đối chứng khi giữ hoặc đổi ID](docs/reports/muc_20/bao_cao.md) và [kết quả 20.5](docs/reports/muc_20/ket_qua_20_5.json).

#### Khởi động trình phát AI từ mục 20.6

Khi chọn video, chờ **Đang khởi tạo AI…** chuyển sang **Đang phát**. Nếu gặp lỗi, xem thông báo bên dưới khung hình. Với HTTP `422`, kiểm tra vùng vỉa hè trong ROI Studio. Với `503`, thử mở Video Gốc rồi kiểm tra tệp, mô hình và cấu hình AI. Một phiên mới trong cùng tab sẽ thay phiên cũ. Các tab khác có thể chọn cách cắt ROI riêng cho cùng video. [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:3117–3165,3287–3315,4049–4110,4196–4233,4450–4469]

Xem [báo cáo 20.6](docs/reports/muc_20/bao_cao.md) và [kết quả kiểm tra HTTP cục bộ](docs/reports/muc_20/ket_qua_20_6.json).

#### Đọc kết quả tốc độ từ mục 20.7

| Chỉ số | Cách đọc |
|---|---|
| FPS nguồn | Nhịp danh định của tệp hoặc camera. Dấu `~` hoặc chữ “ước lượng” báo giá trị thay thế. |
| FPS xử lý | Số khung đọc thành công, kể cả khung bỏ qua AI, chia cho thời gian thực của vòng xử lý. |
| AI (Hz) | Số lần `tracker.track` hoàn thành chia cho cùng thời gian. |
| FPS (EMA) | Tốc độ làm mượt gần nhất trên hình. Dùng để theo dõi biến động trong lúc chạy. |

Dùng `--sync-fps` để trình diễn có chờ theo nhịp phát. Dùng `--no-sync` để đo thông lượng xử lý tệp khi bỏ thời gian chờ chủ động. Hai chế độ giữ nguyên cách tính thời gian quan sát biển theo mốc video. [ĐÃ XÁC MINH TRONG CODE: main.py:68–76,299–365,443–487, src/utils/fps_tracker.py:6–41]

Ví dụ với cùng 240 khung ở 24 FPS và `--edge-roi` (skip 11), cả hai lượt đều gọi AI 20 lần. Khi đồng bộ, máy thử xử lý **22,556 FPS** và AI chạy **1,880 Hz**. Khi bỏ khóa nhịp, hai số tương ứng là **121,160 FPS** và **10,097 Hz**. Đây là kết quả trên CPU với một clip mô phỏng. [SỐ LIỆU THỰC NGHIỆM: [đối chiếu 20.7](docs/reports/muc_20/ket_qua_20_7.json), trường `monitor`]

### Cấu hình thử trên CPU và thiết bị biên

Với clip 24 FPS, cấu hình mặc định `frame_skip=2` xử lý 8 mẫu/giây video. Để thử nhịp 6 mẫu/giây, thêm `--skip-frames 3` vào lệnh monitor. Ví dụ sau dùng clip mô phỏng và tách nơi lưu dữ liệu thử.

```bash
python main.py --mode monitor --source data/videos/videotesst2.mp4 --config configs/roi_videotesst2.json --onnx --imgsz 640 --skip-frames 3 --sync-fps --headless --db artifacts/demo09.db --evidence-dir artifacts/demo09_evidence
```

#### Thử phát hiện biển nhỏ bằng cách cắt theo ROI

Trong **Video AI → Lớp Phủ AI**, chọn một video rồi dùng công tắc **Cắt ROI** ngay dưới khung hình. Tắt để xem kết quả trên toàn khung. Bật để ưu tiên biển nhỏ. Khi đổi chế độ trong lúc phát, video chạy lại từ đầu và AI bắt đầu bám vết lại. Chọn **Chỉ xem** khi so sánh để tránh ghi thêm hồ sơ.

Khi có dòng **Đang cắt ROI**, AI thực sự đang dùng phần ảnh cắt. Nếu hiện **Đang dùng toàn khung · Kiểm tra ROI**, hãy kiểm tra đa giác và độ phân giải trong cấu hình của video. Công tắc bị khóa khi xem **Video Gốc (MP4)**. Lựa chọn chỉ có hiệu lực trong tab đang mở. Tải lại trang sẽ lấy lại mặc định của máy chủ.

[Mục 13.5](docs/reports/muc_13_5/bao_cao.md) ghi nhận hai ID thay phiên nhau trên biển Ép kính ở video 07. Sau khi sửa cách nối vết ở [mục 13.6](docs/reports/muc_13_6/bao_cao.md), toàn khung giữ một ID và báo ở giây 3,25. Cắt ROI vẫn báo ở giây 3. Mỗi chế độ báo tại 16 vị trí tĩnh rõ trên 7 clip AI. Đây là kết quả hồi quy trên các cảnh đã xem.

Mặc định `enhancements.roi_crop.enabled` trong `configs/settings.yaml` là `false`. Cả `monitor`, `dashboard` và `benchmark` đều nhận `--roi-crop` để bật hoặc `--no-roi-crop` để tắt cho lần chạy hiện tại. Ví dụ, `python main.py --mode dashboard --roi-crop` khởi động với công tắc bật sẵn.

Khi cần xử lý thiếu sáng, hệ thống áp dụng CLAHE trên toàn khung trước khi cắt. YOLO dùng một hình chữ nhật bao mọi ROI, đệm mỗi phía theo `padding_ratio` (mặc định 8% chiều rộng hoặc chiều cao ảnh gốc). Hộp được đưa về tọa độ gốc trước ByteTrack. Vùng xét vi phạm và cách lưu ảnh giữ nguyên.

Tracker dùng toàn khung nếu vùng cắt không hợp lệ, vượt biên hoặc phủ toàn ảnh. Từ mục 20.3, `monitor` kiểm tra nguồn, đa giác và kích thước tham chiếu trước khi tạo tracker. Cờ `--edge-roi` yêu cầu cắt thành công. Biển ngoài phần ảnh cắt có thể mất dấu. Xem [kết quả thử 7 video mô phỏng và chi phí CPU](docs/reports/muc_13_4/bao_cao.md) trước khi bật thường xuyên.

#### Raspberry Pi 4

[Bộ triển khai Pi 4](deploy/pi4/README_PI4.md) lấy kích thước cơ sở và mức bỏ khung từ `detector.imgsz` và `performance.pi4_frame_skip` trong YAML. Mặc định là 640 px, skip 11, tương ứng 2 lượt AI/giây ở nguồn 24 FPS. Tracker có thể tăng lên 960 px. Cấu hình 960 px cố định được đo riêng.

Sau khi cài bằng `bash deploy/pi4/setup_pi4.sh` trên Pi, chạy từ thư mục gốc bằng Python của môi trường Linux vừa tạo.

```bash
.venv/bin/python deploy/pi4/run_pi4.py check
.venv/bin/python deploy/pi4/benchmark_pi4.py --max-frames 240
.venv/bin/python deploy/pi4/benchmark_pi4.py --duration-seconds 300 --profile pi4
```

Chế độ thời lượng tự lặp clip tại cuối tệp. Để tạo video MP4 5 phút riêng, dùng `.venv/bin/python deploy/pi4/prepare_loop.py --minutes 5` khi đã có FFmpeg. Tệp được lưu ngoài danh mục đánh giá trong `artifacts/pi4/`. [Kết quả mục 11](docs/reports/muc_11_6f5cbfe/bao_cao.md) là phép thử Windows với dữ liệu mô phỏng. Chưa có số đo nhiệt độ, tốc độ hay độ bền trên Pi 4.

## 3. Đọc kết quả theo đúng đơn vị

### Mục 22.6.2 · Kiểm chứng 14 bảng trước buổi bảo vệ

Nhấp đúp [KIEM_CHUNG_SO_LIEU.cmd](KIEM_CHUNG_SO_LIEU.cmd) trong thư mục dự án. Công cụ đọc tệp lưu trên máy và mở kết quả ở bảng 4. Chọn một bảng để xem phép tính, tệp nguồn và SHA-256. Bảng 9 cho lọc theo video và mã biển. Bảng 14 có ảnh toàn cảnh và vùng phóng to cho ba FN và một FP.

[Hướng dẫn kiểm chứng và xử lý chênh lệch](scripts/table_proof/README.md) · [Mốc SHA-256 của các tệp đầu vào](scripts/table_proof/inputs.json)

### Mục 22.6.1 · Bộ chấm mặc định GT v1.1

[14 bảng Word](docs/reports/muc_22_6_1/Bang_ket_qua_DATN_22_6_1.docx) · [14 bảng PDF](docs/reports/muc_22_6_1/Bang_ket_qua_DATN_22_6_1.pdf) · [7 hình PDF](docs/reports/muc_22_6_1/Hinh_thuc_nghiem_22_6_1.pdf) · [Tệp hình và cách kiểm chứng](docs/reports/muc_22_6_1/README.md)

[SỐ LIỆU THỰC NGHIỆM: [GT v1.1](configs/ground_truth/v1.1/labels.json), [từng video](artifacts/evaluation/gt_v1_1/verified/per_video.csv), [từng biển](artifacts/evaluation/gt_v1_1/verified/per_object.csv), [thay đổi nhãn](artifacts/evaluation/gt_v1_1/doi_chieu_v1_0_v1_1.csv)] Sáu clip mô phỏng AI, 60 giây. Dashboard và CLI chấm 43 biển cần báo và 2 biển bình thường. Có 40 TP, 1 FP, 3 FN, 2 TN. Precision 40/41 = 97,56%, Recall 40/43 = 93,02%, **F1 80/84 = 95,24%**. T11 ở video 6 tạo dòng thứ 46 vì không có nhãn ghép.

Người dùng sửa hộp V5_OBJ_3 và loại V6_OBJ_13 sau khi xem kết quả v1.0. Số cảnh báo giữ nguyên ở 41. F1 tăng 1,12 điểm phần trăm do giảm một nhãn dương từng bị bỏ sót. Sáu video đã dùng trong phát triển, chưa đo trên CCTV thực hoặc Pi 4.

[SỐ LIỆU THỰC NGHIỆM: [16 cấu hình ngưỡng](docs/reports/muc_22_6_1/sweep.json), [6 cấu hình ByteTrack](artifacts/evaluation/gt_v1_1/bytetrack/summary.csv), [4 lịch suy luận](artifacts/evaluation/gt_v1_1/scale/summary.csv)] Giữ mặc định toàn khung, chu kỳ 16. Ba lịch có cùng F1 95,24%. Chạy 960 cố định đạt 92,68%.

<details>
<summary>Lưu trữ các mục 22.2–22.6 theo GT v1.0 trước lần duyệt 87</summary>

### Mục 22.2 · Đánh giá trước đây trên sáu video

[Ground Truth v1.0](configs/ground_truth/v1.0/labels.json) gồm 44 biển cần cảnh báo và 2 biển đối chứng do người dùng duyệt với hỗ trợ của YOLO. Phạm vi là biển đặt trên hè, loại biển gắn trên cao. Lượt chạy dùng ONNX trên CPU Windows, toàn khung, skip 2, ROI B cho video đầu. Sáu video mô phỏng dài tổng cộng 60 giây.

| Bộ chấm | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| GT v1.0 · 6 video · 46 nhãn | 40 | 1 | 4 | 2 | 97,56% | 90,91% | **94,12%** |
| Đối chứng cũ · 3 video · 16 nhãn | 13 | 2 | 1 | 2 | 86,67% | 92,86% | 89,66% |

Tính trên tổng số cảnh báo theo đối tượng. Với GT v1.0, Precision = 40/41, Recall = 40/44 và F1 = 80/85. Bảng có 47 dòng vì track 11 của video 6 được xác nhận nhưng không ghép được nhãn, nên tính thêm một FP. Ba lượt lặp giữ nguyên kết luận của 46 nhãn. Mẫu vẫn chỉ có 46 biển. Hai bộ chấm khác nhau nên chênh lệch F1 không đo mức cải thiện thuật toán. Chưa thể suy rộng từ hai biển đối chứng sang tỷ lệ báo giả ngoài đường.

[SỐ LIỆU THỰC NGHIỆM: [báo cáo](artifacts/evaluation/gt_v1/BAO_CAO_DANH_GIA_VIDEO_MO_PHONG.md), [từng video](artifacts/evaluation/gt_v1/per_video.csv), [từng biển](artifacts/evaluation/gt_v1/per_object.csv), [ba lượt chạy](artifacts/evaluation/gt_v1/system_eval_results.json), [đối chứng cũ](docs/maintenance/evidence/21_8_4/system_eval_results.json)]

### Mục 22.3 · Truy nguyên bốn cảnh báo bỏ sót và một cảnh báo thừa

[Xem từng khung ngoại tuyến](artifacts/evaluation/gt_v1_diagnostics/Xem_5_truong_hop.html) · [Phân tích và cách tái lập](artifacts/evaluation/gt_v1_diagnostics/README.md) · [400 lượt đối chiếu](artifacts/evaluation/gt_v1_diagnostics/trace.csv)

### Mục 22.4.1 · Toàn khung và cắt ROI

Cả hai cấu hình đạt F1 94,12% trên cùng 46 nhãn. Cắt ROI tìm lại một biển ở video 3, bỏ sót thêm một biển ở video 4 và đổi vị trí cảnh báo thừa từ video 6 sang video 5. Thời gian CPU trung vị tăng 7,54%. Giữ mặc định toàn khung cho bộ chấm này.

[SỐ LIỆU THỰC NGHIỆM: [đối chiếu từng video](artifacts/evaluation/roi_ab_22_4_1/Doi_chieu_ROI.html), [phương pháp và cách chạy lại](artifacts/evaluation/roi_ab_22_4_1/README.md), [bốn cặp đo](artifacts/evaluation/roi_ab_22_4_1/trials.json)]

### Mục 22.4.2 · Đối chứng ByteTrack

Giữ cấu hình gốc. Trong sáu cấu hình, mức cao nhất vẫn là Recall 90,91% và F1 94,12%. Cấu hình thu được nhiều quan sát nhất trên bốn biển bị bỏ sót chưa giúp xác nhận thêm biển nào. Khi thay biển ở vị trí gần nhau trong mô phỏng, hai biển có thể bị tính chung thời gian.

[SỐ LIỆU THỰC NGHIỆM: [so sánh tương tác](artifacts/evaluation/bytetrack_22_4_2/Doi_chieu_ByteTrack.html), [phương pháp, giới hạn và tái lập](artifacts/evaluation/bytetrack_22_4_2/README.md), [bảng kết quả](artifacts/evaluation/bytetrack_22_4_2/summary.csv)]

### Mục 22.4.2.1 · Tách thời gian khi hai biển thay chỗ

Trước khi phát cảnh báo, hệ thống kiểm tra vị trí của biển theo hộp đo trước khi làm mượt. Nếu vị trí không còn khớp, biển phải tích lũy thời gian từ đầu dù ByteTrack vẫn giữ ID. Trong 42 ca đổi biển mô phỏng, số cảnh báo sớm giảm từ 14 xuống 0. Khi hai biển trùng vị trí và kích thước, chỉ dựa vào hình học vẫn có thể nhầm. Trên 6 video AI đã duyệt, F1 giữ ở 94,12%.

[SỐ LIỆU THỰC NGHIỆM: [báo cáo và cách chạy lại](artifacts/evaluation/identity_22_4_2_1/README.md), [126 ca mô phỏng](artifacts/evaluation/identity_22_4_2_1/pairs.csv), [kết quả từng biển](artifacts/evaluation/identity_22_4_2_1/objects.csv)]

### Mục 22.4.2.2 · Ghép nhãn theo lượt quan sát thực tế

Bộ chấm `object_alert_v3` so sánh những lượt AI thực sự thấy từng track với những lượt thuộc khoảng nhãn. Trên video 4, hai cấu hình `match90` và `no_fuse` ghép T7 (77/80 lượt) thay cho T10 (3/80 lượt) vào `V4_OBJ_4`. Cả sáu cấu hình đạt F1 94,12% trên bộ video AI này. Kết quả mặc định và các cảnh báo thực tế của từng cấu hình giữ nguyên. Các báo cáo v2 phía trên lưu kết quả lịch sử.

[SỐ LIỆU THỰC NGHIỆM: [quy tắc và cách tái lập](artifacts/evaluation/matching_22_4_2_2/README.md), [bảng từng biển](artifacts/evaluation/matching_22_4_2_2/objects.csv), [kết quả v2 và v3](artifacts/evaluation/matching_22_4_2_2/summary.json)]

### Mục 22.4.3 · Đối chứng 640 và 960 trên CPU

Giữ mặc định 640/960 với chu kỳ 16. Trên sáu video AI, mặc định, 640 cố định và chu kỳ 4 cùng đạt F1 94,12%. Chạy 960 cố định bắt lại hai biển, bỏ sót thêm ba biển và loại được một cảnh báo nhầm. F1 đạt 93,98% với thời gian CPU trên Windows tăng 83,58% so với mặc định. Chưa đo trên Pi 4.

[SỐ LIỆU THỰC NGHIỆM: [lọc từng biển](artifacts/evaluation/scale_22_4_3/Doi_chieu_640_960.html), [phương pháp và giới hạn](artifacts/evaluation/scale_22_4_3/README.md), [số đo hai lượt](artifacts/evaluation/scale_22_4_3/verified/summary.csv)]

### Mục 22.4.4 · T11 và giới hạn của ba điểm đáy

Giữ cấu hình hiện tại. Trên sáu video AI, cả ba điểm đáy của T11 nằm trong ROI ở 76/76 lần quan sát. Tăng ngưỡng giao lên 75% loại được cảnh báo thừa nhưng làm mất 5 cảnh báo đúng. Cấu hình mặc định vẫn có 40 TP, 1 FP, 4 FN và 2 TN. Hộp 2D chưa đủ để xác minh vật thể có chân đế trên vỉa hè.

[SỐ LIỆU THỰC NGHIỆM: [xem khung 73 và thử 9 quy tắc](artifacts/evaluation/contact_22_4_4/T11.html), [phương pháp và giới hạn](artifacts/evaluation/contact_22_4_4/README.md), [bảng kết quả](artifacts/evaluation/contact_22_4_4/summary.csv)]

### Mục 22.4.5 · Quyết định về huấn luyện lại

Giữ YOLO26n hiện tại trước bảo vệ. Trong v13_clean/train có 1.331 hộp nhỏ rộng tối đa 16 px khi quy về cạnh dài 640. Trên v13_7/valid, ONNX ghép đúng 102/151 hộp thuộc nhóm này ở 640 và 119/151 ở 960. Bốn FN trên sáu clip AI liên quan cả điểm phát hiện, bám vết và điều kiện xác nhận. Chưa train v14.

[SỐ LIỆU THỰC NGHIỆM: [phân tích từng biển và kế hoạch dữ liệu](artifacts/evaluation/retrain_22_4_5/README.md), [kiểm kê và đối chiếu](artifacts/evaluation/retrain_22_4_5/summary.json)]

### Mục 22.5 · 14 bảng kết quả thực nghiệm

[Word](docs/reports/muc_22_5/Bang_ket_qua_DATN_22_5.docx) · [PDF](docs/reports/muc_22_5/Bang_ket_qua_DATN_22_5.pdf) · [Nguồn và cách tái lập](docs/reports/muc_22_5/README.md)

[SỐ LIỆU THỰC NGHIỆM: [16 cấu hình trên sáu video AI](docs/reports/muc_22_5/sweep.json)] Cấu hình mặc định đạt 40 TP, 1 FP, 4 FN, 2 TN, F1 94,12%. Hai ngưỡng giao 20% và 30% cho cùng kết quả từng nhãn. Tăng lên 75% loại T11 nhưng mất thêm 5 TP. Bảy cảnh hồi quy, ảnh tĩnh và phép thử bền CPU được trình bày riêng.

### Mục 22.6 · Hình thực nghiệm cho báo cáo và slide

[Bảy hình PDF](docs/reports/muc_22_6/Hinh_thuc_nghiem_22_6.pdf) · [Hình PNG, SVG, năm ảnh phân tích lỗi và chú thích](docs/reports/muc_22_6/README.md)

[SỐ LIỆU THỰC NGHIỆM: [bảng nguồn 22.5](docs/reports/muc_22_5/tables.json), [nguồn ảnh và số khung](docs/reports/muc_22_6/sources.json)] Hình 1–2 dùng ảnh tĩnh. Hình 3–7 dùng sáu video AI đã duyệt. Khung vàng ở hình 6 là hộp nhãn của bốn biển bị bỏ sót. Khung cam là dự đoán T11 tại thời điểm cảnh báo ngoài nhãn. Chạy `.venv-demo/Scripts/python.exe -B -X utf8 docs/reports/muc_22_6/figures.py` để xuất lại hình và gói ZIP cục bộ.

</details>

### Mục 21.8.4 · Kết quả đối chứng lịch sử trên ba video

**F1 cảnh báo theo đối tượng đạt 89,66% trên 30 giây video AI có nhãn.** Lượt chấm dùng ONNX trên CPU Windows, toàn khung, bỏ 2 trong mỗi 3 khung. ROI A và B chỉ khác đa giác vỉa hè của clip thứ nhất. Khi chuyển sang B, riêng `V1_OBJ_1` đổi từ bỏ sót sang báo đúng. Cả ba lượt B trên cùng dữ liệu cho cùng ma trận.

| Vùng chấm | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| A · 7 đỉnh | 12 | 2 | 2 | 2 | 85,71% | 85,71% | 85,71% |
| B · 8 đỉnh | 13 | 2 | 1 | 2 | 86,67% | 92,86% | **89,66%** |

Có **16 nhãn và 2 cảnh báo chưa ghép**. Với B, Precision = 13/15, Recall = 13/14 và F1 = 26/29. Khoảng Wilson 95% lần lượt là 62,12–96,26% cho Precision và 68,53–98,73% cho Recall. Các biển trong cùng cảnh có thể tương quan. Chưa có phép đo F1 độc lập cho cấu hình demo `--edge-roi`, CCTV thực địa hay Pi 4.

**Ba clip thử tải riêng** cho 26 track xác nhận và 26 cảnh báo sau chống trùng. Lượt thử tải này không dùng nhãn. Để trích số liệu, dùng [biên bản 21.8.4](docs/maintenance/TEST_BASELINE.md) và [giới hạn thực nghiệm](docs/overview/known_limitations.md). Biên bản phân biệt kết quả lần này với 27 track trong báo cáo thử tải cũ.

[SỐ LIỆU THỰC NGHIỆM: [chấm từng đối tượng](docs/maintenance/evidence/21_8_4/system_eval_results.json), [thử tải](docs/maintenance/evidence/21_8_4/synthetic_stress_test_results.json)] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:130–175,220–253, src/evaluation/stress_test_synthetic.py:187–213]

### Mục 21.6.4 · Đọc số lượt quan sát

Khi mất dấu biển, tracker có thể giữ một hộp tạm trên màn hình. Quy tắc `observed_only_v1` đếm riêng các hộp này. Chỉ hộp quan sát được dùng để tính độ tin cậy trung bình, chọn ảnh và ghép nhãn. Benchmark cũng loại hộp tạm khỏi số lượt thỏa điều kiện không gian. [ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:249–265,346–356, src/evaluation/benchmark.py:249–266]

Ba clip mô phỏng có nhãn, toàn khung, ROI B, skip 2 cho 1.417 lượt quan sát và 112 hộp tạm. Một khung có thể chứa nhiều biển. Cả 18 dòng chấm giữ nguyên kết luận, F1 cảnh báo theo đối tượng vẫn là 89,66%. [SỐ LIỆU THỰC NGHIỆM: [đối chiếu từng dòng](docs/maintenance/evidence/21_6_4_observations.json)]

### Mục 18 · Số liệu của gói đối chứng

Các phép đo dưới đây thuộc M18. [Tổng duyệt 21.7.5](docs/maintenance/TEST_BASELINE.md) kiểm tra luồng thao tác và lưu hồ sơ trên bản phát triển. Không suy ra F1 mới từ lượt tổng duyệt.

| Phép đo thực hiện lại ngày 16/12/2026 | Kết quả | Cách hiểu |
|---|---|---|
| 3 clip có nhãn, toàn khung, skip 2 | Precision 86,67% · Recall 92,86% · **F1 89,66%** | ROI B, 16 nhãn và 2 cảnh báo chưa ghép. Ba lượt cùng kết quả |
| 3 clip thử tải, toàn khung, skip 2 | 26 track xác nhận, 26 cảnh báo sau chống trùng | Lượt thử tải không chấm F1 |
| 7 clip, `--edge-roi` | 16/16 vị trí dự kiến, 0/8 đối chứng, 5 để riêng | 48 ảnh, 7 chuỗi khớp mục 17. Biển 03.1 chỉ giữ xác nhận 4/14 lượt từ giây 3 |
| Cảnh 01 lặp 60 vòng, `--edge-roi` | **23,10 khung nguồn/s**, 1,93 lượt AI/s, CPU 32,32% | Video 600 giây mất 623,33 giây. 4 hồ sơ, 12 ảnh, 0 ghi trùng, 0 lỗi lưu |
| Diễn tập duyệt | 4/4 ảnh lớp phủ khớp SHA-256, 4 chuyển trạng thái có nhật ký | Thử trên bản sao. DB thử bền gốc còn đủ 4 hồ sơ chờ duyệt |

[SỐ LIỆU THỰC NGHIỆM: [kết quả chấm và thử tải](docs/reports/muc_18/evaluation.json), [29 vị trí](docs/reports/muc_18/signs.csv), [10 phút](docs/reports/muc_18/skip11/summary.json), [duyệt hồ sơ](docs/reports/muc_18/review.json)]

**Cách đọc FPS** · M18 dùng phép đo riêng của `soak.py`. Trên bản hiện tại, Monitor in FPS trung bình toàn phiên và số lượt AI mỗi giây, cùng chia cho thời gian của vòng xử lý. FPS làm mượt (EMA) chỉ xuất hiện trên lớp phủ trực tiếp. [ĐÃ XÁC MINH TRONG CODE: main.py:301,354–355,431,463–481, src/utils/fps_tracker.py:6–41, docs/reports/muc_15/soak.py:81–91,119,178–187]

### Số liệu các mốc trước để đối chiếu

| Phép đo | Kết quả | Giới hạn |
|---|---|---|
| Đánh giá đối tượng, ROI B | 16 nhãn, 21 track, 18 dòng chấm. TP 13, FP 2, FN 1, TN 2 | 3 clip mô phỏng có nhãn, skip 2. Một TN không ghép được track |
| Precision, Recall, F1 | 86,67% · 92,86% · **89,66%** | F1 bằng mốc 01. ROI A đạt 85,71% trên cùng bộ chấm |
| Thử tải nhiều ROI | 26 track xác nhận, 26 cảnh báo mới | 3 clip khác, lượt thử tải không dùng nhãn |
| CLI và Dashboard | Mỗi đường chạy tạo 15 hồ sơ, 45 JPEG. Kiểm tra được cả 15 ảnh có lớp phủ | Đã đăng nhập khi phát AI, hai CSDL thử riêng |
| Benchmark CPU | PyTorch 20,5 FPS · ONNX 26,8 FPS | 100 khung của clip đầu, skip 0, kích thước cơ sở 640. Không gồm ghi hồ sơ hoặc truyền MJPEG |
| Hồi quy mục 12 | 247 đạt, 0 bỏ qua | Bản sao cô lập ngày 13/12/2026 |
| Hồi quy mục 13.4 | [276 đạt](docs/reports/muc_13_4/kiem_thu_dashboard.txt) | Gồm 9 trường hợp bổ sung cho công tắc Cắt ROI trên Dashboard |
| Hồi quy mục 13.6 | [285 đạt](docs/reports/muc_13_6/pytest.txt) | Thêm 9 ca kiểm tra ID khi hai hộp gần trùng đổi thứ tự |

[SỐ LIỆU THỰC NGHIỆM: [kết quả video](docs/reports/muc_12_6f5cbfe/ket_qua_video.json), [CLI và Dashboard](docs/reports/muc_12_6f5cbfe/cli_dashboard.json), [kiểm chứng](docs/reports/muc_12_6f5cbfe/kiem_chung.json)]

### Mục 14 · Đối chiếu 7 video AI

[Báo cáo và cách chạy lại](docs/reports/muc_14/bao_cao.md) · [29 vị trí](docs/reports/muc_14/signs.csv) · [Cảnh báo](docs/reports/muc_14/alerts.csv) · [291 kiểm thử đạt](docs/reports/muc_14/pytest.txt)

Trên 68 giây video mô phỏng đã dùng ở mục 13.5–13.6, toàn khung và cắt ROI cùng báo 16/16 vị trí dự kiến, không báo ở 8 vị trí đối chứng. Tách riêng 5 vị trí chưa rõ. Cắt ROI tăng số vị trí có bám từ 19 lên 23 trong 29 vị trí, tốc độ xử lý tệp trên CPU giảm từ 62,25 xuống 46,89 khung nguồn/s với một lượt AI mỗi 3 khung. Dashboard bật cắt ROI tạo 16 hồ sơ khớp lượt dòng lệnh tương ứng. Các số này dùng kiểm tra hồi quy, chưa đo trên CCTV thực địa hay Pi 4.

[SỐ LIỆU THỰC NGHIỆM: [summary.json](docs/reports/muc_14/summary.json), [dashboard.json](docs/reports/muc_14/dashboard.json), [kiểm tra chéo](docs/reports/muc_14/checks.json)]

### Mục 15 · Thử bền CPU trên video 10 phút

[Báo cáo và lệnh tái lập](docs/reports/muc_15/bao_cao.md) · [Skip 2](docs/reports/muc_15/skip2/summary.json) · [Skip 11](docs/reports/muc_15/skip11/summary.json) · [Kiểm thử](docs/reports/muc_15/pytest.txt)

Clip AI 01 lặp 60 lần, mỗi lượt đọc đủ 14.400 khung. Trên CPU i5-10300H, toàn khung với `skip=2` đạt 23,27 khung/s, tải CPU trung bình 84,14% và ghi đủ 4 hồ sơ. Với `skip=11`, tải CPU còn 34,60% nhưng chỉ ghi 3/4 hồ sơ. Không ghi trùng trong hai phiên. Khi phát lại toàn bộ tệp không khóa FPS, cắt ROI giúp `skip=11` ghi đủ 4 hồ sơ. Mục 16 bổ sung lượt đo đồng bộ.

[SỐ LIỆU THỰC NGHIỆM: [mẫu 2](docs/reports/muc_15/skip2/samples.csv), [mẫu 11](docs/reports/muc_15/skip11/samples.csv), [đối chứng cắt ROI](docs/reports/muc_15/skip11/diag_crop.json)]

### Mục 16 · Cấu hình Edge cắt ROI cho monitor

[Báo cáo và lệnh tái lập](docs/reports/muc_16/bao_cao.md) · [Báo cáo HTML ngoại tuyến](docs/reports/muc_16/report.html) · [Đối chiếu 29 vị trí](docs/reports/muc_16/clips/signs.csv) · [Kiểm thử](docs/reports/muc_16/pytest.txt)

```bash
python main.py --mode monitor --edge-roi --source data/videos/gemini_generated_video_144e1ad8.mp4 --config configs/roi_gemini_generated_video_144e1ad8.json --db artifacts/muc16/demo.db --evidence-dir artifacts/muc16/evidence
```

`--edge-roi` chọn ONNX, đồng bộ khi phát tệp, cắt ROI và lấy `performance.pi4_frame_skip` từ YAML (hiện là 11). Cần ROI đúng nguồn có độ phân giải tham chiếu và cắt được ảnh. Mặc định vẫn là toàn khung, `skip=2`. Cờ `--edge` hiện có giữ nguyên hành vi. [ĐÃ XÁC MINH TRONG CODE: main.py:66–91,145–171,627–628]

Trên i5-10300H, lượt 10 phút đạt 23,36 khung nguồn/s, 1,95 lượt AI/s, 34,42% CPU và lưu 4/4 hồ sơ. Trên 7 video AI, cả mặc định và Edge cắt ROI cùng báo 16/16 vị trí dự kiến. Biển nhỏ `01.7` giữ xác nhận tốt hơn. Biển đêm `05.2` chỉ còn 3/14 lượt xác nhận thật từ giây thứ 3. Dùng tùy chọn theo từng camera. Chưa đo trên Pi 4.

[SỐ LIỆU THỰC NGHIỆM: [10 phút](docs/reports/muc_16/skip11/summary.json), [7 video](docs/reports/muc_16/clips/metrics.json), [video 05](docs/reports/muc_16/clips/probe_05.json)]

### Mục 17 · Giữ thời gian quan sát và tìm lại biển trong cảnh tối

[Báo cáo và lệnh tái lập](docs/reports/muc_17/bao_cao.md) · [So sánh từng khung](docs/reports/muc_17/report.html) · [29 vị trí](docs/reports/muc_17/clips/signs.csv) · [347 kiểm thử đạt](docs/reports/muc_17/pytest.txt)

Đã xử lý sai số số thực ở biên 1,5 giây cho cả bộ xác nhận và bộ lọc chuyển động. Khi đang cắt ROI và áp dụng CLAHE, tracker có thể nâng lượt kế tiếp lên 960 px để tìm lại biển vừa mất dấu. Không cộng thời gian cho hộp tạm hoặc khoảng bị che. Cấu hình cũ và lệnh `--edge-roi` vẫn dùng được.

[ĐÃ XÁC MINH TRONG CODE: src/tracking/motion_filter.py:17–22,91,165–167, src/tracking/verifier.py:163–171,266–287, src/tracking/tracker.py:202–225,329–337]

Biển đêm `05.2` tăng từ 3/14 lên 10/14 lượt xác nhận thật sau mốc 3 giây. Với 7 video AI, Edge cắt ROI vẫn báo đúng 16/16 vị trí dự kiến. Chuỗi dài nhất thiếu xác nhận ở `05.2` giảm từ 11 xuống 3 lượt, số lần gián đoạn tăng từ 1 lên 2. Trung vị thời gian chạy tracker trên clip 05 tăng 7,1% so với chỉ sửa thời gian. Chưa đo trên Pi 4.

[SỐ LIỆU THỰC NGHIỆM: [video 05](docs/reports/muc_17/night.json), [7 video](docs/reports/muc_17/clips/metrics.json), [đối chiếu chạy đồng bộ](docs/reports/muc_17/preset/check.json)]

### Phát hiện trên ảnh tĩnh

Đếm trực tiếp trong `data/datasets/v13_clean` được **2.674 ảnh** (2.140 train, 267 valid, 267 test) và **8.097 dòng nhãn** thuộc một lớp. Mỗi ảnh có tệp nhãn tương ứng. Xem [kiểm kê từng tập](docs/maintenance/evidence/inventory.json). Số ảnh không đại diện cho số cảnh độc lập.

[Mục 13.7](docs/reports/muc_13_7/bao_cao.md) tạo riêng [v13_7](data/datasets/v13_7/data.yaml) từ `v13_2b_filtered`, gồm 2.566 ảnh và 7.676 hộp. Đã sửa phần chân của 18 hộp train và 8 hộp valid, giữ nguyên 267 cặp ảnh và nhãn test. Chưa huấn luyện trên bản này.

[Mục 13.8](docs/reports/muc_13_8/bao_cao.md) đo lại `best.pt` trên 257 ảnh validation của `v13_7` với 704 hộp. Ở 640 và 960 px, mAP50–95 lần lượt là 59,51% và 64,28%. Với cùng điểm tối thiểu 0,22 và IoU ≥ 0,50, phát hiện được 203 và 219 trong 264 biển nhỏ. Giữ trọng số hiện tại. Số liệu này chỉ đánh giá phát hiện trên ảnh tĩnh.

[SỐ LIỆU THỰC NGHIỆM: [validation.json](docs/reports/muc_13_8/validation.json), [analysis.json](docs/reports/muc_13_8/analysis.json)]

[Mục 13.9](docs/reports/muc_13_9/bao_cao.md) kiểm tra bản ONNX đang dùng trên cùng tập valid. Ở 640 và 960 px, ONNX đạt mAP50–95 lần lượt 58,23% và 62,76%. Khi chọn cùng đầu phát hiện end-to-end, PyTorch cho kết quả tương ứng đến hai chữ số thập phân. Trong `ObjectTracker`, ở ngưỡng chấm 0,22, ONNX ghép đúng 194 và 216 trong 264 biển nhỏ trước ByteTrack. Cần phân biệt các con số này với kết quả PyTorch mặc định ở mục 13.8.

[SỐ LIỆU THỰC NGHIỆM: [validation.json](docs/reports/muc_13_9/validation.json), [comparison.json](docs/reports/muc_13_9/comparison.json)]

[Mục 13.10](docs/reports/muc_13_10/bao_cao.md) rà 39 nhãn nhỏ trên 29 ảnh bị ONNX bỏ sót ở cả 640 và 960 px. Trong số này, 28 có hộp đủ IoU nhưng điểm dưới 0,22. Chia ảnh thành hai phần tìm lại 7 ca, đồng thời làm số biển nhỏ đúng trên toàn tập giảm từ 216 xuống 212. Giữ cấu hình hiện tại và dùng các trường hợp này để trình bày giới hạn của hệ thống.

[SỐ LIỆU THỰC NGHIỆM: [summary.json](docs/reports/muc_13_10/summary.json), [cases.csv](docs/reports/muc_13_10/cases.csv)]

#### Thí nghiệm trước trên v13_clean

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

Chạy từng lệnh PowerShell từ thư mục gốc dự án theo mục đích.

**Kiểm bản đang phát triển**. Lệnh mặc định chạy `tests/` và các bộ kiểm thử mục 14–17 theo [pytest.ini](pytest.ini). Không cần ZIP M18. Chỉ định riêng `tests/` sẽ bỏ qua các bộ mục 14–17.

```powershell
.\.venv-demo\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --tb=short
```

Để chạy lại [tổng duyệt giao diện](docs/maintenance/TEST_BASELINE.md), cần thêm Playwright cho Node.js và Microsoft Edge. Đây là bước riêng với pytest. Khi chỉ mở [kịch bản ngoại tuyến](docs/maintenance/DEMO_21_7_5.html), không cần cài Playwright.

**Kiểm ZIP gốc M18**. Lệnh đối chiếu gói với [release.json](docs/reports/muc_18/release.json), kiểm CRC và SHA-256 từng tệp mà không giải nén.

```powershell
.\.venv-demo\Scripts\python.exe -B -X utf8 scripts/check_m18.py
```

ZIP nằm ngoài Git. Giữ bản gốc ở `artifacts/releases/DATN20224083_v2.0_M18.zip` hoặc thêm `--zip "D:\Backup\DATN20224083_v2.0_M18.zip"` vào lệnh trên. Nếu thiếu gói, lệnh kiểm ZIP sẽ báo lỗi.

Chỉ chạy `test_release.py` và đóng gói lại M18 từ [bản sao đúng commit 9c931ce](docs/maintenance/TEST_BASELINE.md). Kiểm thử này so mã nguồn với mốc lịch sử. ZIP đóng gói lại có thể khác mã băm dù nội dung từng tệp trùng khớp.

### Chấm video trên Dashboard và dòng lệnh · Mục 22.2

Trên Dashboard, vào **Video AI → Đánh giá video · Ground Truth**. Quản trị viên hoặc giám sát viên chọn sáu video mặc định, một video riêng hoặc bộ đối chứng cũ, rồi nhấn **Chạy đánh giá**. Video tải lên và ROI tự vẽ không thay đổi bộ chấm. Chạy `python scripts/check_frozen_gt.py` để kiểm tra dữ liệu GT v1.1 trước khi chấm.

Dùng `--help` hoặc `-h` để đọc hướng dẫn trước khi tải thư viện AI. Nếu bỏ qua `--out-dir`, mỗi lần chạy tự tạo một thư mục riêng trong `artifacts/runs/evaluation/`. Xem đường dẫn in trên màn hình. Nếu muốn đặt tên, chọn một thư mục **chưa tồn tại**, kể cả khi lần trước bị ngắt.

```powershell
python src/evaluation/evaluate_videos.py --help
python src/evaluation/stress_test_synthetic.py --help

# Chấm sáu video, đối chứng ba video và thử tải riêng
python src/evaluation/evaluate_videos.py --out-dir "artifacts/runs/evaluation/cham-01"
python src/evaluation/evaluate_videos.py --legacy --out-dir "artifacts/runs/evaluation/doi-chung-01"
python src/evaluation/stress_test_synthetic.py --out-dir "artifacts/runs/evaluation/tai-01"
```

- **Chỉ sử dụng kết quả có tệp `COMPLETE`**. Cả hai lệnh xuất JSON và Markdown. Lệnh chấm có thêm `per_video.csv`, `per_object.csv`, `evaluation_run.log` và thư mục `video_eval_crops/`. Nếu gặp lỗi, giữ thư mục dở dang để xem nguyên nhân và chạy lại với tên mới.
- Kiểm tra `$LASTEXITCODE` ngay sau từng lệnh. Trợ giúp hoặc chạy thành công trả `0`. Lỗi ghi hoặc xử lý trả `1`, sai tham số hoặc trùng thư mục trả `2`, Ctrl+C trong khi đánh giá trả `130`.
- Dashboard lưu từng lượt vào thư mục riêng dạng `artifacts/runs/evaluation/web-*`. Khi mở lại, Dashboard ưu tiên lượt Web sáu video đã hoàn tất gần nhất khớp phiên bản, SHA-256 nhãn và giao thức chấm, sau đó dùng bản lưu trong `artifacts/evaluation/gt_v1_1/verified/`. Các thư mục CLI tự tạo không thay thế kết quả trên Web. Nếu cần lưu trữ lâu dài, sao lưu cả thư mục vì Git bỏ qua `artifacts/runs/`.

[ĐÃ XÁC MINH TRONG CODE: src/evaluation_cli.py:10–47, src/frozen_gt.py:102, src/evaluation/evaluate_videos.py:488,947, src/dashboard/web_app.py:1949–1963,4067, src/evaluation/stress_test_synthetic.py:32–36,63–68,279–285,351–352] Mục 12 giữ [bản trích số liệu riêng](docs/reports/muc_12_6f5cbfe/ket_qua_video.json).

### Benchmark

**Benchmark** dùng mặc định tối đa 100 khung khi bỏ qua `--max-frames` trong `main.py` hoặc `--frames` trong `benchmark.py`. Nếu nhập giới hạn, hãy dùng số nguyên dương. Giá trị 0 hoặc âm trả mã 2. Nếu không có khung để đo sau khi khởi động, chương trình trả mã 1 và giữ nguyên báo cáo cũ. Khi chạy thành công từ dòng lệnh, chương trình ghi vào đúng đường dẫn `--report` nên hãy chọn tên mới nếu muốn giữ kết quả trước. [ĐÃ XÁC MINH TRONG CODE: main.py:528–546,629–647, src/evaluation/benchmark.py:49–60,287–289,398–402,481–514]

```powershell
python src/evaluation/benchmark.py --source "data/videos/video test.mp4" --config configs/roi_video_test.json --frames 100 --model models/best.pt --report artifacts/evaluation/final_pt.md
python main.py --mode benchmark --onnx --source "data/videos/video test.mp4" --config configs/roi_video_test.json --max-frames 100 --report artifacts/evaluation/final_onnx.md
```

Xem [nguồn video](docs/overview/nguon_video.md), [đối chiếu từng nhãn](docs/reports/muc_08_ec61cf0/bao_cao.md), [thử nhịp xử lý](docs/reports/muc_09_ec61cf0/bao_cao.md) và [nhật ký kiểm thử](docs/reports/muc_12_6f5cbfe/nhat_ky.txt). Khi trình bày, dùng đúng kết quả của từng cấu hình. Không suy ra tỷ lệ giảm FP từ số lượt hộp theo khung.
