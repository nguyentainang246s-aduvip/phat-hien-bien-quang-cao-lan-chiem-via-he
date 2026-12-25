# 26.6.10 • Tổng hợp và rà soát thực nghiệm

[Bản Word chỉnh sửa được](Tong_hop_thuc_nghiem.docx) · [PDF](Tong_hop_thuc_nghiem.pdf) · [Số liệu tổng hợp](summary.json) · [Danh mục nguồn](sources.json)

**Giai đoạn phát triển, chưa chọn mô hình triển khai.** Bản này bao gồm đối chứng nhóm A của mục 26.6.9. Giữ nguyên các báo cáo theo từng thời điểm. Các ghi chú “thiếu nhóm A” trong báo cáo cũ phản ánh tình trạng lúc lập báo cáo đó. Các bảng 1–12 đánh số riêng cho phụ lục. Chưa ghép hoặc thay đổi bộ bảng thầy đề xuất.

## Cách đối chứng trước hội đồng

| Bảng | Dữ liệu để xem | Nội dung cần phân biệt |
|---|---|---|
| 1–2 | [Sáu lượt](../muc_26_6_9/runs.csv), [A](../muc_26_6_9/valid_A.csv), [CPU 320](../muc_26_6_9/timing_320.json), [khoảng 95%](../muc_26_6_9/bootstrap_320_onnx.json) | Năm kiến trúc, sáu lượt. A_26n chỉ đối chứng ở 320. Tệp gốc lấy SSDLite trừ YOLO26n. Trang 1 đổi chiều hiệu và đảo thứ tự hai cận. |
| 3–5 | [Ảnh ONNX và sai lệch](images.csv), [PT và ONNX](../muc_26_6_9/valid_B.csv), [bootstrap B](../muc_26_6_4/ci95_B.csv) | Mỗi kết quả ONNX dựa trên 137 ảnh valid. Chỉ có khoảng bootstrap B ở 640. Cả 10 cặp PT/ONNX đạt kiểm tra chuyển đổi. |
| 6–7 | [Tám cấu hình](alerts.csv), [từng clip](../muc_26_6_5/per_clip.csv), [từng đối tượng](../muc_26_6_5/objects.csv) | Cộng TP, FP, FN trước khi tính F1 = 2TP / (2TP + FP + FN). Toàn khung vẫn xét đa giác. Cắt ROI là phép đo phụ. Một track xác nhận dư có thể bị chặn khi ghi hồ sơ nhưng vẫn tính FP. |
| 8 | [Bỏ lần lượt từng clip](omit_one_clip.csv) | Theo thứ tự video_test, videotesst2, video_test3, videotest4, videotest5, videotest6. Mỗi dòng cộng số đếm trên 5 clip còn lại. Cờ joint_or_solo_top dùng cả trường hợp hòa F1. |
| 9–10 | [43 nhãn dương](signs.csv), [được và mất khi cắt ROI](roi_changes.csv), [ảnh đối chiếu](../muc_26_6_5/review.html), [7 cảnh](../muc_26_6_5/regression.csv), [xe tải](../muc_26_6_5/truck.csv) | Dùng mã nhãn để so sánh qua các mô hình. 55 lượt bỏ sót trên 8 cấu hình liên quan đến 11 biển riêng biệt. Giữ bảy cảnh hồi quy tách biệt với sáu clip GT. |
| 11–12 | [Detector](../muc_26_6_6/detector.csv), [video](../muc_26_6_6/pipeline.csv), [khởi động](../muc_26_6_7/comparison.csv), [chạy lại](../muc_26_6_7/replay.json) | Bảng 12 tách 57 bước sau khởi động của bản cũ khỏi cặp đo khởi động trước và sau vá. Khác số luồng và phạm vi với bảng 2. Không quy đổi thành FPS Pi 4. |

## Các điểm cần nêu rõ

- Số liệu ảnh dùng dự đoán ONNX đã lưu khi xuất. Khi chạy lại trên CPU ở mục trước, YOLO12n 960 có chênh lệch mAP50–95 khoảng 0,000000123 trên thang 0–1. Giá trị hiển thị hai chữ số phần trăm và số TP/FP/FN giữ nguyên. Tệp images.csv ghi cả chênh lệch mAP50. Kiểm tra đầu ra PT dùng dự đoán đã lưu.
- Theo [giao thức 26.3](../muc_26_3/README.md), chọn theo F1 toàn khung sau khi ứng viên đạt các điều kiện bắt buộc. Bảng 8–9 là phân tích bổ sung sau khi có kết quả. Không dùng hai bảng này để thay đổi tiêu chí. Tất cả chỉ số video đều trên dữ liệu mô phỏng.
- V6_OBJ_5 tạo ra toàn bộ chênh lệch giữa YOLO12n và YOLO26n ở chế độ chính. Khi cắt ROI, YOLO26n tìm lại V3_OBJ_17, V4_OBJ_5, V6_OBJ_14 và V6_OBJ_5 nhưng mất V5_OBJ_4. FP ở video 5 được giữ theo nhãn v1.1. Hai biển V1_OBJ_6 và V4_OBJ_4 đều bị bỏ sót trong tám cấu hình.
- [Kết quả bộ chọn](../muc_26_6_9/selection.json) còn trống. Chưa đo Pi 4. SSDLite chưa qua kiểm tra video. Các phép đo ngắn trên laptop chưa chứng minh độ bền 24/7. Chưa mở tập test 153 ảnh ở bước này. Trọng số demo khác cả sáu ONNX mới.
- Mã băm và phiên bản thư viện đối chiếu được với sáu ZIP. Thông tin GPU do nhật ký ghi lại. Các kiểm tra này không xác thực độc lập loại máy đã huấn luyện.

## Kiểm tra lại

Chạy từ gốc dự án trên máy có môi trường hiện tại và pypdf trong Python đi kèm Codex. Có thể đặt biến môi trường PDF_PYTHON trỏ tới trình Python khác có pypdf. Lệnh đầu đối chiếu thêm sáu tệp ZIP gốc trong Downloads. Bỏ tham số --archives .. nếu chỉ kiểm tra các kết quả đã lưu trong dự án.

```powershell
$py='.venv-demo/Scripts/python.exe'
$d='docs/reports/muc_26_6_10'
& $py -B -X utf8 "$d/audit.py" --archives ..
& $py -B -X utf8 "$d/verify.py"
```

[Chương trình tổng hợp](audit.py) đối chiếu nguồn, số đếm, thay đổi theo nhãn và trạng thái chọn mô hình. [Chương trình kiểm tra](verify.py) tính lại các bảng, so với từng hàng trong Word và văn bản PDF rồi kiểm tra mã băm trong SHA256SUMS. Để giữ tính truy vết, khi bổ sung số đo mới hãy lập báo cáo riêng.