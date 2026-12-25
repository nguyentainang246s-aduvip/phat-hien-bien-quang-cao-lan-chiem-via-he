# 26.6.25 · Hiệu năng phát hiện trên CPU

**AUDITED_VALID** · OTHER_CPU · Intel(R) Core(TM) i5-10300H CPU @ 2.50GHz · 4 luồng ORT · 8 cấu hình

Độ trễ tính bằng ms từ ảnh đã giải mã. FPS detector bao gồm chuẩn bị ảnh, ONNX và hậu xử lý. Không bao gồm bám vết, xác minh vi phạm, ghi hồ sơ hoặc giao diện.

| Lượt | px | Mẫu | FPS ORT | FPS detector | TB | P50 | P95 | P99 | CPU tiến trình (%) | RSS đỉnh mẫu (MiB) | Tệp (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B_v8n | 640 | 594 | 24.64 | 22.82 | 43.82 | 43.53 | 54.48 | 60.23 | 395.3 | 370.3 | 11.53 |
| B_11n | 640 | 594 | 25.81 | 23.79 | 42.04 | 41.71 | 51.88 | 58.50 | 393.8 | 386.3 | 9.94 |
| B_12n | 640 | 594 | 19.07 | 17.87 | 55.96 | 55.64 | 67.88 | 79.14 | 394.6 | 382.6 | 9.94 |
| B_26n | 640 | 594 | 26.87 | 24.67 | 40.53 | 38.50 | 58.29 | 86.90 | 385.0 | 377.0 | 9.17 |
| B_26n | 960 | 594 | 11.32 | 10.09 | 99.08 | 95.88 | 127.64 | 160.22 | 391.9 | 425.6 | 9.17 |
| B_12n | 960 | 594 | 6.38 | 5.94 | 168.32 | 163.61 | 199.74 | 234.82 | 394.4 | 504.0 | 9.94 |
| B_11n | 960 | 594 | 9.85 | 8.93 | 111.94 | 110.00 | 133.31 | 143.91 | 396.4 | 428.6 | 9.94 |
| B_v8n | 960 | 594 | 9.19 | 8.40 | 119.03 | 116.92 | 142.08 | 156.51 | 395.3 | 403.4 | 11.53 |

CPU tiến trình lấy 100% cho một lõi logic. Xem summary.csv để đối chiếu CPU toàn máy, tốc độ gồm đọc ảnh, mức thay đổi RSS và P50 qua các vòng. Các giá trị cảm biến trống là chưa đo.

Mỗi cặp CSV/JSON theo mô hình và kích thước lưu mẫu gốc, thông tin máy và các vòng đo.
