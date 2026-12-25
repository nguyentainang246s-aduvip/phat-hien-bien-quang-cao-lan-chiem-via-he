# 26.6.6 · Hiệu năng bốn mô hình YOLO nhóm B trên CPU máy tính

**Ưu tiên đưa YOLO26n lên Pi 4 để đo tiếp.** Trên CPU máy tính, mô hình này có tệp nhỏ nhất (9,17 MiB), trung vị độ trễ detector thấp nhất ở cả 640 và 960 (46,07 và 110,64 ms). Chuyển sang 960 làm trung vị tăng khoảng 2,4 lần. Trong đánh giá ảnh, số biển nhỏ phát hiện đúng tăng từ 46 lên 64 trên 89 biển. Đây là lý do để tiếp tục thử cơ chế chuyển kích thước theo nhu cầu.

**Giữ YOLO12n làm đối chứng về chất lượng cảnh báo.** Ở chế độ toàn khung đã đăng ký trước, YOLO12n xác nhận đúng 36/43 biển, YOLO26n xác nhận 35/43. Cả hai không có cảnh báo dư trên sáu clip GT này. YOLO11n ở 960 nhận đúng 73/89 biển nhỏ trên ảnh, nhiều nhất trong bốn mô hình. Thứ tự trên ảnh và trên video có thể khác nhau do các điều kiện bám vết, vị trí và thời gian.

**Pipeline toàn khung trên videotesst2.mp4.** YOLO26n có trung vị tốt nhất (40,69 ms/bước AI), nhưng YOLOv8n có P95 thấp nhất (92,88 ms so với 125,62 ms của YOLO26n). YOLOv8n chỉ dùng 640 trong 60 bước, còn YOLO26n có 3 bước ở 960. Trên cả 24 phiên, không bước nào trong 456 bước sau khởi động vượt 500 ms. Bước đầu khi mở tiến trình mới có thể vượt ngân sách này. Ghi nhận hai lần khởi tạo phiên ONNX trong mỗi lượt video. Cần đo riêng đường khởi động trước khi quy chênh lệch cho kiến trúc mô hình.

Không chọn mô hình triển khai cuối cùng bằng tốc độ máy tính. Quyết định đó còn phụ thuộc phép đo phần cứng đích, kết quả nhóm đối chứng A và tiêu chí đã đăng ký.

[Độ trễ detector](detector.csv) · [Từng vòng ảnh](detector_trials.csv) · [Pipeline](pipeline.csv) · [Từng lượt video](pipeline_trials.csv) · [Đầu vào và môi trường](raw/inputs.json)

## 1. Độ trễ phát hiện trên ảnh

Đơn vị ms/ảnh. Mỗi cặp số lần lượt là P50 và P95. P50 là trung vị. P95 là mốc mà khoảng 95% số lần đo không vượt quá. Tổng được đo trên từng ảnh rồi mới lấy phân vị. Không cộng các phân vị thành phần.

| Mô hình | Cỡ | Chuẩn bị | ONNX | Hậu xử lý | Tổng | Ảnh/s |
|---|---:|---:|---:|---:|---:|---:|
| YOLOv8n | 640 | 4,51 / 5,47 | 51,73 / 64,19 | 1,01 / 1,22 | 57,09 / 70,16 | 17,08 |
| YOLO11n | 640 | 4,81 / 5,51 | 49,38 / 56,99 | 1,12 / 1,35 | 55,15 / 63,48 | 17,86 |
| YOLO12n | 640 | 5,01 / 6,09 | 64,59 / 76,92 | 1,17 / 1,51 | 70,73 / 84,12 | 13,73 |
| YOLO26n | 640 | 4,93 / 5,89 | 40,68 / 45,60 | 0,59 / 0,74 | 46,07 / 51,67 | 21,40 |
| YOLOv8n | 960 | 10,59 / 12,14 | 133,19 / 152,28 | 1,64 / 1,96 | 145,37 / 164,77 | 6,78 |
| YOLO11n | 960 | 10,65 / 13,02 | 123,65 / 150,23 | 1,64 / 2,00 | 135,58 / 163,41 | 7,14 |
| YOLO12n | 960 | 10,85 / 15,38 | 187,20 / 220,34 | 1,65 / 1,97 | 200,34 / 238,04 | 4,85 |
| YOLO26n | 960 | 10,67 / 12,61 | 99,44 / 112,86 | 0,59 / 0,76 | 110,64 / 126,24 | 8,85 |

![Biểu đồ độ trễ phát hiện trên CPU](latency.svg)

### Tài nguyên và độ chính xác trên validation

| Mô hình | Cỡ | ONNX (MiB) | CPU tiến trình (%) | RSS cao nhất (MiB) | mAP50–95 (%) | Biển nhỏ đúng / 89 |
|---|---:|---:|---:|---:|---:|---:|
| YOLOv8n | 640 | 11,53 | 48,7 | 374,9 | 54,37 | 46/89 |
| YOLO11n | 640 | 9,94 | 48,5 | 384,7 | 53,72 | 48/89 |
| YOLO12n | 640 | 9,94 | 48,4 | 389,2 | 51,71 | 43/89 |
| YOLO26n | 640 | 9,17 | 49,1 | 384,5 | 55,47 | 46/89 |
| YOLOv8n | 960 | 11,53 | 48,9 | 412,6 | 58,24 | 70/89 |
| YOLO11n | 960 | 9,94 | 48,1 | 437,4 | 59,92 | 73/89 |
| YOLO12n | 960 | 9,94 | 48,5 | 510,4 | 57,27 | 65/89 |
| YOLO26n | 960 | 9,17 | 48,8 | 435,6 | 60,01 | 64/89 |

Độ chính xác lấy từ [bảng ONNX CPU mục 26.6.3](../muc_26_6_3/ket_qua_B_20261222/onnx_cpu.csv) của cùng bốn lượt B. Không chạy chấm lại nhãn để đo tốc độ. Các chênh lệch nhỏ cần được đọc cùng [khoảng tin cậy mục 26.6.4](../muc_26_6_4/README.md). Nhóm biển nhỏ có cạnh ngắn quy về cỡ 640 dưới 16 px. Mẫu số được giữ nguyên giữa hai cỡ.

## 2. Pipeline video trên máy tính

Phát tệp videotesst2.mp4 ở tốc độ tối đa, toàn khung và cắt ROI đệm 8%. Mỗi cấu hình chạy 3 tiến trình độc lập, mỗi lượt 240 khung, 24 FPS nguồn, skip 11. Mỗi lượt có 20 bước AI. Cột 640/960 đếm cả 60 bước trong 3 lượt. Mốc đầu là trung vị của 3 lần xử lý AI đầu tiên. P50 và P95 tính trên 57 bước còn lại. Cột P95 xấu nhất lấy giá trị lớn nhất trong ba P95 từng lượt. Phân vị được nội suy tuyến tính. Với 19 mẫu, P95 nằm giữa giá trị cao thứ hai và cao nhất, với trọng số 10% cho giá trị cao nhất. Vì vậy P95 tính lại trên 57 mẫu có thể lớn hơn cả ba P95 từng lượt.

| Chế độ | Mô hình | 640/960 | Đầu (ms) | P50 (ms) | P95 (ms) | P95 xấu nhất (ms) | Bước AI/s | Khung nguồn/s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Toàn khung | YOLOv8n | 60/0 | 2184,60 | 47,26 | 92,88 | 76,44 | 5,02 | 60,24 |
| Toàn khung | YOLO11n | 60/0 | 2251,76 | 44,39 | 109,58 | 94,54 | 5,05 | 60,61 |
| Toàn khung | YOLO12n | 57/3 | 2439,94 | 52,89 | 155,61 | 136,62 | 4,44 | 53,32 |
| Toàn khung | YOLO26n | 57/3 | 314,12 | 40,69 | 125,62 | 111,63 | 9,88 | 118,59 |
| Cắt ROI | YOLOv8n | 57/3 | 2256,98 | 55,19 | 159,96 | 142,16 | 4,66 | 55,94 |
| Cắt ROI | YOLO11n | 57/3 | 2299,99 | 52,65 | 131,84 | 120,73 | 4,79 | 57,49 |
| Cắt ROI | YOLO12n | 60/0 | 2460,23 | 58,42 | 280,52 | 280,49 | 4,42 | 53,00 |
| Cắt ROI | YOLO26n | 57/3 | 277,70 | 44,65 | 140,57 | 123,44 | 9,69 | 116,29 |

| Chế độ | Mô hình | CPU tiến trình (%) | Giây CPU/clip | RSS cao nhất (MiB) | Hồ sơ 3 lượt | TP / FP / FN trên 6 clip | F1 trên 6 clip (%) |
|---|---|---:|---:|---:|---:|---:|
| Toàn khung | YOLOv8n | 44,3 | 14,11 | 436,2 | 12 | 36 / 1 / 7 | 90,00 |
| Toàn khung | YOLO11n | 43,7 | 13,86 | 442,0 | 12 | 35 / 0 / 8 | 89,74 |
| Toàn khung | YOLO12n | 42,3 | 15,22 | 459,7 | 15 | 36 / 0 / 7 | 91,14 |
| Toàn khung | YOLO26n | 64,3 | 10,41 | 368,1 | 15 | 35 / 0 / 8 | 89,74 |
| Cắt ROI | YOLOv8n | 45,0 | 15,45 | 459,2 | 15 | 38 / 1 / 5 | 92,68 |
| Cắt ROI | YOLO11n | 45,1 | 15,07 | 467,6 | 12 | 35 / 2 / 8 | 87,50 |
| Cắt ROI | YOLO12n | 43,1 | 15,60 | 452,3 | 15 | 36 / 0 / 7 | 91,14 |
| Cắt ROI | YOLO26n | 70,3 | 11,61 | 381,6 | 15 | 38 / 1 / 5 | 92,68 |

- 24 lượt phát cùng video, tổng cộng 111 hồ sơ thử nghiệm và 333 tệp ảnh được kiểm tra sau khi dừng đồng hồ. [Đối chiếu theo ID](handoff.csv) ghi nhận 3 lần chặn trùng. Tổng số lần ghi lỗi là 0. Mỗi lượt dùng SQLite WAL và thư mục minh chứng tạm biệt lập. Giây CPU/clip cộng thời gian dùng CPU của tất cả luồng rồi lấy trung bình trên 3 lượt. Cấu hình có % CPU cao hơn vẫn có thể tiêu tốn ít giây CPU hơn nếu xử lý xong sớm. Các hồ sơ này lặp theo lần chạy, không đại diện cho số sự kiện độc lập.
- Cả ba lượt YOLOv8n toàn khung đều có 5 cảnh báo và 4 hồ sơ mới. [Nhật ký](raw/events.txt) ghi nhận chặn ID 5 tại tầng lưu, trùng với ID bị chấm FP trên clip này ở mục 26.6.5. Giữ nguyên điểm F1 của tầng cảnh báo.
- TP, FP, FN và F1 lấy từ [6 video phát triển mục 26.6.5](../muc_26_6_5/README.md). Độ trễ và tài nguyên chỉ đo trên một clip chuẩn của [giao thức 26.3](../muc_26_3/README.md). Số lần ghi ảnh và kích thước đầu vào có thể khác nhau theo mô hình. So sánh tốc độ detector thuần ở bảng 1.
- Bước AI gồm tracker, ByteTrack, vẽ lớp ROI, kiểm tra không gian, xác minh thời gian và ghi hồ sơ nếu có. Thời gian giải mã khung nằm trong thông lượng toàn lượt. Không tính thời gian tạo đối tượng trước vòng đọc, truy vấn kiểm tra sau vòng đọc, mạng RTSP, web hoặc trình duyệt.
- Khung nguồn/s bằng tổng 720 khung chia tổng thời gian 3 vòng, gồm cả khởi động trong vòng đọc. Bước AI/s bằng 60 chia cùng thời gian. File chạy không giới hạn nhịp nên đây là thông lượng xử lý tệp. Với skip 11 và nguồn phát đúng 24 FPS, hệ thống chỉ yêu cầu 2 bước AI mỗi giây video.

## 3. Điều kiện đo và giới hạn

- Intel(R) Core(TM) i5-10300H CPU @ 2.50GHz, 4 nhân, 8 luồng logic, RAM hệ thống 15,84 GiB, Windows-11-10.0.26300-SP0. Python 3.12.10, ONNX Runtime 1.30.0, Ultralytics 8.4.152. CPUExecutionProvider, batch 1, 4 luồng nội bộ ONNX và 1 luồng liên toán tử. Đặt OpenCV và PyTorch một luồng khi khởi tạo phép đo.
- Đã đối chiếu SHA-256 của ảnh valid với manifest v14_final và 4 tệp ONNX với mục 26.6.5. Chạy tuần tự, một tiến trình riêng cho mỗi tổ hợp mô hình và cỡ ảnh. Thứ tự ở 960 đảo ngược so với 640. Với mỗi tổ hợp, làm nóng 20 ảnh rồi đo 3 vòng × 137 ảnh theo thứ tự tên. Tổng 3.288 mẫu sau làm nóng. Từng dòng samples trong raw có cùng thứ tự với danh sách images ở raw/inputs.json.
- Dùng [letterbox và decode của 26.4](../muc_26_4/scoring26.py), đầu vào ảnh vuông FP32, ngưỡng điểm 0,001, tối đa 300 dự đoán. Ba đầu ra thông thường dùng NMS IoU 0,5. YOLO26n dùng đầu end-to-end. Tốc độ ảnh/s là nghịch đảo thời gian trung bình từ chuẩn bị đến hết hậu xử lý, loại thời gian đọc và giải mã ảnh. Với video này, đầu vào toàn khung ở cỡ 640 là 384 × 640, cắt ROI là 448 × 640 (cao × rộng). Tương ứng ở 960 là 544 × 960 và 640 × 960. Vì tỷ lệ khung thay đổi, cắt ROI không mặc nhiên giảm số pixel cần xử lý.
- CPU tiến trình = 100 × thời gian CPU tiến trình / (thời gian thực × 8). Mẫu số là toàn bộ năng lực luồng logic của máy. CPU tính trên toàn vòng gồm đọc dữ liệu. RSS là bộ nhớ tiến trình gồm thư viện, bộ đệm và mô hình, lấy mẫu sau từng ảnh hoặc bước AI. Đỉnh giữa hai lần lấy mẫu có thể cao hơn. 1 MiB = 1.048.576 byte.
- Kết quả chỉ có giá trị trên máy tính này, không kiểm soát nhiệt độ và các tiến trình nền. Chưa đo Raspberry Pi 4 ARM64, chưa nghiệm thu 3 × 1.800 giây theo nhịp video, chưa đo throttling hoặc tăng trưởng RAM dài hạn. Không suy ra FPS Pi 4 từ CPU máy tính. Chưa mở tập test và chưa thay đổi trọng số chính thức.

## 4. Đối chứng

Từ thư mục gốc, lệnh sau kiểm tra 32 bản ghi, tính lại các chỉ số thời gian và tài nguyên bằng NumPy, kiểm tra các bảng, liên kết và SHA-256. Không cần chạy lại suy luận.

```powershell
.venv-demo/Scripts/python.exe -B -X utf8 docs/reports/muc_26_6_6/verify.py
```

Để tái lập, dùng bản sao dự án có đủ dữ liệu và thư mục raw mới trống. Chạy [bench.py](bench.py) rồi [video.py](video.py) lần lượt. Chuyển hướng đầu ra UTF-8 của video.py vào artifacts/runs/bench_26_6_6/video.log để đối chiếu ID. Hai chương trình tái sử dụng bản ghi có sẵn cùng mã đầu vào để phục hồi khi bị gián đoạn. Nếu chạy tiếp, giữ các dòng nhật ký của những lượt đã hoàn thành và nối thêm các lượt còn lại. Cần môi trường CPU của dự án, pycocotools và các thư viện trong [tệp thông số](raw/inputs.json). [Benchmark video](../../../deploy/pi4/benchmark_pi4.py) được gọi trực tiếp với model từng lượt, không sửa tệp cấu hình. Tạo bảng bằng [summarize_cpu.py](summarize_cpu.py), sau đó [chart.py](chart.py) và [report.py](report.py). Đánh giá lại nội dung conclusion.md theo kết quả mới trước khi xuất báo cáo và lập bảng mã băm bằng verify.py --seal.
