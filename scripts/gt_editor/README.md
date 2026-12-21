# Duyệt nhãn biển cho sáu video mô phỏng

Nhấp đúp `GAN_NHAN.cmd` ở thư mục gốc. Mở http://127.0.0.1:8765/ trên máy này bằng Edge hoặc Chrome. Chỉ chỉnh sửa trong một tab. Nếu công cụ được mở từ cửa sổ lệnh, giữ cửa sổ đó trong lúc làm việc.

## Một lượt duyệt

1. Chọn video. Bấm vào số trên khung hoặc tên trong danh sách. Nhấn **Space** để phát/dừng và **← →** để tua từng khung. Cuộn chuột trên ảnh hoặc bấm hình thu nhỏ của biển để phóng to. Kéo nền để di chuyển vùng xem.
2. Kiểm tra có đúng một biển trong mỗi khung. Kéo khung để di chuyển, kéo góc để chỉnh cho vừa cả mặt và chân biển. **N** rồi kéo để thêm một biển. **Bỏ** loại một đề xuất nhầm hoặc trùng. Khôi phục bằng **Ctrl+Z** hoặc lọc **Đã bỏ** và bấm tên biển.
3. Mặc định mỗi biển có một hộp tham chiếu cố định và một khoảng 0–10 giây. Kiểm tra lại thời điểm xuất hiện và biến mất. Đặt **I** tại khung đầu, **O** tại khung cuối. Mốc cuối được lưu ngay sau khung cuối đã chọn. Không tách một biển thành hai chỉ vì bị che thoáng qua.
4. Theo kịch bản thử nghiệm, chọn **1 Cần báo** cho biển đặt cố định trên dải hè cần giám sát, **2 Không báo** cho biển ngoài vùng, biển treo hoặc được mang đi. **3 Chưa rõ** để xem lại sau. Dùng đường ROI làm tham khảo và kiểm tra chân biển bằng mắt.
5. Bấm **Enter** để duyệt và tới biển kế tiếp. Sửa một biển đã duyệt sẽ đưa biển đó trở lại chờ duyệt. Nhấn **B** để ẩn hiện khung và rà thêm các biển có thể bị bỏ sót. **R** bật tắt ROI. Bấm **?** để xem lại hướng dẫn.

## Lưu và xuất

- Chờ dòng **Đã tự lưu** trước khi đóng. Bản làm việc ở `artifacts/runs/ground_truth/draft.json`, lần lưu liền trước ở `previous.json`. Đây là thư mục dữ liệu cục bộ. Tải thêm bản nháp từ **Xuất JSON** nếu cần sao lưu.
- Để xuất nhãn, duyệt hết các biển giữ lại trong từng video đã chọn. Mỗi video cần ít nhất một biển. Bản xuất bỏ qua các mục đã bỏ. Công cụ lưu một bản sao `gt_*.json` cùng thư mục với bản nháp.
- **Ba video gốc** dùng cấu trúc bộ chấm hiện tại. **Cả sáu video** bao gồm cả ba video thử tải. Công cụ không thay đổi danh mục, tệp nhãn gốc hoặc kết quả đánh giá.
- Đề xuất ban đầu có hỗ trợ từ YOLO và rà hình. Khi báo cáo, ghi rõ dữ liệu mô phỏng và quy trình duyệt có hỗ trợ mô hình. Để giảm thiên lệch, hãy ẩn khung và rà toàn cảnh ít nhất một lượt trước khi chốt mỗi video.
