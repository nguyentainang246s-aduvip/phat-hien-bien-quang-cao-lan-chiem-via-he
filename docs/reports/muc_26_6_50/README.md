# Mục 26.6.50 · YOLO11n v15 trên 11 video mô phỏng đã duyệt

[Bảng Word](Bang_thuc_nghiem_11_video_v15.docx) · [PDF](Bang_thuc_nghiem_11_video_v15.pdf) · [Điểm theo cảnh](results/scores.csv) · [Đối chiếu từng biển](results/objects.csv) · [Cảnh báo](results/alerts.csv) · [Mã cảnh và video](results/sources.csv)

## Kết quả dùng trong báo cáo

[SỐ LIỆU THỰC NGHIỆM: results/scores.csv, results/objects.csv, results/alerts.csv] Trên 110 giây mô phỏng có 51 biển được duyệt là VIOLATION và 11 biển NORMAL. Đơn vị chấm là biển trong một cảnh. Cộng TP, FP, FN và TN trước khi tính tỷ lệ. H01 và H11 đều không có biển trong phạm vi và không có cảnh báo trong tổng cộng 20 giây. Không cộng TN cho cảnh trống.

| Đợt | Ghép | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A, 6 cảnh | v3 | 37 | 0 | 8 | 5 | 100,00% | 82,22% | 90,24% |
| B, 5 cảnh | v3 | 6 | 0 | 0 | 6 | 100,00% | 100,00% | 100,00% |
| **Gộp** | **v3** | **43** | **0** | **8** | **11** | **100,00%** | **84,31%** | **91,49%** |
| A, 6 cảnh | IoU ≥ 0,50 | 33 | 4 | 12 | 5 | 89,19% | 73,33% | 80,49% |
| B, 5 cảnh | IoU ≥ 0,50 | 6 | 0 | 0 | 6 | 100,00% | 100,00% | 100,00% |
| **Gộp** | **IoU ≥ 0,50** | **39** | **4** | **12** | **11** | **90,70%** | **76,47%** | **82,98%** |

[SỐ LIỆU THỰC NGHIỆM: ../muc_26_6_43_48/reviewed_6/README.md, lock50.json] Đợt A dùng bản duyệt sau khi đã có kết quả sơ bộ. Hai nhãn đã bỏ trong đợt A từng là FN, tệp xuất không ghi lý do. Đợt B khóa sau khi người dùng duyệt và trước khi suy luận. Giữ nguyên cả hai bộ nhãn, cấu hình, trọng số và quy tắc ghép. Chấm lại A từ bản ghi đã khóa. Chạy B hai lần trên CPU. Không cộng 13 video phát triển vào mẫu này.

## Kiểm toán đợt B

[SỐ LIỆU THỰC NGHIỆM: lock50.json, labels_B.json, geometry_B.csv] Tệp GT_V15_B_5_reviewed.json có SHA-256 `d1500782488324ce7a2353dcc910984a08c0b2b9e6f018dd0d24c2a44bd00775`. Bản gốc lưu cục bộ tại artifacts/runs/holdout_26_6_50. Bản chia sẻ chỉ thay tên người duyệt bằng R01 và định dạng lại. Đủ năm cảnh, nguồn bản nháp khớp. Không có ghi chú riêng của người duyệt. H07_01 dịch 1 px sang phải và 6 px lên trên. H07_03 và H07_06 chuyển sang NORMAL. H11 được xác nhận trống.

| Cảnh | Đuôi video | Vi phạm | Hợp lệ | Cảnh báo | Đối chiếu |
|---|---|---:|---:|---:|---|
| H07 | 206c219f | 4 | 2 | 4 | Bốn cảnh báo ở khung 73. |
| H08 | 6c5481c8 | 0 | 3 | 0 | Không ghép được đường bám cho H08_01. |
| H09 | 803102db | 2 | 0 | 2 | Hai cảnh báo ở khung 73. |
| H10 | 87618e00 | 0 | 1 | 0 | Không ghép được đường bám cho H10_01. |
| H11 | b824a28e | 0 | 0 | 0 | Cảnh trống 10 giây. |

[SỐ LIỆU THỰC NGHIỆM: geometry_B.csv, results/proof/H07.json, results/objects.csv] H07_06 là bảng đỏ cạnh tủ kính. Hộp nhãn tĩnh giao ROI 38,5%, khác cách phân loại vị trí do người duyệt chọn. Tuy nhiên, 20 lần quan sát của đường bám 5 chỉ giao từ 23,4% đến 28,1%, dưới ngưỡng 30%. Trạng thái cuối NORMAL. Giữ nguyên nhãn và ROI. TN của H08_01 và H10_01 biểu thị không phát cảnh báo ghép được, chưa chứng minh phát hiện hai biển này. Trong đợt B có 10/12 biển ghép được đường bám.

## Vì sao hai phép chấm khác nhau

[SỐ LIỆU THỰC NGHIỆM: results/objects.csv, results/alerts.csv, ../muc_26_6_42/protocol42.py] V3 ghép một đối một, xét IoU trung vị từ 0,05 hoặc tâm trung vị trong hộp chuẩn và cách tâm hộp tối đa 150 px. Cả hai quy tắc yêu cầu điểm ghép tổng hợp từ 0,20. Cách chặt hơn bắt buộc IoU trung vị từ 0,50. Đây là điều kiện đối chiếu hộp với nhãn, khác ngưỡng 30% giao ROI khi xét vị trí.

Bốn cặp H03_08 (0,469), H04_06 (0,440), H06_07 (0,491) và H06_09 (0,489) bị loại khi siết điều kiện. Mỗi cặp để lại 1 cảnh báo không ghép được (FP) và 1 biển vi phạm bỏ sót (FN). Cùng 43 cảnh báo được chấm hai lần. Khi mở CSV cần lọc cột gate theo một quy tắc.

[SỐ LIỆU THỰC NGHIỆM: results/objects.csv] Theo v3, sáu FN không ghép được đường bám, H02_08 dừng ở SUSPECTED và H03_05 có trạng thái NORMAL. Theo chiều cao hộp nhãn, số biển vi phạm được cảnh báo đúng là 8/13 dưới 48 px, 15/18 từ 48 đến dưới 80 px và 20/20 từ 80 px trở lên. Năm FN thấp nhất đều ở H02. Đây là phân nhóm sau đo.

## Kiểm chứng khi bảo vệ

Từ thư mục gốc dự án, dùng môi trường Python có các phụ thuộc đánh giá của dự án. Lệnh đầu kiểm tra mã băm và ghép lại từ bản ghi, không cần video, GPU hay tệp gốc có tên người duyệt.

```powershell
python -B docs/reports/muc_26_6_50/verify50.py
```

Kết quả mong đợi là `PASS: all 28 rows agree with reviewed labels and saved traces`. Để truy một trường hợp, tìm mã cảnh và track_id trong results/alerts.csv, sau đó đối chiếu object_id trong results/objects.csv với nhãn và results/proof/Hxx.json. Hộp và thời điểm quan sát gốc nằm ở result.tracks, sự kiện ở diag.alerts. Mã băm phát hiện thay đổi so với bản lưu. Việc xác nhận nguồn gốc video vẫn cần nhật ký tạo video.

[SỐ LIỆU THỰC NGHIỆM: results/runs_B.csv, results/repeat_B.csv, results/sources.csv] Đợt B có 1.200 khung nguồn, 100 lượt chính ở 640 px, không phát sinh xác minh ROI bổ sung. Chạy lặp khớp cấu hình, thời điểm suy luận, lịch sử đường bám và cảnh báo. Toàn bộ 11 cảnh có 216 lượt chính ở 640 px, 4 lượt ở 960 px, 8 lượt xác minh ROI bổ sung. Tần suất lấy mẫu 2 Hz tính theo thời gian video.

Để kiểm tra sâu trên máy gốc có đủ đầu vào, chạy lệnh sau với đường dẫn đầu ra mới. Lệnh đối chiếu hai lượt B, so bộ chấm chính với phép ghép độc lập và kiểm tra mỗi dòng đợt A. Hai chương trình measure50.py và repeat50.py dùng khi thu bản ghi mới trong môi trường sạch, từ chối ghi đè thư mục đã đo.

```powershell
python -B docs/reports/muc_26_6_50/score50.py artifacts/runs/kiem_chung_50
```

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Cỡ mẫu nhỏ, toàn bộ là video mô phỏng. Một số cảnh có bố cục tương tự theo [rà soát nguồn](../muc_26_6_49/README.md). Chưa thể suy ra độ chính xác trên CCTV thật, tần suất báo nhầm mỗi camera mỗi ngày hoặc tốc độ Pi 4. Nếu điều chỉnh thuật toán từ các lỗi này, cần cảnh mới để đánh giá xác nhận.
