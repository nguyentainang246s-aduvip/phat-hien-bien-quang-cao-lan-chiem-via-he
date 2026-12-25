# 26.6.40 — Phân tích ba biển còn bị bỏ sót

**Trạng thái bàn giao** · Đã ghi dữ liệu quan sát, chưa hoàn thành chấm điểm và kết luận. Mốc tích hợp đã kiểm thử là [26.6.39](../muc_26_6_39/README.md). Không sửa nhãn chuẩn, trọng số hoặc cấu hình vận hành trong bước thu thập này.

## Dữ liệu đã có

- [Giao thức](protocol.json) xác định 3 biển V2_OBJ_9, V3_OBJ_17, V6_OBJ_14 và đối chứng V1_OBJ_6.
- [Bản đang dùng](installed.json), [tắt kết hợp độ tin cậy trong ByteTrack](no_fusion.json) và [cố định lượt chính 960 px](fixed960.json) ghi SHA-256 của từng tệp quan sát. Mỗi cấu hình chạy trên 13 video ở 2 Hz và 8 Hz. Mọi lượt đều bật xác minh ROI 640 px.
- [capture40.py](capture40.py) lưu tệp quan sát tại `artifacts/runs/sweep_26_6_40/<mode>/<hz>/<scene>.json`. Git bỏ qua dữ liệu chạy cục bộ. Nếu chưa có tệp, tái tạo từ thư mục gốc bằng môi trường dự án.

```powershell
python docs/reports/muc_26_6_40/capture40.py installed no_fusion fixed960
```

Lệnh này ghi lại dữ liệu và các tệp SHA-256. Nên chạy trên bản sao nếu cần bảo toàn kết quả đo trước đó.

## Việc cần làm tiếp

1. Đối chiếu mã băm rồi dùng `compute_metrics_from_ground_truth` chấm riêng 6 video có nhãn. Khi nạp JSON phải chuyển khóa của `result.tracks` về số nguyên. Kiểm tra từng lần đổi TP/FP/FN/TN, đối chiếu cấu hình đang dùng với [scores.csv](../muc_26_6_39/scores.csv).
2. Chấm 7 video hồi quy riêng, kiểm tra cảnh báo trùng, cảnh báo xe tải và các biển đã tìm lại. Dùng giao thức có sẵn ở [score26.py](../muc_26_6_26/score26.py) và [measure.py](../muc_13_5/measure.py).
3. Theo dõi từng biển từ hộp YOLO sau lọc, chi phí ghép, ID ByteTrack, kiểm tra vị trí, chuyển động, thời gian quan sát đến các lần xác minh bổ sung. Không đồng nhất ngưỡng IoU chẩn đoán 0,30 với ngưỡng ghép phiếu 0,50 hay quy tắc chấm nhãn chính thức.
4. Kiểm tra thay đổi về số biển bỏ sót, báo sai và chi phí CPU. Báo cáo giới hạn của video mô phỏng và phần chưa đo trên Pi 4. Giữ nguyên mã vận hành đến khi có quyết định mới.
