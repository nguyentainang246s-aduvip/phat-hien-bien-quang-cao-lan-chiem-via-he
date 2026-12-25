# 26.6.26 · AUDITED · Gói đã đối chiếu

**Chưa đủ ma trận 6 × 13 × 2.** Đã chạy 104 lượt. Tất cả video do AI tạo. Nhịp 8 và 2 Hz tính theo thời gian trong video. Máy chạy ngoại tuyến trên CPU.

Video gồm video_test, videotesst2, video_test3, videotest4, videotest5, videotest6, S01, S02, S03, S04, S05, S06, S07.

- B_v8n · SHA-256 aa75f2f016f9d9510dd724668666cc9c98ebde3b49429504c60bce7603786954
- B_11n · SHA-256 3314083d49cd96a08f1a98ca0d76d707540422118a04d4bbb064ffe03582cfef
- B_12n · SHA-256 e62bbbc0436c8f9290ae1dd748a34775a0d26cf24c4e595e6de80d0ce9505650
- B_26n · SHA-256 d55bd56a980d170752ee5a47f011dcf22d858dc4e11559c032b9b1fdfc954dea

## Ground Truth v1.1

Chấm track từng đạt CONFIRMED bằng bộ chấm chính thức. small_tp chỉ tính biển dương có cạnh ngắn dưới 16 px sau quy đổi về 640.

| model | hz | clips | tp | fp | fn | tn | precision | recall | f1 | small_tp | small_n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B_v8n | 2 | 6 | 38 | 0 | 5 | 2 | 1.0000 | 0.8837 | 0.9383 | 7 | 9 |
| B_v8n | 8 | 6 | 38 | 0 | 5 | 2 | 1.0000 | 0.8837 | 0.9383 | 7 | 9 |
| B_11n | 2 | 6 | 38 | 0 | 5 | 2 | 1.0000 | 0.8837 | 0.9383 | 7 | 9 |
| B_11n | 8 | 6 | 38 | 0 | 5 | 2 | 1.0000 | 0.8837 | 0.9383 | 7 | 9 |
| B_12n | 2 | 6 | 37 | 0 | 6 | 2 | 1.0000 | 0.8605 | 0.9250 | 6 | 9 |
| B_12n | 8 | 6 | 37 | 0 | 6 | 2 | 1.0000 | 0.8605 | 0.9250 | 6 | 9 |
| B_26n | 2 | 6 | 36 | 1 | 7 | 2 | 0.9730 | 0.8372 | 0.9000 | 6 | 9 |
| B_26n | 8 | 6 | 36 | 1 | 7 | 2 | 0.9730 | 0.8372 | 0.9000 | 6 | 9 |

## Cảnh báo trên video có nhãn

Ghép theo ID đã đối chiếu với nhãn. Cảnh báo thừa được tính FP. spatial_repeats là dấu hiệu lặp theo vị trí để kiểm tra, có thể khác số lần lặp cùng ID.

| model | hz | alerts | hits | event_fp | event_fn | duplicates | spatial_repeats | event_f1 |
|---|---|---|---|---|---|---|---|---|
| B_v8n | 2 | 38 | 38 | 0 | 5 | 0 | 0 | 0.9383 |
| B_v8n | 8 | 38 | 38 | 0 | 5 | 0 | 0 | 0.9383 |
| B_11n | 2 | 38 | 38 | 0 | 5 | 0 | 0 | 0.9383 |
| B_11n | 8 | 38 | 38 | 0 | 5 | 0 | 0 | 0.9383 |
| B_12n | 2 | 37 | 37 | 0 | 6 | 0 | 0 | 0.9250 |
| B_12n | 8 | 37 | 37 | 0 | 6 | 0 | 0 | 0.9250 |
| B_26n | 2 | 37 | 36 | 1 | 7 | 0 | 0 | 0.9000 |
| B_26n | 8 | 37 | 36 | 1 | 7 | 0 | 0 | 0.9000 |

## Hồi quy kỹ thuật

Tính số mốc trong ROI có cảnh báo. Mốc cần duyệt và cảnh báo chưa ghép được tách riêng. Không cộng nhóm này vào F1.

| model | hz | clips | hits | targets | small_hits | small_n | duplicates | outside | moving | review | unmatched | switches |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B_v8n | 2 | 7 | 15 | 16 | 2 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| B_v8n | 8 | 7 | 15 | 16 | 2 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| B_11n | 2 | 7 | 15 | 16 | 2 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| B_11n | 8 | 7 | 15 | 16 | 2 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| B_12n | 2 | 7 | 15 | 16 | 2 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| B_12n | 8 | 7 | 15 | 16 | 2 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| B_26n | 2 | 7 | 14 | 16 | 2 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| B_26n | 8 | 7 | 15 | 16 | 2 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |

## S03 · Xe tải và biển 03.1

Chỉ dùng vùng và khung đã đánh dấu ở S03. Khoảng cách giữa hai quan sát có thể bao gồm các bước trung gian, xem timeline.csv.

| model | hz | raw_truck_boxes | live_truck_steps | held_truck_steps | truck_alerts | id_pre | id_back | between_live_s | held | absent |
|---|---|---|---|---|---|---|---|---|---|---|
| B_v8n | 2 | 0 | 0 | 0 | 0 | 1 | 1 | 2.5000 | 4 | 0 |
| B_v8n | 8 | 0 | 0 | 0 | 0 | 1 | 1 | 2.3750 | 16 | 2 |
| B_11n | 2 | 1 | 0 | 0 | 0 | 1 | 1 | 3.0000 | 4 | 1 |
| B_11n | 8 | 2 | 0 | 0 | 0 | 1 | 1 | 2.6250 | 16 | 4 |
| B_12n | 2 | 0 | 0 | 0 | 0 | 2 | 2 | 2.5000 | 4 | 0 |
| B_12n | 8 | 0 | 0 | 0 | 0 | 2 | 2 | 2.8750 | 16 | 6 |
| B_26n | 2 | 1 | 0 | 0 | 0 | 1 | 1 | 2.5000 | 0 | 4 |
| B_26n | 8 | 1 | 0 | 0 | 0 | 1 | 1 | 2.5000 | 0 | 19 |

## Ghi hồ sơ cách ly

Mỗi lượt monitor dùng một CSDL riêng. Số hồ sơ cộng theo lượt chạy, cùng một biển có thể được ghi ở nhiều lượt. Thời gian gồm khởi động monitor, xử lý tệp và ghi ảnh. Không gồm trình duyệt hoặc RTSP.

| model | hz | role | emitted | saved | dedup | jpeg_verified | frames | wall_sec | fps |
|---|---|---|---|---|---|---|---|---|---|
| B_v8n | 2 | gt | 38 | 38 | 0 | 114 | 1440 | 16.1887 | 88.9512 |
| B_v8n | 2 | regression | 15 | 15 | 0 | 45 | 1632 | 18.9244 | 86.2377 |
| B_v8n | 8 | gt | 38 | 38 | 0 | 114 | 1440 | 33.6507 | 42.7925 |
| B_v8n | 8 | regression | 15 | 15 | 0 | 45 | 1632 | 39.7421 | 41.0648 |
| B_11n | 2 | gt | 38 | 38 | 0 | 114 | 1440 | 16.4590 | 87.4899 |
| B_11n | 2 | regression | 15 | 15 | 0 | 45 | 1632 | 17.9033 | 91.1562 |
| B_11n | 8 | gt | 38 | 38 | 0 | 114 | 1440 | 31.4484 | 45.7893 |
| B_11n | 8 | regression | 15 | 15 | 0 | 45 | 1632 | 36.4182 | 44.8128 |
| B_12n | 2 | gt | 37 | 37 | 0 | 111 | 1440 | 17.6655 | 81.5146 |
| B_12n | 2 | regression | 15 | 15 | 0 | 45 | 1632 | 19.7529 | 82.6208 |
| B_12n | 8 | gt | 37 | 37 | 0 | 111 | 1440 | 38.0733 | 37.8218 |
| B_12n | 8 | regression | 15 | 15 | 0 | 45 | 1632 | 42.2147 | 38.6595 |
| B_26n | 2 | gt | 37 | 37 | 0 | 111 | 1440 | 16.7729 | 85.8526 |
| B_26n | 2 | regression | 14 | 14 | 0 | 42 | 1632 | 18.7129 | 87.2126 |
| B_26n | 8 | gt | 37 | 37 | 0 | 111 | 1440 | 31.6517 | 45.4952 |
| B_26n | 8 | regression | 15 | 15 | 0 | 45 | 1632 | 36.4489 | 44.7750 |
