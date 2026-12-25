# Mục 23.2 · Sơ đồ khối tổng thể của hệ thống

**Hình 3.2** mô tả luồng nghiệp vụ từ nguồn hình đến khi cán bộ xét duyệt một hồ sơ cảnh báo. Đã đối chiếu với phiên bản `fc57e79` của DATN20224083. Các khối thể hiện chức năng, không quy định số tiến trình hay số thiết bị. Phạm vi là biển quảng cáo, biển hiệu đặt dưới đất trên vỉa hè. Vị trí chân biển được ước lượng trên ảnh.

## Cách đọc hình

Đọc từ hàng trên xuống dưới. Hai mũi tên ở hàng đầu thể hiện hai loại nguồn có thể chọn. Hệ thống tiếp nhận từng nguồn theo cấu hình tương ứng. Hai mũi tên đi ra từ ROI biểu thị nơi sử dụng cùng một cấu hình. Các mũi tên còn lại biểu thị dữ liệu hoặc thao tác được trao đổi giữa các khối.

- Cảnh báo mới đủ điều kiện ghi mới đi đến khối lập hồ sơ. Hình mô tả luồng ghi thông thường. Phiên khách xem video trên web không ghi hồ sơ.
- Hai nhánh lưu trữ thể hiện dữ liệu nằm ở đâu. Chương trình lưu ảnh trước, sau đó ghi thông tin hồ sơ vào SQLite. Hình không mô tả hai tác vụ chạy song song.
- Ứng dụng web gồm giao diện và phần xử lý phía máy chủ. Web đọc ảnh, tra cứu dữ liệu và ghi kết quả xét duyệt. Cán bộ hoặc đội trưởng xem minh chứng rồi gửi quyết định. Hai quan hệ này dùng mũi tên hai chiều.
- Tải video lên, chỉnh vùng ROI, quản lý tài khoản và đánh giá thực nghiệm được trình bày riêng. Hình tập trung vào đường đi của một cảnh báo.

## Bảng đối chiếu với phiên bản đã kiểm tra

| Khối | Căn cứ kỹ thuật | Dẫn chứng trong dự án |
|---|---|---|
| Camera cố định và tệp video | Chế độ giám sát phân biệt nguồn trực tiếp với tệp. Camera trực tiếp yêu cầu cấu hình ROI tường minh. | [Nhận nguồn và chọn ROI](../../main.py#L136), [đọc nguồn](../../src/camera/stream_reader.py#L206) |
| Đọc khung hình | Khung hình được chọn theo nhịp suy luận. Thời gian dùng cho xác minh lấy từ nguồn. Web dùng mốc thời gian video. | [Vòng đọc](../../main.py#L304), [thời gian quan sát](../../main.py#L356), [phát video trên web](../../src/dashboard/web_app.py#L4404) |
| Phát hiện biển | Cấu hình dùng YOLO26n trên CPU, ưu tiên ONNX khi có sẵn. Người vận hành có thể chọn trọng số khác. | [Thiết lập mô hình](../../configs/settings.yaml#L17), [chọn đường dẫn](../../src/utils/config_loader.py#L148), [nạp YOLO](../../src/tracking/tracker.py#L130) |
| Bám vết biển | ByteTrack liên kết các phát hiện. Hệ thống quản lý tiếp mã theo dõi để hạn chế gián đoạn khi biển bị che. | [Cấu hình ByteTrack](../../configs/settings.yaml#L32), [tham số theo dõi](../../src/tracking/tracker.py#L339), [mã theo dõi](../../src/tracking/tracker.py#L431) |
| Vùng vỉa hè (ROI) | ROI cung cấp vị trí tham chiếu để lọc phát hiện và kiểm tra hình học. Cắt ảnh trước khi suy luận chỉ áp dụng khi bật và có ROI phù hợp. | [Ngưỡng theo vị trí](../../src/tracking/tracker.py#L254), [tùy chọn cắt](../../configs/settings.yaml#L59), [tính vùng cắt](../../src/tracking/tracker.py#L328) |
| Kiểm tra dấu hiệu lấn chiếm | Kiểm tra ba điểm đáy và tỷ lệ giao trên diện tích hộp bao. Sau đó xét chuyển động, thời gian quan sát và chống lặp. | [Điểm đáy](../../src/roi/geometry.py#L69), [tỷ lệ và điều kiện](../../src/violation/checker.py#L67), [chuyển động](../../src/tracking/verifier.py#L348), [tích lũy thời gian](../../src/tracking/verifier.py#L164), [chống lặp](../../src/tracking/verifier.py#L449) |
| Lập hồ sơ cảnh báo | Khi có cảnh báo mới, bộ ghi kiểm tra hồ sơ trùng, lưu ảnh và ghi dữ liệu. SQLite kiểm tra trùng lần nữa trong giao dịch nếu bật khử trùng. | [Điều kiện gọi](../../main.py#L387), [bộ ghi](../../src/evidence/recorder.py#L21), [kiểm tra trong giao dịch](../../src/database/db.py#L285) |
| Tệp ảnh minh chứng | Cấu hình hiện tại lưu ảnh gốc, ảnh cắt vùng biển và ảnh toàn cảnh có chú thích. Hệ thống tính SHA-256 trên từng tệp đã mã hóa. | [Cấu hình ảnh](../../configs/settings.yaml#L103), [ảnh gốc mặc định](../../src/evidence/saver.py#L70), [ghi ảnh và tính mã băm](../../src/evidence/saver.py#L138) |
| Cơ sở dữ liệu SQLite | Hồ sơ mới chờ duyệt. Cơ sở dữ liệu lưu thông tin sự kiện, đường dẫn và mã băm của ảnh. | [Cấu trúc bảng](../../src/database/db.py#L131), [trường dữ liệu khi ghi](../../src/evidence/recorder.py#L60) |
| Ứng dụng web | Máy chủ cung cấp hồ sơ và ảnh. Phiên khách chỉ phát video, không tạo hồ sơ mới từ luồng này. | [Tra cứu](../../src/dashboard/web_app.py#L4606), [truy xuất ảnh](../../src/dashboard/web_app.py#L4736), [điều kiện ghi](../../src/dashboard/web_app.py#L4687) |
| Cán bộ thẩm định hoặc đội trưởng | Hai vai trò được xét duyệt. Chỉ đội trưởng được mở lại. Khi chuyển sang đã xác nhận hoặc đã xử lý, hệ thống kiểm tra minh chứng. Thao tác cập nhật được ghi nhật ký. | [Quyền xét duyệt](../../src/dashboard/web_app.py#L5169), [kiểm tra và ghi nhật ký](../../src/database/db.py#L421) |

## Năm câu hỏi khi bảo vệ

**1. Vì sao đã có YOLO26n còn cần ByteTrack?**

YOLO26n cho biết vị trí biển ở từng khung hình. ByteTrack giúp liên kết các lần phát hiện của cùng một biển. Hệ thống cần chuỗi quan sát này để đánh giá chuyển động và thời gian biển xuất hiện trong vùng vỉa hè.

**2. Vì sao ROI nối với cả hai khối?**

Ở bước phát hiện, hệ thống có thể dùng ROI để điều chỉnh ngưỡng theo vị trí hoặc giới hạn vùng ảnh khi bật chế độ cắt. Khi kiểm tra dấu hiệu lấn chiếm, hệ thống đối chiếu chân biển và diện tích hộp bao với đa giác đã vẽ. Tắt cắt ảnh vẫn giữ bước kiểm tra hình học.

**3. Tỷ lệ giao 30% có nghĩa là 30% vỉa hè bị chiếm không?**

Mẫu số là diện tích hộp bao biển trên ảnh. Với cấu hình hiện tại, phần giao phải đạt ít nhất 30% diện tích hộp và ít nhất một trong ba điểm đáy thỏa điều kiện tiếp xúc có dung sai. Phép tính này không cho biết diện tích bị chiếm theo mét vuông. [Ngưỡng cấu hình](../../configs/settings.yaml#L36).

**4. Vì sao đầu ra AI đã đủ điều kiện cảnh báo mà hồ sơ vẫn chờ duyệt?**

Điều kiện cảnh báo phản ánh những gì thuật toán quan sát được. Góc nhìn, che khuất hoặc hình dạng hộp bao có thể làm sai lệch kết quả. Cán bộ xem lại minh chứng trước khi xác nhận hoặc bác bỏ. Hệ thống hỗ trợ ra quyết định và không tự xử phạt.

**5. Vì sao tách ảnh và SQLite? Có thể dựa vào SHA-256 để khẳng định nguồn gốc ảnh không?**

Tệp ảnh cho phép xem lại khung cảnh và chi tiết biển. SQLite lưu thông tin để tìm kiếm, đối chiếu ảnh và theo dõi trạng thái hồ sơ. Mã băm giúp phát hiện sai khác so với giá trị đã lưu. Riêng mã băm cục bộ chưa chứng minh được nguồn gốc và thời điểm chụp.

## Kiểm tra và sử dụng

[SỐ LIỆU THỰC NGHIỆM: kết quả pytest của mục 23.2] Đã chạy 11 tệp kiểm thử liên quan. Kết quả 244 kiểm thử đạt trong 69,14 giây. Phạm vi là kiểm thử phần mềm. Kết quả này không đo độ chính xác nhận diện, tốc độ trên Raspberry Pi 4 hay khả năng chạy liên tục ngoài thực địa.

Chạy tại thư mục gốc của dự án bằng PowerShell.

```powershell
.venv-demo/Scripts/python.exe -B -X utf8 -m pytest -q tests/test_stream_reader.py tests/test_tracker.py tests/test_roi_crop.py tests/test_violation_checker.py tests/test_temporal_verifier.py tests/test_observation_time.py tests/test_evidence_delivery.py tests/test_evidence_saver.py tests/test_database.py tests/test_dashboard_review.py tests/test_roi_source.py --tb=short
```

Mở [tệp Draw.io](So_do_khoi.drawio) để chỉnh sửa. Các khối có dòng mô tả phụ cho phép sửa riêng từng dòng. [SVG](So_do_khoi.svg) giữ chữ dạng vectơ và không gắn số hình. [Bản Word](Thuyet_minh_So_do_khoi.docx) đã có chú thích riêng bên dưới. Khi ghép chương, điều chỉnh số hình và câu dẫn nếu thứ tự thay đổi. Các liên kết tới mã nguồn ở trên dùng đường dẫn tương đối từ thư mục `So_do_khoi/23.2_So_do_khoi_tong_the` của dự án.

