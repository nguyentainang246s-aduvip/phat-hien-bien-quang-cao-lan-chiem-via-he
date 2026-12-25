# Mục 23.3 · Lưu đồ thuật toán xử lý video

**Hình 3.3** theo vòng lặp giám sát camera hoặc tệp video trong phiên bản `fc57e79`. Hình giả định cấu hình ban đầu hợp lệ. Các khối chữ nhật biểu diễn thao tác, hình thoi biểu diễn điều kiện. **Đ** là đúng, **S** là sai. Mũi tên ngoài cùng bên trái đưa vòng lặp về bước đọc khung tiếp theo. Đường ngoài cùng bên phải dẫn đến bước giải phóng tài nguyên.

## Đọc sáu điều kiện

| Điều kiện | Nhánh Đ | Nhánh S | Dẫn chứng |
|---|---|---|---|
| Có khung hình? | Kiểm tra tính liên tục của nguồn. | Xét xem có thể chờ tiếp hay phải dừng. | [Đọc khung](../../main.py#L304) |
| Chờ tiếp? | Nguồn đang chờ khung mới hoặc đang kết nối lại và người dùng chưa yêu cầu dừng. Quay lại bước đọc. | Hết tệp khi không lặp, lỗi nguồn kết thúc phiên hoặc người dùng dừng trong lúc chờ. Giải phóng tài nguyên. | [Trạng thái chờ](../../src/camera/stream_reader.py#L66), [xử lý khi thiếu khung](../../main.py#L306) |
| Gián đoạn hoặc lặp video? | Xóa trạng thái bám vết, xác minh và kết quả hiển thị cũ. Khởi động lại nhịp suy luận. | Giữ chuỗi theo dõi hiện tại. | [Gián đoạn camera](../../src/camera/stream_reader.py#L191), [lặp tệp](../../src/camera/stream_reader.py#L218), [đặt lại chuỗi](../../main.py#L332) |
| Đến lượt suy luận? | Phát hiện biển, bám vết rồi kiểm tra dấu hiệu lấn chiếm. | Vẽ lại kết quả gần nhất trên khung hiện tại. Không thêm quan sát cho bộ xác minh. | [Chọn khung](../../main.py#L356), [vẽ lại](../../main.py#L423) |
| Có cảnh báo mới? | Xử lý từng cảnh báo đủ điều kiện ghi. Kiểm tra trùng, lưu minh chứng, ghi hồ sơ và phản hồi kết quả cho bộ xác minh. | Cập nhật khung hình kể cả khi không phát hiện biển hoặc biển chưa đủ điều kiện. | [Duyệt từng đối tượng](../../main.py#L377), [điều kiện ghi](../../main.py#L387), [bộ ghi](../../src/evidence/recorder.py#L21) |
| Dừng giám sát? | Đã đạt giới hạn khung hoặc người dùng yêu cầu dừng. Giải phóng tài nguyên và tổng kết. | Đọc khung tiếp theo. | [Giới hạn khung và phím dừng](../../main.py#L442), [giải phóng và tổng kết](../../main.py#L462) |

## Phạm vi và các bước được gộp

- **Khởi tạo.** Hệ thống [chọn ROI theo nguồn](../../main.py#L145), [tạo các bộ xử lý](../../main.py#L158) và [mở nguồn](../../main.py#L268). Khi có khung đầu tiên, hệ thống [kiểm tra độ phân giải và điều chỉnh nhịp xử lý](../../main.py#L341). Nhánh gián đoạn đi tới phép kiểm tra lượt suy luận với bộ đếm đã về 0 nên khung đầu sau khi đặt lại được xử lý ngay.
- **Phát hiện và bám vết.** Hai khối biểu diễn hai nhiệm vụ của [cùng một lượt xử lý](../../src/tracking/tracker.py#L339). [Cấu hình](../../configs/settings.yaml#L17) sử dụng YOLO26n và [ByteTrack](../../configs/settings.yaml#L33). Hệ thống [chuyển kết quả theo dõi và mốc thời gian nguồn](../../main.py#L366) sang bộ xác minh. Khối kiểm tra dấu hiệu lấn chiếm gộp [kiểm tra hình học](../../src/violation/checker.py#L67), [chuyển động](../../src/tracking/verifier.py#L348), [thời gian quan sát](../../src/tracking/verifier.py#L164) và [chống lặp](../../src/tracking/verifier.py#L449).
- **Ghi hồ sơ.** Sơ đồ gộp các thao tác theo từng biển trong một khung. Một lượt có thể tạo nhiều yêu cầu ghi. Nếu gặp hồ sơ trùng còn hiệu lực, bộ ghi có thể báo đã xử lý mà không tạo bản ghi mới. Nếu ghi thất bại, [bộ xác minh theo dõi sự kiện chưa lưu](../../src/tracking/verifier.py#L222) và cho phép thử lại sau thời gian chờ khi còn quan sát đủ điều kiện. [Kết quả kết thúc phiên](../../main.py#L490) phản ánh lỗi luồng và sự kiện chưa lưu.
- **Cập nhật khung hình.** Hệ thống vẽ thông tin lên khung, kể cả khi chạy không mở cửa sổ. [Giới hạn khung được kiểm tra trước thao tác hiển thị](../../main.py#L431). [Phím Q hoặc Esc](../../main.py#L449) áp dụng khi có cửa sổ.
- **Phạm vi web.** Hình mô tả chế độ giám sát. Trình phát trên web cũng [chọn khung và xác minh](../../src/dashboard/web_app.py#L4401), nhưng có quy tắc riêng về [phát lại](../../src/dashboard/web_app.py#L4379) và [quyền ghi hồ sơ](../../src/dashboard/web_app.py#L4427). Phiên khách chỉ xem.

## Kiểm chứng nhánh suy luận

[SỐ LIỆU THỰC NGHIỆM: artifacts/runs/flow23/monitor.txt] Chạy trên CPU với ONNX Runtime, tệp `video test.mp4`, ROI tương ứng và cơ sở dữ liệu riêng. Chương trình đã xử lý **10 khung**, thực hiện **4 lượt suy luận** rồi dừng ở giới hạn 10 khung. Nhật ký ghi nhận 0 hồ sơ mới, 0 sự kiện chưa lưu. Đây là phép kiểm tra đường đi của chương trình trên đoạn ngắn.

[ĐÃ XÁC MINH TRONG CODE: main.py:356–369, main.py:423–429] Với bộ đếm khởi đầu từ 0 và bỏ qua hai khung giữa hai lượt, các vị trí suy luận theo thứ tự đọc là **1, 4, 7, 10**. Sáu khung còn lại dùng kết quả trước đó. Các số thứ tự này được suy ra từ quy tắc chọn khung. Nhật ký tổng kết chỉ báo số lượt.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Đoạn 10 khung ở 24 FPS ngắn hơn ngưỡng quan sát 3 giây trong [cấu hình](../../configs/settings.yaml#L44). Không dùng đoạn này để kết luận về tỷ lệ bỏ sót, độ chính xác ngoài đường hoặc hiệu năng Raspberry Pi 4.

[SỐ LIỆU THỰC NGHIỆM: artifacts/runs/flow23/pytest.xml] **213 kiểm thử đạt**, 0 lỗi, 0 thất bại, 0 bỏ qua trong 10 tệp kiểm thử đã chọn. Các tình huống gồm [chờ khung và đặt lại trạng thái](../../tests/test_live_stream.py#L229), [bộ xử lý chậm khi camera vẫn truyền đều](../../tests/test_live_stream.py#L350), [dừng theo giới hạn khung](../../tests/test_main_cli.py#L70), [lỗi lưu và tổng kết phiên](../../tests/test_evidence_delivery.py#L434).

Chạy lại từ thư mục gốc của dự án bằng PowerShell. Nhật ký và báo cáo kiểm thử là tệp cục bộ. Khối dưới đây dùng thư mục riêng để giữ nguyên kết quả đã đo.

```powershell
$py = '.venv-demo/Scripts/python.exe'
$run = Join-Path 'artifacts/runs' ('flow23_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
New-Item -ItemType Directory -Path $run | Out-Null
& $py -B -X utf8 main.py --mode monitor --source "data/videos/video test.mp4" --config configs/roi_video_test_version_b.json --skip-frames 2 --max-frames 10 --headless --db "$run/monitor.db" --evidence-dir "$run/images" | Tee-Object -FilePath "$run/monitor.txt"
& $py -B -X utf8 -m pytest -q tests/test_main_cli.py tests/test_stream_reader.py tests/test_live_stream.py tests/test_video_time.py tests/test_tracker.py tests/test_violation_checker.py tests/test_observation_time.py tests/test_temporal_verifier.py tests/test_evidence_delivery.py tests/test_stream_lifecycle.py --tb=short --junitxml="$run/pytest.xml"
```

## Năm câu hỏi khi bảo vệ

**1. Vì sao nhánh thiếu khung chưa đi ngay đến kết thúc?**

Camera có thể đang chờ dữ liệu hoặc kết nối lại. Hệ thống tiếp tục đọc nếu còn ở trạng thái chờ và chưa có yêu cầu dừng. Khi hết tệp mà không lặp hoặc lỗi nguồn kết thúc phiên, chương trình giải phóng tài nguyên.

**2. Phát lại video có làm cộng dồn thời gian của biển từ lượt trước không?**

Khi phát hiện vòng lặp mới, hệ thống xóa trạng thái theo dõi và xác minh của chuỗi cũ. Bộ đếm tổng kết phiên vẫn được giữ. Việc đối chiếu hồ sơ đã lưu do bộ ghi xử lý riêng.

**3. Vì sao thấy hộp bao trên cả 10 khung mà AI chỉ chạy 4 lần?**

Khung không đến lượt suy luận dùng lại hộp bao gần nhất để hiển thị. Hộp bao có thể chậm so với vật đang di chuyển. Hệ thống không coi kết quả vẽ lại là quan sát mới.

**4. Vì sao sơ đồ không có nhánh “Không phát hiện biển thì bỏ qua”?**

Trên khung suy luận, chương trình vẫn chuyển danh sách theo dõi cho bộ xác minh kể cả khi danh sách rỗng. Bộ xác minh cần cập nhật lịch sử quan sát và xử lý các đối tượng mất dấu. Việc bỏ qua toàn bộ bước này sẽ mô tả sai vòng lặp.

**5. Một cảnh báo mới có luôn tạo đúng một hồ sơ không?**

Bộ ghi kiểm tra trùng trước khi tạo hồ sơ. Nếu ghi thất bại, hệ thống ghi nhận sự kiện chưa lưu và có thể thử lại khi biển tiếp tục thỏa điều kiện. Vì vậy cần phân biệt số cảnh báo với số hồ sơ ghi thành công.

## Tệp sử dụng

Mở [Draw.io](Luu_do_xu_ly_video.drawio) để chỉnh sửa. Chèn [SVG](Luu_do_xu_ly_video.svg) vào báo cáo hoặc dùng [bản Word](Thuyet_minh_Luu_do_xu_ly_video.docx) đã có chú thích riêng. Các liên kết mã nguồn được tính từ thư mục `So_do_khoi/23.3_Luu_do_xu_ly_video`.

