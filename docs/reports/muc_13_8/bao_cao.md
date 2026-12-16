# Mục 13.8 — Đo lại best.pt trên v13_7 trước khi quyết định huấn luyện

**Đề xuất giữ mô hình và ngưỡng hiện tại cho bản bảo vệ.** Ở 960 px, mô hình tìm thêm 16 biển nhỏ tính theo chênh lệch ròng, đồng thời có thêm 26 dự đoán không ghép được với nhãn trên toàn tập. Còn 37 biển nhỏ bị sót ở cả hai kích thước. Trong 8 nhãn chân biển đã sửa, hai bản của cùng một cảnh vẫn bị hụt khoảng 19–20 px. Chưa có mô hình huấn luyện trên `v13_7` để khẳng định việc sửa nhãn cải thiện phát hiện.

[SỐ LIỆU THỰC NGHIỆM: [analysis.json](analysis.json), [feet.csv](feet.csv), [small_misses.csv](small_misses.csv), [quyết định 13.7](../muc_13_7/decisions.csv)]

## 1. Mô hình và phép đo

Đánh giá một trọng số trên cùng **257 ảnh valid, 704 hộp, 17 ảnh không có nhãn đối tượng**. SHA-256 của `models/best.pt` trùng với `artifacts/experiments/model_comparison/results/yolo26n_960/weights/best.pt`. Đã sao chép riêng thư mục valid và cấu hình vào thư mục tạm, kiểm tra băm 514 tệp ảnh và nhãn trước và sau. Không huấn luyện, không đọc ảnh hoặc nhãn test, không đổi trọng số, cấu hình chạy hay ROI.

[SỐ LIỆU THỰC NGHIỆM: [validation.json](validation.json), [thống kê 13.7](../muc_13_7/result.json)]
[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_13_8/validate.py:40–74,78–104, artifacts/experiments/model_comparison/results/yolo26n_960/args.yaml:3–9]

| Kích thước yêu cầu | Precision | Recall | mAP50 | mAP50–95 | Điểm tại đỉnh F1 làm mượt |
|---|---:|---:|---:|---:|---:|
| 640 px | 90,64% | 84,38% | 90,19% | 59,51% | 0,2673 |
| 960 px | 92,03% | 85,80% | 91,80% | 64,28% | 0,3984 |

[SỐ LIỆU THỰC NGHIỆM: validation.json] Kết quả chuẩn Ultralytics 8.4.152, PyTorch CPU, `batch=1`, `rect=True`, `conf=0.001`, `iou=0.7`, `max_det=300`. Ở mỗi kích thước, Precision và Recall dùng điểm mà thư viện chọn trên đường F1. mAP tổng hợp trên nhiều ngưỡng điểm. Với đệm hình chữ nhật, 229/257 ảnh có tensor cao × rộng là 384 × 672 hoặc 576 × 992 tương ứng. Số đo này dành riêng cho `best.pt` và cách tiền xử lý trên.

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_13_8/validate.py:43–74, ultralytics/utils/metrics.py:875–885 (8.4.152)]
[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Không lấy chênh lệch với bảng `v13_clean` làm mức cải thiện do sửa nhãn. Số ảnh và nhãn đánh giá đã thay đổi. Có các ảnh cùng cảnh hoặc lật ngang, vì vậy số hộp không đại diện cho số cảnh độc lập.

## 2. Đặt hai kích thước ở cùng ngưỡng

[ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:20–22,65–67,83–86,94–97, src/tracking/tracker.py:198–254] Chọn 0,22 để tham chiếu ngưỡng kích hoạt bám vết mới trong ROI. Mức 0,08 dành cho duy trì vết. Luồng camera có bước kiểm tra vùng và điều kiện chọn 960 px theo chu kỳ.

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_13_8/analyze.py:29–67,133–183, docs/reports/muc_13_6/inspect_labels.py:44–54] Trong từng ảnh, xét dự đoán theo điểm giảm dần, chỉ giữ điểm ≥ 0,22. Ghép một–một với nhãn còn trống có IoU lớn nhất nếu IoU ≥ 0,50. Quy diện tích hộp về cạnh dài ảnh 640 px cho cả hai lượt. Nhóm nhỏ dưới 1.024 px², vừa từ 1.024 đến dưới 9.216 px², lớn từ 9.216 px². Cách tính này giữ nguyên danh sách biển nhỏ khi thay kích thước đầu vào.

| Chỉ số ở ngưỡng cố định | 640 px | 960 px |
|---|---:|---:|
| Ghép đúng / dư / sót | 600 / 73 / 104 | 619 / 99 / 85 |
| Precision / Recall | 89,15% / 85,23% | 86,21% / 87,93% |
| Biển nhỏ | 203/264 (76,89%) | 219/264 (82,95%) |
| Biển vừa | 344/385 | 351/385 |
| Biển lớn | 53/55 | 49/55 |
| Hộp dư trên 17 ảnh nhãn rỗng | 3 | 4 |

[SỐ LIỆU THỰC NGHIỆM: analysis.json] Trong nhóm nhỏ, 195 hộp ghép được ở cả hai mức, 24 chỉ ở 960, 8 chỉ ở 640 và 37 không ghép được ở cả hai. Tăng kích thước giúp recall nhóm nhỏ tăng **6,06 điểm phần trăm**. Ở cùng 0,22, Precision toàn tập giảm. Hộp dư là dự đoán không ghép được theo quy tắc trên. Đếm cảnh báo sai cần thêm ROI, bám vết, thời gian và đối chiếu video.

### 37 hộp nhỏ bị sót trên 28 ảnh

| Phân loại trên dự đoán đã lưu từ 0,001 | Số hộp | Trường hợp nên xem |
|---|---:|---|
| Có hộp đạt IoU ≥ 0,50 nhưng tất cả hộp đạt IoU đều dưới 0,22 | 26 | M03 đạt IoU 0,724 ở 960 nhưng điểm chỉ 0,040. |
| Có giao, IoU tốt nhất dưới 0,50 | 8 | M01, M02 thuộc cụm biển sát nhau. Kiểm tra cách tách từng tấm. |
| Không có hộp giao nhãn | 3 | M07, M08 nằm sát chữ phủ trên ảnh. M23 là biển hẹp nhìn xiên. |

[SỐ LIỆU THỰC NGHIỆM: small_misses.csv, analysis.json] Đây là phân loại theo đầu ra đã lưu. Chưa xác định được nguyên nhân học của mô hình. Chỉ 10/37 trường hợp có ứng viên vừa đạt IoU vừa đạt điểm 0,08 ở ít nhất một kích thước. Các mã là dòng nhãn, có bản cùng cảnh. Hai cột `max_conf_iou50` lấy điểm cao nhất trong các hộp đủ IoU. Ô trống nghĩa là không có hộp đủ IoU.

| Điểm tối thiểu | Biển nhỏ đúng 640 | Hộp dư toàn tập 640 | Biển nhỏ đúng 960 | Hộp dư toàn tập 960 |
|---:|---:|---:|---:|---:|
| 0,08 | 218 | 194 | 230 | 187 |
| 0,22 | 203 | 73 | 219 | 99 |
| 0,25 | 200 | 67 | 217 | 87 |
| 0,45 | 169 | 27 | 207 | 42 |

[SỐ LIỆU THỰC NGHIỆM: analysis.json] Dùng 0,08 thay 0,22 trên toàn ảnh ở 960 px thu thêm 11 biển nhỏ và tăng 88 hộp dư tính trên mọi cỡ. Không đề xuất hạ ngưỡng kích hoạt chung hoặc chuyển toàn bộ lượt suy luận lên 960 px chỉ từ số đo này.

## 3. Phát hiện được biển có đồng nghĩa với lấy đủ chân?

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_13_8/analyze.py:69–92, configs/settings.yaml:36–39, src/violation/checker.py:65–86] Tính Δy = đáy dự đoán trừ đáy nhãn theo pixel ảnh gốc. Giá trị âm biểu thị hụt chân. Chọn thêm mốc 10% chiều cao nhãn để so sai số giữa các cỡ biển. Đây là tiêu chí phân tích riêng. Dung sai 15 px trong hệ thống áp dụng cho điểm đáy so với biên vùng. Bộ kiểm tra còn xét diện tích giao tối thiểu 30%.

| Phép đo | 640 px | 960 px |
|---|---:|---:|
| Trung vị / phân vị 90 của sai số tuyệt đối trên hộp đúng | 3,97 / 19,80 px | 2,77 / 18,63 px |
| Đáy lệch ≤ 15 px trên hộp đúng | 498/600 | 535/619 |
| Đáy lệch ≤ 10% chiều cao trên hộp đúng | 428/600 | 474/619 |
| Phát hiện đúng và đáy lệch ≤ 10% trên **tất cả biển nhỏ** | 119/264 (45,08%) | 161/264 (60,98%) |
| 8 hộp vừa sửa, ghép đúng / đáy lệch ≤ 15 px / đáy lệch ≤ 10% | 8 / 6 / 6 | 8 / 6 / 4 |

[SỐ LIỆU THỰC NGHIỆM: analysis.json, feet.csv] Đo độ lệch đáy hộp theo nhãn thấy được, chưa xác định tọa độ tiếp đất thật. Kết quả trên các cặp cùng cảnh cho thấy cần nhìn cả vị trí chân và điểm tin cậy.

| Mã mục 13.7 | Δy tại 640 px | Δy tại 960 px |
|---|---:|---:|
| 095 / 096 | −19,82 / −20,00 | −19,16 / −19,59 |
| 107 / 107b | −0,88 / −1,15 | −1,62 / −0,38 |
| 108 / 108b | −1,92 / −1,54 | −12,15 / −11,92 |
| 117 / 117b | −7,42 / −3,91 | +1,51 / −5,52 |

[SỐ LIỆU THỰC NGHIỆM: feet.csv, ../muc_13_7/decisions.csv] 095 và 096 có điểm trên 0,84 nhưng hộp dừng sát mặt in, hụt khoảng 28–29% chiều cao nhãn. 108 và 108b hụt nhiều hơn ở 960. Không nên tự động kéo mọi đáy hộp xuống vì ở 960 đã có 32/219 hộp nhỏ ghép đúng kéo quá đáy hơn 10% chiều cao.

## 4. Quyết định cho đồ án

[SỐ LIỆU THỰC NGHIỆM: [kết quả 13.6](../muc_13_6/ket_qua.json), [mục 13.7](../muc_13_7/result.json), analysis.json] Hồi quy trước đó đã có cảnh báo tại 16 vị trí tĩnh rõ trên bảy video AI ở cả hai chế độ sau khi sửa nối ID. Mục 13.7 chỉ chỉnh 18 hộp train và 8 hộp valid. Mục này xác lập mốc đánh giá cho trọng số cũ. **Chưa có bằng chứng để thay trọng số đang chạy hoặc bắt buộc huấn luyện lại trước bảo vệ.**

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Nếu thử tinh chỉnh, ưu tiên bổ sung vào train các cảnh độc lập có biển nhỏ, biển xiên, nhiều tấm gần nhau và chân đỡ nhìn rõ. Giữ riêng valid, test và bảy video AI. So hai trọng số trên cùng valid, cùng ngưỡng, xét đồng thời số biển nhỏ đúng, số hộp đủ chân, hộp dư và hồi quy cảnh báo sau khi xuất ONNX. Chưa đo hiệu quả mô hình mới, camera thực địa hay Pi 4. Không suy ra số cảnh báo sai theo ngày từ phép đo ảnh tĩnh.

## 5. Tái lập và kiểm tra

Từ thư mục gốc, dùng môi trường có các phụ thuộc dự án và phiên bản trong `validation.json`. Chạy Python ở chế độ bình thường để giữ các kiểm tra `assert`.

```powershell
python docs/reports/muc_13_8/validate.py --out artifacts/runs/muc_13_8
python docs/reports/muc_13_8/analyze.py --out artifacts/runs/muc_13_8
python docs/reports/muc_13_8/build_review.py --out artifacts/runs/muc_13_8
python docs/reports/muc_13_8/validate.py --out artifacts/runs/muc_13_8_repeat
python docs/reports/muc_13_8/analyze.py --out artifacts/runs/muc_13_8_repeat
python docs/reports/muc_13_8/verify.py --out artifacts/runs/muc_13_8 --repeat artifacts/runs/muc_13_8_repeat
```

[SỐ LIỆU THỰC NGHIỆM: [verification.json](verification.json)] Hai lượt chạy trong cùng môi trường cho tám tệp đầu ra trùng SHA-256. Kiểm tra chéo 1.408 dòng trên hai cỡ, đếm lại ở năm ngưỡng với `compute_box_iou` của dự án. Kết quả trùng trên máy này. Không yêu cầu máy khác cho số thực giống từng byte.

[SỐ LIỆU THỰC NGHIỆM: [pytest.txt](pytest.txt)] 64 kiểm thử trong `tests/test_evaluation_scoring.py` và `tests/test_tracking_identity.py` đều đạt. Đây là hai nhóm kiểm thử liên quan. Việc đối chiếu riêng kết quả mục 13.8 thực hiện bằng `verify.py`.

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_13_8/verify.py:27–91, src/evaluation/scoring.py:27–37, docs/reports/muc_13_8/build_review.py:16–52] Mở `Doi_chieu_13_8.html` trong thư mục đầu ra để xem 77 trường hợp. Với một nhãn trượt, khung cam minh họa ứng viên có IoU lớn nhất. Hai cột điểm và IoU của `targets.csv` khi trượt cũng dùng ứng viên đó. Các sai số thống kê chỉ lấy hộp ghép đúng. Trang HTML nhúng ảnh gốc, dùng để đối chiếu cục bộ.
