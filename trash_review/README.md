# `trash_review/` — Tệp Trùng Lặp, Bản Cũ & Đầu Ra Tạm Đề Xuất Loại Bỏ

Thư mục này lưu giữ nguyên cấu trúc đường dẫn tương đối của các tệp/thư mục được phân loại là **không còn sử dụng trực tiếp** trong dự án hiện tại. **Không có tệp nào bị xóa vĩnh viễn**; bạn có thể kiểm tra lại trước khi quyết định xóa hẳn.

## Danh sách chi tiết và lý do phân loại

| Đường dẫn tương đối | Phân loại | Lý do chuyển vào `trash_review/` |
| :--- | :--- | :--- |
| `FULL_PROJECT_REVIEW.txt` | Tệp sinh tự động | Bản gộp mã nguồn/báo cáo phục vụ AI review ở cấu trúc cũ, đã lỗi thời. |
| `MA_NGUON_TONG_HOP_GUI_REVIEW.txt` | Tệp sinh tự động | Bản gộp mã nguồn gửi review ở cấu trúc cũ, đã lỗi thời. |
| `MA_NGUON_NHOM_1_BAT_BUOC.txt` | Tệp sinh tự động | Bản trích xuất mã nguồn nhóm 1 ở cấu trúc cũ, đã lỗi thời. |
| `MA_NGUON_NHOM_2_QUAN_TRONG.txt` | Tệp sinh tự động | Bản trích xuất mã nguồn nhóm 2 ở cấu trúc cũ, đã lỗi thời. |
| `MA_NGUON_NHOM_3_BO_SUNG.txt` | Tệp sinh tự động | Bản trích xuất mã nguồn nhóm 3 ở cấu trúc cũ, đã lỗi thời. |
| `PROJECT_ESSENTIALS_FOR_AI.txt` | Tệp sinh tự động | Bản tóm tắt thiết yếu sinh tự động ở cấu trúc cũ, đã lỗi thời. |
| `DATN_AI_Review_Package.zip` | Tệp đóng gói cũ | Gói ZIP đóng gói tài liệu/mã nguồn cũ để gửi review. |
| `bao_cao_so_sanh.docx` | Bản cũ (Superseded) | Phiên bản 1 của báo cáo so sánh mô hình, đã được thay thế bằng `docs/reports/bao_cao_so_sanh_v2.docx`. |
| `yolov8n.pt` | Trọng số cũ | Trọng số pretrained YOLOv8n để ở thư mục gốc; hệ thống hiện dùng YOLO26n (`models/best.pt`, `models/best.onnx`). |
| `models/backup_v13_old/` | Bản sao lưu cũ | Bản sao lưu trọng số cũ trước đợt `v13`. |
| `models/backup_v13_yolov8n/` | Bản sao lưu cũ | Bản sao lưu trọng số YOLOv8n cũ trước khi chuyển toàn bộ dự án sang YOLO26n (`models/best.pt`, `models/best.onnx`). |
| `scratch/` | Thư mục tạm | Chứa 23 script debug/ảnh crop thử nghiệm sinh ra trong quá trình phát triển. |
| `runs/detect/val-2/` .. `val-38/` | Đầu ra trùng lặp | 37 thư mục validation lặp sinh tự động bởi Ultralytics (`train_v13`, `test_v13`, `train`, `val` đã được giữ tại `artifacts/runs/detect/`). |
| `reports/_final_render/` | Thư mục rỗng | Thư mục rỗng còn sót lại từ quá trình xuất tài liệu. |
| `__pycache__/`, `evidence/__pycache__/` | Cache bytecode | Bytecode Python cũ từ vị trí thư mục trước khi chuyển vào `src/`. |
