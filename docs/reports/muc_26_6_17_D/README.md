# Đối chứng D_26n sau huấn luyện · Kết quả của mục 26.6.17

[Mở đối chiếu ba mô hình trên máy đã đo](../../../artifacts/runs/report_26_6_17/D_bd6a53f7067b/index.html) · [Kết quả theo nhóm ảnh](images.csv) · [Từng video](clips.csv) · [Từng biển](objects.csv) · [Khác biệt về kết quả hoặc thời điểm](changes.csv)

**Khuyến nghị giữ Demo hiện tại, lưu D_26n làm ứng viên v14_final để kiểm chứng tiếp.** D có F1 cảnh báo cao nhất trong sáu video mô phỏng. Lợi thế phụ thuộc vào cảnh và một cảnh báo ngoài nhãn. Khả năng tìm biển nhỏ trên ảnh 960 còn thấp hơn Demo. Đây là phép đối chứng bổ sung trên laptop, chưa phải quyết định triển khai hoặc kết quả trên Raspberry Pi 4.

## Kiểm tra huấn luyện

[SỐ LIỆU THỰC NGHIỆM: [training.json](training.json), [parameters.csv](../muc_26_6_15/parameters.csv)] ZIP D_26n-20261223T170149Z-1-001.zip đã qua kiểm tra theo [giao thức](../muc_26_6_15/protocol_D.yaml). D dùng v14_final, kế thừa 111 trong 115 trường cấu hình từ v13_clean. Bốn trường thay đổi là data, project, name và save_dir. YOLO26n, AdamW, ảnh 960, batch thực 8 và nbs 64. Nhiều tham số giữa B và D khác nhau nên chưa thể quy thay đổi kết quả riêng cho nbs.

- Tesla T4 theo nhật ký. Hoàn tất 100 epoch, 1.677 bước cập nhật, 4.377,23 giây của phiên GPU, bộ nhớ CUDA cấp phát đỉnh 2,70 GiB. Không ghi nhận resume.
- Điểm mAP50–95 nội bộ cao nhất 62,336% ở epoch 86, cuối lượt 61,653%. Điểm nội bộ dùng chọn checkpoint. Bảng dưới dùng cùng một quy trình chấm ONNX cho cả ba mô hình.
- Đối chiếu dự đoán PT và ONNX trong ZIP ở cả hai cỡ cho chênh lệch AP và recall biển nhỏ bằng 0. Đã chạy lại ONNX cục bộ và đối chiếu với ZIP. Không chạy lại PT trên laptop. Mã băm ZIP, PT và ONNX trong training.json giúp nhận diện đúng tệp.

## Kết quả cảnh báo theo biển

[SỐ LIỆU THỰC NGHIỆM: [video.csv](video.csv), [objects.csv](objects.csv)] GT v1.1 có 43 biển dương và 2 biển âm. Sáu video AI dài 10 giây mỗi video, 24 FPS, suy luận 1/3 khung, toàn khung có kiểm tra ROI, 3 giây xác nhận. Mỗi mô hình dùng 458 lượt 640 và 22 lượt 960. Tính F1 bằng 2TP/(2TP + FP + FN). Các mốc giây tính từ đầu video.

| Mô hình | TP | FP | FN | Precision | Recall | F1 | Biển nhỏ dương | Trung vị / muộn nhất (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Demo | 40 | 1 | 3 | 97,56% | 93,02% | 95,24% | 8/9 | 3 / 3,5 |
| B_26n | 35 | 0 | 8 | 100,00% | 81,40% | 89,74% | 4/9 | 3 / 4,5 |
| D_26n | 40 | 0 | 3 | 100,00% | 93,02% | 96,39% | 9/9 | 3 / 7,125 |

D và Demo cùng bắt đúng 38 biển, mỗi bên bắt thêm hai biển riêng. D tìm lại V3_OBJ_16 và V3_OBJ_17 ở giây 3, mất V2_OBJ_9 và V6_OBJ_11. Cả ba mô hình bỏ sót V1_OBJ_6. Chênh lệch F1 giữa D và Demo trên sáu clip đến từ track 11 video 6 của Demo, tính FP theo quy ước vì không ghép được với GT. Cần phân biệt kết quả ghép nhãn này với kết luận vật thể thực tế. Tất cả đều giữ hai biển âm không phát cảnh báo.

### Kiểm tra độ nhạy

[SỐ LIỆU THỰC NGHIỆM: [sensitivity.csv](sensitivity.csv), [kiểm toán nguồn](../muc_26_6_18/README.md)] Video 2 và 3 có cảnh tương tự ảnh train, chưa đủ chứng cứ kết luận cùng nguồn. Tạm bỏ từng clip khi tổng hợp, giữ nguyên nhãn và báo cáo chính.

| Video dùng để chấm | Demo F1 | B F1 | D F1 |
|---|---:|---:|---:|
| Đủ 6 | 95,24% | 89,74% | 96,39% |
| Bỏ 2 | 94,59% | 88,24% | 97,30% |
| Bỏ 3 | 97,14% | 90,63% | 95,52% |
| Bỏ cả 2 và 3 | 96,67% | 88,89% | 96,55% |

Trên bốn clip còn lại, Demo có 29 TP, 1 FP, 1 FN và D có 28 TP, 0 FP, 2 FN. Cả hai phát hiện 7/7 biển nhỏ dương. Việc đảo thứ hạng khi bỏ video 3 cho thấy kết luận nhạy với mẫu. Sáu clip đã dùng khi phát triển. Chưa thể suy ra tỷ lệ báo sai theo camera/ngày hoặc độ chính xác ngoài phố.

### Tại sao D bỏ sót hoặc chậm xác nhận?

[SỐ LIỆU THỰC NGHIỆM: [gates.csv](gates.csv), [frames.csv](frames.csv)] Đã phát lại ba clip và kiểm tra vết suy luận trùng khớp 80/80 bước mỗi clip. Đối chiếu hộp trước bám vết với hộp GT xấp xỉ ở IoU ≥ 0,30 để chẩn đoán. Mỗi hàng bên dưới có 80 lần quan sát trong frames.csv.

| Biển | Quan sát và nguyên nhân gần nhất |
|---|---|
| V1_OBJ_6 · biển xanh phía sau | Chỉ 2/80 bước có hộp phù hợp trước bám vết. Không có hộp ByteTrack phù hợp, không tích lũy thời gian. |
| V2_OBJ_9 · biển đỏ cạnh ô tô trắng | Track 5 có 78 mẫu hợp lệ. Trong 54 lần đủ thời gian và mật độ, độ tin cậy trung bình cao nhất 39,45%, thấp hơn 40%. |
| V6_OBJ_11 · biển trắng trước cửa hàng | 0/80 bước có hộp phù hợp trước bám vết. Hạ ngưỡng xác nhận ở cuối pipeline không khắc phục được ca này. |
| V6_OBJ_4 · biển vàng cạnh cột | Track 23 đủ thời gian và mật độ lúc 4,5 giây, trung bình 37,48%. Đến 7,125 giây đạt 40,23% và phát cảnh báo. Demo xác nhận ở 3 giây. |

[SỐ LIỆU THỰC NGHIỆM: [scene03.csv](scene03.csv)] Cảnh ô tô gemini_generated_video_bb75d25e.mp4 được xem riêng, ngoài 6 clip GT. D và Demo mỗi bên xác nhận bốn biển đối chiếu ở khung 73, B xác nhận ba. D có 62/80 bước bám trực tiếp biển Sửa xe và 6 bước dùng vị trí dự đoán. Không có cảnh báo dư theo bốn mốc của cảnh. Kết quả này chưa loại trừ hộp nhận nhầm tức thời trên ô tô.

## Đo ONNX trên ảnh

[SỐ LIỆU THỰC NGHIỆM: [images.csv](images.csv)] 137 ảnh valid có 395 hộp. Nhóm 101 ảnh còn 270 hộp sau khi loại 36 ảnh liên hệ nguồn với train cũ theo [links.csv](../muc_26_6_13/links.csv). Đây là tập con chồng lấp. Không mở test. AP dùng COCOeval IoU 0,50–0,95, ngưỡng điểm 0,001 và maxDets 100. Đếm biển nhỏ ở điểm 0,25 và IoU 0,50, giữ cùng nhóm cạnh ngắn dưới 16 px quy về 640 khi đo cả hai cỡ.

| Mô hình | Cỡ | AP 137 | AP 101 | Biển nhỏ 137 | Biển nhỏ 101 | CPU p50 / p95 (ms) |
|---|---:|---:|---:|---:|---:|---:|
| Demo | 640 | 57,46% | 57,56% | 56/89 | 46/74 | 50,21 / 76,42 |
| B | 640 | 55,47% | 56,49% | 46/89 | 40/74 | 47,46 / 76,52 |
| D | 640 | 56,50% | 57,72% | 51/89 | 41/74 | 47,74 / 73,24 |
| Demo | 960 | 63,93% | 64,25% | 76/89 | 62/74 | 114,52 / 131,98 |
| B | 960 | 60,01% | 61,27% | 64/89 | 51/74 | 111,47 / 138,26 |
| D | 960 | 60,58% | 61,37% | 59/89 | 50/74 | 110,51 / 133,44 |

Ở 960, D tìm được ít hơn Demo 17 biển nhỏ trên 137 ảnh, ít hơn 12 trên 101 ảnh. Ở 640 trên tập con, AP của D nhỉnh hơn 0,16 điểm phần trăm nhưng vẫn tìm ít hơn 5 biển nhỏ. Kết quả 9/9 trên video đo cảnh báo sau nhiều lần quan sát, có phân bố cảnh và mẫu số khác bộ ảnh. Thời gian CPU đo trên 137 ảnh sau 20 lượt làm nóng, batch 1, 4 luồng nội bộ và 1 luồng liên toán tử, gồm letterbox, suy luận, giải mã hộp, loại thời gian đọc tệp. Không dùng số này làm FPS toàn hệ thống.

## Tái kiểm tra từ thư mục gốc

Giữ môi trường và dữ liệu của [26.6.17](../muc_26_6_17/README.md). Thư mục chạy có 599 tệp được kiểm mã băm, gồm 560 ảnh xem. Các tệp nặng và trang xem lưu cục bộ. Đã thử giao diện ba mô hình trên Edge, chuyển nhóm ảnh, xem video 6 và cảnh S03. Lệnh đầu dưới đây xác minh kết quả có sẵn. Để tạo lại từ ZIP trên máy khác, chạy compare17.py với --zip theo hướng dẫn 26.6.17 trước khi xác minh. Thời gian đo có thể thay đổi.

```powershell
$py = ".venv-demo/Scripts/python.exe"
$env:PYTHONPATH = (Resolve-Path "artifacts/runs/verify_26_4_local").Path
$folder = "artifacts/runs/report_26_6_17/D_bd6a53f7067b"
$zip = "$HOME/Downloads/D_26n-20261223T170149Z-1-001.zip"
$dest = "docs/reports/muc_26_6_17_D"
& $py -B -X utf8 "docs/reports/muc_26_6_17/verify17.py" $folder
& $py -B -X utf8 "$dest/analysis_D.py" $folder $zip
& $py -B -X utf8 "$dest/gates.py" $folder
```
