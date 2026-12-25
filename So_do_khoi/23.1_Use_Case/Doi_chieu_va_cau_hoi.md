# Mục 23.1 · Đối chiếu sơ đồ ca sử dụng

**Phiên bản đối chiếu** `fc57e79`. Phạm vi là các ca sử dụng chính trên giao diện web của hệ thống phát hiện biển quảng cáo, biển hiệu đặt dưới đất lấn chiếm vỉa hè. Tác nhân tương tác trực tiếp là người dùng. Camera, mô hình nhận diện và cơ sở dữ liệu sẽ được trình bày ở sơ đồ khối.

## Cách đọc hình

Hình chữ nhật bao quanh 12 ca sử dụng. Đường liền giữa tác nhân và hình elip biểu thị sự tham gia. Tam giác rỗng hướng về tác nhân tổng quát. Đội trưởng được thực hiện các thao tác thẩm định của cán bộ. Quan hệ này mô tả tập quyền trên giao diện, không yêu cầu một tài khoản có hai vai trò.

“Người dùng” biểu diễn các thao tác chung, kể cả truy cập ở chế độ chỉ xem. Cơ sở dữ liệu có ba vai trò tài khoản. Khi xem video AI mà chưa đăng nhập, luồng web không ghi hồ sơ. Sau khi đăng nhập, việc lưu hồ sơ do hệ thống thực hiện khi có cảnh báo mới đủ điều kiện. Đăng nhập là điều kiện để dùng các chức năng có phân quyền trên web. Không cần vẽ lại bước này ở từng ca sử dụng.

## Bảng quyền và vị trí kiểm tra

[ĐÃ XÁC MINH TRONG CODE: src/database/db.py:25, src/dashboard/web_app.py:141–146, 2269–2293, 4907–4946, src/dashboard/review.js:141–155]

| Ca sử dụng | Chỉ xem | Cán bộ thẩm định | Đội trưởng | Quản trị viên | Dẫn chứng |
|---|:---:|:---:|:---:|:---:|---|
| Đăng nhập | Có | Có | Có | Có | [Xác thực tài khoản](../../src/dashboard/web_app.py#L5048) |
| Xem video với AI | Có | Có | Có | Có | [Phát video](../../src/dashboard/web_app.py#L4667), [điều kiện ghi hồ sơ](../../src/dashboard/web_app.py#L4424) |
| Tra cứu hồ sơ | Có | Có | Có | Có | [Lọc theo ngày và trạng thái, tra ảnh](../../src/dashboard/web_app.py#L4606) |
| Xác nhận hồ sơ | — | Có | Có | — | [Phân quyền xét duyệt](../../src/dashboard/web_app.py#L5169), [xác minh ảnh](../../src/database/db.py#L405) |
| Bác bỏ hồ sơ | — | Có | Có | — | [Kiểm tra lý do bác bỏ](../../src/dashboard/web_app.py#L5204) |
| Đánh dấu đã xử lý | — | Có | Có | — | [Trạng thái xuất phát](../../src/dashboard/web_app.py#L141), [nút xử lý](../../src/dashboard/review.js#L146) |
| Mở lại hồ sơ | — | — | Có | — | [Điều kiện hạn chế mở lại](../../src/dashboard/web_app.py#L5183), [trạng thái đích](../../src/dashboard/review.js#L152) |
| Quản lý tài khoản | — | — | — | Có | [Danh sách](../../src/dashboard/web_app.py#L4859), [tạo, khóa và mở khóa tài khoản](../../src/dashboard/web_app.py#L5103) |
| Tải video lên | — | — | — | Có | [Tiếp nhận video và ghi nhật ký](../../src/dashboard/web_app.py#L4992) |
| Lưu vùng ROI | — | — | — | Có | [Kiểm tra quyền lưu](../../src/dashboard/web_app.py#L5252) |
| Xem nhật ký | — | — | Có | Có | [Đọc nhật ký thao tác](../../src/dashboard/web_app.py#L4850) |
| Chạy đánh giá video | — | — | Có | Có | [Khởi chạy đánh giá](../../src/dashboard/web_app.py#L5282) |

Dấu gạch ngang biểu thị không được cấp quyền. Dòng đăng nhập thể hiện khả năng bắt đầu phiên bằng tài khoản hợp lệ. Chế độ chỉ xem không có tài khoản riêng. Bảng phân biệt **lưu ROI** với thao tác vẽ thử trên giao diện, **khởi chạy đánh giá** với xem kết quả đã có. Một số thao tác quản trị và đánh giá còn yêu cầu truy cập cục bộ.

## Câu hỏi có thể gặp khi bảo vệ

**1. Vì sao sơ đồ có bốn hình người trong khi hệ thống có ba vai trò?**

Người dùng là tác nhân tổng quát, đại diện cho các chức năng chung. Ba vai trò có tài khoản là cán bộ thẩm định, đội trưởng và quản trị viên. Khách có thể tra cứu và xem video mà không làm phát sinh hồ sơ từ luồng phát trên web.

**2. Vì sao quản trị viên không được phê duyệt?**

Đồ án tách quyền quản trị kỹ thuật khỏi quyền quyết định hồ sơ. Máy chủ kiểm tra vai trò khi nhận yêu cầu, kể cả khi có người gọi trực tiếp chức năng cập nhật. [Kiểm thử từ chối quản trị viên và kiểm tra quyền mở lại](../../tests/test_dashboard_review.py#L426).

**3. Đội trưởng được mở lại hồ sơ theo quy tắc nào?**

Hồ sơ đã bác bỏ được đưa về chờ duyệt. Hồ sơ đã xử lý được đưa về đã xác nhận. Đội trưởng cũng chịu ràng buộc về trạng thái hợp lệ. [Kiểm thử các chuyển trạng thái bị từ chối](../../tests/test_dashboard_review.py#L253).

**4. Hệ thống tự xử phạt khi AI phát hiện biển hay không?**

AI tạo cảnh báo để người thẩm định kiểm tra. Người có quyền xem xét bằng chứng, xác nhận hoặc bác bỏ và ghi lý do khi bác bỏ. Xác nhận hồ sơ là một bước trong quy trình hỗ trợ ra quyết định. Đồ án không tự ban hành quyết định xử phạt.

**5. Vì sao không nối tất cả chức năng với đăng nhập bằng quan hệ include?**

Người dùng có thể dùng lại phiên hợp lệ cho nhiều thao tác. Hệ thống kiểm tra phiên và quyền tại từng thao tác được bảo vệ. Ca đăng nhập chỉ diễn ra khi cần bắt đầu phiên. [Kiểm tra quyền ở máy chủ](../../src/dashboard/web_app.py#L4907).

## Kiểm tra và sử dụng

Các kiểm thử liên quan đến [xét duyệt](../../tests/test_dashboard_review.py#L426), [tải video](../../tests/test_video_upload.py#L97), [lưu ROI](../../tests/test_roi_source.py#L293) và [vai trò tài khoản](../../tests/test_audit_regressions.py#L606) đã chạy trên phiên bản đối chiếu. Kết quả 128 kiểm thử đạt. Đây là kiểm thử phần mềm, không phải thực nghiệm với camera ngoài đường.

```powershell
.venv-demo/Scripts/python.exe -B -X utf8 -m pytest -q tests/test_dashboard_review.py tests/test_video_upload.py tests/test_roi_source.py tests/test_audit_regressions.py::test_rbac_users_scrypt_auth_and_audit_logs
```

Mở [bản Draw.io](Use_Case.drawio) trong diagrams.net để sửa. Mỗi tác nhân được nhóm cùng nhãn. Đường nối liên kết với nhóm hoặc với hình elip tương ứng. Khi thay đổi sơ đồ, xuất lại SVG trước khi cập nhật hình trong Word. Các bản xuất là tệp độc lập. Số hình 3.1 được đặt trong chú thích Word và có thể đổi theo vị trí trong chương 3.
