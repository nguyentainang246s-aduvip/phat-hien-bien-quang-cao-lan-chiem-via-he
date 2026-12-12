# DATN20224083 v2.0 · Mục 02 · Đồng bộ cấu hình

**Kết luận — Đạt mục 02.** Đã sửa đường truyền tham số từ YAML đến các chế độ chạy. 20 ca hồi quy mới đều đạt. Kết quả trên 18 dòng chấm của ba clip mô phỏng có nhãn khớp mốc Mục 01. Tất cả các phép đo trong báo cáo này dùng CPU Intel Core i5-10300H trên Windows với Python 3.12.10. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, pytest.txt]

[Mốc Mục 01](../baseline_01_16e2e2d0/bao_cao.md) · [Kết quả, lệnh và mã băm](kiem_chung.json) · [Nhật ký kiểm thử](pytest.txt)

## Cách dùng sau khi sửa

| Khi muốn thay đổi | Nơi chỉnh và tác dụng |
|---|---|
| Ngưỡng và đường dẫn chung | Chỉnh `configs/settings.yaml` rồi khởi động lại phiên. Giá trị truyền rõ trên CLI ưu tiên hơn YAML. Khóa thiếu được điền bằng mặc định, giá trị sai kiểu hoặc ngoài miền đã quy định gây lỗi. Số 0 hợp lệ vẫn có hiệu lực. `--config` vẫn chọn tệp ROI. [ĐÃ XÁC MINH TRONG CODE: main.py:64–84, 549–552] [ĐÃ XÁC MINH TRONG CODE: src/utils/config_loader.py:37–140] |
| Mô hình | `--model models/best.pt` buộc dùng PT kể cả khi có `--edge` hoặc `--onnx`. Thiếu tệp chỉ định sẽ báo lỗi. Khi tự chọn, chương trình ưu tiên ONNX theo cờ hoặc `performance.use_onnx`, dùng tệp còn lại nếu tệp ưu tiên thiếu. `--edge` giữ kích thước và số khung bỏ qua, `--no-sync` thắng cờ đồng bộ. [ĐÃ XÁC MINH TRONG CODE: main.py:64–84] [ĐÃ XÁC MINH TRONG CODE: src/utils/config_loader.py:143–160] |
| Bám vết và chuyển động | Chỉnh ByteTrack tại `configs/bytetrack_custom.yaml`. Độ dời tâm chỉ khai báo tại `enhancements.motion_filter.max_displacement_pixels` với 40 px. Đọc được khóa chuyển động cũ nếu mục mới thiếu. Ngưỡng kích hoạt 0,22 và duy trì 0,08 là hai tham số riêng. [ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:32–75] [ĐÃ XÁC MINH TRONG CODE: src/utils/config_loader.py:66–111, 194–231, 249–286] |
| Thư mục ảnh và SQLite | `--db` và `--evidence-dir` ghi đè hai đường dẫn YAML. Dashboard mở DB khi khởi động và dùng bản cấu hình riêng cho từng yêu cầu phát. Chỉ đường dẫn ảnh trong các thư mục cho phép được phục vụ. [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:45–100, 5539–5549, 5593–5629, 6098–6103] |
| Đánh giá và đo tốc độ | Báo cáo đọc tham số từ tracker, checker và verifier đã tạo. Benchmark so tốc độ PT/ONNX trên từng khung, do đó luôn dùng `frame_skip=0`. CLI từ chối yêu cầu bỏ khung khác 0 trong chế độ này. Mức bỏ khung riêng của hai cấu hình thử Pi lấy từ `performance.pi4_frame_skip`. [ĐÃ XÁC MINH TRONG CODE: src/utils/config_loader.py:168–184] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:417, 648–652, 819–823] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/benchmark.py:96–97, 290] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/stress_test_synthetic.py:79–83, 265] [ĐÃ XÁC MINH TRONG CODE: deploy/pi4/benchmark_pi4.py:260–269] [ĐÃ XÁC MINH TRONG CODE: main.py:596–611] |

Đã bỏ các tùy chọn YAML từng không điều khiển hành vi thực thi như `default_id`, `buffer_flush`, `denominator` và `format`. Ghi phiên bản hệ thống 2.0 riêng với phiên bản trọng số. [ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:6–23, 36–39, 93–100]

**Lưu ý khi tạo demo.** Script dùng lại chế độ monitor, đã bỏ lời gọi làm mờ cũ. Nếu bỏ hai cờ đường dẫn, script sẽ ghi vào DB và thư mục ảnh trong YAML. Khi cần tách một buổi demo, dùng tên mới cho cả hai đầu ra, ví dụ lệnh sau chạy từ thư mục gốc dự án. [ĐÃ XÁC MINH TRONG CODE: scripts/seed_today_violations.py:13–35] [ĐÃ XÁC MINH TRONG CODE: main.py:164–173]

~~~powershell
python scripts/seed_today_violations.py --db data/demo_02.db --evidence-dir artifacts/demo_02
~~~

## Đối chiếu kết quả

[SỐ LIỆU THỰC NGHIỆM: ../baseline_01_16e2e2d0/baseline.json, kiem_chung.json, pytest.txt]

| Phép kiểm | Mục 01 | Mục 02 |
|---|---|---|
| pytest | 33 đạt, 1 bỏ qua | 53 đạt, 1 bỏ qua, 0 lỗi, 0 cảnh báo được báo |
| ROI B, ba video có nhãn | 13 TP, 2 FP, 1 FN, 2 TN | Khớp 18/18 dòng, gồm 16 nhãn và 2 FP ngoài nhãn. Ba lượt đều cho cùng các số đếm |
| Precision / Recall / F1 của B | 86,67% / 92,86% / 89,66% | 86,67% / 92,86% / 89,66% |
| F1 của ROI A | 85,71% | 85,71% |
| Thử tải ba video thiếu nhãn | 27 track xác nhận, 26 cảnh báo sau khử trùng | 27 và 26, chia theo ba video là 9, 5, 12 |
| Monitor trên DB mới | 15 hồ sơ, 45 ảnh | 15 hồ sơ chờ duyệt (4, 5, 6), đủ 45 ảnh. SHA-256 ảnh records khớp 15/15 |
| Script demo với DB riêng | Còn lời gọi tham số cũ | 15 hồ sơ, 45 ảnh. SHA-256 ảnh records khớp 15/15 |
| PT / ONNX, mỗi mô hình 100 khung | 18,0 / 25,3 FPS | 21,6 / 27,4 FPS. Mỗi lượt ghi nhận 439 lần thỏa điều kiện không gian, 4 cảnh báo mới |

**Cách đọc.** Chênh lệch tốc độ giữa hai lần đo ngắn chưa đủ để kết luận bản sửa tăng tốc. 439 lần thỏa điều kiện theo khung có thể chứa nhiều lần lặp cùng một đối tượng. Không dùng số đó tính tỷ lệ báo sai. Số hồ sơ chờ duyệt gồm cả dự đoán sai. Ba clip thử tải chưa có nhãn chỉ dùng để đối chiếu hành vi. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json]

**Kiểm tra thêm.** Có chạy một clip với YAML riêng dùng PT, kích thước 512, bỏ 79 khung, độ tin cậy 0,31, ngưỡng giao 0,46 và xác nhận 4,5 giây. Ca này kiểm tra truyền tham số. Ca Dashboard gọi trực tiếp trình xử lý HTTP với dữ liệu giả lập, kiểm tra `skip=0`, từ chối số âm và đọc ảnh từ đường dẫn có dấu. [ĐÃ XÁC MINH TRONG CODE: tests/test_configuration.py:160–206] [SỐ LIỆU THỰC NGHIỆM: pytest.txt]

**Bảo toàn dữ liệu.** Chạy các thao tác có ghi dữ liệu trên bản sao tạm, với DB monitor và DB demo tách riêng. Mỗi DB qua `PRAGMA integrity_check`. Kiểm tra liên kết và phần mở đầu JPEG của cả ba lớp ảnh. Mã băm lưu trong DB được đối chiếu với ảnh records. Mã băm của trọng số, ROI, nhãn, dữ liệu, DB chính, ảnh và báo cáo cũ được so với mốc trước sửa. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json]

## Phạm vi còn lại

- Bài kiểm thử ảnh tĩnh ở `tests/test_main_cli.py:26` tiếp tục bị bỏ qua do thiếu tệp ảnh định sẵn. Giữ nguyên bài kiểm thử để xử lý đúng mục. [SỐ LIỆU THỰC NGHIỆM: pytest.txt]
- Sáu clip đều là mô phỏng AI theo thông tin chủ dự án. Một số câu mô tả nguồn clip trong trình xuất báo cáo cũ vẫn cần hiệu chỉnh ở mục dữ liệu. Chỉ dùng các chỉ số trên để kiểm tra hồi quy. [ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:1062] [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]
- Thử ba cấu hình 640/2, 640/11 và 960/11 trên Windows, mỗi cấu hình 24 khung. Chưa đo Raspberry Pi 4, camera RTSP thật, chạy bền 24 giờ hoặc toàn bộ giao diện bằng trình duyệt. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json] [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]
