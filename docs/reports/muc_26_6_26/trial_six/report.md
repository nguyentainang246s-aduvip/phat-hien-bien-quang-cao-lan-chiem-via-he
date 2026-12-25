# 26.6.26 · TRIAL · Chạy thử với mô hình cũ

**Chưa đủ ma trận 6 × 13 × 2.** Đã chạy 12 lượt. Tất cả video do AI tạo. Nhịp 8 và 2 Hz tính theo thời gian trong video. Máy chạy ngoại tuyến trên CPU.

Tên mô hình chỉ xác định cấu hình chạy. Các số liệu này không dùng xếp hạng v15_1_final.

Video gồm videotest6, S03.

- B_11n · SHA-256 c72ad7dafb423665e5081134f1ce4c0e44cb1e7140112926ac1ea7ececd40f56
- B_12n · SHA-256 144d3b6ae74ec55f07b5e337856ee9dd976c98dd5dc2b69a667a20d0d9ba2d1f
- B_v8n · SHA-256 c74e64f6dbd93cb7b4bdc4292048d59e1a6e7cbff244070abdbb711056952387
- B_26n · SHA-256 8d8a6e9fd3dc59848288f18e3a2e2b9ef9898eb55457f13011f593606a52fa7c
- A_26n · SHA-256 430d5218b8fc6c38a6f4e533e9f5ebd682595442d7d01c5501035e2f6b8c1914
- A_ssdlite · SHA-256 4c2486407e6025142e7efc3f38967402599bb8b1126c50f34e0f2f467ced7548

## Ground Truth v1.1

Chấm track từng đạt CONFIRMED bằng bộ chấm chính thức. small_tp chỉ tính biển dương có cạnh ngắn dưới 16 px sau quy đổi về 640.

| model | hz | clips | tp | fp | fn | tn | precision | recall | f1 | small_tp | small_n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B_11n | 2 | 1 | 8 | 0 | 3 | 0 | 1.0000 | 0.7273 | 0.8421 | 1 | 3 |
| B_12n | 2 | 1 | 9 | 0 | 2 | 0 | 1.0000 | 0.8182 | 0.9000 | 2 | 3 |
| B_v8n | 2 | 1 | 9 | 0 | 2 | 0 | 1.0000 | 0.8182 | 0.9000 | 2 | 3 |
| B_26n | 2 | 1 | 8 | 0 | 3 | 0 | 1.0000 | 0.7273 | 0.8421 | 1 | 3 |
| A_26n | 2 | 1 | 6 | 1 | 5 | 0 | 0.8571 | 0.5455 | 0.6667 | 1 | 3 |
| A_ssdlite | 2 | 1 | 0 | 0 | 11 | 0 | — | 0.0000 | 0.0000 | 0 | 3 |

## Cảnh báo trên video có nhãn

Ghép theo ID đã đối chiếu với nhãn. Cảnh báo thừa được tính FP. spatial_repeats là dấu hiệu lặp theo vị trí để kiểm tra, có thể khác số lần lặp cùng ID.

| model | hz | alerts | hits | event_fp | event_fn | duplicates | spatial_repeats | event_f1 |
|---|---|---|---|---|---|---|---|---|
| B_11n | 2 | 8 | 8 | 0 | 3 | 0 | 0 | 0.8421 |
| B_12n | 2 | 9 | 9 | 0 | 2 | 0 | 0 | 0.9000 |
| B_v8n | 2 | 9 | 9 | 0 | 2 | 0 | 0 | 0.9000 |
| B_26n | 2 | 8 | 8 | 0 | 3 | 0 | 0 | 0.8421 |
| A_26n | 2 | 7 | 6 | 1 | 5 | 0 | 0 | 0.6667 |
| A_ssdlite | 2 | 0 | 0 | 0 | 11 | 0 | 0 | 0.0000 |

## Hồi quy kỹ thuật

Tính số mốc trong ROI có cảnh báo. Mốc cần duyệt và cảnh báo chưa ghép được tách riêng. Không cộng nhóm này vào F1.

| model | hz | clips | hits | targets | small_hits | small_n | duplicates | outside | moving | review | unmatched | switches |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B_11n | 2 | 1 | 4 | 4 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| B_12n | 2 | 1 | 4 | 4 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| B_v8n | 2 | 1 | 4 | 4 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| B_26n | 2 | 1 | 3 | 4 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| A_26n | 2 | 1 | 3 | 4 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| A_ssdlite | 2 | 1 | 1 | 4 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |

## S03 · Xe tải và biển 03.1

Chỉ dùng vùng và khung đã đánh dấu ở S03. Khoảng cách giữa hai quan sát có thể bao gồm các bước trung gian, xem timeline.csv.

| model | hz | raw_truck_boxes | live_truck_steps | held_truck_steps | truck_alerts | id_pre | id_back | between_live_s | held | absent |
|---|---|---|---|---|---|---|---|---|---|---|
| B_11n | 2 | 1 | 0 | 0 | 0 | 2 | 2 | 3.0000 | 4 | 1 |
| B_12n | 2 | 0 | 0 | 0 | 0 | 1 | 1 | 3.0000 | 4 | 1 |
| B_v8n | 2 | 0 | 0 | 0 | 0 | 1 | 1 | 3.0000 | 4 | 1 |
| B_26n | 2 | 0 | 0 | 0 | 0 | 2 | 2 | 3.5000 | 4 | 2 |
| A_26n | 2 | 0 | 0 | 0 | 0 | 1 | 1 | 4.0000 | 4 | 3 |
| A_ssdlite | 2 | 0 | 0 | 0 | 0 | — | — | — | — | — |

## Ghi hồ sơ cách ly

Mỗi lượt monitor dùng một CSDL riêng. Số hồ sơ cộng theo lượt chạy, cùng một biển có thể được ghi ở nhiều lượt. Thời gian gồm khởi động monitor, xử lý tệp và ghi ảnh. Không gồm trình duyệt hoặc RTSP.

| model | hz | role | emitted | saved | dedup | jpeg_verified | frames | wall_sec | fps |
|---|---|---|---|---|---|---|---|---|---|
| B_11n | 2 | gt | 8 | 8 | 0 | 24 | 240 | 3.2100 | 74.7659 |
| B_11n | 2 | regression | 4 | 4 | 0 | 12 | 240 | 2.5918 | 92.5993 |
| B_12n | 2 | gt | 9 | 9 | 0 | 27 | 240 | 3.4294 | 69.9822 |
| B_12n | 2 | regression | 4 | 4 | 0 | 12 | 240 | 3.4592 | 69.3798 |
| B_v8n | 2 | gt | 9 | 9 | 0 | 27 | 240 | 3.0753 | 78.0410 |
| B_v8n | 2 | regression | 4 | 4 | 0 | 12 | 240 | 2.8574 | 83.9922 |
| B_26n | 2 | gt | 8 | 8 | 0 | 24 | 240 | 3.2567 | 73.6937 |
| B_26n | 2 | regression | 3 | 3 | 0 | 9 | 240 | 2.8713 | 83.5859 |
| A_26n | 2 | gt | 7 | 7 | 0 | 21 | 240 | 2.6582 | 90.2862 |
| A_26n | 2 | regression | 3 | 3 | 0 | 9 | 240 | 1.9707 | 121.7856 |
| A_ssdlite | 2 | gt | 0 | 0 | 0 | 0 | 240 | 2.0548 | 116.7992 |
| A_ssdlite | 2 | regression | 1 | 1 | 0 | 3 | 240 | 2.2417 | 107.0600 |
