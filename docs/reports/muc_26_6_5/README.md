# 26.6.5 · Đánh giá cảnh báo của bốn mô hình YOLO nhóm B

**YOLO12n có F1 toàn khung cao nhất trên 6 clip phát triển, đạt 91,14%.** Mô hình xác nhận được 36/43 biển, bằng YOLOv8n và hơn YOLO11n, YOLO26n một biển. YOLOv8n có thêm một cảnh báo dư. Khoảng cách nhỏ này chưa đủ để quyết định thay mô hình đang triển khai.

[Mở 22 ảnh đối chiếu](review.html) · [Kết quả gộp](video_B.csv) · [Từng video](per_clip.csv) · [Từng đối tượng](objects.csv) · [Dữ liệu truy vết](traces.zip)

## 1. Cách đo

Theo [giao thức 26.3](../muc_26_3/README.md), phép đo chính chạy toàn khung và vẫn xét đa giác vỉa hè. Phép đo phụ cắt vùng bao ROI, đệm 8% theo kích thước ảnh. Giữ nguyên [cấu hình](../../../configs/settings.yaml), [ByteTrack](../../../configs/bytetrack_custom.yaml) và từng ROI, chỉ đặt chế độ crop, đường dẫn model và skip theo giao thức. Dùng ONNX Runtime CPU trên máy tính, khởi tạo lại tracker và bộ xác minh cho từng clip. Mỗi video nguồn 24 FPS được xử lý ở khung 1, 13, 25… tương đương hai lần suy luận mỗi giây video. Đây là nhịp lấy mẫu, không phải tốc độ xử lý đo trên Pi.

- [GT v1.1](../../../configs/ground_truth/v1.1/labels.json) có 6 video AI, mỗi video 10 giây, 43 nhãn VIOLATION và 2 NORMAL. [Bộ chấm](../../../src/evaluation/scoring.py#L229) ghép một-một giữa nhãn và track trong từng clip. Một track từng được xác nhận có thể tạo TP hoặc FP. Track xác nhận dư được tính FP. Tất cả tám cấu hình đều có số cảnh báo mới bằng TP + FP. Hai TN gồm một nhãn không ghép được track. Không dùng 2 TN để kết luận khả năng loại biển hợp lệ ngoài thực địa.
- Precision = TP/(TP+FP), Recall = TP/(TP+FN), F1 = 2TP/(2TP+FP+FN). Cộng số lượng trên 6 clip trước khi tính tỷ lệ. Thời gian đến lần xác nhận đầu tiên tính theo (khung − 1)/24 trên các TP do mọi nhãn bắt đầu ở giây 0. Cả 8 cấu hình có trung vị 3,0 giây. Không tính FN vào độ trễ.
- 9/43 biển dương có cạnh ngắn của hộp nhãn quy về cạnh dài 640 px nhỏ hơn 16 px. Nhóm này được xác định trên ảnh gốc cho cả hai chế độ, chỉ dùng mô tả. Cột 640/960 đếm lượt suy luận theo cạnh dài đầu vào thực tế. Kiểm tra tensor trực tiếp khi ONNX Runtime chạy, kể cả các đầu vào chữ nhật. Không xảy ra tự tắt nhánh đa tỉ lệ.
- 7 cảnh mô phỏng hồi quy được chấm riêng. Tổng cộng 104 lượt chạy, gồm 960 bước suy luận trên 6 video và 1.088 bước trên 7 cảnh. Thực hiện thêm 8 phiên giám sát độc lập để kiểm tra ghi hồ sơ trên cảnh xe tải. Không đánh giá tập ảnh test, không thay trọng số hay hạ ngưỡng để tăng điểm.

## 2. Sáu clip có Ground Truth

Các tỷ lệ trong bảng tính theo %. Cột cuối là mốc xác nhận muộn nhất trên các TP.

| Chế độ | Mô hình | TP | FP | FN | TN | Precision | Recall | F1 | TP nhỏ | 640/960 | Muộn nhất (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Toàn khung | YOLOv8n | 36 | 1 | 7 | 2 | 97,30 | 83,72 | 90,00 | 6/9 | 117/3 | 6,0 |
| Toàn khung | YOLO11n | 35 | 0 | 8 | 2 | 100,00 | 81,40 | 89,74 | 5/9 | 118/2 | 3,0 |
| Toàn khung | **YOLO12n** | **36** | **0** | **7** | 2 | **100,00** | **83,72** | **91,14** | 5/9 | 117/3 | 8,0 |
| Toàn khung | YOLO26n | 35 | 0 | 8 | 2 | 100,00 | 81,40 | 89,74 | 4/9 | 116/4 | 5,0 |
| Cắt ROI | YOLOv8n | 38 | 1 | 5 | 2 | 97,44 | 88,37 | 92,68 | 6/9 | 118/2 | 9,0 |
| Cắt ROI | YOLO11n | 35 | 2 | 8 | 2 | 94,59 | 81,40 | 87,50 | 5/9 | 117/3 | 3,0 |
| Cắt ROI | YOLO12n | 36 | 0 | 7 | 2 | 100,00 | 83,72 | 91,14 | 5/9 | 119/1 | 3,0 |
| Cắt ROI | YOLO26n | 38 | 1 | 5 | 2 | 97,44 | 88,37 | 92,68 | 6/9 | 117/3 | 4,0 |

Cắt ROI giúp YOLO26n tăng 3 TP và phát sinh 1 FP. YOLOv8n tăng 2 TP, số FP giữ nguyên nhưng đổi vị trí. YOLO11n có thêm 2 FP. YOLO12n có cùng số TP và FP ở hai chế độ. Không thay kết quả chính bằng cấu hình phụ có điểm tốt hơn.

### Hai biển cần xem trước

[Phân tích 55 lượt bỏ sót](misses.csv) bao gồm 11 biển khác nhau. Khi chẩn đoán từng tầng, đếm số khung có ít nhất một hộp đạt IoU ≥ 0,30 với hộp nhãn. Phép đếm cục bộ này có thể bắt cả hộp lân cận và không được dùng lại để tính điểm GT.

- **V1_OBJ_6 · Biển xanh phía sau.** Cạnh ngắn 31 px quy về 640, nằm ngoài nhóm nhỏ. Cả 8 cấu hình không có hộp ByteTrack khớp tại đây. YOLO11n và YOLO12n khi cắt ROI có hộp phát hiện ở 8/20 lượt nhưng không giữ được track tại vị trí đó. Cần kiểm tra điểm và hình học trước khi thay ngưỡng thời gian.
- **V4_OBJ_4 · Biển trắng sau bảng bún.** Cạnh ngắn chỉ 10,5 px quy về 640. Với YOLOv8n cắt ROI, 18/20 lượt có hộp phát hiện, 9/20 có quan sát thật. Track 13 đạt 4 giây quan sát ở một thời điểm nhưng chỉ ở mức SUSPECTED. Điểm trung bình toàn track là 0,271. [Bộ xác minh](../../../src/tracking/verifier.py) xét thêm độ tin cậy trung bình trên chuỗi quan sát, mật độ và điều kiện đứng yên. Không quy nguyên nhân cho riêng một ngưỡng từ điểm trung bình toàn track.

### Cảnh báo dư

Giữ nguyên cách chấm cả 5 lượt dư trên 8 cấu hình. Một vị trí có thể lặp qua nhiều mô hình.

| Clip | Mô hình và chế độ | Khung | Quan sát ở ảnh gốc |
|---|---|---|---|
| videotesst2 | YOLOv8n toàn khung | 97 | Hộp phủ một phần biển Hoa tươi và biển nền đen. Hai nhãn này đã có track ghép riêng. |
| videotesst2 | YOLO11n cắt ROI | 73 | Hộp bao một bảng hẹp dưới gốc cây cạnh biển Cơm cháo. Cần đối chiếu phạm vi nhãn. |
| videotest5 | YOLOv8n, YOLO11n, YOLO26n cắt ROI | 121, 133, 73 tương ứng | Cả ba hộp ở gần x = 768, y = 146, trên vật màu vàng phía xa. Chưa đủ căn cứ xác định chân biển. |

Các FP ở đây là cảnh báo dư so với bộ nhãn đã khóa. Không tự thêm nhãn dựa trên kết quả của mô hình, không suy ra tỷ lệ báo giả theo camera/ngày.

## 3. Bảy cảnh hồi quy và xe tải

Dùng [mốc tham chiếu](../muc_13_5/references.json) và [phép ghép](../muc_13_5/measure.py) IoU ≥ 0,30. Đếm biển trong vùng có ít nhất một cảnh báo mới. Toàn khung, YOLOv8n, YOLO11n và YOLO12n cùng đạt 15/16, thiếu biển đỏ xa 01.7. YOLO26n đạt 13/16, thiếu thêm biển trắng xa 03.4 và Cơm tấm 07.3. Khi cắt ROI, cả bốn đạt 16/16. Không ghi nhận cảnh báo trên 7 vị trí ngoài vùng, 1 biển di chuyển hoặc 5 vị trí chờ xem xét. Không có cảnh báo dư hay lặp theo các mốc này.

[Tổng hợp hồi quy](regression.csv) · [Theo biển](scene_signs.csv) · [Từng cảnh báo](scene_alerts.csv)

### gemini_generated_video_bb75d25e.mp4

Theo dõi biển cam **Sửa xe 03.1** tại [856, 477, 936, 615]. ID số phụ thuộc từng phiên. Khung 49 nhìn rõ, 73 bắt đầu thấy xe che một phần đáng kể, 85–121 che phần lớn, 133 biển lộ lại một phần, 145 đã rõ. Mọi cấu hình bắt lại tại khung 133 (5,5 s), cùng ID trước và sau, sớm hơn khung rõ hoàn toàn một bước. Mốc 0,5 giây từ khung 121 đến 133 là khoảng giữa hai lần lấy mẫu, không phải độ trễ kể từ lúc xe thực sự hết che.

| Chế độ | Mô hình | Hộp YOLO trên xe | Khung cuối trước mất → bắt lại | Lượt giữ tạm / mất hẳn | Khoảng cách hai quan sát (s) | ID biển | Cảnh báo biển (s) | Hồ sơ cả cảnh |
|---|---|---:|---|---|---:|---:|---:|---:|
| Toàn khung | YOLOv8n | 1 | 61 → 133 | 4 / 1 | 3,0 | 1 | 8,5 | 4 |
| Toàn khung | YOLO11n | 4 | 61 → 133 | 4 / 1 | 3,0 | 2 | 8,5 | 4 |
| Toàn khung | YOLO12n | 3 | 61 → 133 | 4 / 1 | 3,0 | 1 | 8,5 | 4 |
| Toàn khung | YOLO26n | 1 | 49 → 133 | 4 / 2 | 3,5 | 2 | 8,5 | 3 |
| Cắt ROI | YOLOv8n | 2 | 61 → 133 | 4 / 1 | 3,0 | 1 | 8,5 | 4 |
| Cắt ROI | YOLO11n | 1 | 61 → 133 | 4 / 1 | 3,0 | 1 | 8,5 | 4 |
| Cắt ROI | YOLO12n | 6 | 73 → 133 | 4 / 0 | 2,5 | 1 | 3,0 | 4 |
| Cắt ROI | YOLO26n | 4 | 49 → 133 | 4 / 2 | 3,5 | 2 | 8,5 | 4 |

- **Xe bị phát hiện nhầm ở tầng YOLO.** Đối chiếu 31 hộp không ghép với 4 mốc biển, có 22 hộp trên xe và 9 hộp sát mép phải. Đây là tổng số hộp trên 8 lượt chạy lại cùng cảnh. Ví dụ YOLO12n toàn khung đặt hộp lên thùng xe ở khung 109 và 121 với điểm 0,253 và 0,430. Cả hai không tạo track mới trên xe ở đầu ra ByteTrack. Một số mô hình tạo track ngắn trên xe đầu clip, các quan sát này ở trạng thái NORMAL.
- **Không có hồ sơ nhầm xe hay trùng biển trong từng phiên.** Đối chiếu 8 phiên monitor với đường chấm, 31/31 bản ghi khớp ID và hộp cảnh báo, đọc được và kiểm tra SHA-256 của 93 tệp ảnh. Mỗi phiên có đúng một hồ sơ Sửa xe. YOLO26n toàn khung thiếu 03.4, một biển khác có 17 lượt bám thật nhưng chưa xác nhận. Thử nghiệm 10 giây chưa kiểm chứng chống lặp qua nhiều chu kỳ 60 giây.
- **Cùng ID vẫn có thể mất quan sát thật.** Khi bị che, hộp giữ tạm không được tính thành lượt thấy mới. Bảy cấu hình tới 8,5 giây mới phát cảnh báo Sửa xe. Riêng YOLO12n cắt ROI đã đủ điều kiện lúc 3,0 giây khi xe bắt đầu che, điểm hộp lúc đó 0,1598. Đánh giá ảnh minh chứng cần chú ý tình trạng che tại thời điểm phát cảnh báo.

[Bảng xe tải](truck.csv) · [160 bước quan sát](truck_steps.csv) · [31 hộp được đối chiếu](truck_candidates.csv)

## 4. Kiểm tra và tái lập

[results.json](results.json) lưu phiên bản thư viện, dấu vân tay đầu vào và từng kết quả. [traces.zip](traces.zip) gồm 104 JSON theo từng video, inputs.json, index.json và sessions.json. Phiên monitor dùng SQLite và thư mục minh chứng riêng trong artifacts/runs/eval_26_6_5. Kho nén chỉ chứa nhật ký, không chứa video, trọng số, ảnh minh chứng hay SQLite.

Từ thư mục dự án, dùng Python 3.11 trở lên để kiểm tra các tệp đã giao bằng thư viện chuẩn.

```powershell
python -B docs/reports/muc_26_6_5/verify.py
```

Để tái lập đầy đủ, cần đúng môi trường ONNX, bốn trọng số tại đường dẫn trong results.json, video và ROI gốc. Chạy trong bản sao làm việc riêng nếu muốn giữ nguyên báo cáo đã giao. capture.py tái sử dụng kết quả có cùng mã đầu vào nếu đã tồn tại. Dùng thư mục kết quả mới, trống khi cần suy luận lại hoàn toàn. truck.py chỉ áp dụng các vị trí xe đã rà cho clip S03 này. Khi xuất hiện hộp ngoài danh sách cần xem lại bằng mắt.

```powershell
$py = '.venv-demo/Scripts/python.exe'
$dir = 'docs/reports/muc_26_6_5'
foreach ($script in 'capture','summarize','monitor_truck','truck','gallery') {
    & $py -B -X utf8 "$dir/$script.py"
    if ($LASTEXITCODE) { throw $script }
}
& $py -B -X utf8 "$dir/verify.py" --pack
```

**Giới hạn quyết định.** Chỉ so sánh 4 lượt B trên dữ liệu phát triển. Chưa có kết quả hai lượt A trong phép đo này và chưa có đo Pi 4. Cần đối chiếu các ứng viên còn lại và các điều kiện triển khai trong [giao thức](../muc_26_3/protocol.yaml) trước khi chọn bản chạy chính thức.
