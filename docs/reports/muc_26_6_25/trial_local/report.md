# 26.6.25 · Hiệu năng phát hiện trên CPU

**TRIAL** · OTHER_CPU · Intel(R) Core(TM) i5-10300H CPU @ 2.50GHz · 4 luồng ORT · 2 cấu hình

Bản thử công cụ. Không dùng số liệu này làm kết quả nghiệm thu v15_1_final.

Độ trễ tính bằng ms từ ảnh đã giải mã. FPS detector bao gồm chuẩn bị ảnh, ONNX và hậu xử lý. Không bao gồm bám vết, xác minh vi phạm, ghi hồ sơ hoặc giao diện.

| Lượt | px | Mẫu | FPS ORT | FPS detector | TB | P50 | P95 | P99 | CPU tiến trình (%) | RSS đỉnh mẫu (MiB) | Tệp (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B_26n | 640 | 594 | 24.32 | 22.44 | 44.57 | 44.28 | 50.83 | 59.39 | 386.6 | 396.6 | 9.63 |
| B_26n | 960 | 594 | 9.91 | 8.79 | 113.76 | 110.69 | 132.68 | 184.64 | 388.5 | 500.8 | 9.63 |

CPU tiến trình lấy 100% cho một lõi logic. Xem summary.csv để đối chiếu CPU toàn máy, tốc độ gồm đọc ảnh, mức thay đổi RSS và P50 qua các vòng. Các giá trị cảm biến trống là chưa đo.

Mỗi cặp CSV/JSON theo mô hình và kích thước lưu mẫu gốc, thông tin máy và các vòng đo.
