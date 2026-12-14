# Mục 13.4 — Cắt ảnh theo ROI để tìm biển nhỏ

**Khuyến nghị giữ chế độ toàn khung làm mặc định.** Có thể bật cắt theo ROI khi trình diễn các biển nhỏ trong video 01, 04 và 05. Cần kiểm tra vùng cắt và thời gian xử lý của từng camera trước khi dùng lâu dài.

## Cách dùng

```bash
python main.py --mode dashboard --roi-crop
```

Lệnh trên mở Dashboard với công tắc bật sẵn. Nếu chạy `python main.py --mode dashboard` với YAML hiện tại, công tắc mặc định tắt. Hai cờ `--roi-crop` và `--no-roi-crop` cũng dùng được với `monitor` và `benchmark`.

Để so sánh, chọn **Chỉ xem → Video AI → Lớp Phủ AI** và phát video 07. Đổi công tắc **Cắt ROI** dưới khung hình. Video phát lại từ đầu với tracker mới. Cũng có thể mở hai tab, mỗi tab chọn một chế độ. Lựa chọn chỉ áp dụng cho trình phát của tab hiện tại. Khi xem MP4 gốc, công tắc bị khóa.

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:61–100,1828–1840,2912–2932,3054,3166,4182–4193] Dòng **Đang cắt ROI** dựa trên vùng cắt mà tracker thực sự đã sử dụng. Dòng **Đang dùng toàn khung · Kiểm tra ROI** cho biết công tắc đã bật nhưng AI nhận toàn ảnh. Cần kiểm tra đa giác và kích thước gốc trước khi đánh giá.

[ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:59–61, src/utils/config_loader.py:74, main.py:554] Cấu hình `enhancements.roi_crop` mặc định tắt, với `padding_ratio=0.08`. Cờ dòng lệnh chỉ ghi đè cho lần chạy hiện tại.

[ĐÃ XÁC MINH TRONG CODE: src/roi/geometry.py:45–67, src/tracking/tracker.py:291–341, src/tracking/roi_crop.py:14–38] Khi cần, CLAHE chạy trên toàn ảnh. Một hình chữ nhật bao tất cả đa giác được mở rộng ở mỗi phía theo 8% chiều tương ứng của khung gốc rồi giới hạn ở biên. YOLO nhận phần ảnh này. Hệ thống cộng lại tọa độ gốc trước khi ByteTrack gán ID. Các đa giác gốc vẫn dùng để xét vị trí. Hình chữ nhật rỗng, vượt biên do đa giác sai hoặc bao toàn khung sẽ khiến tracker dùng toàn ảnh.

[ĐÃ XÁC MINH TRONG CODE: main.py:138–177, src/dashboard/web_app.py:4030–4036, src/evaluation/benchmark.py:214–221, src/evaluation/evaluate_videos.py:169–176,338] Thiếu kích thước gốc khi nạp ROI sẽ tắt thao tác cắt. Chế độ monitor vẫn cần đa giác để xét vi phạm. Hàm đánh giá trả số lượt cắt thực tế trong `diagnostics["roi_crop_count"]`.

## So sánh cùng mô hình trên 7 video AI

[SỐ LIỆU THỰC NGHIỆM: [ket_qua.json](ket_qua.json), [inputs.json](inputs.json), [anchors.json](anchors.json)] Tổng cộng 1.632 khung trong 68 giây ở 24 FPS, lấy 1 trong 3 khung. Hai chế độ cùng dùng `models/best.onnx`, CPU, kích thước cơ sở 640, xác nhận đa tỉ lệ 960, cùng đa giác và ngưỡng. Mỗi chế độ chạy 544 lượt, luân phiên thứ tự A/B theo video. Cả 1.088 lượt khớp với kết quả đã lưu của **từng chế độ tương ứng** ở mục 13.3 về hộp, ID, trạng thái bám, cảnh báo, kích thước suy luận, CLAHE và độ tin cậy làm tròn 5 chữ số thập phân.

| Chỉ số | A · Toàn khung | B · Cắt ROI |
|---|---:|---:|
| Lượt thực sự cắt | 0 | 544 |
| Thời gian trung bình mỗi lượt | 47,620 ms | 69,798 ms |
| Phân vị 95% | 77,185 ms | 101,605 ms |
| Lượt vượt 125 ms | 3 | 17 |
| Cảnh báo mới | 15 | 16 |
| Cảnh báo theo video 01 đến 07 | 4, 1, 4, 0, 1, 2, 3 | 4, 1, 4, 0, 1, 2, 4 |

Sau khi làm nóng mô hình, thời gian trung bình tăng khoảng **46,6%**. Phép đo gồm tracker và bước xác minh. Đọc video, hiển thị và lưu bằng chứng nằm ngoài khoảng đo. 125 ms là khoảng cách giữa hai mẫu ở nhịp 8 mẫu/giây video.

### Các biển đáng chú ý

[SỐ LIỆU THỰC NGHIỆM: [ket_qua.json](ket_qua.json), [anchors.json](anchors.json)] Mỗi lượt bám được tính khi có ID dương, có quan sát thực trong khung và hộp khớp vùng tham chiếu tĩnh với IoU tối thiểu 0,30. Chỉ giữ vết dự đoán khi mất biển sẽ không được tính. Các lượt bị che vẫn nằm trong mẫu số.

| Cảnh · biển | A | B | Điều cần lưu ý |
|---|---:|---:|---|
| 01 · Trắng sát cửa | 0/80 | 52/80 | Hai biển khác là Vàng cạnh xe và Bảng phía sau vẫn ở 0/80 |
| 04 · Giày dép | 0/80 | 47/80 | Cả hai chế độ đều có 0 cảnh báo trên video này |
| 05 · Cháo đêm | 0/80 | 41/80 | Còn mất dấu ở 39 lượt |
| 05 · Bún riêu | 80/80 | 71/80 | Giảm 9 lượt bám |
| 07 · Ép kính | 63/64 | 64/64 | Số lần đổi ID từ 25 xuống 0, thêm một cảnh báo ở giây 3 |

## Kiểm tra sau tích hợp

- [SỐ LIỆU THỰC NGHIỆM: [kiem_thu.txt](kiem_thu.txt)] 267 bài đạt. Trước khi sửa, 1 bài phụ thuộc vào video demo đã bị xóa. [ĐÃ XÁC MINH TRONG CODE: tests/test_configuration.py:146–173] Bài kiểm thử tạo tệp tạm cho hai tình huống đủ ba video và thiếu một video, kiểm tra tham số gọi monitor đã được giả lập. Chương trình tạo dữ liệu demo giữ nguyên.
- [SỐ LIỆU THỰC NGHIỆM: [eval07.json](eval07.json), [dashboard07.json](dashboard07.json)] Chạy riêng video 07 qua hàm đánh giá, chế độ A cắt 0/64 lượt, B cắt 64/64 lượt. Kiểm tra trực tiếp hàm phát MJPEG trong bộ nhớ ở chế độ chỉ xem, giải mã đủ 192 ảnh 960 × 540, có 4 ID được xác nhận, 0 hồ sơ được lưu. Phép thử này chưa đo truyền qua mạng.
- [SỐ LIỆU THỰC NGHIỆM: [smoke.json](smoke.json)] Chạy monitor trên video 07 với CSDL và thư mục ảnh riêng. Bốn hồ sơ ở trạng thái `pending` tại khung 73. Mỗi ảnh gốc và ảnh cắt khớp từng byte với JPEG mã hóa từ khung nguồn và hộp tương ứng. Ảnh có lớp phủ và ảnh gốc giữ kích thước 1920 × 1080. Cả 4 mã SHA-256 của ảnh có lớp phủ đều khớp CSDL.

## Kiểm tra bổ sung sau khi thêm công tắc Dashboard

[SỐ LIỆU THỰC NGHIỆM: [kiem_thu_dashboard.txt](kiem_thu_dashboard.txt)] Toàn bộ 276 bài kiểm thử đạt. Trình duyệt Edge phát video 07 qua máy chủ HTTP cục bộ ở chế độ chỉ xem. Tại khung 73, chế độ toàn khung có 3 cảnh báo và chế độ cắt có 4 cảnh báo. Hai tab phát cùng video đồng thời cũng cho kết quả 3 và 4. Không có hồ sơ hay JPEG mới trong thư mục thử nghiệm. Đã kiểm tra chuyển về MP4, điều khiển bằng bàn phím, hiển thị ở chiều rộng 390 px, tải lại trang và giả lập thiếu ROI.

Đợt thử này bổ sung kiểm tra giao diện. Kết quả 7 video và mã băm trong `ket_qua.json` được lưu ở lần tích hợp trước khi thêm công tắc.

## Giới hạn

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Bảy video mô phỏng và 22 vùng tĩnh chỉ phục vụ so sánh trong cùng cảnh. Chưa có nhãn độc lập theo từng khung để suy ra recall, mAP hoặc xác nhận đúng sai của cảnh báo tăng thêm. Hồ sơ vẫn phải qua người duyệt. Kết quả thời gian là một lần chạy mỗi chế độ trên CPU Intel. Chưa đo Raspberry Pi 4, chạy dài hoặc nhiều camera. Biển nằm ngoài vùng cắt có thể biến mất dù xuất hiện trong khung nguồn. Cần đối chiếu bằng chế độ toàn khung nếu camera thay đổi góc hoặc đa giác chưa chính xác.
