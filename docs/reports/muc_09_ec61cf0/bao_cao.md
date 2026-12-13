# Mục 09 · Chọn nhịp xử lý video trên CPU

**DATN20224083 · 13/12/2026 · ONNX · Video mô phỏng góc nhìn CCTV**

## Kết luận cho đồ án

Giữ `frame_skip=2` khi báo cáo chỉ số của phiên bản 2.0. Khi cần giảm tải cho bản demo ở nguồn 24 FPS, thử **`--skip-frames 3`**. Lựa chọn này giảm số lần suy luận từ 8 xuống 6 mỗi giây video, vẫn xử lý 19 mẫu trong cửa sổ 3 giây tính cả hai đầu khi không mất dấu. Với `--skip-frames 5` và `11`, số mẫu lần lượt chỉ còn 13 và 7.

[ĐÃ XÁC MINH TRONG CODE: main.py:328, src/tracking/verifier.py:139, src/tracking/verifier.py:155]

## 1. Thử từng thay đổi

Mỗi dòng dùng chung 3 clip có nhãn và 3 clip thử tải, giữ nguyên mô hình, ROI, thời gian xác nhận 3 giây và điều kiện chuyển động. **Cả 8 cấu hình đều cho 13 TP, 2 FP, 1 FN, 2 TN**, tương ứng Precision 86,67%, Recall 92,86% và F1 89,66%. Chỉ nhóm có nhãn được chấm. Kết quả này chưa cho thấy điều chỉnh nào giảm FP hoặc FN.

[SỐ LIỆU THỰC NGHIỆM: [sang_loc.json](sang_loc.json), [mục 08](../muc_08_ec61cf0/kiem_chung.json)]

| Thay đổi so với cấu hình gốc | Lượt suy luận | Trong đó 960 px | Cảnh báo thử tải | Vị trí trùng với gốc trên 6 clip | Trễ thêm lớn nhất |
|---|---:|---:|---:|---:|---:|
| Gốc, bỏ 2 khung | 480 | 22 | 26 | 41/41 | 0,000 s |
| Bỏ 3 khung | 360 | 9 | 26 | 41/41 | 0,000 s |
| Bỏ 5 khung | 240 | 9 | 26 | 41/41 | 0,500 s |
| Bỏ 11 khung | 120 | 4 | 26 | 41/41 | 0,500 s |
| Giao ROI ≥ 40% | 480 | 22 | 25 | 40/41 | 0,000 s |
| Kích hoạt 0,30 | 480 | 22 | 26 | 41/41 | 0,125 s |
| Tin cậy TB ≥ 0,50 | 480 | 22 | 26 | 41/41 | 0,000 s |
| Chỉ dùng 640 px | 480 | 0 | 26 | 41/41 | 0,000 s |

- Trên `videotest5`, khi tăng ngưỡng giao từ 30% lên 40%, cảnh báo tại hộp `[839,271,867,331]` của khung 73 biến mất. Tỷ lệ giao tại lần đo gốc là **36%**. Clip này chưa có nhãn nên chưa xác định đó là cảnh báo đúng hay sai. Giữ 30%.
- Tăng ngưỡng độ tin cậy trung bình lên 0,50 hoặc ngưỡng kích hoạt lên 0,30 vẫn giữ hai FP ngoài cặp ghép. `V2_OBJ_8` vẫn là FN. Giữ nguyên bộ nhãn và ngưỡng hiện hành.
- Khi tắt bước 960 px, lượt thử 640 px vẫn cho 26 cảnh báo thử tải. Bộ clip ngắn này chưa chứng minh được lợi ích riêng của 960 px. CLAHE không kích hoạt trong phép đo, vì vậy chưa thể đánh giá tác dụng trong thiếu sáng.

[SỐ LIỆU THỰC NGHIỆM: [sàng lọc](sang_loc.json), [đối chiếu tỷ lệ giao mục 07](../muc_07_2bdafb0/kiem_chung.json) trong `stress.unique_alerts.videotest5`]

## 2. Đo lặp các mức bỏ khung

Mỗi cấu hình chạy 3 lượt, mỗi lượt xử lý đủ 1.440 khung từ 6 clip, tổng 60 giây video. Lượt thứ hai đảo thứ tự cấu hình. Bảng dùng trung vị của **ba lượt đo lặp riêng**, không gộp lượt sàng lọc. Giảm CPU = 1 − trung vị thời gian CPU của phương án / trung vị thời gian CPU mặc định.

| Bỏ khung | Mẫu/giây ở 24 FPS | Giây CPU | Giảm CPU | Giây xử lý | P95 tracker cao nhất theo clip¹ | Trễ thêm lớn nhất² |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | 8 | 152,17 | 0,00% | 23,17 | 70,73 ms | 0,00 s |
| 3 | 6 | 121,56 | 20,12% | 18,35 | 56,46 ms | 0,00 s |
| 5 | 4 | 89,16 | 41,41% | 14,27 | 73,82 ms | 0,50 s |
| 11 | 2 | 60,55 | 60,21% | 9,58 | 106,19 ms | 0,50 s |

¹ Lấy P95 thời gian `tracker.track` của từng clip sau khi bỏ lần suy luận đầu, chọn giá trị lớn nhất trong sáu clip, sau đó lấy trung vị qua ba lượt. P95 của từng lượt có ít mẫu khi bỏ nhiều khung.

² Độ lệch muộn nhất của vị trí cảnh báo ghép được, tính theo số khung chênh lệch chia 24. Cả 41 vị trí đều ghép được trong từng lượt, gồm 15 trên bộ có nhãn và 26 trên bộ thử tải. Tại `videotest5`, cảnh báo gần hộp `[915,544,1039,683]` chuyển từ khung 85 sang 97 ở mức 5 và 11. Độ trễ tăng 12 khung, tức 0,50 giây video.

**Chọn mức 3 cho demo cần giảm CPU.** Trung vị CPU giảm **20,12%**, mức giảm theo từng cặp lượt là 13,75%, 21,62% và 20,28%. Không vị trí nào khởi phát muộn hơn mặc định trên mẫu này. Mức 5 hoặc 11 có thể giảm CPU nhiều hơn nếu chấp nhận thưa mẫu và chậm cảnh báo. Không tự động thay đổi `settings.yaml`.

[SỐ LIỆU THỰC NGHIỆM: [lap_lai.json](lap_lai.json), [bảng đối chiếu](kiem_chung.json)]

## 3. Cách đo và giới hạn

- Đọc từng khung bằng pipeline của dự án. Đo từ trước vòng lặp giải mã đến sau khi đóng clip. Bao gồm khởi động suy luận đầu trong vòng lặp. Không tính khởi tạo các đối tượng trước vòng lặp, ghi ảnh, SQLite, giao diện hay thời gian chờ đồng bộ phát lại. Giây CPU cộng thời gian chạy của các luồng tiến trình nên có thể lớn hơn giây xử lý thực. Mức giảm là chi phí CPU trên cùng khối lượng video, chưa đo công suất hoặc pin.
- Đếm kích thước tracker sử dụng sau bước dự phòng. Mô hình ONNX có đầu vào động. Mức 2 yêu cầu 22 lượt 960 px, mức 3 và 5 cùng yêu cầu 9 lượt, mức 11 yêu cầu 4 lượt. Thay nhịp bỏ khung cũng làm thay đổi chu kỳ quét 960 px tính theo thời gian video.
- Giữ điểm chính theo từng đối tượng từ mục 08. So sánh riêng `is_new_alert` sau chống lặp bằng ghép hộp một-một trong từng clip với IoU ≥ 0,50. Ngưỡng này là quy ước kiểm tra độ giống vị trí do mục 09 chọn, độc lập với ngưỡng giao vỉa hè. Không dùng thứ tự ID làm tiêu chí.
- Baseline, số liệu thô và mã băm có trong các tệp JSON. Các cách chạy riêng không ghi đè báo cáo chính. Tất cả lượt dùng ONNX trên CPU máy phát triển. Các lần chạy lại cùng clip không làm tăng số mẫu độc lập.

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/compare_settings.py:26, src/evaluation/compare_settings.py:48, src/evaluation/compare_settings.py:90, src/evaluation/evaluate_videos.py:199, src/evaluation/evaluate_videos.py:332, src/tracking/tracker.py:191]

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Chưa đo trên Pi 4, RTSP, cảnh chuyển động nhanh hoặc mất dấu dài. Chỉ 30 giây có nhãn. Lặp lại đo chi phí và kiểm tra tính ổn định, không mở rộng tập kiểm chứng. Thời điểm theo video không đo độ trễ từ camera tới khi người duyệt nhận hồ sơ. Có thể bỏ lỡ chuyển động ngắn giữa các lần suy luận.

## 4. Kiểm tra hồi quy và lưu hồ sơ

**215 ca đạt**, gồm 18 ca mới. Chạy thử lệnh monitor trong README ở mức bỏ 3 khung trên `videotesst2.mp4` trong bản sao độc lập. SQLite tạm ghi 5 hồ sơ chờ duyệt, 15 ảnh. Cả 5 mã băm ảnh hồ sơ khớp. Số hồ sơ lưu thành công là phép kiểm đường ghi dữ liệu. Riêng clip này có 4 TP, 1 FP và 1 FN theo bộ nhãn, vì vậy 5 hồ sơ không đồng nghĩa với 5 vi phạm đúng.

[SỐ LIỆU THỰC NGHIỆM: [kiểm chứng](kiem_chung.json), [nhật ký](nhat_ky.txt), [đối chiếu từng clip mục 08](../muc_08_ec61cf0/kiem_chung.json)]

## 5. Tái lập

Dùng môi trường Python của dự án từ thư mục gốc. Mỗi lệnh cần tên JSON mới. `--profiles` luôn kèm cấu hình mặc định để đối chiếu.

```powershell
python src/evaluation/compare_settings.py --output artifacts/evaluation/so_sanh_09.json
python src/evaluation/compare_settings.py --profiles skip_3 skip_5 skip_11 --repeats 3 --output artifacts/evaluation/lap_09.json
python -m pytest tests/test_compare_settings.py -v
```

Xem [lệnh monitor thử mức 3](../../../README.md) và [nhật ký kiểm chứng](nhat_ky.txt).
