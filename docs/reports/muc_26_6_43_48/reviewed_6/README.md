# YOLO11n v15 · Kết quả sau duyệt H01–H06

**Dùng bảng này khi báo cáo 6 video mô phỏng đợt A.** Nhãn do AI khởi tạo trước suy luận và người dùng duyệt sau khi đã có kết quả sơ bộ. Đây là phép đo trên bộ mô phỏng có người duyệt, chưa phải thử nghiệm mù hay số liệu camera ngoài đường.

[Điểm theo cảnh](scores.csv) · [Từng biển](object_check.csv) · [Thay đổi nhãn](changes.csv) · [Đối chiếu suy luận lại](rerun.csv) · [Nhãn đã ẩn tên](labels.json) · [Mã băm](SHA256SUMS)

## Kiểm tra đầu vào

[SỐ LIỆU THỰC NGHIỆM: source.json, changes.csv, ../lock46.json] Tệp gốc GT_V15_6_reviewed.json có SHA-256 `5dc11204a851dd7f2b2e5dc906efba2daea68f62b9192ce81672a95e6071f212`. Bản sao nguyên byte được lưu cục bộ ở `artifacts/runs/holdout_26_6_43_48/reviewed_6/GT_V15_6_reviewed.json`. Trong labels.json chỉ thay tên người duyệt bằng R01 và định dạng lại JSON. Tệp gốc là đầu vào chấm điểm.

Đủ 6 mã cảnh đã duyệt, nguồn bản nháp và mã băm video, ROI đều khớp. H01 là cảnh trống theo metadata.empty của bản xuất. Cờ reviewed_empty bên trong video_sources là siêu dữ liệu kế thừa từ bản nháp. H01 không đóng góp TN. 50 ID khác nhau có hộp trong ảnh, cửa sổ 0–10 giây, 45 VIOLATION và 5 NORMAL. Sáu hộp dịch 1–2 px theo từng trục. Không đổi nhãn hay track ghép của 50 đối tượng giữ lại.

Hai nhãn đã bỏ là H02_15 (xám sau biển vàng) và H03_09 (xanh xa bị cây che). Cả hai là FN trước duyệt. Tệp xuất không ghi lý do loại. Không suy diễn chúng là biển ngoài phạm vi. Nên lưu lý do trong biên bản nếu có. Điểm F1 thay đổi từ 88,10% lên 90,24% do mẫu số thay đổi. Giữ [bảng trước duyệt](../preliminary/scores.csv) để đối chiếu.

## Kết quả theo cảnh

[SỐ LIỆU THỰC NGHIỆM: scores.csv, details.csv, alarms.json] Dùng YOLO11n ONNX CPU 640/960, xác minh ROI bật, cắt ROI tắt, lấy 2 mẫu/giây nguồn, 3 giây xác nhận. Đếm mỗi track đã xác nhận một lần. Thời lượng 60 giây, không cộng hai lần suy luận thành 120 giây.

| Cảnh | TP | FP | FN | TN | Recall |
|---|---:|---:|---:|---:|---:|
| H01 · Trống | 0 | 0 | 0 | 0 | Không xác định |
| H02 · Nhiều biển nhỏ | 9 | 0 | 5 | 0 | 64,29% |
| H03 · Hè và thềm cửa hàng | 5 | 0 | 1 | 2 | 83,33% |
| H04 · Ban đêm | 7 | 0 | 0 | 0 | 100% |
| H05 · Đường ướt | 6 | 0 | 0 | 3 | 100% |
| H06 · Ngã tư | 10 | 0 | 2 | 0 | 83,33% |
| **Tổng** | **37** | **0** | **8** | **5** | **82,22%** |

| Quy tắc | TP / FP / FN / TN | Precision | Recall | F1 |
|---|---|---:|---:|---:|
| v3 đã chọn trước | 37 / 0 / 8 / 5 | 100% | 82,22% | 90,24% |
| Bắt buộc IoU trung vị ≥ 0,50 | 33 / 4 / 12 / 5 | 89,19% | 73,33% | 80,49% |

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:123–161,228–290, ../score48.py:9–63] Cả hai quy tắc chấm cùng 37 cảnh báo. Bốn cặp H03_08, H04_06, H06_07, H06_09 có IoU trung vị dưới 0,50. Mỗi cặp mất liên kết ở phép chấm phụ tạo một FN và một FP ngoài nhãn. Precision 100% chỉ áp dụng với v3 trên sáu clip này.

[SỐ LIỆU THỰC NGHIỆM: object_check.csv] Sáu FN không ghép được track, H02_08 ghép SUSPECTED và H03_05 ghép NORMAL. Phân nhóm thăm dò theo chiều cao hộp trên ảnh gốc cho 8/13 biển đúng dưới 48 px, 14/17 từ 48 đến dưới 80 px, 15/15 từ 80 px trở lên. Đây là phân tích sau đo. Chưa đủ bằng chứng về nguyên nhân từng lỗi hay hiệu quả tăng dữ liệu huấn luyện.

## Tái lập

[SỐ LIỆU THỰC NGHIỆM: rerun.csv, ../proof/new_runs.csv] Chấm từ dự đoán khóa, sau đó chạy độc lập lại YOLO trên 1.440 khung, 120 lượt chính và 8 lượt xác minh. Cả 6 cảnh khớp cấu hình, lịch suy luận, lịch sử track, hộp và khung cảnh báo, điểm theo cả hai quy tắc. Dữ liệu chạy lại ở `artifacts/runs/holdout_26_6_43_48/reviewed_6/rerun`. Không sửa cấu hình, mô hình, ROI hay bản nháp.

Từ gốc dự án trên máy kiểm toán, dùng thư mục đích mới để chấm lại. Xem [điều kiện tái lập](../README.md) và giữ bộ nhớ đệm mục 41.

```bash
python -B docs/reports/muc_26_6_43_48/score48.py artifacts/runs/holdout_26_6_43_48/reviewed_6/GT_V15_6_reviewed.json artifacts/runs/diem_6_kiem_chung
```

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] H01 chỉ có 10 giây và cả bộ có 5 nhãn âm. Nếu mở rộng, ưu tiên cảnh trống có xe tải, vật thể dễ nhầm và biển đứng hoàn toàn trên bậc riêng. Giữ cấu hình khóa, duyệt đợt mới trước khi xem dự đoán và báo riêng.
