# Mục 06 • Ghi hồ sơ, lưu ảnh và chống trùng lặp

**DATN20224083 v2.0 · 13/12/2026 · Windows CPU**

Mốc đối chiếu là mã nguồn mục 05 đang có trong workspace trên Git `2bdafb0`. Mục 05 chưa được commit riêng. Đã so mã băm từng tệp với báo cáo mục 05 trước khi thử và chỉ dùng bản sao có SQLite riêng. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, guard]

## 1. Lỗi tái hiện và kết quả sau sửa

Các phép thử lỗi dùng một biển đứng yên, 45 khung ở 8 Hz, hoặc gọi trực tiếp bộ lưu ảnh. Lỗi ghi giả lập trả về thất bại tại từng lớp JPEG. Có thêm phép thử khóa bằng hai kết nối SQLite thật. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, probes và nhat_ky.txt] [ĐÃ XÁC MINH TRONG CODE: tests/test_evidence_delivery.py:55–104,223–245]

| Phép thử | Trước | Sau |
|---|---|---|
| SQLite lỗi lần ghi đầu rồi hoạt động lại | Đếm 1, DB 0 dòng, còn 3 ảnh rời | Đếm 1, DB 1 dòng, 3 ảnh liên kết |
| SQLite từ chối mọi lần ghi trong 45 khung | Đếm 1, DB 0 dòng, còn 3 ảnh rời | Đếm 0, DB 0 dòng, 0 ảnh rời |
| Ảnh gốc lỗi lần đầu | DB 1 dòng, chỉ 2 ảnh, thiếu liên kết raw | DB 1 dòng, đủ 3 ảnh và liên kết raw |
| Lỗi liên tục khi ghi raw hoặc crops | Vẫn trả thành công, còn 2 ảnh | Trả thất bại, dọn toàn bộ ảnh của lần đó |
| Lỗi khi ghi records | Trả thất bại nhưng còn 2 ảnh | Trả thất bại, 0 ảnh rời |
| Hai hộp [10,10,30,50] và [36,10,56,50] | SQLite coi trùng | Phân biệt hai biển |
| Hộp rung nhẹ thành [12,11,32,51] | Chặn trùng | Vẫn chặn trùng |
| Hai biển rộng 8 px, tâm cách 12 px | Chỉ phát ID 1 | Phát cả ID 1 và 2 |

## 2. Quy tắc đã triển khai

- **Ghi ảnh.** Mỗi bộ có hậu tố UUID, dùng tệp tạm cùng thư mục, kiểm tra số byte ghi và hoàn tất các lớp được bật trước khi đổi tên. Lỗi ghi hoặc đổi tên sẽ dọn các tệp của lần đó. SHA-256 lưu trong SQLite đối chiếu ảnh `records`. Ảnh gốc có đoạn mã băm ngắn trên ảnh đóng dấu. [ĐÃ XÁC MINH TRONG CODE: src/evidence/saver.py:17–55,77–115,136–199]
- **Ghi hồ sơ.** CLI ảnh tĩnh, monitor và web dùng chung `EvidenceRecorder`. Ghi cả đường dẫn raw và mã băm. Khi ảnh tĩnh đạt điều kiện không gian, hồ sơ ở trạng thái chờ duyệt. Bộ đếm hồ sơ mới tăng sau khi có ID đã commit hoặc đã xác minh lại. Mỗi lần lưu thử tối đa hai lần cho từng bước. Lỗi DB được thử lại với cùng bộ ảnh. [ĐÃ XÁC MINH TRONG CODE: src/evidence/recorder.py:6–78, main.py:213–246,338–365,434–436, src/dashboard/web_app.py:5313–5359]
- **Trạng thái chờ lưu.** Ở các luồng ghi ảnh, verifier chờ `finish_alert` trước khi ghi nhận đã xử lý. Hồ sơ đã tồn tại được coi là đã xử lý nhưng không tăng bộ đếm mới. Sau thất bại, thử lại khi có quan sát thật còn đủ điều kiện, giãn 1, 2, 4 rồi tối đa 8 giây theo thời gian nguồn. Các phép đánh giá thuần túy tiếp tục đếm sự kiện AI. Script Pi chỉ tăng số ảnh đã lưu khi bộ lưu trả thành công. [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:179–216,385–398, deploy/pi4/benchmark_pi4.py:162–175]
- **Biển sát nhau.** Cả lọc theo thời gian và SQLite yêu cầu IoU từ 0,40 và độ lệch tâm theo mỗi trục không quá 35% kích thước lớn hơn tương ứng. Cooldown còn dùng bán kính cấu hình. Giữ quy tắc cùng camera, hồ sơ pending hoặc confirmed còn hiệu lực, dismissed theo cửa sổ duyệt, resolved cho phép vụ mới. [ĐÃ XÁC MINH TRONG CODE: src/incident.py:1–19, src/database/db.py:300–330, src/tracking/verifier.py:179–193]
- **Ghi đồng thời.** Kiểm tra nhanh trước khi mã hóa JPEG, kiểm tra trùng lần cuối bên trong `BEGIN IMMEDIATE`. Khóa ghi không bao trùm quá trình mã hóa. Nếu phiên khác đã ghi trước, dọn bộ ảnh dư. Tùy chọn ghi nhận lại trên web vẫn có thể chủ động bỏ qua chống trùng. [ĐÃ XÁC MINH TRONG CODE: src/database/db.py:207–251,332–342, src/evidence/recorder.py:21–78]

## 3. Kiểm chứng

**161 đạt, 0 lỗi, 0 bỏ qua, không có cảnh báo pytest.** Mục 05 có 138 đạt, 1 bỏ qua. Đã thêm 22 ca và thay phụ thuộc ảnh JPEG bị thiếu bằng khung đầu clip `video test.mp4`. Kiểm tra CLI xác minh tệp thật, ba liên kết, trạng thái chờ duyệt, mã băm và bộ đếm. [SỐ LIỆU THỰC NGHIỆM: nhat_ky.txt, kiem_chung.json, tests] [ĐÃ XÁC MINH TRONG CODE: tests/test_main_cli.py:32–79]

Hai phiên cùng chụp xong trước khi tranh khóa tạo một hồ sơ cho cùng biển, hai hồ sơ cho hai biển rời. Bộ thử còn kiểm tra trường hợp mất phản hồi sau commit, khóa ghi thật, SQLite bỏ qua INSERT, và luồng MJPEG phục hồi sau lỗi lưu với đầu vào giả lập. [ĐÃ XÁC MINH TRONG CODE: tests/test_evidence_delivery.py:160–245,275–333] [SỐ LIỆU THỰC NGHIỆM: nhat_ky.txt]

| Lệnh monitor trên dữ liệu mô phỏng | Hồ sơ mới | Ảnh trên đĩa | SHA-256 records khớp | SQLite |
|---|---:|---:|---:|---|
| Ba clip, bỏ 2 khung | 4 + 5 + 6 | 45 | 15/15 | ok |
| Ba clip, bỏ 11 khung | 4 + 5 + 6 | 45 | 15/15 | ok |
| Ảnh tĩnh từ khung đầu video 1 | 4 | 12 | 4/4 | ok |

Phát lại video đầu và xử lý lại ảnh trong DB tương ứng đều bỏ qua 4 hồ sơ trùng, 0 hồ sơ mới. Các lệnh đối chứng cuối chạy từng tiến trình CLI riêng. Lần thử gộp trước đó có lỗi ghi nhật ký do công cụ thử đóng đầu ra Ultralytics giữa các lượt. Hai cách chạy cho cùng số hồ sơ, ảnh và mã băm hợp lệ. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, monitor, db_checks, nhat_ky.txt]

**Chất lượng phát hiện.** Giữ nguyên cả 18 dòng khi so 9 trường với mục 05. Phiên bản B có TP 13, FP 2, FN 1, TN 2 và F1 0,8966. Ba clip thử tải giữ 9, 5, 12 cảnh báo cùng ID, thời điểm và hộp như mục 05. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, comparison, quality_after, stress]

## 4. Giới hạn

- Hệ tệp và SQLite không có giao dịch nguyên tử chung. Nếu không xác minh được kết quả commit, hệ thống giữ ảnh để đối chiếu và ghi cảnh báo. Trường hợp này có thể làm bộ đếm thấp hơn DB. Nếu mất điện giữa chừng có thể còn tệp tạm hoặc ảnh rời. Chưa có hàng đợi khôi phục sau khởi động lại. [ĐÃ XÁC MINH TRONG CODE: src/evidence/recorder.py:54–78, tests/test_evidence_delivery.py:318–333] [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]
- Nếu ổ đĩa hoặc DB lỗi kéo dài đến khi biển biến mất, vẫn có thể mất hồ sơ. Chưa thử rút điện hoặc làm đầy thẻ nhớ thật. Việc ghi đồng bộ và chờ khóa có thể làm chậm xử lý. Hai hộp tại độ phân giải khác nhau hoặc hai biển chồng mạnh cần kiểm tra riêng. Các ngưỡng 0,40 và 35% là lựa chọn ban đầu. [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]
- Cả sáu video đều mô phỏng. Đã kiểm tra logic script Pi ở mức bỏ 11 khung trên Windows CPU, 120 khung và 4 sự kiện lưu. Chưa đo hiệu năng Raspberry Pi 4 hay CCTV thực địa. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, monitor.pi_code_windows_smoke] [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]
