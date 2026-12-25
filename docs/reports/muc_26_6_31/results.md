# 26.6.31 · Hiệu năng detector ONNX trên CPU

Intel(R) Core(TM) i5-10300H CPU @ 2.50GHz · Windows-11-10.0.26300-SP0 · ONNX Runtime 1.30.0. Mỗi dòng gồm 594 lượt trên 198 ảnh valid lặp ba vòng. Khởi động riêng 20 lượt. Bản cũ được đo lại trong một gói riêng cùng điều kiện, ký hiệu TRIAL.

## Đầu vào 640 × 640

| Mô hình | FPS | Khoảng FPS ba vòng | TB (ms) | P50 | P95 | P99 | RSS đỉnh mẫu (MiB) | ONNX (MiB) | Trên 125 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| YOLO26n mới | 24,67 | 21,39–27,48 | 40,53 | 38,50 | 58,29 | 86,90 | 377,0 | 9,17 | 3/594 |
| YOLO11n | 23,79 | 23,27–24,31 | 42,04 | 41,71 | 51,88 | 58,50 | 386,3 | 9,94 | 1/594 |
| YOLOv8n | 22,82 | 22,19–23,74 | 43,82 | 43,53 | 54,48 | 60,23 | 370,3 | 11,53 | 1/594 |
| YOLO12n | 17,87 | 17,34–18,86 | 55,96 | 55,64 | 67,88 | 79,14 | 382,6 | 9,94 | 1/594 |
| YOLO26n cũ | 23,75 | 22,64–24,97 | 42,11 | 42,06 | 50,96 | 62,91 | 406,7 | 9,63 | 1/594 |

## Đầu vào 960 × 960

| Mô hình | FPS | Khoảng FPS ba vòng | TB (ms) | P50 | P95 | P99 | RSS đỉnh mẫu (MiB) | ONNX (MiB) | Trên 125 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| YOLO26n mới | 10,09 | 9,58–10,50 | 99,08 | 95,88 | 127,64 | 160,22 | 425,6 | 9,17 | 37/594 |
| YOLO11n | 8,93 | 8,80–9,01 | 111,94 | 110,00 | 133,31 | 143,91 | 428,6 | 9,94 | 94/594 |
| YOLOv8n | 8,40 | 8,28–8,57 | 119,03 | 116,92 | 142,08 | 156,51 | 403,4 | 11,53 | 166/594 |
| YOLO12n | 5,94 | 5,84–6,00 | 168,32 | 163,61 | 199,74 | 234,82 | 504,0 | 9,94 | 594/594 |
| YOLO26n cũ | 10,16 | 9,72–10,60 | 98,44 | 97,16 | 115,13 | 132,33 | 503,1 | 9,63 | 10/594 |

## Đối chiếu với video tại nhịp chính 2 Hz

F1 tính trên 6 video GT với kích thước tự chuyển 640/960. 7 video tình huống được tính riêng. Cột tỷ số cho biết độ trễ trung bình tăng bao nhiêu lần khi tăng kích thước.

| Mô hình | TP | FP | FN | F1 | Tình huống | Tỷ số TB 960/640 |
|---|---:|---:|---:|---:|---:|---:|
| YOLOv8n | 38 | 0 | 5 | 93,83% | 15/16 | 2,72× |
| YOLO11n | 38 | 0 | 5 | 93,83% | 15/16 | 2,66× |
| YOLO12n | 37 | 0 | 6 | 92,50% | 15/16 | 3,01× |
| YOLO26n mới | 36 | 1 | 7 | 90,00% | 14/16 | 2,44× |
| YOLO26n cũ | 40 | 1 | 3 | 95,24% | 15/16 | 2,34× |

[Phương pháp và giới hạn](README.md) · [Số liệu theo vòng](rounds.csv) · [Tra cứu trực quan](index.html)
