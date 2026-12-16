# DATN20224083 · Bản trình diễn v2.0 · Mục 18

**16/12/2026 · Kết luận** Chốt bản chạy cục bộ để bảo vệ đồ án cử nhân. Giữ nguyên trọng số, ngưỡng, ROI và mã vận hành sau mục 17. Dùng toàn khung khi trình bày F1, dùng `--edge-roi` khi minh họa biển nhỏ, ghi ảnh và xét duyệt. Mọi video ở đây đều mô phỏng bằng AI theo khai báo của tác giả.

[Xem báo cáo ngoại tuyến](report.html) · [Bảng số liệu](so_lieu.csv) · [Hướng dẫn trình diễn](HUONG_DAN.md) · [Nhật ký kiểm thử](pytest.txt)

## 1. Số liệu được phép đặt cạnh nhau

[SỐ LIỆU THỰC NGHIỆM: [tổng hợp và từng dòng chấm](evaluation.json), [kết quả chạy lại](preset/check.json), [29 vị trí](signs.csv)]

| Phép thử | Dữ liệu và cấu hình | Kết quả | Đơn vị kết luận |
|---|---|---|---|
| Nhận diện ONNX, kế thừa mục 13.9 | 257 ảnh valid v13_7, 704 hộp | mAP50–95 **58,23%** ở 640 px và **62,76%** ở 960 px | Phát hiện trên ảnh tĩnh |
| Đánh giá có nhãn, đo lại | 3 clip, 30 giây, toàn khung, skip 2, ROI B | Precision **86,67%**, Recall **92,86%**, F1 **89,66%** | Theo đối tượng và cảnh báo chưa ghép |
| Cùng ba clip, ROI A | Thay đa giác clip thứ nhất | F1 **85,71%** | So sánh nội bộ trên cùng dữ liệu |
| Thử tải nhiều ROI, đo lại | 3 clip khác, 30 giây, skip 2 | 26 track xác nhận, 26 cảnh báo sau chống trùng | Không có nhãn để tính độ chính xác |
| Hồi quy, chạy và chấm lại | 7 clip, 68 giây, cắt ROI, skip 11 | 16/16 vị trí dự kiến, 0/8 đối chứng, 5 để riêng | Kiểm tra hành vi trên các cảnh đã dùng khi phát triển |
| Đo bền, chạy mới | 600 giây lặp cảnh 01, CPU Windows | 4 hồ sơ cho 4 biển, 12 JPEG, 0 ghi trùng, 0 lỗi lưu | Tải và tính nhất quán trong một phiên |

**Cách giải thích F1.** ROI B là đa giác dùng khi chấm clip thứ nhất. Mô hình vẫn nhận toàn khung. Có 16 nhãn, 21 track, 18 dòng chấm gồm 13 TP, 2 FP, 1 FN, 2 TN. F1 = 26/29. Cả ba lượt lặp cho cùng ma trận. Khoảng Wilson 95% mô tả Precision là 62,12–96,26% và Recall là 68,53–98,73%. Các đối tượng trong cùng cảnh có thể tương quan.

- Hai FP là cảnh báo không ghép được nhãn, track 4 ở `videotesst2` và track 5 ở `video_test3`. Cần kiểm tra độ đầy đủ của nhãn trước khi quy kết mô hình nhận nhầm.
- FN `V2_OBJ_8` có cửa sổ nhãn 2,63 giây, ngắn hơn ngưỡng 3 giây. Vẫn tính FN. Trong hai TN có một nhãn `V3_OBJ_14` không ghép được track.
- Khôi phục [ba video thiếu](restored.json) từ Git `c2eb662` theo SHA-256 của danh mục. Sáu clip chấm và thử tải được tách khỏi bảy cảnh hồi quy. Các tên tệp dự kiến trong kế hoạch tiếp nhận không được dùng thay tên video thực tế.

## 2. Bảy cảnh trên cấu hình Edge

[SỐ LIỆU THỰC NGHIỆM: [đầu vào và chuỗi theo dõi](preset/monitor.json), [vị trí](signs.csv), [hồ sơ theo khung](alerts.csv)]

| Cảnh | Giây | Hồ sơ | Quan sát từ lượt chạy này |
|---|---:|---:|---|
| 01 | 10 | 4 | Hai biển nhỏ 01.6 và 01.7 đều giữ xác nhận 14/14 lượt từ giây 3 |
| 02 | 10 | 1 | Cảnh báo thuộc biển Bánh mì đứng yên. Biển Trà sữa di chuyển không sinh hồ sơ |
| 03 | 10 | 4 | Biển Sửa xe 03.1 chỉ giữ 4/14 lượt xác nhận. Biển trắng xa 03.4 giữ 14/14 |
| 04 | 10 | 0 | Cả ba vị trí đối chứng nằm ngoài vùng, gồm biển Giày dép |
| 05 | 10 | 1 | Cháo đêm ngoài vùng. Bún riêu trong vùng giữ 10/14 lượt xác nhận, có hai lần gián đoạn |
| 06 | 10 | 2 | Cà phê và Nước mía đều giữ 14/14 lượt xác nhận |
| 07 | 8 | 4 | Bốn biển giữ 10/10 lượt xác nhận. Không dùng cảnh này để kết luận về mưa |

Cả 7 chuỗi theo dõi khớp SHA-256 với mốc 17. Ghi và đối chiếu 48 ảnh thuộc 16 hồ sơ. Từ giây 3, ba biển trong vùng có cạnh ngắn dưới 32 px trên khung nguồn giữ xác nhận 42/42 lượt. Mỗi vị trí chỉ cần một lần báo đúng để được tính trúng. Vì vậy tỷ lệ 16/16 có thể cùng tồn tại với 4/14 lượt xác nhận của biển Sửa xe. Bảy vị trí ngoài vùng và một biển di chuyển tạo thành nhóm đối chứng. Năm vị trí chưa rõ được để riêng.

## 3. Đo bền trên máy tính

[SỐ LIỆU THỰC NGHIỆM: [tham số chạy](skip11/run.json), [60 lần lấy mẫu](skip11/samples.csv), [đối chiếu SQLite và ảnh](skip11/summary.json)]

Windows 11, Intel Core i5-10300H, 8 CPU logic, Python 3.12.16, ONNX Runtime 1.30.0 trên CPU. Tệp 1280 × 720, 24 khung/giây, lặp 60 lần cảnh ban ngày đầu tiên. Dùng `--edge-roi --headless` với vùng cắt từ (563, 3) đến (1280, 720). Từ lần đọc đầu đến hết tệp, máy mất **623,33 giây** cho 14.400 khung và 1.200 lượt AI. Chậm 23,33 giây so với thời lượng nguồn.

| Chỉ số | Giá trị |
|---|---:|
| Khung nguồn xử lý mỗi giây thực | **23,10** |
| Lượt AI mỗi giây thực | **1,93** |
| CPU trung bình của tiến trình trên toàn máy | 32,32% |
| RSS trung vị phút 2 → phút 10 | 474,47 → 475,90 MiB |
| Chênh lệch trung vị tính trước khi làm tròn | +1,42 MiB |
| RSS lớn nhất tại các điểm lấy mẫu | 478,38 MiB |
| Lượt ghi nhận kích thước 960 px / lượt có CLAHE | 52 / 0 |
| Biển 01.7 có xác nhận thật | 1.194/1.200 lượt, có mặt ở cả 60 vòng |

Bốn hồ sơ đều được ghi ở khung 73, thời điểm 3 giây theo video. Không có lần giao hồ sơ mới trong 59 vòng còn lại. Không có lần bỏ qua do trùng ở tầng ghi, nên không thể suy ra có 236 lần bị cơ chế chống trùng chặn. SQLite kiểm tra toàn vẹn thành công.

[ĐÃ XÁC MINH TRONG CODE: main.py:66–91,169–190,350,456–457, src/utils/fps_tracker.py:11–25, configs/settings.yaml:26–30,43–45,59–61] Mặc định toàn khung bỏ 2 khung sau một lần suy luận. Cờ Edge cắt ROI lấy mức bỏ 11 khung từ YAML. Dòng tổng kết CLI ghi “trung bình” nhưng lấy FPS làm trơn cuối phiên, khoảng 23,4 trong lượt này. Tốc độ báo cáo lấy 14.400 chia 623,329 giây. Giữ nguyên mã chạy đã đo để bảo toàn mốc so sánh.

## 4. Từ khung hình đến quyết định của cán bộ

[SỐ LIỆU THỰC NGHIỆM: [lượt demo tách riêng](demo.json), [kiểm thử giao diện và API](review.json), [màn hình 4 hồ sơ](Dashboard_18.png), [so hai ảnh](So_anh_18.png)]

1. Chạy lệnh monitor của bản đóng gói trên cảnh 01 trong thư mục mới. Đủ 4 hồ sơ chờ duyệt, 12 JPEG, 4 mã băm ảnh có lớp phủ khớp.
2. Sao chép CSDL và ảnh của lượt 10 phút. Trình duyệt Edge chạy cục bộ đăng nhập cán bộ, so ảnh và kiểm tra SHA-256, xác nhận hồ sơ 1, bác bỏ hồ sơ 2 rồi đánh dấu hồ sơ 1 đã xử lý.
3. Qua API, đội trưởng mở lại hồ sơ 2. Nhật ký đủ 4 thay đổi. Bản sao có 3 chờ duyệt, 1 đã xử lý. Khách chưa đăng nhập nhận HTTP 401, quản trị viên duyệt hồ sơ nhận 403, cập nhật dựa trên trạng thái cũ nhận 409 và cán bộ tự mở lại nhận 403.
4. Thay đổi một ảnh lớp phủ trên bản sao cho kết quả `HASH_MISMATCH_TAMPERED`. Kiểm tra lại dữ liệu gốc còn 4 chờ duyệt và 12 ảnh nguyên vẹn.

[ĐÃ XÁC MINH TRONG CODE: src/database/db.py:253–290, src/dashboard/web_app.py:4778–4838] Dashboard so SHA-256 của ảnh lớp phủ với giá trị lưu cục bộ. Phép thử còn đối chiếu riêng ảnh gốc và ảnh cắt với dữ liệu nguồn. Cơ chế này không cung cấp chữ ký số hay xác thực xuất xứ camera.

## 5. Phạm vi chốt bản trình diễn

[SỐ LIỆU THỰC NGHIỆM: [pytest.txt](pytest.txt)] **357 kiểm thử đạt**, gồm bộ kiểm thử ứng dụng và các mục 14–18. Máy đo dùng Python 3.12.16 với thư viện có sẵn từ môi trường dự án. Chưa kiểm chứng cài mới trên máy khác.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Chưa đo Raspberry Pi 4 ARM64, RTSP hiện trường, tải ban đêm kéo dài, chạy 24/7 hoặc báo sai/camera/ngày. Không có dữ liệu CCTV thực địa trong bộ này. Ứng dụng lưu ảnh không che mặt hay biển số và dùng tài khoản mẫu. Chỉ trình diễn trên máy cục bộ với dữ liệu AI. Người dùng quyết định sau khi xem hồ sơ.
