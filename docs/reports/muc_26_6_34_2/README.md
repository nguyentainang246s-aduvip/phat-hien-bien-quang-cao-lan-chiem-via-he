# 26.6.34.2 · Đối chiếu khả năng duy trì ID của ByteTrack

[Bảng tương tác](index.html) · [48 tổ hợp](summary.csv) · [Thay đổi từng biển](changes.csv) · [Kiểm tra](verification.txt)

**Giữ nguyên cấu hình đang chạy.** Tăng `match_thresh` từ 0,80 lên 0,90 giúp bám liên tục hơn trên nhóm video này. Cả bốn mô hình giữ nguyên số TP, FP và FN. Chỉ đưa 0,90 vào danh sách thử phối hợp sau này. Chưa có lý do đổi mặc định hoặc huấn luyện lại từ kết quả này.

## Thiết kế

Thử trên bốn ONNX nhóm B của `v15_1_final`, cùng 13 video AI của [26.6.30](../muc_26_6_30/README.md). Mỗi lần thay một tham số so với [ByteTrack gốc](../../../configs/bytetrack_custom.yaml). Giữ nguyên [ngưỡng xác nhận 0,40](../../../configs/settings.yaml#L50), điểm khởi động của hệ thống 0,22, điểm duy trì 0,08, kiểm tra ROI, tắt cắt ROI, tự chuyển 640/960, MotionFilter, xác nhận 3 giây, mật độ 75% và khử trùng 60 giây. Không kết hợp với ngưỡng ở mục 26.6.34.1. [Kế hoạch và tiêu chí](plan.json).

Sáu video GT v1.1 có 43 biển dương và 2 âm. Mỗi hàng sau cộng bốn lượt chấm trên cùng 43 biển dương. 149 lượt TP không đại diện cho 149 biển độc lập. Bảy video tình huống được tách riêng. Nhịp chính 2 Hz lấy một khung mỗi 12 khung ở nguồn 24 FPS. Nhịp 8 Hz đo độ nhạy.

| Cấu hình | TP/FP/FN 2 Hz | Lượt thật 2 Hz | Đổi ID 2 Hz | Lượt thật 8 Hz | Đổi ID 8 Hz |
|---|---|---:|---:|---:|---:|
| Gốc | 149/1/23 | 3.150 | 10 | 12.654 | 18 |
| [Ghép 0,85](match85.yaml) | 148/2/24 | 3.190 | 7 | 12.772 | 18 |
| [Ghép 0,90](match90.yaml) | 149/1/23 | 3.200 | 1 | 12.809 | 14 |
| [Vòng đầu từ 0,25](high25.yaml) | 149/1/23 | 3.132 | 9 | 12.656 | 18 |
| [Vòng đầu từ 0,30](high30.yaml) | 149/1/23 | 3.105 | 9 | 12.572 | 18 |
| [Tắt fuse_score](iou.yaml) | 149/1/23 | 3.207 | 1 | 12.868 | 20 |

Ở 8 Hz, cả sáu cấu hình có 149 TP, 1 FP và 23 FN. [Kết quả GT](gt.csv) · [Ghép chính thức](official.csv) · [Cảnh báo](events.csv).

Theo [measure.py](../muc_13_5/measure.py#L42), một lượt thật là một bước suy luận có track đang quan sát, ID dương, ghép vị trí với nhãn bằng IoU từ 0,30. Không tính hộp giữ tạm. Nếu nhiều hộp khớp một nhãn, chọn IoU cao nhất. Đổi ID là số lần ID sau xử lý của hệ thống thay đổi giữa hai lần thấy cùng mốc. Đây là chỉ báo theo hộp tham chiếu tĩnh, chưa phải chỉ số IDSW chuẩn tính trên nhãn từng khung. Cột shared_ids đếm các ID từng khớp hơn một nhãn dương trong cùng clip. Chấm TP/FP/FN bằng [bộ ghép một-một theo cả track](../../../src/evaluation/scoring.py#L109).

## Kết quả đáng chú ý

| Mô hình, 2 Hz | Lượt thật gốc → 0,90 | Đổi ID gốc → 0,90 | TP/FP/FN ở cả hai mức | F1 ở cả hai mức |
|---|---:|---:|---|---:|
| YOLOv8n | 795 → 803 | 0 → 0 | 38/0/5 | 93,83% |
| YOLO11n | 795 → 812 | 9 → 0 | 38/0/5 | 93,83% |
| YOLO12n | 790 → 798 | 0 → 0 | 37/0/6 | 92,50% |
| YOLO26n | 770 → 787 | 1 → 1 | 36/1/7 | 90,00% |

- **Hai biển cạnh nhau ở video 3.** Với YOLO11n tại 2 Hz, V3_OBJ_15 và V3_OBJ_16 chiếm cả 9 lần đổi ID gốc. Ở 0,90, mỗi biển giữ được một ID riêng trong 20/20 bước. Ở 8 Hz, số lần đổi giảm từ 16 xuống 12, vẫn có một ID khớp cả hai vị trí. Riêng YOLO26n mất một lượt thật trên V3_OBJ_15 ở mỗi nhịp dù tổng số lượt tăng. [Dữ liệu từng mốc](items.csv).
- **Vì sao loại 0,85?** Ở 2 Hz, YOLO11n phát cảnh báo ID 7 tại khung 73 gần V3_OBJ_16 với IoU 0,4732. ID 7 còn xuất hiện gần V3_OBJ_15 trong cùng clip. Bộ ghép chính thức chọn ID 9 chưa xác nhận cho V3_OBJ_16, nên có một FN và một FP ngoài cặp ghép. Không đủ căn cứ để gọi đây là một vật thể nền mới. Giữ nguyên cách chấm. FP cũ của YOLO26n trên video 6 vẫn xuất hiện tại mọi cấu hình.
- **Chi phí ghép và điểm xác nhận khác nhau.** Trong Ultralytics 8.4.152 cài tại máy đo, `trackers/byte_tracker.py` dòng 375–376 và 510–511 gọi ghép vòng đầu. Với `fuse_score`, `trackers/utils/matching.py` tính chi phí bằng 1 − IoU × điểm phát hiện. Mức 0,80 là giới hạn chi phí, chú thích IoU trong YAML dễ gây nhầm. Vòng hai dùng riêng IoU với chi phí giới hạn 0,5, chỉ ghép track đang hoạt động còn dư. Tăng `track_high_thresh` chuyển một số hộp sang vòng này. [Mã kết nối của dự án](../../../src/tracking/session_bytetrack.py#L15).
- **V5_OBJ_3, YOLO26n, 2 Hz.** Khung 13 có điểm 0,21721 và chi phí ghép tốt nhất 0,83251. Bản gốc bỏ cặp này, còn mức 0,90 nối được ID 6. Lượt thật tăng từ 6 lên 17 trên 20 bước. Thời gian tối đa tăng từ 1 lên 6 giây. Bảy bước đủ điều kiện xét đều bị chặn ở [ngưỡng trung bình](../../../src/tracking/verifier.py#L428), cao nhất 0,32055.
- **V6_OBJ_8, YOLO26n, 2 Hz.** Mức 0,90 vẫn chỉ có 4 lượt thật. Tắt ghép điểm tăng lên 11 lượt, tích lũy tối đa 3,5 giây, trung bình cao nhất ở hai lần bị chặn là 0,29679. Tắt ghép điểm gây thêm đổi ID ở 8 Hz trên YOLOv8n và YOLO12n. [360 dòng chẩn đoán](diagnostics.csv) ghi chi phí thấp nhất trong các cặp vòng đầu có vị trí khớp, không phải chi phí cuối của toàn bộ phép ghép.

## Kiểm tra tình huống và giới hạn

[Bảy cảnh](regression.csv) giữ nguyên kết quả. Tại 2 Hz, YOLOv8n, YOLO11n và YOLO12n đạt 15/16, YOLO26n đạt 14/16. Ở 8 Hz cả bốn đạt 15/16. Không phát sinh cảnh báo thừa. [S03](truck.csv) không có cảnh báo trong vùng xe tải đánh dấu, ID trước và sau che khuất trùng nhau, biển 03.1 phát một lần mỗi lượt. Điều này không đảm bảo detector hết nhận nhầm phương tiện. Toàn bộ clip đã dùng khi phát triển, chưa đo CCTV thực địa, Pi 4 hoặc tập test ảnh.

[run35.py](run35.py) dùng đầu ra YOLO đã kiểm tra của 26.6.30, chạy lại ByteTrack thật, ghép ID của dự án, xác minh và chấm điểm. Kiểm tra mốc gốc trên 104 lượt với từng hộp ByteTrack, đầu vào xác minh của 26.6.34.1, trạng thái và sáu bảng gốc. Khi [lịch chuyển 640/960](../../../src/tracking/tracker.py#L206) đổi, chạy lại ONNX tại khung và kích thước yêu cầu. 56 lượt đổi kích thước so với gốc dùng 26 kết quả bổ sung khác nhau [lưu tại đây](alternate.json). Tổng cộng 624 lượt phát lại, 30.720 bước. Không dùng thời gian replay để báo FPS.

[monitor35.py](monitor35.py) và [spot35.py](spot35.py) kiểm tra chọn lọc qua main.py thật, gồm [23 lượt ở 2 Hz](monitor.csv) và [3 lượt ở 8 Hz](extra8.csv). So các hộp, ID, điểm, trạng thái, thời gian tích lũy và cảnh báo trên 700 bước. Kiểm tra 147 hồ sơ trong SQLite riêng và 441 ảnh. Chỉ các lượt này có kiểm chứng ghi hồ sơ mới. [Bằng chứng nguồn](proof.json) · [Kết quả kiểm tra](verification.txt).

Chạy lại từ gốc dự án trong môi trường đo của mục 26.6.30, có đủ video, gói ONNX nhóm B, thư viện và báo cáo 26.6.30–34.1. Lệnh tái tạo cập nhật tệp mục này. Muốn kiểm tra bản đã lưu trên máy đo, chỉ chạy verify35.py và kiểm thử giao diện tùy chọn.

```powershell
$a = "docs/reports/muc_26_6_34_2"
foreach ($script in "run35", "diagnose35", "monitor35", "spot35", "page35", "verify35") {
    python -B -X utf8 "$a/$script.py"
    if ($LASTEXITCODE -ne 0) { throw $script }
}
# Cần Playwright với Chromium hoặc EDGE_PATH
node "$a/check_ui.cjs"
```
