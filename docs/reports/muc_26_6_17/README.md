# 26.6.17 · Tiếp nhận D_26n và đối chứng ONNX trên laptop

[Mở đối chiếu hai mô hình mốc](../../../artifacts/runs/report_26_6_17/reference/index.html) · [Bảng ảnh](images.csv) · [Bảng video](video.csv) · [Từng clip](clips.csv) · [Từng biển](objects.csv)

Đã chạy lại Demo và B_26n trên CPU. **Chưa có kết quả D_26n thực tế.** Các ZIP trong kiểm thử chỉ tồn tại trong thư mục tạm, dùng dự đoán và ONNX của B, nội dung PT giả lập và lịch sử nhân tạo. Không đưa chúng vào bảng thực nghiệm.

## Chạy từ thư mục gốc của dự án

Dùng môi trường .venv-demo đã chuẩn bị cho mục 26.6.11 và thư viện chấm tại artifacts/runs/verify_26_4_local. Cần giữ các báo cáo và tệp cục bộ của 26.6.5–26.6.15, đặc biệt thư mục B_26n được chỉ ra trong [kết quả cũ](../muc_26_6_11/results.json). Các bảng CSV trong thư mục này lưu kết quả đo mốc. Trang xem, ảnh trích và vết suy luận nằm trong artifacts/runs trên máy hiện tại, không được nhúng vào mã nguồn.

Khi Colab báo hoàn tất và in 4 dòng valid, tải nguyên thư mục MyDrive/DATN26/26_6_15/batch8/D_26n thành **một ZIP**. Giữ cả thư mục con D_26n chứa trọng số và thư mục eval mà complete.json trỏ tới. Chỉ dùng ZIP do chính bạn tạo từ notebook 26.6.15. Thay đường dẫn ví dụ dưới đây bằng đường dẫn ZIP thực tế.

```powershell
$py = ".venv-demo/Scripts/python.exe"
$dir = "docs/reports/muc_26_6_17"
$zip = "$HOME/Downloads/D_26n.zip"
& $py -B -X utf8 "$dir/compare17.py" --zip $zip
```

Một lệnh sẽ kiểm tra ZIP, chạy đối chứng ba mô hình và in đường dẫn index.html. Thêm `--check-only` để chỉ kiểm tra và thử đầu ra ONNX, chưa đo ba mô hình. Nếu cần chạy lại, thêm `--repeat` để ghi thư mục mới. Tệp kết quả đặt tại artifacts/runs/report_26_6_17/D_ theo sau bởi 12 ký tự đầu mã băm ZIP. Chỉ công nhận thư mục có done.json và kiểm tra thành công. Trạng thái HOLD cho biết chênh lệch PT/ONNX vượt ngưỡng. Dừng việc chọn mô hình khi gặp lỗi kiểm tra.

```powershell
& $py -B -X utf8 "$dir/test_intake.py"
& $py -B -X utf8 "$dir/verify17.py"
# Tái đo hai mô hình mốc nếu cần
& $py -B -X utf8 "$dir/compare17.py" --baseline --repeat
# Kiểm tra một lượt khác, dùng đường dẫn thư mục vừa in
& $py -B -X utf8 "$dir/verify17.py" "artifacts/runs/report_26_6_17/D_0123456789ab"
```

## Kiểm tra đầu vào

- [intake.py](intake.py) đối chiếu 5 tệp nhúng trong cell 26.6.15, phiên bản dữ liệu, T4 theo khai báo, SHA-256 trọng số khởi tạo, best.pt, last.pt, results.csv và các tệp đánh giá. Không giải nén tùy ý, không chạy mã Python trong ZIP và không nạp trực tiếp PT. Chỉ ONNX đạt bước kiểm tra mới được thử trên CPU và lưu vào thư mục đo riêng. Mã băm nội bộ giúp kiểm tra nhất quán, không bảo đảm xuất xứ nếu người gửi thay đồng thời cả dữ liệu và khai báo.
- Đối chiếu 115 trường gồm 111 tham số kế thừa và 4 định danh/đường dẫn. Kiểm tra effective_start, args.yaml, các mốc resume, số epoch, cập nhật optimizer, EMA, giá trị hữu hạn, epoch tốt nhất và điều kiện dừng sớm. Thư mục dữ liệu tạm Colab có thể thay đổi sau resume.
- Đọc đúng thư mục eval theo complete.json. Kiểm tra GT, bảng 4 dòng, tính lại chỉ số PT và ONNX từ dự đoán đã xuất ở 640 và 960. Ngưỡng chênh lệch tuyệt đối của giao thức là 0,005 mAP50–95 và 0,02 recall biển nhỏ. Kết quả PT được chấm lại từ dự đoán lưu sẵn. Chỉ ONNX được chạy suy luận mới trên máy này.
- Cảnh báo xu hướng trong intake.py so sánh trung bình 5 epoch đầu và cuối. Ví dụ, box loss train giảm, box loss valid tăng và AP trung bình cuối thấp hơn đỉnh trên 0,02 là dấu hiệu cần xem xét. Các quy tắc này chỉ sàng lọc, không kết luận quá khớp hay thiếu khớp. AP native dùng để theo dõi quá trình học. Chỉ số dùng so sánh các mô hình lấy từ cùng bộ chấm.
- [compare17.py](compare17.py) dùng bộ chấm 26.4, paired.clip và score.gt_metrics của 26.6.11. Kiểm tra mốc trước và sau đo, so kết quả ONNX D với kết quả từ ZIP. Nếu có sai khác vượt dung sai, cần xác định nguyên nhân trước khi công bố.

## Kết quả mốc đo lại tại máy

[SỐ LIỆU THỰC NGHIỆM: images.csv] 137 ảnh valid, 395 hộp. Tập con 101 ảnh, 270 hộp loại 36 ảnh liên hệ nguồn với train cũ theo [links.csv](../muc_26_6_13/links.csv). Tập con dùng để phân tích độ nhạy, có ảnh chung với tập 137. Không mở test.

| Mô hình | Cỡ | mAP50–95 trên 137 | mAP50–95 trên 101 | Recall nhỏ trên 137 | P50 / P95 trên 137 (ms) |
|---|---:|---:|---:|---:|---:|
| Demo | 640 | 57,46% | 57,56% | 56/89 | 43,56 / 55,97 |
| B_26n | 640 | 55,47% | 56,49% | 46/89 | 41,33 / 61,91 |
| Demo | 960 | 63,93% | 64,25% | 76/89 | 108,28 / 133,98 |
| B_26n | 960 | 60,01% | 61,27% | 64/89 | 105,15 / 131,31 |

ONNX Runtime CPU, 4 luồng nội bộ, 1 luồng liên toán tử, batch 1. Làm nóng 20 lượt cho mỗi cỡ và mô hình, sau đó đo xen kẽ trên 137 ảnh. Độ trễ gồm letterbox, suy luận và giải mã hộp, loại thời gian đọc tệp. COCOeval dùng ngưỡng điểm tối thiểu 0,001 và maxDets 100 cho AP. Precision, recall và F1 ghép hộp ở điểm 0,25 và IoU 0,50. Biển nhỏ có cạnh ngắn dưới 16 px quy về 640, giữ cùng nhóm khi chạy ở 960. Đây là phép đo laptop, chưa có phép đo Pi 4.

[SỐ LIỆU THỰC NGHIỆM: video.csv, clips.csv, objects.csv] Sáu video mô phỏng có GT v1.1, 43 biển dương và 2 biển âm, lấy mẫu 8 Hz toàn khung với ROI, ngưỡng xác nhận 3 giây và chuyển 640/960 thích ứng. Tính F1 theo kết quả đối chiếu từng đối tượng qua thời gian.

| Mô hình | TP | FP | FN | F1 | TP biển nhỏ |
|---|---:|---:|---:|---:|---:|
| Demo | 40 | 1 | 3 | 95,24% | 8/9 |
| B_26n | 35 | 0 | 8 | 89,74% | 4/9 |

Giữ nguyên FP track 11 của video 6 theo GT đã khóa. Cảnh xe S03 có tab riêng và không tham gia bảng điểm. Hộp tức thời trên xe khác với một cảnh báo đã được xác nhận. Các video đã dùng khi phát triển, không dùng để tuyên bố hiệu năng CCTV thực địa.

## Đọc giao diện và kiểm chứng

Chọn 137 hoặc 101 ảnh, chọn cỡ và lọc các ảnh bị bỏ sót, có dự đoán dư hoặc mô hình ghép khác nhau. Bộ lọc chỉ đổi mẫu đang xem. Ở tab video, kéo thanh thời gian hoặc dùng phím mũi tên. Bật hộp trước bám vết để xem đầu ra tức thời. ID chỉ có ý nghĩa trong từng lượt bám vết. Chọn ảnh để phóng to. Ảnh video JPEG dùng để hiển thị sau đo, suy luận lấy khung từ video gốc.

[verify17.py](verify17.py) kiểm mã băm, đối chiếu GT từ nhãn valid cục bộ với bộ D, tính lại chỉ số, kiểm bảng CSV, đường dẫn ảnh, từng mốc video và từng quyết định Demo/B so với 26.6.11. Bản chạy mốc có 589 tệp được băm, gồm 560 khung xem. Đã thử giao diện trên Edge với hai mô hình. Chưa có lượt D thực để xác nhận đầy đủ luồng ba mô hình trên dữ liệu mới.
