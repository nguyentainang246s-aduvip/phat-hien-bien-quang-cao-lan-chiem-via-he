# Mục 23.6 · Sơ đồ tuần tự tạo và xét duyệt hồ sơ cảnh báo

Hình 3.6 theo dõi một cảnh báo từ khi bộ giám sát yêu cầu ghi đến khi người có quyền quyết định trên web. Mã nguồn đối chiếu thuộc phiên bản `fc57e79`. Hình sử dụng chế độ ghi thông thường, có kiểm tra trùng. Các thao tác xét duyệt minh họa một hồ sơ đang chờ duyệt, với phiên đăng nhập hợp lệ trên máy cục bộ. Thời gian giữa lúc tạo và lúc duyệt có thể kéo dài.

## 1. Cách đọc

- Năm đường dọc biểu diễn năm bên tham gia. Các thanh chữ nhật hẹp biểu diễn khoảng thực hiện công việc. Chiều dài thanh không biểu thị số giây.
- Đọc thông điệp từ trên xuống dưới. Mũi tên liền biểu thị yêu cầu, mũi tên đứt biểu thị phản hồi. Mũi tên quay về cùng một đường dọc biểu thị xử lý nội bộ.
- Khung **opt** có điều kiện **[Không trùng]**. Nếu đã có hồ sơ phù hợp, bộ ghi có thể báo đã xử lý ngay mà không tạo bộ ảnh mới. Phần xét duyệt phía dưới áp dụng cho hồ sơ đã có trong danh sách chờ.
- Khung **alt** gồm hai nhánh loại trừ nhau. Cán bộ chọn xác nhận hoặc bác bỏ. Bước lưu quyết định và nhật ký phía dưới chỉ thực hiện khi các kiểm tra thành công. Hình dùng điều kiện trong ngoặc vuông theo quy ước sơ đồ tuần tự.
- “Bộ ghi minh chứng” gộp điều phối ghi và lưu ảnh. “Tầng dữ liệu SQLite” gồm mã Python truy cập dữ liệu và cơ sở dữ liệu SQLite. Mã Python đọc ảnh trên đĩa và tính lại mã băm. “Ứng dụng web” gộp giao diện trình duyệt và máy chủ. “Người xét duyệt” là cán bộ thẩm định hoặc đội trưởng.

## 2. Đối chiếu từng nhóm thông điệp

[ĐÃ XÁC MINH TRONG CODE: main.py:366–400, src/evidence/recorder.py:21–82, src/dashboard/web_app.py:5155–5250, src/database/db.py:405–441]

| Bước | Hành vi của hệ thống | Dẫn chứng |
|---|---|---|
| 1. Phát cảnh báo | Khi thuật toán xác nhận dấu hiệu và có yêu cầu ghi mới, chương trình chuyển kết quả, khung gốc và khung có vùng quan tâm cho bộ ghi. Trình phát web kiểm tra lại phiên trước khi ghi. | [Giám sát](../../main.py#L366), [xử lý trên web](../../src/dashboard/web_app.py#L4424) |
| 2. Kiểm tra trùng | Bộ ghi kiểm tra trước khi mã hóa ảnh. Nếu trùng, thao tác có thể hoàn tất mà không tăng số hồ sơ mới. | [Kiểm tra ban đầu](../../src/evidence/recorder.py#L21), [đối chiếu hồ sơ](../../src/database/db.py#L355) |
| 3. Lưu minh chứng | Cấu hình hiện tại tạo ảnh gốc, ảnh cắt và ảnh toàn cảnh có chú thích. Mỗi tệp JPEG được tính SHA-256. Các tệp tạm được chuyển sang đích khi đủ bộ. | [Cấu hình](../../configs/settings.yaml#L103), [lưu bộ ảnh](../../src/evidence/saver.py#L77), [ảnh gốc và ảnh cắt](../../src/evidence/saver.py#L138), [ảnh chú thích](../../src/evidence/saver.py#L188) |
| 4. Tạo hồ sơ | Bộ ghi chuyển đường dẫn, mã băm và thông tin sự kiện cho tầng dữ liệu. Ở chế độ khử trùng, chương trình kiểm tra lần nữa trong giao dịch ghi. Hồ sơ mới mặc định chờ duyệt. | [Thông tin ghi](../../src/evidence/recorder.py#L56), [trạng thái mặc định](../../src/database/db.py#L146), [kiểm tra và ghi](../../src/database/db.py#L283) |
| 5. Trả kết quả ghi | Tầng dữ liệu trả mã hồ sơ khi chèn thành công. Bộ ghi trả kết quả xử lý cho luồng giám sát. Nếu lần ghi thất bại, bộ xác minh cho phép thử lại khi đủ điều kiện. | [Kết quả ghi](../../src/evidence/recorder.py#L39), [phản hồi](../../main.py#L392), [điều kiện thử lại](../../src/tracking/verifier.py#L222) |
| 6. Xem hồ sơ | Web tải danh sách, chuyển đường dẫn thành địa chỉ ảnh và cung cấp ảnh khi trình duyệt yêu cầu. Khối mở hồ sơ gộp cả quá trình tải danh sách và chọn hồ sơ. | [Giao diện](../../src/dashboard/review.js#L83), [dữ liệu hồ sơ](../../src/dashboard/web_app.py#L4606), [cung cấp ảnh](../../src/dashboard/web_app.py#L4736) |
| 7. Gửi quyết định | Giao diện gửi trạng thái đích, trạng thái đang thấy và lý do nếu có. Máy chủ kiểm tra truy cập cục bộ, vai trò, hồ sơ và phép chuyển trạng thái. Tên người duyệt lấy từ phiên. | [Yêu cầu của trình duyệt](../../src/dashboard/review.js#L272), [kiểm tra quyền](../../src/dashboard/web_app.py#L5155), [trạng thái cho phép](../../src/dashboard/web_app.py#L141), [người duyệt](../../src/dashboard/web_app.py#L5194) |
| 8a. Xác nhận | Trong giao dịch, tầng dữ liệu đọc lại hồ sơ và kiểm tra SHA-256 cho các lớp ảnh đã đăng ký. Khi thiếu ảnh hoặc mã băm không khớp, thao tác xác nhận bị từ chối. | [Kiểm tra ảnh](../../src/database/db.py#L313), [kiểm tra trong giao dịch](../../src/database/db.py#L413) |
| 8b. Bác bỏ | Máy chủ yêu cầu lý do dài từ 1 đến 300 ký tự sau khi bỏ khoảng trắng ở hai đầu. Người có quyền vẫn có thể bác bỏ khi minh chứng thiếu, kèm lý do. | [Kiểm tra lý do](../../src/dashboard/web_app.py#L5203), [giới hạn](../../src/database/db.py#L26), [kiểm thử](../../tests/test_dashboard_review.py#L365) |
| 9. Lưu quyết định và thông báo | Trạng thái hồ sơ và nhật ký thay đổi được ghi trong cùng giao dịch. Khi thành công, web thông báo và tải lại dữ liệu. | [Cập nhật và ghi nhật ký](../../src/database/db.py#L425), [ghi bằng cùng kết nối](../../src/database/db.py#L678), [kết quả trên web](../../src/dashboard/review.js#L276) |

## 3. Các tình huống ngoại lệ

[SỐ LIỆU THỰC NGHIỆM: artifacts/runs/seq236/pytest.xml] 154 kiểm thử đạt trong 5 tệp, 0 thất bại, 0 lỗi và 0 bỏ qua. Đây là nhóm kiểm thử phần mềm, bao gồm các tình huống dưới đây.

| Tình huống | Kết quả mong đợi đã được kiểm thử | Kiểm thử |
|---|---|---|
| Hai tiến trình cùng ghi | Chương trình đối chiếu lại dưới khóa ghi SQLite. Nếu phiên khác đã tạo cùng hồ sơ, bộ ghi dọn bộ ảnh thừa của lần ghi sau. | [Ghi đồng thời](../../tests/test_evidence_delivery.py#L318), [xử lý ảnh thừa](../../src/evidence/recorder.py#L47) |
| Quản trị viên xét duyệt | Máy chủ trả 403 khi tài khoản quản trị yêu cầu xác nhận. | [Phân quyền](../../tests/test_dashboard_review.py#L426) |
| Lý do bác bỏ trống hoặc quá dài | Máy chủ trả 400. Hồ sơ và nhật ký giữ nguyên. | [Kiểm tra lý do](../../tests/test_dashboard_review.py#L271) |
| Màn hình cũ gửi quyết định sau người khác | Máy chủ trả 409. Quyết định đã ghi không bị ghi đè. | [Màn hình cũ](../../tests/test_dashboard_review.py#L290), [hai người duyệt đồng thời](../../tests/test_dashboard_review.py#L382) |
| Ảnh mất hoặc bị thay đổi sau khi xem | Máy chủ trả 422 khi xác nhận. Trạng thái và nhật ký cũ được giữ nguyên. | [Đối chiếu lại ba lớp ảnh](../../tests/test_dashboard_review.py#L344) |
| Ghi nhật ký thất bại | Máy chủ trả 500. Giao dịch cập nhật quyết định được hoàn tác. | [Lỗi nhật ký](../../tests/test_dashboard_review.py#L318) |

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Lưu tệp ảnh và chèn hồ sơ thuộc hai cơ chế lưu trữ khác nhau. Tính nguyên tử của giao dịch xét duyệt chỉ bao gồm cập nhật trạng thái và nhật ký. Nếu mất phản hồi khi ghi hồ sơ, [mã xử lý đối chiếu lại](../../src/evidence/recorder.py#L69) trước khi quyết định giữ hay xóa ảnh. Kết quả thử nghiệm phần mềm chưa chứng minh khả năng phục hồi sau mọi tình huống mất điện trên thiết bị biên.

## 4. Năm câu hỏi khi bảo vệ

**1. Vì sao AI đã xác nhận mà người dùng vẫn thấy hồ sơ chờ duyệt?**

AI xác nhận dấu hiệu theo các điều kiện ở Hình 3.4. Hồ sơ mới có trạng thái chờ duyệt để cán bộ kiểm tra lại ảnh và bối cảnh. Quyết định của cán bộ được lưu cùng danh tính và thời gian xét duyệt.

**2. Vì sao kiểm tra trùng hai lần?**

Lần đầu tránh mã hóa ba ảnh nếu đã có hồ sơ. Trong thời gian lưu ảnh, một phiên khác có thể ghi cùng sự kiện. Lần kiểm tra trong giao dịch SQLite xử lý trường hợp hai phiên cùng ghi.

**3. Vì sao cần kiểm tra ảnh lần nữa khi cán bộ đã xem?**

Tệp có thể bị xóa hoặc thay đổi sau khi hiển thị. Khi xác nhận, hệ thống đọc lại các tệp đã đăng ký và đối chiếu mã băm. Nếu phát hiện sai khác, máy chủ từ chối xác nhận và giao diện báo lỗi.

**4. Nếu hai cán bộ cùng duyệt thì quyết định nào được lưu?**

Với hai yêu cầu cùng dựa trên trạng thái chờ duyệt, quyết định hợp lệ ghi thành công trước làm thay đổi trạng thái. Yêu cầu sau gặp xung đột. Người thứ hai cần tải lại hồ sơ. Kiểm thử đồng thời xác nhận chỉ có một quyết định và một bản ghi nhật ký.

**5. Nếu ghi trạng thái thành công nhưng ghi nhật ký thất bại thì sao?**

Hai thao tác dùng chung giao dịch. Nếu không ghi được nhật ký, SQLite hoàn tác cập nhật trạng thái. Giao diện nhận thông báo lỗi thay vì thông báo đã lưu.

## 5. Chạy lại kiểm thử

Chạy tại thư mục gốc của dự án bằng PowerShell.

```powershell
.venv-demo/Scripts/python.exe -B -X utf8 -m pytest -q tests/test_evidence_saver.py tests/test_evidence_delivery.py tests/test_database.py tests/test_dashboard_review.py tests/test_stream_lifecycle.py --tb=short
```

Mở [tệp Draw.io](So_do_tuan_tu.drawio) để chỉnh sửa, dùng [SVG](So_do_tuan_tu.svg) để chèn vào báo cáo hoặc dùng [bản Word](Thuyet_minh_So_do_tuan_tu.docx) đã có chú thích. Các đường dẫn tới mã nguồn tính từ thư mục `So_do_khoi/23.6_So_do_tuan_tu`.

