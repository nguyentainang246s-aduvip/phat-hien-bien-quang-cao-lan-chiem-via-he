# Mục 21.4 — Bộ khởi chạy demo trên Windows

**Cách trình diễn** · Mở [CHAY_DEMO.cmd](../../../CHAY_DEMO.cmd), chờ menu và nhấn Enter. Khi Dashboard mở, chọn **Chỉ xem** hoặc đăng nhập để duyệt hồ sơ. Dừng video và lưu thay đổi trước khi nhấn Enter trong cửa sổ lệnh để về menu. Xem [các phím và cách cài đặt](../../../README.md#2-chạy-từ-thư-mục-gốc).

## Kết quả kiểm tra

[SỐ LIỆU THỰC NGHIỆM: biên bản kiểm tra 21.4 trên Windows, Python 3.12.10, .venv-demo]

| Thao tác | Kết quả |
|---|---|
| Gọi tệp CMD từ thư mục `tests` rồi chọn 0 | Chọn đúng Python của dự án, kiểm tra 12 gói và thoát mã 0 |
| Chạy `--check` | Đọc được YAML, tài nguyên Web, tệp ONNX và hai cặp video/ROI |
| Chọn Enter trên dữ liệu thử trống | Monitor xử lý đủ 240 khung của cảnh 01, Dashboard trả về 4 hồ sơ chờ duyệt. Đã tải và đối chiếu SHA-256 của 12 ảnh qua HTTP |
| Chọn 3 | Khung đầu có kích thước 1280 × 720. Nhận Esc giả lập, gọi giải phóng cửa sổ |
| Chọn 4 | Mở đúng đường dẫn `/?tab=roi`, API trả về vùng gốc 4 đỉnh của cảnh 01 |
| Chọn 5 | Có báo cáo Markdown cho 100 khung của `video test.mp4` |
| Trở về menu | Kiểm tra trên cả hai chế độ Web, cổng loopback đã đóng sau khi nhấn Enter |

[ĐÃ XÁC MINH TRONG CODE: scripts/launch_demo.py:59-109, src/dashboard/web_app.py:5064-5086] Monitor và Web dùng chung hồ sơ demo trong `artifacts/demo/`. Chạy lại có thể gặp hồ sơ đã lưu. ROI Studio vẫn dùng vùng cục bộ của dự án. Mỗi lần mở Web dùng cổng do hệ điều hành cấp.

## Chạy lại

```powershell
.\.venv-demo\Scripts\python.exe -B -X utf8 scripts/launch_demo.py --check
.\.venv-demo\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --tb=short tests/ docs/reports/muc_14/test_stage14.py docs/reports/muc_15/test_soak.py docs/reports/muc_16/test_edge_eval.py docs/reports/muc_17/test_stage17.py
```

[SỐ LIỆU THỰC NGHIỆM: pytest mục 21.4] `544 passed in 71.65s (0:01:11)`. Bộ hồi quy chính tăng từ 532 lên 544 ca. [Các ca mới](../../../tests/test_launch_demo.py) kiểm tra cả môi trường sai, thiếu ONNX, lỗi Monitor, đường dẫn có khoảng trắng và ký tự &.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Thử tích hợp trên thư mục dữ liệu tạm, thay thao tác mở trình duyệt bằng yêu cầu HTTP nội bộ và giả lập phím bấm cùng cửa sổ OpenCV. Chưa kiểm tra bằng mắt thao tác nhấp đúp trên Desktop, trình duyệt mặc định hay cửa sổ video. Không suy ra hiệu năng Pi 4 từ lượt chạy Windows.
