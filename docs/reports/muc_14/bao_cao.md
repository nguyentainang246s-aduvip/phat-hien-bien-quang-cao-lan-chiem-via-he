# Mục 14 · Kiểm thử toàn hệ thống trên 7 video AI

**Kết luận cho đồ án.** Giữ cấu hình toàn khung làm mặc định. Bật cắt ROI riêng cho camera có vùng đã kiểm tra khi cần bám biển nhỏ hoặc xa. Hai lượt đều phát cảnh báo ở đúng 16 vị trí dự kiến. Cắt ROI giúp báo sớm hơn ở hai vị trí, đồng thời giảm thông lượng đo được 24,7%. Kết quả này chưa đủ để quyết định huấn luyện lại.

[SỐ LIỆU THỰC NGHIỆM: [summary.json](summary.json), [alerts.csv](alerts.csv), [signs.csv](signs.csv)] [ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:59–61]

## 1. Phạm vi và cách chấm

- **Nguồn.** 7 video do AI tạo, 68 giây, cùng bộ đã xem ở mục 13.5 và 13.6. Clip 01–06 dài 10 giây ở 1280 × 720. Clip 07 dài 8 giây ở 1920 × 1080. Tất cả có tốc độ 24 khung/s. Trước và sau phép chạy, kiểm tra SHA-256 từng video và từng tệp ROI, ID camera, kích thước và số khung. [SỐ LIỆU THỰC NGHIỆM: [monitor.json](monitor.json)] [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_14/monitor.py:48–66,147–169]
- **Cấu hình.** CPU Intel Core i5-10300H, ONNX Runtime 1.30.0, OpenCV 5.0.0, Python 3.12.16. Dùng `models/best.onnx`, kích thước cơ sở 640 px, xác nhận 960 px, bỏ qua 2 khung sau mỗi lần suy luận. Có 8 lượt AI trên mỗi giây video. A xử lý toàn khung. B cắt hình chữ nhật quanh ROI có đệm. Cả hai đều áp dụng cùng đa giác khi xét vị trí. [ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:20–26,37–50,59–61,94–95] [SỐ LIỆU THỰC NGHIỆM: [monitor.json](monitor.json), [môi trường](environment.json)]
- **Phép chạy.** Gọi `main.main` với `monitor --headless --no-sync`. Ghi lại kết quả thật trước và sau ByteTrack, bộ xác minh và bộ ghi hồ sơ. Thứ tự A/B đổi theo clip chẵn lẻ. Hai cơ sở dữ liệu và hai cây ảnh tách riêng. Không dùng chế độ ép lưu. [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_14/monitor.py:77–169, main.py:332–375]
- **Đơn vị chấm.** Mỗi vị trí trong mỗi video được kỳ vọng có tối đa một cảnh báo. 29 vị trí gồm 16 biển tĩnh trong ROI, 7 ngoài ROI, 1 biển di chuyển và 5 vị trí còn cần xem xét. Hộp dự đoán ghép vào vị trí có IoU cao nhất từ 0,30. Nội suy đường đi của biển `02.M` trong phạm vi có nhãn. Đếm riêng cảnh báo trùng, chưa ghép được và thuộc nhóm cần xem xét. Ngưỡng IoU ghép hộp khác với tỷ lệ giao vỉa hè tính trên diện tích hộp. [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_13_5/measure.py:21–45,74–120, docs/reports/muc_14/evaluate.py:20–30, src/violation/checker.py:67–86] [SỐ LIỆU THỰC NGHIỆM: [vị trí tham chiếu](../muc_13_5/references.json)]
- **Giới hạn.** Vị trí dự kiến đã được rà bằng chính các video và quy tắc ROI này. Phép thử chứng minh khả năng tái lập trên các tình huống đã biết. Chưa có nhãn độc lập cho mọi vật thể trong từng khung hình, dữ liệu CCTV thực địa, thống kê theo camera/ngày, chạy bền hay số đo Raspberry Pi 4. [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]

## 2. Kết quả đối chiếu

| Chỉ số | A · Toàn khung | B · Cắt ROI |
|---|---:|---:|
| Vị trí cần báo có ít nhất một cảnh báo (TP) | 16/16 | 16/16 |
| Vị trí cần báo bị sót (FN) | 0 | 0 |
| Cảnh báo trên 8 vị trí đối chứng (FP) | 0 | 0 |
| Cảnh báo trùng / cần xem xét / chưa ghép được | 0 / 0 / 0 | 0 / 0 / 0 |
| Vị trí có ít nhất một lượt bám thật | 19/29 | 23/29 |
| Lượt bám thật cộng theo vị trí | 1.354 | 1.480 |
| Lượt bám chưa ghép được vị trí, không báo | 26 | 12 |
| Khung nguồn / lượt AI / lượt 960 px | 1.632 / 544 / 18 | 1.632 / 544 / 15 |
| Thời gian từ lần đọc đầu đến hết tệp, cộng 7 lần | 26,22 s | 34,81 s |
| Khung nguồn/s, tính cả khung bỏ qua AI | 62,25 | 46,89 |
| Lượt AI/s trong vòng xử lý | 20,75 | 15,63 |
| Khung nguồn/s nếu tính cả khởi tạo và kết thúc từng phiên | 57,11 | 44,02 |

[SỐ LIỆU THỰC NGHIỆM: [summary.json](summary.json), [signs.csv](signs.csv), [monitor.json](monitor.json)] Mỗi chế độ chạy một lần trên mỗi video. Tốc độ bằng tổng số khung hoặc lượt AI chia tổng thời gian, gồm đọc tệp, suy luận, bám vết, ghi ảnh và SQLite cùng chi phí ghi nhận quan sát trong RAM. Thời gian xuất JSON nằm ngoài vòng đo. Đây là thông lượng xử lý tệp trên CPU, không dùng làm tốc độ suy luận từng khung, FPS trình phát Web hoặc dự báo hiệu năng Pi 4. [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_14/monitor.py:86–97,126–144, docs/reports/muc_14/evaluate.py:149–164]

| Video | Số hồ sơ A / B | Khung/s A / B | Quan sát đáng chú ý |
|---|---:|---:|---|
| 01 · Ban ngày | 4 / 4 | 68,39 / 48,27 | Biển đỏ xa `01.7` báo lúc 3,875 s ở A và 3,000 s ở B. |
| 02 · Biển di chuyển | 1 / 1 | 77,20 / 54,46 | Cảnh báo thuộc biển Bánh mì. B bám biển Trà sữa ở 42/44 lượt, gắn cờ di chuyển 37 lượt, tích lũy tối đa 0,50 s. |
| 03 · Xe tải che biển | 4 / 4 | 69,35 / 51,40 | Sửa xe báo ở khung 73 trước lúc bị che gần hết. Mỗi chế độ ghi một hồ sơ cho biển này. |
| 04 · Ngoài vùng | 0 / 0 | 77,81 / 58,97 | B bám Giày dép ở 47/80 lượt. Diện tích giao ROI lớn nhất bằng 0%. |
| 05 · Ban đêm | 1 / 1 | 48,30 / 37,42 | B bám Cháo đêm ở 41/80 lượt, giao ROI 0%. Bún riêu giảm từ 80 xuống 71 lượt bám thật, vẫn có cảnh báo. |
| 06 · Nắng và bóng cây | 2 / 2 | 63,41 / 48,24 | Cà phê và Nước mía cùng được bám 80/80 lượt ở cả A và B. |
| 07 · Đường ướt, đông xe | 4 / 4 | 44,66 / 36,23 | Ép kính báo lúc 3,250 s ở A và 3,000 s ở B. Không suy diễn cường độ mưa từ mặt đường ướt. |

[SỐ LIỆU THỰC NGHIỆM: [alerts.csv](alerts.csv), [signs.csv](signs.csv), [summary.json](summary.json)] Mốc phát cảnh báo tính bằng `(số thứ tự khung − 1) / 24`. Thời điểm SQLite phản ánh lúc ghi hồ sơ trên máy thử. Cả 32 sự kiện A và B trùng mục 13.6 theo các trường đã ghi. Không cộng hai chế độ thành 32 biển độc lập. Kiểm tra chéo bằng công thức IoU riêng ở ngưỡng 0,50 cho mỗi cảnh báo đúng một hộp mốc tĩnh. IoU nhỏ nhất là 0,5083 ở A và 0,5360 ở B, cùng thuộc Sửa xe. [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_14/verify.py:10–74] [SỐ LIỆU THỰC NGHIỆM: [checks.json](checks.json)]

**Bốn vị trí bám thêm ở B** gồm Giày dép, Cháo đêm, Trắng sát cửa và Bảng xa sau biển đỏ. Hai vị trí đầu ở ngoài ROI. Hai vị trí sau còn tranh cãi. Trắng sát cửa có 52/80 lượt bám, giao ROI tối đa 17,3%, dưới ngưỡng cấu hình 30%. B vẫn không có lượt bám thật ở 6 vị trí, gồm 4 ngoài vùng và 2 chưa rõ. Riêng `04.X1` bên kia đường nằm ngoài khung cắt trong cả 80 lượt. Không dùng kết quả 16/16 để kết luận mô hình phát hiện mọi biển nhỏ. [SỐ LIỆU THỰC NGHIỆM: [signs.csv](signs.csv)] [ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:37]

**Khi xe tải đi qua**, ở B, ID 4 đã xác nhận lúc 3,00 s. Thời gian quan sát giữ nguyên ở 3,38 s từ khung 82 qua các lượt chỉ giữ hộp 85–97. ID 4 vắng ở các lượt 100–124, xuất hiện lại ở khung 127 với bộ đếm 0,00 s và có quan sát thật ở khung 133. Tình huống này không chứng minh hệ thống tích lũy đủ 3 giây khi bị che kín trước thời điểm xác nhận. [SỐ LIỆU THỰC NGHIỆM: [checks.json](checks.json)] [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:155–167]

## 3. Hồ sơ, Dashboard và phân quyền

1. **Hai đường chạy dòng lệnh.** SQLite ở chế độ WAL, kiểm tra toàn vẹn đạt ở cả hai DB. Đối chiếu theo camera, ID và tọa độ hộp, kiểm tra điểm tin cậy, phần trăm giao, trạng thái chờ duyệt và cả 96 đường dẫn ảnh. 32 ảnh toàn cảnh khớp SHA-256 trong DB. Mã hóa lại khung video nguồn và phần cắt bằng OpenCV cho kết quả khớp từng byte qua SHA-256 với 64 ảnh còn lại. Có 72 giá trị băm khác nhau vì một số hồ sơ cùng dùng khung gốc. Mã băm đủ 64 ký tự do ứng dụng lưu trong DB chỉ bảo vệ ảnh toàn cảnh có lớp phủ. [SỐ LIỆU THỰC NGHIỆM: [evidence.csv](evidence.csv), [checks.json](checks.json)] [ĐÃ XÁC MINH TRONG CODE: src/evidence/saver.py:139–190, src/database/db.py:253–298, docs/reports/muc_14/evaluate.py:39–90]
2. **Phát Web qua HTTP cục bộ.** Dùng cơ sở dữ liệu tạm mới, đăng nhập vai trò cán bộ, bật cắt ROI cho cả 7 clip. Nhận 1.872 khung MJPEG gồm một vòng lặp bổ sung của clip 01. Ghi 16 hồ sơ, khớp camera, ID, hộp và số đo của B. Đọc qua HTTP đủ 48 ảnh. Đối chiếu ảnh gốc và ảnh cắt với B, ảnh toàn cảnh với băm của chính phiên Web vì thời điểm ghi khác. Vòng thứ hai của 01 chặn 4 lượt trùng, không thêm hồ sơ. [SỐ LIỆU THỰC NGHIỆM: [dashboard.json](dashboard.json)] [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_14/dashboard_check.py:65–92,143–199, src/database/db.py:316–330]
3. **Thẩm định.** Khách sửa trạng thái nhận HTTP 401, quản trị viên nhận 403. Cán bộ xác nhận, hoàn thành và bác bỏ có lý do. Yêu cầu cũ bị từ chối với 409. Cán bộ không mở lại hồ sơ đã bác bỏ, đội trưởng làm được. Bốn thay đổi hợp lệ có bốn dòng nhật ký tương ứng. Đổi nội dung bản sao ảnh toàn cảnh trả `HASH_MISMATCH_TAMPERED`. [SỐ LIỆU THỰC NGHIỆM: [dashboard.json](dashboard.json)] [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4763–4845, docs/reports/muc_14/dashboard_check.py:95–140]
4. **Thử giao diện Edge.** Trên một bản sao khác của B, đăng nhập, xem ảnh, kiểm tra SHA-256, xác nhận một hồ sơ, bác bỏ một hồ sơ và kiểm tra bộ lọc. Bản sao có 14 chờ duyệt, 1 xác nhận và 1 bác bỏ. DB B ban đầu vẫn còn 16 chờ duyệt. [SỐ LIỆU THỰC NGHIỆM: [dashboard_ui.json](dashboard_ui.json)]
5. **Giới hạn quyền xem.** Trong phiên thử trên `127.0.0.1`, khách chưa đăng nhập đọc được danh sách 16 hồ sơ và tải được ảnh gốc đã thử. Quyền duyệt được kiểm soát riêng. Khi demo nên dùng dữ liệu mô phỏng trên máy cá nhân. Trước khi chia sẻ qua mạng cần quyết định và kiểm soát quyền xem danh sách, ảnh và kết quả xác minh ở phía máy chủ. [SỐ LIỆU THỰC NGHIỆM: [dashboard.json](dashboard.json)] [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4292–4307,4410–4459,4541–4548] [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]

## 4. Dùng khi bảo vệ và tái lập

Mở `Doi_chieu_14.html` bằng trình duyệt trên máy. Chọn video 04 và 05 để giải thích sự khác nhau giữa nhìn thấy biển và phát cảnh báo. Chọn video 03, biển Sửa xe, chuyển các mốc thời gian rồi mở ảnh hồ sơ. Viền xanh thể hiện vị trí tham chiếu, viền vàng là ROI. Ảnh có chữ CCTV vẫn là đầu ra thử trên video AI. Tệp HTML nhúng ảnh gốc và ảnh hồ sơ, dùng nội bộ.

[SỐ LIỆU THỰC NGHIỆM: [pytest.txt](pytest.txt), [ui_result.txt](ui_result.txt)] 291 kiểm thử đạt, gồm 285 kiểm thử hệ thống và 6 ca mục 14. Đã mở 58 tổ hợp vị trí và chế độ, xem 96 ảnh, thử mốc thời gian, hộp phóng to và màn hình hẹp 380 px trên Edge.

Chạy từ thư mục gốc bằng môi trường dự án, dùng thư mục đầu ra mới. Các phép đối chiếu dùng `assert` nên chạy Python ở chế độ thông thường. Hai bước giao diện cần Node.js, Playwright và Edge. Bộ pytest mục 14 kiểm tra các bảng đã lưu cùng mã nguồn. Muốn kiểm tra kết quả vừa xuất, dùng `verify.py` với đúng thư mục `--out`.

```powershell
$out = 'artifacts/runs/muc_14'
python docs/reports/muc_14/monitor.py --out $out
python docs/reports/muc_14/evaluate.py --out $out
python docs/reports/muc_14/dashboard_check.py --out $out
python docs/reports/muc_14/dashboard_ui.py --out $out
python docs/reports/muc_14/build_review.py --out $out
node docs/reports/muc_14/test_review.cjs $out
python docs/reports/muc_14/verify.py --out $out
python -m pytest -q tests/ docs/reports/muc_14/test_stage14.py
```

Gói ZIP kèm theo đủ ảnh CLI, 14 tệp theo dõi, bảng số liệu, trang HTML, ảnh chụp giao diện và mã kiểm tra. Có thể kiểm tra ngoại tuyến sau giải nén bằng `python verify.py --out .` từ thư mục chứa tệp này. Không đóng gói DB, phiên đăng nhập, mô hình hay video nguồn. Muốn chạy lại toàn bộ cần workspace có dữ liệu và mã của các mục trước.
