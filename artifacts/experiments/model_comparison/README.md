# Thư mục Thí nghiệm So sánh Mô hình & Chọn Thiết bị Biên (Độc lập với `models/` & `reports/`)

> Các phép thử bám vết dùng clip mô phỏng bằng AI, gồm cả `videotesst2.mp4`. Tệp ảnh dùng đánh giá mô hình thuộc tập riêng. Xem [nguồn video](../../../docs/overview/nguon_video.md).

- Toàn bộ quá trình train lại `yolov8n`, train các thế hệ mới (`yolo11n`, `yolo12n`, `yolo26n`), và chạy ablation cải tiến (`NWDBboxLoss` / `yolo26n_p2p4_simam.yaml`) được lưu tách biệt tại đây.
- **Không ghi đè** `models/best.pt`, `models/best.onnx`, `datasets/v13_clean/` hay các báo cáo tiến độ tuần cũ trong `reports/`.
- Dùng **`split='val'`** ở `imgsz=640` và `imgsz=960` để sàng lọc và chọn ứng viên.
- Chỉ chạy `final_test_eval.py` (**`split='test'`**) đúng 1 lần sau khi chốt mô hình và phần cứng biên mục tiêu.

