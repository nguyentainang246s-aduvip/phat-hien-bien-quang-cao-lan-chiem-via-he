# Mục 21.3 — Kiểm tra bốn chế độ trong môi trường mới

Ngày 18/12/2026 · DATN20224083 v2.0 · Windows 11 x64 · Python 3.12.10 trong `.venv-demo` · Intel Core i5-10300H · Edge 159.0.4402.55

**Có thể trình diễn qua Dashboard.** Nếu cần sửa vùng vỉa hè, đăng nhập quản trị và chọn **Vùng ROI**. Đã thử đường vào này. Khi khởi động riêng bằng `--mode roi`, chương trình yêu cầu mở tab quá sớm. Mục này chỉ kiểm tra và ghi nhận lỗi.

## Kết quả theo chế độ

[SỐ LIỆU THỰC NGHIỆM: result.json, benchmark.md] Xem [kết quả máy đọc được](result.json) và [báo cáo do Benchmark xuất](benchmark.md).

| Chế độ | Phép thử và kết quả |
| --- | --- |
| Monitor | Chạy hết `gemini_generated_video_144e1ad8.mp4` với `--edge-roi --sync-fps --headless`. Nguồn 24 FPS, 240 khung trong 10,598341 giây, trung bình 22,645 FPS. Có 20 lượt AI, tương ứng 1,887 Hz. Tạo 4 hồ sơ chờ duyệt, 0 sự kiện chưa lưu. Cả 12 JPEG thuộc ba lớp ảnh gốc, ảnh cắt và ảnh có chú thích khớp SHA-256 trong SQLite. |
| Dashboard | Đăng nhập thành công với ba vai trò. Khách xem [video AI](video_ai.png) có cắt ROI, dừng chủ động sau 221/240 khung, 19 lượt AI, 4 cảnh báo, 0 hồ sơ mới. MP4 gốc 1280 × 720 phát, tạm dừng và tiếp tục được. Đã đối chiếu qua HTTP đủ 12 ảnh, mở so sánh và kiểm tra SHA-256 trên [giao diện hồ sơ](dashboard.png). |
| ROI Studio | Sau khi máy chủ sẵn sàng, quản trị viên vẽ lại vùng 4 đỉnh thành [vùng thử 5 đỉnh](roi.png). Lưu HTTP 200. Tải lại trang và đọc lại bằng `FileROI` sau khi dừng máy chủ đều khớp các điểm đã lưu. Bản đối chứng giữ nguyên. Có lỗi thứ tự mở tab nêu dưới đây. |
| Benchmark | Chạy `video test.mp4`, ONNX CPU, kích thước 640, suy luận đủ 100/100 khung sau khởi động. Đo 3,520986 giây, 28,4 FPS, 28,40 Hz, trung bình 35,21 ms/khung. Thời gian nhận diện và bám vết chiếm 84,3%. Đã đối chiếu tốc độ với thời gian trong báo cáo và kiểm tra lại ảnh cùng hồ sơ sau phép đo. |

[SỐ LIỆU THỰC NGHIỆM: result.json, benchmark.md] Monitor đồng bộ với nguồn và ghi bằng chứng. Benchmark dùng clip khác, không khóa tốc độ, không bỏ khung và không ghi hồ sơ. Không dùng 28,4 FPS để dự báo tốc độ ghi hồ sơ trực tiếp. Số hồ sơ chỉ phản ánh đầu ra của phép thử chức năng. Chưa đối chiếu đúng sai từng biển trong lượt này.

### Quyền và tính nhất quán

[SỐ LIỆU THỰC NGHIỆM: result.json] Các trường `dashboard.checks`, `roi.checks`, `audit` và `final_status` lưu kết quả.

- Khách đổi trạng thái nhận HTTP 401. Quản trị viên duyệt hồ sơ, cán bộ xem nhật ký, mở lại hồ sơ hoặc lưu ROI đều nhận 403.
- Cán bộ xác nhận rồi xử lý hồ sơ số 1, bác bỏ hồ sơ số 2 với lý do thử. Giám sát viên mở lại hồ sơ số 2 thành công. Nhật ký ghi đủ 4 lần đổi trạng thái và 1 lần lưu ROI. Cuối lượt có 1 hồ sơ đã xử lý, 3 chờ duyệt. SQLite trả về `ok` khi kiểm tra toàn vẹn.
- Gửi trạng thái hồ sơ hoặc phiên bản ROI đã cũ đều nhận 409. Đa giác tự cắt nhận 400. Không ghi nhận ngoại lệ JavaScript chưa xử lý trong các thao tác đã chạy.

## Điểm cần sửa trước buổi trình diễn

1. **Ưu tiên mở ROI đúng lúc.** [ĐÃ XÁC MINH TRONG CODE: main.py:518-528, src/dashboard/web_app.py:5039, docs/reports/muc_21_3/check_web.py:15-32] Lệnh mở trình duyệt chạy trước khi tạo máy chủ HTTP. [SỐ LIỆU THỰC NGHIỆM: result.json] Tại đúng thời điểm gọi mở `?tab=roi`, phép thử kết nối ghi nhận `roi.auto_open.listening = false`. Bộ thử thay riêng lời gọi mở trình duyệt mặc định bằng phép đo cổng rồi chạy Edge sau khi API sẵn sàng. [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Nếu trình duyệt tải nhanh, tab đầu có thể báo từ chối kết nối. Chưa quan sát trực tiếp lỗi đó trên trình duyệt mặc định. Đề xuất chỉ mở tab sau khi máy chủ lắng nghe và kiểm thử trường hợp cổng bận.
2. **Gọn nhãn trên video AI.** [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4258-4273, src/utils/visualizer.py:8-13, src/utils/visualizer.py:32] [SỐ LIỆU THỰC NGHIỆM: video_ai.png] Nhãn hiện hai lần mã theo dõi như `ID:1 | ID #1`. Thanh tên video che một phần chỉ số FPS trên ảnh. Đề xuất chỉ ghép ID trong `draw_detection` và giữ một vị trí hiển thị FPS khi phát trên Web. Kiểm tra lại bằng ảnh có nhiều biển nhỏ sát nhau.

## Cách chạy lại

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_21_3/check_modes.py:29-42, docs/reports/muc_21_3/check_modes.py:98-122, docs/reports/muc_21_3/check_web.py:35-94] Bộ thử dùng thư mục tạm, sao chép mã và đầu vào, đối chiếu mã băm hai clip, ROI của Monitor và ONNX với [danh mục mục 18](../muc_18/manifest.json). Máy chủ chỉ nghe trên 127.0.0.1. Tài khoản, SQLite, ảnh bằng chứng và ROI thử nằm trong bản sao tạm. Chỉ các kết quả kiểm tra và ảnh giao diện được giữ lại.

Chạy PowerShell ở thư mục dự án với tên thư mục đầu ra chưa tồn tại. Phần Web cần Edge, Node.js và gói Node `playwright` truy cập được qua `require("playwright")`. Lượt này dùng Playwright từ môi trường công cụ Codex qua `NODE_PATH`, ngoài các gói Python của dự án. Nếu chỉ kiểm tra Monitor và Benchmark, thêm `--cli-only`.

```powershell
$env:OMP_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '1'
.\.venv-demo\Scripts\python.exe -B docs/reports/muc_21_3/check_modes.py --out artifacts/kiem_tra_21_3
```

Các tệp kiểm tra gồm [điều phối và CLI](check_modes.py), [máy chủ và SQLite](check_web.py) và [thao tác trên Edge](browser.cjs). Đọc thêm `roi.auto_open.listening` và `dashboard.mp4.error` trong JSON vì bộ thử ghi hai trường chẩn đoán này ngay cả khi các bước còn lại hoàn tất.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Phạm vi chỉ gồm hai video mô phỏng AI trên máy Windows, Monitor không mở cửa sổ và Edge chạy ẩn. Chưa kiểm tra cửa sổ OpenCV, camera RTSP, Raspberry Pi 4, chạy bền 24 giờ hoặc độ chính xác ngoài đường.
