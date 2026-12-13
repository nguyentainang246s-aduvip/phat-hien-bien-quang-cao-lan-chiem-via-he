# Đo xử lý video trên CPU · DRY_RUN_NON_PI4_HOST

2026-12-13T21:10:20+07:00 · Intel64 Family 6 Model 165 Stepping 2, GenuineIntel · AMD64 · Python 3.12.10

Tệp `data/videos/videotesst2.mp4` · `models/best.onnx` · ONNX Runtime 1.30.0

**Chạy thử trên máy phát triển. Chưa có số đo Raspberry Pi 4 từ lượt này.**

| Cấu hình | Khung / lần AI | Giây | FPS đọc | Hz thật / mục tiêu | p50 / p95 (ms) | Theo kịp tệp |
|---|---:|---:|---:|---:|---:|---|
| Standard Edge · 640 px · skip 2 | 240 / 80 | 3.5286 | 68.0153 | 22.6718 / 8.0 | 31.496 / 45.092 | Có |
| Pi 4 · 640 px · skip 11 | 240 / 20 | 1.5544 | 154.3991 | 12.8666 / 2.0 | 31.969 / 56.705 | Có |
| Pi 4 HighRes · 960 px · skip 11 | 240 / 20 | 2.0758 | 115.6184 | 9.6349 / 2.0 | 60.961 / 81.034 | Có |

| Cấu hình | CPU máy TB / đỉnh (%) | RSS đầu / đỉnh / cuối (MiB) | Nhiệt đỉnh (°C) | Cờ đầu / cuối | Mới / trùng / lỗi | Ảnh đọc lại |
|---|---:|---:|---:|---|---:|---:|
| Standard Edge | 96.1 / 96.1 | 260.53 / 434.96 / 434.96 | N/A | N/A / N/A | 5 / 0 / 0 | 15 |
| Pi 4 | 90.8 / 90.8 | 277.26 / 385.69 / 385.69 | N/A | N/A / N/A | 5 / 0 / 0 | 15 |
| Pi 4 HighRes | 90.7 / 90.7 | 278.3 / 433.5 / 433.5 | N/A | N/A / N/A | 5 / 0 / 0 | 15 |

Đo từ khi bắt đầu đọc tệp. FPS và Hz gồm lần suy luận đầu, sau khi dựng mô hình. p50 và p95 bỏ lần đầu, gồm AI, bám vết, kiểm tra, vẽ ROI và ghi hồ sơ nếu có.

Nhịp tệp đạt khi FPS, Hz đạt mục tiêu và p95 trong ngân sách. Chế độ theo thời lượng cho phép sai lệch 1%. Cần ít nhất 10 mẫu sau khởi động và một giây video.

N/A là thiếu số đo. Xem mảng samples trong JSON để kiểm tra cờ giữa lượt. Bài đo dùng tệp cục bộ và SQLite tạm, không đánh giá độ trễ mạng hay độ chính xác nhận diện.
