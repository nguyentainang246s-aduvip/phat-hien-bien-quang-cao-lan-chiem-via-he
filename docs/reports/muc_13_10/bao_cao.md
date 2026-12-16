# Mục 13.10 — Vì sao ONNX bỏ sót 39 biển nhỏ?

**Giữ cấu hình 640 px, xác nhận định kỳ ở 960 px và ngưỡng kích hoạt 0,22.** Chia ảnh thành hai phần tìm lại được nhiều ca nhất trong nhóm khó, nhưng làm mất 14 biển nhỏ mà toàn khung 960 px đã thấy. Hạ điểm xuống 0,20 chỉ tìm lại một trong 39 ca. Chưa có phương án đủ thuyết phục để thay đổi bản trình diễn.

[SỐ LIỆU THỰC NGHIỆM: [summary.json](summary.json), [đối chiếu 39 nhãn](cases.csv), [thời gian hai phần ảnh](tiles_timing.json)]

## 1. Xác định đúng nhóm cần rà

[SỐ LIỆU THỰC NGHIỆM: [danh sách 13.9](../muc_13_9/small.csv), [measurements.json](measurements.json)] Có 39 **dòng nhãn** trên 29 ảnh cùng trượt ở cả 640 và 960 px. Tên ảnh có 17 tiền tố trước `.rf.`, gồm cả ảnh lặp và lật ngang. Chưa xác định số cảnh độc lập. Giữ 34 mã M của mục 13.8 và 5 mã N của mục 13.9. M31, M32, M33 đã được tìm lại ở 960 px trong ứng dụng nên không thuộc nhóm này.

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_13_10/experiment.py:20–46,49–90, docs/reports/muc_13_10/audit_cases.py:27–100, docs/reports/muc_13_8/analyze.py:29–67] Chạy `best.onnx` trên 257 ảnh valid, 704 hộp, gồm 264 hộp nhỏ có diện tích dưới 1.024 px² sau khi quy cạnh dài ảnh về 640 px. Dùng cùng cách tiền xử lý thiếu sáng của ứng dụng, toàn khung, thu điểm từ 0,001 để xem cả ứng viên rất yếu. Mã băm hộp trên 0,08 của hai lượt gốc khớp mục 13.9. Ghép một–một theo điểm giảm dần ở IoU ≥ 0,50. Chỉ dùng nhãn khi chấm. Không lấy vị trí nhãn để cắt ảnh.

| Điều kiện khiến hộp không được ghép ở cả hai cỡ ban đầu | Số nhãn | Ví dụ |
|---|---:|---|
| Có hộp đủ IoU, điểm tốt nhất dưới 0,08 | 23 | M03 ở 960 px đạt IoU 0,722 nhưng điểm chỉ 0,011. |
| Có hộp đủ IoU, điểm tốt nhất từ 0,08 đến dưới 0,22 | 5 | M09, M37, N03, N04, N05. Riêng M09 có điểm tốt hơn ở 640 px. |
| Có hộp giao nhưng IoU tốt nhất dưới 0,50 | 9 | M05 ở 960 px có điểm 0,767 nhưng IoU 0,350. Hạ điểm không sửa được vị trí này. |
| Không có hộp giao ở sàn thu thập 0,001 | 2 | M07 và M08 là hai ảnh gần giống nhau của biển xiên dưới mái che. |

[SỐ LIỆU THỰC NGHIỆM: cases.csv, summary.json] Trong 39 nhãn, 23 có diện tích quy đổi dưới 256 px². Đây là thống kê kích thước riêng. Không đồng nhất nhóm này với 23 trường hợp có điểm dưới 0,08.

[SỐ LIỆU THỰC NGHIỆM: [quan sát trên ảnh](observations.csv), cases.csv] Đã xem từng nhãn. M01–M06 nằm trong cụm biển sát nhau. M24–M27 có thân cây chắn giữa các vùng sáng. M34–M35 bị cột và biển khác che. N03–N05 có ít chi tiết trong vùng sáng mạnh. Cần rà quy tắc tách các phần bị che nếu bổ sung dữ liệu sau này. Giữ nguyên toàn bộ nhãn trong phép đo.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Bốn nhóm trên giải thích điều kiện trượt trong phép ghép. Dấu hiệu quan sát được trên ảnh chưa chứng minh nguyên nhân trong quá trình học. Hộp dự đoán có thể bao cả cụm hoặc thuộc về biển khác.

## 2. Thử các cách cải thiện trên toàn bộ 257 ảnh

[SỐ LIỆU THỰC NGHIỆM: summary.json] Cột “Tìm lại” chỉ xét 39 ca khó. Cột “Thêm / mất” xét cả 264 nhãn nhỏ so với cùng một mốc 960 px ở 0,22. Hộp dư tính trên mọi cỡ trước ByteTrack. “Đủ đáy” yêu cầu vừa ghép đúng vừa lệch đáy không quá 10% chiều cao nhãn, tính trên toàn bộ 264 nhãn nhỏ.

| Phương án | Tìm lại / 39 | Nhỏ đúng / 264 | Thêm / mất | Nhỏ đủ đáy | Đúng / 704 | Hộp dư |
|---|---:|---:|---:|---:|---:|---:|
| 640 px · 0,22 | 0 | 194 | 9 / 31 | 119 | 582 | 98 |
| **960 px · 0,22** | **0** | **216** | **0 / 0** | **161** | **604** | **123** |
| Làm nét 960 px · 0,22 | 0 | 210 | 0 / 6 | 143 | 596 | 110 |
| 1280 px · 0,22 | 5 | 202 | 8 / 22 | 140 | 594 | 115 |
| Hai phần × 640 px · 0,22 | 7 | 212 | 10 / 14 | 149 | 604 | 121 |
| 960 px · 0,20 | 1 | 218 | 2 / 0 | 161 | 607 | 125 |
| 960 px · 0,16 | 1 | 219 | 3 / 0 | 162 | 614 | 139 |
| 960 px · 0,08 | 4 | 225 | 9 / 0 | 165 | 627 | 205 |

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_13_10/experiment.py:20–35, docs/reports/muc_13_10/tiles.py:10–46] Làm nét nhẹ dùng 1,5 lần ảnh trừ 0,5 lần ảnh làm mờ Gaussian với sigma 1. Phép chia ảnh tạo hai phần dọc theo cạnh dài, chồng khoảng 12% chiều dài ảnh. Mỗi phần được xử lý ở 640 px, dịch hộp về ảnh gốc và giữ hộp có tâm thuộc nửa phụ trách. Không có đa giác vỉa hè cho từng ảnh valid. Phép chia này khác với cắt theo ROI của một camera cố định.

[SỐ LIỆU THỰC NGHIỆM: summary.json, cases.csv] 1280 px tìm lại M09, M20, M25, M27, N03. Chia ảnh tìm lại M09, M10, M11, M12, M20, M25, M27. Tổng cộng 8 mã riêng biệt khi xem cả hai thí nghiệm. Không cộng hai kết quả thành hiệu năng của một cấu hình. Ở M09, chia ảnh đạt IoU 0,542 nhưng hụt đáy 15,84 px, khoảng 31% chiều cao nhãn. Trong 7 ca tìm lại nhờ chia ảnh, chỉ M20, M25 và M27 đạt mốc lệch đáy 10%.

[SỐ LIỆU THỰC NGHIỆM: summary.json] Giả sử vẫn giữ lượt 640 px, thay riêng 960 px bằng hai phần sẽ tìm lại 7 nhãn và mất 8 nhãn mà chỉ lượt 960 px thấy. Thay bằng 1280 px tìm lại 5 và mất 7. Đây là phép hợp các tập nhãn đúng trên ảnh tĩnh. Kết quả chưa bao gồm lịch quét, điều kiện thời gian hoặc cảnh báo.

[ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:65–67,83–86,94–97, configs/bytetrack_custom.yaml:7–9, src/tracking/tracker.py:198–214,242–254,324–336, ultralytics/trackers/byte_tracker.py:316–317,480] Hệ thống dùng 0,08 cho duy trì vết và 0,22 để kích hoạt. ByteTrack còn có ngưỡng cao và khởi tạo 0,20. Ngoài ROI có sàn riêng 0,45. Các hàng 0,20, 0,16 và 0,08 chỉ chấm lại trên hộp thô 960 px. Hạ một giá trị trong YAML không đảm bảo tạo được vết mới.

[SỐ LIỆU THỰC NGHIỆM: cases.csv, summary.json] Ở 0,20, N03 có điểm 0,2003 và IoU 0,803. Trên toàn tập, thêm hai biển nhỏ nhưng số biển nhỏ đủ đáy vẫn giữ ở 161 và hộp dư tăng hai. Hạ đến 0,08 làm hộp dư tăng thêm 82 so với mốc 0,22. Chưa có số liệu chứng minh thay đổi ngưỡng mang lại thêm cảnh báo đúng.

## 3. Chi phí CPU

[SỐ LIỆU THỰC NGHIỆM: measurements.json, tiles_timing.json] Đo trên Intel Core i5-10300H, ONNX Runtime CPU, batch 1. Khởi động mỗi phương án bằng 5 ảnh rồi luân phiên thứ tự trên 257 ảnh. Cột thời gian xử lý tính từ lúc bắt đầu tiền xử lý đến khi nhận kết quả, gồm ghép tọa độ với hai phần ảnh. Loại thời gian đọc tệp, hiển thị, ByteTrack và lưu chứng cứ. Phép chia ảnh có lượt đối chứng 960 px riêng do thời gian CPU thay đổi theo tải.

| Lượt | Phương án | Suy luận trung bình | Xử lý trung bình | P95 xử lý |
|---|---|---:|---:|---:|
| A | 640 px | 29,50 ms | 55,08 ms | 106,32 ms |
| A | 960 px | 63,65 ms | 93,27 ms | 154,36 ms |
| A | Làm nét 960 px | 64,24 ms | 99,04 ms | 167,75 ms |
| A | 1280 px | 119,64 ms | 156,80 ms | 284,06 ms |
| B | 960 px đối chứng | 56,77 ms | 83,07 ms | 122,12 ms |
| B | Hai phần × 640 px | 78,35 ms | 122,23 ms | 161,23 ms |

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Trên máy thử, thời gian xử lý tăng khoảng 68% khi lên 1280 px và 47% khi chia ảnh so với đối chứng cùng lượt. Chưa đo trên Pi 4, camera thực địa hoặc theo thời gian chạy dài. Các ảnh valid đã được xem khi chọn cách thử, nên đây là kết quả khảo sát. Chưa đánh giá lại trên test và chưa thay trọng số hay cấu hình.

## 4. Tái lập và kiểm tra

Chạy ở thư mục gốc trong môi trường dự án. Có thể thêm `--previous` cùng đường dẫn đến thư mục đã giải nén của mục 13.9 ở lệnh đầu để kiểm tra băm hộp thô. Khi bỏ tùy chọn này, công cụ vẫn đối chiếu số hộp và danh sách mã với kết quả 13.9 trong dự án.

```powershell
python docs/reports/muc_13_10/experiment.py --out artifacts/runs/muc_13_10
python docs/reports/muc_13_10/tiles.py --out artifacts/runs/muc_13_10
python docs/reports/muc_13_10/audit_cases.py --out artifacts/runs/muc_13_10
python docs/reports/muc_13_10/verify.py --out artifacts/runs/muc_13_10
python docs/reports/muc_13_10/build_review.py --out artifacts/runs/muc_13_10
python -m pytest -q docs/reports/muc_13_10/test_misses.py docs/reports/muc_13_9/test_comparison.py tests/test_evaluation_scoring.py tests/test_tracking_identity.py tests/test_enhancements_pipeline.py tests/test_roi_crop.py tests/test_tracker.py
```

[SỐ LIỆU THỰC NGHIỆM: [checks.json](checks.json), [pytest.txt](pytest.txt)] Kiểm tra chéo 8 cấu hình × 704 nhãn bằng `compute_box_iou` của dự án. Lượt đối chứng 960 px cho cùng tập nhãn đúng. 103 kiểm thử liên quan đạt, gồm 9 trường hợp mới. Trang `Doi_chieu_13_10.html` mở ngoại tuyến, có ảnh gốc, hai ô chọn phương án và bộ lọc theo điều kiện trượt. Trang nhúng ảnh valid, dùng nội bộ.
