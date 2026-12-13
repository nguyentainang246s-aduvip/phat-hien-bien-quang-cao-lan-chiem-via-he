# Phiếu rà soát số liệu và câu chữ trước khi nộp

**Ngày đối chiếu 13/12/2026 · DATN20224083 · Mục 12**

Đã đọc nội dung 3 DOCX, 5 PDF trong phạm vi tài liệu dự án, gồm bảng Word và bố cục sáu trang Báo cáo 3. Không sửa Word, PDF hoặc slide. Các đoạn dưới là đề nghị thay khi chủ nhiệm đồ án duyệt. Số đoạn Word tính cả đoạn trong ô bảng, bắt đầu từ 1. Có thể tìm theo cụm từ nếu Word hiển thị vị trí khác.

## 1. Báo cáo 3 · Bằng chứng, bảo mật và Web RBAC

Đối chiếu [Word](../../../baocao_chuyende/Bao_Cao_3_Bang_Chung_Phap_Ly_Bao_Mat_va_Web_RBAC.docx) với [PDF sáu trang](../../../baocao_chuyende/Bao_Cao_3_Bang_Chung_Phap_Ly_Bao_Mat_va_Web_RBAC.pdf). Ưu tiên sửa trước khi chiếu các dòng về mật khẩu, kết quả kiểm thử, khối lượng rà soát và tính bất biến.

| Trang PDF · vị trí Word | Kết quả đối chiếu | Câu thay hoặc việc cần làm |
|---|---|---|
| 1–2, 6 · đoạn 15, 35, 156 | 33 đạt và 1 bỏ qua thuộc lần cũ. Cụm 33/33 dễ bỏ qua ca bị bỏ qua | “Lượt kiểm thử ngày 13/12/2026 có 247 ca đạt, 0 ca bỏ qua. Trong đó 13 ca thuộc test_audit_regressions.py.” Không gộp thêm 33 ca của lượt chạy trọng tâm |
| 1–2 · đoạn 11, 30–33 | 0,854 ms cho một ảnh JPEG 426,9 KB là số cũ. Mục 12 chưa đo riêng chi phí băm | Giữ kèm cấu hình và nhật ký gốc nếu có. Nếu không, bỏ số này khỏi ô kết quả chính. Không dùng thời gian suy luận làm thời gian băm |
| 2 · đoạn 47 | 13 TP, 2 FP và Precision 86,67% đúng. Địa điểm thực chưa xác minh. Chưa có phép đo cán bộ loại hết FP | “Trên ba video do AI tạo từ ảnh, 13/15 cảnh báo ghép đúng theo nhãn. Hai cảnh báo còn lại cần cán bộ xem lại.” |
| 2 · đoạn 53 | 339 → 3 trong tài liệu cũ không tương ứng phép đo hiện tại. Không có nhãn hay đo thời gian cán bộ trong benchmark | “Trên 100 khung, có 439 lượt hộp thỏa điều kiện không gian và 4 sự kiện mới. Hai số đếm không đo mức giảm báo sai hay khối lượng rà soát.” |
| 3 · đoạn 58, 70, 73, 75 | Không phải mọi `CONFIRMED` đều tạo một bản ghi. Có điều kiện quyền ghi, khử trùng và xử lý lỗi | “Khi hồ sơ mới được ghi thành công với cấu hình mặc định, hệ thống lưu ba JPEG. SHA-256 đầy đủ trong SQLite áp dụng cho ảnh records. Trên ảnh chỉ in 10 ký tự đầu mã băm raw.” |
| 3 · kiểm tra ảnh | API `GET /api/violations/{id}/verify` gọi hàm kiểm tra tệp có lớp phủ | Phân biệt `RECORD_NOT_FOUND`, `FILE_MISSING`, `NO_HASH_RECORDED`, `VERIFIED_INTACT` và `HASH_MISMATCH_TAMPERED`. Thiếu tệp chưa chứng minh bị sửa |
| 4 · đoạn 96, 99, 102, 105 | Đọc lược đồ CSDL thử được 21 cột violations, 7 users và 10 audit_logs. Công thức biên 30 px / 15% đã cũ | Giữ số cột. Thay bằng “Cùng camera, IoU từ 0,40 và chênh tâm mỗi trục không vượt 35% kích thước lớn hơn tương ứng. Hồ sơ pending và confirmed còn hiệu lực. Dismissed được xét trong 24 giờ theo mặc định.” |
| 4 · đoạn 106–109 | WAL và phiên phát theo sid có trong mã. Chưa thử 1–4 camera ngoài đường | Ghi “Đã thử trên một máy Windows, ba clip phát tuần tự.” Khi mô tả tệp dữ liệu, lưu ý SQLite WAL có thể có cả tệp -wal và -shm |
| 5 · Hình 2 và bảng quyền | Hình minh họa có thông tin đăng nhập mẫu | Dùng bản đã che thông tin hoặc không chiếu hình. Thay bằng màn hình đã đăng nhập chỉ thể hiện vai trò. Không đọc mật khẩu khi demo |
| 1–2, 4–6 · đoạn 50, 103, 151–153, 163 | Nhật ký ứng dụng và mã băm cùng nằm trên máy cục bộ. Chưa chứng minh tính bất biến | “Ứng dụng ghi hoạt động duyệt vào SQLite. Có thể đối chiếu tệp với mã băm đã lưu. Người có quyền sửa cả tệp và CSDL nằm ngoài phạm vi bảo đảm này.” |

[SỐ LIỆU THỰC NGHIỆM: [kiểm thử](nhat_ky.txt), [mốc 01](../baseline_01_16e2e2d0/baseline.json), [đối tượng và nhãn](ket_qua_video.json), [benchmark](final_onnx.md), [ảnh hai đường chạy](cli_dashboard.json)]

[ĐÃ XÁC MINH TRONG CODE: src/evidence/saver.py:142–194, src/evidence/recorder.py:21–75, src/incident.py:4–19, src/database/db.py:103–187,253–330,575, src/dashboard/web_app.py:4303–4306,4470–4472]

**Có thể giữ** thông số scrypt n = 16384, r = 8, p = 1, đầu ra 32 byte, phiên mặc định 8 giờ và cookie HttpOnly, SameSite=Lax. Cần nói rõ đây là ứng dụng cục bộ. Đường tương thích PIN khi được bật có thể cấp quyền đội trưởng. Tránh khẳng định mọi thao tác luôn truy được một tài khoản cá nhân trong cấu hình này.

[ĐÃ XÁC MINH TRONG CODE: src/database/db.py:27–36, src/dashboard/web_app.py:110–114,4507–4527,4623,4866]

## 2. Hai tệp Word còn lại

| Tệp / vị trí | Việc cần làm khi duyệt tài liệu |
|---|---|
| [Bảng kết quả đề xuất](../../../Bang_ket_qua_de_xuat_DATN_CCTV.docx) · Bảng 1, đoạn 5, 12, 18, 24 | Mẫu ghi YOLOv8n. Dùng YOLO26n cho mô hình hiện hành. Chỉ giữ dòng YOLOv8n nếu có đo đối chứng độc lập. Những ô thiếu phép đo ghi “Chưa đo”. Tách mAP trên ảnh, F1 theo đối tượng video, thông lượng CPU và thử cấu hình biên |
| [Tài khoản và lệnh](../../../taikhoan%26terminal/Tai_Khoan_RBAC_va_Lenh_Terminal_Trien_Khai.docx) · đoạn 38, 52–65, 68, 77 | Dùng CSDL demo riêng. Bỏ diễn giải giảm spam 99,1% và mô tả kiểm thử làm mờ đã gỡ. Số 13 ca của tệp hồi quy còn đúng. Giữ F1 89,66% cùng phạm vi ba clip AI. Không gửi tệp chứa thông tin đăng nhập cho người xem |
| Cùng tệp · đoạn 88–101 | Thay lệnh cài dịch vụ cũ bằng hướng dẫn [Pi 4 hiện tại](../../../deploy/pi4/README_PI4.md). `bash deploy/pi4/install_services.sh --check` chỉ kiểm tra. Khi triển khai thật mới dùng `--install` với tệp cấu hình camera riêng. Không đưa URL chứa thông tin truy cập vào slide hoặc lịch sử lệnh |

[ĐÃ XÁC MINH TRONG CODE: main.py:514–562, deploy/pi4/install_services.sh:1–65, src/evaluation/benchmark.py:270–285,392–399]

## 3. Tài liệu lịch sử và số liệu trên ảnh

- Các PDF ngày 01, 02, 03 và phân công trong `tailieuhoc30ngay/` gắn mốc `e3126784`. Giữ làm tài liệu học tại mốc đó. Không dùng vị trí dòng hoặc thông số ở đó để mô tả phiên bản hiện hành. [Bảng tra hiện tại](../../overview/Bang_tra_cuu_kien_thuc.md).
- [Nhật ký test ảnh](../../../artifacts/evaluation/test_eval_v13_clean.log) ghi rõ `split=test`, `imgsz=1280`, Precision 88,03%, Recall 81,62%, mAP@50 90,44% và mAP@50–95 63,37%. [Báo cáo tiến độ cũ](../kiem_tra_so_lieu_train_moi_nhat.md) có nhóm số này nhưng còn liên kết tuyệt đối tới tệp ngoài dự án. Đây là kết quả lịch sử. Dòng 4 của nhật ký ghi 3.132.707 tham số sau fuse, khác 2.375.031 của mô hình hiện hành. Không gán mAP@50 90,44% cho mô hình đang demo.
- [Kết quả test trực tiếp](../../../artifacts/experiments/model_comparison/results/all_models_test_direct.json) có 267 ảnh, 718 hộp, 146 tên gốc duy nhất. YOLO26n đạt mAP@50 88,65% ở 960 và 86,33% ở 640. [Kết quả validation](../../../artifacts/experiments/model_comparison/results/all_models_val_direct.json) tách các khóa val640, val960 và các biến thể có hậu tố _e2e. Giữ đúng khóa khi dẫn số.
- Mã SHA-256 của [trọng số thí nghiệm](../../../artifacts/experiments/model_comparison/results/yolo26n_960/weights/best.pt) trùng với `models/best.pt`. [Bản đối chiếu](kiem_chung.json) ghi thông tin mô hình và số liệu trích từ JSON. Không chuyển các số PyTorch này sang cột ONNX. Mục 12 không chạy lại huấn luyện hoặc đánh giá ảnh.
- Ưu tiên [biên bản mục 12](bao_cao.md) cho kết quả video và hai benchmark có tên `final_*.md` trong thư mục này. Giữ các bản xuất cũ để đối chiếu lịch sử. Nếu sửa bản nộp, sửa Word trước, xuất lại PDF rồi kiểm tra ngắt trang, hình và số liệu sau xuất.

[SỐ LIỆU THỰC NGHIỆM: all_models_test_direct.json, all_models_val_direct.json, test_eval_v13_clean.log, kiem_chung.json]

[ĐÃ XÁC MINH TRONG CODE: artifacts/experiments/model_comparison/run_test_eval_all.py:27–29,47–56, artifacts/experiments/model_comparison/run_val_all.py:20–22,45–86]

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Không dùng bất kỳ kết quả nào ở trên để xác nhận giá trị pháp lý, số giờ cán bộ tiết kiệm, tốc độ Pi 4 hoặc tỷ lệ báo sai ngoài đường.
