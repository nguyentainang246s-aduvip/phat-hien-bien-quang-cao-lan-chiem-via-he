# Giới hạn của v2.0 và cách trình bày khi bảo vệ

**Phạm vi chấp nhận** · Nguyên mẫu hỗ trợ duyệt trên CPU cục bộ với dữ liệu mô phỏng. Khi trình diễn, giữ tên nguồn và trạng thái chờ duyệt trên màn hình.

[SỐ LIỆU THỰC NGHIỆM: [tổng duyệt 21.7.5](../maintenance/evidence/21_7_5_demo.json)] Lượt tổng duyệt kiểm tra thao tác, chống trùng và trạng thái hồ sơ trên bản sao. Các tỷ lệ phát hiện bên dưới giữ nguyên theo từng mốc thử nghiệm.

## Số liệu có thể trích từ lần chạy 21.8.4

[SỐ LIỆU THỰC NGHIỆM: [16 nhãn và 2 cảnh báo chưa ghép](../maintenance/evidence/21_8_4/system_eval_results.json), [3 clip thử tải](../maintenance/evidence/21_8_4/synthetic_stress_test_results.json)]

- **F1 89,66%** dùng ba clip có nhãn, toàn khung, ROI B, skip 2. Hai cảnh báo chưa ghép được tính FP theo quy ước. Trường hợp bỏ sót `V2_OBJ_8` có cửa sổ nhãn 2,63 giây và không ghép được track. Ngưỡng xác nhận 3 giây là một giới hạn cần nêu, chưa đủ để kết luận nguyên nhân duy nhất.
- **26 cảnh báo** trên ba clip thử tải cho biết số sự kiện mà bộ xác minh phát ra. Không có nhãn để xác định bao nhiêu sự kiện đúng. Để kiểm tra số hồ sơ đã lưu phải xem dữ liệu SQLite của lượt trình diễn.
- **69,30 FPS xử lý và 23,10 lượt AI/giây** là thông lượng đọc tệp ở lượt B đầu tiên, tắt đồng bộ, 720 khung với 240 lượt suy luận. Con số 23,10 khung/giây ở phép thử bền M18 có đơn vị và điều kiện đo khác.

## Các giới hạn đã thấy trong dữ liệu

[SỐ LIỆU THỰC NGHIỆM: [29 vị trí mục 18](../reports/muc_18/signs.csv), [kết quả chấm](../reports/muc_18/evaluation.json), [đo bền](../reports/muc_18/skip11/summary.json)]

- Trên bảy clip đã dùng để điều chỉnh hệ thống, 16/16 vị trí dự kiến có ít nhất một cảnh báo. Từ giây 3, biển Sửa xe `03.1` chỉ có 4/14 lượt xác nhận thật, biển Bún riêu `05.2` có 10/14. Năm vị trí chưa rõ nhãn được tách riêng. Không dùng kết quả hồi quy này làm độ chính xác trên dữ liệu mới.
- Ba clip có nhãn dùng toàn khung và skip 2. F1 89,66% chỉ áp dụng cho cấu hình đó với ROI B. Chưa có F1 độc lập cho `--edge-roi`.
- 14.400 khung của một cảnh ban ngày lặp lại mất 623,33 giây, chậm 23,33 giây so với thời lượng tệp. Có 0 lượt CLAHE trong phép thử bền này. Chưa kiểm tra tải kéo dài của nhánh tìm lại trong cảnh tối.

[SỐ LIỆU THỰC NGHIỆM: [kết quả từng đối tượng](../reports/muc_12_6f5cbfe/ket_qua_video.json), [nguồn clip](nguon_video.md), [kiểm toán nhãn](../reports/muc_08_ec61cf0/bao_cao.md)]

| Quan sát | Điều không thể kết luận |
|---|---|
| 16 nhãn trong 30 giây AI, 3 clip thử tải khác không nhãn. Ba lượt trên cùng dữ liệu cùng ma trận đếm | Không có 9 clip độc lập. Không ước lượng FP/camera/ngày hoặc hiệu năng ngoài đường |
| Precision 13/15, khoảng Wilson 95% từ 62,12% đến 96,26%. Recall 13/14 từ 68,53% đến 98,73% | Mẫu nhỏ và có tương quan trong cùng cảnh. Khoảng này mang tính mô tả, không bao trùm sai khác giữa các địa điểm |
| Hai cảnh báo chưa ghép ở `videotesst2` ID 4 và `video_test3` ID 5 được tính FP. `V2_OBJ_8` có cửa sổ 2,63 giây, không ghép, vẫn tính FN | Cần xem lại nhãn và track. Chưa đủ cơ sở khẳng định mọi FP là phát hiện nhầm biển hoặc FN chỉ do ngưỡng thời gian |
| Hai TN gồm một nhãn âm không ghép được track (`V3_OBJ_14`) | Không diễn giải là phát hiện đủ cả hai biển hợp lệ. Không có mẫu số tất cả vùng nền |
| 439 lượt theo khung và 4 sự kiện trong benchmark 100 khung | Không đo giảm FP, thời gian cán bộ hoặc số bản ghi thành công. Xem [báo cáo benchmark](../reports/muc_12_6f5cbfe/final_onnx.md) |

[SỐ LIỆU THỰC NGHIỆM: [kiểm đếm ảnh](../reports/muc_12_6f5cbfe/kiem_chung.json)] Tập test ảnh có 267 tệp và 146 tên gốc theo báo cáo thí nghiệm. Các biến thể ảnh có thể liên quan với nhau. Không xem 267 ảnh là 267 cảnh độc lập hoặc dùng mAP ảnh thay cho F1 theo chuỗi.

## Các giới hạn vận hành

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Bảng sau nêu tình huống có thể xảy ra và cách kiểm chứng tiếp theo. Chưa quan sát các tình huống này trên camera ngoài đường.

| Cơ chế và vị trí code | Khi nào dễ sai | Cách xử lý trong phạm vi đồ án |
|---|---|---|
| Giao 2D và điểm đáy, `src/violation/checker.py:67–88` | Biển treo, che chân, camera lệch, mép ROI sát biển. Tỷ lệ hộp trong vùng không cho biết diện tích mặt đất | Mở cả khung gốc và ảnh đánh dấu. Kiểm tra ROI mỗi khi đổi góc, giữ riêng đa giác A/B |
| Lọc tĩnh, `src/tracking/motion_filter.py:114–134` và `src/tracking/verifier.py:377–426` | Xe quảng cáo hoặc người tạm đặt biển quá 3 giây có thể đạt điều kiện. Giấy phép không nằm trong ảnh | Chuyển cán bộ duyệt. Chỉ thử ngưỡng dài trên clip đủ dài, không đổi ngưỡng sau khi nhìn kết quả chấm |
| Mất dấu, `src/camera/stream_reader.py:146–185` và `src/tracking/verifier.py:266–325` | Che dài hoặc xử lý quá chậm có thể ngắt chuỗi. Mưa, lóa và đêm có thể làm giảm số quan sát thật | Kiểm riêng độ trễ thu hình và khoảng quan sát của ID. Không hứa CLAHE hoặc nối ID luôn cải thiện |
| Chống trùng, `src/incident.py:4–19` và `src/database/db.py:343–390` | Quy đổi độ phân giải giả định giữ nguyên trường nhìn. Xoay, zoom, cắt hình hoặc thêm viền có thể gây ghép sai. Hồ sơ cũ thiếu kích thước vẫn so theo pixel. Một biển mới đặt đúng vị trí cũ có thể bị chặn | Khi góc nhìn thay đổi, kiểm tra lại ROI và đối chiếu hồ sơ đang mở. Chỉ dùng chức năng ghi lại trên dữ liệu tách riêng |
| Ảnh, `src/evidence/saver.py:135–198` và `src/database/db.py:313–342,405–441` | Ảnh chưa che thông tin. Máy chủ kiểm tra các lớp đã đăng ký khi xác nhận hoặc đánh dấu đã xử lý. Sửa cả ảnh và giá trị băm trong SQLite vượt ngoài phép kiểm. Nhật ký cùng máy có thể bị thay đổi | Dùng clip mô phỏng. Phân biệt kiểm tra tệp với xác thực nguồn, chữ ký số và dấu thời gian |
| Dashboard, `src/dashboard/web_app.py:125–177,4321–4334,4581–4585,4790–4846` | Người xem cục bộ có thể đọc dữ liệu. Phiên trong RAM mất sau khởi động lại. Tài khoản mẫu không dành cho mạng công cộng | Chỉ mở trên loopback. Không chiếu mật khẩu. Trước triển khai cần kiểm soát truy cập, vòng đời phiên và giới hạn đăng nhập |
| Lưu trữ và tải, `src/evidence/recorder.py:21–75` và `main.py:388–403,486–496` | JPEG hoặc SQLite chậm có thể tăng trễ. Hết đĩa có thể làm mất hồ sơ mới. Chưa xác minh vận hành nhiều camera dài ngày | Kiểm dung lượng, lỗi ghi và khôi phục. Đo riêng độ trễ, số hồ sơ lưu được và tình trạng thiết bị |

[ĐÃ XÁC MINH TRONG CODE: src/tracking/tracker.py:172–249, src/tracking/verifier.py:163–181, src/evidence/recorder.py:21–75, src/dashboard/web_app.py:4321–4334]

## Giới hạn phần cứng

[SỐ LIỆU THỰC NGHIỆM: [thử 300 giây mục 11](../reports/muc_11_6f5cbfe/ben_300s/pi4_hardware_benchmark.json), [benchmark CPU mục 12](../reports/muc_12_6f5cbfe/final_onnx.md)] Lượt 300 giây trên Windows dùng hồ sơ cấu hình Pi 4. Benchmark mục 12 xử lý 100 khung không bỏ khung. Tốc độ xử lý tệp, nhịp suy luận và FPS hiển thị là ba đại lượng riêng.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Chưa đo trên Raspberry Pi 4 ARM64. Chưa có số về nhiệt độ, hạ xung, hao mòn thẻ, tốc độ ghi bền vững hay độ ổn định 24/7. Không điền các ô này bằng kết quả Windows.
