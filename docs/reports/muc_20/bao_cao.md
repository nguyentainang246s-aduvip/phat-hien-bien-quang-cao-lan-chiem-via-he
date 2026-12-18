# Mục 20 – Kiểm toán kỹ thuật trước bảo vệ

**DATN20224083 · v2.0 · Kiểm toán ngày 17/12/2026 tại `fa45fa2` · Cập nhật 20.7 ngày 18/12/2026**

### Mục 20.7 – Đã sửa lỗi 10 về FPS trung bình toàn phiên

**Kết quả đối chứng.** Đồng hồ giả lập bắt đầu ở 0 giây, trả khung tại các mốc 0,05 / 0,15 / 0,25 / 1,25 giây. CLI cũ in **8,7 FPS**. Sau sửa, CLI báo đúng **4 / 1,25 = 3,2 FPS** xử lý và **2 / 1,25 = 1,6 Hz** suy luận. Phép thử độc lập ở bản kiểm toán gốc chỉ tính ba khoảng giữa bốn mốc. Khi đó 3 / 1,2 = 2,50 khoảng/giây, còn EMA cuối là 8,65 FPS. [SỐ LIỆU THỰC NGHIỆM: [trước sửa](ket_qua_truoc_20_7.json), [sau sửa](ket_qua_dong_ho_20_7.json)] [ĐÃ XÁC MINH TRONG CODE: tests/test_video_time.py:177–207, docs/reports/muc_20/check.py:316–324]

**Đo trên clip AI 01.** Chạy ONNX trên CPU, `--edge-roi --headless`, bỏ 11 khung giữa hai lượt AI. Mỗi lượt đọc đủ 240 khung, gọi AI 20 lần, tạo 4 hồ sơ chờ duyệt và 12 JPEG. Kiểm tra lại 4/4 mã SHA-256 ảnh toàn cảnh đều khớp ở từng lượt. [SỐ LIỆU THỰC NGHIỆM: [ket_qua_20_7.json](ket_qua_20_7.json), trường `monitor`] [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_20/check_rates.py:24–57]

| Nhịp phát | FPS nguồn | Thời gian vòng xử lý | Khung/giây thực | Lượt AI/giây thực |
|---|---:|---:|---:|---:|
| Đồng bộ `--sync-fps` | 24 | 10,639965 s | 22,556 | 1,880 |
| Không khóa `--no-sync` | 24 | 1,980847 s | 121,160 | 10,097 |

**Cách trình bày khi bảo vệ.** Clip dài 10 giây nên mật độ lấy mẫu của cả hai lượt là 2 mẫu trên mỗi giây **nội dung**. Thời gian chờ phát và chi phí xử lý làm thay đổi số lượt AI trên mỗi giây **thực**. Dùng số đo đồng bộ khi trình diễn. Dùng số đo không khóa nhịp để mô tả thông lượng đọc và xử lý tệp ở cấu hình đã chọn. [ĐÃ XÁC MINH TRONG CODE: main.py:68–76,270–278,299–359,440–480]

**Quy ước đo**

- Đếm số khung đọc thành công, gồm cả khung không gọi AI. Một lượt AI ứng với một lần `tracker.track` trả về, kể cả khi không tìm thấy biển. Việc thử lại trong nội bộ tracker vẫn tính là một lượt. Chia cả hai số đếm cho cùng khoảng thời gian thực. Nếu chưa có thời gian hợp lệ thì trả tốc độ 0. Chỉ dùng EMA để hiển thị diễn biến gần nhất. [ĐÃ XÁC MINH TRONG CODE: src/utils/fps_tracker.py:6–41, src/utils/visualizer.py:7–11, src/tracking/tracker.py:356–366]
- CLI đo từ trước lần đọc đầu đến lúc rời vòng lặp, gồm chờ khung, xử lý, lưu hồ sơ và chờ phát nếu có. Loại thời gian dựng pipeline trước vòng lặp và đóng tài nguyên sau đó. Khi lặp video hoặc nối lại camera, bộ đếm toàn phiên vẫn tiếp tục. FPS nguồn là giá trị danh định gần nhất. Dấu `~` hoặc chữ “ước lượng” chỉ giá trị thay thế. [ĐÃ XÁC MINH TRONG CODE: main.py:299–336,352–359,440–480, src/camera/stream_reader.py:70–76,91–93,139–147]
- Dashboard cập nhật sau khi gửi JPEG, gồm thời gian chờ ghi vào kết nối. `current_frame` là vị trí trong tệp. `frames_processed` là tổng khung đã đọc trong phiên. Trường `fps` cũ giữ EMA để tương thích, giao diện lấy `source_fps`, `processing_fps` và `inference_hz`. Báo cáo cũ dùng số ước tính được ghi rõ trên giao diện. [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:3217–3224,3579–3583,3624–3626,4154–4185,4313–4344]
- Benchmark loại phần khởi động, chạy AI trên từng khung và không ghi hồ sơ. Cờ `is_realtime_ready` hiện so sánh trung bình phiên với FPS danh định đã biết thay cho ngưỡng cố định 15 FPS. Cờ này không đánh giá khả năng duy trì tải dài hạn. Bộ đánh giá và thử tải tính cả lần AI đầu vào thông lượng. Tần suất AI lấy từ bộ đếm thực. Tốc độ gộp mỗi lượt đánh giá bằng tổng khung chia tổng thời gian của các clip. [ĐÃ XÁC MINH TRONG CODE: src/evaluation/benchmark.py:209–225,278–285,312–319,440–446, src/evaluation/evaluate_videos.py:327–343,586–601,651–657, src/evaluation/stress_test_synthetic.py:108–129,167–173,220–223]

**Kiểm tra đường xuất báo cáo.** Benchmark đếm 12 khung và 12 lượt AI sau khởi động. Với skip 2, mỗi clip trong nhóm ba clip thử tải và ba clip có nhãn ghi nhận 240 khung, 80 lượt AI. Mỗi lượt đánh giá ba clip có nhãn ghi nhận 720 khung, 240 lượt AI. Ba lượt dùng lại cùng dữ liệu, tắt ghi ảnh crop. Đã đọc lại JSON, đối chiếu công thức và kiểm tra nhãn trong Markdown xuất tạm. [SỐ LIỆU THỰC NGHIỆM: [ket_qua_20_7.json](ket_qua_20_7.json), trường `reports_skip_2_benchmark_skip_0`] [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_20/check_rates.py:60–101]

**Kiểm thử hồi quy.** [SỐ LIỆU THỰC NGHIỆM: [pytest_20_7.txt](pytest_20_7.txt)] **518 bài đạt trong 94,77 giây**, gồm `tests/` và các bộ mục 14–17. Dùng Python 3.12.16 của Codex với thư viện trong `.venv` do trình thông dịch gốc của môi trường ảo không khả dụng. Tái hiện ở thư mục gốc bằng Python có đủ thư viện dự án.

```powershell
python -B -m pytest -q tests/test_video_time.py tests/test_live_stream.py tests/test_stream_lifecycle.py tests/test_benchmark.py tests/test_roi_crop.py
python -B docs/reports/muc_20/check_rates.py --reports --out docs/reports/muc_20/kiem_tra_lai_20_7.json
```

**Giới hạn.** [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Mỗi chế độ CLI đo một lượt trên CPU Windows x64 với clip mô phỏng. Kết quả phụ thuộc tải máy. Kiểm tra giao diện dùng JavaScript với DOM giả lập. Chưa đo trình duyệt thật, RTSP thực địa, Raspberry Pi 4 hoặc tải 24 giờ. Các mục 20.1–20.7 đã xử lý đủ 10 phát hiện trong danh sách kiểm toán ban đầu. Phạm vi kết luận giới hạn ở các kịch bản đã kiểm tra.

### Mục 20.6 – Đã sửa lỗi 09 khi khởi tạo và đóng luồng AI trên Dashboard

**Kết quả.** Khi giả lập lỗi dựng tracker, máy chủ trả HTTP `503`, giải phóng đối tượng đọc video và xóa phiên hoạt động. Trước sửa, máy chủ đã trả `200` rồi để lại một phiên báo đang phát. [SỐ LIỆU THỰC NGHIỆM: [trước sửa](ket_qua_truoc_20_6.json), [sau sửa](ket_qua_20_6.json), trường `probe`]

| Ca kiểm tra | HTTP | Hành vi đã kiểm tra |
|---|---|---|
| Tệp không tồn tại hoặc tên không hợp lệ | 404 | Dừng trước khi mở video |
| Máy khách có quyền ghi nhưng ROI không khớp | 422 | Không tạo hồ sơ. Khách chỉ xem vẫn có thể phát toàn khung |
| Lỗi mở video, dựng tracker, suy luận hoặc mã hóa JPEG đầu tiên | 503 | Không gửi 200, dọn phiên và gọi `release()` nếu đã có đối tượng đọc |
| Yêu cầu cũ bị thay trong khi khởi tạo | 409 | Yêu cầu cũ kết thúc và giữ nguyên phiên mới |
| Đã có JPEG đầu tiên | 200 | Chỉ công bố `streaming` khi đã ghi ảnh đầu vào kết nối và gọi `flush()` thành công |
| Lỗi sau khi đã mở luồng | Giữ mã đã gửi | Dừng luồng, cập nhật trạng thái, không gửi thêm mã HTTP trên kết nối cũ |

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4064–4137,4162–4196,4262–4325] [ĐÃ XÁC MINH TRONG CODE: tests/test_stream_lifecycle.py:51–199, tests/test_roi_source.py:143–155]

**Hai tab cùng xem một video.** Mỗi tab dùng mã phiên riêng. Máy chủ kiểm tra yêu cầu nào đang sở hữu phiên trước khi ghi hồ sơ, cập nhật số liệu hoặc dọn phiên. Với mã tab hợp lệ, khi không có phiên tương ứng, máy chủ không lấy số liệu của tab khác theo tên video. Để giao diện kịp đọc lỗi sau khi luồng đóng, bộ nhớ tạm chỉ lưu kết quả cuối của tối đa 64 tab. Kết quả này hết hiệu lực sau 30 giây và được dọn khi tra cứu hoặc thay thế. Mã này dùng để phân biệt luồng phát, quyền ghi hồ sơ vẫn theo tài khoản đăng nhập. [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:3912–3991,4172–4196,4420–4463]

**Thử HTTP cục bộ.** Hai máy khách chỉ xem cùng mở cảnh 01, cùng token 17, khác mã tab. Kết nối thứ nhất bật cắt ROI. Khi giả lập lỗi tracker ở kết nối thứ hai, máy chủ trả `503` và kết nối thứ nhất vẫn nhận JPEG. Mở lại kết nối thứ hai ở chế độ toàn khung trả `200`. Hai kết nối báo đúng hai lựa chọn cắt. Sau khi đóng kết nối thứ hai, kết nối thứ nhất tiếp tục phát. Sau khi đóng cả hai, số phiên hoạt động bằng 0. Hai lượt thử cho kết quả giống nhau. [SỐ LIỆU THỰC NGHIỆM: [ket_qua_20_6.json](ket_qua_20_6.json), trường `http`] [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_20/check_stream.py:20–81]

**Kiểm thử hồi quy.** [SỐ LIỆU THỰC NGHIỆM: [pytest_20_6.txt](pytest_20_6.txt)] **507 bài đạt trong 99,76 giây**, gồm `tests/` và các bộ mục 14–17. Trong [25 ca mới](../../../tests/test_stream_lifecycle.py), 24 ca phía máy chủ kiểm tra cả lỗi đầu vào, khởi tạo, ghi kết nối, đóng luồng và thay phiên. Ca JavaScript kiểm tra chuyển trạng thái khởi tạo, phát và dừng, hiển thị thông báo lỗi và bỏ qua phản hồi muộn của phiên cũ. [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:3021–3086,3190–3236, tests/test_stream_lifecycle.py:242–295]

**Tái hiện.** Chạy từ gốc dự án với môi trường đã cài phụ thuộc, mô hình và video đi kèm. Lệnh đầu mở máy chủ tạm trên `127.0.0.1`, chọn cổng trống và đóng sau khi thử. Chọn đường dẫn JSON mới. Cần Node.js để chạy ca JavaScript trong pytest. [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_20/check_stream.py:82–105, tests/test_stream_lifecycle.py:242–252]

```powershell
python -B docs/reports/muc_20/check_stream.py --out docs/reports/muc_20/kiem_tra_lai_20_6.json
$bt = Join-Path $env:TEMP ("datn-" + [guid]::NewGuid().ToString("N"))
python -B -m pytest -q -p no:cacheprovider --basetemp $bt tests/ docs/reports/muc_14/test_stage14.py docs/reports/muc_15/test_soak.py docs/reports/muc_16/test_edge_eval.py docs/reports/muc_17/test_stage17.py --tb=short
```

**Giới hạn.** [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Thử HTTP dùng kết nối thật trên máy Windows với ONNX CPU và video AI. Kiểm tra giao diện dùng Node.js với DOM giả lập. Chưa thử trình duyệt thật, Raspberry Pi 4, mạng ngoài máy hoặc chạy dài ngày. Khối dọn dẹp xử lý khi lệnh trả về hoặc phát sinh lỗi. Nếu thư viện xử lý video hoặc mô hình bị kẹt vô thời hạn, mục này chưa có cơ chế buộc dừng thư viện. Máy thử dùng Python 3.12.16 của Codex và thư viện từ `.venv` vì đường dẫn trình thông dịch gốc của môi trường ảo không còn hoạt động. Các số dòng ở mục trước ứng với phiên bản lúc kiểm tra.

### Mục 20.5 – Đã sửa lỗi 08 khi dời biển trong cùng ROI

**Quy tắc áp dụng cho bản trình diễn.** Một biển được đặt lại ở vị trí khác có thể tạo một hồ sơ mới chờ duyệt dù bộ bám vết vẫn giữ nguyên ID. Hệ thống yêu cầu có chuyển động được quan sát, có vị trí dừng khác biệt và đủ thời gian xác nhận lại. Người duyệt quyết định cách xử lý từng hồ sơ. [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:187–218,379–446, src/database/db.py:319–346]

**Đối chứng cùng quỹ đạo.** Dùng hộp rộng 100 px dịch ngang 300 px trong cùng ROI, lấy 8 mẫu/giây trong 80 giây. Hai lượt chỉ khác việc đổi ID sau khi biển tới B. [SỐ LIỆU THỰC NGHIỆM: [trước sửa](ket_qua_truoc_20_5.json), [sau sửa](ket_qua_20_5.json)] [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_20/check.py:248–251,297–312]

| Trường hợp | Trước 20.5 | Sau 20.5 |
|---|---|---|
| Giữ ID 7 từ A đến B | Chỉ báo tại A lúc 3 giây | Báo ở A lúc 3 giây và B lúc 12,875 giây |
| Đổi ID 7 sang 8 ở B | Báo ở A lúc 3 giây và B lúc 12,25 giây | Giữ nguyên hai cảnh báo |
| Giữ ID 7, sau đó quay về A sau thời gian chống trùng | Chỉ lưu A, 3 ảnh | Lưu A và B, 6 ảnh. SQLite chặn lần ghi lại A lúc 72,875 giây |

Chênh lệch 0,625 giây ở B xuất hiện vì ID 7 còn lịch sử chuyển động trong cửa sổ trượt. ID 8 bắt đầu với lịch sử trống. Trong phép thử A → B → A, chương trình tạo hai hồ sơ `pending`, kiểm tra thành công SHA-256 của cả sáu ảnh và không còn sự kiện chưa giao. Đây là quỹ đạo mô phỏng đi qua bộ kiểm tra không gian, thời gian, bộ ghi JPEG và SQLite. [SỐ LIỆU THỰC NGHIỆM: [ket_qua_20_5.json](ket_qua_20_5.json), các trường `same_id`, `new_id`, `sqlite`] [ĐÃ XÁC MINH TRONG CODE: src/tracking/motion_filter.py:94–142, docs/reports/muc_20/check_relocation.py:39–68]

**Cơ chế chống báo lặp**

- Sau khi ghi thành công hoặc xác nhận đã có hồ sơ, bộ xác nhận lưu tọa độ hộp làm mốc. Một lần ghi lỗi không đổi mốc này. Hộp dự đoán khi bị che hoặc mẫu lặp cùng thời điểm không mở lần xét mới. [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:221–243,304–325, src/evidence/recorder.py:20–52]
- Sau chuyển động, tâm hộp phải vượt bán kính chống trùng và hai hộp phải khác nhau theo `same_sign_box`. Với hai hộp rộng 100 px, bán kính mặc định là 45 px. Chuỗi quan sát ở chỗ mới cần tích lại 3 giây, đạt yêu cầu về mật độ, độ tin cậy và đứng yên. Nếu vị trí ứng viên tiếp tục đổi, thời gian tại chỗ trước bị xóa. [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:152–182,187–208,379–446, src/incident.py:4–19, configs/settings.yaml:42–53,97–100]
- Web đếm sự kiện phát ra trong toàn phiên, gồm các lượt phát lại. Thử lưu lại sau lỗi không làm tăng số cảnh báo của cùng sự kiện. Báo cáo thử tải đếm trực tiếp số chuỗi bị chặn ít nhất một lần. Cách tính cũ lấy số ID xác nhận trừ số cảnh báo có thể sai khi một ID tạo nhiều sự kiện. [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:127–130,427–446, src/dashboard/web_app.py:4123–4137,4161–4165,4198, src/evaluation/stress_test_synthetic.py:198–201,225–228,257–260,300–302]

**Đối chiếu với video.** [SỐ LIỆU THỰC NGHIỆM: [trước](ket_qua_truoc_20_5.json), [sau](ket_qua_20_5.json), trường `clips`] Mỗi lượt chạy ONNX trên CPU đọc 3.072 khung của 13 clip AI. Cả 57 cảnh báo trùng khớp từng khung, ID và hộp giữa hai lượt. Sáu clip toàn khung dùng skip 2 gồm 15 cảnh báo trên nhóm có nhãn và 26 trên nhóm thử tải. Bảy clip cắt ROI dùng skip 11 có 16 cảnh báo. Phép so sánh này kiểm tra tính ổn định đầu ra, chưa đo mức tăng độ chính xác ngoài đường.

**Kiểm thử hồi quy.** [SỐ LIỆU THỰC NGHIỆM: [pytest_20_5.txt](pytest_20_5.txt)] **482 bài đạt trong 96,07 giây**. [22 ca mới](../../../tests/test_relocation.py) bao gồm giữ và đổi ID ở 2, 8 và 24 Hz, biên bán kính, che khuất, rung hộp, dừng tạm, trôi chậm, độ tin cậy thấp, chống trùng giữa hai ID, thử lại khi lỗi ghi và đếm cảnh báo Web.

**Tái hiện.** Chạy từ thư mục gốc với tên đầu ra chưa tồn tại. Mỗi bản JSON ghi mã băm tệp `verifier.py` lúc chạy. Thư mục tạm chứa SQLite và ảnh đối chứng. [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_20/check_relocation.py:15–94]

```powershell
python -B docs/reports/muc_20/check_relocation.py --out docs/reports/muc_20/kiem_tra_lai_20_5.json
$bt = Join-Path $env:TEMP ("datn-" + [guid]::NewGuid().ToString("N"))
python -B -m pytest -q -p no:cacheprovider --basetemp $bt tests/ docs/reports/muc_14/test_stage14.py docs/reports/muc_15/test_soak.py docs/reports/muc_16/test_edge_eval.py docs/reports/muc_17/test_stage17.py --tb=short
```

**Giới hạn.** [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Việc dời biển được kiểm bằng hộp giả lập. Một biển dịch quá chậm để kích hoạt bộ lọc chuyển động hoặc chỉ dịch trong bán kính có thể vẫn được coi là cùng vị trí. Khi tắt lọc chuyển động, hệ thống không tự suy ra đổi vị trí trong cùng chuỗi ID. Khoảng cách pixel phụ thuộc góc lắp. Chưa kiểm chứng trên CCTV thực địa, Pi 4 hoặc trình duyệt thật. Máy thử Windows dùng Python 3.12.16 của Codex với thư viện trong `.venv` do trình thông dịch gốc của môi trường ảo không còn hoạt động. Các mục bên dưới giữ số dòng ứng với phiên bản từng lần kiểm tra.

### Mục 20.4 – Đã sửa lỗi 06 và 07 về thời gian video và đọc thiếu khung

**Kết quả đối chứng.** Với cùng một biển đứng yên mô phỏng, cả hai nguồn 4 và 24 FPS đều phát cảnh báo sau 3 giây tính từ lần quan sát đầu. Khi tệp bị cắt và bộ giải mã chỉ đọc được 70 trong 144 khung khai báo, monitor báo số khung thiếu và trả mã thoát `1`. [SỐ LIỆU THỰC NGHIỆM: [trước sửa](ket_qua_truoc_20_4.json), [sau sửa](ket_qua_20_4.json)]

| Ca thử | Trước sửa tại `a6f424b` | Sau sửa 20.4 |
|---|---|---|
| AVI 4 FPS, 24 khung, skip 2 | Đồng hồ 1 giây, tích 0,88 giây, 0 cảnh báo | Đồng hồ 6 giây, tích 5,25 giây, 1 cảnh báo |
| AVI 24 FPS, 144 khung, skip 2 | Đồng hồ 6 giây, tích 5,88 giây, 1 cảnh báo | Giữ nguyên kết quả |
| Bản sao AVI 24 FPS chỉ giữ nửa số byte | CLI báo hết tệp, mã `0`. Bộ đánh giá đã từ chối | CLI báo thiếu khung, mã `1`. Bộ đánh giá tiếp tục từ chối |
| AVI 4 FPS, skip 11 | Chưa đo | Hai lần suy luận cách nhau 3 giây, vượt giới hạn 1,5 giây. Có hướng dẫn giảm skip, 0 cảnh báo vi phạm |

**Vì sao 6 giây chỉ tích 5,25 giây?** Với skip 2, bộ xác nhận nhận mẫu ở khung 1, 4, 7, 10, 13, 16, 19 và 22. Từ khung 1 đến khung 22 là 21 khoảng, mỗi khoảng dài 0,25 giây. Hai khung cuối vẫn được giải mã. Phép thử dùng AVI nền xám và đưa trực tiếp hộp tĩnh vào bộ xác nhận để tách sai số thời gian khỏi độ chính xác nhận diện. [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_20/check.py:248–294,338–374,412–459]

**Hành vi sau sửa**

- Tệp dùng FPS hữu hạn dương, kể cả 4 FPS. Đồng hồ lấy chênh lệch mốc trình chiếu so với khung đầu, cộng một chu kỳ danh định để giữ quy ước đánh số khung từ 1. Nếu mốc thiếu, đứng hoặc lùi, đồng hồ nối tiếp theo FPS đến cuối lượt. Khi FPS không hợp lệ, chương trình cảnh báo và ước lượng 24 FPS. Camera trực tiếp vẫn lấy thời gian nhận khung. [ĐÃ XÁC MINH TRONG CODE: src/camera/video_file.py:12–86,108–116, src/camera/stream_reader.py:70–93,172–229]
- Monitor phân biệt hết tệp, giải mã thiếu và chủ động dừng bằng `--max-frames`, Q hoặc Esc. Tùy chọn `--target-fps` điều chỉnh nhịp phát. Khi phát hiện thiếu khung, cả `--loop` và trình phát AI trên Web đều dừng. Web hiển thị nguyên nhân và số khung đã đọc. [ĐÃ XÁC MINH TRONG CODE: main.py:261–271,294–320,350–358,431–448,468–474, src/dashboard/web_app.py:3187–3230,4084–4097,4228–4249]
- Benchmark đặt lại đồng hồ và bộ đếm sau lượt làm nóng. Bộ đánh giá và phép thử tải lấy số khung thực đọc, ghi thông tin đồng hồ vào `video_timing`. Nếu đọc thiếu khung, phép thử tải dừng trước khi xuất kết quả. [ĐÃ XÁC MINH TRONG CODE: src/evaluation/benchmark.py:173–218,249–255, src/evaluation/evaluate_videos.py:163–183,206–238,421–432, src/evaluation/stress_test_synthetic.py:79–123,166–175,212–217,262–269]

**Kiểm tra trên dữ liệu dự án.** [SỐ LIỆU THỰC NGHIỆM: [ket_qua_20_4.json](ket_qua_20_4.json)] Cả 13 clip mô phỏng 24 FPS giải mã đủ **3.072 khung**. Với từng khung, thời gian sau chuẩn hóa trùng với số thứ tự khung chia cho 24. Đây là phép kiểm tra giải mã và đồng hồ trên 13 clip. Các lượt chạy mô hình gồm cảnh 01 với `--edge-roi` tạo 4 hồ sơ chờ duyệt, 12 ảnh JPEG, 4/4 mã băm ảnh toàn cảnh khớp và ba clip thử tải `videotest4–6` đọc đủ 720 khung, lần lượt ghi nhận 9, 5 và 12 cảnh báo sau chống trùng. Cả ba clip thuộc nhóm thử tải, không dùng tính F1.

**Kiểm thử hồi quy.** [SỐ LIỆU THỰC NGHIỆM: [pytest_20_4.txt](pytest_20_4.txt)] **460 bài đạt trong 98,76 giây**, gồm `tests/` và các bộ mục 14–17. [43 ca mới](../../../tests/test_video_time.py) kiểm tra cả trường hợp thiếu thông tin, mốc thời gian biến đổi, lỗi giải mã, tua lại, chủ động dừng, xử lý Web và giữ nguyên báo cáo thử tải cũ khi đọc lỗi. Máy thử Windows dùng Python 3.12.16 của Codex và thư viện trong `.venv` do đường dẫn trình thông dịch gốc của môi trường ảo không còn hoạt động. Trường `metadata.commit` ghi HEAD trước khi lưu thay đổi 20.4. Các số dòng mục 20.3 trở về trước ứng với phiên bản lúc kiểm tra.

**Tái hiện.** Dùng các clip và ROI đi kèm dự án, chọn tên đầu ra chưa tồn tại. Lệnh chạy đối chứng tạo tệp AVI, SQLite, ảnh và báo cáo thử tải trong thư mục tạm. [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_20/check.py:412–501]

```powershell
python -B docs/reports/muc_20/check.py --video-only --out docs/reports/muc_20/kiem_tra_lai_20_4.json
$bt = Join-Path $env:TEMP ("datn-" + [guid]::NewGuid().ToString("N"))
python -B -m pytest -q -p no:cacheprovider --basetemp $bt tests/ docs/reports/muc_14/test_stage14.py docs/reports/muc_15/test_soak.py docs/reports/muc_16/test_edge_eval.py docs/reports/muc_17/test_stage17.py --tb=short
```

**Giới hạn.** [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Nếu số khung khai báo cao hơn thực tế, chương trình có thể báo thiếu dù tệp còn nguyên. Khi số khung không rõ hoặc thấp hơn số đã đọc, hệ thống cảnh báo chưa xác minh được độ đầy đủ. Web dừng sau một lượt, CLI vẫn cho lặp khi người dùng chủ động chọn `--loop`. Đọc đủ số khung không bảo đảm nội dung từng khung còn nguyên. Lỗi cuối tệp không thu hồi các hồ sơ đã ghi trước đó. Mốc biến đổi được kiểm bằng bộ giải mã giả lập, độ dài khung cuối được ước lượng theo FPS. Chưa thử camera thực địa, Pi 4 hoặc trình duyệt thật.

### Mục 20.3 – Đã sửa lỗi 04 và 05 về nguồn video và vùng vỉa hè

**Kết luận.** Lỗi trước sửa khiến cảnh 01 dùng ROI của cảnh 02 vẫn kết thúc thành công với 0 hồ sơ. Giờ cả hai chế độ monitor từ chối cấu hình đó trước khi mở SQLite. Khi đổi tên mà giữ nguyên nội dung, hai chế độ tự chọn lại đúng vùng và giữ số hồ sơ của từng đối chứng. [SỐ LIỆU THỰC NGHIỆM: [trước sửa](ket_qua.json), [sau sửa](ket_qua_20_3.json), mục `clips`]

| Lượt chạy cảnh 01 trên ONNX CPU, skip 11, không đồng bộ phát | Mã thoát | Tạo DB | Hồ sơ chờ | JPEG | SHA-256 ảnh có lớp phủ khớp |
|---|---:|---|---:|---:|---:|
| Edge, chỉ định ROI 01 | 0 | Có | 4 | 12 | 4 |
| Edge, chỉ định ROI 02 cùng 1280 × 720 | 2 | Không | 0 | 0 | 0 |
| Toàn khung, chỉ định ROI 02 | 2 | Không | 0 | 0 | 0 |
| Đổi tên, toàn khung, chỉ định ROI 01 | 0 | Có | 3 | 9 | 3 |
| Đổi tên, toàn khung, tự chọn | 0 | Có | 3 | 9 | 3 |
| Đổi tên, Edge, tự chọn | 0 | Có | 4 | 12 | 4 |
| Giữ tên, thêm byte vào bản sao, toàn khung, tự chọn | 2 | Không | 0 | 0 | 0 |

[SỐ LIỆU THỰC NGHIỆM: [ket_qua_20_3.json](ket_qua_20_3.json)] CLI và Web chọn đúng tệp, đa giác và mã camera cho **13/13 clip**. Bảy lượt trong bảng đều dùng cùng một cảnh mô phỏng và các bản sao, với thư mục tạm riêng. Chỉ các lượt đủ điều kiện mới chạy suy luận. Số hồ sơ ở đây dùng đối chiếu hành vi khi đổi nguồn hoặc đổi tên. Chưa chấm lại TP, FP, FN trên 13 clip.

**04 · Chọn vùng.** [ĐÃ XÁC MINH TRONG CODE: src/roi/source.py:13–89,113–122, main.py:145–166, src/dashboard/web_app.py:3977–3993] Monitor, trình phát Web và benchmark tra SHA-256 tệp video. [Danh mục chạy](../../../configs/source_rois.json) lưu các SHA-256 ROI hợp lệ theo từng nội dung. Nguồn đối chiếu gồm [6 clip](../../../configs/video_catalog.json), [7 clip hồi quy](../muc_18/preset/monitor.json) và [mã bản lặp của cảnh 01](../muc_15/input.json). Bản lặp không tăng cỡ mẫu. Đổi tên hoặc chép ROI sang tên khác không đủ để gán cho video mới. Với `video test.mp4`, B là mặc định và A dùng được khi chỉ định. Phép chấm từng clip có nhãn giữ bản ROI theo danh mục chấm. [ĐÃ XÁC MINH TRONG CODE: src/evaluation/benchmark.py:145–162, src/evaluation/evaluate_videos.py:843–878, tests/test_roi_source.py:60–106]

**Khi trình diễn.** [ĐÃ XÁC MINH TRONG CODE: src/roi/source.py:62–122, src/dashboard/web_app.py:3756–3782,3977–3993] Bản vẽ riêng nằm tại `configs/local_roi/<SHA-256 video>.json`. Bỏ `--config` để dùng nó cho lần phát kế tiếp. Chỉ định tệp đối chứng đúng nguồn để tái lập bản gốc. Tệp mới hoặc mã hóa lại cần xác nhận bằng cách vẽ và lưu. Khi thiếu ROI đúng nguồn, luồng Web có quyền ghi bị chặn với HTTP 422 cả khi bật ghi lại. Người dùng vẫn xem được video gốc. Khách mở lớp AI chỉ xem toàn khung khi thiếu vùng.

**05 · Lưu vùng.** [ĐÃ XÁC MINH TRONG CODE: src/roi/storage.py:25–105, src/roi_drawer.py:101–122,191–218, src/dashboard/web_app.py:2551–2586,2771–2828,3756–3782,4823–4852] Hai công cụ kiểm toàn bộ đa giác và dùng cùng phép thử hình học với lúc nạp. Đỉnh dùng tọa độ nguyên, cho phép đường biên phải và dưới của canvas. Nếu một vùng lỗi, toàn bộ yêu cầu bị từ chối. Hệ thống ghi tệp tạm cùng thư mục, đồng bộ dữ liệu, đọc lại bằng ROIManager, kiểm phiên bản rồi thay tệp bằng `os.replace`. Web kiểm mã nguồn của ảnh nền và kích thước khung giải mã. Tab sửa bản cũ nhận 409. OpenCV chỉ ghi khi bấm S.

[SỐ LIỆU THỰC NGHIỆM: [kiểm tra Studio](ket_qua_20_3.json), [pytest](pytest_20_3.txt)] **417 bài đạt trong 91,18 giây**, gồm `tests/` và các bộ mục 14–17. Trong đó có 38 ca mới tại [test_roi_source.py](../../../tests/test_roi_source.py). Năm tình huống trong phép đối chứng Studio gồm thẳng hàng, rỗng, hai vùng có một vùng lỗi, tự cắt và vượt biên. Cả năm đều bị từ chối, tệp cũ giữ nguyên từng byte và nạp lại được một vùng. Kiểm thử còn bao gồm lỗi đồng bộ đĩa, đọc lại, thay tệp, hai luồng lưu cùng phiên bản, phân quyền và nhật ký. [ĐÃ XÁC MINH TRONG CODE: tests/test_roi_source.py:144–261]

**Tái hiện.** Chạy từ gốc dự án với môi trường đã cài phụ thuộc, bộ ROI đối chứng nguyên vẹn và chưa có bản chỉnh riêng cho các clip mẫu. Chọn đường dẫn JSON chưa tồn tại. [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_20/check.py:22–62,138–221,399–433]

```powershell
python -B docs/reports/muc_20/check.py --roi-only --out docs/reports/muc_20/kiem_tra_lai_20_3.json
$bt = Join-Path $env:TEMP ("datn-" + [guid]::NewGuid().ToString("N"))
python -B -m pytest -q -p no:cacheprovider --basetemp $bt tests/ docs/reports/muc_14/test_stage14.py docs/reports/muc_15/test_soak.py docs/reports/muc_16/test_edge_eval.py docs/reports/muc_17/test_stage17.py --tb=short
```

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] SHA-256 nhận diện tệp, không xác định người vẽ đã bám đúng mép hè hay camera thật có bị lệch. Camera trực tiếp và ảnh tĩnh có thể dùng cấu hình thủ công. Khóa lưu đồng thời chỉ điều phối các luồng trong cùng tiến trình. Không nên đồng thời sửa một vùng từ hai tiến trình Web và OpenCV riêng. Chưa thử Pi 4, camera thật, mất điện, trình duyệt thật hoặc cửa sổ OpenCV tương tác. Bài kiểm tra dùng trình xử lý Web, JavaScript với DOM giả lập và phím OpenCV giả lập. Máy thử dùng Python 3.12.16 của Codex với thư viện từ `.venv` vì đường dẫn Python gốc của môi trường ảo trên máy thử không còn hoạt động. Gói mục 18 là mốc lịch sử riêng. Không thay manifest cũ.

**Cách đọc phần trước.** Các số dòng ở mục 20.1 và 20.2 ứng với mã tại thời điểm kiểm tra từng mục. Sáu phần kiểm toán phía dưới giữ nguyên theo mốc ban đầu.

### Mục 20.2 – Đã sửa lỗi 02 và 03 của luồng duyệt hồ sơ

**Quyết định và nhật ký.** SQLite đọc lại trạng thái dưới khóa ghi, kiểm tra điều kiện, cập nhật hồ sơ và ghi đúng một dòng `STATUS_UPDATE` trong cùng giao dịch. Nếu ghi nhật ký lỗi hoặc bị bỏ qua, toàn bộ thay đổi được hoàn tác. Nếu hai người cùng xét một trạng thái cũ, chỉ một quyết định được ghi. Web trả 409 cho yêu cầu đã lỗi thời. [ĐÃ XÁC MINH TRONG CODE: src/database/db.py:359–395,597–634] [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4822–4861]

**Bằng chứng.** Mặc định mỗi hồ sơ mới có ba SHA-256 riêng cho ảnh có lớp phủ, ảnh gốc và ảnh cắt. Khi xác nhận hoặc đánh dấu đã xử lý, máy chủ kiểm tra lại các lớp đã đăng ký, kể cả khi người duyệt vừa nhấn nút kiểm tra. Nếu một lớp không đạt, Web trả 422, nêu lớp ảnh và lý do. Người có quyền vẫn có thể bác bỏ hồ sơ không đủ bằng chứng. [ĐÃ XÁC MINH TRONG CODE: src/evidence/saver.py:138–198] [ĐÃ XÁC MINH TRONG CODE: src/evidence/recorder.py:54–65] [ĐÃ XÁC MINH TRONG CODE: src/database/db.py:278–309,359–395] [ĐÃ XÁC MINH TRONG CODE: src/dashboard/review.js:188–195,272–294]

**Hồ sơ cũ.** CSDL tự thêm cột khi mở. Hệ thống không tự cấp SHA-256 hồi tố cho ảnh đã lưu từ trước. Nếu còn đường dẫn nhưng thiếu mã băm gốc, hệ thống chặn xác nhận. Khi có lần phát hiện mới đủ điều kiện tại cùng camera và vị trí, hệ thống cho phép lập một hồ sơ bổ sung ở trạng thái `pending`, giữ nguyên bản cũ và hiển thị liên kết bằng mã hồ sơ. Quy tắc chống báo lại sau khi bác bỏ vẫn áp dụng. [ĐÃ XÁC MINH TRONG CODE: src/database/db.py:108–176,236–268,310–347,397–404] [ĐÃ XÁC MINH TRONG CODE: tests/test_dashboard_review.py:219–242]

[SỐ LIỆU THỰC NGHIỆM: [đối chứng 20.2](ket_qua_20_2.json), [kết quả pytest](pytest_20_2.txt)] **379 bài đạt** trên mã hiện tại, gồm `tests/` và các bộ mục 14–17. Chạy lại cảnh 01 với ONNX CPU tạo 4 hồ sơ, 12 JPEG. Cả 12 ảnh đều khớp mã băm riêng. Các ca dưới đây gọi trực tiếp trình xử lý Web bằng danh tính cán bộ giả lập, dùng JPEG và SQLite thật trong thư mục tạm.

| Ca thử | Phản hồi khi xác nhận | Trạng thái hồ sơ ban đầu | Nhật ký đổi trạng thái | Khi ghi lại cùng vị trí |
|---|---|---|---:|---|
| Đủ ảnh, mã băm khớp | 200 | confirmed | 1 | Chặn trùng |
| SQLite chặn ghi nhật ký | 500 | pending | 0 | Chặn trùng |
| Thiếu từng lớp ảnh, 3 ca | 422 | pending | 0 | Mỗi ca có một hồ sơ bổ sung hợp lệ |
| Thay đổi từng lớp ảnh, 3 ca | 422 | pending | 0 | Mỗi ca có một hồ sơ bổ sung hợp lệ |

**Tái hiện riêng.** Từ thư mục gốc chạy `python -B docs/reports/muc_20/check.py --review-only --out docs/reports/muc_20/kiem_tra_lai_20_2.json`. Chọn tên tệp chưa tồn tại. [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_20/check.py:74–130,304–350]

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Giao dịch chỉ bao trùm dữ liệu trong SQLite. Tệp ảnh nằm ngoài CSDL, có thể thay đổi sau thời điểm kiểm tra. Bản bổ sung là ảnh của lần quan sát sau. Chưa đo chi phí đọc và băm ảnh trên Pi 4. Kiểm tra giao diện dùng JavaScript với DOM giả lập, chưa chạy trình duyệt thật trong mục này.

### Mục 20.1 – Đã sửa lỗi 01 của chế độ monitor

**Nếu còn sự kiện chưa lưu khi kết thúc, monitor trả mã 1.** Mỗi chuỗi cảnh báo lỗi được tính một lần dù phải thử lại nhiều lần. CLI in cảnh báo ngay, hiển thị số sự kiện còn thiếu trên cửa sổ OpenCV và tiếp tục xử lý. Khi thử lại thành công hoặc có hồ sơ trùng theo quy tắc hiện hành, cùng chuỗi đó được tính đã giao. Một biển khác hoặc một chuỗi mới dùng lại ID cũ không xóa lỗi cũ. [ĐÃ XÁC MINH TRONG CODE: main.py:387–395,433–435,469–479,624–625] [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:122–127,149–156,197–218,450–456]

[SỐ LIỆU THỰC NGHIỆM: [ket_qua_20_1.json](ket_qua_20_1.json), [ket_qua.json trước sửa](ket_qua.json)] Cảnh 01 trên CPU, ONNX, `--edge-roi --no-sync --headless`, mỗi lượt dùng SQLite và thư mục ảnh riêng.

| Trường hợp | Lượt lỗi sau thử lại nội bộ | Sự kiện chưa lưu lúc dừng | Hồ sơ | JPEG | SHA-256 ảnh phủ khớp | Kết thúc |
|---|---:|---:|---:|---:|---:|---|
| Bình thường | 0 | 0 | 4 | 12 | 4 | 0 |
| Chặn thư mục lưu | 12 | 4 | 0 | 0 | 0 | 1, trước sửa là 0 |
| Lỗi tạm thời rồi ghi thành công | 1 | 0 | 4 | 12 | 4 | Bình thường |

Hai dòng đầu chạy CLI bằng tiến trình riêng. Dòng cuối gọi `main.main` trong tiến trình thử, mô phỏng hai lần `save_evidence` đầu của ID 1 trả về `None` rồi dùng lại hàm thật. Sau khi lưu các ID 2, 3, 4, hệ thống ghi được ID 1. Đã quan sát một cảnh báo gián đoạn và một thông báo phục hồi. [SỐ LIỆU THỰC NGHIỆM: ket_qua_20_1.json, clips.transient_in_process]

**Kiểm thử theo phiên bản.** [SỐ LIỆU THỰC NGHIỆM: [pytest_20_1.txt](pytest_20_1.txt)] Mã 20.1 đạt 354 bài trong `tests/` và các bộ mục 14–17. Bảy ca mới bao gồm ghi đủ, lỗi tạm, lỗi một phần, lỗi toàn bộ và ba tình huống tái sử dụng ID. Gói ZIP mục 18 được kiểm riêng, khớp 106/106 tệp và đạt 10 bài của mục 18. Khi chạy gộp trên mã mới, 363 đạt và một bài đối chiếu bản phát hành cũ báo lệch. Hai tệp trong danh mục 18 đã đổi là `main.py` và `src/tracking/verifier.py`. Giữ nguyên danh mục và mã băm cũ. [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_18/snapshot.py:28–54] [ĐÃ XÁC MINH TRONG CODE: tests/test_evidence_delivery.py:303–383,456–480]

**Giới hạn.** Quá trình thử lại dùng khung quan sát mới của cùng chuỗi xác nhận. Bộ đếm không giữ ảnh và không khôi phục sự kiện đã mất sau khi tiến trình dừng. Trạng thái đã có hồ sơ trùng vẫn theo quy tắc cũ. Việc kiểm ảnh bị mất khi duyệt thuộc mục 20.2. Chưa đo trên Pi 4 hoặc ổ đĩa thật bị đầy. [ĐÃ XÁC MINH TRONG CODE: src/evidence/recorder.py:16–52] [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]

---

**Mốc trước sửa.** Sáu phần đánh giá dưới đây ghi nhận mã tại `fa45fa2`. Các số dòng của mã vận hành và kết quả 357 bài kiểm thử trong phần này thuộc mốc đó.

**Kết luận cho buổi bảo vệ.** Có thể trình diễn DSS cục bộ với clip và ROI đã đối chiếu. Ưu tiên sửa việc báo thành công khi mất ảnh, tính nhất quán khi duyệt và kiểm tra nguồn ROI. Các lỗi này đều tái hiện được mà giữ nguyên trọng số. Chưa có căn cứ từ chúng để quyết định huấn luyện lại. [SỐ LIỆU THỰC NGHIỆM: ket_qua.json, clips và probes.evidence]

**Phạm vi.** Đọc luồng CLI, thu hình, cấu hình, suy luận, theo vết, hình học, thời gian, ghi bằng chứng, SQLite, Dashboard, chấm điểm, thử tải, công cụ Pi 4 và các bài kiểm thử liên quan. Mục này chỉ kiểm toán. Thử nghiệm ghi vào thư mục tạm. Có thể xem [mã tái hiện](check.py), [số đo gốc](ket_qua.json) và [nhật ký pytest](pytest.txt). [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_20/check.py:22–71,87–162,248–350]

- [SỐ LIỆU THỰC NGHIỆM: ket_qua.json, metadata] Đối chiếu đủ **106/106** tệp theo [manifest mục 18](../muc_18/manifest.json). Máy thử Windows, Python 3.12.16, ONNX Runtime 1.30.0. Chạy lại cảnh 01 qua CLI sáu lần với các điều kiện khác nhau. Đây là sáu phép thử trên cùng một nguồn.
- [SỐ LIỆU THỰC NGHIỆM: pytest.txt] **357 passed trong 76,10 giây** ở bộ test hiện hành. Các phép thử độc lập ở `check.py` đo hành vi, kể cả hành vi sai. Chúng nằm ngoài con số 357.
- [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Không chạy ngoài đường, RTSP thật, Pi 4, đo 24 giờ hay kiểm thử tải nhiều người dùng. Không chạy lại toàn bộ 13 clip trong mục này. Số liệu cũ đều ghi rõ nguồn. Các mức độ, điểm và ước lượng thời gian là nhận định kỹ thuật trong phạm vi đồ án.

## 1. Những quyết định nên giữ

1. **Cấu hình chung cho nhiều đường chạy.** `load_settings` kiểm tra YAML ByteTrack, gồm quan hệ ngưỡng thấp và cao. CLI và Dashboard cùng xây tracker, checker, verifier từ cấu hình. Vẫn còn logic đọc FPS và chọn ROI riêng ở từng nơi. [ĐÃ XÁC MINH TRONG CODE: src/utils/config_loader.py:97–115,205–244,248–280] [ĐÃ XÁC MINH TRONG CODE: main.py:176–196] [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4077–4100]
2. **CPU và bám vết.** Hồ sơ Edge dùng ONNX, skip 11 theo YAML. Tracker chọn 640/960 theo chu kỳ và tình trạng biển, có CLAHE theo độ sáng, bộ đếm ID riêng từng phiên, xóa lịch sử quá hạn. Đây là các cơ chế giới hạn công việc và bộ nhớ. Chưa thể suy ra độ bền nhiều tháng. [ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:18–30,89–100] [ĐÃ XÁC MINH TRONG CODE: configs/bytetrack_custom.yaml:6–12] [ĐÃ XÁC MINH TRONG CODE: main.py:66–90] [ĐÃ XÁC MINH TRONG CODE: src/tracking/tracker.py:183–226,458–476] [ĐÃ XÁC MINH TRONG CODE: src/tracking/session_bytetrack.py:10–31]
3. **Không gian và thời gian.** Cần đủ diện tích giao và ít nhất một trong ba điểm đáy đạt dung sai. MotionFilter dùng tốc độ hoặc độ dời. Hộp giữ tạm không cộng thời gian và không phát cảnh báo mới. Ngưỡng 0,6 giây của camera hiện đo khoảng cách giữa hai lần giải mã và tuổi ảnh chờ ở hai chỗ riêng. Một vòng CPU chậm tự nó chưa đủ gây reset. [ĐÃ XÁC MINH TRONG CODE: src/roi/geometry.py:69–73] [ĐÃ XÁC MINH TRONG CODE: src/violation/checker.py:66–85] [ĐÃ XÁC MINH TRONG CODE: src/tracking/motion_filter.py:133] [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:155–173,268–289] [ĐÃ XÁC MINH TRONG CODE: src/camera/stream_reader.py:23–24,146–150,173–185] [ĐÃ XÁC MINH TRONG CODE: tests/test_live_stream.py:343–368]
4. **Ảnh và quyền duyệt.** Có ghi tệp tạm, đổi tên từng ảnh, dọn phần chưa hoàn tất, kiểm tra SHA-256 ảnh có lớp phủ, bật WAL và cập nhật có điều kiện theo trạng thái cũ. Vai trò admin quản lý tài khoản, officer và supervisor xử lý hồ sơ, supervisor được mở lại hồ sơ. Web có kiểm tra Host/Origin, giới hạn kích thước thân JSON và cookie HttpOnly. Các cơ chế này chưa bảo đảm thao tác liên quan nhiều tài nguyên cùng thành công. [ĐÃ XÁC MINH TRONG CODE: src/evidence/saver.py:87–107,138–194] [ĐÃ XÁC MINH TRONG CODE: src/database/db.py:98–105,253–296,359–374] [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4553–4557,4635–4661,4694,4729,4778–4817]
5. **Đánh giá có đối chứng.** Bộ kiểm thử đã có tình huống hai tiến trình ghi cạnh tranh, lỗi ở biên commit, tab duyệt cũ và che khuất. Bộ chấm có nhãn kiểm tra đọc thiếu khung. Công cụ Pi tách nhận dạng phần cứng khỏi kiểm tra ONNX CPU và đọc lại đủ ba ảnh. [ĐÃ XÁC MINH TRONG CODE: tests/test_evidence_delivery.py:160–223] [ĐÃ XÁC MINH TRONG CODE: tests/test_dashboard_review.py:105–138] [ĐÃ XÁC MINH TRONG CODE: tests/test_observation_time.py:24–92] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:328–330] [ĐÃ XÁC MINH TRONG CODE: deploy/pi4/pi_runtime.py:27–67]

## 2. Phát hiện xếp theo mức độ

[SỐ LIỆU THỰC NGHIỆM: ket_qua.json, clips, probes và early_end] **0 CRITICAL đã chứng minh, 4 HIGH, 5 MEDIUM, 1 LOW.** HIGH có thể làm mất hồ sơ hoặc sai kết quả xét duyệt. MEDIUM phụ thuộc điều kiện đầu vào, vòng đời phiên hoặc cách định nghĩa vụ việc. LOW ảnh hưởng cách đọc chỉ số. Không có kết luận bảo đảm hết lỗi.

| Mức độ | Vị trí | Bản chất | Tình huống và hậu quả | Đề xuất sửa và điều kiện đạt |
|---|---|---|---|---|
| HIGH · 01 | `run_monitor_mode` [ĐÃ XÁC MINH TRONG CODE: main.py:270,387–389,454–467,601–613] [ĐÃ XÁC MINH TRONG CODE: src/evidence/recorder.py:30–43] | Đường video chỉ quyết định thất bại cuối phiên qua `stream_failed`. Lỗi lưu đã được đếm và in ra. | [SỐ LIỆU THỰC NGHIỆM: ket_qua.json, clips.control_edge và blocked_storage] Đặt tệp thường ở đường dẫn cần tạo thư mục. Từ 4 hồ sơ, 12 ảnh, 4 mã khớp còn 0 hồ sơ, 0 ảnh. Có 12 lượt báo lỗi lưu, mã thoát vẫn là 0. Tác vụ tự động có thể coi phiên mất chứng cứ là đạt. | Tách số lần thử lỗi và số sự kiện chưa giao được. Cuối tệp trả mã khác 0 khi còn sự kiện lỗi. Trong phiên live báo trạng thái suy giảm ngay, giữ cơ chế thử lại. Kiểm cả lỗi thoáng qua rồi lưu thành công. |
| HIGH · 02 | `DashboardHandler.do_POST`, `update_violation_status`, `log_audit` [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4810–4846] [ĐÃ XÁC MINH TRONG CODE: src/database/db.py:344–376,575–610] | Đổi trạng thái và ghi nhật ký dùng hai giao dịch. | [SỐ LIỆU THỰC NGHIỆM: ket_qua.json, probes.evidence.audit_failure] Chỉ chặn INSERT nhật ký bằng trigger ở DB thử. Handler trả 500, trạng thái đã là `confirmed`, số log bằng 0, thử lại với `pending` trả 409. Người duyệt nhận thông báo trái với dữ liệu đã ghi. | Đưa UPDATE có kiểm tra trạng thái cũ và INSERT nhật ký vào cùng giao dịch SQLite. Rollback cả hai nếu một bước lỗi. Yêu cầu lần lỗi giữ `pending`, lần thành công có đúng một log, hai tab vẫn chỉ một bên thắng. |
| HIGH · 03 | `EvidenceRecorder.record`, `_has_incident`, `verify_evidence_integrity` và API duyệt [ĐÃ XÁC MINH TRONG CODE: src/evidence/recorder.py:16–29] [ĐÃ XÁC MINH TRONG CODE: src/database/db.py:253–296,316–330] [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4778–4838] | Chống trùng dựa trên camera, hộp và trạng thái. Bước xác nhận không bắt buộc kiểm tra lại ảnh. | [SỐ LIỆU THỰC NGHIỆM: ket_qua.json, probes.evidence.full_missing và raw_missing] Di chuyển ảnh `records` của hồ sơ thử. Kiểm tra trả `FILE_MISSING`, lần ghi lại cùng hộp vẫn báo trùng và trả True, duyệt trả 200. Mất riêng ảnh `raw` thì kiểm tra ảnh có lớp phủ vẫn trả `VERIFIED_INTACT`. | Kiểm tính đầy đủ các lớp đã bật, xác minh hash trước khi xác nhận. Nếu thiếu, đánh dấu cần bổ sung, cho phép lưu bộ mới có liên kết, giữ nguyên lịch sử. Tách thông báo “ảnh có lớp phủ khớp” với “bộ ảnh đủ”. |
| HIGH · 04 | `run_monitor_mode`, `stream_ai_video`, `adapt_to_resolution` [ĐÃ XÁC MINH TRONG CODE: main.py:145–174,181–196] [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4077–4092] [ĐÃ XÁC MINH TRONG CODE: src/roi/roi_manager.py:97–130] | `--edge-roi` chặn thiếu cấu hình nhưng có thể nhận nhầm ROI cùng kích thước. Chế độ toàn khung có đường dùng `roi_camera1.json` cho video lạ. | [SỐ LIỆU THỰC NGHIỆM: ket_qua.json, clips] Cùng cảnh 01, đổi ROI sang cảnh `1b48ceb7` làm 4 hồ sơ còn 0. Với bản đổi tên, chạy toàn khung có ROI đúng thu 3, tự chọn ROI mặc định thu 0. Cả hai lượt dùng sai vùng đều trả 0. Đây là chênh lệch hồ sơ, chưa phải phép chấm FN. | Dùng chung hàm tra nguồn cho CLI và Web. Với clip đã biết, ràng buộc SHA-256 với tập ROI được chấp nhận, cho phép biến thể A/B có tên. Với nguồn mới, cho xem thử và yêu cầu xác nhận vùng trước khi ghi. Không khóa cứng bằng tên tệp. |
| MEDIUM · 05 | `save_roi_config` ở Web và OpenCV [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:3778–3825,4863–4878] [ĐÃ XÁC MINH TRONG CODE: src/roi_drawer.py:108–129,222–241] [ĐÃ XÁC MINH TRONG CODE: src/roi/roi_manager.py:54–69] | Kiểm tra số đỉnh khi lưu chưa dùng cùng quy tắc hình học với lúc đọc. Tệp cũ bị ghi đè trực tiếp. | [SỐ LIỆU THỰC NGHIỆM: ket_qua.json, probes.studio] Lưu lại vùng tốt bằng ba điểm thẳng hàng qua hàm Web. Trả `ok=true`, báo 1 vùng, đọc lại còn 0. CLI từ chối chạy nếu không có vùng. | Dùng `region` kiểm tra từng vùng, kích thước ảnh và điểm trước khi ghi. Ghi tệp tạm, đọc lại, đổi tên khi đủ vùng. Thử thêm đa giác tự cắt, rỗng, hai vùng có một vùng hỏng. Yêu cầu tệp cũ giữ nguyên khi lỗi. |
| MEDIUM · 06 | `StreamReader._metadata` và đồng hồ video [ĐÃ XÁC MINH TRONG CODE: src/camera/stream_reader.py:63–68] [ĐÃ XÁC MINH TRONG CODE: main.py:346–365] [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4056–4063,4133–4136] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:161–165,231] | Tệp có FPS hợp lệ dưới 5 bị quy về 24. | [SỐ LIỆU THỰC NGHIỆM: ket_qua.json, probes.rates] Hai AVI dài 6 giây, cùng hộp tĩnh mô phỏng, skip 2. Nguồn 24 FPS tích 5,88 giây, 1 cảnh báo. Nguồn 4 FPS bị tính hết tệp sau 1 giây, chỉ tích 0,88 giây, 0 cảnh báo. | Dùng chung hàm lấy đồng hồ tệp. Giữ FPS hữu hạn dương, ưu tiên mốc thời gian khung đáng tin khi nhịp biến đổi. Cảnh báo nếu phải ước lượng. Kiểm 4/24 FPS và trường hợp skip tạo khoảng cách lớn hơn ngưỡng 1,5 giây. |
| MEDIUM · 07 | `StreamReader.read` và `run_monitor_mode` [ĐÃ XÁC MINH TRONG CODE: src/camera/stream_reader.py:205–214] [ĐÃ XÁC MINH TRONG CODE: main.py:304–325] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/stress_test_synthetic.py:80–84,107–112,165–172] | Mọi lần đọc lỗi ở tệp đều có thể thành EOF. Bộ thử tải lấy số khung khai báo để tính thông lượng. | [SỐ LIỆU THỰC NGHIỆM: ket_qua.json, early_end] Bản AVI thử mất nửa số byte chỉ đọc được 70/144 khung. CLI báo hết tệp, thoát 0. `evaluate_single_video` đã từ chối đúng. [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Nhánh thử tải có thể tính dư khung khi bộ giải mã dừng sớm. | Dùng số khung thực đọc để tính FPS. Gắn nhãn phiên thiếu dữ liệu khi chênh lệch rõ rệt với metadata đáng tin. Tách trường hợp người dùng chủ động dừng. Kiểm cùng tệp đủ, tệp thiếu và nguồn không khai số khung. |
| MEDIUM · 08 | `TemporalVerifier._clear_candidate` và `process_frame` [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:146–153,194–208,245–251,342–350,385–398,409–410] | Đã giao cảnh báo thì `alerted` còn True sau khi vật thể di chuyển liên tục trong ROI. Kết quả ở vị trí mới phụ thuộc việc giữ ID. | [SỐ LIỆU THỰC NGHIỆM: ket_qua.json, probes.same_id và new_id] Mô phỏng 8 Hz, biển dịch 300 px. Giữ ID thì chỉ báo giây 3, cuối giây 80 vẫn `CONFIRMED` tại chỗ mới. Cùng quỹ đạo, đổi ID sau khi dừng thì có thêm cảnh báo giây 12,25. | Chốt quy tắc một hồ sơ cho mỗi biển hay mỗi vị trí. Nếu theo vị trí, lưu hộp lần giao cuối, chỉ mở lại sau chuyển động thật, khác vị trí và đủ thời gian tĩnh mới. Nếu theo biển, cần quy tắc nối vụ khi đổi ID. Không xóa cờ sau mỗi dao động. |
| MEDIUM · 09 | `DashboardHandler.stream_ai_video` [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4032–4056,4087–4103,4250–4262] | Ghi trạng thái đang phát và trả 200 trước khi khởi tạo xong. Khối dọn dẹp bắt đầu sau bước có thể lỗi. | [SỐ LIỆU THỰC NGHIỆM: ket_qua.json, probes.stream_init] Giả lập lỗi khởi tạo tracker. Handler đã gửi 200, còn 1 token, trạng thái `streaming`, chưa gọi `release()` trên đối tượng giả. Giao diện có thể báo đang chạy dù không có hình. | Bọc từ lúc đăng ký phiên vào `try/finally`, chỉ gửi 200 sau khi mở nguồn và dựng tracker thành công. Trả 503 nếu lỗi trước khi phát. Kiểm token của đúng phiên, không xóa phiên mới hơn. |
| LOW · 10 | `FPSTracker.update` và tổng kết CLI [ĐÃ XÁC MINH TRONG CODE: src/utils/fps_tracker.py:12–27] [ĐÃ XÁC MINH TRONG CODE: main.py:350–356,454–457] | In FPS làm mượt gần nhất dưới nhãn trung bình toàn phiên. Cả khung bỏ qua suy luận cũng cập nhật đồng hồ. | [SỐ LIỆU THỰC NGHIỆM: ket_qua.json, probes.fps] Với ba khoảng thời gian 0,1 / 0,1 / 1 giây, giá trị làm mượt là 8,65 FPS, còn tốc độ trên ba khoảng là 2,50 FPS. Có thể trình bày nhầm tốc độ AI. | Giữ EMA trên màn hình. Cuối phiên báo số khung đọc và số lượt suy luận chia riêng cho thời gian thực đo từ lúc bắt đầu. Ghi rõ có đồng bộ phát hay không. |

### Đối chứng cho cảnh 01

[SỐ LIỆU THỰC NGHIỆM: ket_qua.json, clips] Cùng nội dung `gemini_generated_video_144e1ad8.mp4`, ONNX, skip 11, `--headless --no-sync`, mỗi lần dùng DB rỗng và đường dẫn bằng chứng riêng. Cột SHA đếm ảnh có lớp phủ khớp mã lưu trong SQLite. So từng cặp cùng chế độ.

| Cách chạy | Điều kiện | Mã thoát | Hồ sơ chờ | JPEG | SHA khớp |
|---|---|---:|---:|---:|---:|
| Edge ROI | Đúng vùng, ghi bình thường | 0 | 4 | 12 | 4 |
| Edge ROI | Đúng vùng, chặn ghi | 0 | 0 | 0 | 0 |
| Edge ROI | Vùng của clip khác cùng kích thước | 0 | 0 | 0 | 0 |
| Toàn khung, đổi tên | Chỉ định đúng ROI | 0 | 3 | 9 | 3 |
| Toàn khung, đổi tên | Dùng vùng mặc định được tự co giãn | 0 | 0 | 0 | 0 |
| Edge ROI, đổi tên | Thiếu ROI riêng, chương trình từ chối | 2 | 0 | 0 | 0 |

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_20/check.py:74–162,165–233,248–280] CSDL và thao tác ảnh là thật trong thư mục tạm. Thử duyệt gọi handler trực tiếp với danh tính giả lập. Thử khởi tạo luồng dùng đối tượng giả. Thử FPS và dời biển đưa hộp biết trước vào checker và verifier. Tệp thiếu đuôi được tạo riêng từ AVI xám. Các phép này kiểm logic, không đo độ chính xác YOLO, tình trạng đầy ổ thật hay tần suất mất hồ sơ ngoài đường.

## 3. Khoảng cách tới triển khai liên tục

Các yêu cầu trong cột cuối là **đề xuất cho pilot**, không phải điều kiện để hoàn thành đồ án. [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]

| Chiều đánh giá | Hiện trạng có căn cứ | Bằng chứng cần thêm nếu triển khai |
|---|---|---|
| Môi trường | [SỐ LIỆU THỰC NGHIỆM: ../muc_18/bao_cao.md, mục 2] Cảnh đêm 05.2 giữ xác nhận 10/14 lượt sau mốc 3 giây. Cảnh 07 không đủ để kết luận về mưa. | Ghi riêng độ tối, độ lóa, mưa nhìn thấy, bóng cây và kiểu biển. Ghi nhận FN khi vật thể quá nhỏ hoặc chân bị che. |
| Hình học | [ĐÃ XÁC MINH TRONG CODE: src/violation/checker.py:66–85] [ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:36–39] Diện tích trên ảnh 2D, ngưỡng 30%, ba điểm đáy, dung sai 15 px. | Kiểm lệch nền theo mốc tĩnh. Dừng tạo hồ sơ khi camera đổi góc. Chỉ dùng homography nếu có mốc đo mặt đất và cần khoảng cách vật lý. |
| Nghiệp vụ | [ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:42–52] [ĐÃ XÁC MINH TRONG CODE: src/database/db.py:316–330] Xác nhận sau 3 giây quan sát đủ điều kiện, cooldown 60 giây và chống trùng theo trạng thái. | Kiểm người bán dừng 30–120 giây, khung giờ và ngoại lệ do người duyệt xác nhận. Đếm cảnh báo sai sau duyệt trên camera-ngày có dữ liệu, kèm thời gian mất luồng. |
| Ảnh và riêng tư | [ĐÃ XÁC MINH TRONG CODE: src/evidence/saver.py:138–194] [ĐÃ XÁC MINH TRONG CODE: src/dashboard/review.js:190–192] Lưu ảnh gốc, cận, có lớp phủ. Tem dùng 10 ký tự hash ảnh gốc. Nút kiểm tra đối chiếu ảnh có lớp phủ. | Chỉ dùng video mô phỏng trong demo. Trước khi dùng ảnh thật cần quy trình truy cập và bản chia sẻ đã xử lý danh tính. Nếu cần xác minh nguồn độc lập, đánh giá chữ ký, dấu thời gian và nơi lưu tách biệt. |
| Nhiều camera | [ĐÃ XÁC MINH TRONG CODE: main.py:350–389] [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4056–4100,4155–4163] Suy luận và ghi đồng bộ, phiên MJPEG dựng tracker riêng. | Đo lần lượt 1, 2, 4 luồng rồi mới cân nhắc 8–16. Dùng một luồng xử lý mỗi nguồn, chia sẻ kết quả, hàng đợi ghi có giới hạn và báo tồn. |
| Truy cập | [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:119–153,4553–4557,4578–4617,4937] Mặc định loopback, phiên RAM, có đường PIN tùy chọn mang vai trò supervisor. | Trước khi mở LAN, phân quyền theo camera, tài khoản cá nhân, thu hồi phiên, giới hạn đăng nhập và TLS. Giữ dashboard demo trên máy cục bộ. |
| Edge 24/7 | [SỐ LIỆU THỰC NGHIỆM: ket_qua.json, pi4_config_only] [ĐÃ XÁC MINH TRONG CODE: deploy/pi4/run_pi4.py:89–101] [ĐÃ XÁC MINH TRONG CODE: deploy/pi4/surveillance-monitor.service:14–16] Dịch vụ có khởi động lại khi lỗi. Cấu hình Pi hiện truyền ONNX, skip 11, mặc định cắt ROI tắt. | Tách kết quả toàn khung và Edge ROI. Đo 24 giờ trên thiết bị khi có phần cứng, giám sát nhiệt, throttling, che camera, ổ đầy và mất nguồn. Không tự xóa hồ sơ đang chờ duyệt. |
| Cỡ mẫu | [SỐ LIỆU THỰC NGHIỆM: ../muc_18/bao_cao.md, mục 1] Ba clip có nhãn, 30 giây. Khoảng Wilson 95% mô tả Precision 62,12–96,26%, Recall 68,53–98,73%. Nhiều biển chung cảnh. | Tách camera và ngày khi có dữ liệu thực. Không quy đổi clip lặp thành ngày quan sát độc lập hoặc suy ra tỷ lệ báo sai thực địa. |

**Phân biệt các mốc đo.** [SỐ LIỆU THỰC NGHIỆM: artifacts/evaluation/synthetic_stress_test_results.json, aggregate và ../muc_18/evaluation.json, stress] Kết quả cũ có 27 track xác nhận và 26 cảnh báo. Mục 18 có 26 track và 26 cảnh báo. Dùng số mục 18 khi nói về bản chốt, giữ nguyên lịch sử phép đo. [SỐ LIỆU THỰC NGHIỆM: ../muc_18/skip11/summary.json, ../muc_18/bao_cao.md] Trên i5-10300H, 600 giây nguồn lặp cần 623,33 giây, 23,10 khung đọc/s và 1,93 lượt AI/s. Đây là phép đo Windows.

## 4. Thứ tự cải thiện theo hiệu quả

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Ước lượng dưới đây theo một người làm, tính riêng từng hạng mục gồm cả test hồi quy. Chưa triển khai các thay đổi này.

| Nhóm | Việc nên làm | Độ khó, thời gian dự kiến | Tác động mong đợi |
|---|---|---|---|
| A1 · trước bảo vệ | Sửa 01 trước. Thử mất ghi kéo dài, lỗi thoáng qua, thư mục bình thường. Giữ nguyên thông số mô hình. | Vừa, 0,5–1 ngày | Không báo hoàn thành khi mất toàn bộ hồ sơ. |
| A2 | Sửa 02, sau đó 03. Kiểm giao dịch duyệt, tình huống hai tab, ảnh mất, ảnh sai hash và quy tắc bổ sung. | Vừa, 1–2 ngày | Trạng thái, nhật ký và bằng chứng nhất quán. |
| A3 | Sửa 04–05. Kiểm vùng hợp lệ khi lưu và cảnh báo trước khi ghi cho nguồn chưa ghép. | Vừa, 1–2 ngày | Tránh chạy đúng cú pháp nhưng sai vùng. |
| A4 | Sửa 07, 09, 10 và kiểm đồng hồ 06 nếu có tệp FPS thấp. Xác định quy tắc nghiệp vụ trước khi sửa 08. | Thấp đến vừa, 0,5–1 ngày mỗi việc | Demo báo đúng độ đầy đủ, trạng thái luồng và tốc độ. |
| B · nếu có pilot | Trong 1–3 tháng, đo một nguồn trước, kiểm lỗi đĩa và phục hồi, hạn mức lưu có khóa bảo toàn hồ sơ, giám sát góc máy, quyền truy cập, đo thời gian dừng và cảnh báo sai. | Cao, phụ thuộc quyền dữ liệu và thiết bị | Định lượng chất lượng và chi phí vận hành. Đây là phần mở rộng tùy điều kiện. |
| C · tránh trong v2.0 | Không mặc định 960 cho mọi khung. Không thêm mô hình ReID nặng, chuỗi OCR hay mô hình ngôn ngữ vào vòng suy luận để chữa lỗi lưu ảnh. Không thêm cụm dịch vụ phân tán cho bản demo một máy. | Chi phí triển khai và đo lại cao | 960² có số điểm ảnh gấp 2,25 lần 640² trước khi xét tỷ lệ khung. Thêm mô hình cần RAM và thời gian suy luận. Chưa đo mức giảm FPS. Các thay đổi đó không xử lý giao dịch SQLite hay sai ROI. |

**Điều kiện để đóng từng lỗi.** [SỐ LIỆU THỰC NGHIỆM: ket_qua.json, pytest.txt] Thêm test hồi quy diễn tả hành vi mong muốn, chạy riêng trước và sau sửa, chạy lại bộ hiện hành, đối chiếu ca bình thường của cảnh 01. Trước khi thay bản trình diễn, kiểm lại nhóm 3 clip có nhãn và 7 clip hồi quy nếu thay đổi logic phát hiện, thời gian hoặc ROI. Không sửa số liệu mốc 18 để khớp bản mới.

## 5. Năm câu hỏi khi bảo vệ

**1. F1 89,66% có áp dụng cho cả 7 video Edge và camera ngoài phố không?**

“Em đo F1 trên ba clip mô phỏng có nhãn, tổng 30 giây, toàn khung, skip 2 và ROI B. Có 13 TP, 2 FP, 1 FN. Bảy clip Edge là hồi quy với 16 vị trí cần báo, 8 đối chứng và 5 vị trí chưa chắc nhãn để riêng. Hai nhóm có cách chấm khác nhau. Em chưa có phép đo trên camera ngoài phố.” [SỐ LIỆU THỰC NGHIỆM: ../muc_18/so_lieu.csv, artifacts/evaluation/system_eval_results.json]

**2. Làm sao biết hệ thống không báo vì vỉa hè trống hay vì dùng sai vùng?**

“Em đã giữ nguyên clip và đổi riêng ROI. Kết quả từ bốn hồ sơ về không dù phần mềm vẫn chạy xong. Độ phân giải khớp chưa xác thực đúng cảnh. Khi demo em dùng cặp clip và ROI đã kiểm tra, xem lớp phủ trước khi chạy. Bước sửa là ghép nguồn bằng mã băm với danh sách ROI cho phép, kiểm hình học trước khi lưu.” [SỐ LIỆU THỰC NGHIỆM: ket_qua.json, clips.control_edge và wrong_roi]

**3. Thấy cảnh báo trên màn hình có đồng nghĩa đã có hồ sơ không?**

“Em tách trạng thái nhận diện, kết quả ghi hồ sơ và quyết định của người duyệt. Cùng cảnh 01, ca chuẩn có 4 hồ sơ, 12 ảnh. Khi chặn thư mục, chương trình cảnh báo lỗi lưu, không tạo hồ sơ nhưng vẫn thoát thành công. Em sẽ kiểm đếm hồ sơ chưa giao được, trả mã lỗi và báo ngay cho người trực.” [SỐ LIỆU THỰC NGHIỆM: ket_qua.json, clips.blocked_storage]

**4. Ba ảnh và SHA-256 đã đủ để bảo đảm một hồ sơ toàn vẹn chưa?**

“Phần xác minh hiện đối chiếu ảnh có lớp phủ. Em đã thử bỏ riêng ảnh gốc, kết quả ảnh phủ vẫn khớp. Em cũng thử làm lỗi bước ghi nhật ký và thấy trạng thái đã đổi. Giới hạn này khiến em ưu tiên kiểm đủ bộ ảnh, gắn mã cho từng lớp và đưa cập nhật với ghi nhật ký vào một giao dịch. Cán bộ vẫn chịu trách nhiệm đánh giá.” [SỐ LIỆU THỰC NGHIỆM: ket_qua.json, probes.evidence]

**5. Có thể nói hệ thống chạy thời gian thực trên Raspberry Pi 4 chưa?**

“Em mới đo bản Edge ROI trên CPU Windows. Mười phút nguồn lặp cần 623,33 giây, trung bình 1,93 lượt AI mỗi giây. Bộ chạy Pi có ONNX và skip 11 nhưng chưa tự bật cùng chế độ cắt. Khi có máy em sẽ ghi đúng cấu hình, đo tốc độ đọc, nhịp AI, nhiệt độ, throttling, RAM và số hồ sơ trong một phiên dài.” [SỐ LIỆU THỰC NGHIỆM: ../muc_18/skip11/summary.json, ket_qua.json, pi4_config_only]

## 6. Chấm điểm theo hai mục tiêu

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Đây là điểm phản biện đề xuất, không phải kết quả từ mô hình hay thang điểm chính thức của trường.

- **Đồ án cử nhân · 8,0/10.** Thiết kế và tích hợp 2,6/3, kiểm thử và khả năng tái hiện 2,6/3, chất lượng minh chứng 1,4/2, độ tin cậy khi demo 1,4/2. Điểm trừ tập trung vào mẫu mô phỏng hẹp và bốn lỗi HIGH có thể khiến người xem hiểu sai trạng thái hồ sơ. [SỐ LIỆU THỰC NGHIỆM: pytest.txt, ket_qua.json, ../muc_18/evaluation.json]
- **Sẵn sàng triển khai 6–12 tháng · 3,5/10.** Bằng chứng thực địa 0,3/3, độ bền và phần cứng 0,8/3, hồ sơ và vận hành 1,1/2, khả năng đo và tái kiểm 1,3/2. Ba rào cản chính là thiếu dữ liệu độc lập ngoài đường, thiếu số đo bền trên phần cứng đích và nguy cơ hồ sơ sai trạng thái. Cách vượt qua lần lượt là đo theo camera-ngày khi có quyền dữ liệu, thử bền và phục hồi trên Pi, sửa 01–04 kèm kiểm thử lỗi. [SỐ LIỆU THỰC NGHIỆM: ../muc_18/bao_cao.md, ket_qua.json]

### Cách tái hiện kết quả

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_20/check.py:318–350] Từ thư mục gốc, dùng môi trường Python 3.12 của dự án có sẵn thư viện, trọng số và video. Lệnh đầu tạo một tệp mới, từ chối ghi đè nếu tên đã tồn tại. Tên tệp ở ví dụ khác với bản số liệu đang lưu. Lệnh thứ hai chạy bộ kiểm thử áp dụng cho mã 20.2. Khi cần xác minh bản 18, dùng bộ kiểm thử mục 18 cùng mã nguồn mốc 18 và các tài liệu đối chiếu của mốc đó.

```powershell
python -B docs/reports/muc_20/check.py --out docs/reports/muc_20/ket_qua_lap_lai.json
python -B -m pytest -q -p no:cacheprovider tests/ docs/reports/muc_14/test_stage14.py docs/reports/muc_15/test_soak.py docs/reports/muc_16/test_edge_eval.py docs/reports/muc_17/test_stage17.py
```

[SỐ LIỆU THỰC NGHIỆM: ket_qua.json, metadata] Lần kiểm toán dùng Python 3.12.16 của Codex với thư viện trong `.venv/Lib/site-packages` và thư mục tạm riêng cho pytest. Phép thử AVI hỏng phụ thuộc bộ giải mã. Nếu bộ giải mã không trả được một phần khung, `early_end.reproduced=false` và cần ghi là chưa tái hiện.
