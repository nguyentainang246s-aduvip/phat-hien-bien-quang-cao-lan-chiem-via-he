# Sơ đồ hệ thống DATN20224083

## Bộ đang dùng cho v15

Bản báo cáo dùng YOLO11n trên v15_1_final. Mở [thư mục sơ đồ hiện hành](../BAN_GIAO_V15/03_BAO_CAO/So_do), [Word](../BAN_GIAO_V15/03_BAO_CAO/Do_an.docx) hoặc [PDF](../BAN_GIAO_V15/03_BAO_CAO/Do_an.pdf). Nếu chỉ có mã nguồn, giải nén gói bàn giao v15 tại thư mục gốc dự án để mở các liên kết.

| Hình | Trang in | Nội dung | Phạm vi | Bản sửa | Bản chèn |
|---|---:|---|---|---|---|
| 3.1 | 7 | Ca sử dụng | Quyền chung, quyền xét duyệt và quyền quản trị | [Draw.io](../BAN_GIAO_V15/03_BAO_CAO/So_do/01_Use_Case.drawio) | [SVG](../BAN_GIAO_V15/03_BAO_CAO/So_do/01_Use_Case.svg) |
| 3.2 | 8 | Sơ đồ khối | Vai trò của ROI và hai nơi lưu dữ liệu | [Draw.io](../BAN_GIAO_V15/03_BAO_CAO/So_do/02_So_do_khoi.drawio) | [SVG](../BAN_GIAO_V15/03_BAO_CAO/So_do/02_So_do_khoi.svg) |
| 3.3 | 9 | Xử lý video | Chờ nguồn, đặt lại theo dõi, chọn cỡ ảnh và ghi hồ sơ | [Draw.io](../BAN_GIAO_V15/03_BAO_CAO/So_do/03_Luu_do_xu_ly_video.drawio) | [SVG](../BAN_GIAO_V15/03_BAO_CAO/So_do/03_Luu_do_xu_ly_video.svg) |
| 3.5 | 12 | Xác định lấn chiếm | Kiểm tra mẫu, vị trí, chuyển động, thời gian, điểm và chống trùng | [Draw.io](../BAN_GIAO_V15/03_BAO_CAO/So_do/04_Luu_do_xac_dinh_lan_chiem.drawio) | [SVG](../BAN_GIAO_V15/03_BAO_CAO/So_do/04_Luu_do_xac_dinh_lan_chiem.svg) |
| 3.6 | 14 | Cơ sở dữ liệu | Bốn bảng SQLite, khóa và liên hệ do ứng dụng quản lý | [Draw.io](../BAN_GIAO_V15/03_BAO_CAO/So_do/05_ERD.drawio) | [SVG](../BAN_GIAO_V15/03_BAO_CAO/So_do/05_ERD.svg) |
| 3.7 | 15 | Tuần tự xét duyệt | Kiểm tra ảnh, xung đột trạng thái và nhật ký quyết định | [Draw.io](../BAN_GIAO_V15/03_BAO_CAO/So_do/06_So_do_tuan_tu.drawio) | [SVG](../BAN_GIAO_V15/03_BAO_CAO/So_do/06_So_do_tuan_tu.svg) |
| 4.1 | 18 | Huấn luyện và lựa chọn | Bốn ứng viên YOLO, tăng cường tập train và kiểm tra ONNX | [Draw.io](../BAN_GIAO_V15/03_BAO_CAO/So_do/07_Huan_luyen_AI.drawio) | [SVG](../BAN_GIAO_V15/03_BAO_CAO/So_do/07_Huan_luyen_AI.svg) |
| 4.3 | 26 | Triển khai | Phân biệt phiên giám sát trên PC với phạm vi đo trên Pi 4 | [Draw.io](../BAN_GIAO_V15/03_BAO_CAO/So_do/08_So_do_trien_khai.drawio) | [SVG](../BAN_GIAO_V15/03_BAO_CAO/So_do/08_So_do_trien_khai.svg) |

Đọc theo **số trang in** ở chân trang. PDF có 6 trang đầu không đánh số. Các số 01–08 ở tên tệp là thứ tự sơ đồ. Hình 3.4, 3.8 và 4.2 dành cho ảnh giao diện và đồ thị nên số hình trong báo cáo có khoảng cách.

Ba lưu đồ 3.3, 3.5 và 4.1 dùng Đ cho nhánh đúng, S cho nhánh sai. Ở Hình 3.7, `opt` chỉ bước có điều kiện, `break` dừng xử lý yêu cầu và `alt` tách các kết quả thay thế.

---

## Kho lịch sử của các mục 23 và 24

Các bản dưới đây được giữ để truy nguyên. Một số hình và thuyết minh mô tả cấu hình cũ. Khi làm báo cáo, dùng bộ v15 ở đầu trang.

Mỗi thư mục lưu bản Draw.io có thể chỉnh sửa, các bản xuất SVG, PNG, PDF, thuyết minh Word và PDF, cùng bảng đối chiếu mã nguồn và câu hỏi bảo vệ.

| Mục | Sơ đồ | Chỉnh sửa | Chèn vào Word | Thuyết minh | Đối chiếu |
|---|---|---|---|---|---|
| 23.1 | [Ca sử dụng](23.1_Use_Case/Use_Case.pdf) | [Draw.io](23.1_Use_Case/Use_Case.drawio) | [SVG](23.1_Use_Case/Use_Case.svg) | [Word](23.1_Use_Case/Thuyet_minh_Use_Case.docx) | [Dẫn chứng](23.1_Use_Case/Doi_chieu_va_cau_hoi.md) |
| 23.2 | [Sơ đồ khối tổng thể](23.2_So_do_khoi_tong_the/So_do_khoi.pdf) | [Draw.io](23.2_So_do_khoi_tong_the/So_do_khoi.drawio) | [SVG](23.2_So_do_khoi_tong_the/So_do_khoi.svg) | [Word](23.2_So_do_khoi_tong_the/Thuyet_minh_So_do_khoi.docx) | [Dẫn chứng](23.2_So_do_khoi_tong_the/Doi_chieu_va_cau_hoi.md) |
| 23.3 | [Lưu đồ xử lý video](23.3_Luu_do_xu_ly_video/Luu_do_xu_ly_video.pdf) | [Draw.io](23.3_Luu_do_xu_ly_video/Luu_do_xu_ly_video.drawio) | [SVG](23.3_Luu_do_xu_ly_video/Luu_do_xu_ly_video.svg) | [Word](23.3_Luu_do_xu_ly_video/Thuyet_minh_Luu_do_xu_ly_video.docx) | [Dẫn chứng](23.3_Luu_do_xu_ly_video/Doi_chieu_va_cau_hoi.md) |
| 23.4 | [Lưu đồ xác định lấn chiếm](23.4_Luu_do_xac_dinh_lan_chiem/Luu_do_xac_dinh_lan_chiem.pdf) | [Draw.io](23.4_Luu_do_xac_dinh_lan_chiem/Luu_do_xac_dinh_lan_chiem.drawio) | [SVG](23.4_Luu_do_xac_dinh_lan_chiem/Luu_do_xac_dinh_lan_chiem.svg) | [Word](23.4_Luu_do_xac_dinh_lan_chiem/Thuyet_minh_Luu_do_xac_dinh_lan_chiem.docx) | [Dẫn chứng](23.4_Luu_do_xac_dinh_lan_chiem/Doi_chieu_va_cau_hoi.md) |
| 23.5 | [Sơ đồ cơ sở dữ liệu](23.5_ERD/ERD.pdf) | [Draw.io](23.5_ERD/ERD.drawio) | [SVG](23.5_ERD/ERD.svg) | [Word](23.5_ERD/Thuyet_minh_ERD.docx) | [Dẫn chứng](23.5_ERD/Doi_chieu_va_cau_hoi.md) |
| 23.6 | [Sơ đồ tuần tự](23.6_So_do_tuan_tu/So_do_tuan_tu.pdf) | [Draw.io](23.6_So_do_tuan_tu/So_do_tuan_tu.drawio) | [SVG](23.6_So_do_tuan_tu/So_do_tuan_tu.svg) | [Word](23.6_So_do_tuan_tu/Thuyet_minh_So_do_tuan_tu.docx) | [Dẫn chứng](23.6_So_do_tuan_tu/Doi_chieu_va_cau_hoi.md) |
| 23.7 | [Lưu đồ xây dựng và huấn luyện YOLO26n](23.7_Huan_luyen_AI/Huan_luyen_AI.pdf) | [Draw.io](23.7_Huan_luyen_AI/Huan_luyen_AI.drawio) | [SVG](23.7_Huan_luyen_AI/Huan_luyen_AI.svg) | [Word](23.7_Huan_luyen_AI/Thuyet_minh_Huan_luyen_AI.docx) | [Dẫn chứng](23.7_Huan_luyen_AI/Doi_chieu_va_cau_hoi.md) |
| 23.8 | [Sơ đồ triển khai hệ thống](23.8_So_do_trien_khai/So_do_trien_khai.pdf) | [Draw.io](23.8_So_do_trien_khai/So_do_trien_khai.drawio) | [SVG](23.8_So_do_trien_khai/So_do_trien_khai.svg) | [Word](23.8_So_do_trien_khai/Thuyet_minh_So_do_trien_khai.docx) | [Dẫn chứng](23.8_So_do_trien_khai/Doi_chieu_va_cau_hoi.md) |

### Hình minh họa kỹ thuật đã lưu

| Mục | Sơ đồ | Chỉnh sửa | Chèn vào Word | Thuyết minh | Đối chiếu |
|---|---|---|---|---|---|
| 24.1 | [Kiến trúc mô hình YOLO26n](24.1_Kien_truc_YOLO26n/Kien_truc_YOLO26n.pdf) | [Draw.io](24.1_Kien_truc_YOLO26n/Kien_truc_YOLO26n.drawio) | [SVG](24.1_Kien_truc_YOLO26n/Kien_truc_YOLO26n.svg) | [Word](24.1_Kien_truc_YOLO26n/Thuyet_minh_Kien_truc_YOLO26n.docx) | [Dẫn chứng](24.1_Kien_truc_YOLO26n/Doi_chieu_va_cau_hoi.md) |
| 24.2 | [Nguyên lý ghép nối của ByteTrack](24.2_Nguyen_ly_ByteTrack/Nguyen_ly_ByteTrack.pdf) | [Draw.io](24.2_Nguyen_ly_ByteTrack/Nguyen_ly_ByteTrack.drawio) | [SVG](24.2_Nguyen_ly_ByteTrack/Nguyen_ly_ByteTrack.svg) | [Word](24.2_Nguyen_ly_ByteTrack/Thuyet_minh_Nguyen_ly_ByteTrack.docx) | [Dẫn chứng](24.2_Nguyen_ly_ByteTrack/Doi_chieu_va_cau_hoi.md) |
