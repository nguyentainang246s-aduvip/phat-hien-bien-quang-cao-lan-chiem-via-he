# Mục 10 — Duyệt cảnh báo trên Web Dashboard

**Kết quả** · Cán bộ có thể xem ảnh gốc, kiểm tra mã băm và quyết định ngay từ thẻ hồ sơ. Khi hai người cùng xem một hồ sơ, máy chủ từ chối yêu cầu nếu trạng thái vừa thay đổi. Cảnh báo AI vẫn cần người thẩm định.

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/review.js:163, src/dashboard/review.js:253, src/dashboard/web_app.py:4739, src/database/db.py:368]

## 1. Giao diện trình diễn

![Hồ sơ trên màn hình laptop 1366 × 768](ho_so.png)

[Trước khi sửa, 1440 × 960](truoc.png) · [Sau khi sửa, 1440 × 960](sau.png) · [Màn hình hẹp 390 × 844](dien_thoai.png) · [Phát lại với lớp phủ AI](video_ai.png)

[SỐ LIỆU THỰC NGHIỆM: kiem_chung.json] Dùng Edge chạy ẩn trên Windows với kết nối ngoài localhost bị chặn. Trang cũ rộng 719 px trong khung 390 px và yêu cầu hai tài nguyên ngoài. Trang mới rộng đúng 390 px. Ở 1366 × 768, mép dưới nút xác nhận đầu tiên nằm ở khoảng 699 px, nhìn thấy ngay khi mở trang.

| Tình huống | Cách Dashboard xử lý | Bằng chứng |
|---|---|---|
| Trình diễn khi mất Internet | Nạp CSS, JavaScript và biểu tượng đi kèm dự án. Cần giữ hai tệp mới bên cạnh `web_app.py`. | [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:3566, src/dashboard/dashboard.css:220] |
| Lọc liên tiếp hoặc mất kết nối | Hủy lượt tải cũ. Khi có lỗi, hiện nút thử lại. Tìm `#3` chỉ lấy hồ sơ số 3 dù có track mang cùng số. | [ĐÃ XÁC MINH TRONG CODE: src/dashboard/review.js:65, src/dashboard/review.js:123] |
| Bác bỏ và chuyển hồ sơ | Bắt buộc chọn lý do trên giao diện. Lỗi gửi giữ nguyên bản nháp. Hủy hay đổi hồ sơ sẽ xóa lý do cũ. | [ĐÃ XÁC MINH TRONG CODE: src/dashboard/review.js:221, src/dashboard/review.js:253] |
| Bấm hai lần hoặc hai người cùng duyệt | Khóa nút khi gửi. Máy chủ kiểm tra trạng thái kỳ vọng và câu UPDATE kiểm tra lại trong SQLite. Nếu khác, trả HTTP 409, yêu cầu làm mới. | [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4739, src/database/db.py:368] |
| Chọn video sau khi tìm trong ROI | Dùng tên tệp thay cho vị trí trong danh sách đã lọc. Bỏ phản hồi của lần chọn cũ. Khi gõ ô tìm kiếm, các phím tắt vẽ và lưu không chạy. | [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:2481, src/dashboard/web_app.py:2506, src/dashboard/web_app.py:2859] |
| Mở và rời tab Video AI | Mở tab chỉ tải danh sách. Chọn video mới bắt đầu phát. Rời tab sẽ bỏ nguồn ảnh và dừng việc hỏi số liệu. Chế độ khách không tạo hồ sơ. | [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:2381, src/dashboard/web_app.py:2903, src/dashboard/web_app.py:3051, src/dashboard/web_app.py:4303] |
| Phân quyền | Bỏ điền sẵn mật khẩu mẫu. Ẩn nút lưu ROI, chạy đánh giá và duyệt hồ sơ theo vai trò. Giữ tài khoản và cơ chế đăng nhập hiện có. | [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:2005, src/dashboard/web_app.py:2181, src/dashboard/review.js:141] |

## 2. Kết quả kiểm tra

[SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, nhat_ky.txt] Bản sao mã nguồn từ `bd187e2`, CSDL SQLite và thư mục ảnh tạm. Tạo 5 hồ sơ từ clip `videotesst2.mp4`, gán trạng thái thử và hai ngày khác nhau để kiểm tra bộ lọc. Mỗi lượt trình duyệt dùng một bản sao riêng. Tên cán bộ trong ảnh là dữ liệu thử.

| Phép thử | Kết quả quan sát |
|---|---|
| Pytest | 9 kiểm thử Dashboard đạt. Toàn bộ dự án đạt 224 kiểm thử trong 46,69 giây, đã bao gồm 9 kiểm thử trên. |
| Edge với Playwright | 13 nhóm thao tác đạt. Gồm quyền khách, cán bộ, đội trưởng, quản trị, kiểm tra ảnh, bộ lọc, xung đột, phiên hết hạn, lỗi tải và lỗi lưu. Không có lỗi JavaScript hay yêu cầu ra Internet trong lượt kiểm tra. |
| Bố cục | 6 kích thước trang hồ sơ từ 320 × 640 đến 1440 × 960. Thử thêm các tab ROI, video, kết quả và quản trị tại 390 × 844. Không có thanh cuộn ngang toàn trang. Bảng dữ liệu rộng cho phép cuộn bên trong. |
| Khách phát AI | Trình phát báo 5 cảnh báo, không ghi mới và không bỏ qua do trùng. CSDL vẫn có 5 hồ sơ ban đầu. |
| Cán bộ phát AI | Chủ động bật **Ghi nhận lại** trên CSDL tạm để thử đường ghi. Lưu 5 hồ sơ mới, không báo lỗi lưu. Kiểm tra SHA-256 ảnh có lớp phủ của #10 khớp, sau đó chuyển từ `pending` sang `confirmed`. |
| Chuyển tab khi đang phát AI | Ở cả hai lượt, API báo `stopped` khi kiểm tra sau 1,3 giây và không có lượt hỏi số liệu mới trong khoảng quan sát. |

Hai phép thử phát AI dùng ONNX Runtime trên CPU, tệp mô phỏng và mức bỏ qua 3 khung. Thông số trên ảnh là số tức thời. Thử đến lúc có cảnh báo rồi chuyển tab. Không dùng các con số này để ước lượng độ chính xác, tốc độ trung bình hay khả năng chạy dài hạn.

## 3. Cách kiểm tra lại

Dùng Python trong môi trường dự án từ thư mục gốc. Chạy kiểm thử toàn bộ trên bản sao để cách ly các tệp mẫu. Các lệnh pytest bên dưới kiểm tra mã Python và hợp đồng giao diện. Kiểm tra trình duyệt là phép thử riêng.

```powershell
python -m pytest tests/test_dashboard_review.py -v
python -m pytest tests/ -v
python main.py --mode dashboard --port 8501 --db data/demo_dashboard.db --evidence-dir artifacts/demo_dashboard
```

1. Mở [Dashboard](http://127.0.0.1:8501). Chọn **Chỉ xem**, vào **Video AI**, chọn bỏ qua 3 khung và chọn `videotesst2.mp4`. Chuyển về **Hồ sơ** sau khi có cảnh báo. Kiểm tra số hồ sơ giữ nguyên.
2. Đăng nhập bằng tài khoản cán bộ. Phát lại cùng clip. Nếu cần kiểm tra trên hồ sơ trùng, chỉ bật **Ghi nhận lại** trong CSDL thử. Mở **Xem hồ sơ chờ duyệt**, bấm ảnh cắt, so ảnh gốc và kiểm tra SHA-256.
3. Mở cùng hồ sơ chờ duyệt ở hai cửa sổ. Xác nhận ở cửa sổ đầu, thử bác bỏ ở cửa sổ còn lại. Hộp thoại phải báo thay đổi và giữ bản nháp. Hủy rồi làm mới. Đối chiếu nhật ký bằng tài khoản đội trưởng.
4. Trong **Vùng ROI**, tìm `videotest6`, chọn kết quả. Tên ở thanh công cụ phải trùng với thẻ đã chọn. Không bấm lưu khi chỉ thử giao diện, vì các tham số CSDL và thư mục ảnh không tách cấu hình ROI.

## 4. Giới hạn cần trình bày

- [ĐÃ XÁC MINH TRONG CODE: src/dashboard/review.js:123, src/database/db.py:253] Tìm kiếm hoạt động trên tối đa 300 hồ sơ mới tải theo bộ lọc. Nên lọc ngày trước. Mỗi lượt hiển thị 12 thẻ. SHA-256 so ảnh có lớp phủ với giá trị lưu trong SQLite, không xác thực độc lập ảnh gốc và ảnh cắt.
- [ĐÃ XÁC MINH TRONG CODE: src/database/db.py:368] Điều kiện ghi đối chiếu trạng thái, không có số phiên bản hồ sơ. Nếu trạng thái thay đổi rồi quay về đúng giá trị ban đầu, phép so sánh này không nhận ra chuỗi thay đổi đó.
- [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Không dùng dữ liệu thật của người dân trong bài trình diễn. Chế độ khách vẫn xem được ảnh. Giữ Dashboard trên máy cục bộ, không công khai tài khoản mẫu. Chưa đo trên điện thoại vật lý, Pi 4 hoặc CCTV hiện trường. Chưa thực hiện phép thử liên tục 24 giờ.
