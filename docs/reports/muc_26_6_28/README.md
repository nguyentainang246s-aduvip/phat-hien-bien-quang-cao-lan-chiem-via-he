# 26.6.28 · Tự động lập bảng và biểu đồ Chương 4

[Đọc nhanh PDF](trial_local/Chuong_4_TRIAL.pdf) · [Word chỉnh sửa được](trial_local/Chuong_4_TRIAL.docx) · [Hình PNG](trial_local/png) · [Hình SVG](trial_local/svg) · [Dữ liệu từng ô](trial_local/tables.json) · [Kiểm thử](verification.txt)

**Bản xem trước có 10 bảng và 5 hình.** Bản này lấy mẫu đã đo của models/best.onnx trên Windows tại [26.6.25](../muc_26_6_25/trial_local/report.md) và [26.6.26](../muc_26_6_26/trial_local/report.md). Mã B_26n chỉ cấu hình chạy. Các trang đều ghi rõ chạy thử. Không dùng để chọn mô hình mới. Thứ tự bảng của bản xem trước độc lập với bản đủ dữ liệu.

**Bản đủ kết quả v15_1_final có 14 bảng và 7 hình.** Hiện đã kiểm thử cách dựng bản này với dữ liệu giả lập trong thư mục tạm. Không công bố số liệu giả lập. Khi có đủ sáu lượt mới, chương trình chạy lại phép đối chiếu 26.6.27 và lưu cả thư mục selection cùng tài liệu. Số liệu theo mô hình ở cỡ cơ sở là 320 cho A và 640 cho B. Kết quả 960 được trình bày riêng. Bảng 4.7 và 4.8 minh họa một mô hình, chọn mã đầu tiên trong nhóm ưu tiên cao nhất khi có nhiều ứng viên hòa. Nếu không có ứng viên đạt, dùng B_26n để phân tích lỗi, không đề cử triển khai.

## Nội dung khi có đủ sáu lượt

| Bảng | Đại lượng | Nguồn kiểm tra |
|---|---|---|
| 4.1 | Epoch đã chạy, epoch tốt nhất, số lần cập nhật và nối phiên | 26.6.24 · audit.json |
| 4.2 | AP50, AP50–95, F1, Recall nhỏ và ảnh âm có FP trên valid | 26.6.27 · images.csv, đối chiếu 26.6.24 |
| 4.3–4.4 | Phân vị trễ, FPS, RSS và độ trễ từng khâu | 26.6.25 · summary.csv và mẫu thô |
| 4.5–4.6 | TP, FP, FN, TN, P/R/F1, số cảnh báo và hồ sơ | 26.6.26 · official.csv, gt.csv, writes.csv |
| 4.7–4.8 | Lỗi theo video ở 2 Hz và mã đối tượng cần rà soát | 26.6.26 · official.csv, items.csv |
| 4.9–4.10 | Nhịp 2 Hz và 8 Hz trên hai nhóm video riêng | 26.6.26 · gt.csv, regression.csv |
| 4.11–4.12 | Xe tải S03, che khuất, ID, hồ sơ và FPS phát lại tệp | 26.6.26 · truck.csv, timeline.csv, writes.csv |
| 4.13–4.14 | F1 khi bỏ từng cảnh, thứ tự ưu tiên và lý do loại | 26.6.27 · sensitivity.csv, priority.csv, decision.json |

### Khác biệt so với 14 bảng giảng viên đề xuất

Đã đọc [đề xuất gốc](../../../Bang_ket_qua_de_xuat_DATN_CCTV.docx) và [bản 22.6.1](../muc_22_6_1/README.md). Giữ các câu hỏi về độ chính xác, biển nhỏ, kết quả từng video, hiệu năng và lỗi. Điều chỉnh cách đánh số để đi từ huấn luyện đến lựa chọn ứng viên.

- Đề xuất 3 và 10 về môi trường và khả năng tổng quát giữa camera chỉ có bằng chứng theo cảnh AI. Không coi đây là kiểm chứng thực địa.
- Đề xuất 5–8 và 11 cần thực nghiệm khác về ngưỡng ROI, thời gian, loại bỏ thành phần, mức độ lấn chiếm và ByteTrack. Chưa có đối chứng mới tương ứng. Không chuyển các số liệu cũ sang v15. Nhịp lấy mẫu khác với thời gian xác nhận.
- Đề xuất 12–13 hiện có số đo CPU và phát lại từng tệp đơn. Chưa đo Pi 4, nhiều camera đồng thời hay mức báo giả trong ngày. Không suy ra khả năng chạy nhiều camera từ FPS.
- Số liệu GT chính theo track đạt CONFIRMED. Bộ chấm phân biệt với cảnh báo phát ra và hồ sơ đã ghi. Các phép đo đều dựa trên dữ liệu phát triển. Tập test ảnh không tham gia tạo báo cáo.

## Cách dùng

Từ thư mục gốc, dùng Python 3.11+ với NumPy và Matplotlib, Node.js với gói docx. Chương trình ưu tiên thư viện docx của runtime Codex cục bộ nếu có. Trên máy khác, cài docx vào đường dẫn Node có thể tìm thấy. Không cần GPU để lập báo cáo.

**Khi đã hoàn tất 26.6.24–26.6.26** dùng thư mục monitor đã được [report26](../muc_26_6_26/report26.py) đối chiếu và xuất thành report. Dùng thư mục đích mới. Mỗi lệnh dưới đây chạy độc lập sau khi lệnh trước thành công.

~~~powershell
$tool = "docs/reports/muc_26_6_28"
$out = "artifacts/runs/chuong4_moi"
python -B "$tool/chapter28.py" --audit artifacts/runs/audit_moi/audit.json --cpu artifacts/runs/cpu_ketqua --video artifacts/runs/video_moi/report --out "$out"
python -B "$tool/verify28.py" "$out"
& "$tool/export_pdf.ps1" -InputFiles "$out/Chuong_4_v15_1_final.docx"
~~~

Lệnh cuối cần Microsoft Word trên Windows. Mỗi lần tạo báo cáo, tệp Word chứa bảng gốc chỉnh sửa được, hình PNG 300 dpi và ghi nguồn. Có thể dùng SVG riêng khi cần phóng to. Kiểm tra lại ngắt trang sau khi thay số liệu, phông chữ hoặc mẫu luận văn. Phần chọn tự động chỉ xếp ưu tiên trên dữ liệu phát triển. Chưa xác nhận mô hình chạy được trên Pi 4.

**Dựng lại bản thử và kiểm tra**

~~~powershell
python -B docs/reports/muc_26_6_28/chapter28.py --trial --out artifacts/runs/chuong4_thu
python -B docs/reports/muc_26_6_28/test_chapter28.py
~~~

Chế độ thử chỉ chấp nhận bộ đo cũ đã khóa mã băm. Không trộn --trial với ba tham số dữ liệu mới. Nếu có thay đổi nguồn thì dừng đối chiếu. Ba lệnh kiểm tra chính xác các bảng, hình và mã băm được ghi trong [biên bản](verification.txt).