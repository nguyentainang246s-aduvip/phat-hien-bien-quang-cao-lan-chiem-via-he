# Trình diễn DATN20224083 v2.0 · Mục 18

**Mục tiêu** Từ một video AI ban ngày, tạo bốn hồ sơ chờ duyệt, so ảnh và thực hiện một quyết định có người chịu trách nhiệm. Dùng máy cục bộ, không mở cổng ra mạng. Ảnh giữ nguyên mặt và biển số. Dừng thử nếu lỡ chọn dữ liệu thật.

## 1. Chuẩn bị trước buổi bảo vệ

Giải nén vào đường dẫn ngắn trên Windows. Mở PowerShell ở thư mục chứa `main.py`. Dùng Python 3.12 x64 có sẵn các thư viện dự án hoặc chuẩn bị môi trường riêng trước buổi bảo vệ. Gói không kèm Python hay bộ cài thư viện.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$py = '.\.venv\Scripts\python.exe'
& $py scripts/check_video_catalog.py
```

Lệnh kiểm tra đọc sáu video trong danh mục cũ. Khi dùng bản ZIP, có thể kiểm tra thêm toàn bộ 13 video, mã nguồn và mô hình bằng lệnh sau.

```powershell
$m = Get-Content manifest.json -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($f in $m.sha256.PSObject.Properties) {
    if ((Get-FileHash -LiteralPath $f.Name -Algorithm SHA256 -ErrorAction Stop).Hash -ne $f.Value) { throw $f.Name }
}
```

## 2. Ghi hồ sơ vào một phiên mới

Chạy hai lệnh dưới đây trong **cùng cửa sổ**. Mỗi lần đổi video hoặc tập lại, tạo lại biến `$run`. Mỗi phiên có một CSDL riêng để hồ sơ cũ không ảnh hưởng kết quả.

```powershell
$run = "artifacts/demo-" + [guid]::NewGuid().ToString("N")
& $py main.py --mode monitor --edge-roi --source data/videos/gemini_generated_video_144e1ad8.mp4 --config configs/roi_gemini_generated_video_144e1ad8.json --db "$run/case.db" --evidence-dir "$run/ev" --headless
```

Chờ video chạy hết. Bỏ `--headless` nếu muốn trình chiếu lớp phủ trực tiếp. Mốc đối chiếu là 4 hồ sơ chờ duyệt và 12 ảnh. Nếu thiếu, kiểm tra tên tệp ROI và thư mục phiên trước khi diễn giải kết quả.

## 3. Duyệt một hồ sơ

```powershell
& $py main.py --mode dashboard --port 8501 --db "$run/case.db" --evidence-dir "$run/ev"
```

1. Mở [Dashboard cục bộ](http://127.0.0.1:8501). Dùng tài khoản cán bộ của bản demo, xem nhóm `default_users` trong `src/database/db.py` khi khởi tạo CSDL trống. Không chiếu mật khẩu.
2. Chọn **Hồ sơ → Chờ duyệt**, tìm `#1`, mở **So ảnh gốc** và **Kiểm tra SHA-256**. Mã băm trong CSDL áp dụng cho ảnh có lớp phủ.
3. Xác nhận hồ sơ 1 rồi chuyển sang đã xử lý. Bác bỏ hồ sơ 2 với lý do. Đăng nhập vai trò đội trưởng, mở lại hồ sơ 2 và kiểm tra lịch sử. Kết quả dự kiến còn 3 chờ duyệt và 1 đã xử lý.
4. Dừng Dashboard bằng Ctrl+C. Mọi thao tác là diễn tập trên dữ liệu AI. Quyết định trên giao diện thuộc về người duyệt.

**Câu kết khi trình bày** Ở cảnh này, hệ thống đề xuất bốn vị trí để cán bộ xem xét. Phép thử 10 phút dùng lại cảnh này 60 lần. Độ chính xác trên ba clip có nhãn và số vị trí ghi nhận trên bảy clip mô phỏng được báo cáo riêng trong [bảng kết quả](bao_cao.md).
