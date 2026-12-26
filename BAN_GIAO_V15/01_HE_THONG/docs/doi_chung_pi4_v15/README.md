# Đo đối chứng kích thước suy luận YOLO11n trên Pi 4

**Nếu vừa cập nhật từ GitHub**, mở terminal ở gốc dự án, dùng Python 3.11 trở lên để tạo gói. Chỉ cần thư viện chuẩn trên máy đóng gói. Git đã có mô hình và hai video nguồn. Phép đo chỉ phát `video test.mp4`.

```text
python -B docs/doi_chung_pi4_v15/dong_goi.py
```

Chương trình tạo `docs/doi_chung_pi4_v15/PI4_DOI_CHUNG.zip`. Git không lưu ZIP trùng với các tệp nguồn. Nếu nhận trực tiếp ZIP từ nhóm, có thể bỏ qua bước tạo gói.

1. Đối chiếu SHA-256 với [mã của ZIP chuẩn](PI4_DOI_CHUNG.zip.sha256). Nếu cách nén khác nhau, hãy kiểm tra mã của `SHA256SUMS` sau giải nén và toàn bộ 63 tệp như dưới đây. Khi chuyển ZIP giữa hai máy, mã của **chính ZIP đã chuyển** phải trùng khớp ở cả hai máy.
2. Chép ZIP lên Pi 4, giải nén vào thư mục mới rồi mở Bash tại thư mục chứa `CHAY.sh`. Kiểm tra bằng khối lệnh dưới đây. Dừng nếu không thấy `OK`.

```bash
echo '35e525fca3d5d4bed82b89c53766012c098be62a58cdab5962f0fa1701baa7f5  SHA256SUMS' | sha256sum -c - &&
sha256sum --check --quiet SHA256SUMS && echo OK
```

3. Làm theo bước 2 trong [BAT_DAU.txt](BAT_DAU.txt) của gói. Dùng môi trường Python của đợt ABC. Chỉ khởi chạy `bash CHAY.sh` một lần trong thư mục đã giải nén. Tệp `CHAY.sh` trong cây mã nguồn chỉ là đầu vào cho trình đóng gói.

Xem thêm [tin nhắn cho người nhận ZIP chuẩn](GUI_BAN_CUNG_NHOM.txt), [Word](Huong_dan_Pi4_AB.docx) và [PDF một trang](Huong_dan_Pi4_AB.pdf).

## Câu hỏi đo

Trong [phiên ABC](../../../02_THUC_NGHIEM/nguon/pi4/video_AB.csv), cấu hình bật xác minh ROI đạt trung bình 2 Hz nhưng P95 là 619,678 ms. Có 37 lượt chính ở 960 trong 600 lượt. Nhật ký cũ không gắn thời gian từng lượt với cỡ ảnh. Thử nghiệm này kiểm tra tác động của việc thay đổi cỡ đầu vào khi giữ nguyên các điều kiện khác.

| Điều kiện | A | B |
|---|---|---|
| Cỡ đầu vào chính | 640 cố định | 640, tự chuyển lên 960 theo tracker |
| Xác minh bổ sung trên ROI | Bật, 640 | Bật, 640 |
| Cắt ROI cho lượt chính | Tắt | Tắt |
| Mô hình, video, vùng | YOLO11n v15, video test.mp4, ROI phiên B | Giống A |
| Nhịp | 24 khung/s, bỏ 11 khung, 2 Hz | Giống A |
| Thời lượng | 4 × 300 giây | 4 × 300 giây |

Bốn cặp AB, BA, AB, BA cân bằng vị trí chạy trước và chạy sau. Mỗi lượt là một tiến trình độc lập, đặt lại bám vết và SQLite khi sang lượt khác. Trong mỗi lượt, video mô phỏng 10 giây lặp liên tục. Chỉ đổi `enable_multiscale_confirm` trong RAM. Nhánh xác minh ROI khác với cơ chế tự tăng cỡ. Số lần gọi nhánh này có thể thay đổi do kết quả nhận diện.

## Đọc kết quả

- `KET_QUA.txt` ghi trung vị của bốn P95 từng chế độ, số lượt đạt nhịp, chênh lệch từng cặp và trung vị chênh lệch B trừ A. Giá trị dương nghĩa là P95 cao hơn khi bật tự tăng cỡ. Xem thêm biến động giữa các cặp, nhiệt độ ban đầu và số lần ghi hồ sơ.
- `tong_hop.csv` có 8 dòng. Các cột n, n_640, n_960, P95 và số lượt vượt 500 ms bỏ lượt khởi động đầu tiên của mỗi tiến trình. Các cột Hz, FPS, số hồ sơ và tổng số lần gọi ROI tính cả lượt đầu. Tỷ lệ vượt 500 ms và kết quả đạt nhịp là hai chỉ tiêu riêng.
- `luot_ai.csv` giữ cả lượt đầu, đánh dấu warmup=1. Nhãn px là cỡ đầu vào do tracker sử dụng, không phải độ phân giải video gốc. Khi phân tích độ trễ, lọc warmup=0. Ba khoảng tracking_ms, overlay_verify_ms và record_stage_ms cộng lại thành latency_ms. Khoảng cuối gồm cả vòng kiểm tra có cần ghi hay không. Đối chiếu thêm saved, alerts và roi_calls. Các lượt 960, xác minh và ghi hồ sơ có thể chồng lên nhau. Không cộng các nhóm này như các tập rời nhau.
- `start_lag_ms` đo mức trễ lúc bắt đầu AI so với lịch phát tệp, không phải trễ mạng. Số lượt AI vượt 500 ms không phải số khung RTSP bị rơi.
- `01_A.json` đến `08_A.json` lưu cấu hình, mẫu cảm biến, dấu vết từng lượt và sự kiện. `hashes.json` kiểm tra nội dung khi nhận lại tệp. Không kèm video, trọng số hay ảnh hồ sơ trong ZIP kết quả.

Điều kiện đạt nhịp **cho từng lần chạy** theo [benchmark](../../deploy/pi4/benchmark_pi4.py) gồm tốc độ đọc ≥ 23,76 khung/s, tần suất AI ≥ 1,98 Hz (dung sai 1%) và P95 ≤ 500 ms. Không loại bỏ lần chạy chậm khỏi so sánh. Nếu B không kích hoạt 960, có lỗi lưu, cấu hình khác hoặc bị giảm xung thì phải kiểm tra gói lỗi. Mã đo chờ tối đa 180 giây giữa lượt để nhiệt độ ban đầu về trong mức 3 °C cao hơn lần đầu. Xem nhiệt độ thực ghi trong báo cáo.

## Kiểm chứng khi nhận kết quả

Giải nén gói đầu vào đã gửi trên laptop. Mở Terminal trong thư mục có CHAY.sh. Chạy Python 3.11+ và dùng đường dẫn tuyệt đối tới ZIP kết quả.

```text
python -B deploy/pi4/compare_scales.py verify "DUONG_DAN_TUYET_DOI/KQ_PI4_AB_MA_PHIEN.zip"
```

Bộ kiểm tra dùng thư viện chuẩn Python, không cần chạy ONNX. Đối chiếu thêm mã SHA-256 của ZIP với dòng cuối bên gửi. Chương trình kiểm tra tệp, môi trường, chuỗi khung, cỡ đầu vào, số hồ sơ và tính lại kết quả từ dấu vết.

Trình đóng gói dùng [danh sách SHA-256 đã chốt](SHA256SUMS). Khi Git đổi kiểu xuống dòng, chương trình chỉ nhận dạng văn bản khớp đúng mã đã chốt sau khi đổi LF hoặc CRLF trong bộ nhớ. Nếu mã nguồn, cấu hình, trọng số hoặc video khác bản đo thì chương trình dừng. Giữ riêng gói đã chạy để đối chiếu khi nhận kết quả.

**Giới hạn.** Phép đo trả lời câu hỏi về tốc độ xử lý một tệp cục bộ. Nếu A nhanh hơn, cần đối chiếu thêm Precision và Recall trên các video có nhãn bằng cùng giao thức IoU trước khi đổi mặc định. Không suy ra chất lượng cảnh báo từ số hồ sơ hoặc coi các vòng lặp là cảnh mới độc lập.
