# Mục 11 — Triển khai Pi 4 và đo thử trên máy phát triển

**Ngày 13/12/2026 · DATN20224083 · mã nền 6f5cbfe**

**Kết luận.** Hồ sơ cấu hình Pi 4 giữ được nhịp nguồn khi phát tệp trên CPU Windows trong 5 phút. Chưa đo được tốc độ, nhiệt độ, sụt áp hay khả năng chạy dài hạn trên Raspberry Pi 4.

[SỐ LIỆU THỰC NGHIỆM: ben_300s/pi4_hardware_benchmark.json] [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]

## 1. Đọc kết quả 5 phút

[Báo cáo 300 giây](ben_300s/BAO_CAO_DO_PHAN_CUNG_PI4.md) · [JSON có 61 mẫu tài nguyên](ben_300s/pi4_hardware_benchmark.json) · [Biên bản kiểm tra](kiem_chung.json)

[SỐ LIỆU THỰC NGHIỆM: ben_300s/pi4_hardware_benchmark.json, kiem_chung.json] Máy đo chạy Windows 11 AMD64, Python 3.12.10, ONNX Runtime 1.30.0, chỉ sử dụng CPUExecutionProvider. Tệp 5 phút ghép từ 30 lượt cùng clip AI `videotesst2.mp4`, dùng ROI của clip gốc. Không thêm mẫu vào tập đánh giá độ chính xác.

| Đại lượng | Kết quả | Diễn giải |
|---|---:|---|
| Thời gian đo | 300,0003 s | Bắt đầu sau bước dựng mô hình, gồm lần gọi AI đầu |
| Khung hình giải mã | 7.200 | 24 FPS có điều tiết nhịp |
| Lượt AI | 600 | Thực đạt 2 Hz với skip 11. 582 lượt ở 640 px, 18 lượt ở 960 px |
| Lượt AI đầu | 324,168 ms | Tách riêng khi tính phân vị |
| p50 / p95 | 31,321 / 40,782 ms | 599 lượt, gồm bám vết, hậu xử lý, vẽ ROI và ghi hồ sơ nếu có |
| CPU trung bình / đỉnh | 45,1% / 65,1% | Toàn máy, gồm hoạt động khác trong lúc chạy |
| RSS đầu / đỉnh / cuối | 259,91 / 435,57 / 435,57 MiB | Bộ nhớ tiến trình. Các mẫu từ giây 60 dao động 432,67–435,57 MiB |
| Hồ sơ mới / lỗi lưu | 5 / 0 | SQLite ở WAL, đọc lại 15 ảnh, kiểm tra 5 mã băm ảnh có lớp phủ |
| Nhiệt độ và cờ throttling | Không có số đo | `null` trên máy phát triển |

[SỐ LIỆU THỰC NGHIỆM: nhat_ky.txt, ben_300s/pi4_hardware_benchmark.json] Cùng nguồn có 5 track dẫn tới 5 hồ sơ trong lượt demo một vòng và 5 hồ sơ trong lượt 30 vòng. Không phát sinh thêm hồ sơ qua các vòng ở bài này. Bộ đếm bỏ qua do trùng ở tầng ghi là 0. Không thể quy kết kết quả riêng cho cơ chế chống trùng của SQLite, cũng không thể suy ra mọi cảnh sẽ chỉ có một hồ sơ.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] 5 phút chưa đủ để khẳng định không có rò rỉ bộ nhớ 24/7. Thí nghiệm đọc tệp, giữ một cảnh liên tục qua điểm ghép và ghi vào thư mục tạm. Chưa mô phỏng mất RTSP, độ trễ lấy khung trực tiếp, độ bền thẻ nhớ hay nhiều camera.

## 2. Đọc hết tốc độ xử lý trên 240 khung

[SỐ LIỆU THỰC NGHIỆM: ngan_240/pi4_hardware_benchmark.json] Mỗi cấu hình chạy một lượt trên cùng CPU. Số FPS dưới đây tính cả khung bỏ qua AI nên cần đọc cùng cột Hz. Không dùng các lượt ngắn này làm kết quả trên Pi.

| Cấu hình theo YAML | Lượt AI | Thông lượng khung/s | Lượt AI/s | p95 (ms) | Hồ sơ đã kiểm tra |
|---|---:|---:|---:|---:|---:|
| 640 px, skip 2 | 80 | 68,02 | 22,67 | 45,092 | 5 |
| 640 px, skip 11 | 20 | 154,40 | 12,87 | 56,705 | 5 |
| 960 px, skip 11 | 20 | 115,62 | 9,63 | 81,034 | 5 |

[Báo cáo 240 khung](ngan_240/BAO_CAO_DO_PHAN_CUNG_PI4.md) · [Dữ liệu đo](ngan_240/pi4_hardware_benchmark.json)

## 3. Những gì đã kiểm chứng

| Hạng mục | Kết quả | Vị trí |
|---|---|---|
| Nhận diện máy | Chỉ gắn nhãn đo Pi 4 khi đúng Model B, Linux ARM64 và Python 64 bit. Các mẫu nhiệt và cờ bị thiếu giữ giá trị trống. | [ĐÃ XÁC MINH TRONG CODE: deploy/pi4/pi_runtime.py:27, deploy/pi4/pi_runtime.py:95] |
| ONNX và lưu bằng chứng | Đọc clip, suy luận thật, kiểm tra ROI, Dashboard và một sự kiện lưu giả định độc lập với kết quả AI. Kiểm tra SQLite, giải mã ba ảnh và so mã băm ảnh có lớp phủ. | [ĐÃ XÁC MINH TRONG CODE: deploy/pi4/run_pi4.py:27, deploy/pi4/pi_runtime.py:54] |
| Đo theo khung và theo giờ thực | Đếm cả lần AI đầu khi tính Hz, tách lượt đầu khi tính p95. Thử thêm 12 giây trên clip 10 giây, đọc 288 khung, lặp một lần. | [ĐÃ XÁC MINH TRONG CODE: deploy/pi4/benchmark_pi4.py:49, deploy/pi4/benchmark_pi4.py:73] [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json] |
| Video mô phỏng | FFmpeg sao chép luồng video. Mã kiểm đếm khung sau khi giải mã và từ chối ghi đè tệp có sẵn. | [ĐÃ XÁC MINH TRONG CODE: deploy/pi4/prepare_loop.py:29] |
| Dịch vụ | Tách demo một lượt khỏi dịch vụ nguồn trực tiếp. Lấy cấu hình ONNX CPU và skip từ YAML. Bỏ PIN tĩnh. Tách URL khỏi nội dung unit, kiểm tra riêng từng dịch vụ. | [ĐÃ XÁC MINH TRONG CODE: deploy/pi4/run_pi4.py:89, deploy/pi4/install_services.sh:41, deploy/pi4/surveillance-monitor.service:11] |

[SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, nhat_ky.txt] **246 kiểm thử đạt, gồm 22 ca Pi 4**. Lượt cuối dùng đủ ảnh kiểm thử và coi việc test trả về giá trị khác None là lỗi. Trước đó bản sao thiếu ảnh tracker và bước tạo unit dùng dấu phân cách đường dẫn Windows. Đã bổ sung ảnh vào môi trường tạm và sửa mẫu tạo đường dẫn rồi chạy lại. Không thay đổi mã tracker để đạt kiểm thử.

[SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, arm64-resolved.txt] Tra thông tin 12 phụ thuộc trực tiếp trên PyPI và giải quyết 49 gói bằng uv cho CPython 3.11 Linux aarch64 ở chế độ chỉ chọn wheel. Dùng [Ultralytics headless](https://docs.ultralytics.com/quickstart/) để tránh hai biến thể OpenCV cùng cung cấp cv2. Dùng riêng ONNX Runtime 1.23.2 trên Windows thử hai tensor đầu vào 640 và 960 px với `best.onnx`. Cả hai cho đầu ra hữu hạn kích thước 1 × 300 × 6. Đây là thử tương thích mô hình, không dùng để tính FPS ở hai bảng trên.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Đã chạy `bash -n` và thử sinh cả hai unit với dữ liệu giả. Chưa chạy apt, pip trên ARM64, `systemd-analyze verify`, khởi động dịch vụ thật hay kiểm tra sau mất điện. Chưa xác nhận giới hạn bộ nhớ của unit trên thiết bị. Danh sách [49 gói](arm64-resolved.txt) là kết quả giải quyết phụ thuộc tại thời điểm kiểm tra, không thay thế phép cài thật.

## 4. Tái lập

Xem [hướng dẫn triển khai, lệnh đo và điều kiện sử dụng dịch vụ](../../../deploy/pi4/README_PI4.md). Video dài nằm tại `artifacts/pi4/08_mo_phong_5min.mp4`, ngoài Git và ngoài danh mục đánh giá. Có thể tạo lại từ clip sẵn có. Trên máy khác, chỉ cần chạy với clip 10 giây nếu muốn chương trình tự quay về đầu khi hết tệp.

```bash
python deploy/pi4/run_pi4.py check
python deploy/pi4/benchmark_pi4.py --max-frames 240
python deploy/pi4/prepare_loop.py --minutes 5
python deploy/pi4/benchmark_pi4.py --video artifacts/pi4/08_mo_phong_5min.mp4 --duration-seconds 300 --profile pi4
python -m pytest tests/test_pi4_deployment.py -v
```

[ĐÃ XÁC MINH TRONG CODE: deploy/pi4/benchmark_pi4.py:217] Nếu không chỉ định `--out-dir`, mỗi lượt có thư mục báo cáo riêng trong `artifacts/pi4/<nhãn>/<thời điểm>`. Giữ JSON và Markdown cùng nhau để phân biệt máy đo, cấu hình và phiên bản mô hình.
