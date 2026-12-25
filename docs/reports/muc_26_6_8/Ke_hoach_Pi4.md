# Phiếu chuẩn bị thực nghiệm Raspberry Pi 4 ARM64

**Trạng thái hiện tại là chưa đo.** Phạm vi là một luồng video chuẩn trên thiết bị thật. Điều kiện đánh giá lấy từ [giao thức 26.3](../muc_26_3/protocol.yaml), [hướng dẫn mục 5–6](../muc_26_3/README.md) và [bộ quyết định](../muc_26_3/decision.py). Không dùng phiếu này làm kết quả thực nghiệm.

## 1. Chuẩn bị

- Dùng cùng một Pi 4, nguồn, tản nhiệt, OS, số luồng, runtime và bộ nhớ lưu trữ. Ghi model máy, RAM, phiên bản hệ điều hành, nhiệt độ phòng, trạng thái nguồn và mốc thời gian. Ghi nhiệt độ SoC và cờ throttling ban đầu. Nếu còn cờ lịch sử bất thường thì ghi nhận và xử lý điều kiện đo trước khi tiếp tục.
- Dùng mã sau sửa 26.6.7 đã xác minh. Giữ riêng [bản sửa tracker](../muc_26_6_7/revision.json). Không tự cập nhật [khóa 26.3](../muc_26_3/lock.json). Lưu commit và bản khác biệt thực tế, kể cả thay đổi chưa commit.
- Chuẩn bị một bản sao dự án thử cho từng model. Đường dẫn nguồn và SHA-256 tệp ONNX của từng lượt nằm ở [inputs.json](../muc_26_6_6/raw/inputs.json), mục models. Không dùng tệp cùng tên từ thư mục demo. [benchmark_pi4.py](../../../deploy/pi4/benchmark_pi4.py#L217) đọc detector.onnx_path từ YAML và không có tham số --model. Chỉ đổi detector.onnx_path trong bản sao thử tương ứng rồi kiểm tra lại mã băm. Đảm bảo device là cpu và lấy đúng cấu hình Pi 4, skip 11, toàn khung, ROI đúng clip, 640/960 thích nghi, batch 1. Lưu YAML thực tế và mã băm của nó.
- Với SSD cần đường chạy riêng đã kiểm chứng, cỡ 320 cố định và không bật đa tỉ lệ. Không thay đường dẫn ONNX của YOLO bằng SSD để chạy thử trực tiếp.
- Phép đo detector riêng trên Pi dùng ONNX Runtime CPU batch 1, 20 lượt làm nóng, ba vòng 137 ảnh valid theo tên. Ghi P50/P95 riêng cho tiền xử lý, ONNX, hậu xử lý và tổng, loại thời gian đọc ảnh. Phép đo video dưới đây không tạo bảng detector này.

## 2. Lịch trình phát video

Mỗi ô tương ứng một tiến trình độc lập, 1.800 giây theo nhịp nguồn. Ví dụ thứ tự xoay vòng cho bốn mô hình hiện đã tích hợp.

| Vòng | Thứ nhất | Thứ hai | Thứ ba | Thứ tư |
|---|---|---|---|---|
| 1 | B_26n | B_12n | B_v8n | B_11n |
| 2 | B_12n | B_v8n | B_11n | B_26n |
| 3 | B_v8n | B_11n | B_26n | B_12n |

Tổng thời gian phát là 6 giờ cho 4 mô hình hoặc 7 giờ 30 phút nếu có thêm SSDLite, chưa gồm chuẩn bị, đo ảnh và để máy về điều kiện đầu. Nếu có SSDLite, chốt lịch 5 mô hình trước khi bắt đầu và xoay một vị trí mỗi vòng.

Ví dụ lệnh cho B_26n vòng 1 trong thư mục gốc của bản sao thử đã trỏ đúng trọng số. Đổi tên thư mục đầu ra theo model và vòng. Không ghi đè báo cáo cũ.

```bash
python3 deploy/pi4/benchmark_pi4.py --profile pi4 --duration-seconds 1800 \
  --video data/videos/videotesst2.mp4 --roi configs/roi_videotesst2.json \
  --out-dir artifacts/pi4/26_6_8/B_26n/r1
```

## 3. Biên bản mỗi lượt

| Nội dung đối chiếu | Điều kiện chấp nhận |
|---|---|
| Xuất xứ | Nhãn MEASURED_ON_PI4, Pi 4 thật, ARM64, có thông tin host, nguồn và phiên bản. Chỉ CPUExecutionProvider. Đúng mã băm ONNX, video, ROI, YAML, mã nguồn và cấu hình đã ghi. |
| Chế độ | paced, 1.800 giây, nguồn 24 FPS, skip 11, 2 lượt AI/giây mục tiêu. Kiểm tra elapsed_sec, số khung, số lần suy luận, sizes_used và cấu hình đa tỉ lệ. |
| Tốc độ | meets_file_rate đúng, thông lượng ≥ 23,76 khung nguồn/s, nhịp ≥ 1,98 lượt AI/s và P95 ≤ 500 ms. Không loại bỏ lượt chậm. |
| RAM | Bỏ 5 phút đầu. Tăng RSS bằng trung vị phút 25–30 trừ trung vị phút 5–10, chặn dưới 0. Tối đa 32 MiB. Thiếu mẫu một trong hai cửa sổ thì chưa kết luận. |
| Nhiệt và nguồn | Đủ dữ liệu nhiệt và cờ ở các mẫu, throttled_nonzero bằng false. Ghi nhiệt đầu, cuối và đỉnh. |
| Hồ sơ | Không có lỗi ghi. Ít nhất một hồ sơ, verified_records bằng confirmed_alerts_saved. decoded_images bằng ba lần số hồ sơ và toàn bộ mã băm ảnh hợp lệ. |
| Chống nhầm xe | Kiểm tra riêng cảnh xe tải ở cả hai chế độ ROI. Số cảnh báo xác nhận nhầm xe lớn nhất bằng 0. |

Lưu ba tệp pi4_hardware_benchmark.json độc lập, ba mã SHA-256 khác nhau, kèm nhật ký thiết bị và cấu hình. Chỉ đánh dấu provenance_checked sau khi đối chiếu. Mỗi lượt đều phải đạt, không lấy trung bình để bù lượt trượt. Báo cáo nào thiếu dữ liệu thì ghi rõ thiếu trường nào. Chỉ chạy phân hạng trên các ứng viên đủ điều kiện. Phép đo phát lặp với cơ sở dữ liệu tạm không chứng minh khả năng hoạt động RTSP hay độ bền thẻ nhớ 24/7.
