# 26.6.26 · Đánh giá cảnh báo trên video và kiểm tra ghi hồ sơ

[Báo cáo mô hình hiện tại](trial_local/report.md) · [Chạy thử sáu cấu hình](trial_six/report.md) · [Kiểm thử](verification.txt)

**Trạng thái TRIAL.** Chưa dùng trọng số mới của v15_1_final. Mọi video ở đây đều do AI tạo. Kết quả giúp kiểm tra quy trình và tìm lỗi trên các cảnh đã biết. Chưa thể suy ra độ chính xác CCTV thực địa, số báo động giả mỗi camera mỗi ngày hay hiệu năng Pi 4.

## Kết quả của mô hình đang có

[SỐ LIỆU THỰC NGHIỆM: trial_local/gt.csv, trial_local/regression.csv] Dùng [best.onnx](../../../models/best.onnx) theo cấu hình B_26n. Tên B_26n trong các bảng là mã cấu hình. Xem [mã băm thực tế](trial_local/inputs.json) để phân biệt các lần huấn luyện.

| Nhịp trên video | TP / FP / FN / TN | Precision | Recall | F1 | Biển dương nhỏ GT | Mốc trong ROI hồi quy | Mốc nhỏ hồi quy |
|---|---|---:|---:|---:|---:|---:|---:|
| 8 Hz | 40 / 1 / 3 / 2 | 97,56% | 93,02% | 95,24% | 8/9 | 16/16 | 3/3 |
| 2 Hz | 40 / 1 / 3 / 2 | 97,56% | 93,02% | 95,24% | 8/9 | 15/16 | 2/3 |

**Các trường hợp nên mở khi trình bày**

- [Ba biển bỏ sót](trial_local/items.csv) là V1_OBJ_6, V3_OBJ_16 và V3_OBJ_17 ở cả hai nhịp. Cả ba đều có quan sát trực tiếp ở 8 Hz. Một biển được phát hiện có thể chưa qua đủ điều kiện xác nhận.
- [FP theo GT](trial_local/official.csv) là track 11 ở videotest6. [Sự kiện](trial_local/events.csv) tại khung 73, giây 3, hộp [802, 317, 823, 353] không ghép được với nhãn theo quy tắc một-một. Cần xem ảnh để xác định nội dung thực tế trước khi kết luận loại vật thể. Giữ nguyên nhãn v1.1.
- [Mốc 01.7](trial_local/small_s01.csv) có cạnh ngắn quy đổi 9,5 px. Ở 2 Hz, ID 4 được quan sát đủ 20/20 lượt, ở trạng thái SUSPECTED. Từ giây 3 trở đi, trung bình tích lũy cao nhất tính lại từ điểm tin cậy đã làm tròn là 0,39448, dưới ngưỡng 0,40. Ở 8 Hz có cảnh báo tại khung 94, giây 3,875. Cột segment_mean chỉ mô tả đoạn quan sát liên tục, không thay thế bộ xác minh khi có đoạn bị che khuất. Xem [điều kiện xác nhận](../../../src/tracking/verifier.py#L426).
- [Cảnh xe tải S03](trial_local/truck.csv) là gemini_generated_video_bb75d25e.mp4. Tại 8 Hz có 6 hộp thô rơi vào vùng xe tải đã đánh dấu, 2 bước bám trực tiếp và 16 bước giữ hộp dự đoán, 0 cảnh báo thuộc vùng này. Biển 03.1 có ID 3 trong lần chạy này, quan sát cuối trước che ở khung 82 và trở lại với cùng ID ở khung 136. Trong khoảng 2,25 giây giữa hai quan sát có 8 bước giữ dự đoán và 9 bước mất hộp. Biển trở lại ở SUSPECTED, được xác nhận lại tại giây 9,25, chỉ phát một cảnh báo ở giây 3. Xem [dòng thời gian](trial_local/timeline.csv) và [hộp chưa ghép](trial_local/candidates.csv). Không dùng số ID giữa các phiên để nhận diện cùng một biển.

## Quy tắc đo

1. [GT v1.1](../../../configs/ground_truth/v1.1/labels.json) có 6 video, 43 biển dương và 2 mẫu NORMAL. [Bộ chấm chính thức](../../../src/evaluation/scoring.py) ghép track với nhãn theo không gian và thời gian. Bảng gt.csv dùng track từng đạt CONFIRMED, bao gồm FP ngoài cặp ghép. TN có thể là mẫu NORMAL không có track. Mẫu âm quá ít để suy rộng. Precision = TP/(TP+FP), Recall = TP/(TP+FN), F1 = 2TP/(2TP+FP+FN). Ô trống khi mẫu số bằng 0.
2. Phân biệt track từng xác nhận, cảnh báo thực phát và hồ sơ đã ghi. Với GT, hits tính cảnh báo đầu tiên trên ID ghép với mỗi biển dương. Các cảnh báo còn lại là event_fp, kể cả lặp cùng biển. event_fn là số biển dương không phát cảnh báo. Số lần lặp theo vị trí spatial_repeats được ghi riêng để phát hiện nghi vấn thay ID. So sánh assigned (nhãn chính thức) với ref (vị trí trên khung phát cảnh báo) trong events.csv.
3. [Bảy cảnh hồi quy](../muc_13_5/references.json) có 16 mốc trong ROI, 7 ngoài, 1 di chuyển và 5 cần xem lại. Ghép vị trí bằng IoU lớn nhất từ 0,30, nội suy đường đi của mốc di chuyển. Báo riêng số cảnh báo ở từng nhóm, mốc thiếu, trùng và chưa ghép. Không coi 5 mốc cần duyệt là âm. Không gộp các cảnh này vào GT. Không cộng hai nhịp của cùng video để tăng cỡ mẫu.
4. [Chẩn đoán từng biển](trial_local/items.csv) dùng cùng quy tắc IoU theo từng khung cho cả hai nhóm. Cột raw, byte, live, coast lần lượt đếm bước có hộp detector, hộp ByteTrack, track dương ID quan sát thật, và bước chỉ giữ hộp. switches đếm lần thay ID giữa hai quan sát trực tiếp kế tiếp tại mốc. alerts là khung khớp vị trí. emitted là số cảnh báo theo phép ghép của nhóm. Cạnh ngắn sau quy đổi về cạnh dài 640 dưới 16 px được gọi là nhỏ. Đây là kích thước ảnh, không phải khoảng cách mét.
5. Chỉ áp dụng cửa sổ xe tải [26.6.19](../muc_26_6_19/score19.py) cho S03 đúng mã băm. Đối chiếu ID quan sát cuối tới khung 85 với ID đầu sau khung 121, kiểm tra thêm intervening_live khi có quan sát giữa hai mốc. [review.csv](trial_local/review.csv) liệt kê track có bước trực tiếp không ghép được. Các vật thể ngoài cửa sổ xe tải cần kiểm tra thủ công. Không có nhãn toàn bộ phương tiện.
6. [video26.py](video26.py) gọi evaluate_single_video ở CPU, tắt cắt ROI khi suy luận, vẫn kiểm tra đa giác vỉa hè. Tệp 24 FPS lấy mỗi khung thứ 3 hoặc 12, thời gian theo video. Nhóm B chạy YOLO 640 và xác nhận đa tỉ lệ 960 theo cấu hình. Nhóm A dùng bộ chuyển đổi thử nghiệm cho A_26n và A_ssdlite cố định 320, giữ ByteTrack của dự án. Hai nhóm có kích thước, nhánh tiền xử lý và chi phí khác nhau. Không quy mọi chênh lệch cho kiến trúc.
7. [timing.csv](trial_local/timing.csv) đo phát lại ngoại tuyến, có thu vết, không đồng bộ phát hình, không ghi bằng chứng. P50/P95 theo bước có suy luận. processing_fps tính mọi khung kể cả khung bỏ qua. inference_hz là thông lượng suy luận thực đo. [writes.csv](trial_local/writes.csv) là lần chạy độc lập qua main ở chế độ monitor, khởi động lại cho từng clip và ghi SQLite, ba ảnh JPEG, kiểm tra SHA-256, nội dung ảnh, trạng thái pending và đối chiếu ID cùng hộp với cảnh báo. FPS monitor bằng tổng khung chia tổng thời gian gọi main, không gồm kiểm tra tệp sau khi main kết thúc. Không có RTSP, trình duyệt hay tải nhiều camera. Đo thử trên Windows khi máy còn tác vụ khác.

## Chạy với mô hình mới

Chạy từ thư mục gốc, dùng môi trường của dự án có Ultralytics, OpenCV, torch, torchvision và ONNX Runtime CPU. Xem [phiên bản đã thử](trial_local/inputs.json). Dùng gói tạo từ [26.6.24](../muc_26_6_24/README.md) qua [26.6.25](../muc_26_6_25/README.md). Chỉ nhận mô hình đã đối chiếu đúng nguồn. Không dùng test ảnh để chỉnh ngưỡng.

~~~powershell
$tool = "docs/reports/muc_26_6_26"
$run = "artifacts/runs/video_moi"
python "$tool/video26.py" --pack "artifacts/runs/cpu_pack" --out "$run/capture"
python "$tool/monitor26.py" "$run/capture" --out "$run/monitor"
python "$tool/report26.py" "$run/capture" --monitor "$run/monitor" --out "$run/report" --archive
~~~

- Dùng thư mục mới. Sau khi gián đoạn ở bước đầu, thêm --resume vào đúng lệnh đầu với cùng tham số để bỏ qua các clip đã ghi và kiểm tra mã băm. Chạy thử nhanh bằng cách thêm --only B_26n --hz 2 --clips S03 videotest6. Nếu monitor bị gián đoạn, dùng thư mục monitor mới.
- Có thể bỏ bước monitor và đối số --monitor khi chỉ cần chấm cảnh báo. Khi đó báo cáo không xác nhận hồ sơ. Để chấm lại tệp đã thu dùng python "$tool/score26.py" "$run/capture". Lưu các thư mục đầu vào cùng gói mô hình để kiểm tra lại.
- Đầy đủ là 6 cấu hình × 13 clip × 2 nhịp = 156 lượt thu vết. Nếu kiểm tra ghi hồ sơ đầy đủ thì chạy thêm 156 lượt monitor độc lập. Đối chiếu mode, mã băm và độ phủ trước khi so sánh. Cờ AUDITED kế thừa gói đầu vào, không xác nhận tính đại diện ngoài thực địa.
- [trial_local](trial_local/report.md) có 26 lượt và 113 hồ sơ thử. [trial_six](trial_six/report.md) chỉ có videotest6 và S03 ở 2 Hz với sáu mô hình cũ, 12 lượt và 60 hồ sơ thử. Mỗi lượt có DB riêng. Không cộng thành số vi phạm duy nhất. Tệp traces.zip đi kèm mỗi thư mục cục bộ chỉ chứa kết quả và thông tin đầu vào, được Git bỏ qua. Các ảnh và DB thử nằm trong artifacts/runs/verify_26_6_26/db1 và dbsix.
- Chạy python docs/reports/muc_26_6_26/test_video26.py để kiểm thử. Bài phát lại cần video, mã nguồn, cấu hình đúng phiên và hai tệp traces.zip cục bộ. SHA-256 dùng để đối chiếu tệp, không phải chữ ký số.
