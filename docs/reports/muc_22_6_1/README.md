# Mục 22.6.1 · Bảng kết quả thực nghiệm

[Bản Word chỉnh sửa được](Bang_ket_qua_DATN_22_6_1.docx) · [Bản PDF để đọc và in](Bang_ket_qua_DATN_22_6_1.pdf) · [Dữ liệu 14 bảng](tables.json) · [Đối chiếu từng biển, 16 cấu hình](sweep.json)

**Kết quả chính** trên sáu video AI có Ground Truth v1.1 là 40 TP, 1 FP, 3 FN, 2 TN, F1 95,24%. Bảng 4 và 9 dùng cùng phép đo. Không cộng với ba clip của bản báo cáo cũ hoặc bảy kịch bản hồi quy. Khi trích vào đồ án, ưu tiên bảng 1, 2, 4, 5, 6, 9, 12, 13 và 14 trong phần kết quả. Có thể đưa năm bảng khác vào phụ lục. Chú thích chân trang gắn với tiêu đề từng bảng.

## Đối chiếu đề xuất của giảng viên

Giữ số thứ tự của 14 bảng đề xuất. Các điều chỉnh dưới đây giới hạn kết luận theo bằng chứng hiện có.

| Bảng | Phép đo, nguồn và phạm vi |
|---|---|
| 1 | [Bốn mô hình PyTorch, cỡ 960](../../../artifacts/experiments/model_comparison/results/all_models_test_direct.json). Dùng tập test v13_clean. Không suy diễn đây là kết quả ONNX. |
| 2 | [Hộp nhỏ trên valid v13_7](../muc_13_9/small.csv), [chia theo bề ngang](../../../artifacts/evaluation/retrain_22_4_5/summary.json). Chỉ tính Recall theo nhóm nhãn, không phân bổ FP cho nhóm nhãn gần nhất. |
| 3 | [Bảy cảnh mô phỏng](../muc_18/signs.csv), [hồ sơ](../muc_18/evaluation.json). Chưa có tập ảnh test phân tầng theo môi trường. Cảnh 07 không xác minh được mưa. |
| 4 | [Nhãn đã duyệt](../../../configs/ground_truth/v1.1/labels.json) và [chấm v3](../../../src/evaluation/scoring.py). Một FP nằm ngoài 45 nhãn. Không báo Accuracy vì không có tập nền âm đầy đủ. |
| 5–6 | [Đo lại trên sáu clip](sweep.json). Bảng 5 đổi ngưỡng giao, Bảng 6 đổi thời gian và cửa sổ mật độ đi kèm. Đo thời điểm cảnh báo TP, tính khung đầu là 0 giây. |
| 7 | [Đối chứng 2 × 2](sweep.json), các khóa nofoot0, o0, nofoot30, base. Chỉ thay hai điều kiện trong bộ kiểm tra hình học. Tắt riêng điều kiện đáy tại đây không tắt tác động ROI lên bám vết trước đó. |
| 8 | [Tỷ lệ giao theo hộp nhãn](sweep.json), khóa reference_overlap. Dùng số chưa làm tròn để phân nhóm, không quy ra khoảng cách mặt đất hay mức vi phạm pháp lý. |
| 9–10 | [Từng nhãn và cảnh báo](sweep.json) và [số lượt từng video](../../../artifacts/evaluation/gt_v1_1/scale/round_1.json). Sáu cảnh đã dùng trong quá trình phát triển. Chưa có camera độc lập để đánh giá tổng quát hóa. |
| 11 | [Từng vết theo giao thức v3](../../../artifacts/evaluation/gt_v1_1/bytetrack/round_1.json), [kết quả sáu cấu hình](../../../artifacts/evaluation/gt_v1_1/bytetrack/summary.csv). Khảo sát tham số ByteTrack. Chưa có nhánh không bám vết với quy tắc tạo sự kiện tương đương. |
| 12 | [Độ chính xác](../muc_13_9/validation.json), [thời gian suy luận](../muc_13_9/runtime.json). CPU Windows, 257 ảnh valid. Chưa có Pi 4. |
| 13 | [Tốc độ vòng xử lý](../../../artifacts/evaluation/gt_v1_1/scale/summary.csv), [thử bền riêng](../muc_18/skip11/summary.json). Sáu video chạy tuần tự. Chưa đo nhiều luồng đồng thời. |
| 14 | [320 lượt của 4 ca trong 400 dòng cũ](../../../artifacts/evaluation/gt_v1_diagnostics/trace.csv), [xem bốn trường hợp](png/06_ba_FN_mot_FP.png), [xem T11](../../../artifacts/evaluation/contact_22_4_4/T11.html). Hộp gần chỉ phục vụ chẩn đoán. Không xác định được vật thể T11 có chân đế hay không. |

## Kiểm chứng và tái lập

[ĐÃ XÁC MINH TRONG CODE: run_sweep.py:19–90, scripts/compare_contact.py:47–88, src/evaluation/scoring.py:74–159,253–273] Mỗi lần đo chạy ONNX trên sáu video, ghi lại 480 lượt quan sát trước bộ xác nhận rồi phát lại cho 16 cấu hình. Khởi tạo bộ xác nhận mới cho từng cặp cấu hình và clip. Giữ nguyên chuỗi nhận diện, bám vết và lịch 640/960. Đây là phép so sánh có kiểm soát trên cùng chuỗi quan sát, không phải 16 lượt đo tốc độ độc lập.

[SỐ LIỆU THỰC NGHIỆM: [bản duyệt 87](../../../artifacts/evaluation/gt_v1_1/README.md)] Sau khi xem kết quả v1.0, người dùng điều chỉnh hộp V5_OBJ_3 và loại V6_OBJ_13. F1 từ 94,12% lên 95,24% do thay đổi nhãn. Số cảnh báo vẫn là 41. Tại khung 73 của video 6, cấu hình 960 cố định báo T10 [531, 286, 551, 315] nằm trong hộp V6_OBJ_13 cũ [530, 283, 553, 321]. Mặc định báo T11 [802, 317, 823, 353]. Mỗi cấu hình có một FP ở vị trí khác nhau. Đây là cách chấm theo bộ nhãn đã duyệt, chưa có kết luận ngoài thực địa. Không dùng các mẫu này làm bằng chứng kiểm thử độc lập.

Các bảng 1–3 và 12 giữ phép đo riêng về ảnh và kịch bản hồi quy. Bảng 14 tái sử dụng dấu vết của các ca chung với v1.0, kiểm tra lại mã vết, số lượt thấy thật, vị trí và khung hình. Hai lượt mỗi cấu hình ở bảng 11 và 13 chạy theo thứ tự ngược nhau. Số lượt AI/s ở bảng 13 bằng 480 chia trung vị thời gian chạy. Không chọn cấu hình chỉ dựa trên chênh lệch nhỏ giữa hai lượt đo.

Bản [mã lúc đo](../../../artifacts/evaluation/gt_v1_1/compare_settings_at_capture.py.txt) được lưu để đối chiếu SHA-256. Sau phép đo đã sửa trường phiên bản trong hàm xuất thông tin CLI. Các phép đo gọi trực tiếp run_profile. Khi kiểm chứng, replay_inputs chỉ chấp nhận đúng thay đổi import và trường phiên bản này.

Từ thư mục gốc, dùng Python của ứng dụng để kiểm tra nhãn, tạo lại CSV tổng hợp và chạy khảo sát. Dùng môi trường có python-docx, lxml và pypdf cho Word và kiểm tra PDF. Các lệnh dựng tài liệu ghi lại tệp cùng tên. Đóng Word trước khi xuất.

```powershell
.venv-demo/Scripts/python.exe -B -X utf8 scripts/check_frozen_gt.py
.venv-demo/Scripts/python.exe -B -X utf8 docs/reports/muc_22_6_1/run_sweep.py
.venv-demo/Scripts/python.exe -B -X utf8 docs/reports/muc_22_6_1/summarize.py
python -B -X utf8 docs/reports/muc_22_6_1/build_tables.py
# Xuất DOCX thành PDF cùng tên trong Word
.venv-demo/Scripts/python.exe -B -X utf8 docs/reports/muc_22_6_1/figures.py
python -B -X utf8 docs/reports/muc_22_6_1/verify.py
```

Để tự đo lại mà vẫn giữ dữ liệu gốc, chạy các lệnh sau với đường dẫn đích chưa tồn tại. So kết quả trong round_1.json và round_2.json. Thời gian xử lý thay đổi theo tải máy.

```powershell
.venv-demo/Scripts/python.exe -B -X utf8 src/evaluation/evaluate_videos.py
.venv-demo/Scripts/python.exe -B -X utf8 scripts/compare_scale.py artifacts/runs/kiem_tra_scale
.venv-demo/Scripts/python.exe -B -X utf8 scripts/compare_bytetrack.py artifacts/runs/kiem_tra_bytetrack
```

# Hình thực nghiệm cho báo cáo và slide

[Bản PDF xem nhanh 7 hình](Hinh_thuc_nghiem_22_6_1.pdf) · [Dữ liệu và mã băm](sources.json)

**Cách dùng.** Chèn PNG bằng Insert → Pictures trong Word hoặc PowerPoint. Mỗi hình có tỷ lệ 16∶9 và kích thước 3.200 × 1.800 px. Đặt chiều rộng khoảng 16 cm trong Word, giữ tỷ lệ khi thu phóng. SVG giữ nét chữ và đường biểu đồ khi phóng lớn, phần hình ảnh của video vẫn có độ phân giải gốc. Có thể dùng các câu dưới đây làm chú thích, thay số thứ tự theo chương.

| Hình | Chú thích gợi ý | Dữ liệu 22.6.1 | Tệp |
|---|---|---|---|
| 1 | So sánh bốn mô hình phát hiện trên 267 ảnh kiểm thử v13_clean ở 960 px. | Bảng 1 | [PNG](png/01_mo_hinh.png) / [SVG](svg/01_mo_hinh.svg) |
| 2 | Recall của YOLO26n ONNX theo bề ngang biển nhỏ trên tập xác thực v13_7. | Bảng 2 | [PNG](png/02_bien_nho.png) / [SVG](svg/02_bien_nho.svg) |
| 3 | Biến thiên F1, số báo thừa và số biển bỏ sót theo ngưỡng giao với vùng vỉa hè. | Bảng 5 | [PNG](png/03_nguong_ROI.png) / [SVG](svg/03_nguong_ROI.svg) |
| 4 | Trung vị và thời điểm muộn nhất của cảnh báo đầu tiên trên 40 biển báo đúng. | Bảng 6 | [PNG](png/04_thoi_gian.png) / [SVG](svg/04_thoi_gian.svg) |
| 5 | Precision, Recall và F1 theo từng video mô phỏng và trên toàn bộ sáu video có nhãn. | Bảng 9 | [PNG](png/05_sau_video.png) / [SVG](svg/05_sau_video.svg) |
| 6 | Ba biển bỏ sót và một cảnh báo không ghép được với Ground Truth v1.1. | Bảng 14 | [PNG](png/06_ba_FN_mot_FP.png) / [SVG](svg/06_ba_FN_mot_FP.svg) |
| 7 | So sánh thời gian CPU, thời gian chạy và F1 của bốn lịch suy luận. | Bảng 13 | [PNG](png/07_chi_phi_CPU.png) / [SVG](svg/07_chi_phi_CPU.svg) |

## Hình bổ sung cho phần hỏi đáp

Từng ảnh gồm toàn cảnh bên trái, vùng phóng to bên phải và 80 ô trạng thái theo thời gian từ trái sang phải. Đường viền cam ở dải thời gian đánh dấu lượt đang xem. Mỗi lượt ứng với khung 1, 4, 7, …, 238 trong video 24 khung/giây. “Thấy thật” nghĩa là có quan sát gắn với mã vết, còn “Hộp tạm” là vị trí dự đoán khi thiếu quan sát. Hộp gần trước ByteTrack chỉ là đối chiếu IoU ≥ 0,30, có thể thuộc biển bên cạnh.

| Ảnh | Tệp nguồn | Khung từ 1 | Điểm cần giải thích |
|---|---|---:|---|
| [V1_OBJ_6](chi_tiet/V1_OBJ_6.png) | video test.mp4 | 202 | Đã tích lũy 3 giây nhưng chỉ có 7/25 lượt hợp lệ tại khung này. |
| [V3_OBJ_16](chi_tiet/V3_OBJ_16.png) | video test3.mp4 | 145 | Track chuyển sang hộp tạm sau 2,625 giây tích lũy. |
| [V3_OBJ_17](chi_tiet/V3_OBJ_17.png) | video test3.mp4 | 49 | Thời gian tích lũy tối đa 0,875 giây. |
| [T11](chi_tiet/T11.png) | videotest6.mp4 | 73 | Có cảnh báo, chưa xác minh được chân đế. Không kết luận đây là biển treo. |

## Phạm vi và cách kiểm tra

[SỐ LIỆU THỰC NGHIỆM: mục 22.6.1, tables.json và sweep.json] Hình 1 và 2 dùng hai tập ảnh khác nhau. Hình 2 tính chênh lệch điểm phần trăm từ số đếm trước khi làm tròn. Hình 3–7 dùng kết quả trên sáu video AI. Dòng gộp ở hình 5 dùng tổng số đếm, không lấy trung bình sáu tỷ lệ. Hình 7 dùng trung vị hai lượt chạy, so chi phí CPU từ số liệu trước khi làm tròn.

[ĐÃ XÁC MINH TRONG CODE: figures.py, verify_data() và cases()] Tệp tạo hình kiểm tra dữ liệu bảng với kết quả từng phép đo, mã băm các video dùng để trích khung, tọa độ hộp và nhật ký. Ba hộp vàng lấy từ nhãn người dùng đã duyệt. Hộp cam ở T11 lấy từ dự đoán của hệ thống. Hình phóng to lấy cùng khung với toàn cảnh, không dùng AI tái tạo chữ hay chi tiết.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Sáu video đều là mô phỏng. Kết quả chưa đánh giá CCTV ngoài đường, chạy đồng thời nhiều camera hoặc độ bền Pi 4. Hai lần đo thời gian chưa đủ để kết luận cấu hình 640 cố định chậm hơn lịch mặc định.

