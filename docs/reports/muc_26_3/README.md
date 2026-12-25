# Mục 26.3 — Giao thức so sánh bộ phát hiện biển đứng cho Raspberry Pi 4

**Trạng thái trước huấn luyện.** Năm kiến trúc, sáu lượt huấn luyện, một lần mở tập test để đánh giá cuối. Chưa có mô hình thắng. Tệp [protocol.yaml](protocol.yaml) là cấu hình gốc cho các notebook sau này. [lock.json](lock.json) lưu mã SHA-256 và kết quả kiểm tra đầu vào, chưa có kết quả huấn luyện.

## 1. Câu hỏi và đối chứng

**A.** Ở cùng ảnh đầu vào 320 × 320, YOLO26n và SSDLite khác nhau thế nào về AP, khả năng bắt biển nhỏ, báo nhầm ảnh âm và độ trễ? So hai hệ huấn luyện với cùng kích thước và ngân sách. Không tách được hoàn toàn tác động của kiến trúc khỏi hàm mất mát, cách học nền và thư viện.

**B.** Trong các cấu hình thực sự chạy được trên Pi 4, cấu hình nào tạo cảnh báo tốt nhất cho người xét duyệt và theo kịp một luồng 24 FPS? So từng hệ thống hoàn chỉnh, cho phép khác độ phân giải. Nếu SSDLite thắng, báo đúng kết quả. Nếu chưa có bằng chứng Pi 4, chỉ công bố bảng đối chiếu trên máy đã đo.

| Mã | Khởi tạo COCO | Train | Đánh giá ảnh | Vai trò |
|---|---|---:|---|---|
| A_ssdlite | SSDLite MobileNetV3-Large | 320 | 320 | Đối chứng ngoài YOLO, tái dùng trong B |
| A_26n | YOLO26n | 320 | 320 | Chỉ đối chứng A |
| B_v8n | YOLOv8n | 960 | 640, 960 | Ứng viên B |
| B_11n | YOLO11n | 960 | 640, 960 | Ứng viên B |
| B_12n | YOLO12n | 960 | 640, 960 | Ứng viên B |
| B_26n | YOLO26n | 960 | 640, 960 | Ứng viên B |

Mỗi mã chỉ có một lần chạy chính với seed 42. Tách thư mục và tên checkpoint theo mã. Không nạp best.pt dự án, không tự chọn seed tốt nhất. A và B khác cả tăng cường dữ liệu, nên không dùng chênh lệch A_26n với B_26n để tuyên bố hiệu quả riêng của tăng độ phân giải.

## 2. Dữ liệu đã chốt

| Tập | Ảnh | Nhóm nguồn ước tính | Khung | Ảnh âm | Khung nhỏ quy về 640 |
|---|---:|---:|---:|---:|---:|
| Train | 1.030 | 572 | 3.200 | 94 | 677 |
| Valid | 137 | 73 | 395 | 9 | 89 |
| Test | 153 | 87 | 415 | 12 | 79 |

Giữ [v14_final](../v14_final/README.md) theo [biên bản duyệt](../v14_final/approval.json). Các tỷ lệ 78,03% / 10,38% / 11,59% là kết quả giữ nguồn, không phải tỷ lệ được chứng minh tối ưu. Không chuyển ảnh giữa các tập. Trong 732 nhóm đã nhận diện, có 225 nhóm nhiều ảnh, không có nhóm giao tập. Có thể còn bối cảnh chung chưa nhận diện.

Với nhóm k ảnh trong N ảnh, xác suất nhóm xuất hiện ở nhiều tập khi chia ngẫu nhiên từng ảnh với kích thước cố định n₁, n₂, n₃ bằng 1 − Σⱼ C(nⱼ,k)/C(N,k). Cộng theo nhóm cho kỳ vọng 158,755 nhóm giao tập khi chia 70/20/10 và 130,783 khi xáo từng ảnh với chính số lượng hiện tại. Chia 70/20/10 có khóa nhóm cũng có thể tránh giao tập. Lợi ích được chứng minh ở đây thuộc về cách khóa nhóm. Xem [phép tính](../../../artifacts/runs/v14_split_evidence/check_split.py) và [kết quả](../../../artifacts/runs/v14_split_evidence/results.json).

- Train cập nhật trọng số. Valid chọn checkpoint, kiểm tra xuất ONNX và xếp hạng. Khi fit, cung cấp bản YAML dẫn tới train/images và valid/images trong thư mục giải nén riêng, bỏ khóa test trong bản YAML dùng để fit. Không chỉnh bản ZIP.
- Chỉ kiểm đếm và xác minh tính toàn vẹn của test trong bước chuẩn bị. Chưa suy luận test. Sau khi khóa mọi checkpoint, cấu hình, thứ hạng và lý do loại, chấm toàn bộ biến thể đã đăng ký trong **một đợt**. Không đổi người thắng theo test. Nếu thiếu Pi 4, ghi rõ trạng thái trước khi mở test. Tập test kế thừa đã được dùng ở những nghiên cứu trước.
- Sáu video AI đã duyệt và bảy cảnh mô phỏng là dữ liệu phát triển, báo cáo riêng. Không đưa frame của chúng vào train hay cộng F1 video với AP ảnh.

## 3. Huấn luyện và tái lập

Giới hạn 100 epoch, patience 25, batch 8, hai worker, AMP trên CUDA, AdamW với lr0 0,002, lrf 0,01, hệ số động lượng 0,937, weight decay 0,0005, warmup 3 epoch. Đặt nbs 8 để tránh cơ chế tích lũy gradient mặc định của YOLO làm lệch số bước cập nhật. Ghi lại số bước thực, thời gian GPU, batch và epoch tốt nhất. Nếu hết VRAM, chọn batch 4 và nbs 4 cho cả nhóm A hoặc cả bốn YOLO B rồi chạy lại nhóm đó từ đầu. SSDLite dùng trong B là chính bản A. Không đổi kích thước để chữa thiếu VRAM. Tách và ghi lỗi nếu vẫn không chạy được. Chỉ khôi phục cùng run khi gián đoạn với đủ trạng thái và nhật ký, chưa được dùng lại kết quả của run khác.

- **A** dùng letterbox vuông, căn giữa, đệm 114, RGB, lật ngang xác suất 0,5 trên train. Tắt các phép biến đổi còn lại, kể cả Albumentations mặc định. SSD nhận tensor float trong [0,1], tự chuẩn hóa trong model, không chuẩn hóa hai lần. Ảnh đã letterbox trước khi gọi SSD để tránh biến dạng do resize cố định. Gỡ đệm về pixel ảnh gốc sau dự đoán. Kiểm tra hình học bằng cùng ảnh ở bước chạy thử.
- **B** dùng bộ tham số edge trong YAML. Giới hạn góc xoay 3 độ, scale 0,3 và xác suất Mosaic 0,5 để giảm nguy cơ thu nhỏ biển xa. close_mosaic 15 dựa trên lịch 100 epoch, có thể không tới giai đoạn tắt nếu dừng sớm. Tại 320, 640, 960 lần lượt có 845, 110, 22 khung dưới 8 px theo phép co cạnh dài. Đây là căn cứ hình học cho giả thuyết train 960, chưa chứng minh tăng Recall. [Tham số Ultralytics](https://docs.ultralytics.com/modes/train/).
- **YOLO** ghép train, augment theo recipe và trường size thành imgsz. Dùng weights để khởi tạo, id làm tên run. Đặt conf 0,001 khi kiểm tra AP, iou 0,50, max_det 300. Với cả hai YOLO26n dùng nms=False cho đầu end-to-end ở validation, export và đối chiếu. Các YOLO khác dùng nms=None và NMS ngoài. Kiểm tra cấu trúc đầu ra và cùng đầu phát hiện trước khi so sánh. Xem [lần kiểm tra cũ](../muc_13_9/bao_cao.md).
- **SSD** dùng [SSDLite320 MobileNetV3-Large](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.detection.ssdlite320_mobilenet_v3_large.html). Tạo mô hình đích 2 lớp với weights=None và weights_backbone=None. Nạp trạng thái COCO_V1 tương thích, bỏ riêng head.classification_head, kiểm tra mọi khóa còn thiếu. Nhãn YOLO 0 chuyển thành foreground 1, background 0. Hộp pixel xyxy, ảnh âm có boxes hình (0,4) và labels (0,). Không sinh hộp nền giả. Mở toàn bộ backbone, AdamW betas (0,937 và 0,999), warmup tuyến tính 3 epoch từ 0 rồi giảm tuyến tính về lr0 × lrf, không tích lũy. SSD dùng NMS nội bộ 0,50 và score_thresh 0,001 cho AP, không NMS lần hai. Không truyền nguyên YAML YOLO cho Torchvision.
- **Ảnh âm** vẫn có trong loader. Thử hàm compute_loss của Torchvision cục bộ với hai anchor giả và nhãn rỗng cho loss phân loại 0, do giới hạn số âm theo số dương. Không sửa loss của baseline. Báo riêng số ảnh âm có ít nhất một dự đoán trên tổng số ảnh âm. Không kết luận hai mạng nhận tín hiệu học nền giống nhau.
- **Chọn checkpoint** theo AP50–95 valid tốt nhất ở cỡ train của từng run. YOLO dùng best.pt theo fitness của phiên bản đã ghim, SSD lưu best theo AP của COCOeval. Ghi phiên bản, quy tắc tính AP nội bộ và trạng thái EMA. Các số native chỉ chọn checkpoint trong từng run. Bảng so sánh dùng một bộ chấm chung bên dưới. Một seed không cho phép kết luận về biến thiên giữa các lần train.

## 4. Đo ảnh và kiểm tra chuyển đổi

1. Dùng cùng ảnh gốc, cùng letterbox vuông theo cỡ đánh giá, không TTA, không crop ROI, cùng cách nghịch đảo tọa độ và cắt theo biên. Mỗi biến thể có một tệp dự đoán riêng. Giữ cả ảnh không có nhãn hoặc dự đoán.
2. Dùng [COCOeval bbox](https://github.com/cocodataset/cocoapi/blob/master/PythonAPI/pycocotools/cocoeval.py) cho mọi model. Cùng category_id 1, bbox xywh tính từ góc trên trái bằng pixel, area = w × h, iscrowd = 0. Lấy tối đa 300 dự đoán từ điểm 0,001. Báo AP50 và AP50–95 ở maxDets 100, area all. Không trộn với điểm hiển thị trong results.csv.
3. Ở điểm vận hành ảnh, lọc score ≥ 0,25, tối đa 300 hộp, sắp giảm theo điểm, đồng điểm theo chỉ số đầu ra. Ghép một-một với nhãn chưa ghép có IoU cao nhất ≥ 0,50, hòa theo dòng nhãn. Tính micro Precision, Recall, F1, tổng TP/FP/FN và số ảnh âm có FP. Mẫu số 0 ghi NA. Mỗi hộp thừa chỉ tính một FP.
4. Định nghĩa nhỏ cố định bằng min(w,h) × 640/max(W,H) < 16 với w,h là kích thước GT theo pixel, W,H là kích thước ảnh gốc. Ghép toàn ảnh trước, sau đó lấy TP nhỏ / tổng GT nhỏ. Giữ nguyên mẫu số 89 trên valid và 79 trên test cho mọi kích thước, kể cả 320. Đây là phân nhóm riêng của đồ án. Không gọi là AP small của COCO.
5. Báo khoảng 95% cho chênh lệch AP và Recall nhỏ từng cặp trong A, cùng các cặp ứng viên B ở cỡ cơ sở. Bootstrap ghép cặp 2.000 lần, seed 42, lấy lại có hoàn lại các nhóm source_id trong cùng tập, giữ mọi ảnh thuộc nhóm. Cùng mẫu cho hai model, cấp ID ảnh mới cho từng lần lặp và tính lại metric. Báo phân vị 2,5% và 97,5% cùng số mẫu hợp lệ. Khoảng này không bao gồm độ bất định do seed huấn luyện.
6. Xuất ONNX FP32 batch 1. YOLO B dùng dynamic để chạy 640 và 960 trên cùng tệp, A chạy 320. SSD cố định 320. Xác nhận xuất từng kiến trúc ở bước chạy thử. Ghi phiên bản exporter, opset thực tế, SHA-256 và kiểm tra đầu ra ONNX Runtime CPU. Trên valid, ở từng kích thước yêu cầu |ΔAP50–95| ≤ 0,005 và |ΔRecall nhỏ| ≤ 0,02 giữa PyTorch FP32 và ONNX cùng đầu ra. Dùng giá trị thang 0–1. Vượt ngưỡng thì điều tra chuyển đổi trước khi xét triển khai. Không dùng số PyTorch thay cho số ONNX. [Hướng dẫn export](https://docs.ultralytics.com/modes/export/).

## 5. Cảnh báo và thiết bị biên

**Video phát triển.** Dùng đúng [GT v1.1](../../../configs/ground_truth/v1.1/labels.json), 6 clip 24 FPS, 43 nhãn VIOLATION và 2 NORMAL, không coi đó là CCTV thu tại hiện trường. Dùng đúng ROI theo mã băm từng clip, reset trạng thái giữa clip. Khóa [settings.yaml](../../../configs/settings.yaml) và [ByteTrack](../../../configs/bytetrack_custom.yaml). Chấm bằng [scoring.py](../../../src/evaluation/scoring.py#L229) trên đủ 6 clip, tính F1 gộp = 2TP/(2TP+FP+FN), tính cả cảnh báo dư. Báo thêm TP, FP, FN, TN và thời gian tới xác nhận. Không suy diễn số báo giả/camera/ngày từ clip ngắn.

- Đo chính ở skip 11, toàn khung, vẫn xét đa giác vỉa hè. Nhánh phụ thử crop ROI có đệm 8%, không dùng để thay kết quả chính. Giữ ngưỡng kích hoạt 0,22, duy trì 0,08, giao 0,30, kiểm tra chân, xác nhận 3 giây, mật độ 0,75, cooldown 60 giây. [Tracker](../../../src/tracking/tracker.py#L325) có thể cấp điểm thấp cho ByteTrack, không lọc trước bằng ngưỡng ảnh 0,25.
- Bốn YOLO dùng cỡ cơ sở 640 và xác nhận 960 theo [logic hiện tại](../../../src/tracking/tracker.py#L202). Kiểm tra sizes_used, ghi số lượt mỗi cỡ, không chấp nhận tự tắt nhánh 960 do lỗi shape. SSDLite chạy 320 cố định. Cần bộ chuyển đổi SSD sang cùng ByteTrack, lớp biển 0, hộp xyxy gốc kèm score, cùng quy tắc thời gian. Nếu chưa tích hợp, ghi unavailable ở bảng hệ thống, vẫn giữ kết quả ảnh A. Không suy diễn SSD đã chạy qua wrapper YOLO.
- Dùng [7 cảnh mô phỏng](../muc_18/signs.csv) làm hồi quy riêng. Với gemini_generated_video_bb75d25e.mp4 lập bảng mốc trước, trong và sau xe che. Ghi hộp nhầm xe, số lượt mất biển, đổi ID, thời gian bắt lại và hồ sơ trùng. Bám theo cùng biển vật lý thay vì bắt buộc ID luôn bằng 4. Kiểm tra trên cả hai chế độ ROI, yêu cầu 0 cảnh báo CONFIRMED nhầm ô tô. Không coi mất phát hiện trong lúc bị che kín là đủ để kết luận lỗi. Không cộng thêm cảnh xe vào F1 của 6 clip.

**Pi 4 ARM64.** Dùng cùng máy, nguồn, tản nhiệt, OS, số luồng và phiên bản runtime cho các ứng viên. Ghi model máy, nhiệt độ môi trường, cấu hình nguồn, tên tệp, SHA-256, phiên bản, RSS, CPU và thời gian. Bảng detector riêng đo chung ONNX Runtime CPU batch 1, 20 lượt làm nóng, sau đó 3 vòng toàn bộ valid theo thứ tự tên, ghi p50/p95 của tiền xử lý, suy luận, hậu xử lý và tổng, không gộp đọc đĩa. Không quy đổi FPS laptop thành FPS Pi.

**Nghiệm thu vòng xử lý.** Theo [benchmark_pi4.py](../../../deploy/pi4/benchmark_pi4.py#L49), video videotesst2.mp4 với ROI tương ứng, chế độ paced, 1.800 giây/lượt × 3 lượt cho từng ứng viên đã tích hợp. Chạy theo vòng, xoay thứ tự ứng viên qua mỗi vòng và ghi điều kiện nhiệt lúc bắt đầu. Ba lượt cần ba báo cáo độc lập. Đây là kế hoạch đo sau khi có model. Benchmark hiện lấy mô hình từ cấu hình dự án, chưa có đối số thay model tùy ý. Phải chạy trên bản cấu hình thử riêng, chỉ thay đường dẫn model và biến thể đã đăng ký, xác minh hash và provider, không ghi đè models/best.onnx đang chạy. Adapter SSD và chuyển đổi hàng loạt thuộc bước sau.

| Điều kiện xét triển khai | Quy tắc đã chốt |
|---|---|
| Bằng chứng | Báo cáo MEASURED_ON_PI4, chỉ CPUExecutionProvider, đúng model, clip và ROI, đủ cả 3 lượt |
| Ngân sách | 24/(11+1) = 2 lượt AI/s, p95 ≤ 500 ms, thông lượng ≥ 23,76 FPS và nhịp ≥ 1,98 Hz do dung sai paced 1% |
| Thời gian | Ghi riêng lượt đầu, p95 từ lượt thứ hai. Đồng hồ lượt AI bắt đầu sau đọc frame và bao gồm tracking, kiểm tra và lưu khi phát sinh. Đánh giá thêm thông lượng cả vòng |
| RAM | Bỏ 5 phút đầu. Lấy trung vị RSS phút 25–30 trừ trung vị phút 5–10 theo time_s, chặn dưới 0. Tăng tối đa 32 MiB, thiếu một trong hai cửa sổ thì chưa kết luận |
| Nhiệt và nguồn | Lưu nhiệt độ, cờ throttling đầy đủ, throttled_nonzero phải là false. Cờ lịch sử có thể từ trước, ghi rõ và đo lại nếu điều kiện xuất phát không sạch |
| Bằng chứng | save_failures = 0, có ít nhất 1 hồ sơ, tất cả được kiểm tra hash, số ảnh giải mã bằng 3 lần số hồ sơ |
| Phạm vi | Đo tệp phát lặp với DB tạm. Chưa chứng minh độ bền thẻ nhớ, độ trễ RTSP hay khả năng chạy 24/7 |

Ngưỡng chênh lệch ONNX, ngưỡng RAM, thời lượng và số lượt là lựa chọn thiết kế thí nghiệm của đồ án. Không dùng như tiêu chuẩn nhà sản xuất. RAM tăng vượt ngưỡng là tín hiệu điều tra, chưa đủ chứng minh rò rỉ.

## 6. Chọn cấu hình và giữ dấu vết

1. Lập đủ 5 dòng B, gồm A_ssdlite. Ghi cả run lỗi, nguyên nhân và phép thử thiếu. Cấu hình chưa có adapter, thiếu báo cáo Pi hay chưa đo không được coi là đã trượt về độ chính xác. Nếu không có ứng viên đạt, không kết luận thiết bị chạy được. Nếu chỉ một số ứng viên đủ dữ liệu, kết luận chỉ giới hạn trong nhóm đó.
2. Điều kiện bắt buộc gồm tích hợp thật, đủ 6 clip, đạt kiểm tra chuyển đổi, không có cảnh báo nhầm xe được xác nhận và đạt toàn bộ 3 lượt Pi. Kiểm tra theo thứ tự ưu tiên, không cộng trọng số tùy ý. Xếp giảm dần theo F1 cảnh báo trên 6 clip, Recall biển nhỏ valid, AP50–95 valid. Hai chỉ số ảnh lấy bản ONNX ở cỡ cơ sở 640 hoặc 320. Nếu còn hòa, chọn p95 xấu nhất trong ba lượt thấp hơn, cuối cùng theo mã run để tái lập. Dùng số chưa làm tròn. Thứ hạng vận hành không chứng minh khác biệt có ý nghĩa thống kê.
3. [decision.py](decision.py) áp dụng thứ tự trên cho bảng tổng hợp. Người tổng hợp phải đối chiếu báo cáo gốc, ngày đo, cấu hình, máy thật, mã băm model và đầu vào trước khi đặt provenance_checked. Lấy report_sha256 từ tệp riêng từng lượt, rss_growth_mib theo bảng, truck_fp là số lớn nhất qua hai chế độ. Hàm không tự xác thực xuất xứ hay đọc báo cáo thô. Xem [mẫu dữ liệu giả lập trong kiểm thử](test_protocol.py).
4. Lưu mỗi run riêng gồm tham số thực, commit và trạng thái nguồn, môi trường, mã băm dữ liệu và trọng số khởi tạo, log từng epoch, best/last, checkpoint đã chọn, ONNX, dự đoán, metric, báo cáo thiết bị và lý do chấp nhận/loại. Chốt bảng lựa chọn trước khi mở test. Không tự động thay model demo, không trộn bảng cũ từ v13_clean với số đo mới.
5. Trước khi chạy notebook, kiểm tra khóa bên dưới. Nếu môi trường Colab không có bản CUDA tương ứng, ghi phiên bản thay thế và lập phụ lục mới trước khi xem kết quả. Không tự áp dụng bộ thư viện CPU cục bộ lên Colab. Các thay đổi sau khi có kết quả thuộc thí nghiệm bổ sung.

## 7. Kiểm tra lại từ thư mục gốc

```powershell
$py = '.venv-demo/Scripts/python.exe'
& $py -B -X utf8 docs/reports/muc_26_3/verify_protocol.py
& $py -B -X utf8 docs/reports/muc_26_3/test_protocol.py -v
```

Lệnh đầu đối chiếu các tệp đã băm, nhãn ZIP, nhóm nguồn, video, ROI, tham số thư viện và phép thử loss giả lập. Lệnh sau kiểm tra quy tắc bằng dữ liệu giả. SHA-256 phát hiện sai khác so với bản ghi hiện có, chưa phải chữ ký số. Các kiểm tra này không tải trọng số, không train, không đánh giá model trên test và không giả lập hiệu năng Pi.

