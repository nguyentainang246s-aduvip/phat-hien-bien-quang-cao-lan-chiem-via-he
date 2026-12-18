# Mục 21.3.1 — Sửa khởi động ROI Studio và lớp phủ video AI

18/12/2026 · Windows 11 · Python 3.12.10 trong `.venv-demo` · Edge 159.0.4402.55

## Kết quả trước và sau

[SỐ LIỆU THỰC NGHIỆM: [lượt 21.3](../muc_21_3/result.json), [lượt 21.3.1](result.json)] Hai lượt dùng cùng bộ kiểm tra tích hợp trên bản sao tạm. Ảnh chụp cùng video ở hai khung gần nhau.

| Kiểm tra | Trước | Sau |
|---|---|---|
| Cổng lắng nghe tại lúc yêu cầu mở `?tab=roi` | `false` | `true` |
| Nhãn biển số 1 | `ID:1 \| ID #1 CANH BAO 100%` | `ID:1 \| CANH BAO 100%` |
| FPS trên Web | Dòng FPS trên ảnh bị thanh tên video che một phần | Chỉ còn thông số nguồn, xử lý và tần suất AI trên thanh Web |
| Monitor | 240 khung, 20 lượt AI, 4 hồ sơ, 12 ảnh khớp SHA-256 | 240 khung, 20 lượt AI, 4 hồ sơ, 12 ảnh khớp SHA-256 |

| [Trước, khung 215](../muc_21_3/video_ai.png) | [Sau, khung 218](video_ai.png) |
|---|---|
| ![Trước khi sửa](../muc_21_3/video_ai.png) | ![Sau khi sửa](video_ai.png) |

- [ĐÃ XÁC MINH TRONG CODE: main.py:521-522, src/dashboard/web_app.py:5032-5072] Máy chủ tạo socket trước, lấy cổng thực tế rồi mở tab ROI trên luồng riêng. Nếu khởi tạo máy chủ thất bại, trình duyệt không được gọi. Khi trình duyệt báo không mở được, terminal hiển thị đường dẫn. Dashboard thông thường vẫn không tự mở tab.
- [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4256-4273, src/utils/visualizer.py:32, src/dashboard/web_app.py:3217-3220, main.py:429] Web chuyển trạng thái và mã theo dõi riêng cho hàm vẽ. Chỉ hàm vẽ ghép ID. Web dùng số liệu của phiên phát, còn Monitor vẫn vẽ FPS trên ảnh.
- [ĐÃ XÁC MINH TRONG CODE: tests/test_configuration.py:169-237, tests/test_stream_lifecycle.py:53-73] Thêm ba ca cho cổng do hệ điều hành chọn, lỗi cổng bận giả lập và nội dung vẽ ở bốn trạng thái. Bổ sung kiểm tra Dashboard thường không gọi mở tab.

## Bốn chế độ sau bản vá

[SỐ LIỆU THỰC NGHIỆM: [result.json](result.json), [benchmark.md](benchmark.md)]

- **Monitor** chạy hết clip, đo 22,553 FPS và 1,879 lượt AI/giây. Không có sự kiện chưa lưu. Bốn ảnh gốc và bốn ảnh cắt giữ cùng mã băm giữa hai lần chạy. So sánh ảnh chú thích với mã trong SQLite của từng lượt vì ảnh có thời gian ghi. [ĐÃ XÁC MINH TRONG CODE: src/evidence/saver.py:115, src/evidence/saver.py:180]
- **[Dashboard](dashboard.png)** đăng nhập ba vai trò, đối chiếu 12 ảnh qua HTTP và ghi đủ bốn lần đổi trạng thái. Khách dừng video AI sau 226 khung, thấy 4 cảnh báo, không tạo hồ sơ mới. MP4 gốc tạm dừng và phát tiếp thành công.
- **[ROI Studio](roi.png)** lưu thành công vùng 5 đỉnh. Tải lại và đọc từ đĩa đều đúng. Chặn cán bộ lưu vùng (403), phiên bản cũ (409) và đa giác tự cắt (400).
- **Benchmark** đo 100 khung với 100 lượt AI, đạt 28,3 FPS và 35,35 ms/khung. Phép đo dùng clip khác Monitor, không khóa nhịp phát và không tính ghi hồ sơ.

## Kiểm thử và phạm vi

[SỐ LIỆU THỰC NGHIỆM: [nhật ký pytest](pytest.txt), [đối chiếu ZIP](doi_chieu_m18.json)] **532 bài đạt** trong 75,90 giây với bộ hồi quy của [mục 21.2](../muc_21_2/bao_cao.md) gồm `tests/` và các bài mục 14–17. Thêm 15 bài lưu trữ 13.9–13.10 đạt trong `.venv` cũ vì phần thí nghiệm 13.10 nhập gói `onnx` mà môi trường demo không cài.

Bộ lưu trữ mục 18 đạt 9/10 khi chạy trên mã hiện tại. Bài `test_thirteen_distinct_sources_and_restoration` đối chiếu cả mã nguồn với mục 17, dừng ở `src/tracking/verifier.py` đã thay đổi từ trước. Có 11 tệp khác mốc này. Giữ nguyên phép kiểm và mã băm tham chiếu. ZIP M18 gốc khớp SHA-256, kiểm tra CRC và SHA-256 của 106 tệp thành công, gồm 13 video. Chạy lại chính bài trên bản giải nén tạm cùng các tệp đối chiếu lịch sử đã đạt. [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_18/snapshot.py:28-54, docs/reports/muc_18/snapshot.py:100-111]

Chạy lại theo [hướng dẫn tích hợp 21.3](../muc_21_3/bao_cao.md) với thư mục đầu ra mới. Đối chiếu `roi.auto_open.listening` bằng `true`, `dashboard.mp4.error` bằng `null` và `dashboard.mp4.pause_resume` bằng `true`.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Bộ thử thay lời gọi mở trình duyệt mặc định bằng phép kết nối TCP tại thời điểm gọi. Sau đó dùng Playwright từ môi trường công cụ Codex để kiểm tra Edge chạy ẩn. Chưa kiểm tra trình duyệt mặc định của Windows bằng mắt, cửa sổ Monitor, RTSP hay Raspberry Pi 4. Hai video mô phỏng chỉ phục vụ kiểm tra chức năng.
