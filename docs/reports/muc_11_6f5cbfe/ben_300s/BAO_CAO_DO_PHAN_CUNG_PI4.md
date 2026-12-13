# Đo xử lý video trên CPU · DRY_RUN_NON_PI4_HOST

2026-12-13T21:05:07+07:00 · Intel64 Family 6 Model 165 Stepping 2, GenuineIntel · AMD64 · Python 3.12.10

Tệp `artifacts/pi4/08_mo_phong_5min.mp4` · `models/best.onnx` · ONNX Runtime 1.30.0

**Chạy thử trên máy phát triển. Chưa có số đo Raspberry Pi 4 từ lượt này.**

| Cấu hình | Khung / lần AI | Giây | FPS đọc | Hz thật / mục tiêu | p50 / p95 (ms) | Theo kịp tệp |
|---|---:|---:|---:|---:|---:|---|
| Pi 4 · 640 px · skip 11 | 7200 / 600 | 300.0003 | 24.0 | 2.0 / 2.0 | 31.321 / 40.782 | Có |

| Cấu hình | CPU máy TB / đỉnh (%) | RSS đầu / đỉnh / cuối (MiB) | Nhiệt đỉnh (°C) | Cờ đầu / cuối | Mới / trùng / lỗi | Ảnh đọc lại |
|---|---:|---:|---:|---|---:|---:|
| Pi 4 | 45.1 / 65.1 | 259.91 / 435.57 / 435.57 | N/A | N/A / N/A | 5 / 0 / 0 | 15 |

Đo từ khi bắt đầu đọc tệp. FPS và Hz gồm lần suy luận đầu, sau khi dựng mô hình. p50 và p95 bỏ lần đầu, gồm AI, bám vết, kiểm tra, vẽ ROI và ghi hồ sơ nếu có.

Nhịp tệp đạt khi FPS, Hz đạt mục tiêu và p95 trong ngân sách. Chế độ theo thời lượng cho phép sai lệch 1%. Cần ít nhất 10 mẫu sau khởi động và một giây video.

N/A là thiếu số đo. Xem mảng samples trong JSON để kiểm tra cờ giữa lượt. Bài đo dùng tệp cục bộ và SQLite tạm, không đánh giá độ trễ mạng hay độ chính xác nhận diện.
