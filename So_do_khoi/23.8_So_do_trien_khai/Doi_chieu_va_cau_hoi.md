# Mục 23.8 · Triển khai hệ thống giám sát vỉa hè

*Hình 4.2. Sơ đồ triển khai hệ thống giám sát vỉa hè*

[Draw.io](So_do_trien_khai.drawio) · [SVG](So_do_trien_khai.svg) · [PNG](So_do_trien_khai.png) · [PDF](So_do_trien_khai.pdf) · [Thuyết minh Word](Thuyet_minh_So_do_trien_khai.docx) · [Thuyết minh PDF](Thuyet_minh_So_do_trien_khai.pdf)

## Cách đọc hình

Khung lớn biểu diễn một máy xử lý. Máy tính là môi trường đã dùng trong đồ án. Raspberry Pi 4 chạy Linux ARM64 là phương án thay thế dự kiến. Khối camera bên ngoài thể hiện kết nối trực tiếp mà mã nguồn hỗ trợ. Đồ án cũng có thể trình diễn bằng video lưu trên máy. Không suy ra từ hình rằng đã lắp camera ngoài đường hoặc đo hiệu năng trên Pi 4.

Các khối bên trong cho biết phần mềm và dữ liệu nằm ở đâu. Mũi tên chỉ hướng trao đổi dữ liệu chính. Mũi tên hai đầu thể hiện có trao đổi theo cả hai chiều. Sơ đồ không mô tả điều kiện rẽ nhánh nên không dùng Đ/S.

- Khi giám sát, người vận hành chọn một nguồn và cấu hình ROI tương ứng. Tiến trình AI nhận luồng camera hoặc đọc một tệp video. Khi có cảnh báo đủ điều kiện, chương trình lưu ảnh rồi ghi thông tin vào SQLite. Mũi tên lưu hồ sơ lược bỏ bước truy vấn chống trùng.
- Khi xét duyệt, trình duyệt gửi yêu cầu đến Dashboard trên cùng máy. Dashboard truy vấn hồ sơ, phục vụ ảnh và ghi quyết định theo quyền của người dùng. Trình duyệt không trực tiếp mở tệp SQLite.
- Khi thử video trên web, quản trị viên có thể tải tệp lên. Dashboard có thể tạo phiên AI riêng để phát kết quả MJPEG. Tải tệp lên không tự chuyển nguồn đang chạy của tiến trình giám sát. Phiên khách xem thử không ghi hồ sơ.

## Đối chiếu mã nguồn

Các liên kết bên dưới trỏ tới cây dự án tại thời điểm đối chiếu với Git HEAD `fc57e79`. Nếu chỉ mở gói ZIP của hình, cần xem các liên kết mã nguồn trong thư mục dự án.

| Thành phần | Căn cứ trong dự án |
|---|---|
| Camera và tệp | [Nhận dạng luồng và mở kết nối RTSP](../../src/camera/stream_reader.py#L32), [đối chiếu ROI với nguồn](../../main.py#L151), [mở nguồn giám sát](../../main.py#L268). RTSP là trường hợp minh họa. Bộ đọc cũng hỗ trợ HTTP và HTTPS. |
| Giám sát AI | [Khởi tạo bộ bám vết và xác minh](../../main.py#L163), [mô hình và chế độ ONNX](../../configs/settings.yaml#L18), [chọn trọng số](../../src/utils/config_loader.py#L148), [ByteTrack](../../src/tracking/tracker.py#L112). |
| Hai tiến trình | [Chọn chế độ khởi chạy](../../main.py#L566), [khởi chạy Dashboard](../../main.py#L499). Để chạy đồng thời, mở hai tiến trình với cùng cấu hình lưu trữ. |
| Lưu hồ sơ | [Đường dẫn mặc định](../../configs/settings.yaml#L102), [chống trùng và ghi ảnh](../../src/evidence/recorder.py#L30), [ghi hồ sơ](../../src/evidence/recorder.py#L60), [ba thư mục ảnh](../../src/evidence/saver.py#L118), [mã băm SHA-256](../../src/evidence/saver.py#L196). |
| SQLite và xét duyệt | [Yêu cầu chế độ WAL và tạo bảng](../../src/database/db.py#L124), [tài khoản và nhật ký](../../src/database/db.py#L195), [đọc hồ sơ](../../src/dashboard/web_app.py#L4615), [phục vụ ảnh](../../src/dashboard/web_app.py#L4749), [ghi quyết định](../../src/dashboard/web_app.py#L5215). |
| Giao tiếp HTTP | [Địa chỉ mặc định của máy chủ](../../src/dashboard/web_app.py#L5360), [cổng mặc định](../../main.py#L588). Địa chỉ 127.0.0.1 trỏ về chính thiết bị đang mở trình duyệt. |
| Video trên web | [Thư mục tải lên](../../src/dashboard/video_upload.py#L12), [quyền quản trị viên](../../src/dashboard/web_app.py#L4992), [bộ bám vết của phiên web](../../src/dashboard/web_app.py#L4363), [điều kiện lưu ảnh](../../src/dashboard/web_app.py#L4687). |
| Raspberry Pi 4 | [Phạm vi và tình trạng đo](../../deploy/pi4/README_PI4.md#L3), [phân biệt phép đo và chạy thử](../../deploy/pi4/README_PI4.md#L62), [dịch vụ giám sát](../../deploy/pi4/surveillance-monitor.service#L11), [dịch vụ Dashboard](../../deploy/pi4/surveillance-dashboard.service#L10), [tham số từng chế độ](../../deploy/pi4/run_pi4.py#L91). |

## Năm câu hỏi bảo vệ

**1. Có cần lắp đồng thời máy tính và Raspberry Pi 4 không?**

Một máy đảm nhiệm xử lý AI, lưu trữ và phục vụ Dashboard. Máy tính đã được dùng để thử nghiệm. Pi 4 là lựa chọn thay thế cần đo riêng về tốc độ xử lý, bộ nhớ, nhiệt độ và độ ổn định khi chạy đồng thời hai tiến trình.

**2. Vì sao có camera trong hình khi phần trình diễn dùng video?**

Hình mô tả cả hai cách cấp dữ liệu mà chương trình hỗ trợ. Với video, em có thể chạy lại cùng tình huống và đối chiếu nhãn. Khả năng xử lý mất mạng, độ trễ và điều kiện thực địa cần kiểm chứng riêng với camera.

**3. Có thể dùng điện thoại vào địa chỉ trên hình không?**

Nếu gõ 127.0.0.1 trên điện thoại, trình duyệt sẽ tìm máy chủ trên chính điện thoại. Cấu hình mặc định phù hợp với trình duyệt trên máy xử lý. Truy cập từ thiết bị khác cần có phương án kết nối riêng và kiểm thử lại quyền truy cập.

**4. Dashboard lấy dữ liệu từ tiến trình giám sát bằng cách nào?**

Hai tiến trình dùng cùng tệp SQLite và thư mục ảnh. SQLite lưu thông tin hồ sơ, đường dẫn ảnh, mã băm và kết quả duyệt. Tệp JPEG nằm trên ổ đĩa. Khi đổi đường dẫn, phải đồng bộ cấu hình của cả hai tiến trình. Chế độ demo của Pi 4 dùng kho riêng theo [cấu hình demo](../../deploy/pi4/run_pi4.py#L96).

**5. Tải video lên có buộc tiến trình giám sát đổi camera không?**

Không. Tệp được đưa vào thư mục video để chọn trên web. Phiên thử AI của Dashboard có bộ bám vết riêng. Nếu chạy thử cùng lúc với giám sát, hai tác vụ có thể tranh chấp CPU và bộ nhớ. Chưa có phép đo tải đồng thời trên Pi 4.

## Kiểm tra trong mục 23.8

Bảy nhóm kiểm thử về cấu hình, duyệt hồ sơ, luồng trực tiếp, triển khai Pi 4, vòng đời phiên phát, bộ đọc nguồn và tải video đã chạy trên máy phát triển với 190 bài đạt, 0 lỗi, 0 bỏ qua. Có thể chạy lại từ thư mục gốc bằng môi trường Python đã cài phụ thuộc của dự án.

```powershell
python -m pytest -q tests/test_configuration.py tests/test_dashboard_review.py tests/test_live_stream.py tests/test_pi4_deployment.py tests/test_stream_lifecycle.py tests/test_stream_reader.py tests/test_video_upload.py
```

