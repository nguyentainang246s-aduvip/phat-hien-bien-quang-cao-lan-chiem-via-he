# 26.6.29 · Kiểm toán bốn lượt YOLO của v15_1_final

[Báo cáo đối chiếu](group_b/index.html) · [Đồ thị huấn luyện](group_b/report.html) · [Bảng điểm](group_b/valid.csv) · [Kết quả chạy ONNX độc lập](group_b/replay.json)

## Phạm vi

Đã nhận B_v8n, B_11n, B_12n và B_26n. [audit.json](group_b/audit.json) ghi trạng thái ok cho cả bốn lượt, không có lỗi nguồn. Hai lượt A_26n và A_ssdlite chưa nhận. Cờ ready vẫn là false theo giao thức sáu lượt. Kiểm tra lịch sử, phiên GPU, thành phần loss, cấu hình, mã băm đầu ra, nhãn và dự đoán trên valid. Không giải tuần tự hóa tệp PT, không đánh giá tập test, không chạy benchmark tốc độ, không thay mô hình trên hệ thống.

## Cách xử lý lỗi đọc lịch sử

Hàm trends ở [audit24.py](../muc_26_6_24/audit24.py#L188) mặc định thành phần thứ ba là dfl_loss. Kết quả B_26n ghi train/l1_loss và val/l1_loss, phù hợp với lựa chọn loss theo use_dfl trong Ultralytics 8.4.152. [audit29.py](audit29.py) chạy lại bộ kiểm tra gốc và yêu cầu đúng cặp trường theo từng kiến trúc. Riêng bước tính xu hướng dùng bản sao trong RAM để chuyển giá trị L1 vào vị trí thứ ba của phép cộng. Đối chiếu lại từng tổng train và valid với box + cls + l1 trực tiếp. Không quy đổi giá trị L1 thành DFL và không so sánh độ lớn loss giữa các kiến trúc. Không sửa ZIP, bộ chấm, tệp khóa hay quy tắc xếp hạng 26.6.27.

Bản 26.6.24 gốc và ô Colab cũ vẫn đọc theo DFL. Khi có thêm A_26n và A_ssdlite, dùng **audit29.py với cả sáu nguồn trong một lần**, rồi tạo lại gói 26.6.25 cho đủ sáu lượt từ cùng audit. Không ghép hai bảng kết quả thuộc các lần kiểm toán khác nhau.

## Đối chiếu số liệu

- [training.csv](group_b/training.csv) ghi 100 epoch mỗi lượt, cùng batch 8, 924 ảnh chính mỗi epoch. B_12n ghi 1.508 bước, ba lượt còn lại 1.507. Tất cả nằm trong giới hạn kiểm toán 1.513. Chưa xác định nguyên nhân chênh một bước. Không khẳng định số lần cập nhật hoàn toàn bằng nhau.
- [valid.csv](group_b/valid.csv) gồm 16 dòng PT/ONNX ở 640 và 960. Trên các dự đoán đã lưu, cả 8 cặp đều có chênh AP và Recall nhỏ bằng 0. Kiểm tra thêm với CPU là một phép đo khác.
- [replay29.py](replay29.py) kiểm CRC, SHA-256 ZIP và mô hình, chạy lại ONNX CPU 4 luồng trên 198 ảnh valid của gói fit. [compare29.py](compare29.py) dùng cùng COCOeval và bộ chấm điểm vận hành. Đầu ra thô nằm trong artifacts/runs/audit_26_6_29/onnx2. Đối chiếu bằng mã băm ghi tại replay.json. Kiểm tra độ trùng khớp với sai số tuyệt đối 10⁻⁹ cho 7/8 cấu hình. YOLO26n 960 lệch duy nhất AP50–95 từ 0,583357288998 lên 0,583358056390. Chưa cô lập nguyên nhân. Các số đếm TP/FP/FN, số biển nhỏ và số ảnh âm có FP đều khớp. Chênh lệch không đổi thứ tự AP ở 960.
- Tại 640, B_26n đứng đầu AP50–95 nhưng có 73/127 biển nhỏ, ít nhất trong nhóm. B_11n có F1 cao nhất ở cả hai cỡ. B_12n ở 960 tìm được 105/127 biển nhỏ và tạo 168 hộp dư. Đây là các chỉ số trên ảnh valid, chưa phải cảnh báo theo thời gian trên video.

## Tái lập từ thư mục gốc

Dùng môi trường của 26.6.23–26.6.26, giữ nguyên tên ZIP. Thư mục đích phải mới. Ví dụ cho đúng bốn tệp đã gửi.

~~~powershell
$tool = "docs/reports/muc_26_6_29"
$run = "artifacts/runs/recheck_B"
$z = (Get-Content "$tool/group_b/audit.json" -Raw -Encoding UTF8 | ConvertFrom-Json).runs.PSObject.Properties.Value | Where-Object { $_.status -eq "ok" } | ForEach-Object { $_.sources[0].Split("!")[0] }
python -B "$tool/audit29.py" @z --out "$run/audit"
python -B docs/reports/muc_26_6_25/prepare.py --audit "$run/audit/audit.json" --out "$run/pack"
python -B "$tool/replay29.py" "$run/pack" "$run/audit/audit.json" "$run/onnx"
python -B "$tool/compare29.py" "$run/audit/audit.json" "$run/onnx" "$run/replay.json"
python -B "$tool/test_audit29.py"
~~~

Mã thoát 2 của công cụ kiểm toán báo chưa đủ sáu lượt đạt. Kiểm tra từng trạng thái trước khi làm tiếp. Mã 2 của compare29 sau khi ghi JSON báo có ít nhất một chỉ số chênh quá 10⁻⁹. Mức kiểm tra tái lập này độc lập với điều kiện chuyển đổi PT sang ONNX. Đối chiếu mô hình thực tế cần dữ liệu gốc đúng đường dẫn. Để kiểm tra trên máy khác, chạy kiểm toán lại với các đường dẫn ZIP mới.
