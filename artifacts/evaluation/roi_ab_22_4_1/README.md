# 22.4.1 · Đánh giá toàn khung và cắt ROI trước YOLO

[Đối chiếu trực quan 6 video](Doi_chieu_ROI.html) · [46 biển](per_object.csv) · [Từng video](per_video.csv) · [Cảnh báo ngoài nhãn](unmatched.csv) · [Chi phí](costs.csv) · [Dữ liệu gốc](trials.json)

**Quyết định** — Giữ toàn khung làm mặc định trên sáu video này. Cắt ROI tìm lại biển cam ở video 3 nhưng bỏ sót thêm một biển trắng ở video 4. Một cảnh báo thừa ở video 6 biến mất và một cảnh báo thừa khác xuất hiện ở video 5. Thời gian CPU tăng ở cả bốn cặp chạy. Không đổi cấu hình vận hành.

## 1. Cách đo

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/compare_settings.py:27–48,93–127,174–218, src/roi/geometry.py:45–67, src/tracking/roi_crop.py:14–36] A dùng toàn khung. B đưa vào YOLO hình chữ nhật bao tất cả đa giác ROI, đệm 8% mỗi bên theo kích thước ảnh gốc và giới hạn trong khung. Hộp nhận diện được chuyển về hệ tọa độ gốc trước ByteTrack. Cả hai cùng dùng đa giác để xét vi phạm. Bật cắt ảnh và vẽ lại vùng vỉa hè là hai thao tác khác nhau.

[SỐ LIỆU THỰC NGHIỆM: trials.json] Chỉ thay đổi `roi_crop_enabled`. Cùng ONNX CPU trên Windows, `models/best.onnx`, 640/960 px thích ứng, skip 2, xác nhận 3 giây, mật độ 75%, điểm trung bình tối thiểu 40%. Sáu video AI, mỗi video 1280 × 720 px, 24 FPS, dài 10 giây. GT v1.0 gồm 44 biển cần cảnh báo và 2 đối chứng. Bốn cặp chạy theo thứ tự AB, BA, AB, BA. Mỗi lượt trên sáu video xử lý 1.440 khung, gồm 480 lần suy luận (458 ở 640, 22 ở 960). Thời điểm chuyển kích thước có thể khác. B thực sự cắt đủ 1.920/1.920 lần. A không cắt lần nào. Mỗi lượt A khớp 47 dòng đã chấm ở mục 22.2.

## 2. Cùng F1, khác vị trí cảnh báo

[SỐ LIỆU THỰC NGHIỆM: per_video.csv, per_object.csv, unmatched.csv] Đơn vị chấm là biển trong clip. Tính F1 trên tổng TP, FP, FN của sáu clip, mỗi biển chỉ tính một lần. Cả A và B đạt 40 TP, 1 FP, 4 FN, 2 TN. Precision = 40/41 = 97,56%, Recall = 40/44 = 90,91%, F1 = 80/85 = 94,12%. Cả bốn lần lặp giữ nguyên từng dòng và khung xác nhận trong cùng cấu hình.

| Video | Nhãn | Ảnh cắt trước khi đưa vào YOLO | F1 A | F1 B | Thay đổi khi cắt ROI |
|---|---:|---:|---:|---:|---|
| 1 | 6 | 1047 × 720 | 88,89% | 88,89% | V1_OBJ_6 vẫn FN, số quan sát thật giảm 34 xuống 13 |
| 2 | 5 | 1089 × 720 | 100% | 100% | V2_OBJ_7 xác nhận muộn hơn 9 khung |
| 3 | 9 | 1085 × 720 | 85,71% | 93,33% | V3_OBJ_17 từ FN thành TP, 25 lên 80 lượt thấy, điểm trung bình 19,5% lên 84,9%. V3_OBJ_16 vẫn FN |
| 4 | 9 | 1200 × 596 | 100% | 94,12% | V4_OBJ_4 từ TP thành FN, 77 lượt thấy ở A, B không ghép được track |
| 5 | 5 | 533 × 640 | 100% | 90,91% | Thêm FP T6 tại [768,146,782,172], 79 lượt quan sát |
| 6 | 12 | 1198 × 518 | 91,67% | 95,65% | Hết FP T11 tại [802,317,823,353]. V6_OBJ_13 vẫn FN, từ 46 lượt thấy xuống không ghép được track |

[SỐ LIỆU THỰC NGHIỆM: trials.json, per_object.csv] 44/46 nhãn giữ nguyên kết quả TP/FP/FN/TN. Tổng số nhãn có track ghép được giảm từ 45 xuống 43. Một nhãn NORMAL không ghép được track ở cả hai cấu hình vẫn tính TN. Trong 41 cảnh báo mỗi bên, 39 vị trí khớp một-một với IoU ≥ 0,50 trên cùng video. Cả bốn vị trí chỉ xuất hiện ở một bên đều phát tại khung 73. Thời gian xác nhận V6_OBJ_11 tăng từ khung 73 lên 124, chậm 51/24 = 2,125 giây. Hai cảnh báo ngoài nhãn được so theo vị trí, không đồng nhất ID giữa hai lần chạy.

## 3. Hai biển không còn ghép được track

[SỐ LIỆU THỰC NGHIỆM: probes.json] Chạy chẩn đoán riêng ngoài lượt đo tốc độ. Cả hai hộp GT vẫn nằm trọn trong hình chữ nhật cắt. Dò hộp có IoU cao nhất với nhãn, tính lượt đạt IoU ≥ 0,30 ngay trước ByteTrack và kiểm tra chỉ số hộp nguồn trong đầu ra ByteTrack. Đây là phép dò vị trí bổ sung, tách khỏi quy tắc ghép chính thức.

| Nhãn | Trước ByteTrack A → B | Hộp gần nhất được ByteTrack trả lại A → B | Nhận xét |
|---|---:|---:|---|
| V4_OBJ_4 | 80 → 9 | 71 → 0 | Khi cắt, chỉ 3/9 lượt có hộp gần nhãn đạt điểm từ 0,20 |
| V6_OBJ_13 | 73 → 23 | 46 → 0 | Khi cắt, điểm cao nhất trong 23 lượt chỉ khoảng 0,136 |

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:47–114, configs/bytetrack_custom.yaml:6–12] Ghép GT chính thức dùng cả chuỗi theo không gian và thời gian. Bộ đếm hộp gần nhất trước tracker có thể khác số quan sát thật của track đã ghép vì có nhiều hộp lân cận và tọa độ được hiệu chỉnh qua bám vết. Không thể quy toàn bộ suy giảm cho riêng ByteTrack. Dữ liệu đã cho thấy số hộp gần nhãn giảm ngay ở đầu vào ByteTrack.

## 4. Hiệu năng

[SỐ LIỆU THỰC NGHIỆM: costs.csv, trials.json] Trung vị của bốn lượt chạy mỗi cấu hình, mỗi lượt xử lý 60 giây video nguồn.

| Chỉ số | A · Toàn khung | B · Cắt ROI |
|---|---:|---:|
| Thời gian xử lý | 21,96 s | 23,05 s |
| Thời gian CPU của tiến trình | 151,90 s | 163,35 s |
| Khung nguồn mỗi giây xử lý | 65,57 | 62,50 |
| Lượt suy luận mỗi giây xử lý | 21,86 | 20,83 |

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:214–250,349–389, src/evaluation/compare_settings.py:72–90,156–171] Đo vòng xử lý tệp không khóa nhịp, không ghi ảnh, không chạy Dashboard trong phép đo. Thời gian CPU cộng trên các luồng của tiến trình, có thể lớn hơn thời gian thực. Tăng 7,54% thời gian CPU không có nghĩa tăng 7,54 điểm phần trăm tải CPU. Thời gian xử lý tăng 4,94%, thông lượng khung nguồn giảm 4,68%. P95 trong per_video.csv là trung vị qua bốn lần đo P95 riêng từng clip, bỏ lượt tracker đầu tiên. Không suy ra P95 của toàn hệ thống từ chỉ số đó.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Bốn lượt lặp trên cùng 60 giây mô phỏng không tăng cỡ mẫu độc lập. Chưa có phép đo trên Pi 4 hoặc CCTV ngoài đường. Không chọn cấu hình riêng từng video sau khi biết nhãn rồi dùng điểm ghép đó làm kết quả kiểm chứng độc lập. Chỉ nên cân nhắc cắt ROI theo camera sau khi có cảnh khác để kiểm tra.

## 5. Cách chạy lại

Chạy từ thư mục gốc với môi trường của dự án, chọn thư mục mới. Lệnh đầu kiểm tra dữ liệu, lệnh thứ hai đo A/B, lệnh cuối xuất bốn CSV và đối chiếu với mốc 22.2. HTML và probes.json là tài liệu bổ sung của lượt đo này.

```powershell
python scripts/check_frozen_gt.py
python src/evaluation/compare_settings.py --profiles roi_crop --repeats 4 --output artifacts/runs/roi_ab_01/trials.json
python scripts/export_roi_ab.py artifacts/runs/roi_ab_01
```

