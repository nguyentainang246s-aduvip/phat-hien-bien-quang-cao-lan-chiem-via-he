# Mục 19.2 — Tài liệu và kết quả diễn tập ngày 17/12/2026

Đã cập nhật **4 trong 10 tệp** được đánh dấu ở [bảng kiểm toán 19.1](../muc_19_1/bao_cao.md). Số liệu, vị trí và mã băm trong biên bản 19.1 mô tả thời điểm trước khi sửa. Các liên kết đến tài liệu trong kho mở bản hiện tại.

| Việc cần làm | Mở tài liệu | Nội dung cần kiểm tra |
|---|---|---|
| Tập nói và diễn tập 5 phút | [Lộ trình ôn](../../study_guides/LO_TRINH_ON_THI_BAO_VE_15_01.md) | Tuần 4 phân biệt dữ liệu ảnh và ba nhóm video. Tuần 5 có lệnh chạy, lời thoại và 12 câu phản biện. |
| Mở ứng dụng cục bộ | [Hướng dẫn tài khoản và Terminal](../../../taikhoan%26terminal/Tai_Khoan_RBAC_va_Lenh_Terminal_Trien_Khai.docx) | Trên máy đã cài thư viện, mở trang 2, chạy bước 2.2 và 2.3 trong cùng cửa sổ PowerShell. Trang 3 có trình tự duyệt. |
| Chỉnh sửa báo cáo | [Báo cáo 3 dạng Word](../../../baocao_chuyende/Bao_Cao_3_Bang_Chung_Phap_Ly_Bao_Mat_va_Web_RBAC.docx) | Hình 1 là ảnh đối chiếu của cảnh 01. Trang 5 có bảng thử quyền thay cho sơ đồ cũ. |
| Trình chiếu hoặc in | [Báo cáo 3 dạng PDF](../../../baocao_chuyende/Bao_Cao_3_Bang_Chung_Phap_Ly_Bao_Mat_va_Web_RBAC.pdf) | 6 trang xuất từ bản Word. Không kèm mật khẩu mẫu. |

## Kết quả kiểm tra

[SỐ LIỆU THỰC NGHIỆM: [kiem_tra.json](kiem_tra.json), [pytest.txt](pytest.txt)] Đã kiểm tra 85 lượt liên kết nội bộ trong lộ trình, phân tích cú pháp 8 khối PowerShell và xem bản in của cả hai tài liệu Word. Bộ kiểm thử kết hợp đạt 357 ca trên Python 3.12.16, gồm 311 ca trong `tests/` và 46 ca bổ sung ở mục 14–18. Đối chiếu 106 tệp theo [danh mục mục 18](../muc_18/manifest.json) vẫn khớp.

| Kiểm tra | Kết quả |
|---|---|
| Chạy lại cảnh AI 01 trên Windows bằng Python 3.12.10 của dự án | 240 khung, 4 hồ sơ mới, 12 JPEG đọc được, 0 lỗi ghi và 0 lần bỏ qua do trùng |
| Mở Dashboard tạm thời trên 127.0.0.1, cổng 8501 | 4 hồ sơ chờ duyệt, 4 ảnh có lớp phủ khớp mã SHA-256. Đã dừng máy chủ. |
| Thử trên bản sao riêng bằng trình duyệt và API | Cán bộ xác nhận hồ sơ 1, bác bỏ hồ sơ 2 rồi đánh dấu đã xử lý hồ sơ 1. Đội trưởng mở lại hồ sơ 2. Nhật ký có 4 lần thay đổi. Còn 3 chờ duyệt và 1 đã xử lý. |
| Thử sửa tệp của bản sao | Nhận `HASH_MISMATCH_TAMPERED`. Phiên ban đầu giữ đủ 4 hồ sơ chờ duyệt và 12 ảnh. |

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/review.js:142–155, src/dashboard/web_app.py:4778–4818, src/database/db.py:253–296, deploy/pi4/install_services.sh:2–13] Người dùng đăng nhập bằng tài khoản riêng. Người duyệt kiểm tra mã băm của ảnh có lớp phủ. Lệnh cài dịch vụ trên Pi 4 cần `--install` và tệp JSON của camera. Lệnh không tham số chỉ thực hiện kiểm tra.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Các số liệu F1 và thử bền trích từ [mục 18](../muc_18/bao_cao.md). Mục này chỉ chạy lại cảnh 01 và kiểm thử phần mềm. Chưa thu CCTV thực địa, đo Pi 4, chạy lại toàn bộ đánh giá video hoặc thẩm định căn cứ pháp lý. Hai tài liệu học và bốn prompt ở hàng 5–10 trong biên bản 19.1 nằm ngoài đợt sửa này.
