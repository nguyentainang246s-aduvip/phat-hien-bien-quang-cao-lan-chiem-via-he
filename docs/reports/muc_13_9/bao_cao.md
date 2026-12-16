# Mục 13.9 — Kiểm chứng bản ONNX đang chạy

**Giữ `models/best.onnx` cho bản trình diễn.** Không thấy mất phát hiện do chuyển đổi định dạng ở các ngưỡng đã kiểm tra khi hai mô hình dùng cùng đầu phát hiện. Bản PyTorch mặc định dùng đầu khác và tìm được nhiều biển hơn trên toàn tập. Trong ứng dụng ở 960 px, hai bản mặc định cùng phát hiện đúng 216/264 biển nhỏ, ONNX mất trung bình 58,53 ms suy luận mỗi ảnh so với 91,43 ms của PyTorch. Chưa có căn cứ xuất lại ONNX hoặc huấn luyện lại chỉ từ phép so sánh này.

[SỐ LIỆU THỰC NGHIỆM: [validation.json](validation.json), [comparison.json](comparison.json), [runtime.json](runtime.json)]

## 1. Ba lượt đo để tách ảnh hưởng của cách xuất mô hình

[ĐÃ XÁC MINH TRONG CODE: src/utils/config_loader.py:148–164,205–247, configs/settings.yaml:17–27, docs/reports/muc_13_9/measure.py:38–114] Hệ thống ưu tiên ONNX. Kiểm tra bằng `onnx.checker` và ONNX Runtime trên CPU. Đồ thị opset 18 nhận tensor float32 với chiều cao, chiều rộng và batch động. Đầu ra có dạng `[batch, 300, 6]`, một lớp, không có nút `NonMaxSuppression`. Bản xuất ghi `end2end=True`, `nms=False`.

[ĐÃ XÁC MINH TRONG CODE: ultralytics/engine/validator.py:184–204, ultralytics/nn/backends/pytorch.py:57–62, ultralytics/models/yolo/detect/val.py:130–136,165–175 (8.4.152)] Bản PyTorch mặc định chạy đầu phát hiện dùng NMS bên ngoài. Đặt `nms=False` khi nạp một bản PyTorch riêng chọn đầu end-to-end của YOLO26. Phép so PyTorch mặc định với ONNX bao gồm cả thay đổi đầu phát hiện. Để đo riêng phần chuyển đổi, dùng PyTorch end-to-end làm đối chứng.

[SỐ LIỆU THỰC NGHIỆM: validation.json] Cùng 257 ảnh và 704 nhãn của `v13_7/valid`, gồm 264 biển nhỏ. Ở mỗi cỡ, mã băm của các tensor đầu vào trùng nhau giữa ba lượt validation. Cả bảy tệp dự đoán và phân tích PyTorch mặc định trùng SHA-256 với mục 13.8. Thư mục tạm chỉ chứa bản sao valid và YAML. Đã đối chiếu mã băm trọng số, cấu hình và 514 tệp valid trước và sau. Không đọc ảnh hoặc nhãn test.

### Kết quả chuẩn Ultralytics

| Đầu phát hiện | Cỡ | Precision | Recall | mAP50 | mAP50–95 |
|---|---:|---:|---:|---:|---:|
| PyTorch mặc định | 640 | 90,64% | 84,38% | 90,19% | 59,51% |
| PyTorch end-to-end | 640 | 91,18% | 80,81% | 88,34% | 58,23% |
| ONNX | 640 | 91,18% | 80,81% | 88,34% | 58,23% |
| PyTorch mặc định | 960 | 92,03% | 85,80% | 91,80% | 64,28% |
| PyTorch end-to-end | 960 | 88,66% | 83,95% | 90,31% | 62,76% |
| ONNX | 960 | 88,66% | 83,95% | 90,31% | 62,76% |

[SỐ LIỆU THỰC NGHIỆM: validation.json] So với PyTorch mặc định, mAP50–95 của ONNX thấp hơn 1,29 và 1,52 điểm phần trăm. So với PyTorch end-to-end, chênh lệch chỉ 0 và khoảng 0,00015 điểm phần trăm. Validation dùng CPU, batch 1, ảnh chữ nhật, điểm thu thập 0,001, tham số IoU của Ultralytics 0,70 và tối đa 300 hộp. Precision và Recall trong bảng do thư viện chọn ở đỉnh F1 làm mượt của mỗi lượt.

## 2. Kiểm tra từng biển ở cùng điểm 0,22

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_13_8/analyze.py:29–67, docs/reports/muc_13_9/compare.py:36–97, src/evaluation/scoring.py:27–37] Xét dự đoán theo điểm giảm dần, ghép một–một với nhãn chưa dùng có IoU cao nhất, yêu cầu IoU ≥ 0,50. Nhóm nhỏ có diện tích quy đổi dưới 1.024 px² khi đưa cạnh dài ảnh về 640 px. Tính lại từng hộp bằng hàm IoU của dự án và kiểm tra với kết quả mục 13.8.

[SỐ LIỆU THỰC NGHIỆM: comparison.json, [small.csv](small.csv)] Với đầu vào validation, PyTorch mặc định phát hiện 203 và 219 biển nhỏ ở 640 và 960 px. ONNX và PyTorch end-to-end cùng đạt 194 và 218. Đổi sang cách chạy của ứng dụng cho các số dưới đây.

### Hộp ngay trước ByteTrack trong ObjectTracker

| Mô hình | Cỡ | Đúng / dư / sót | Precision | Recall | Biển nhỏ đúng | Hộp dư trùng nhãn đã ghép |
|---|---:|---:|---:|---:|---:|---:|
| PyTorch mặc định | 640 | 598 / 67 / 106 | 89,92% | 84,94% | 201/264 | 0 |
| ONNX | 640 | 582 / 98 / 122 | 85,59% | 82,67% | 194/264 | 40 |
| PyTorch mặc định | 960 | 619 / 92 / 85 | 87,06% | 87,93% | 216/264 | 0 |
| ONNX | 960 | 604 / 123 / 100 | 83,08% | 85,80% | 216/264 | 40 |

[SỐ LIỆU THỰC NGHIỆM: comparison.json] Tại 640 px, 193 biển nhỏ được cả hai bản phát hiện, 8 chỉ thấy bằng PyTorch và 1 chỉ thấy bằng ONNX. Tại 960 px, hai bên tìm đúng cùng 216 biển nhỏ. Trên toàn bộ 704 nhãn, ONNX vẫn ít hơn 15 hộp đúng ở 960 px. Trong 123 hộp dư của ONNX, 40 có IoU ≥ 0,50 với nhãn đã ghép cho hộp có điểm cao hơn. Còn 83 hộp cần xem riêng nếu đánh giá báo giả.

[ĐÃ XÁC MINH TRONG CODE: src/tracking/tracker.py:304–352,378–395,454–463, docs/reports/muc_13_9/runtime.py:28–65,75–118] Mỗi ảnh đi qua `ObjectTracker.track` với cấu hình hiện tại, cỡ được chỉ định riêng, không cắt ROI. Đặt lại lịch sử trước mỗi ảnh. Thu hộp ở callback trước khi ByteTrack cập nhật ID, với điểm đầu vào 0,08 và tham số IoU 0,50. Ngưỡng 0,22 dùng để đối chiếu sau khi thu. Ứng dụng còn khử hộp trùng và xét vùng, thời gian. Không quy số hộp dư thành số cảnh báo sai.

### Đối chứng xuất ONNX

[SỐ LIỆU THỰC NGHIỆM: comparison.json] Ghép thêm trực tiếp hai tập dự đoán end-to-end theo IoU, kể cả hộp không ghép với nhãn. Ở 0,08, 0,22 và 0,45, mọi hộp đều có đối ứng ở cả validation và ứng dụng. Riêng ngưỡng 0,22 trong ứng dụng có 680 cặp ở 640 px và 727 cặp ở 960 px. Sai lệch tọa độ lớn nhất dưới 0,0004 px và chênh lệch điểm dưới 0,000025. Không nhãn nào đổi trạng thái đúng hoặc sót giữa hai bản end-to-end. Mức tương đương này chỉ áp dụng trong phạm vi đã đo.

## 3. Vì sao danh sách biển nhỏ bị sót thay đổi?

[SỐ LIỆU THỰC NGHIỆM: small.csv, comparison.json] Mục 13.8 ghi 37 hộp nhỏ trượt cả hai cỡ trên PyTorch mặc định. ONNX validation trượt 39 hộp, gồm toàn bộ 37 hộp cũ. ONNX trong ứng dụng cũng trượt 39 hộp nhưng chỉ 34 trùng danh sách cũ. Ba mã **M31, M32, M33** được tìm lại ở 960 px, đồng thời có 5 hộp khác bị sót. Dùng tên ảnh và số dòng để đối chiếu. Các bản lật hoặc cùng cảnh có thể lặp lại.

[SỐ LIỆU THỰC NGHIỆM: validation.json, runtime.json, [preprocess.json](preprocess.json)] 229 ảnh có kích thước tensor phổ biến 384 × 672 và 576 × 992 khi validation, so với 384 × 640 và 544 × 960 trong ứng dụng. Cả ba mô hình nhận tensor giống hệt nhau trong từng cách chạy và cỡ. So giữa hai cách chạy còn khác cách co ảnh, đệm biên, quy đổi tọa độ và tham số lọc.

[ĐÃ XÁC MINH TRONG CODE: src/tracking/tracker.py:179–196, docs/reports/muc_13_9/preprocess.py:9–39] 38 ảnh có tổng 94 nhãn kích hoạt CLAHE. Chạy lại riêng các ảnh này với CLAHE tắt trên một đối tượng thử trong RAM. Các ảnh còn lại giữ nguyên dự đoán.

[SỐ LIỆU THỰC NGHIỆM: preprocess.json] Ở 640 px, bật CLAHE làm mất 2 hộp đúng và tìm lại 1 hộp. Ở 960 px, mất 2 và tìm lại 2. Mẫu này chưa đủ để kết luận CLAHE luôn có lợi hoặc nên tắt. Không quy toàn bộ thay đổi giữa validation và ứng dụng cho CLAHE.

## 4. Tọa độ và chân biển

[SỐ LIỆU THỰC NGHIỆM: [feet.csv](feet.csv), comparison.json] Trong ứng dụng, cả 8 nhãn sửa ở mục 13.7 đều được cả hai bản mặc định tìm thấy ở mỗi cỡ. Mỗi bản có 6/8 hộp lệch đáy không quá 15 px. Hai mã 095 và 096 cùng cảnh vẫn bị ONNX hụt khoảng 19–20 px. Ở 960 px, trên toàn bộ 216 biển nhỏ cùng phát hiện, 161 hộp ONNX và 156 hộp PyTorch có đáy lệch không quá 10% chiều cao nhãn.

| So hai bản mặc định trong ứng dụng | 640 px | 960 px |
|---|---:|---:|
| Số nhãn cùng phát hiện | 580 | 603 |
| Trung vị khoảng cách hai đáy | 0,64 px | 0,57 px |
| Khoảng cách hai đáy lớn nhất | 33,89 px | 35,09 px |
| Số cặp lệch trên 15 px | 2 | 4 |

[ĐÃ XÁC MINH TRONG CODE: src/violation/checker.py:65–86, configs/settings.yaml:36–39] Sai số đáy so với nhãn và khoảng cách hai đáy dự đoán là hai phép đo riêng. Mốc 10% dùng cho phân tích. Dung sai 15 px của ứng dụng liên quan tới khoảng cách từ điểm đáy đến ROI. Chưa suy ra thay đổi quyết định lấn chiếm từ các ảnh này.

## 5. Thời gian suy luận CPU

| Mô hình | Cỡ | Trung bình | Trung vị | P95 | Ảnh/giây suy luận |
|---|---:|---:|---:|---:|---:|
| PyTorch mặc định | 640 | 56,48 ms | 53,41 ms | 88,59 ms | 17,71 |
| PyTorch end-to-end | 640 | 50,97 ms | 45,81 ms | 79,34 ms | 19,62 |
| ONNX | 640 | **24,77 ms** | 23,77 ms | 36,90 ms | **40,37** |
| PyTorch mặc định | 960 | 91,43 ms | 86,39 ms | 130,37 ms | 10,94 |
| PyTorch end-to-end | 960 | 82,55 ms | 78,85 ms | 123,45 ms | 12,11 |
| ONNX | 960 | **58,53 ms** | 53,45 ms | 86,96 ms | **17,08** |

[SỐ LIỆU THỰC NGHIỆM: runtime.json] Intel Core i5-10300H, PyTorch 7 luồng, ONNX Runtime CPUExecutionProvider tự chọn số luồng. Mỗi bản khởi động 5 ảnh ở mỗi cỡ, sau đó đo 257 ảnh, luân phiên thứ tự ba bản theo ảnh. Lấy trường `speed["inference"]`, tính ảnh/giây bằng 1.000 chia thời gian trung bình tính bằng ms. ONNX đạt tốc độ suy luận gấp 2,28 và 1,56 lần PyTorch mặc định trên máy này.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Đây là một lượt đo CPU với cấu hình luồng của từng thư viện. Không bao gồm giải mã, CLAHE, letterbox, hậu xử lý, bám vết hay ghi ảnh. Không dùng làm FPS toàn hệ thống, số đo Pi 4 hoặc kết luận về camera thực địa. Tốc độ có thể thay đổi theo tải và nhiệt độ. Nếu tiếp tục rà biển nhỏ, ưu tiên danh sách `runtime_onnx = miss` trong `small.csv`.

## 6. Tái lập

Chạy từ thư mục gốc bằng Python có các thư viện ghi trong `validation.json` và phụ thuộc dự án. Giữ kiểm tra `assert` hoạt động. Các lệnh dùng lại công cụ chấm nhãn mục 13.8. Lưu kết quả vào thư mục riêng.

```powershell
python docs/reports/muc_13_9/measure.py --out artifacts/runs/muc_13_9
python docs/reports/muc_13_9/runtime.py --out artifacts/runs/muc_13_9
python docs/reports/muc_13_9/compare.py --out artifacts/runs/muc_13_9
python docs/reports/muc_13_9/preprocess.py --out artifacts/runs/muc_13_9
python -m pytest -q docs/reports/muc_13_9/test_comparison.py tests/test_evaluation_scoring.py tests/test_tracking_identity.py tests/test_enhancements_pipeline.py tests/test_roi_crop.py tests/test_tracker.py
```

[SỐ LIỆU THỰC NGHIỆM: [pytest.txt](pytest.txt)] 94 kiểm thử liên quan đạt, gồm 6 kiểm thử mới cho thứ tự hộp, hộp trùng, ghép cặp, ngưỡng, nhận dạng cùng số lượng nhưng khác đối tượng và khoảng cách đáy. Kết quả chi tiết `paired.csv` có 2.816 dòng ứng với 704 nhãn × 2 kích thước × 2 cách chạy. Mỗi dòng chứa ba chế độ. Trong `comparison.json`, `only_left` thuộc bản nêu ở khóa so sánh, `only_right` thuộc ONNX trong mục `versus_onnx`.
