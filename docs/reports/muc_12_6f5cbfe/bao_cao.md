# Mục 12 · Kết quả chốt bản trình diễn v2.0

**DATN20224083 · 13/12/2026 · Windows 11 x64 · i5-10300H · Python 3.12.10**

**Kết luận cho buổi bảo vệ.** Có thể trình diễn luồng phát hiện, đề xuất hồ sơ và duyệt trên laptop với clip mô phỏng. F1 theo đối tượng giữ ở **89,66%**. Giá trị kiểm chứng được qua các mục là khả năng lặp lại kết quả, truy vết sai số, nhất quán giữa CLI và Dashboard và xử lý lỗi khi ghi. Chưa có kết quả camera thực địa hay Raspberry Pi 4.

[Kịch bản và câu hỏi](bao_ve.md) · [Mở bản minh họa ngoại tuyến](demo_du_phong.html) · [Rà soát Word và PDF](doi_chieu_tai_lieu.md) · [Lưu đồ](../../overview/AI_PROJECT_OVERVIEW.md)

## 1. So với mục 01

[SỐ LIỆU THỰC NGHIỆM: [mốc 01](../baseline_01_16e2e2d0/baseline.json), [18 dòng gốc](../baseline_01_16e2e2d0/doi_chieu.csv), [lượt mới](ket_qua_video.json), [đối chiếu đầu vào](kiem_chung.json)]

| Chỉ tiêu | Mục 01 | Mục 12 | Ý nghĩa |
|---|---:|---:|---|
| Kiểm thử | 33 đạt, 1 bỏ qua | **247 đạt, 0 bỏ qua** | Bộ kiểm thử đã mở rộng. Số ca không phải tỷ lệ bao phủ mã |
| Track ở ba clip có nhãn | 7 + 5 + 11 = 23 | 6 + 5 + 10 = 21 | Cộng `tracks_count` theo từng clip. Mốc 01 từng ghi 18 ở `total_tracks`, tương ứng số dòng chấm |
| Nhãn / dòng chấm | 16 / 18 | 16 / 18 | Ghép được 14 nhãn. Thêm hai cảnh báo ngoài cặp |
| TP / FP / FN / TN, ROI B | 13 / 2 / 1 / 2 | 13 / 2 / 1 / 2 | Không đổi ở từng dòng đối chiếu |
| Precision / Recall / F1 | 86,67 / 92,86 / 89,66% | 86,67 / 92,86 / 89,66% | Chênh F1 bằng 0 điểm phần trăm |
| CLI, hồ sơ / ảnh | 15 / 45 | 15 / 45 | Cùng phân bổ 4, 5, 6 hồ sơ |
| Thử tải, track xác nhận / sự kiện / lượt bị chặn | 27 / 26 / 1 | 26 / 26 / 0 | Số sự kiện giữ nguyên. Không có nhãn để suy ra FP |
| Benchmark PT, FPS trung bình | 18,0 | 20,5 | Một lượt cuối trên mỗi mô hình |
| Benchmark ONNX, FPS trung bình | 25,3 | 26,8 | Dao động giữa lần đo, chưa tách được nguyên nhân |

Cùng mã SHA-256 cho 6 video, 2 mô hình, các ROI đối chiếu và YAML ByteTrack. `settings.yaml` và `video_ground_truth.json` khác mã băm so với mục 01. So sánh theo bộ sáu trường `video_id`, `object_id`, `gt_label`, `matched_track_id`, `system_status`, `eval_result` cho kết quả **18/18 dòng khớp**. Không mặc định mọi trường nhãn, điểm ghép hay trạng thái nội bộ của hai phiên bản giống nhau.

### Giải thích số đo theo đối tượng

| Tệp 24 FPS · 10 giây/tệp | Track | Hồ sơ mỗi đường chạy | TP | FP | FN | TN |
|---|---:|---:|---:|---:|---:|---:|
| `video test.mp4` | 6 | 4 | 4 | 0 | 0 | 1 |
| `videotesst2.mp4` | 5 | 5 | 4 | 1 | 1 | 0 |
| `video test3.mp4` | 10 | 6 | 5 | 1 | 0 | 1 |
| **Tổng** | **21** | **15** | **13** | **2** | **1** | **2** |

- Precision = 13/15, khoảng Wilson 95% **62,12–96,26%**. Recall = 13/14, khoảng **68,53–98,73%**. F1 = 26/29. Ba lượt trên cùng đầu vào cho cùng ma trận đếm. Chỉ có 30 giây dữ liệu có nhãn.
- `videotesst2` ID 4 và `video_test3` ID 5 được tính FP theo quy tắc ghép một-một. `V2_OBJ_8` không ghép được, cửa sổ 2,63 giây dưới ngưỡng 3 giây, vẫn tính FN. `V3_OBJ_14` là TN không ghép track. Cần tránh diễn giải thành nhận diện đúng cả hai đối tượng âm.
- ROI A đạt 12/2/2/2, F1 85,71%. ROI B cao hơn **3,95 điểm phần trăm** trên cùng phép chấm. Đây là đối chiếu đa giác. Không dùng làm mức tăng F1 của v2.0 so với mục 01.
- Video có nhãn chạy ONNX, cơ sở 640 px, skip 2, tương đương 8 mẫu/giây video. Thông lượng đọc và xử lý tệp là 58,9–72,6 khung nguồn/giây. Thử tải dùng 3 clip AI khác, 720 khung, 65,9–76,1 khung nguồn/giây. Không cộng vào mẫu tính Precision và Recall.

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:13–25,71–115,131–246, src/evaluation/evaluate_videos.py:658–667]

## 2. Kiểm tra hai đường chạy và hồ sơ

[SỐ LIỆU THỰC NGHIỆM: [chi tiết 15 cặp](cli_dashboard.json), [lệnh chạy và trạng thái thoát](kiem_chung.json)]

1. Chạy monitor không đồng bộ hiển thị cho từng tệp, dùng ONNX, skip 2, cấu hình ROI tương ứng. Ba lượt dùng chung một CSDL thử mới. Bản `roi_video_test.json` và `roi_video_test_version_b.json` cùng mã băm.
2. Dùng máy chủ HTTP cục bộ và CSDL khác. Đăng nhập vai trò cán bộ thử, gọi trình phát AI với `overlay=1`, `force_save=0`, `skip=2`, `conf=0.25`, `imgsz=640`. Đọc 240 JPEG MJPEG mỗi clip. Ba phiên đều dừng sau khi đóng. API kết quả khớp tệp đánh giá ở bản sao thử.
3. Ghép theo tên nguồn và ID track. Cả 15 cặp cùng hộp, độ tin cậy, tỷ lệ giao, chỉ số vỉa hè, trạng thái `pending` và SHA-256 tính thêm cho `raw` và `crops`. Mỗi CSDL dùng WAL, đọc lại 45 ảnh và kiểm tra được 15 mã băm `records`. API xác minh trả kết quả hợp lệ cho 15/15 hồ sơ web.
4. Ảnh có lớp phủ chứa thời điểm của từng lần ghi. Đối chiếu từng ảnh với **chính CSDL của lượt đó**. Không yêu cầu hai ảnh đóng dấu ở hai thời điểm phải giống từng byte. Đây là kiểm tra truyền hình và API. Kết quả thao tác giao diện được ghi riêng tại [mục 10](../muc_10_bd187e2/bao_cao.md).

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:3955,4071–4105,4297–4306,4417–4431,4470–4472, src/evidence/saver.py:142–194, src/database/db.py:253–298]

## 3. Benchmark và thay đổi duy nhất trong logic xuất kết quả

[SỐ LIỆU THỰC NGHIỆM: [PT](final_pt.md), [ONNX](final_onnx.md), [nhật ký](nhat_ky.txt)]

Cùng clip đầu, ROI B, CPU, 3 khung làm nóng rồi quay lại đầu tệp, 100 khung đo, skip 0, kích thước cơ sở 640. Lượt cuối PT đạt 20,5 FPS (thấp nhất 10,3, cao nhất 25,7). ONNX đạt 26,8 FPS (11,6–31,9). Riêng nhận diện và bám vết chiếm 31,57 ms/khung, 84,6% thời gian ONNX. Đây là phép đo vòng xử lý, chưa gồm mạng, truyền MJPEG, lưu JPEG và SQLite.

**Sửa diễn giải sai.** Cả hai lượt có 439 lượt hộp đạt điều kiện không gian trên các khung và 4 sự kiện mới. Một biển có thể góp nhiều lượt. Chênh lệch số đếm 99,1% không đo tỷ lệ giảm FP, công sức cán bộ hay số hồ sơ đã lưu. Đã sửa đầu ra terminal và mẫu Markdown. Khi mẫu số bằng 0 báo `N/A`. Giữ tên trường cũ `false_alarm_reduction_pct` để tương thích. Cờ `is_realtime_ready` chỉ so FPS trung bình với 15. Không dùng cờ này làm chứng nhận triển khai.

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/benchmark.py:201–285,307–345,360–399, tests/test_benchmark.py:35–41]

## 4. Đóng góp kỹ thuật có thể trình bày

| Việc đã làm | Cách chứng minh trước hội đồng | Điểm tra cứu |
|---|---|---|
| Dùng cấu hình chung và ghi thông số thực chạy | Chỉ ra vì sao conf cấu hình khác ngưỡng kích hoạt | [ĐÃ XÁC MINH TRONG CODE: src/utils/config_loader.py:96–258] |
| Tách trễ thu hình, thời gian theo ID và hộp giữ tạm | Phân biệt 0,6 giây của luồng thu, 1,5 giây của ID và 3 giây quan sát | [ĐÃ XÁC MINH TRONG CODE: src/camera/stream_reader.py:23–24,146–185, src/tracking/verifier.py:155–173,245–289] |
| Bám vết theo phiên, lọc chuyển động và kiểm tra hình học | Mô tả một trường hợp hộp chạm ROI nhưng không đủ điều kiện | [ĐÃ XÁC MINH TRONG CODE: src/tracking/session_bytetrack.py:10–19, src/tracking/motion_filter.py:114–134, src/violation/checker.py:67–84] |
| Chống trùng và cho phép thử ghi lại | Phân biệt cảnh báo, hồ sơ chờ duyệt và quyết định của cán bộ | [ĐÃ XÁC MINH TRONG CODE: src/evidence/recorder.py:21–75, src/incident.py:4–19, src/database/db.py:315–344] |
| Tách clip có nhãn, thử tải, đối chiếu hai điểm vào | Trình bày cả FP và FN, kiểm 15 cặp, nêu khoảng Wilson | [SỐ LIỆU THỰC NGHIỆM: ket_qua_video.json, cli_dashboard.json] |
| Công cụ cấu hình biên và thử lặp | Windows 300 giây, 600 lượt AI, 5 hồ sơ, 15 ảnh. Chưa đo ARM64 | [SỐ LIỆU THỰC NGHIỆM: [mục 11](../muc_11_6f5cbfe/bao_cao.md)] |

## 5. Cấu trúc, tệp dư và khả năng tái lập

[SỐ LIỆU THỰC NGHIỆM: [danh sách nhóm trùng SHA-256 và lệnh cụ thể](kiem_chung.json)]

- Quét `src`, `models`, `configs`, `docs` và `artifacts/evaluation` trước khi cập nhật. Có 32 nhóm cùng nội dung, không nhóm nào chứa tệp trong `src` hoặc `models`. Hai ROI cùng nội dung phục vụ tên mặc định và đối chiếu A/B. Hình công bố có bản sao từ thư mục huấn luyện. Ngoài năm thư mục đã quét, đối chiếu riêng trong `artifacts/experiments` cho thấy bản `best.pt` của lượt so sánh YOLO26n khớp trọng số triển khai. Giữ cả hai đường dẫn để lệnh đánh giá và demo tiếp tục hoạt động. Các báo cáo mốc trước cần giữ để đối chiếu. Không tự xóa tệp theo mã băm.
- Dùng [README](../../../README.md) làm điểm vào. `artifacts/evaluation` là nơi công cụ ghi kết quả làm việc. `docs/reports/muc_*` giữ kết quả theo mốc. Báo cáo tiến độ, benchmark cũ và ghi chú học tập theo phiên bản có thể ghi số cũ. Xem [phiếu phân loại tài liệu](doi_chieu_tai_lieu.md).
- Mã nguồn nền `6f5cbfe` có thay đổi chưa commit, gồm mục 11. Đã chạy trong bản sao tách biệt để giữ nguyên CSDL, ảnh và kết quả làm việc. Thực hiện đánh giá và so sánh hai điểm vào trước khi sửa mẫu benchmark. Sau sửa đã chạy lại cả PT, ONNX, 33 ca trọng tâm và toàn bộ 247 ca trong 45,84 giây. 33 ca nằm trong 247 ca. Nhật ký lược thông tin thư mục máy và thay địa chỉ RTSP giả lập trong tên ca kiểm thử bằng nhãn nguồn.
- [Bản trích JSON](ket_qua_video.json) giữ cấu hình, số liệu từng clip, từng dòng chấm A/B và số đếm thử tải. Đã lược liên kết ảnh tạm, danh sách track thô và chi tiết độ trễ. [Demo tĩnh](demo_du_phong.html) chỉ chứa 3 hồ sơ minh họa đã chọn từ 15 hồ sơ CLI.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Đây là kết quả của một laptop và bộ đầu vào nhỏ. Không khẳng định hiệu quả ngoài đường, tỷ lệ báo sai theo ngày, chống sửa cơ sở dữ liệu, hoặc khả năng chạy 24/7. [Giới hạn cụ thể](../../overview/known_limitations.md).
