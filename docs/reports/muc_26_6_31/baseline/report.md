# 26.6.25 · Hiệu năng phát hiện trên CPU

**TRIAL** · OTHER_CPU · Intel(R) Core(TM) i5-10300H CPU @ 2.50GHz · 4 luồng ORT · 2 cấu hình

Bản thử công cụ. Không dùng số liệu này làm kết quả nghiệm thu v15_1_final.

Độ trễ tính bằng ms từ ảnh đã giải mã. FPS detector bao gồm chuẩn bị ảnh, ONNX và hậu xử lý. Không bao gồm bám vết, xác minh vi phạm, ghi hồ sơ hoặc giao diện.

| Lượt | px | Mẫu | FPS ORT | FPS detector | TB | P50 | P95 | P99 | CPU tiến trình (%) | RSS đỉnh mẫu (MiB) | Tệp (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B_26n | 640 | 594 | 25.72 | 23.75 | 42.11 | 42.06 | 50.96 | 62.91 | 391.2 | 406.7 | 9.63 |
| B_26n | 960 | 594 | 11.44 | 10.16 | 98.44 | 97.16 | 115.13 | 132.33 | 393.0 | 503.1 | 9.63 |

CPU tiến trình lấy 100% cho một lõi logic. Xem summary.csv để đối chiếu CPU toàn máy, tốc độ gồm đọc ảnh, mức thay đổi RSS và P50 qua các vòng. Các giá trị cảm biến trống là chưa đo.

Mỗi cặp CSV/JSON theo mô hình và kích thước lưu mẫu gốc, thông tin máy và các vòng đo.
