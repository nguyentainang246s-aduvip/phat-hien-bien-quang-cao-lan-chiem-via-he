# 22.4.5 · Có nên huấn luyện lại YOLO26n trước bảo vệ?

**Khuyến nghị giữ bản đang chạy.** Chưa cần tạo ảnh mới hay train v14 để bảo vệ. Có bằng chứng nhóm biển hẹp khó phát hiện hơn trên bộ ảnh đã đo. Bốn biển bị bỏ sót trên video còn phụ thuộc vào liên kết hộp và xác nhận theo thời gian. Chưa có thử nghiệm v14 để dự báo mức tăng F1.

[SỐ LIỆU THỰC NGHIỆM: [kiểm kê và đối chiếu mới](summary.json), [kết quả chạy hệ thống](../scale_22_4_3/README.md)] Mục này đọc lại nhãn và đối chiếu kết quả đã lưu. Không chạy mới suy luận video, huấn luyện, đổi mô hình, ROI hoặc Ground Truth.

## 1. Có phải YOLO không thấy cả bốn biển?

[SỐ LIỆU THỰC NGHIỆM: [400 lượt chẩn đoán](../gt_v1_diagnostics/trace.csv), [điều kiện xác nhận](../gt_v1_diagnostics/README.md), [đối chứng từng biển](../scale_22_4_3/verified/objects.csv), [tổng hợp](summary.json)] Mỗi hàng có 80 lượt suy luận của cấu hình mặc định trên video AI. Cỡ hộp dưới đây quy về cạnh dài 640 để so sánh. Khi chạy, một số lượt dùng 960.

| Biển | Rộng × cao ở 640 | Có hộp gần trước ByteTrack | Trong đó điểm ≥ 0,22 | Track thấy thật | Vì sao chưa xác nhận |
|---|---:|---:|---:|---:|---|
| V1_OBJ_6 | 31 × 36 | 54 | 28 | 34 | Đạt 3,625 giây nhưng khi đủ thời gian, mật độ cao nhất chỉ 11/25. Điểm trung bình cũng thấp. |
| V3_OBJ_16 | 13,5 × 28,5 | 77 | 41 | 39 | Có 38 lượt có hộp gần mà track không thấy thật. Chỉ tích lũy 2,625 giây. Cần xét cả ghép ID. |
| V3_OBJ_17 | 30,5 × 25,5 | 57 | 8 | 25 | Điểm từng hộp yếu và mất dấu kéo dài. Chỉ tích lũy 0,875 giây. Ở 960 cố định, đủ thời gian nhưng điểm trung bình cao nhất lúc xét chỉ 0,36351. |
| V6_OBJ_13 | 11,5 × 19 | 73 | 37 | 46 | Đủ thời gian và mật độ, điểm trung bình cao nhất khi xét chỉ 0,30080. 960 cố định cứu được biển này. |

[ĐÃ XÁC MINH TRONG CODE: scripts/diagnose_gt_v1.py:89–109, scripts/audit_retraining.py:94–132, configs/settings.yaml:44–50,66–67, src/tracking/verifier.py:164–182] Cột “có hộp gần” lấy hộp có IoU lớn nhất với hộp tham chiếu, yêu cầu IoU ≥ 0,30. Có thể nhầm biển kế bên. Cột ≥ 0,22 đếm trên điểm đã lưu của chính hộp đó. Mức 0,22 dùng kích hoạt, 0,08 dùng duy trì, 0,40 là điểm trung bình lúc xét xác nhận. “Track thấy thật” đếm riêng theo ID và loại hộp tạm. Không lấy hiệu hai cột để quy số lỗi cho ByteTrack. Ví dụ V1 có 20 lượt có hộp gần mà track không thấy thật, còn V3_OBJ_17 có 32 lượt như vậy.

[SỐ LIỆU THỰC NGHIỆM: [T11](../contact_22_4_4/README.md), [đối chiếu](summary.json)] T11 là một cảnh báo không ghép được nhãn ở video 6. Có hộp gần ở 76/80 lượt và cả 76 đều đạt 0,22. Ba điểm đáy nằm trong ROI ở cả 76 lần thấy thật. Chưa xác định được vật thể có chân đế. Giữ FP khi chấm, không tự gán nó thành biển treo hoặc mẫu âm để train.

## 2. Dữ liệu hiện có thiếu gì?

[ĐÃ XÁC MINH TRONG CODE: scripts/audit_retraining.py:23–91,135–168, docs/reports/muc_13_8/analyze.py:29–39] Nhân chiều rộng và cao hộp theo pixel gốc với 640 / max(rộng ảnh, cao ảnh). Nhóm “nhỏ” có diện tích sau quy đổi dưới 1.024 px² theo mục 13.8. Nhóm “nhỏ, hẹp” là phần trong nhóm nhỏ có bề ngang ≤ 16 px, chọn để phân tích hai ca hẹp của đồ án. Đây là mốc mô tả sau khi xem lỗi, không phải ngưỡng lọc cho ứng dụng.

[SỐ LIỆU THỰC NGHIỆM: [summary.json](summary.json), [lịch sử v13_7](../../../docs/reports/muc_13_7/bao_cao.md)]

| Tập train | Ảnh | Hộp | Hộp nhỏ | Trong đó nhỏ, hẹp | Ảnh có hộp nhỏ, hẹp | Tệp nhãn trống |
|---|---:|---:|---:|---:|---:|---:|
| v13_clean | 2.140 | 6.655 | 2.628 | 1.331 | 675 | 164 |
| v13_7 | 2.042 | 6.254 | 2.421 | 1.220 | 631 | 161 |

[SỐ LIỆU THỰC NGHIỆM: summary.json] Trong 675 ảnh train có biển nhỏ, hẹp của v13_clean chỉ có 335 tiền tố tên tệp khác nhau trước `.rf.`. Với v13_7 là 325 trên 631. Số tiền tố chỉ gợi ý nhóm cần rà, không xác định số cảnh độc lập. Trong train có 2.120 mã băm ảnh khác nhau ở v13_clean và 2.042 ở v13_7. Không thấy ảnh trùng từng byte giữa các tập trong từng phiên bản. Cả 267 cặp ảnh và nhãn test có cùng tên và nội dung giữa hai bản. Không chấm lại hoặc dùng test chọn tham số.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Không đủ cơ sở kết luận thiếu số lượng biển nhỏ nói chung. Chưa thống kê độc lập số cảnh góc cao, biển dưới mái, biển sát nhau, che chân hoặc nền chỉ có biển treo. Mã băm khác nhau không loại được lật ảnh, cắt ảnh hay khung liền kề. Nhãn trống cần duyệt trước khi coi là ảnh âm. Ví dụ ảnh train `101_png.rf.50a11d82a151f751dc094528ba406abe.jpg` có cả chữ REC bị lật ngang. Không thể suy diễn độ đa dạng từ tổng số hộp.

## 3. Biển hẹp có khó hơn và v14 có đáng làm ngay?

[SỐ LIỆU THỰC NGHIỆM: [small.csv](../../../docs/reports/muc_13_9/small.csv), [phép đo ONNX](../../../docs/reports/muc_13_9/bao_cao.md), [summary.json](summary.json)] Ghép lại theo tên ảnh và dòng nhãn trên v13_7/valid. Đã đối chiếu mã băm tập valid và hai trọng số với mục 13.9. Đây là phép đếm phát hiện đúng trước ByteTrack với điểm ≥ 0,22, ghép một–một IoU ≥ 0,50. Phân nhóm một lần ở cỡ tham chiếu 640 cho cả hai cột.

| Nhóm hộp nhỏ | 640 | 960 | Trượt cả hai |
|---|---:|---:|---:|
| Rộng ≤ 16 px | 102/151 (67,55%) | 119/151 (78,81%) | 26 |
| Rộng > 16 px | 92/113 (81,42%) | 97/113 (85,84%) | 13 |
| Tổng | 194/264 | 216/264 | 39 |

[SỐ LIỆU THỰC NGHIỆM: [summary.json](summary.json), [so sánh 640/960](../scale_22_4_3/README.md)] Trên 44 biển dương của sáu video AI, hệ thống báo đúng 8/10 biển nhỏ hẹp, 6/7 biển nhỏ còn lại và 26/27 biển lớn hơn. Hai nhãn NORMAL nằm ở nhóm cuối. FP ngoài nhãn không có cỡ GT. Mặc định cho 40 TP, 1 FP, 4 FN, 2 TN và F1 94,12%. Chạy 960 cố định cứu V3_OBJ_16 và V6_OBJ_13 nhưng mất ba TP khác, còn 39 TP, 0 FP, 5 FN, 2 TN và F1 93,98%, tốn thêm 83,58% thời gian CPU trong phép đo đã lưu.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Mục tiêu tiềm năng của v14 là điểm số ổn định hơn trên biển xa, sát nhau và dưới mái. Lợi ích này chưa đo. Sáu cảnh đã dùng nhiều lần để phân tích, 10 biển hẹp dương là mẫu nhỏ. Không suy ra hiệu quả ngoài đường, không hứa tăng mAP hoặc FPS trên Pi 4. Chưa có căn cứ đổi mô hình trước bảo vệ.

## 4. Nếu tiếp tục nghiên cứu sau bảo vệ

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Đề xuất thử **200 ảnh từ 200 cảnh gốc mới**. Đây là ngân sách thử nghiệm, chưa có ước lượng thống kê về số ảnh cần thiết. Làm thử 20 cảnh đầu để rà phạm vi và công sức. Ưu tiên ảnh AI toàn cảnh CCTV cố định, góc cao, có đường và vỉa hè. Không lấy khung từ sáu video, ảnh nguồn của chúng hoặc bản biến đổi. Chia theo cảnh gốc trước tăng cường, so lại với các tập cũ. Mỗi ảnh tính theo một tình huống chính.

| Tình huống chính | Train | Valid | Giữ kín | Tổng |
|---|---:|---:|---:|---:|
| Biển có chân ở xa, bề ngang khoảng 10–16 px tại 640 | 56 | 12 | 12 | 80 |
| Nhiều biển đứng cạnh nhau, che một phần | 28 | 6 | 6 | 40 |
| Dưới mái, ngược sáng, tương phản thấp | 28 | 6 | 6 | 40 |
| Nền dễ nhầm, biển treo, quầy, hộp chữ nhật, không có biển đứng | 14 | 3 | 3 | 20 |
| Biển đứng rõ, cả trong và ngoài vùng giám sát | 14 | 3 | 3 | 20 |
| **Tổng** | **140** | **30** | **30** | **200** |

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Gán tất cả biển quảng cáo đặt dưới đất thuộc phạm vi, kể cả khi nằm ngoài ROI. Đánh dấu chân đế nhìn thấy theo quy ước 13.7. Loại khỏi lớp đích các biển gắn trên cao. Trường hợp không phân định được chân đế cần đưa vào danh sách chờ duyệt. Không biến biển đứng hợp lệ thành nền chỉ vì nó không lấn chiếm. Dùng ROI và thời gian để quyết định cảnh báo.

## 5. Chi phí, điều kiện thử và dừng

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Nếu duyệt và gán nhãn trung bình 3–5 phút/ảnh, 200 ảnh cần khoảng 10–16 giờ 40 phút, chưa tính tạo ảnh, rà trùng và kiểm tra chéo. Dùng 20 ảnh đầu để thay ước lượng bằng thời gian thực. Huấn luyện, xuất ONNX và chạy hồi quy cần tính riêng theo máy. Rủi ro lớn là học thuộc cảnh AI, tăng điểm cả trên vật thể ngoài phạm vi hoặc làm mất các biển đang nhận đúng.

1. Giữ nguyên trọng số hiện tại làm mốc. Rà quy ước nhãn v13_7 trước. Nếu thử, dùng hai lần huấn luyện riêng cùng điểm khởi tạo, siêu tham số và hạt ngẫu nhiên, một lần trên v13_7/train, một lần thêm 140 ảnh. So cả hai với mốc để tách tác động của đổi nhãn và thêm dữ liệu.
2. Chọn ứng viên trên valid, theo dõi số ghép đúng ở nhóm hẹp, số dự đoán dư và mAP50–95 toàn tập. Giữ cấu hình ứng dụng, so cùng đầu ONNX và cùng máy. Chỉ mở 30 ảnh giữ kín sau khi khóa lựa chọn.
3. Sáu clip cũ chỉ dùng kiểm tra hồi quy. Mục tiêu tối thiểu giữ đủ 40 biển đã báo đúng, tối đa một FP và không làm hai biển NORMAL phát cảnh báo. Trước khi thay mô hình cần kiểm tra thêm trên video độc lập có nhãn, bao gồm mẫu âm và biển di chuyển, cùng chi phí CPU. Nếu chỉ cải thiện ảnh tĩnh hoặc chỉ cải thiện sáu clip cũ, giữ bản hiện hành.

### Tái lập từ thư mục gốc

[ĐÃ XÁC MINH TRONG CODE: [scripts/audit_retraining.py:135–172](../../../scripts/audit_retraining.py), [tests/test_retraining_audit.py:1–56](../../../tests/test_retraining_audit.py)] Cần hai thư mục dữ liệu cục bộ, mô hình và báo cáo nguồn. Lệnh đầu chỉ ghi lại `summary.json` trong thư mục này.

```powershell
.venv-demo/Scripts/python.exe -B -X utf8 scripts/audit_retraining.py
.venv-demo/Scripts/python.exe -B -X utf8 -m pytest -q tests/test_retraining_audit.py
```
