# 26.6.30 · Bốn mô hình YOLO trên 13 video

[Mở báo cáo tương tác](index.html) · [Tổng hợp](summary.csv) · [Từng video](per_clip.csv) · [Từng cảnh báo](alerts.csv) · [Kiểm tra](verification.txt)

**Giữ mô hình hiện hành để làm mốc.** YOLOv8n và YOLO11n đồng hạng F1 trên sáu video có nhãn. Nếu cần ưu tiên một bản mới để đo CPU, chọn YOLOv8n trước theo tiêu chí phụ đã định, sau đó đo đủ bốn bản. Chưa có cơ sở thay mô hình hiện hành hoặc chốt thiết bị.

## 1. Phạm vi và cách đọc

Bốn ONNX nhóm B huấn luyện với v15_1_final đã qua [đối chiếu 26.6.29](../muc_26_6_29/group_b/audit.json). [Dữ liệu đầu vào](group_b/inputs.json) ghi từng SHA-256, video, ROI, thư viện và mã xử lý. Cả 13 video đều do AI tạo. Tổng thời lượng nguồn là 128 giây. Camera giả lập cố định, 24 hình/giây.

- 2 Hz là nhịp chính. 8 Hz dùng để kiểm tra ảnh hưởng của việc lấy mẫu. Hai nhịp lấy một khung mỗi 12 hoặc 3 khung nguồn. Không cộng hai lần quan sát cùng một biển thành hai mẫu độc lập.
- Hệ thống tự chuyển 640/960 px, dùng ByteTrack và xác minh theo không gian, chuyển động, thời gian. Giữ kiểm tra ROI, tắt cắt ảnh ROI trước suy luận ở tất cả lượt đo. Đây là phép so sánh ngoại tuyến trên CPU Windows, không đo RTSP, tải web hay Raspberry Pi 4.
- Lượt đầu ghi dấu vết từng bước. Lượt sau chạy độc lập qua main.py trên mỗi video với thư mục và SQLite riêng. Trình đo so thứ tự track, hộp, trạng thái chờ duyệt, kiểm tra toàn vẹn SQLite, băm và giải mã 3 ảnh mỗi hồ sơ. [Kết quả ghi](group_b/writes.csv) và [lịch sử gọi lưu](group_b/monitor.json).
- Đã đủ 4 × 13 × 2 trong mục này. Thông báo chưa đủ 6 × 13 × 2 ở [bản xuất của công cụ chung](group_b/report.md) dành cho thí nghiệm có thêm A_26n và A_ssdlite. Không dùng tập test ảnh, không chọn mô hình cuối.

## 2. Sáu video với Ground Truth v1.1

Có 45 nhãn đã duyệt, gồm 43 biển cần cảnh báo và 2 biển đối chứng. Chỉ xét biển đặt dưới đất theo [phạm vi nhãn](../../../configs/ground_truth/v1.1/labels.json). Chấm theo track đã xác nhận, ghép một-một, tính thêm track xác nhận không ghép được vào FP. F1 = 2TP / (2TP + FP + FN) tính trên tổng sáu video. Biển nhỏ có cạnh ngắn quy đổi dưới 16 px khi cạnh dài ảnh là 640 px.

| Mô hình | TP | FP | FN | TN | Precision | Recall | F1 | Đúng biển nhỏ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| YOLOv8n | 38 | 0 | 5 | 2 | 100% | 88,37% | **93,83%** | 7/9 |
| YOLO11n | 38 | 0 | 5 | 2 | 100% | 88,37% | **93,83%** | 7/9 |
| YOLO12n | 37 | 0 | 6 | 2 | 100% | 86,05% | 92,50% | 6/9 |
| YOLO26n mới | 36 | 1 | 7 | 2 | 97,30% | 83,72% | 90,00% | 6/9 |

Các chỉ số trên giống nhau ở cả 2 Hz và 8 Hz. [Bảng gốc](group_b/gt.csv) · [Đối chiếu từng nhãn](group_b/official.csv) · [Từ hộp YOLO tới cảnh báo](group_b/items.csv).

**Phân biệt hai bản cùng điểm.** Cả hai cùng sót V1_OBJ_6, V2_OBJ_9 và V4_OBJ_4. YOLOv8n còn sót V3_OBJ_16 và V6_OBJ_11. YOLO11n còn sót V3_OBJ_17 và V6_OBJ_14. Theo [quy tắc 26.6.27](../muc_26_6_27/protocol.json), xét tiếp recall biển nhỏ trên **ảnh valid ONNX 640**. YOLOv8n có 78/127, YOLO11n có 77/127. [Nguồn ảnh valid](../muc_26_6_29/group_b/valid.csv). Chênh một biển không chứng minh ưu thế ngoài thực địa.

**Lỗi chung.** V1_OBJ_6 là biển xanh phía sau. Ở 2 Hz, YOLOv8n không có hộp khớp trong 20 lần lấy mẫu. YOLO11n có 20 lần khớp hộp và 14 lần quan sát track thật nhưng chưa xác nhận. Không thể quy mọi trường hợp bỏ sót cho riêng kích thước biển hoặc detector.

**Cảnh báo thừa.** YOLO26n mới xác nhận track 10 ở videotest6.mp4, khung 73, giây 3, hộp [803, 319, 822, 352] ở cả hai nhịp. Không có nhãn ghép được. Bản cũ cũng báo ở [802, 317, 823, 353] cùng khung. Giữ nguyên FP theo quy ước, không tự bổ sung nhãn. [Sự kiện mới](group_b/events.csv) · [Sự kiện cũ](../muc_26_6_26/trial_local/events.csv).

**Mốc lịch sử.** [Mô hình đang dùng](../muc_26_6_26/trial_local/gt.csv) đạt 40 TP, 1 FP, 3 FN, 8/9 biển nhỏ và F1 95,24% ở cả hai nhịp. Nhãn B_26n trong trial_local chỉ cấu hình của bản cũ. SHA-256 ONNX cũ bắt đầu bằng 8c3b397d, bản mới d55bd56a. Đã đối chiếu video, ROI, mã xử lý, cấu hình và phiên bản thư viện. Bản cũ được đo trước, không tính vào bốn lượt huấn luyện mới. Các clip đã dùng để phát triển và chỉ có hai nhãn âm, nên chưa thể suy ra tỷ lệ báo giả mỗi camera mỗi ngày.

## 3. Bảy video kiểm tra tình huống

[16 mốc trong vùng](group_b/regression.csv) được xét riêng cùng 7 mốc ngoài vùng, 1 chuyển động và 5 cần xem xét. Ghép theo vị trí với IoU từ 0,30. Đây là kiểm tra kỹ thuật, không gộp vào F1.

| Mô hình | 2 Hz | 8 Hz | Biển nhỏ ở mỗi nhịp | Hộp thuộc vùng xe S03 ở 2 / 8 Hz | Cảnh báo xe |
|---|---:|---:|---:|---:|---:|
| YOLOv8n | 15/16 | 15/16 | 2/3 | 0 / 0 | 0 |
| YOLO11n | 15/16 | 15/16 | 2/3 | 1 / 2 | 0 |
| YOLO12n | 15/16 | 15/16 | 2/3 | 0 / 0 | 0 |
| YOLO26n mới | 14/16 | 15/16 | 2/3 | 1 / 1 | 0 |

Cả bốn sót biển đỏ xa 01.7. Cạnh ngắn quy đổi là 9,5 px. [Dấu vết 01.7](group_b/small_s01.csv). YOLO26n mới chỉ cảnh báo được biển Cơm tấm 07.3 khi tăng lên 8 Hz. Không có cảnh báo dư trên bảy clip theo bảng ghép này.

**S03 · gemini_generated_video_bb75d25e.mp4.** Đối chiếu biển Sửa xe 03.1 theo vị trí. Cả bốn giữ cùng ID trước và sau che khuất trong từng lượt. Ở 2 Hz, YOLO26n mới mất dấu 4 bước giữa khung 73 và 133. Tại khung 133 biển trở lại với trạng thái nghi ngờ, đến giây 8,5 mới xác nhận lại. Lượt này đã báo biển ở giây 3 và không phát hồ sơ lặp. YOLOv8n giữ tạm đủ 4 bước. Ở 8 Hz, YOLO26n mất dấu 19 bước, YOLOv8n mất 2 bước và giữ tạm 16 bước. [Bảng xe](group_b/truck.csv) · [Diễn biến](group_b/timeline.csv).

Cửa sổ đếm hộp xe chỉ gồm vị trí quy định ở khung 1–52 và 169 sau khi loại các hộp khớp mốc. Ví dụ ở khung 145, YOLOv8n có một hộp chưa ghép phía dưới bên phải, ngoài cửa sổ này. Số hộp xe bằng 0 không chứng minh đã hết nhận nhầm xe ở tầng YOLO. [Hộp chưa ghép](group_b/candidates.csv).

## 4. Tái kiểm tra

Từ thư mục dự án, dùng Python có các thư viện như trong inputs.json. Xem lại dữ liệu bằng index.html không cần máy chủ. Chạy lại phần kiểm tra cần cả hai gói kết quả gốc và traces.zip trong mỗi gói.

```powershell
$a = "docs/reports/muc_26_6_30"
python -B -X utf8 "$a/compare30.py"
python -B -X utf8 "$a/page30.py"
python -B -X utf8 "$a/verify30.py"
node "$a/check_ui.cjs" "$a/index.html"
```

Muốn đo lại toàn bộ, chọn một thư mục đầu ra mới, giữ nguyên gói ONNX đã kiểm toán. Đầu ra ban đầu của hai pha nằm ở artifacts/runs/eval_26_6_30. Không ghi đè dữ liệu gốc.

```powershell
$v = "docs/reports/muc_26_6_26"
$d = "artifacts/runs/eval_26_6_30_repeat"
$pack = "artifacts/runs/audit_26_6_29/pack_b"
python -B -X utf8 "$v/video26.py" --pack $pack --out "$d/capture" --hz 2 8
python -B -X utf8 "$v/monitor26.py" "$d/capture" --out "$d/monitor"
python -B -X utf8 "$v/report26.py" "$d/capture" --monitor "$d/monitor" --out "$d/group_b" --archive
```

[Mã băm tệp đo](group_b/checksums.json) dùng để kiểm tra thay đổi tệp trong gói. Thời gian xử lý, thời điểm tạo hồ sơ và mã băm cơ sở dữ liệu có thể khác giữa các lần chạy.
