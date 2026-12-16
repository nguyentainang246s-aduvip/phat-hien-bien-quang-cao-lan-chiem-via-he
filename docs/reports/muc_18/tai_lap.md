# Tái lập kết quả mục 18 từ workspace đầy đủ

**Bản chốt cục bộ** `artifacts/releases/DATN20224083_v2.0_M18.zip` · 141.514.573 byte. Tệp ZIP nằm ngoài Git theo quy tắc `*.zip`. Có thể dùng [hướng dẫn demo](HUONG_DAN.md) sau khi giải nén. Cần workspace đầy đủ cho các phép đo bên dưới.

[SỐ LIỆU THỰC NGHIỆM: [mã băm gói](release.json), [danh sách tệp](manifest.json), [kết quả sau giải nén](unpacked.json)] Đã kiểm CRC và SHA-256 của 106 tệp trong danh mục, giải nén vào thư mục mới, chạy kiểm tra sáu clip, mở HTML ở 1366 và 375 px rồi chạy lại cảnh 01. Có 4 hồ sơ chờ duyệt, 12 JPEG, 4 ảnh lớp phủ khớp SHA-256. Ảnh gốc và ảnh cắt khớp lượt chạy trước. Ảnh lớp phủ có mốc thời gian riêng. Gói không chứa CSDL, thư viện Python, bộ train hay tệp lặp dài.

[SỐ LIỆU THỰC NGHIỆM: [kiểm tra Dashboard từ gói ZIP](dashboard_cli.json), [hồi quy sau cập nhật tài liệu](pytest_after_docs.txt)] Chạy Dashboard từ thư mục giải nén với CSDL của phiên demo. Trang chính và API thống kê trả HTTP 200. Hiển thị đủ 4 hồ sơ chờ duyệt. Lượt hồi quy cuối đạt 357 ca.

SHA-256 của ZIP đã kiểm tra

```text
78bcf414c7cfb3e198a42c7ada51f1d5793949b3bec5fd686a8369b52fe8c207
```

## Máy đo và tệp tham chiếu

- Windows 11, i5-10300H, Python 3.12.16 x64 từ runtime cục bộ, nạp các thư viện đã cài trong `.venv/Lib/site-packages`. Các phiên bản ghim trong `requirements.txt` khớp môi trường đo. Không dùng trình thông dịch trong `.venv` cho lần chạy này.
- Chạy từ thư mục có `main.py`. Dùng Python không bật `-O` để giữ các phép kiểm tra. Cần pytest, Node.js có Playwright và Microsoft Edge cho kiểm thử. HTML đọc trực tiếp bằng trình duyệt, không cần Node.js để xem.
- [Tệp lặp mục 15](../muc_15/input.json) tạo bằng FFmpeg 7.1, kiểm tra 14.400 khung khớp nguồn sau giải mã. Mục 18 dùng lại đúng tệp đã đo ở mục 16. Nếu ghép lại bằng phiên bản FFmpeg khác và mã băm tệp thay đổi, bộ đo sẽ dừng để tránh coi đó là cùng đầu vào.
- [Kết quả chấm có nhãn](evaluation/system_eval_results.json) và [thử tải](evaluation/synthetic_stress_test_results.json) là đầu ra gốc từ thư mục tách riêng. Các đường dẫn ảnh bên trong JSON, [bảng ảnh](images.csv) và nhật ký đo là đường dẫn của phiên thử. Ảnh và DB thử không được đính kèm trong kho mã.
- [Mốc 13.9](../muc_13_9/validation.json) cung cấp mAP ảnh. [Mốc 17](../muc_17/clips/monitor.json) cung cấp chuỗi tham chiếu. [Mục 18](preset/monitor.json) chạy lại cả 7 clip rồi [chấm từng vị trí](signs.csv) và [đối chiếu hồ sơ](alerts.csv).

## Các lệnh PowerShell

Chọn môi trường Python của dự án. Mỗi lần chạy dùng thư mục mới. Script `snapshot.py stage` sao chép ứng dụng và đầu vào đã kiểm tra, sau đó các lệnh chấm ghi vào bản sao này. Dừng nếu có lệnh báo lỗi.

```powershell
$out = Join-Path $PWD ("artifacts/runs/m18-" + [guid]::NewGuid().ToString("N"))
$loop = Join-Path $out 'input'
$env:OMP_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '1'
$env:YOLO_OFFLINE = 'true'
$env:YOLO_AUTOINSTALL = 'false'
python docs/reports/muc_18/snapshot.py stage --out $out
python docs/reports/muc_15/prepare.py --out $loop
python docs/reports/muc_18/release_soak.py --out $out --input $loop
python docs/reports/muc_18/review.py --out $out
```

Nếu có sẵn tệp 10 phút và `input.json` của mục 15, đặt `$loop` đến thư mục đó và bỏ bước `prepare.py`. Lệnh duyệt dùng bản sao tạm, thông tin đăng nhập ngẫu nhiên và máy chủ loopback. Chạy các phép đo sau khi lượt thử bền đã kết thúc.

```powershell
Push-Location (Join-Path $out 'package')
try {
    python scripts/check_video_catalog.py
    python src/evaluation/evaluate_videos.py
    python src/evaluation/stress_test_synthetic.py
    python main.py --mode monitor --edge-roi --source data/videos/gemini_generated_video_144e1ad8.mp4 --config configs/roi_gemini_generated_video_144e1ad8.json --db artifacts/demo18/case.db --evidence-dir artifacts/demo18/ev --headless
} finally {
    Pop-Location
}
$ref = New-Item -ItemType Directory -Path (Join-Path $out 'clips')
Copy-Item -LiteralPath docs/reports/muc_17/clips/monitor.json -Destination $ref.FullName
python docs/reports/muc_16/edge_eval.py --out $out --preset
python docs/reports/muc_18/collect.py --out $out
```

Tệp tham chiếu trong `$out/clips` chỉ dùng đối chiếu. Chuỗi mới nằm trong `$out/preset`. Lệnh tổng hợp kiểm tra ảnh, từng lần gửi hồ sơ, mã băm và in bảng `$out/so_lieu.csv`. Giữ riêng các lượt chạy vì thời gian, đường dẫn bằng chứng và CPU có thể khác.

## Kiểm tra biên bản và tạo gói

```powershell
python -m pytest -q -p no:cacheprovider tests/ docs/reports/muc_14/test_stage14.py docs/reports/muc_15/test_soak.py docs/reports/muc_16/test_edge_eval.py docs/reports/muc_17/test_stage17.py docs/reports/muc_18/test_release.py
python docs/reports/muc_18/build_report.py
node docs/reports/muc_18/test_report.cjs docs/reports/muc_18 $out
python docs/reports/muc_18/snapshot.py seal --out $out
```

Các lệnh cuối kiểm tra và đóng gói **biên bản đã lưu** ở mục 18 cùng ứng dụng đã đối chiếu ở bước `stage`. Kết quả mới trong `$out` không tự thay số liệu đã chốt. ZIP mới có thể khác mã băm vì thông tin thời gian của tệp. So sánh từng mục trong `manifest.json` khi cần đối chiếu nội dung.
