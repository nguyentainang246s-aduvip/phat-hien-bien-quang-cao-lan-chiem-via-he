# 26.6.31 · Đo hiệu năng bộ phát hiện trên CPU

[Mở bảng tương tác](index.html) · [Kết quả để trích báo cáo](results.md) · [10 cấu hình](comparison.csv) · [30 vòng](rounds.csv) · [Số liệu video](video.csv) · [Kiểm tra](verification.txt)

## Kết luận của phiên đo

**Giữ mô hình hiện hành trong khi đối chiếu các ứng viên.** Ở 2 Hz, bản cũ đã xác nhận đúng 40/43 biển, ghi thừa 1 hồ sơ và đạt F1 95,24% trên 6 video có nhãn. Hai bản mới YOLOv8n và YOLO11n cùng xác nhận đúng 38/43, không có FP trong tập này, F1 93,83%. Chỉ có hai nhãn âm. Chênh lệch F1 chưa đủ để kết luận cho các tuyến phố khác.

- **Hai bản YOLO26n.** Ở 960 px, bản cũ đạt 10,16 FPS và P95 115,13 ms. Bản mới đạt 10,09 FPS và P95 127,64 ms. Khoảng FPS qua ba vòng chồng lấn, nên chênh lệch 0,07 FPS chưa đủ để kết luận bản nào nhanh hơn. Đổi lại, RSS đỉnh mẫu ở 960 px của bản cũ cao hơn 77,5 MiB (503,1 so với 425,6 MiB).
- **Tốc độ.** Trong bốn bản mới, YOLO26n có FPS trung bình cao nhất ở 640 và 960 px, lần lượt 24,67 và 10,09. Bản này có F1 video thấp nhất trong nhóm, 90,00%. Ở 640 px, FPS của ba vòng là 27,48, 26,01 và 21,39. P95 của YOLO11n thấp hơn YOLO26n mới ở 640 px.
- **Hai ứng viên cùng F1.** YOLO11n nhanh hơn YOLOv8n trong phiên này ở 640 px (23,79 so với 22,82 FPS) và 960 px (8,93 so với 8,40 FPS). YOLOv8n có RSS đỉnh mẫu thấp hơn ở cả hai kích thước. YOLOv8n giữ lợi thế ở tiêu chí phụ đã định trước, phát hiện 78/127 biển nhỏ trên ảnh valid 640, trong khi YOLO11n đạt 77/127. Không thay thứ tự tiêu chí sau khi xem kết quả.
- **Nhịp 8 Hz.** Riêng detector ở 960 px đã có mẫu vượt 125 ms. YOLO26n mới vượt 37/594 lượt, YOLO11n vượt 94/594, YOLOv8n vượt 166/594, YOLO12n vượt cả 594 lượt. Bản cũ vượt 10/594 lượt. P95 của cả bốn bản mới ở 960 px đều cao hơn 125 ms. Các số này áp dụng cho các lần dùng 960 px, chưa phản ánh tần suất tự chuyển lên 960 px.

## Thiết kế phép đo

Đo năm tệp ONNX trên cùng máy Intel Core i5-10300H, Windows 11, 4 lõi vật lý, 8 luồng logic. Dùng đúng công cụ [mục 26.6.25](../muc_26_6_25/bench.py), ONNX Runtime 1.30.0, CPUExecutionProvider, FP32, batch 1, 4 luồng trong toán tử, 1 luồng giữa các toán tử. OpenCV và PyTorch dùng 1 luồng. Mỗi cấu hình chạy trong một tiến trình riêng, lần lượt từng cấu hình.

- [Bốn mô hình mới](group_b/report.md) dùng gói AUDITED_VALID, đã kiểm tra mã băm với [mục 26.6.29](../muc_26_6_29/group_b/audit.json). Thứ tự ở 640 px là YOLOv8n, YOLO11n, YOLO12n, YOLO26n. Ở 960 px chạy theo thứ tự ngược lại.
- [Mô hình đang dùng](baseline/report.md) được đo lại ngay sau nhóm mới ở cả hai kích thước, giữ chế độ TRIAL của công cụ. Trong tệp gốc, cả hai bản YOLO26n đều dùng tên B_26n để chọn kiểu giải mã. Luôn đọc kèm thư mục và SHA-256. Bản mới có mã bắt đầu d55bd56a, bản cũ 8c3b397d. Không nhập bản cũ vào xếp hạng ứng viên v15_1_final.
- Dùng cùng 198 ảnh **valid** v15_1_final, cùng thứ tự, cùng mã xử lý. Mỗi cấu hình chạy 20 lượt khởi động, sau đó 3 vòng × 198 ảnh. Tổng cộng 5.940 lượt tính thời gian, 200 lượt khởi động. Có 198 ảnh riêng biệt. Không sử dụng tập test.
- Đầu vào letterbox vuông 640 hoặc 960. YOLOv8n, YOLO11n và YOLO12n giải mã đầu ra thô rồi NMS ở IoU 0,50. YOLO26n dùng đầu ra end-to-end. Giữ ngưỡng lọc ban đầu 0,001, tối đa 300 dự đoán và ngưỡng đếm 0,25 của công cụ chung. Chi phí hậu xử lý khác nhau được tính vào kết quả.

## Ý nghĩa các cột

- **Độ trễ detector** gồm chuẩn bị tensor, suy luận ONNX và giải mã, đưa hộp về ảnh nguồn, đếm dự đoán. Thời gian nằm giữa hai lần đọc đồng hồ độ phân giải cao. Không gồm đọc ảnh, tạo phiên, ByteTrack, ROI, kiểm tra vi phạm, lưu hồ sơ và web.
- **FPS** bằng 1.000 chia cho độ trễ trung bình tính bằng ms trên cả 594 mẫu. P50, P95 và P99 là các phân vị theo nội suy tuyến tính trên toàn bộ mẫu. Khoảng FPS là giá trị nhỏ nhất và lớn nhất của ba vòng, không phải khoảng tin cậy.
- **FPS gồm đọc ảnh** lấy số mẫu chia tổng thời gian các vòng, kể cả đọc tệp và lấy mẫu RAM. Tốc độ xử lý video đầu cuối cần đo riêng.
- **RSS đỉnh mẫu** là mức RAM tiến trình cao nhất lấy ngay sau mỗi ảnh, gồm thư viện, mô hình và bộ đệm. Có thể bỏ qua đỉnh tức thời bên trong phép suy luận. Dung lượng ONNX được đo riêng. 1 MiB bằng 1.048.576 byte.
- **Trên 125 ms và 500 ms** đếm số mẫu riêng bộ phát hiện vượt khoảng lấy mẫu của 8 Hz và 2 Hz. Chi phí phần còn lại của hệ thống chưa được cộng. Không diễn giải đây là số khung camera thực tế bị mất.
- **Tỷ số 960/640** chia hai độ trễ trung bình của cùng một mô hình. Phép đo giữ kích thước cố định trong từng tiến trình, không đo chi phí đổi kích thước giữa hai khung liên tiếp.

## Đối chiếu hiệu quả phát hiện

F1, TP, FP, FN lấy từ phép chấm sáu video Ground Truth tại 2 Hz với kích thước tự chuyển 640/960. Bảy video kiểm tra tình huống chấm riêng. Các bảng video và CPU nối bằng SHA-256 ONNX. Kết quả video mới lấy từ [26.6.30](../muc_26_6_30/group_b/gt.csv), mốc cũ lấy từ [lượt video đã đo trước](../muc_26_6_26/trial_local/gt.csv). Không suy ra F1 riêng của 640 hoặc 960 từ số liệu này.

Các video do AI tạo đã dùng trong phát triển. Tải nền, chế độ nguồn và nhiệt độ máy chưa được khống chế. Không suy ra chênh lệch nhỏ giữa mô hình có ý nghĩa thống kê. Chưa đo Pi 4, chưa đo độ bền 24 giờ, chưa đánh giá đủ nhóm A theo [giao thức 26.6.27](../muc_26_6_27/protocol.json). Không thay mô hình mặc định.

## Cách kiểm chứng

Trong thư mục dự án, dùng Python 3.12 và NumPy. Lệnh kiểm tra đọc bảng gốc, tính lại chỉ số, kiểm tra sự đồng nhất của hai gói và đối chiếu kết quả xuất ra. Mã kiểm tra còn đối chiếu với models/best.onnx của thời điểm đo.

```powershell
$a = "docs/reports/muc_26_6_31"
python -B -X utf8 "$a/compare31.py" --verify
python -B -X utf8 "$a/check31.py"
```

Muốn đo lại, dùng đúng môi trường ghi trong [JSON phiên đo](group_b/B_v8n_640.json) và thư mục đầu ra mới. Nếu cần tạo lại hai gói, xem [prepare.py](../muc_26_6_25/prepare.py). Các mã băm gốc nằm ở [nhóm mới](group_b/inputs.json) và [mốc cũ](baseline/inputs.json).

```powershell
$new = "artifacts/runs/audit_26_6_29/pack_b"
$old = "artifacts/runs/verify_26_6_25/r2/local"
$out = "artifacts/runs/cpu_26_6_31_repeat"
python -B -X utf8 "$new/bench.py" --threads 4 --out "$out/group_b"
python -B -X utf8 "$old/bench.py" --threads 4 --out "$out/baseline"
python -B -X utf8 "$new/bench.py" --verify "$out/group_b"
python -B -X utf8 "$old/bench.py" --verify "$out/baseline"
python -B -X utf8 docs/reports/muc_26_6_25/verify_report.py "$out/group_b" "$out/baseline"
```

Để truy vết một số liệu, chọn đúng dòng trong comparison.csv, mở tệp CSV theo thư mục, model và px, chẳng hạn [YOLOv8n ở 640](group_b/B_v8n_640.csv). Chia total_ns cho 1.000.000 để nhận thời gian ms. Dùng [JSON tương ứng](group_b/B_v8n_640.json) để đối chiếu từng vòng. Các tệp complete.json của từng gói ghi băm của các tệp đo. Thời gian có thể dao động ở phiên chạy khác.
