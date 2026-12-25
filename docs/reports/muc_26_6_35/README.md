# 26.6.35 · Lựa chọn YOLO11n cho bản thử nghiệm và kế hoạch đo trên Raspberry Pi 4

**Mô hình hiện được chọn cho đồ án là YOLO11n (B_11n)**, huấn luyện trên v15_1_final tại 960 px, checkpoint tốt nhất ở [epoch 75/100](../muc_26_6_29/group_b/training.csv). Bản ONNX dùng kích thước cơ sở 640 px và xác nhận 960 px. Quyết định này dành cho giai đoạn phát triển. Hệ thống đang chạy vẫn dùng trọng số cũ.

[Gói YOLO11n hiện chọn](B_11n_v15_1_final.zip) · [Quyết định và SHA-256](selection.json) · [Bảng xếp hạng](ranking.csv) · [Bảng ảnh và CPU](detectors.csv) · [Kiểm chứng](verification.txt)

## Nhận xét và lựa chọn mô hình cho Chương 4

Trên sáu video mô phỏng có nhãn, YOLO11n và YOLOv8n cùng đạt F1 93,83% ở cả hai nhịp xử lý. Theo quy tắc xếp hạng xác lập trước thí nghiệm, YOLOv8n đứng đầu nhờ phát hiện đúng 78/127 biển nhỏ trên tập xác thực ở 640 px, nhiều hơn YOLO11n một biển. Chênh lệch này chưa đủ để kết luận mô hình nào phù hợp hơn với thiết bị đích.

Sau khi đối chiếu kết quả, đồ án chọn YOLO11n cho bản thử nghiệm vì mô hình giữ được F1 video tương đương và có độ trễ thấp hơn trên máy phát triển. Với CPU Intel Core i5-10300H, độ trễ P95 của bộ phát hiện YOLO11n ở 640 và 960 px lần lượt là 51,88 ms và 133,31 ms, so với 54,48 ms và 142,08 ms của YOLOv8n. Tệp ONNX của YOLO11n nhỏ hơn (9,94 so với 11,53 MiB), song bộ nhớ đỉnh lấy mẫu cao hơn lần lượt 16,0 và 25,2 MiB. Đây là quyết định kỹ thuật sau thí nghiệm. Bảng xếp hạng ban đầu được giữ nguyên.

**Cần đo trực tiếp trên Raspberry Pi 4 trước khi chốt mô hình triển khai.** Máy phát triển dùng CPU x86-64, còn thiết bị đích dự kiến chạy ARM64. Hiệu năng suy luận, mức sử dụng bộ nhớ và khả năng duy trì tốc độ khi thiết bị nóng lên có thể khác nhau. Dữ liệu hiện tại chưa xác nhận YOLO11n nhanh hơn YOLOv8n trên Pi 4.

### Cách kiểm chứng trên thiết bị đích

Đo đối chứng ít nhất YOLO11n và YOLOv8n trên cùng một Pi 4, với cùng nguồn điện, tản nhiệt, phiên bản ONNX Runtime, số luồng, video, ROI và cấu hình 640/960. Tách thời gian suy luận khỏi độ trễ toàn hệ thống từ nhận khung hình đến ghi hồ sơ. Khi chạy kéo dài, ghi nhịp xử lý thực tế, P95, số lượt bỏ lỡ, RSS đỉnh, nhiệt độ và tình trạng giảm xung. Đối chiếu lại TP, FP, FN và hồ sơ trùng trên cùng các cảnh. Ưu tiên mô hình duy trì được nhịp mục tiêu 2 Hz và chất lượng cảnh báo trong giới hạn tài nguyên của thiết bị. Nếu cả hai cùng đạt, so sánh độ trễ và mức sử dụng tài nguyên khi máy đã nóng. Chưa có số đo Pi 4 ở thời điểm lập báo cáo.

## Xếp hạng thực nghiệm theo tiêu chí ban đầu

Áp dụng thứ tự tiêu chí đã định tại [26.6.27](../muc_26_6_27/README.md) trong phạm vi bốn YOLO nhóm B có đủ kết quả. Trước hết loại ứng viên phát cảnh báo trong vùng xe tải S03 ở một trong hai nhịp hoặc không lưu được hồ sơ đúng nào ở 2 Hz. Cả bốn ứng viên đều qua. Ưu tiên F1 theo nhãn ở 2 Hz, khi hòa so Recall biển nhỏ trên valid 640, sau đó mới xét AP50–95 ở 640. Không dùng FPS laptop để phá hòa.

[Kiểm toán các lượt huấn luyện](../muc_26_6_29/group_b/audit.json) ghi thiếu A_ssdlite và A_26n ở 320 px. Hai lượt này chưa có kết quả huấn luyện hợp lệ cùng giao thức. Quyết định nhóm B không hoàn tất phép so sánh sáu lượt dự kiến và không chứng minh YOLO tốt hơn SSDLite. Công cụ chọn đủ sáu lượt ở mục 26.6.27 được giữ nguyên.

### Kết quả hệ thống trên video

[Đánh giá 26.6.30](../muc_26_6_30/summary.csv) dùng 6 video có 43 biển dương, 2 biển âm và 7 video kỹ thuật riêng. TP/FP/FN tính theo track đối chiếu với nhãn. F1 bằng 2TP / (2TP + FP + FN). Hai nhịp trên cùng video không được cộng lại.

| Hạng | Mô hình | TP / FP / FN ở 2 Hz | F1 2 Hz | F1 8 Hz | Hồ sơ đúng trên 6 clip ở 2 Hz | 7 clip kỹ thuật ở 2 Hz |
|---|---|---|---:|---:|---:|---:|
| 1 | YOLOv8n | 38 / 0 / 5 | 93,83% | 93,83% | 38 | 15/16 |
| 2 | YOLO11n | 38 / 0 / 5 | 93,83% | 93,83% | 38 | 15/16 |
| 3 | YOLO12n | 37 / 0 / 6 | 92,50% | 92,50% | 37 | 15/16 |
| 4 | YOLO26n | 36 / 1 / 7 | 90,00% | 90,00% | 36 | 14/16 |

YOLOv8n và YOLO11n đạt cùng Precision 100% và Recall 88,37% ở 2 Hz. Trong [sáu lần bỏ lần lượt một clip](sensitivity.csv), hai mô hình luôn bằng nhau về F1. Khi bỏ video 3, YOLO12n cũng hòa F1 và số biển nhỏ với YOLOv8n, nên phải dùng AP50–95. YOLOv8n đứng đầu bảng xếp hạng ở cả sáu lần. Hai mô hình dẫn đầu vẫn bỏ sót các biển khác nhau ở video 3 và 6. [Danh sách từng biển](../muc_26_6_30/group_b/gt.csv).

### Độ chính xác trên ảnh valid

[Điểm ONNX ở 640 px](../muc_26_6_29/group_b/valid.csv) được tính trên cùng 198 ảnh, 598 hộp và 17 ảnh âm. Có 127 biển nhỏ với cạnh ngắn dưới 16 px khi quy đổi cạnh dài ảnh về 640 px. Precision, Recall và F1 dùng ngưỡng tin cậy 0,25 và IoU ghép 0,50.

| Mô hình | Precision | Recall | F1 ảnh | mAP50 | mAP50–95 | Biển nhỏ |
|---|---:|---:|---:|---:|---:|---:|
| YOLOv8n | 78,33% | 81,61% | 79,93% | 83,63% | 55,49% | 78/127 |
| YOLO11n | 83,54% | 80,60% | 82,04% | 84,93% | 55,29% | 77/127 |
| YOLO12n | 75,27% | 82,94% | 78,92% | 85,06% | 54,96% | 78/127 |
| YOLO26n | 82,50% | 77,26% | 79,79% | 83,67% | 56,84% | 73/127 |

**Tiêu chí quyết định là một biển nhỏ**, tương ứng 61,42% so với 60,63% giữa YOLOv8n và YOLO11n. Khoảng cách 0,79 điểm phần trăm chưa đủ để khẳng định ưu thế thống kê. YOLO11n có F1 ảnh cao nhất và tại 960 px bắt được 99 biển nhỏ so với 96 của YOLOv8n. Kích thước 640 được chọn làm tiêu chí từ trước. Trong lượt 2 Hz, YOLOv8n dùng 640 ở 253/256 bước và 960 ở 3 bước. YOLO26n dẫn đầu mAP50–95 ảnh ở 640 nhưng có F1 video thấp nhất nhóm.

### Hiệu năng trên CPU

[Phép đo 26.6.31](../muc_26_6_31/results.md) dùng Intel Core i5-10300H, Windows, ONNX Runtime 1.30.0, 4 luồng, 20 lần làm nóng và 594 mẫu đo cho mỗi cấu hình. FPS bao gồm tiền xử lý, suy luận và hậu xử lý detector. RSS là đỉnh lấy mẫu của tiến trình đo.

| Mô hình | FPS 640 / 960 | P95 640 / 960 (ms) | RSS 640 / 960 (MiB) | ONNX (MiB) |
|---|---:|---:|---:|---:|
| YOLOv8n | 22,82 / 8,40 | 54,48 / 142,08 | 370,3 / 403,4 | 11,53 |
| YOLO11n | 23,79 / 8,93 | 51,88 / 133,31 | 386,3 / 428,6 | 9,94 |
| YOLO12n | 17,87 / 5,94 | 67,88 / 199,74 | 382,6 / 504,0 | 9,94 |
| YOLO26n | 24,67 / 10,09 | 58,29 / 127,64 | 377,0 / 425,6 | 9,17 |

YOLOv8n có RSS đỉnh mẫu thấp nhất ở cả hai cỡ, đồng thời tệp ONNX lớn nhất. YOLO11n nhanh hơn và có tệp nhỏ hơn. Chưa có số đo tốc độ toàn hệ thống, nhiệt độ hay độ ổn định dài hạn cho bản này trên Pi 4. Nhịp 2 Hz là lịch lấy mẫu video.

### Giới hạn cần nêu khi bảo vệ

- [YOLO26n cũ](../muc_26_6_31/video.csv) đạt 40 TP, 1 FP, 3 FN, F1 95,24% ở 2 Hz. Bản này là mốc vận hành riêng vì được huấn luyện với bộ dữ liệu khác. [Truy nguồn 26.6.32](../muc_26_6_32/README.md) phát hiện 149/198 ảnh valid v15_1_final trùng byte với ảnh train v13_clean. Sự trùng lặp này ảnh hưởng phép so sánh ảnh, chưa chứng minh rò rỉ trên video.
- 13 clip đều do AI tạo, đã được dùng trong quá trình phát triển. Kết quả phản ánh những tình huống đã đo. Chưa thể suy ra tỷ lệ báo giả ngoài đường. Tập test ảnh không được dùng để chọn mô hình.
- Giữ riêng gói đã chọn trước khi tối ưu để đối chiếu về sau. Tệp models/best.onnx hiện tại vẫn là mốc cũ. Gói ZIP nằm trên máy và thuộc quy tắc bỏ qua tệp ZIP của Git.

## Kiểm chứng và tái lập

[Chương trình chọn](select35.py) kiểm tra giao thức, mã băm ZIP nguồn và hai trọng số, đối chiếu kết quả theo nhãn, ghi hồ sơ, bảng valid và số liệu CPU từ 4.752 mẫu. [Chương trình kiểm tra](verify35.py) kiểm tra lại nguồn và chạy thử ONNX từ ZIP trên một ảnh valid ở cả hai cỡ. [Danh sách mã băm đầu vào](sources.json). Không có lượt huấn luyện hay đo lại toàn bộ video ở bước này.

Từ gốc dự án, dùng môi trường đo 26.6.30. Lệnh đầu tạo lại bảng và gói ZIP, cần giữ bốn ZIP huấn luyện tại vị trí đã kiểm toán. Lệnh thứ hai kiểm tra gói đã tạo trên máy đo.

```powershell
python -B -X utf8 docs/reports/muc_26_6_35/select35.py
python -B -X utf8 docs/reports/muc_26_6_35/verify35.py
```
