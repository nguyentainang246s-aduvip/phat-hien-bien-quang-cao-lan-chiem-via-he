# Mục 21.1 – Kiểm tra Python và thư viện trên máy trình diễn

Ngày 18/12/2026 · Windows x64 · Mã nguồn `fc75a48` · [Số đo và lệnh kiểm thử](kiem_tra.json)

**Kết luận.** Giữ nguyên `.venv` đang dùng. Trên máy thật, Python 3.12.10 trong môi trường này chạy được CLI, ONNX trên CPU và ByteTrack. Phần cần chuẩn hóa ở mục 21.2 là danh sách phụ thuộc khi tái tạo môi trường. [SỐ LIỆU THỰC NGHIỆM: kiem_tra.json, launchers, pip_check, pip_simulation, pytest]

## 1. Trình thông dịch

[SỐ LIỆU THỰC NGHIỆM: kiem_tra.json, launchers] Sandbox từ chối truy cập Python gốc trong AppData, khiến trình khởi chạy của môi trường ảo trả mã 103. Kiểm tra lại cùng đường dẫn bên ngoài sandbox xác nhận tệp tồn tại. Kết luận trước đây về việc thiếu Python trên máy cần được đính chính. Các phép thử bên dưới chạy trực tiếp bằng Python của dự án.

| Lệnh trên máy thử | Kết quả |
|---|---|
| `python` ở phiên PowerShell chưa kích hoạt môi trường | Python 3.12.10 toàn cục, không tìm thấy Ultralytics và lap |
| `py` | Python 3.14.3 |
| `py -3.12` | Python 3.12.10 |
| `.\.venv\Scripts\python.exe` | Python 3.12.10 64 bit, pip 25.0.1, CLI trả mã 0 với `--help` |

[ĐÃ XÁC MINH TRONG CODE: main.py:21–29, scripts/check_env.py:12–58] CLI thử chuyển môi trường nếu không import được Ultralytics. Để chọn đúng bộ thư viện ngay từ đầu, gọi trực tiếp Python của dự án. Công cụ `check_env.py` hiện chỉ kiểm tra môi trường ảo, OpenCV và NumPy.

## 2. Chẩn đoán phụ thuộc

[SỐ LIỆU THỰC NGHIỆM: kiem_tra.json, direct, additional, pip_check, relevant_dependencies] Đã kiểm kê 81 gói trong môi trường ảo. Cả **13/13 gói** trong `requirements.txt` đều khớp phiên bản và import được từ môi trường này. `pip check` vẫn trả mã 1 với hai vấn đề thuộc Roboflow 1.4.2.

| Vấn đề | Kết quả kiểm tra | Ảnh hưởng |
|---|---|---|
| NumPy | Ghim 2.5.3, Roboflow yêu cầu từ 1.18.5 đến dưới 2.4 | Hai ràng buộc không có phiên bản chung. pip từ chối kế hoạch cài đặt. |
| OpenCV | Roboflow yêu cầu `opencv-python-headless>=4.10.0`. Máy có `opencv-python==5.0.0.93` với giao diện WIN32 | Cần tách công cụ tải dữ liệu để tránh trộn hai gói cùng cung cấp `cv2`. |
| ByteTrack | Máy có `lap==0.5.13`. Danh sách Windows chưa khai báo gói này, bản Ultralytics đang cài chỉ yêu cầu lap trong nhóm tùy chọn `solutions`. | [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Khi cài mới để demo ngoại tuyến có thể thiếu bộ ghép cặp của ByteTrack. |

[ĐÃ XÁC MINH TRONG CODE: requirements.txt:7–25, scripts/dataset/download_dataset.py:11, src/tracking/session_bytetrack.py:5–7, .venv/Lib/site-packages/ultralytics/trackers/utils/matching.py:7–15] Trong phạm vi `main.py`, `src/`, `scripts/` và `tests/`, chỉ công cụ tải dữ liệu import Roboflow trực tiếp. Tách riêng ô lệnh Google Colab khi rà soát Python Windows. [ĐÃ XÁC MINH TRONG CODE: scripts/train_colab.py:3–20]

## 3. Kiểm chứng hoạt động

- [SỐ LIỆU THỰC NGHIỆM: kiem_tra.json, opencv_decode, onnx_cpu, model_sha256_matches_m18] OpenCV giải mã khung 1280 × 720 ở nguồn 24 FPS và mã hóa JPEG thành công. ONNX Runtime chạy một khung đã đổi kích thước 640 × 640 bằng CPUExecutionProvider. Đầu ra 1 × 300 × 6 chỉ chứa giá trị hữu hạn. SHA-256 của cả hai tệp trọng số khớp mục 18. Lượt này kiểm tra thực thi ONNX, chỉ đối chiếu mã băm của tệp PT.
- [SỐ LIỆU THỰC NGHIỆM: kiem_tra.json, lap_test, torchvision_cpu_nms, pytest] Phép ghép cặp lap và NMS của Torchvision trên CPU đều đạt. **81 kiểm thử chọn lọc đạt trong 18,18 giây**, gồm CLI, ảnh, video ngắn, cấu hình, theo vết và JavaScript qua Node.js. Danh sách kiểm thử có trong trường `pytest.command`.
- [SỐ LIỆU THỰC NGHIỆM: kiem_tra.json, pip_simulation] pip mô phỏng ngoại tuyến với danh sách gốc trả `ResolutionImpossible`. Thử tạm loại Roboflow, thêm `lap==0.5.13` và `pytest==9.1.1` trong bộ nhớ cho mã 0. Không cài đặt hay gỡ gói nào. `pip check` trên môi trường hiện tại vẫn còn hai cảnh báo trên.

## 4. Cách kiểm tra lại và phạm vi đề xuất

Tại thư mục gốc dự án, thực hiện các lệnh chỉ kiểm tra dưới đây. Hai lệnh cuối dự kiến trả mã 1 tại mốc này.

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -B --version
& $python -B scripts/check_env.py
& $python -B main.py --help
& $python -B -m pip check
& $python -B -m pip install --dry-run --no-index --no-cache-dir -r requirements.txt
```

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Mô phỏng dùng các gói đã có. Chưa xác nhận khả năng cài mới từ đầu, tải dữ liệu qua Roboflow, chạy bốn chế độ đầy đủ hay vận hành trên Pi 4. Đề xuất mục 21.2 tách danh sách chạy demo, kiểm thử và tải dữ liệu. Dùng môi trường thử riêng cho cài mới, kiểm tra `pip check` và chạy lại các ca trên trước khi cân nhắc thay môi trường hiện tại.
