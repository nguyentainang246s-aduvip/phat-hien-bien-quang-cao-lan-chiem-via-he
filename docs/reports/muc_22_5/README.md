# Mục 22.5 · Bảng kết quả thực nghiệm

[Bản Word chỉnh sửa được](Bang_ket_qua_DATN_22_5.docx) · [Bản PDF để đọc và in](Bang_ket_qua_DATN_22_5.pdf) · [Dữ liệu 14 bảng](tables.json) · [Đối chiếu từng biển, 16 cấu hình](sweep.json)

**Kết quả chính** trên sáu video AI có Ground Truth v1.0 là 40 TP, 1 FP, 4 FN, 2 TN, F1 94,12%. Bảng 4 và 9 dùng cùng phép đo. Không cộng với ba clip của bản báo cáo cũ hoặc bảy kịch bản hồi quy. Khi trích vào đồ án, ưu tiên bảng 1, 2, 4, 5, 6, 9, 12, 13 và 14 trong phần kết quả. Có thể đưa năm bảng khác vào phụ lục. Chú thích chân trang gắn với tiêu đề từng bảng.

## Đối chiếu đề xuất của giảng viên

Giữ số thứ tự của [14 bảng gốc](../../../Bang_ket_qua_de_xuat_DATN_CCTV.docx). Các điều chỉnh dưới đây giới hạn kết luận theo bằng chứng hiện có.

| Bảng | Phép đo, nguồn và phạm vi |
|---|---|
| 1 | [Bốn mô hình PyTorch, cỡ 960](../../../artifacts/experiments/model_comparison/results/all_models_test_direct.json). Dùng tập test v13_clean. Không suy diễn đây là kết quả ONNX. |
| 2 | [Hộp nhỏ trên valid v13_7](../muc_13_9/small.csv), [chia theo bề ngang](../../../artifacts/evaluation/retrain_22_4_5/summary.json). Chỉ tính Recall theo nhóm nhãn, không phân bổ FP cho nhóm nhãn gần nhất. |
| 3 | [Bảy cảnh mô phỏng](../muc_18/signs.csv), [hồ sơ](../muc_18/evaluation.json). Chưa có tập ảnh test phân tầng theo môi trường. Cảnh 07 không xác minh được mưa. |
| 4 | [Nhãn đã duyệt](../../../configs/ground_truth/v1.0/labels.json) và [chấm v3](../../../src/evaluation/scoring.py). Một FP nằm ngoài 46 nhãn. Không báo Accuracy vì không có tập nền âm đầy đủ. |
| 5–6 | [Đo lại trên sáu clip](sweep.json). Bảng 5 đổi ngưỡng giao, Bảng 6 đổi thời gian và cửa sổ mật độ đi kèm. Đo thời điểm cảnh báo TP, tính khung đầu là 0 giây. |
| 7 | [Đối chứng 2 × 2](sweep.json), các khóa nofoot0, o0, nofoot30, base. Chỉ thay hai điều kiện trong bộ kiểm tra hình học. Tắt riêng điều kiện đáy tại đây không tắt tác động ROI lên bám vết trước đó. |
| 8 | [Tỷ lệ giao theo hộp nhãn](sweep.json), khóa reference_overlap. Dùng số chưa làm tròn để phân nhóm, không quy ra khoảng cách mặt đất hay mức vi phạm pháp lý. |
| 9–10 | [Từng nhãn và cảnh báo](sweep.json) và [số lượt từng video](../../../artifacts/evaluation/scale_22_4_3/verified/round_1.json). Sáu cảnh đã dùng trong quá trình phát triển. Chưa có camera độc lập để đánh giá tổng quát hóa. |
| 11 | [Từng vết theo giao thức v3](../../../artifacts/evaluation/matching_22_4_2_2/objects.csv), [kết quả sáu cấu hình](../../../artifacts/evaluation/matching_22_4_2_2/summary.json). Khảo sát tham số ByteTrack. Chưa có nhánh không bám vết với quy tắc tạo sự kiện tương đương. |
| 12 | [Độ chính xác](../muc_13_9/validation.json), [thời gian suy luận](../muc_13_9/runtime.json). CPU Windows, 257 ảnh valid. Chưa có Pi 4. |
| 13 | [Tốc độ vòng xử lý](../../../artifacts/evaluation/scale_22_4_3/verified/summary.csv), [thử bền riêng](../muc_18/skip11/summary.json). Sáu video chạy tuần tự. Chưa đo nhiều luồng đồng thời. |
| 14 | [400 lượt theo dõi](../../../artifacts/evaluation/gt_v1_diagnostics/trace.csv), [xem năm trường hợp](../../../artifacts/evaluation/gt_v1_diagnostics/Xem_5_truong_hop.html), [xem T11](../../../artifacts/evaluation/contact_22_4_4/T11.html). Hộp gần chỉ phục vụ chẩn đoán. Không xác định được vật thể T11 có chân đế hay không. |

## Kiểm chứng và tái lập

[ĐÃ XÁC MINH TRONG CODE: run_sweep.py:19–90, scripts/compare_contact.py:47–88, src/evaluation/scoring.py:74–159,253–273] Mỗi lần đo chạy ONNX trên sáu video, ghi lại 480 lượt quan sát trước bộ xác nhận rồi phát lại cho 16 cấu hình. Khởi tạo bộ xác nhận mới cho từng cặp cấu hình và clip. Giữ nguyên chuỗi nhận diện, bám vết và lịch 640/960. Đây là phép so sánh có kiểm soát trên cùng chuỗi quan sát, không phải 16 lượt đo tốc độ độc lập.

[SỐ LIỆU THỰC NGHIỆM: sweep.json, tables.json] Hai lượt chạy cho cùng SHA-256 của sweep.json là `c4dbf62431632412baa147df5ac06adbd000ebdf1bcaa03ca1ce75cd379617d7`. Cấu hình gốc khớp các cảnh báo và 47 dòng mục 22.4.3. Đối chiếu thêm các mức chung với mục 22.4.4. Bản Word có 626 ô khớp dữ liệu, 14 bảng và 14 chú thích. Bản PDF có 7 trang A4. Đã kiểm tra trực quan từng trang. Bộ 5 tệp kiểm thử liên quan đạt 86 ca.

Chạy từ thư mục gốc. Bước đầu cần dữ liệu, trọng số và môi trường ứng dụng. Bước dựng tài liệu cần Python có python-docx và lxml. Xuất PDF từ Word sau khi dựng lại DOCX, rồi dùng Python có pypdf để kiểm tra. Các lệnh tạo báo cáo ghi lại tệp cùng tên trong thư mục này.

```powershell
.venv-demo/Scripts/python.exe -B -X utf8 docs/reports/muc_22_5/run_sweep.py
python -B -X utf8 docs/reports/muc_22_5/build_tables.py
# Xuất tệp Word thành PDF cùng tên bằng Microsoft Word
python -B -X utf8 docs/reports/muc_22_5/verify.py
.venv-demo/Scripts/python.exe -B -m pytest -q tests/test_compare_contact.py tests/test_compare_scale.py tests/test_evaluation_scoring.py tests/test_frozen_gt.py tests/test_retraining_audit.py
```

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Các kiểm tra số liệu gắn với mốc này. Khi thay bộ nhãn, đầu vào hoặc mô hình, cần đánh giá lại và rà lời bình trước khi dùng tài liệu mới. Không dùng các tỷ lệ này để công bố hiệu quả CCTV thực địa hoặc khả năng xử lý vi phạm tự động.
