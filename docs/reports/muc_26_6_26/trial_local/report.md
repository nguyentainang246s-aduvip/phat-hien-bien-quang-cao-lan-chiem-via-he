# 26.6.26 · TRIAL · Chạy thử với mô hình cũ

**Chưa đủ ma trận 6 × 13 × 2.** Đã chạy 26 lượt. Tất cả video do AI tạo. Nhịp 8 và 2 Hz tính theo thời gian trong video. Máy chạy ngoại tuyến trên CPU.

Tên mô hình chỉ xác định cấu hình chạy. Các số liệu này không dùng xếp hạng v15_1_final.

Video gồm video_test, videotesst2, video_test3, videotest4, videotest5, videotest6, S01, S02, S03, S04, S05, S06, S07.

- B_26n · SHA-256 8c3b397d354b47a26cbb63239180bfaec616013ac0dd1e4ac58daf5f9f7ec958

## Ground Truth v1.1

Chấm track từng đạt CONFIRMED bằng bộ chấm chính thức. small_tp chỉ tính biển dương có cạnh ngắn dưới 16 px sau quy đổi về 640.

| model | hz | clips | tp | fp | fn | tn | precision | recall | f1 | small_tp | small_n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B_26n | 8 | 6 | 40 | 1 | 3 | 2 | 0.9756 | 0.9302 | 0.9524 | 8 | 9 |
| B_26n | 2 | 6 | 40 | 1 | 3 | 2 | 0.9756 | 0.9302 | 0.9524 | 8 | 9 |

## Cảnh báo trên video có nhãn

Ghép theo ID đã đối chiếu với nhãn. Cảnh báo thừa được tính FP. spatial_repeats là dấu hiệu lặp theo vị trí để kiểm tra, có thể khác số lần lặp cùng ID.

| model | hz | alerts | hits | event_fp | event_fn | duplicates | spatial_repeats | event_f1 |
|---|---|---|---|---|---|---|---|---|
| B_26n | 8 | 41 | 40 | 1 | 3 | 0 | 0 | 0.9524 |
| B_26n | 2 | 41 | 40 | 1 | 3 | 0 | 0 | 0.9524 |

## Hồi quy kỹ thuật

Tính số mốc trong ROI có cảnh báo. Mốc cần duyệt và cảnh báo chưa ghép được tách riêng. Không cộng nhóm này vào F1.

| model | hz | clips | hits | targets | small_hits | small_n | duplicates | outside | moving | review | unmatched | switches |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B_26n | 8 | 7 | 16 | 16 | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| B_26n | 2 | 7 | 15 | 16 | 2 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |

## S03 · Xe tải và biển 03.1

Chỉ dùng vùng và khung đã đánh dấu ở S03. Khoảng cách giữa hai quan sát có thể bao gồm các bước trung gian, xem timeline.csv.

| model | hz | raw_truck_boxes | live_truck_steps | held_truck_steps | truck_alerts | id_pre | id_back | between_live_s | held | absent |
|---|---|---|---|---|---|---|---|---|---|---|
| B_26n | 8 | 6 | 2 | 16 | 0 | 3 | 3 | 2.2500 | 8 | 9 |
| B_26n | 2 | 3 | 1 | 0 | 0 | 3 | 3 | 2.5000 | 4 | 0 |

## Ghi hồ sơ cách ly

Mỗi lượt monitor dùng một CSDL riêng. Số hồ sơ cộng theo lượt chạy, cùng một biển có thể được ghi ở nhiều lượt. Thời gian gồm khởi động monitor, xử lý tệp và ghi ảnh. Không gồm trình duyệt hoặc RTSP.

| model | hz | role | emitted | saved | dedup | jpeg_verified | frames | wall_sec | fps |
|---|---|---|---|---|---|---|---|---|---|
| B_26n | 8 | gt | 41 | 41 | 0 | 123 | 1440 | 38.8267 | 37.0879 |
| B_26n | 8 | regression | 16 | 16 | 0 | 48 | 1632 | 45.0309 | 36.2418 |
| B_26n | 2 | gt | 41 | 41 | 0 | 123 | 1440 | 19.2779 | 74.6969 |
| B_26n | 2 | regression | 15 | 15 | 0 | 45 | 1632 | 18.8985 | 86.3562 |
