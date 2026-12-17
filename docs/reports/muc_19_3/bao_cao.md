# Mục 19.3 — Tài liệu học và phản biện ngày 17/12/2026

Đã cập nhật **6 tệp còn lại** trong [danh sách ưu tiên 19.1](../muc_19_1/bao_cao.md). Cộng với [4 tệp của mục 19.2](../muc_19_2/bao_cao.md), cả 10 tệp đã được xử lý. Bảng kiểm kê 19.1 giữ nguyên số liệu tại thời điểm kiểm toán.

## Chọn tài liệu theo việc cần làm

| Tài liệu | Cách dùng bản vừa sửa |
|---|---|
| [Bổ trợ ngày 01 V3](../../../tailieuhoc30ngay/T%C3%A0i%20li%E1%BB%87u%20B%E1%BB%95%20tr%E1%BB%A3%20Ng%C3%A0y%2001%20V3%20-%20Gi%E1%BA%A3i%20m%C3%A3%20t%E1%BB%ABng%20d%C3%B2ng%20code%20cho%20ng%C6%B0%E1%BB%9Di%20t%E1%BB%AB%20con%20s%E1%BB%91%200.pdf) | Dùng bảng đổi số dòng ở trang 1 khi đọc bản cũ e3126784. Trang 2–4 theo dấu biển A. Trang 5 giải thích ghi mới, trùng và lỗi ghi. |
| [Giáo trình ngày 01 V5](../../../tailieuhocgemini/DATN20224083_Ngay_01_V5_Local_9c931ce1.pdf) | Đọc dòng chọn khung ở trang 9, sơ đồ và bảng ở trang 10, luyện nói 45–60 giây ở trang 13. |
| [Gia sư 34 ngày](../../prompts/PROMPT_GIA_SU_34_NGAY_DATN20224083_THEO_FORM.md) | Soạn từng bài theo mẫu, kiểm tra dữ liệu và so sánh các phương án cùng điều kiện. |
| [Ôn bảo vệ từng ngày](../../prompts/PROMPT_GIA_SU_ON_THI_BAO_VE_TUNG_NGAY_15_01.md) | Tiếp tục bài đang học, luyện phản biện và dùng phiên demo riêng. |
| [Phản biện gói ZIP](../../prompts/PROMPT_REVIEW_AI_CHO_FILE_ZIP.md) | Chọn ZIP cần đọc. Kiểm kê tệp trước khi nhận xét. Gói mục 18 có nhật ký pytest, thiếu thư mục mã kiểm thử `tests/`. |
| [Nhận xét báo cáo tuần 9–11](../../prompts/PROMPT_NHAN_XET_BAO_CAO_TUAN_9_11.md) | Cung cấp đúng DOCX tuần 9–11 và log tương ứng khi sử dụng. Không có bản Word được chỉ định trong kho lúc kiểm tra. |

## Ba ý dễ trả lời sai khi bảo vệ

1. [ĐÃ XÁC MINH TRONG CODE: main.py:352–365] Trong vòng lặp chính, `track_frame` chỉ nhận khung được chọn để suy luận. Với 24 khung nguồn liên tiếp tính từ đầu phiên, skip 2 chọn 8 khung, skip 11 chọn 2 khung. Tốc độ xử lý thực tế phụ thuộc vào máy.
2. [ĐÃ XÁC MINH TRONG CODE: main.py:380–389, src/evidence/recorder.py:16–52, src/tracking/verifier.py:194–208,385–398] Trạng thái `CONFIRMED` và cờ `is_new_alert` cùng đúng mới dẫn đến yêu cầu ghi. `True` bao gồm cả trường hợp đã có hồ sơ. `False` cho phép thử lại sau thời gian chờ khi còn đủ điều kiện. Hồ sơ mới chờ cán bộ thẩm định.
3. [SỐ LIỆU THỰC NGHIỆM: [so_lieu.csv](../muc_18/so_lieu.csv), [signs.csv](../muc_18/signs.csv)] F1 89,66% thuộc ba clip AI có nhãn, toàn khung, ROI B, skip 2. Ba clip thử tải không nhãn có 26 cảnh báo sau chống trùng. Bảy clip hồi quy cắt ROI, skip 11 có 16/16 vị trí dự kiến được báo, 0/8 đối chứng bị báo, 5 vị trí để riêng. Xem [nguồn video](../../overview/nguon_video.md).

## Kiểm tra sau cập nhật

[SỐ LIỆU THỰC NGHIỆM: [biên bản máy đọc](kiem_tra.json), [nhật ký pytest](pytest.txt)] Kiểm thử ứng dụng và các mục 14–18 đạt **357 ca** trong 65,83 giây trên Python 3.12.16. Xem [phạm vi lệnh](../muc_18/tai_lap.md) và danh sách tệp kiểm thử trong biên bản.

- V3 giữ 5 trang và 10 bài. Đã đối chiếu 15 đoạn trích gồm 46 dòng mã có nội dung với commit `9c931ce1` và văn bản trích từ PDF sau khi xuất. Không tính bảng cú pháp minh họa.
- V5 giữ 17 trang. So ảnh dựng ở 96 dpi cho thấy 14 trang trùng từng điểm ảnh và chỉ sáu vùng trên ba trang 9, 10, 13 thay đổi. Đã xem bản dựng của cả tám trang có sửa trong hai tài liệu.
- Đã kiểm tra nội dung, cấu trúc và đường dẫn của bốn prompt. Đã so 106 tệp theo [danh mục mục 18](../muc_18/manifest.json) ở cả ZIP và workspace. Bốn tệp mục 19.2 giữ nguyên mã băm đã ghi.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Đây là đợt sửa tài liệu. Chưa chạy thử bốn prompt trên mô hình AI khác hoặc nhận xét một bản Word tuần 9–11. Không huấn luyện lại, không chạy lại toàn bộ phép đánh giá video, không đo Pi 4 hay CCTV thực địa trong mục này.
