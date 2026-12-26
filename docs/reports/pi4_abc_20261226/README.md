# Raspberry Pi 4 Model B · Phiên 26/12/2026

[Mục 5.4 dạng Word](Chuong_5_4_Thuc_nghiem_Pi4.docx) · [PDF](Chuong_5_4_Thuc_nghiem_Pi4.pdf) · [Công cụ đối chiếu](kiem_chung.py)

Hai lần chạy 300 giây đạt trung bình 2 lượt AI/giây. P95 cao hơn ngân sách 500 ms ở cả hai lần. Đợt B phát lặp tệp cục bộ. Chưa đo trực tiếp camera, mạng, Dashboard hoặc vận hành 24/7. Các đợt A, B và C trong mục 5.4 là ba bài đo phần cứng, độc lập với cách đặt tên hai đợt chấm cảnh báo ở mục 5.3.

## Đối chiếu báo cáo với tệp nguồn

| Nội dung | Dữ liệu | Cách kiểm chứng |
|---|---|---|
| Bảng 5.3 | [11 lần chạy A](so_lieu/video_AB.csv) | Từ ZIP `ngan`, lấy trung vị riêng từng cột của 3 lần chạy mỗi cấu hình. Hai dòng video1 so sánh xác minh ROI riêng. |
| Bảng 5.4 | [2 lần chạy B](so_lieu/video_AB.csv) | Từ ZIP `ben`, so sánh `paced_off` và `paced_on`. Mỗi chế độ chỉ chạy một lần. Tệp `video test.mp4` lặp 30 vòng. |
| Hình 5.2 | [120 mẫu đo](so_lieu/tai_nguyen_B.csv) · [Hình PNG](Hinh_5_2_tai_nguyen.png) | Đọc `time_s`, `rss_mib` và `soc_temp_c` trong JSON của mỗi chế độ. Đỉnh là giá trị cao nhất quan sát được. |
| Bảng 5.5 | [10 cấu hình ảnh C](so_lieu/anh_C.csv) | Dùng `total_fps` và `total_p95_ms` từ mẫu CSV gốc trong ZIP `OK`. F1 lấy riêng từ [bảng xác thực ONNX](../ssdlite_v15/valid.csv), đối chiếu [SHA-256 mô hình](../ssdlite_v15/sources.json). |
| Nguồn gốc | [Mã băm và trạng thái](so_lieu/kiem_chung.json) | Đối chiếu 3 ZIP kết quả, 2 gói đầu vào, mô hình của dự án và nhật ký của phiên. |

[ĐÃ XÁC MINH TRONG CODE: deploy/pi4/benchmark_pi4.py:49–69,107–158] Tốc độ đọc bằng số khung đã đọc chia thời gian chạy. Tần suất AI chỉ đếm lượt chính. Mức 24 khung/giây không đồng nghĩa với nhận diện 24 lần/giây. P95 đo từ sau khi đọc khung đến khi xử lý xong, loại lần đầu. Mã đo có thể đọc bù khi trễ nhịp. Điều kiện đạt đồng thời gồm tốc độ đọc, tần suất AI và P95. Không lượt nào trong 13 lượt đạt cả ba điều kiện.

[ĐÃ XÁC MINH TRONG CODE: deploy/pi4/pi_runtime.py:54–68] Sau mỗi lần chạy chương trình kiểm tra SQLite WAL, đọc lại ba ảnh của mỗi hồ sơ và kiểm tra toàn vẹn. Các ZIP kết quả ghi số hồ sơ được xác minh tại thời điểm đo. Cơ sở dữ liệu tạm và các ảnh đó không nằm trong ZIP. Số hồ sơ không thay thế TP, FP hoặc F1.

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_26_6_25/bench.py:156–219] Đợt C đo trên ảnh đã giải mã, mỗi lần một ảnh. Tốc độ tính từ tổng thời gian tiền xử lý, ONNX và hậu xử lý, không gồm bám vết, kiểm tra vi phạm và lưu hồ sơ. Chỉ so sánh mô hình ở cùng kích thước đầu vào. P95 ảnh và P95 của pipeline video thuộc hai phép đo khác nhau.

## Cách chạy lại kiểm tra

Dùng Python 3.11 trở lên từ thư mục gốc dự án. Tệp [kiem_chung.py](kiem_chung.py) chỉ đọc ZIP và tệp số liệu. Không chạy lại AI, không kết nối Pi và không thực thi mã trong ZIP.

```powershell
$nguon = Join-Path $HOME 'Downloads/Do_Pi4_ABC_20261226'
python -B docs/reports/pi4_abc_20261226/kiem_chung.py "$nguon"
```

Có thể dùng trực tiếp thư mục con `Phien_20261226_013923_577476`. Thêm `--out artifacts/runs/kiem_chung_pi4_moi` để tạo lại ba CSV và một JSON trong thư mục mới. Nếu máy khác chưa có hai gói đầu vào ở vị trí mặc định, thêm `--packs "D:\Goi_do_Pi4"` với thư mục có cả `DATN_PI4.zip` và `DO_ANH_V15.zip`. Gói chứa ảnh xác thực được chia sẻ riêng trong nhóm.

[SỐ LIỆU THỰC NGHIỆM: so_lieu/kiem_chung.json] Gói video ghi commit `0a008802`. Trọng số YOLO11n khớp giữa gói video, gói ảnh và dự án. Bốn tệp khác giữa gói và workspace tại lúc rà soát thuộc Dashboard và bộ đánh giá. Bài đo không chạy Dashboard và không chấm Ground Truth. Không dùng kết quả này để quy thời gian xử lý cho bộ chấm IoU trung vị.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Kiểm chứng tệp xác nhận tính nhất quán của bộ dữ liệu nhận được. Phiên này không kèm xác nhận phần cứng độc lập. A và B chỉ lưu P50/P95 trong JSON và bảng tổng hợp. Có thể so khớp hai tệp nhưng không thể tính lại các phân vị video từ từng lượt. C có đủ 5.940 mẫu thời gian để tính lại các phân vị.

## Bài đo nên làm tiếp

1. Giữ video, ROI, số luồng, nhịp 2 Hz và thiết bị. So sánh YOLO11n 640 cố định với 640 có tăng lên 960. Đổi thứ tự và lặp lại mỗi cấu hình ít nhất ba lần. Kiểm soát nhiệt độ đầu lượt.
2. Ghi từng lượt cùng kích thước đầu vào thực, các nhánh xác minh, thời gian ghi hồ sơ và số lần vượt 500 ms. Đã có 37/600 lượt chính ở 960 px trong mỗi bài B. Tỷ lệ này gợi ý hướng kiểm tra, chưa chứng minh nguyên nhân P95.
3. Nếu cần chọn mô hình cuối dựa trên Pi, chạy thêm YOLO26n trong cùng pipeline video và đối chiếu chất lượng trên cùng nhãn. Khi có camera, đo cả thời gian từ nhận khung đến ghi hồ sơ, tỷ lệ khung bỏ, mất kết nối và tải khi có người mở Dashboard.
