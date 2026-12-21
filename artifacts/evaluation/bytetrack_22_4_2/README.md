# Mục 22.4.2 · Đánh giá khả năng bám vết của ByteTrack

[Đối chiếu tương tác](Doi_chieu_ByteTrack.html) · [Sáu cấu hình](summary.csv) · [Từng biển](per_object.csv) · [Tất cả dòng chấm](all_tracks_scored.csv) · [Thử hai biển](pair_cases.csv)

**Giữ nguyên cấu hình vận hành.** Trên sáu clip, không biến thể nào nâng Recall quá 90,91%. Biến thể khôi phục tốt nhất tăng số lượt quan sát của bốn biển bị bỏ sót từ 144 lên 224 nhưng không giúp xác nhận thêm biển. Mức ghép 0,90 còn tăng nguy cơ cộng dồn thời gian của hai biển khác nhau trong phép thử giả lập.

## Thiết kế phép đo

[ĐÃ XÁC MINH TRONG CODE: scripts/compare_bytetrack.py:22–141, src/evaluation/compare_settings.py:51–126] Mỗi cấu hình xử lý sáu tệp MP4 trên CPU Windows hai lần. Lượt thứ hai đảo thứ tự cấu hình. Từng phiên kiểm tra tham số thực nhận ở hàm khởi tạo ByteTrack. Toàn khung, ONNX, 640/960 px thích ứng, skip 2, cùng ROI, GT v1.0, yêu cầu 3 giây, mật độ 75% và điểm trung bình 40%. Không lưu hồ sơ, không thay YAML đang vận hành. Không huấn luyện lại. Kích thước suy luận được chọn thích ứng theo trạng thái bám nên số lượt 960 có thể khác dù chính sách không đổi.

[SỐ LIỆU THỰC NGHIỆM: summary.json, round_1.json, round_2.json] 72 lượt xử lý clip tương ứng 17.280 khung, 5.760 lượt suy luận. Vẫn chỉ có 6 video AI dài tổng cộng 60 giây, với 44 nhãn cần báo và 2 nhãn đối chứng. Từng cấu hình cho cùng các dòng chấm và danh sách phát cảnh báo ở hai lần chạy. Đối chứng gốc khớp mục 22.2. Không dùng các lần lặp như mẫu mới.

[ĐÃ XÁC MINH TRONG CODE: configs/bytetrack_custom.yaml:6–12, ultralytics 8.4.152 trackers/byte_tracker.py:302–317,367–378,417–439,507–512, trackers/utils/matching.py:163–167] Mặc định dùng match_thresh 0,80, track_high_thresh 0,20, track_low_thresh 0,08, new_track_thresh 0,20 và bật fuse_score. match_thresh là giới hạn chi phí, tăng giá trị cho phép ghép lỏng hơn. Khi bật fuse_score, chi phí vòng đầu bằng 1 − IoU × điểm hộp. Khi tắt, chi phí bằng 1 − IoU. Vòng thứ hai chỉ dành cho vết còn hoạt động. Giảm riêng ngưỡng vòng đầu có thể đưa hộp yếu ra khỏi vòng hai nhưng điểm thấp vẫn khiến nó trượt vòng đầu. Với điểm 0,15 và IoU bằng 1, chi phí có kết hợp điểm đã là 0,85.

## Kết quả theo cấu hình

[SỐ LIỆU THỰC NGHIỆM: summary.csv, per_object.csv] Các dòng sau chỉ đổi tham số ghi trong tên. Dòng cuối là phép thử tương tác, so với dòng tắt fuse_score hoặc dòng hạ ngưỡng vòng đầu để tách từng thay đổi. “Quan sát” là số lượt có hộp thật trên track được ghép của bốn FN ban đầu, tối đa 320. Không tính hộp giữ tạm.

| Cấu hình | Quan sát | TP / FP / FN / TN | Precision | Recall | F1 | Giây CPU | Khung nguồn/s |
|---|---:|---|---:|---:|---:|---:|---:|
| Gốc | 144 | 40 / 1 / 4 / 2 | 97,56% | 90,91% | 94,12% | 147,59 | 69,25 |
| match_thresh 0,85 | 183 | 40 / 1 / 4 / 2 | 97,56% | 90,91% | 94,12% | 149,28 | 66,63 |
| match_thresh 0,90 | 183 | 39 / 2 / 5 / 2 | 95,12% | 88,64% | 91,76% | 153,83 | 65,32 |
| Tắt fuse_score | 186 | 39 / 2 / 5 / 2 | 95,12% | 88,64% | 91,76% | 158,03 | 63,77 |
| track_high_thresh 0,12 | 117 | 40 / 1 / 4 / 2 | 97,56% | 90,91% | 94,12% | 148,69 | 65,58 |
| 0,12 và tắt fuse_score | 224 | 40 / 1 / 4 / 2 | 97,56% | 90,91% | 94,12% | 153,45 | 64,39 |

[SỐ LIỆU THỰC NGHIỆM: summary.csv, summary.json] Trung vị hai lượt theo từng chỉ số. Giây CPU cộng trên các luồng cho 60 giây video, không phải phần trăm tải máy. Cấu hình cuối dùng thêm 3,97% giây CPU trong phép đo. Chênh lệch nhỏ có thể do tải nền hoặc thứ tự chạy. Không có kết luận tốc độ trên Pi 4.

## Vì sao chưa giảm được số biển bỏ sót?

[SỐ LIỆU THỰC NGHIỆM: diagnostics.json] Chạy lại riêng các ca cần giải thích, kiểm tra trùng từng dòng với lượt đo trước khi đọc trạng thái. Mức điểm bên phải là **giá trị lớn nhất của trung bình chuỗi khi đã qua các điều kiện trước bước xét điểm**, không phải điểm cao nhất của một ảnh.

| Mã biển | Lượt thấy gốc → 0,12 và tắt fuse_score | Giây tích lũy tối đa gốc → thử | Điểm cao nhất tại bước xét của cấu hình thử |
|---|---:|---:|---:|
| V1_OBJ_6 | 34 → 43 | 3,625 → 4,750 | 30,13% |
| V3_OBJ_16 | 39 → 66 | 2,625 → 8,125 | 29,09% |
| V3_OBJ_17 | 25 → 48 | 0,875 → 5,250 | 15,96% |
| V6_OBJ_13 | 46 → 67 | 3,625 → 8,125 | 28,08% |

[ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:395–424] Dù đã có lúc đủ thời gian, mật độ và độ tĩnh, bốn chuỗi đều không vượt 40%. Không có căn cứ hạ ngưỡng chỉ để tăng điểm trên bộ dữ liệu này.

### Cách ghép nhãn làm thay đổi điểm ở video 4

[SỐ LIỆU THỰC NGHIỆM: diagnostics.json, round_1.json, round_2.json] Cả sáu cấu hình phát 41 cảnh báo, khớp vị trí với gốc ở ngưỡng IoU 0,50. Hai biến thể match_thresh 0,90 và tắt fuse_score riêng lẻ cùng có hiện tượng sau trên V4_OBJ_4.

| Track ứng viên | Số quan sát | Khung đầu–cuối | IoU không gian | IoU thời gian | Điểm ghép | Trạng thái |
|---|---:|---|---:|---:|---:|---|
| T7 | 77 | 1–235 | 0,418 | 0,975 | 1,056 | CONFIRMED |
| T10 | 3 | 142–238 | 0,880 | 0,400 | 1,072 | SUSPECTED |

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:47–115,131–145,212–218] Bộ chấm dùng khoảng từ lần đầu tới lần cuối, không phản ánh độ thưa ở giữa. T10 nhận điểm ghép cao hơn, được gán cho nhãn rồi tính FN. T7 đã xác nhận nhưng không ghép được nên thành FP. Giữ số liệu chính thức, không sửa GT hoặc ép ưu tiên track CONFIRMED. Trước khi thay giao thức chấm cần thử riêng trường hợp track ngắn, thưa, trùng vị trí và hai biển sát nhau.

## Kiểm tra hai biển gần nhau

[ĐÃ XÁC MINH TRONG CODE: scripts/bytetrack_pair_probe.py:25–97] Đưa hộp giả lập 24 × 40 px vào ByteTrack thật, tiếp tục qua bộ nối ID, kiểm tra vùng và xác nhận thời gian. Không chạy YOLO trong phép thử này. Tần suất 8 lượt/giây. Bảy độ lệch tâm theo phương ngang là 12, 14, 16, 18, 20, 24 và 28 px. Có 3 kịch bản × 7 độ lệch × 6 cấu hình = 126 chuỗi.

[SỐ LIỆU THỰC NGHIỆM: pairs.json, pair_cases.csv, transition.json]

- **Cùng xuất hiện** — Khi đảo thứ tự và điểm hai hộp, cả 42 chuỗi vẫn giữ hai ID riêng và báo cả hai biển.
- **Che khuất** — A biến mất một giây rồi trở lại với điểm 0,15 trong 8 lượt trước khi mạnh trở lại. Cấu hình 0,12 kết hợp tắt fuse_score khôi phục đúng ID ở 56/56 lượt yếu. Năm cấu hình khác đạt 0/56 trong giai đoạn yếu. Sau khi tín hiệu mạnh trở lại, cả hai biển vẫn được báo ở mọi cấu hình.
- **Thay biển ngay tại vị trí gần nhau** — A hiện 22 lượt, B thay A trong 12 lượt. Không biển nào tự đủ 3 giây. Cấu hình gốc báo sớm ở độ lệch 12 và 14 px. Mức 0,90 còn báo sớm ở 16 và 18 px. Đây là các ca thử có chủ đích, không phải tỷ lệ lỗi ngoài đường.

[ĐÃ XÁC MINH TRONG CODE: src/tracking/tracker.py:228–267,396–429, src/tracking/verifier.py:363–424] Ở gốc với độ lệch 12 px, ngay lượt 23 ByteTrack vẫn trả ID 1. Hộp được nhận vào ID cũ trước bước nối ID, thời gian đã là 2,75 giây. B nhận cảnh báo ở lượt 25, sau 3 lần hiện diện. Cần kiểm tra sự thay đổi vị trí trên hộp trước làm mượt và sự nhất quán qua nhiều lượt trước khi cho phép kế thừa thời gian. Chưa áp dụng sửa đổi này.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Hộp mô phỏng không chứng minh tần suất thay biển trên CCTV. Hai đối tượng có hộp gần như trùng nhau có thể không phân biệt được chỉ từ tọa độ. Ưu tiên thử nghiệm chống cộng nhầm thời gian trước khi nới ngưỡng. Giữ riêng bài toán ghép nhãn và bài toán phát cảnh báo.

## Tái lập

Từ thư mục gốc, dùng môi trường dự án và một thư mục đầu ra mới. Lệnh thứ nhất ghi các YAML thử, JSON từng lượt và tổng hợp. Lệnh thứ hai kiểm tra cặp biển. Lệnh thứ ba thu trạng thái cho các ca cần phân tích. CSV và HTML là bản trình bày của lượt đo kèm theo.

```powershell
python scripts/compare_bytetrack.py artifacts/runs/bt_repeat --repeats 2
python scripts/bytetrack_pair_probe.py artifacts/runs/bt_repeat
python artifacts/evaluation/bytetrack_22_4_2/trace_cases.py artifacts/runs/bt_repeat
```
