# Hình thực nghiệm cho báo cáo và slide

[Bản PDF xem nhanh 7 hình](Hinh_thuc_nghiem_22_6.pdf) · [Dữ liệu và mã băm](sources.json)

**Cách dùng.** Chèn PNG bằng Insert → Pictures trong Word hoặc PowerPoint. Mỗi hình có tỷ lệ 16∶9 và kích thước 3.200 × 1.800 px. Đặt chiều rộng khoảng 16 cm trong Word, giữ tỷ lệ khi thu phóng. SVG giữ nét chữ và đường biểu đồ khi phóng lớn, phần hình ảnh của video vẫn có độ phân giải gốc. Có thể dùng các câu dưới đây làm chú thích, thay số thứ tự theo chương.

| Hình | Chú thích gợi ý | Dữ liệu 22.5 | Tệp |
|---|---|---|---|
| 1 | So sánh bốn mô hình phát hiện trên 267 ảnh kiểm thử v13_clean ở 960 px. | Bảng 1 | [PNG](png/01_mo_hinh.png) / [SVG](svg/01_mo_hinh.svg) |
| 2 | Recall của YOLO26n ONNX theo bề ngang biển nhỏ trên tập xác thực v13_7. | Bảng 2 | [PNG](png/02_bien_nho.png) / [SVG](svg/02_bien_nho.svg) |
| 3 | Biến thiên F1, số báo thừa và số biển bỏ sót theo ngưỡng giao với vùng vỉa hè. | Bảng 5 | [PNG](png/03_nguong_ROI.png) / [SVG](svg/03_nguong_ROI.svg) |
| 4 | Trung vị và thời điểm muộn nhất của cảnh báo đầu tiên trên 40 biển báo đúng. | Bảng 6 | [PNG](png/04_thoi_gian.png) / [SVG](svg/04_thoi_gian.svg) |
| 5 | Precision, Recall và F1 theo từng video mô phỏng và trên toàn bộ sáu video có nhãn. | Bảng 9 | [PNG](png/05_sau_video.png) / [SVG](svg/05_sau_video.svg) |
| 6 | Bốn biển bỏ sót và một cảnh báo không ghép được với Ground Truth v1.0. | Bảng 14 | [PNG](png/06_bon_FN_mot_FP.png) / [SVG](svg/06_bon_FN_mot_FP.svg) |
| 7 | So sánh thời gian CPU, thời gian chạy và F1 của bốn lịch suy luận. | Bảng 13 | [PNG](png/07_chi_phi_CPU.png) / [SVG](svg/07_chi_phi_CPU.svg) |

## Hình bổ sung cho phần hỏi đáp

Từng ảnh gồm toàn cảnh bên trái, vùng phóng to bên phải và 80 ô trạng thái theo thời gian từ trái sang phải. Đường viền cam ở dải thời gian đánh dấu lượt đang xem. Mỗi lượt ứng với khung 1, 4, 7, …, 238 trong video 24 khung/giây. “Thấy thật” nghĩa là có quan sát gắn với mã vết, còn “Hộp tạm” là vị trí dự đoán khi thiếu quan sát. Hộp gần trước ByteTrack chỉ là đối chiếu IoU ≥ 0,30, có thể thuộc biển bên cạnh.

| Ảnh | Tệp nguồn | Khung từ 1 | Điểm cần giải thích |
|---|---|---:|---|
| [V1_OBJ_6](chi_tiet/V1_OBJ_6.png) | video test.mp4 | 202 | Đã tích lũy 3 giây nhưng chỉ có 7/25 lượt hợp lệ tại khung này. |
| [V3_OBJ_16](chi_tiet/V3_OBJ_16.png) | video test3.mp4 | 145 | Track chuyển sang hộp tạm sau 2,625 giây tích lũy. |
| [V3_OBJ_17](chi_tiet/V3_OBJ_17.png) | video test3.mp4 | 49 | Thời gian tích lũy tối đa 0,875 giây. |
| [V6_OBJ_13](chi_tiet/V6_OBJ_13.png) | videotest6.mp4 | 127 | Đủ thời gian và mật độ, điểm trung bình 0,3008, dưới ngưỡng 0,40. |
| [T11](chi_tiet/T11.png) | videotest6.mp4 | 73 | Có cảnh báo, chưa xác minh được chân đế. Không kết luận đây là biển treo. |

## Phạm vi và cách kiểm tra

[SỐ LIỆU THỰC NGHIỆM: mục 22.5, tables.json và sweep.json] Hình 1 và 2 dùng hai tập ảnh khác nhau. Hình 2 tính chênh lệch điểm phần trăm từ số đếm trước khi làm tròn. Hình 3–7 dùng kết quả trên sáu video AI. Dòng gộp ở hình 5 dùng tổng số đếm, không lấy trung bình sáu tỷ lệ. Hình 7 dùng trung vị hai lượt chạy, so chi phí CPU từ số liệu trước khi làm tròn.

[ĐÃ XÁC MINH TRONG CODE: figures.py, verify_data() và cases()] Tệp tạo hình kiểm tra dữ liệu bảng với kết quả từng phép đo, mã băm các video dùng để trích khung, tọa độ hộp và nhật ký. Bốn hộp vàng lấy từ nhãn người dùng đã duyệt. Hộp cam ở T11 lấy từ dự đoán của hệ thống. Hình phóng to lấy cùng khung với toàn cảnh, không dùng AI tái tạo chữ hay chi tiết.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Sáu video đều là mô phỏng. Kết quả chưa đánh giá CCTV ngoài đường, chạy đồng thời nhiều camera hoặc độ bền Pi 4. Hai lần đo thời gian chưa đủ để kết luận cấu hình 640 cố định chậm hơn lịch mặc định.

Trong kho dự án, chạy `.venv-demo/Scripts/python.exe -B -X utf8 docs/reports/muc_22_6/figures.py` từ thư mục gốc để xuất lại hình. Cần giữ các video gốc và dữ liệu đã lưu ở mục 22.5. Không cần huấn luyện hoặc chạy lại suy luận.
