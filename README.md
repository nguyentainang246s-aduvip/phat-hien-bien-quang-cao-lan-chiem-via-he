# DATN20224083 · Phát hiện biển hiệu có dấu hiệu lấn chiếm vỉa hè · v15

**Đồ án cử nhân CNTT · Nguyễn Đức Tài Năng · 20224083 · YOLO11n**

### Dashboard 29 dùng cá nhân trên Windows

Sau khi cài `.venv-demo` theo mục 2, nhấp đúp [CHAY_CA_NHAN.cmd](CHAY_CA_NHAN.cmd). Trang tự mở trên máy này, không cần tài khoản. Trong **Giám sát**, chọn video, bật **Lớp phủ AI** và **Lưu hồ sơ** rồi nhấn **Phát**. Nhấn **Enter** trong cửa sổ lệnh để tắt ứng dụng.

Với video mới, chọn **Thêm video** (MP4 tối đa 512 MiB), **Thiết lập ROI**, chấm ít nhất ba đỉnh quanh vỉa hè rồi chọn **Chốt vùng → Lưu ROI**. Thư viện và các vùng vẽ cục bộ dùng chung với bản có tài khoản. Cảnh báo của bản cá nhân lưu riêng trong `artifacts/personal/`. Chỉ dùng trên máy cá nhân tin cậy.

Trong **Hồ sơ**, lọc theo trạng thái, ngày hoặc nguồn. Mở **Chi tiết và minh chứng** để so ảnh gốc và kiểm tra SHA-256. Chọn **Xác nhận** hoặc **Bác bỏ** kèm lý do. Có thể đánh dấu đã xử lý hoặc mở lại hồ sơ đã xử lý, đã bác bỏ. **Nhật ký** ghi nhận thao tác chung dưới tên Cá nhân. Trang nghiên cứu vẫn ở `?tab=research`.

### Dashboard 29 có tài khoản

**Dashboard 29** · [Hướng dẫn sử dụng, kiểm thử và cập nhật PA2](docs/dashboard_29.md) · [Mã băm bản gốc v15-dashboard-29](docs/dashboard_29.sha256). Mã nguồn dùng chung hiện tại có bộ mã băm riêng `PERSONAL29_DIGESTS` trong [trình kiểm tra phiên bản](docs/reports/muc_26_6_43_48/launch_v15.py). Bản đối chứng `v15-defense-28` giữ [phân công học](docs/bao_ve_2_nguoi.md) và [mã băm riêng](docs/bao_ve_v15.sha256).

Hệ thống hỗ trợ cán bộ xem xét biển hiệu và biển quảng cáo từ một góc camera cố định. AI đề xuất hồ sơ `pending`. Người có thẩm quyền trong ứng dụng xem ảnh, đối chiếu hoàn cảnh và ghi quyết định. Hệ thống không tự xử phạt.

**Mô hình** · YOLO11n trên `v15_1_final`, dùng ONNX trên CPU. Lượt chính ở 640 px có thể chuyển sang 960 px. Xác minh ROI là lượt riêng ở 640 px. [Báo cáo v15](BAN_GIAO_V15/03_BAO_CAO/Do_an.pdf) · [14 video có nhãn](BAN_GIAO_V15/02_THUC_NGHIEM/du_lieu/gt14/scenes.csv) · [7 cảnh kiểm tra chức năng](BAN_GIAO_V15/02_THUC_NGHIEM/du_lieu/tinh_huong/minh_hoa.html)

**Trình diễn trên Windows** · Sau khi cài `.venv-demo` theo mục 2, nhấp đúp [CHAY_DEMO.cmd](CHAY_DEMO.cmd) ở thư mục gốc. Để xem nhanh, nhấn **Enter** cho Monitor chạy cảnh 01 rồi mở Dashboard. Khi bảo vệ, chọn **6** để mở Dashboard với hồ sơ mới, toàn khung và xác minh ROI như phép đo GT14. [Kịch bản và căn cứ số liệu](docs/bao_ve_v15.md).

**Thêm video** · Đăng nhập quản trị, chọn **Giám sát → Thêm video**, rồi **Thiết lập ROI** để vẽ và lưu vùng vỉa hè.

**Kiểm tra cảnh bị che** · Mở công cụ nghiên cứu trên PC bằng cách thêm `?tab=research` vào cuối địa chỉ trang chủ. Trong **Tùy chỉnh trình phát thử nghiệm**, dùng `gemini_generated_video_bb75d25e.mp4`, chọn 640 px trên phiên ONNX, bỏ 11 khung, bật cắt ROI và tắt xác minh ROI để đối chiếu Phụ lục A.4. Khung 97 chỉ còn ba biển được quan sát. Hộp tạm không được vẽ hay tính thêm thời gian. Giữa hai lượt AI, hình vẫn dùng kết quả lượt gần nhất.

**Đọc bộ đếm** · Cảnh báo của lượt phát bắt đầu lại khi tua. Tổng cảnh báo, hồ sơ mới và số lượt trùng tính cho cả phiên. Phiên chỉ xem không ghi hồ sơ. Khi ảnh xác nhận kém rõ, ảnh chú thích có thể thêm một dải tham chiếu cùng ID và ghi rõ thời gian tương đối. Ảnh gốc và ảnh cắt vẫn ở khung xác nhận.

**Hai phép đo** · Cấu hình toàn khung, bật xác minh ROI, dùng để đánh giá 14 video có nhãn. Bảy video tình huống kiểm tra cả cấu hình này và cấu hình cắt ROI. Hai bộ video được báo cáo riêng. Xem [hướng dẫn chạy lại](BAN_GIAO_V15/README.md).

## 1. Kiến trúc và nơi kiểm tra

```mermaid
flowchart LR
  Y["settings.yaml và tham số phiên"] --> C["config_loader"]
  V["Tệp hoặc camera cố định"] --> I["Đọc khung và thời điểm"]
  I --> T["YOLO11n + ByteTrack"]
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

CLI và trình phát AI của Dashboard là hai điểm vào. Mỗi phiên có trạng thái riêng. Phép đánh giá tệp ghép kết quả với nhãn, còn benchmark đo thời gian theo khung.

| Vị trí | Vai trò |
|---|---|
| `main.py`, `configs/settings.yaml`, `configs/bytetrack_custom.yaml` | Điểm chạy, cấu hình chung, tham số bám vết |
| `models/best.onnx`, `models/best.pt` | Trọng số YOLO11n và [mã SHA-256](configs/settings.yaml). Dùng `--model models/best.pt` để chỉ định PyTorch. |
| `data/videos/`, `configs/roi_*.json` | Tệp và đa giác tương ứng. Giữ nguyên tên `videotesst2.mp4` |
| `src/camera/`, `src/tracking/`, `src/roi/`, `src/violation/` | Thu hình, phát hiện, bám vết, kiểm tra vùng và thời gian |
| `src/evidence/`, `src/database/`, `src/dashboard/` | Ảnh, hồ sơ, quyền truy cập, giao diện |
| `src/evaluation/`, `tests/`, `deploy/pi4/` | Đánh giá, hồi quy và công cụ thử trên thiết bị biên |

## 2. Chạy từ thư mục gốc

### Menu trình diễn trên Windows

Để xem AI tạo hồ sơ, chọn **6**, đăng nhập cán bộ, chọn video đã có ROI, giữ **Lưu hồ sơ** và bấm **Phát**. Sau khi có cảnh báo, chọn **Xem hồ sơ chờ duyệt**. Hãy thử chống trùng trước khi đánh dấu hồ sơ đã xử lý.

Mở `CHAY_DEMO.cmd` bằng File Explorer. Tệp này tự chuyển đến thư mục dự án, chọn Python từ `.venv-demo` và kiểm tra các gói trước khi hiện menu. Nếu chưa có môi trường, thực hiện phần **Bộ cài Windows** bên dưới. Menu không tự tải hay cài thư viện.

| Phím | Cách sử dụng |
|---|---|
| **Enter** hoặc **1** | Chạy Monitor trên cảnh 01 mô phỏng, không mở cửa sổ video. Khi Monitor thành công, Dashboard tự mở. Chọn **Chỉ xem** để xem hồ sơ hoặc đăng nhập để duyệt. |
| **2** | Mở Giám sát với cấu hình demo có cắt ROI. Sang **Hồ sơ** để xem kết quả đã lưu. |
| **3** | Xem Monitor trực tiếp trên cảnh 01 bằng OpenCV. Nhấn **q** hoặc **Esc** trong cửa sổ video để dừng sớm. |
| **4** | Mở thẳng **Thiết lập ROI** trong Giám sát. Đăng nhập quản trị để lưu vùng. |
| **5** | Đo 100 khung của `video test.mp4` bằng ONNX. Khi đo thành công, lưu báo cáo Markdown trong `artifacts/demo/`. Nếu trùng dấu thời gian, thêm hậu tố `_1`, `_2`… để giữ các báo cáo cũ. |
| **6** | Phiên bảo vệ mới, dùng thư mục riêng `artifacts/demo/gt14-…/`. Đăng nhập để lưu hồ sơ. |
| **0** | Thoát menu. |

**Trở về menu từ Web** · Dừng video, lưu hoặc hoàn tất thao tác trên Web, sau đó nhấn **Enter** trong cửa sổ lệnh. Đóng tab riêng lẻ vẫn để máy chủ chạy. Mỗi lượt dùng một cổng trống trên `127.0.0.1`. Nếu trình duyệt không tự mở, dùng địa chỉ vừa in trong cửa sổ lệnh.

**Dữ liệu** · Các mục 1–5 dùng lại `artifacts/demo/demo.db` và `artifacts/demo/evidence/`. Hồ sơ được giữ lại giữa các lượt. Chạy lại cùng clip có thể bị chặn lưu trùng. Vùng lưu từ trình vẽ ROI tại `configs/local_roi/` dùng chung với ứng dụng. Monitor ưu tiên vùng đã lưu theo nội dung video và chạy `--edge-roi`. Dashboard ở mục 1, 2 khởi động với cắt ROI và mức bỏ khung theo `performance.pi4_frame_skip`. Benchmark dùng tệp đối chứng `configs/roi_video_test.json` và đo từng khung.

Để kiểm tra trước buổi bảo vệ mà không tạo hồ sơ, chạy `.\.venv-demo\Scripts\python.exe -B -X utf8 scripts/launch_demo.py --check`. Ngoài kiểm tra môi trường, cấu hình, tệp ONNX, tài nguyên Web và hai cặp video/ROI, lệnh này đọc khung đầu của cảnh 01 để tính kích thước vùng cắt sau khi thêm đệm. Chọn **1** để kiểm chứng suy luận và ghi ảnh thực tế.

**Nếu menu báo không cắt được cảnh 01**, chọn **4 → Thiết lập ROI**, mở `gemini_generated_video_144e1ad8.mp4`, chỉnh vùng cho sát vỉa hè rồi lưu và thử lại **1** hoặc **3**. Khi vẽ nhiều vùng, hệ thống cắt theo một hình chữ nhật bao tất cả các vùng. Nếu khung bao cộng đệm phủ kín ảnh, hai lựa chọn này sẽ dừng trước khi chạy AI. Bạn vẫn có thể giữ vùng đó và dùng **6** để chạy toàn khung với xác minh ROI.

### Bộ cài Windows

**Cài lần đầu để trình diễn** · Chỉ cần bộ demo ở khối lệnh đầu tiên. Sau khi kiểm tra môi trường đạt, mở `CHAY_DEMO.cmd` và chọn **6** để bảo vệ hoặc **Enter** để xem nhanh. Bộ kiểm thử và bộ tải dữ liệu là tùy chọn. Nên có mạng để pip lấy những gói chưa lưu đệm.

Dùng **Python 3.12 64 bit** trong PowerShell. Máy kiểm tra dùng Python 3.12.10. Tạo môi trường riêng cho demo và tải dữ liệu để mỗi môi trường chỉ có một gói cung cấp `cv2`. Trên máy đã có `.venv-demo`, bắt đầu bằng lệnh kiểm tra ở dòng cuối.

```powershell
py -3.12 -m venv .venv-demo
.\.venv-demo\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv-demo\Scripts\python.exe scripts/check_env.py --profile demo
```

Khi thấy `[OK]`, chạy `.\.venv-demo\Scripts\Activate.ps1` để dùng các lệnh `python` bên dưới. Nếu PowerShell chặn kích hoạt, thay `python` bằng `.\.venv-demo\Scripts\python.exe`. Gọi trực tiếp đường dẫn này cũng tránh chọn nhầm `.venv` cũ. Công cụ kiểm tra trả mã 1 khi thiếu gói, sai phiên bản, lỗi nạp thư viện hoặc `pip check` thất bại.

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

**Tệp cần có** · `scripts/launch_demo.py --check` kiểm tra `models/best.onnx`, tài nguyên Web, cảnh 01 (`gemini_generated_video_144e1ad8.mp4`) và `video test.mp4` cùng ROI tương ứng.

### Phân biệt lệnh chạy và menu

| Điểm vào, khi chưa ghi đè | Phạm vi suy luận | Bỏ khung | Nơi lưu |
|---|---|---|---|
| `main.py --mode monitor` với nguồn hợp lệ hoặc `--mode dashboard` | Toàn khung | 2 | `data/surveillance.db`, `artifacts/evidence/` |
| Monitor có `--edge-roi` | Bắt buộc cắt được ROI | 11 | Theo YAML nếu không chỉ định đường dẫn |
| Menu **1**, **3** | Monitor có `--edge-roi` | 11 | `artifacts/demo/demo.db`, `artifacts/demo/evidence/` |
| Menu **2**, **4** và Web sau **1** | Web mở với cắt ROI bật sẵn, có thể đổi trên trình phát | 11 | Cùng nơi lưu với Monitor của menu |
| Menu **5** | Benchmark ONNX toàn khung, ROI đối chứng | 0 | Báo cáo riêng trong `artifacts/demo/` |

Với tệp 24 FPS, bỏ 2 hoặc 11 khung tương ứng 8 hoặc 2 lượt AI mỗi giây **video**. Xem Hz đo được để biết tốc độ trên máy. `--edge` riêng bật ONNX và đồng bộ theo mặc định, vẫn giữ mức bỏ khung chung. `--edge-roi` chỉ dùng cho Monitor. 640 và 960 px là hai mức suy luận tự động mặc định. Trình phát Web còn cho chọn thủ công 1280 px. Các giá trị này độc lập với độ phân giải video nguồn.

### Chạy một clip với hồ sơ riêng

```powershell
python main.py --mode monitor --source data/videos/videotesst2.mp4 --config configs/roi_videotesst2.json --onnx --skip-frames 2 --sync-fps --headless --db data/demo_cli.db --evidence-dir artifacts/demo_cli
$LASTEXITCODE
python main.py --mode dashboard --port 8501 --db data/demo_cli.db --evidence-dir artifacts/demo_cli
```

Sau khi monitor kết thúc, mở Dashboard tại `http://127.0.0.1:8501`. Dùng cùng cặp đường dẫn để xem kết quả vừa ghi. Trong lần chạy mới có thể chọn cặp đường dẫn trống khác để tránh chống trùng với hồ sơ cũ. Bỏ `--headless` nếu muốn xem cửa sổ kết quả monitor. Lệnh `python main.py --mode roi --port 8501` mở giao diện ROI. Nếu muốn dùng chung tài khoản và nhật ký với hai lệnh trên, thêm `--db data/demo_cli.db --evidence-dir artifacts/demo_cli` vào lệnh ROI. Các bản lưu vùng nằm trong `configs/local_roi/`, dùng chung theo nội dung video ngay cả khi chọn DB khác.

**Kết quả lưu bằng chứng** Xem `$LASTEXITCODE` ngay sau lệnh monitor. Nếu kết thúc mà còn sự kiện chưa lưu được, chương trình trả mã `1` và in số sự kiện còn thiếu. Nhiều lần thử lỗi cho cùng một cảnh báo chỉ tính một sự kiện. Nếu thử lại thành công trong cùng chuỗi quan sát và phiên kết thúc bình thường, mã thoát là `0`. Khi có lỗi, kiểm tra thư mục ảnh và SQLite trước khi chạy lại clip.

### Thử trực tiếp trên Dashboard

```bash
python main.py --mode dashboard --port 8501 --db data/demo_dashboard.db --evidence-dir artifacts/demo_dashboard
```

- **Chỉ xem** cho phép xem hồ sơ và phát video. Luồng AI mở khi chưa đăng nhập sẽ không ghi hồ sơ. Không công khai máy chủ demo có tài khoản mặc định.
- **Giám sát** dùng chung danh sách video cho trình phát và trình vẽ ROI. Chọn tệp rồi bấm **Phát**. **Video gốc** cho phép tạm dừng. **Lớp phủ AI** dùng MJPEG, có thể dừng hoặc phát lại từ đầu. Đăng nhập để lưu hồ sơ hoặc bỏ chọn **Lưu hồ sơ** trước khi phát để chỉ xem. Rời trang sẽ dừng phiên. Tùy chọn **Ghi nhận lại** chỉ có trong công cụ nghiên cứu và chỉ bỏ qua chống trùng ở vòng đầu.
- **Cấu hình trình diễn** lấy giá trị phiên sau khi áp dụng cờ khởi động vào YAML. Trong công cụ nghiên cứu có thể thử bỏ qua 3 khung trên CPU. Các mức 0, 1, 2, 3, 5, 11 chỉ áp dụng cho trình phát. Đối chứng Pi 4 ngày 29/12 chỉ xét mức bỏ 11 khung trên tệp 24 FPS.
- **Hồ sơ** cho phép lọc theo ngày, trạng thái và nguồn trong danh sách đã tải. Gõ `#5` để tìm đúng mã hồ sơ hoặc nhập tên camera hay `track 5`. Ô tìm kiếm áp dụng cho tối đa 300 hồ sơ vừa tải, hiển thị 12 thẻ mỗi lượt. Bấm ảnh để phóng to, mở **Chi tiết và minh chứng → So sánh gốc** để đối chiếu và **Kiểm tra SHA-256** để đối chiếu từng lớp ảnh đã lưu. Hồ sơ bổ sung và hồ sơ ban đầu hiển thị mã của nhau để tra cứu bằng ô tìm kiếm.
- **Phân quyền** cho phép cán bộ và đội trưởng duyệt, bác bỏ hoặc đánh dấu đã xử lý. Chỉ đội trưởng được mở lại hồ sơ đã đóng. Quản trị viên quản lý tài khoản và lưu ROI, không duyệt hồ sơ. Nhật ký dành cho đội trưởng và quản trị viên. Khi có xung đột, hủy thao tác rồi làm mới để xem quyết định trước đó.
- **Khóa tài khoản** thu hồi các phiên của người đó trong tiến trình Dashboard. Sau khi mở khóa, cần đăng nhập lại. Phiên có thời hạn 8 giờ. Nếu phiên không còn hiệu lực khi luồng AI chuẩn bị lưu cảnh báo, trình phát dừng trước khi ghi hồ sơ đó. Nếu có cấu hình PIN tương thích cho công cụ cũ, PIN chỉ mang quyền cán bộ. Xem [kịch bản diễn tập phân quyền](docs/maintenance/check_21_7_4.py).
- **Tài nguyên ngoại tuyến** gồm `src/dashboard/dashboard.css` và `src/dashboard/review.js`. Giữ hai tệp này bên cạnh `web_app.py` khi sao chép dự án. Khởi động lại Dashboard sau khi cập nhật.

#### Duyệt hồ sơ

Khi bấm **Xác nhận** hoặc **Đánh dấu đã xử lý**, máy chủ kiểm tra lại từng ảnh đã đăng ký. Nếu thiếu ảnh, thiếu mã băm hoặc nội dung ảnh đã đổi, hồ sơ giữ nguyên trạng thái. Khi ghi nhật ký thất bại, SQLite cũng hoàn tác quyết định. Người duyệt vẫn có thể bác bỏ hồ sơ không đủ bằng chứng và phải ghi lý do. Đội trưởng mở lại hồ sơ đã bác bỏ về **Chờ duyệt**, hồ sơ đã xử lý về **Đã xác nhận**.

**Hồ sơ cũ.** Khi mở CSDL, chương trình bổ sung các cột còn thiếu. Ảnh gốc và ảnh cắt cũ có đường dẫn nhưng thiếu SHA-256 sẽ cần bằng chứng bổ sung. Khi hệ thống phát hiện lại tại cùng vị trí và hồ sơ đang chờ hoặc đã xác nhận bị lỗi, nó lưu một hồ sơ mới chờ duyệt và liên kết về bản cũ. Ảnh và quyết định cũ được giữ nguyên.

#### Chọn và lưu vùng vỉa hè

- **13 clip có sẵn.** Monitor và Dashboard nhận dạng nội dung video bằng SHA-256, kể cả khi đổi tên. Nếu chưa chỉnh sửa, chương trình lấy ROI từ [danh mục đối chiếu](configs/source_rois.json). Clip `video test.mp4` mặc định dùng B, có thể truyền tường minh ROI A. Danh mục có thêm mã của bản lặp 10 phút.
- **Thêm video trên Dashboard.** Quản trị viên chọn **Giám sát → Thêm video** và chọn MP4 tối đa 512 MiB. Ưu tiên H.264 để trình duyệt phát video gốc. Bấm **Thiết lập ROI** nếu video chưa tự mở. Chấm ít nhất 3 đỉnh, chọn **Chốt vùng → Lưu ROI → Phát với ROI**. Có thể chép tệp vào `data/videos/` rồi quét lại danh sách.
- **Tệp tải lên** nằm trong `data/videos/uploads/` trên máy chạy Dashboard. Video được giữ qua các lần mở, hiển thị cho người có thể xem Dashboard và bị loại khỏi Git. Mỗi lần nhận một tệp, kiểm tra định dạng và giải mã khung đầu. Hệ thống từ chối trùng tên và ghi nhật ký `VIDEO_UPLOAD` khi thành công. Video mới không tự tham gia bộ chấm điểm. Tệp có cùng nội dung dùng chung ROI theo SHA-256. Khi chưa có ROI, có thể xem Video Gốc. Monitor trả mã `2` và luồng AI có quyền ghi trả HTTP `422` nếu ROI không khớp nguồn.
- **Muốn dùng vùng đã chỉnh.** Bỏ `--config` để tự chọn `configs/local_roi/<SHA-256 của video>.json`. Sao chép thư mục này khi chuyển sang máy khác vì Git bỏ qua nó. Dùng `--config` với tệp đối chứng đúng nguồn để chạy lại vùng gốc. Phép đánh giá từng clip có nhãn vẫn dùng bản quy định trong danh mục chấm. Camera trực tiếp cần chỉ định ROI thủ công bằng `--config`.
- **Vẽ bằng OpenCV.** Chạy `python main.py --mode roi --opencv --source "data/videos/gemini_generated_video_144e1ad8.mp4"` cho cảnh 01. Thay tên tệp nếu cần. Bấm **S** để ghi, **Q** hoặc **Esc** để thoát. Vùng vẽ dở, đỉnh trùng, vùng tự cắt hoặc vượt biên đều bị từ chối. Nếu một tab khác đã lưu, mở lại video trước khi sửa tiếp.

#### Thời gian và độ đầy đủ của video

- **Chọn nhịp suy luận theo FPS nguồn.** Với clip 4 FPS, dùng `--skip-frames 2` để lấy một mẫu mỗi 0,75 giây. Nếu bỏ 11 khung, mỗi lần lấy mẫu cách nhau 3 giây, vượt giới hạn 1,5 giây. Khi thấy cảnh báo, giảm số khung bỏ qua. Đổi `--target-fps` chỉ thay nhịp phát.
- **Kiểm tra khi video dừng.** Nếu tệp khai báo nhiều khung hơn số đọc được, monitor báo lỗi và thoát với mã `1`. Hãy kiểm tra tệp gốc và bộ giải mã trước khi dùng kết quả. Nếu thiếu tổng số khung, Web AI dừng sau một lượt và thông báo chưa xác minh được. Dừng chủ động bằng Q, Esc hoặc `--max-frames` chỉ kiểm tra phần đã đọc.

#### Biển được dời sang chỗ khác

Khi một biển đã có cảnh báo di chuyển rồi dừng ở vị trí khác trong cùng vùng vỉa hè, hệ thống xét lại từ đầu dù mã bám vết (Track ID) vẫn giữ nguyên. Với cấu hình mặc định, cần tích đủ 3 giây quan sát hợp lệ tại chỗ mới. Hộp dự đoán khi bị che khuất không được cộng thời gian. Nếu biển trở về vị trí đã có hồ sơ chờ duyệt còn đủ bằng chứng, SQLite chặn ghi trùng trong chế độ thông thường.

Khi cùng camera đổi độ phân giải nhưng giữ nguyên trường nhìn, hệ thống quy đổi tọa độ hộp cũ sang kích thước toàn khung hiện tại để so trùng. Tọa độ trên ảnh gốc và các mã băm vẫn giữ nguyên. Hồ sơ cũ thiếu kích thước tiếp tục được so theo pixel, nên có thể cần người duyệt đối chiếu khi nguồn đổi độ phân giải.

Trên Web, **cảnh báo** tính theo sự kiện trong phiên phát AI, bao gồm các lượt phát lại. Mỗi lần thử lưu lại sau lỗi thuộc cùng sự kiện chỉ tính một lần. **Lưu mới** đếm hồ sơ đã ghi thành công.

#### Khởi động trình phát AI

Sau khi chọn video và bấm **Phát**, chờ **Đang khởi tạo AI…** chuyển sang **Đang phát**. Nếu gặp lỗi, xem thông báo bên dưới khung hình. Với HTTP `422`, kiểm tra vùng vỉa hè trong **Thiết lập ROI**. Với `503`, thử mở Video Gốc rồi kiểm tra tệp, mô hình và cấu hình AI. Một phiên mới trong cùng tab sẽ thay phiên cũ. Các thẻ nghiên cứu có thể chọn cách cắt ROI riêng cho cùng video.

#### Đọc kết quả tốc độ

| Chỉ số | Cách đọc |
|---|---|
| FPS nguồn | Nhịp danh định của tệp hoặc camera. Dấu `~` hoặc chữ “ước lượng” báo giá trị thay thế. |
| FPS xử lý | Số khung đọc thành công, kể cả khung bỏ qua AI, chia cho thời gian thực của vòng xử lý. |
| AI (Hz) | Số lần `tracker.track` hoàn thành chia cho cùng thời gian. |
| FPS (EMA) | Tốc độ làm mượt gần nhất trên hình. Dùng để theo dõi biến động trong lúc chạy. |

Dùng `--sync-fps` để trình diễn có chờ theo nhịp phát. Dùng `--no-sync` để đo thông lượng xử lý tệp khi bỏ thời gian chờ chủ động. Hai chế độ giữ nguyên cách tính thời gian quan sát biển theo mốc video.

### Cấu hình thử trên CPU và thiết bị biên

Với clip 24 FPS, cấu hình mặc định `frame_skip=2` xử lý 8 mẫu/giây video. Để thử nhịp 6 mẫu/giây, thêm `--skip-frames 3` vào lệnh monitor. Ví dụ sau dùng clip mô phỏng và tách nơi lưu dữ liệu thử.

```bash
python main.py --mode monitor --source data/videos/videotesst2.mp4 --config configs/roi_videotesst2.json --onnx --imgsz 640 --skip-frames 3 --sync-fps --headless --db artifacts/demo09.db --evidence-dir artifacts/demo09_evidence
```

#### Thử phát hiện biển nhỏ bằng cách cắt theo ROI

Trong **Tùy chỉnh trình phát thử nghiệm** tại `/?tab=research`, chọn một video rồi dùng công tắc **Cắt ROI** trong phần này. Tắt để xem kết quả trên toàn khung. Bật để ưu tiên biển nhỏ. Khi đổi chế độ trong lúc phát, video chạy lại từ đầu và AI bắt đầu bám vết lại. Chọn **Chỉ xem** khi so sánh để tránh ghi thêm hồ sơ.

Khi có dòng **Đang cắt ROI**, AI thực sự đang dùng phần ảnh cắt. Nếu hiện **Đang dùng toàn khung · Kiểm tra ROI**, hãy kiểm tra đa giác và độ phân giải trong cấu hình của video. Công tắc bị khóa khi xem **Video Gốc (MP4)**. Lựa chọn chỉ có hiệu lực trong tab đang mở. Tải lại trang sẽ lấy lại mặc định của máy chủ.

Mặc định `enhancements.roi_crop.enabled` trong `configs/settings.yaml` là `false`. Cả `monitor`, `dashboard` và `benchmark` đều nhận `--roi-crop` để bật hoặc `--no-roi-crop` để tắt cho lần chạy hiện tại. Ví dụ, `python main.py --mode dashboard --roi-crop` khởi động với công tắc bật sẵn.

Khi cần xử lý thiếu sáng, hệ thống áp dụng CLAHE trên toàn khung trước khi cắt. YOLO dùng một hình chữ nhật bao mọi ROI, đệm mỗi phía theo `padding_ratio` (mặc định 8% chiều rộng hoặc chiều cao ảnh gốc). Hộp được đưa về tọa độ gốc trước ByteTrack. Vùng xét vi phạm và cách lưu ảnh giữ nguyên.

Tracker dùng toàn khung nếu vùng cắt không hợp lệ, vượt biên hoặc phủ toàn ảnh. `monitor` kiểm tra nguồn, đa giác và kích thước tham chiếu trước khi tạo tracker. Cờ `--edge-roi` yêu cầu cắt thành công. Biển ngoài phần ảnh cắt có thể mất dấu.

#### Xác minh biển tĩnh có độ tin cậy thấp

Trong **Tùy chỉnh trình phát thử nghiệm** tại `/?tab=research`, chọn **Chỉ xem** rồi bật **Xác minh ROI**. Luồng chính vẫn chạy trên toàn khung. Bộ đếm cạnh công tắc cho biết số lần AI đã kiểm tra thêm vùng vỉa hè. Công tắc **Cắt ROI** và **Xác minh ROI** loại trừ nhau. Đổi lựa chọn sẽ phát lại từ đầu.

Thử với `video test.mp4`, chọn bỏ qua 11 khung ở nguồn 24 FPS và giữ nguyên ngưỡng theo cấu hình. Với ROI đối chứng mặc định, kết quả mong đợi sau một lượt là 4 cảnh báo khi tắt và 5 khi bật. Nếu đã vẽ ROI khác, số liệu có thể thay đổi.

- Bật cho một phiên bằng `python main.py --mode dashboard --no-roi-crop --roi-recheck`. Dùng `--no-roi-recheck` để tắt. Monitor và benchmark cũng nhận các cờ này.
- Cấu hình chung `enhancements.roi_recheck.enabled` mặc định là `false`. Cần ROI có độ phân giải tham chiếu và bộ lọc chuyển động đang bật. Nếu vùng cắt không hợp lệ hoặc bằng toàn khung, bỏ qua bước phụ.
- Chỉ nạp bộ dự đoán phụ khi cần. Nếu suy luận phụ gặp lỗi, hệ thống tắt bước này cho phiên hiện tại và tiếp tục nhận diện toàn khung. Đợt đo Pi 4 dùng xác minh phụ ở cả hai nhánh, chưa tách riêng chi phí của lượt này.

[Xem cách xác minh và số liệu kiểm thử](docs/reports/muc_26_6_39/README.md)

#### Raspberry Pi 4

**Đo cuối YOLO11n v15 trên Pi 4** · [Tạo PI4_DOI_CHUNG_FINAL.zip và chạy 8 lượt](docs/doi_chung_pi4_v15/README.md) · [Prompt cho AI của Tuấn](docs/doi_chung_pi4_v15/PROMPT_AI_TUAN.txt) · [Kết quả đợt ABC trước đó](docs/reports/pi4_abc_20261226/README.md). Giao thức `pi4_scales_v2` so sánh 640 cố định với 640 tự tăng lên 960, giữ xác minh ROI ở cả hai chế độ và tính cả bước chọn ảnh tham chiếu của Monitor.

[Bộ triển khai Pi 4](deploy/pi4/README_PI4.md) lấy kích thước cơ sở và mức bỏ khung từ `detector.imgsz` và `performance.pi4_frame_skip` trong YAML. Mặc định là 640 px, skip 11, tương ứng 2 lượt AI/giây ở nguồn 24 FPS. Tracker có thể tăng lên 960 px. Cấu hình 960 px cố định được đo riêng. Dùng `--fixed-640` trên trình chạy Pi để chọn nhánh A với xác minh ROI. Đợt v2 ngày 29/12/2026 trên tệp mô phỏng lặp ghi nhận trung vị P95 xử lý từng lượt là 303,670 ms với A (4/4 lượt đạt), 593,359 ms với B (0/4 lượt đạt).

Sau khi cài bằng `bash deploy/pi4/setup_pi4.sh` trên Pi, chạy từ thư mục gốc bằng Python của môi trường Linux vừa tạo.

```bash
.venv/bin/python deploy/pi4/run_pi4.py check
.venv/bin/python deploy/pi4/run_pi4.py demo --fixed-640
.venv/bin/python deploy/pi4/benchmark_pi4.py --max-frames 240
.venv/bin/python deploy/pi4/benchmark_pi4.py --duration-seconds 300 --profile pi4
```

Chế độ thời lượng tự lặp clip tại cuối tệp. Để tạo video MP4 5 phút riêng, dùng `.venv/bin/python deploy/pi4/prepare_loop.py --minutes 5` khi đã có FFmpeg. Tệp được lưu ngoài danh mục đánh giá trong `artifacts/pi4/`.

## 3. Kết quả v15

Trên 14 video mô phỏng có 87 nhãn, cấu hình toàn khung và xác minh ROI cho **63 TP, 4 FP, 13 FN, 11 TN**. Precision 94,03%, Recall 82,89%, F1 88,11%. GT14 là đánh giá hồi cứu có hỗ trợ gán nhãn. H12–H14 từng dùng khi phát triển. H01–H11 cho Recall 76,47%. Bảy video chức năng và bộ sáu clip dùng trong phát triển được tách riêng.

[Báo cáo tích hợp và cách tái lập](docs/reports/muc_26_6_36/README.md) · [Ô huấn luyện YOLO11n trên Colab](scripts/train_colab.py)

## 4. Tái lập và kiểm thử

Chạy toàn bộ phạm vi trong [pytest.ini](pytest.ini) sau khi cài phụ thuộc kiểm thử.

```powershell
python -m pytest -q
```

### Chấm video trên Dashboard và dòng lệnh

Trên PC mở `/?tab=research` rồi chọn **Xem GT14 đã chốt** để chấm vết lưu. Để suy luận lại, đăng nhập quản trị hoặc giám sát, nhấn **Chạy đánh giá**. Cần đủ 14 tệp gốc theo `GT_V15_14.json`, bao gồm 11 MP4 trong `ground truth/` có thể thiếu khi chỉ tải Git. Không trộn ROI tự vẽ hoặc tệp tải lên vào phép chấm. Bộ 6 video có lệnh kiểm tra riêng `python scripts/check_frozen_gt.py`.

Dùng `--help` hoặc `-h` để đọc hướng dẫn trước khi tải thư viện AI. Nếu bỏ qua `--out-dir`, mỗi lần chạy tự tạo một thư mục riêng trong `artifacts/runs/evaluation/`. Xem đường dẫn in trên màn hình. Nếu muốn đặt tên, chọn một thư mục **chưa tồn tại**, kể cả khi lần trước bị ngắt.

```powershell
python src/evaluation/evaluate_videos.py --help
python src/evaluation/stress_test_synthetic.py --help

# Chấm bộ 6 video phát triển và thử tải riêng
python src/evaluation/evaluate_videos.py --out-dir "artifacts/runs/evaluation/cham-01"
python src/evaluation/stress_test_synthetic.py --out-dir "artifacts/runs/evaluation/tai-01"
```

- **Chỉ sử dụng kết quả có tệp `COMPLETE`**. Cả hai lệnh xuất JSON và Markdown. Lệnh chấm có thêm `per_video.csv`, `per_object.csv`, `evaluation_run.log` và thư mục `video_eval_crops/`. Nếu gặp lỗi, giữ thư mục dở dang để xem nguyên nhân và chạy lại với tên mới.
- Kiểm tra `$LASTEXITCODE` ngay sau từng lệnh. Trợ giúp hoặc chạy thành công trả `0`. Lỗi ghi hoặc xử lý trả `1`, sai tham số hoặc trùng thư mục trả `2`, Ctrl+C trong khi đánh giá trả `130`.
- Dashboard ghi rõ nguồn và thời điểm chấm. Khi chưa có lượt đo mới, giao diện ưu tiên vết GT14. Gói thu gọn thiếu vết có thể hiện bộ 6 video với tên riêng. Nút xem GT14 luôn yêu cầu vết đúng SHA-256.

### Chấm cảnh báo theo từng biển

Giao thức `object_alert_v4` tính IoU giữa hộp Ground Truth và từng hộp thực sự quan sát được trong khoảng thời gian của nhãn, kể cả hai đầu. Bỏ qua hộp dự đoán khi mất dấu. Lấy trung vị của các IoU, kể cả các giá trị 0. Chỉ ghép cặp có **IoU trung vị ≥ 0,50** trước khi làm tròn. Trong mỗi clip, ưu tiên số cặp hợp lệ lớn nhất rồi tối đa tổng IoU trung vị. Mỗi biển và mỗi đường bám chỉ được ghép một lần.

Sau khi ghép, một đường bám từng đạt `CONFIRMED` tạo TP nếu khớp biển vi phạm, tạo FP nếu khớp biển hợp lệ hoặc không ghép được. Nhãn vi phạm thiếu cảnh báo là FN. Nhãn hợp lệ thiếu cảnh báo là TN, kể cả khi không ghép được đường bám. Cảnh trống được xác nhận riêng không cộng TN. Thời gian chỉ giới hạn các hộp được xét. Điểm ghép bằng IoU trung vị, không dùng độ tin cậy YOLO, khoảng cách tâm, trạng thái cảnh báo hoặc ID kỳ vọng để xếp hạng.

Đây là phép đánh giá ngoại tuyến. Ngưỡng giao vỉa hè và điều kiện tạo cảnh báo giữ nguyên. Báo cáo `object_alert_v3` lưu trước đây dùng phương pháp khác, cần chấm lại trước khi so sánh.

### Benchmark

**Benchmark** dùng mặc định tối đa 100 khung khi bỏ qua `--max-frames` trong `main.py` hoặc `--frames` trong `benchmark.py`. Nếu nhập giới hạn, hãy dùng số nguyên dương. Giá trị 0 hoặc âm trả mã 2. Nếu không có khung để đo sau khi khởi động, chương trình trả mã 1 và giữ nguyên báo cáo cũ. Khi chạy thành công từ dòng lệnh, chương trình ghi vào đúng đường dẫn `--report` nên hãy chọn tên mới nếu muốn giữ kết quả trước.

```powershell
python src/evaluation/benchmark.py --source "data/videos/video test.mp4" --config configs/roi_video_test.json --frames 100 --model models/best.pt --report artifacts/evaluation/final_pt.md
python main.py --mode benchmark --onnx --source "data/videos/video test.mp4" --config configs/roi_video_test.json --max-frames 100 --report artifacts/evaluation/final_onnx.md
```
