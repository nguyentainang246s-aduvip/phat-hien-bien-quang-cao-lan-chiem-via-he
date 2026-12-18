# Lộ trình sau kiểm toán 21.5

[ĐỀ XUẤT CẢI TIẾN] Chỉ bắt đầu từng mục sau khi được đồng ý. Ước lượng dưới đây giả định một người làm, dùng được hai môi trường hiện có. Từng mục nên có ca thất bại trước bản sửa, kiểm tra lại sau sửa, chạy hồi quy liên quan, ghi kết quả và dừng để duyệt. [Bảng nguyên nhân](AUDIT_FINDINGS.md) · [Mốc so sánh](TEST_BASELINE.md).

| Thứ tự dự kiến | Phạm vi | Điều kiện hoàn tất | Công sức ước tính |
|---|---|---|---|
| 21.6.1 · A01 | Nhất quán giữa thông báo lưu ROI và nhật ký | Phân biệt chưa ghi, đã ghi chờ nhật ký và hoàn tất. Thử lại an toàn. Không mất dấu vùng mới. | 1–2 ngày |
| 21.6.2 · A02 | Lưu vùng từ nhiều tiến trình | Từ cùng revision chỉ một lần thành công. Phiên còn lại nhận xung đột. Không để tệp tạm hoặc khóa vĩnh viễn sau lỗi. | 0,5–1 ngày |
| 21.6.3 · A03 | So trùng khi nguồn đổi độ phân giải | Cùng cảnh đổi kích thước vẫn một hồ sơ. Hai biển cạnh nhau vẫn tách được. Mở lại DB cũ không làm biến đổi ảnh hoặc hộp gốc. | 1–2 ngày |
| 21.6.4 · A04 | Tách hộp quan sát khỏi hộp duy trì | Chấm lại ba clip, đối chiếu 1.417 lượt thật và 112 lượt tạm trên cùng đầu ra. Ghi thay đổi nếu có ở từng đối tượng, giữ kết quả lịch sử. | 0,5–1 ngày |
| 21.6.5 · A05 | Kiểm tra khả năng cắt trước demo | ROI phủ toàn ảnh hoặc đệm kín ảnh được báo trước. Vùng hợp lệ chạy được. Vẫn mở được ROI Studio khi Monitor bị chặn. | 2–4 giờ |
| 21.6.6 · A06 | Chặn benchmark rỗng | Thiếu đối số dùng mặc định. 0, số âm và phiên không mẫu trả lỗi rõ ràng, không phát hành báo cáo trống. | 1–2 giờ |
| 21.6.7 · A07 | Ghi rõ quy trình kiểm release theo phiên bản | Một lệnh kiểm ZIP cố định, một lệnh kiểm bản đang phát triển, chỉ tái dựng M18 trên nguồn tương ứng. | 1–2 giờ |

## 21.6.7 đã hoàn tất trên máy

[SỐ LIỆU THỰC NGHIỆM: [đối chiếu M18](evidence/21_6_7_release.json)] A07 đã tách lệnh kiểm bản phát triển và ZIP M18. Đã thử tái dựng riêng trên nguồn `9c931ce` và đối chiếu danh mục. Xem [biên bản và lệnh tái hiện](TEST_BASELINE.md). Đã hoàn thành bảy mục A01–A07 trên máy.

## 21.6.6 đã hoàn tất trên máy

[SỐ LIỆU THỰC NGHIỆM: [kiểm tra benchmark](evidence/21_6_6_benchmark.json), TEST_BASELINE.md] A06 đã chặn phiên không mẫu và bảo vệ báo cáo cũ khi hai lần chạy từ menu trùng mốc giờ.

## 21.6.5 đã hoàn tất trên máy

[SỐ LIỆU THỰC NGHIỆM: [kiểm tra cảnh 01](evidence/21_6_5_crop.json), TEST_BASELINE.md] A05 đạt 581 ca chính. Đã thử chặn trước khi chạy Monitor, sửa và lưu lại vùng trong ROI Studio, rồi chạy thành công với vùng mới.

## 21.6.4 đã hoàn tất trên máy

[SỐ LIỆU THỰC NGHIỆM: [đối chiếu từng dòng](evidence/21_6_4_observations.json), TEST_BASELINE.md] A04 đạt 575 ca chính. Đã đối chiếu cả 18 dòng trên cùng đầu ra của ba clip. Giữ nguyên báo cáo cũ.

## 21.6.3 đã hoàn tất trên máy

[SỐ LIỆU THỰC NGHIỆM: evidence/21_6_3_resolution.json, TEST_BASELINE.md] A03 đã kiểm tra trên Windows. Có 571 ca chính đạt. Không thay đổi dữ liệu lịch sử.

## 21.6.2 đã hoàn tất trên máy

[SỐ LIỆU THỰC NGHIỆM: evidence/21_6_2_concurrent.json, TEST_BASELINE.md] A02 đã kiểm tra trên Windows.

## 21.6.1 đã hoàn tất trên máy

[SỐ LIỆU THỰC NGHIỆM: TEST_BASELINE.md] Đã kiểm tra A01 trên bản sửa. Xem [bàn giao](HANDOVER.md) để biết cách phục hồi và kết quả. Các điều kiện nghiệm thu ban đầu được giữ bên dưới.

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:3785-3812,4941-4978, src/database/db.py:597-633] Sau khi thao tác tệp thành công, lỗi nhật ký làm API trả về thất bại chung. Đây là trường hợp có thể xảy ra ngay cả khi chỉ có một người sử dụng. Việc chỉnh một vùng có thể ảnh hưởng nhiều phiên Monitor sau đó.

[ĐỀ XUẤT CẢI TIẾN] Phạm vi hẹp cho lượt tiếp theo

1. Thêm kiểm thử dùng thư mục tạm, giữ hành vi thành công 200, vùng sai 400, xung đột 409, sai vai trò 403. Tạo ca riêng cho lỗi ghi nhật ký sau khi lưu.
2. Chọn cách ghi ý định bền vững theo mã thao tác, nguồn, phiên bản trước và sau. Không thể dựa vào rollback SQLite để đảo ngược thay đổi JSON. Nếu chưa lưu được ý định, giữ tệp cũ.
3. Cho phép đối soát sau khi dừng đột ngột hoặc SQLite bận. Một thao tác chỉ sinh một bản ghi hoàn tất. Nếu phát hiện tệp đã chuyển sang phiên bản khác, tránh ghi đè thay đổi mới.
4. Để giao diện hiển thị vùng thực đang dùng và cảnh báo phù hợp nếu nhật ký còn chờ. Không tự động gửi lại một nội dung cũ. Giữ nguyên quyền admin.
5. Kiểm thử lỗi trước và sau thay tệp, tải lại, chạy lại sau khi DB hoạt động, xung đột và trường hợp gửi lặp. Chạy lại kiểm thử ROI, Dashboard, DB, 544 ca nền cùng các ca mới và bài bốn chế độ trên bản sao.

[GIỚI HẠN PHẠM VI ĐỒ ÁN] Chưa thay đổi cơ chế khóa nhiều tiến trình trong 21.6.1. Giữ A02–A07 ở các lượt riêng. Không yêu cầu thu thập CCTV, mua Pi 4, huấn luyện lại, nâng framework hoặc bổ sung mô hình mới để xử lý các lỗi đã tái hiện.
