# DATN20224083 v2.0 · Mục 01 · Mốc kiểm chứng sau khi bỏ YuNet

**Ngày 12/12/2026 · Git `16e2e2d0b98523432d134e00875a11a185d94239` · Windows x64 · CPU cục bộ**

**Kết luận nghiệm thu mục 01 — Đạt.** Đã chạy lại kiểm thử, đối chiếu từng kết quả với dữ liệu lịch sử, kiểm tra bộ ảnh và xác lập mốc trước sửa. Chỉ tạo hồ sơ kiểm toán riêng. Chưa sửa mã, ngưỡng, nhãn, báo cáo cũ hay triển khai mục 02.

**Phạm vi kết luận** — Hệ thống hỗ trợ con người xét duyệt, với 6 video mô phỏng AI. F1 **89,66%** tái lập được theo bộ chấm hiện hành trên **3 clip có nhãn**. Cách ghép theo thời gian và cách ghi nhận mẫu âm còn hạn chế. Không dùng số này để dự báo kết quả ngoài đường. [SỐ LIỆU THỰC NGHIỆM: baseline.json, doi_chieu.csv]

## 1. Hồ sơ kiểm chứng

| Tệp | Cách dùng |
|---|---|
| [baseline.json](baseline.json) | Dùng `measurements.primary` làm mốc chính, `archived` cho số cũ, `control` cho lượt đối chiếu. Xem thêm `probes`, `inputs`, `inspection`, `guard`. |
| [doi_chieu.csv](doi_chieu.csv) | 16 dòng nhãn và 2 dòng FP bổ sung. Có ID ghép, thời điểm xuất hiện, khung xác nhận đầu tiên và kết quả gốc. |
| [nhat_ky.txt](nhat_ky.txt) | Nhật ký pytest, hai benchmark, stress, monitor, ca ảnh tĩnh và trích chuyển trạng thái. Giữ nguyên thông điệp tự sinh để truy vết. Phần 3 dưới đây giải thích các nhãn dễ gây nhầm. |
| [inputs.sha256](inputs.sha256) | Mã băm 119 tệp nguồn, dữ liệu, mô hình, cấu hình và tài liệu đối chiếu. Đường dẫn tính từ thư mục gốc dự án. |

**Môi trường.** Dùng chính `.venv` Python 3.12.10, Windows 11, Intel Core i5-10300H. 13/13 phiên bản ghim trong `requirements.txt` khớp môi trường. Ultralytics 8.4.152, ONNX Runtime 1.30.0 với CPUExecutionProvider, OpenCV 5.0.0.93, Torch 2.14.0, pytest 9.1.1. Lượt phụ dùng Python 3.12.16 và các thư viện của dự án do sandbox ban đầu không đọc được Python nền. Đã kiểm tra lại quyền truy cập và chạy độc lập bằng 3.12.10 trên bản sao sạch, không mang theo cache hoặc DB cũ. [SỐ LIỆU THỰC NGHIỆM: baseline.json, nhat_ky.txt]

**Bảo toàn dữ liệu.** So khớp SHA-256 của 1.503 tệp có sẵn trong phạm vi theo dõi, gồm DB chính, 824 tệp trong thư mục bằng chứng, 553 tệp trong thư mục đánh giá, mã nguồn, mô hình và các báo cáo đã có. Không sao chép DB thật sang môi trường chạy. Mỗi lần đánh giá xuất vào thư mục tạm riêng. [SỐ LIỆU THỰC NGHIỆM: baseline.json, mục guard]

## 2. Kiểm thử, mô hình và đầu vào

| Phép kiểm | Kết quả |
|---|---|
| pytest trong .venv | 34 bài được thu thập, **33 đạt, 1 bỏ qua, 0 lỗi, 0 cảnh báo được pytest báo cáo**, 29,25 s. Lượt đối chiếu 3.12.16 cũng 33 đạt, 1 bỏ qua. |
| Bài bị bỏ qua | `test_main_monitor_image_headless` thiếu ảnh `data/images/Duck-ai-image-2026-09-14-09-20 (1).jpeg`. Ca bổ sung dùng PNG sẵn có và DB riêng, không đổi trạng thái pytest. |
| Mô hình | Chỉ có `best.pt` 5.441.861 byte và `best.onnx` 10.102.761 byte. Cả hai đã suy luận trong benchmark. ONNX checker đạt, opset 18, đầu vào động, đầu ra [batch, 300, 6], một lớp `bien-quang-cao`. |
| Video | Giải mã 1.440/1.440 khung, mỗi clip 1280×720, 24 FPS, 240 khung, 10 s. Cả 6 có chuỗi metadata `Created by Google Generative AI.` phù hợp nguồn do tác giả xác nhận. Không suy ra địa điểm quay từ metadata này. |
| ROI | 12 cấu hình có đa giác hợp lệ và các đỉnh nằm trong kích thước khai báo. 6 ROI dùng cho 6 clip khớp 1280×720. ROI mặc định video 1 và phiên bản B trùng SHA-256. Kết quả này chỉ xác minh hình học, chưa thẩm định ranh giới từng cảnh. |
| Nhãn | 16 mã riêng biệt, 14 VIOLATION và 2 NORMAL. Hộp và thời lượng đều nằm trong giới hạn. 7/7 hash cấu hình trong báo cáo chính và 3/3 hash ROI stress khớp tệp trên đĩa. |
| Thiếu sáng | Không khung nào trong 1.440 khung có độ sáng trung bình dưới 65 theo lấy mẫu bước 4. Chưa có cơ sở đánh giá hiệu quả CLAHE từ clip gốc. |

[SỐ LIỆU THỰC NGHIỆM: baseline.json, nhat_ky.txt, inputs.sha256] [ĐÃ XÁC MINH TRONG CODE: tests/test_main_cli.py:26–29] [ĐÃ XÁC MINH TRONG CODE: src/tracking/tracker.py:175–192]

### Đối chiếu sau khi gỡ YuNet

- Không thấy YuNet, FaceDetectorYN hay cờ làm mờ trong mã đang chạy ở `main.py`, `src/`, cấu hình, kiểm thử và bộ cài Pi 4. Tìm thấy **một lời gọi cũ trong script phụ** và **một mô tả sai trong README**. Xem mục 4. [SỐ LIỆU THỰC NGHIỆM: baseline.json, mục inspection.privacy_references]
- Báo cáo 3 PDF có 6 trang. Phần văn bản chính của DOCX và chữ trích từ PDF đều có câu nói rõ chưa tích hợp tự động làm mờ, phù hợp mục giới hạn, ở trang 6 bản PDF. Chưa đánh giá bố cục hay chữ nằm trong hình. [SỐ LIỆU THỰC NGHIỆM: baseline.json, mục inspection.doc_text] [ĐÃ XÁC MINH TRONG CODE: docs/overview/known_limitations.md:27–30]

## 3. Kết quả đóng băng trước sửa

### 3.1. Ba clip có Ground Truth

| Cấu hình | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| ROI A, thay riêng clip 1 | 12 | 2 | 2 | 2 | 85,71% | 85,71% | 85,71% |
| ROI B, báo cáo 11/12 | 13 | 2 | 1 | 2 | 86,67% | 92,86% | 89,66% |
| **ROI B, đo lại 12/12** | **13** | **2** | **1** | **2** | **86,67%** | **92,86%** | **89,66%** |

Ba lượt B có cùng ma trận kết quả. Toàn bộ 18 dòng đánh giá B của lần xuất mới khớp bản cũ, gồm 16 nhãn và 2 track xác nhận không ghép được. Tracker thực tế sinh **23 track**. Khoảng Wilson 95% theo bộ chấm cho Precision là 62,12–96,26%, Recall là 68,53–98,73%. Lặp cùng video chỉ kiểm tra độ lặp lại. Không nhân cỡ mẫu lên ba lần. [SỐ LIỆU THỰC NGHIỆM: baseline.json, doi_chieu.csv, artifacts/evaluation/system_eval_results.json]

| Video | Số nhãn | Track | CONFIRMED | Hồ sơ pending | Ghi chú theo bộ chấm |
|---|---:|---:|---:|---:|---|
| video test.mp4 | 5 | 7 | 4 | 4 | 4 TP và 1 TN |
| videotesst2.mp4 | 5 | 5 | 5 | 5 | 4 TP, 1 FP track 4, 1 FN V2_OBJ_8 |
| video test3.mp4 | 6 | 11 | 6 | 6 | 5 TP, 1 FP track 5, 1 TN chưa ghép track |

[SỐ LIỆU THỰC NGHIỆM: doi_chieu.csv, baseline.json, mục measurements.tracks và measurements.monitor]

### 3.2. Ba clip thử tải không có nhãn

| Video | Số vùng | Track | CONFIRMED | Cảnh báo mới | Hộp dự đoán bị loại khỏi thống kê | FPS đọc và xử lý tệp |
|---|---:|---:|---:|---:|---:|---:|
| videotest4.mp4 | 2 | 13 | 10 | 9 | 6 | 55,8 |
| videotest5.mp4 | 1 | 5 | 5 | 5 | 5 | 62,2 |
| videotest6.mp4 | 2 | 16 | 12 | 12 | 52 | 51,5 |

Tổng cộng **27 track xác nhận và 26 cảnh báo mới**. Tổng khớp báo cáo cũ. Chênh lệch một cảnh báo chưa chứng minh một báo giả đã bị loại. Không tính Precision, Recall hay F1 cho ba clip này. [SỐ LIỆU THỰC NGHIỆM: baseline.json, artifacts/evaluation/synthetic_stress_test_results.json] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/stress_test_synthetic.py:136–161]

### 3.3. Tốc độ CPU

Cùng 100 khung đầu `video test.mp4`, ROI mặc định trùng B, khởi động 3 khung rồi tua lại, suy luận mỗi khung, không ghi SQLite hay JPEG trong vòng đo. Mỗi backend một lượt. [ĐÃ XÁC MINH TRONG CODE: src/evaluation/benchmark.py:224–281]

| Mô hình | FPS trung bình | Thấp nhất / cao nhất | Đọc | AI + tracking | Hình học | Thời gian | Vẽ ROI | Tổng ± SD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| best.onnx | 25,3 | 11,7 / 30,3 | 2,43 | 32,75 | 1,36 | 0,78 | 2,21 | 39,53 ± 9,72 |
| best.pt | 18,0 | 8,6 / 22,0 | 2,14 | 49,17 | 1,38 | 0,77 | 2,10 | 55,56 ± 12,73 |

Các cột thời gian tính bằng ms/khung. ONNX đạt tốc độ trung bình cao hơn trong lượt này. Tốc độ có biến động. Chưa có số đo Pi 4. [SỐ LIỆU THỰC NGHIỆM: baseline.json, nhat_ky.txt]

- Báo cáo benchmark cũ ghi 22,7 FPS, 44,04 ms, 339 lượt đạt điều kiện không gian và 3 sự kiện. Lần này cả hai backend đều cho **439 lượt và 4 sự kiện**. Không tái lập được hai số đếm cũ. Báo cáo cũ chưa đủ thông tin để quy nguyên nhân cho mô hình, ROI hoặc việc gỡ YuNet. Tỷ lệ 99,1% trong cả hai trường hợp là mức giảm số lượt đếm, không đo tỷ lệ báo sai. [SỐ LIỆU THỰC NGHIỆM: artifacts/evaluation/benchmark_report.md, nhat_ky.txt] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/benchmark.py:250–267] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/benchmark.py:317–324]
- Chương trình chấm ba video dùng `frame_skip=2`, tương ứng 80 lần suy luận/clip, 8 lần/giây nội dung. Thông lượng trung bình theo ba clip lần lượt 64,5 / 64,7 / 53,9 khung nguồn mỗi giây máy ở ba lượt B. Lượt 1, trung bình AI + tracker 33,78 ms và khung có suy luận 38,75 ms sau khởi động. Không dùng FPS đọc cả khung bỏ qua làm FPS suy luận. [SỐ LIỆU THỰC NGHIỆM: baseline.json, mục measurements.primary] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:447–470] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:559–585]

### 3.4. Hồ sơ và ảnh

- Video chạy qua `main.py` trong DB riêng cho **15 pending**, 45/45 JPEG giải mã được, 45 đường dẫn hợp lệ, 15/15 SHA-256 ảnh toàn cảnh khớp DB. Tổng 12.345.909 byte. SQLite `integrity_check` trả `ok`. [SỐ LIỆU THỰC NGHIỆM: baseline.json, mục measurements.monitor]
- Đã đọc lại khung 73 từng clip, dùng tọa độ trong SQLite để cắt và mã hóa lại JPEG. Cả 15 ảnh raw và 15 ảnh crop trùng byte với ảnh tái tạo qua SHA-256. Đây là phép đối chiếu độc lập cho lượt thử. Chương trình hiện chỉ lưu hash đầy đủ của ảnh records vào DB và in 10 ký tự hash raw lên ảnh. [SỐ LIỆU THỰC NGHIỆM: baseline.json, mục evidence_frame73] [ĐÃ XÁC MINH TRONG CODE: src/evidence/saver.py:94–109] [ĐÃ XÁC MINH TRONG CODE: src/evidence/saver.py:132–152]
- Ảnh PNG thay thế chỉ kiểm tra đọc, ghi và liên kết DB. ROI của ảnh mẫu cũ được co giãn theo kích thước, không dùng để đánh giá đúng sai. Có 3 hồ sơ, 9 ảnh, 3/3 hash toàn cảnh khớp, **0/3 liên kết raw**. [SỐ LIỆU THỰC NGHIỆM: baseline.json, mục measurements.image_probe]

## 4. Danh sách phát hiện và phạm vi sửa dự kiến

Mức ưu tiên xét theo khả năng làm sai kết luận đồ án hoặc ảnh hưởng demo. Các ca mô phỏng độc lập dưới đây chưa được thêm vào pytest. Chưa thực hiện các bản sửa đề xuất.

### Cao

| Mã · Mục dự kiến | Vị trí đã kiểm tra | Tái hiện, hậu quả và đề xuất |
|---|---|---|
| H1 · 02 | [ĐÃ XÁC MINH TRONG CODE: scripts/seed_today_violations.py:17–18] [ĐÃ XÁC MINH TRONG CODE: src/evidence/saver.py:48–54] | Script tạo dữ liệu demo mở DB chính rồi truyền `blur_faces=True`. Kiểm tra chữ ký lớp trả lỗi tham số không hợp lệ. Script sẽ dừng trước vòng xử lý. Bỏ đối số cũ, kiểm tra khởi tạo với DB demo riêng. Không khôi phục YuNet. [SỐ LIỆU THỰC NGHIỆM: baseline.json, mục probes.seed_signature_bind] |
| H2 · 03 | [ĐÃ XÁC MINH TRONG CODE: src/camera/stream_reader.py:198–219] [ĐÃ XÁC MINH TRONG CODE: main.py:400–410] | Mô phỏng bộ đệm live đứng yên, 1 số thứ tự được đọc 22 lần. Cứ 3 lần đọc đưa 1 hộp cố định vào verifier. Cảnh báo sau 3,28 s với 8 lần đưa hộp. Chỉ cho phép một quan sát mới trên mỗi số thứ tự, tách tín hiệu chờ khỏi mất luồng. Không dùng so sánh nội dung ảnh để phát hiện frame mới. [SỐ LIỆU THỰC NGHIỆM: baseline.json, mục probes.frozen_buffer_sim] |
| H3 · 04 | [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:124–148] [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:286–318] | Cùng hộp ở giây 0 và 3, không có quan sát thật ở giữa. 2 Hz xác nhận với 2 lần thấy, 8 Hz còn nghi vấn. Chèn hộp dự đoán giữa hai mốc vẫn có thể xác nhận khi đối tượng trở lại ở 2 Hz. Giới hạn khoảng trống theo thời gian và quy định mật độ quan sát tối thiểu. Bổ sung ca tái xuất sau mất dấu. [SỐ LIỆU THỰC NGHIỆM: baseline.json, mục probes] |
| H4 · 06 | [ĐÃ XÁC MINH TRONG CODE: src/database/db.py:283–319] | SQLite trong RAM có biển [10,10,30,50] đã duyệt. Cùng camera, biển [36,10,56,50] bị coi là trùng dù hai hộp rời nhau. Biên 30 px có thể nuốt mất hồ sơ bên cạnh. So thêm giao nhau và khoảng cách chuẩn hóa theo kích thước. [SỐ LIỆU THỰC NGHIỆM: baseline.json, mục probes.dedup_disjoint] |
| H5 · 06 | [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:322–350] [ĐÃ XÁC MINH TRONG CODE: main.py:432–456] | Verifier đánh dấu đã báo trước khi lưu. Bộ đếm monitor tăng trước khi ghi ảnh và DB. Nếu ghi thất bại, tổng kết có thể cao hơn hồ sơ thật và cùng ID không thử lại. Tách trạng thái chờ lưu và đã lưu, chỉ tăng bộ đếm khi DB thành công. Chưa giả lập đầy đĩa. [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] |
| H6 · 07 | [ĐÃ XÁC MINH TRONG CODE: configs/video_ground_truth.json:3–35] [ĐÃ XÁC MINH TRONG CODE: README.md:175–178] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:985] | Ba clip gắn nhãn còn được gọi là CCTV thực tế tại Hà Nội. Báo cáo tự sinh lặp lại mô tả này. Đổi mô tả nguồn thành video mô phỏng AI, phân biệt nhóm có nhãn và nhóm stress, bỏ khẳng định địa điểm chưa xác minh. Cùng rà soát `docs/overview/known_limitations.md` dòng 44 và `src/evaluation/stress_test_synthetic.py` dòng 9–12. [SỐ LIỆU THỰC NGHIỆM: baseline.json, mục inputs.videos] |
| H7 · 08 | [ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:139–179] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:535–539] | Cùng hộp, track F1–96 ở 24 FPS và GT 6–10 s có IoU thời gian bằng 0 vẫn ghép được với điểm 1,0. Bộ chấm lấy trạng thái cao nhất. Trong clip 3, track 6 đã xác nhận tại 3,042 s, sớm hơn mốc 3,92 s của V3_OBJ_11, nhưng dòng này vẫn tính TP. Kiểm tra lại nhãn và yêu cầu giao thời gian, đối chiếu riêng thời điểm phát sự kiện. [SỐ LIỆU THỰC NGHIỆM: doi_chieu.csv, baseline.json, mục probes.disjoint_intervals] |

### Trung bình

| Mã · Mục dự kiến | Vị trí đã kiểm tra | Tái hiện, hậu quả và đề xuất |
|---|---|---|
| M1 · 02 | [ĐÃ XÁC MINH TRONG CODE: main.py:164–176] [ĐÃ XÁC MINH TRONG CODE: main.py:242–248] [ĐÃ XÁC MINH TRONG CODE: main.py:619–636] | Khi bỏ trống cờ CLI, các mặc định model, DB, thư mục ảnh hoặc skip của Edge có thể đi trước YAML. Đổi thư mục trong YAML vẫn có thể ghi vào nơi cũ. Dùng giá trị chưa đặt cho CLI và một hàm phân giải chung, kiểm thử mặc định lẫn ghi đè. |
| M2 · 02 | [ĐÃ XÁC MINH TRONG CODE: src/evaluation/benchmark.py:469–480] [ĐÃ XÁC MINH TRONG CODE: main.py:576–590] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:849–866] | Chạy script benchmark trực tiếp mặc định PT, qua main ưu tiên ONNX theo cấu hình. Một số trường JSON của bộ chấm ghi số cố định. Ghi model, cấu hình có hiệu lực, hash và lệnh vào kết quả mỗi lượt để so sánh đúng. [SỐ LIỆU THỰC NGHIỆM: nhat_ky.txt] |
| M3 · 03/09 | [ĐÃ XÁC MINH TRONG CODE: main.py:529–535] [ĐÃ XÁC MINH TRONG CODE: src/utils/fps_tracker.py:12–27] | Tổng kết monitor gọi FPS làm mượt cuối phiên là trung bình. Khi xen kẽ các khung bỏ qua, con số này dễ bị hiểu thành tốc độ YOLO. Tách tổng frame/thời gian thực, số lần infer/thời gian thực và FPS hiển thị. |
| M4 · 04 | [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:140–148] [ĐÃ XÁC MINH TRONG CODE: tests/test_audit_regressions.py:70–124] | Đặt `confirm_frames=999` vẫn xác nhận sau 3 s với 7 quan sát ở 2 Hz và 25 ở 8 Hz. Bộ đếm là dự phòng khi đã có thời gian. Test hiện tại kiểm tra chuỗi hộp dự đoán, chưa bao gồm quan sát thật quay lại ngay giây 3. Chuẩn hóa cách mô tả và bổ sung test, tránh áp cứng 20 frame lên mọi tốc độ. [SỐ LIỆU THỰC NGHIỆM: baseline.json, mục probes] |
| M5 · 05 | [ĐÃ XÁC MINH TRONG CODE: src/utils/config_loader.py:62–80] [ĐÃ XÁC MINH TRONG CODE: src/tracking/tracker.py:229–239] [ĐÃ XÁC MINH TRONG CODE: src/tracking/tracker.py:295–302] | Hộp trong ROI vừa được ByteTrack cấp ID dương đi vào nhánh giữ track. Khi tăng `--conf`, hộp mới vẫn có thể qua ngưỡng thấp. Phân biệt ID mới với track từng được chấp nhận và kiểm tra lại bằng đầu ra giả lập. Chưa đo số FP do riêng cơ chế này. [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] |
| M6 · 06 | [ĐÃ XÁC MINH TRONG CODE: main.py:285–301] [ĐÃ XÁC MINH TRONG CODE: src/database/db.py:202–212] | Ảnh tĩnh lưu thiếu trường raw trong DB dù có tệp. Đồng bộ tham số với nhánh video. Dùng một ảnh thử ổn định để kiểm tra liên kết và hash. [SỐ LIỆU THỰC NGHIỆM: baseline.json, mục measurements.image_probe] |
| M7 · 07/08 | [ĐÃ XÁC MINH TRONG CODE: configs/video_ground_truth.json:131–136] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:241–257] | V2_OBJ_8 xuất hiện 2,63 s, ngắn hơn ngưỡng xác nhận và hiện là FN chưa ghép. V3_OBJ_14 có trạng thái UNKNOWN nhưng tính TN. Tách đánh giá phát hiện vật thể khỏi sự kiện đủ thời gian, ghi rõ mẫu chưa quan sát. Giữ nguyên nhãn gốc cho tới khi duyệt. [SỐ LIỆU THỰC NGHIỆM: doi_chieu.csv] |
| M8 · 08 | [ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:315–327] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:759–797] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:905–908] | `total_tracks` và `total_ground_truth_objects` cùng trả 18 theo dòng chấm. Tách các trường cho 16 nhãn, 23 track và 18 dòng. Đổi cách mô tả điểm ghép vì có thể vượt 1, ví dụ 1,288 ở V1_OBJ_1. [SỐ LIỆU THỰC NGHIỆM: baseline.json, doi_chieu.csv] |
| M9 · 10 | [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:5293–5328] | Luồng xem AI có thể tự lưu hồ sơ và hỗ trợ bỏ qua kiểm tra trùng. Phát lại để trình bày có thể tác động số liệu. Tách xem lại khỏi ghi hồ sơ, dùng DB demo. Chưa kiểm thử trình duyệt ở mục 01. [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] |
| M10 · 11 | [ĐÃ XÁC MINH TRONG CODE: deploy/pi4/setup_pi4.sh:45–53] [ĐÃ XÁC MINH TRONG CODE: deploy/pi4/benchmark_pi4.py:98–120] | Bước cài đặt in kết quả ba lớp ảnh sau khi chỉ khởi tạo saver. Benchmark mặc định 240 frame, nhận diện chung dòng Pi. Đề xuất xác minh ảnh và DB thực sự được ghi, tách bài kiểm tra ngắn và phép đo theo thời lượng, ghi đúng loại bo mạch. [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] |

### Thấp và vệ sinh mã nguồn

- **Tài liệu cũ.** `README.md` còn mô tả làm mờ mặt, `src/dashboard/app.py` và `src/detection/` dù hai đường dẫn này không có trong cây hiện tại. Cập nhật sơ đồ ở mục 12. [ĐÃ XÁC MINH TRONG CODE: README.md:59–63]
- **Kiểm thử phụ thuộc tên ảnh.** Mục 06 có thể thay đầu vào bài CLI bằng ảnh thử có ROI phù hợp trong thư mục tạm. Không đổi tên ảnh giả làm mẫu còn thiếu. Một số đường dẫn dự phòng khác như `sample_cctv.mp4` cũng không có. [ĐÃ XÁC MINH TRONG CODE: tests/test_main_cli.py:26–36] [ĐÃ XÁC MINH TRONG CODE: main.py:558] [SỐ LIỆU THỰC NGHIỆM: baseline.json, mục inspection.path_literals_missing]
- **Kiểm tra tĩnh.** Đã quét 82 tệp văn bản, phân tích cú pháp thành công 56 tệp Python. Ngoại lệ riêng là `!pip` trong ô lệnh Colab có hướng dẫn rõ, không thuộc pipeline. Các ứng viên import thừa gồm `math` ở stream_reader, `HTTPServer` ở web_app, `yaml` ở evaluate_videos. Hai điều kiện dừng khi thiếu kết quả B lặp tại dòng 722 và 730. Không tự động xóa import kiểm tra môi trường hay tái xuất gói. [ĐÃ XÁC MINH TRONG CODE: scripts/train_colab.py:3–12] [ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:722–733] [SỐ LIỆU THỰC NGHIỆM: baseline.json, mục inspection]
- **Cấu hình cần phân định.** Các ngưỡng ByteTrack trùng giữa hai YAML hiện khớp nhau. Tracker nhận đường dẫn YAML riêng. `max_displacement_pixels` có hai giá trị 50 và 40 px, nhánh motion đang ưu tiên 40. Mẫu số hình học và định dạng JPEG được chọn trực tiếp trong mã. Ghi rõ giá trị chỉ dùng dự phòng và khóa thực sự có hiệu lực ở mục 02. [ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:31–54] [ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:71–74] [ĐÃ XÁC MINH TRONG CODE: src/utils/config_loader.py:169–177] [ĐÃ XÁC MINH TRONG CODE: src/violation/checker.py:96–100] [ĐÃ XÁC MINH TRONG CODE: src/evidence/saver.py:16–22]

## 5. Cách tái lập và điều kiện bàn giao

Các lệnh dưới đây mô tả phép đo đã chạy. Chỉ dùng trong **bản sao sạch** vì chương trình chấm ghi đè tệp đầu ra mặc định. Sao chép `main.py`, `pytest.ini`, `requirements.txt`, `src/`, `tests/`, `configs/`, `models/`, `deploy/`, `data/videos/`, `data/images/`. Tạo sẵn `docs/reports/` và `artifacts/evaluation/`. Không mang DB, cache, ảnh bằng chứng hay báo cáo cũ. Kích hoạt môi trường gốc Python 3.12.10, đặt biến `YOLO_OFFLINE=true`, `YOLO_AUTOINSTALL=false`, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1` và chuyển thư mục cấu hình YOLO, Matplotlib sang thư mục tạm.

~~~text
python -m pytest tests/ -v -rs --tb=short
python src/evaluation/evaluate_videos.py
python src/evaluation/stress_test_synthetic.py
python src/evaluation/benchmark.py --frames 100 --model models/best.pt --report artifacts/evaluation/bench_pt.md
python main.py --mode benchmark --onnx --max-frames 100 --report artifacts/evaluation/bench_onnx.md
python main.py --mode monitor --source "data/videos/video test.mp4" --config configs/roi_video_test_version_b.json --headless --no-sync --db data/baseline.db --evidence-dir artifacts/baseline_evidence
python main.py --mode monitor --source data/videos/videotesst2.mp4 --config configs/roi_videotesst2.json --headless --no-sync --db data/baseline.db --evidence-dir artifacts/baseline_evidence
python main.py --mode monitor --source "data/videos/video test3.mp4" --config configs/roi_video_test3.json --headless --no-sync --db data/baseline.db --evidence-dir artifacts/baseline_evidence
python main.py --mode monitor --source data/images/Gemini_Generated_Image_137eek137eek137e.png --config configs/roi_moi.json --headless --db data/snapshot.db --evidence-dir artifacts/snapshot
~~~

**Quy tắc so sánh lần sau.** Kiểm tra hash đầu vào và dùng DB thử mới. So từng dòng CSV, số sự kiện, số hồ sơ và tính đầy đủ của ảnh. Không yêu cầu hai ảnh đã đóng dấu ở hai lượt chạy có cùng hash vì thời gian thay đổi. Tách chi phí mỗi khung khỏi thông lượng đọc tệp. Nếu thuật toán chấm thay đổi, giữ hai kết quả có tên phiên bản riêng. [ĐÃ XÁC MINH TRONG CODE: src/evidence/saver.py:71–75] [ĐÃ XÁC MINH TRONG CODE: src/evidence/saver.py:132–146]

**Giới hạn.** Chưa đo Pi 4, RTSP thật, tải dài hạn, bộ nhớ 24 giờ hoặc tỷ lệ báo giả ngoài đường. Chưa thẩm định lại từng nhãn nghiệp vụ, chưa sửa lỗi, chưa đánh giá trực quan toàn bộ giao diện. [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]

**Đề xuất sau khi được duyệt.** Mục 02 chỉ đồng bộ cấu hình và các nơi khởi tạo pipeline. Ưu tiên `main.py`, `src/utils/config_loader.py`, `configs/settings.yaml`, `configs/bytetrack_custom.yaml`, `scripts/seed_today_violations.py`, sau đó kiểm tra nơi sử dụng trong dashboard, evaluation và deploy/pi4. Bổ sung bài kiểm thử thứ tự ghi đè. Giữ nguyên trọng số, ngưỡng đang có hiệu lực và nhãn. H2–H7 xử lý đúng mục đã phân công.
