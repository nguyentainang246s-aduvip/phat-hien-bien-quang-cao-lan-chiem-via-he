# 26.6.34.1 · Ngưỡng tin cậy trung bình để xác nhận biển

[Bảng tương tác và chín ảnh hồ sơ](index.html) · [Kết quả theo mô hình](summary.csv) · [Quy tắc](plan.json) · [Kiểm tra](verification.txt)

**Đề xuất 0,37 cho phép thử chung tiếp theo.** Tại 2 Hz, ba mô hình nhận thêm mỗi mô hình một biển đúng, không phát sinh FP mới so với 0,40. Nếu chỉ xét YOLOv8n, mức 0,33 đáng kiểm chứng độc lập vì đạt 40 TP, 0 FP và 3 FN. Các phép thử đều dùng bốn ONNX nhóm B huấn luyện với `v15_1_final`. Chưa chốt mô hình, chưa đổi mặc định [0,40 trong cấu hình](../../../configs/settings.yaml#L50).

## 1. Đo điều gì?

Mỗi khi một biển có đủ thời gian và mật độ quan sát hợp lệ, bộ xác minh còn kiểm tra độ tin cậy trung bình của chuỗi. Cùng một biển có thể đạt 0,48 trên một khung và chỉ đạt trung bình 0,35. Hạ ngưỡng trung bình cho phép chuỗi như vậy được xác nhận sớm hơn hoặc lần đầu được xác nhận. Biển không có track thật hoặc chưa đủ thời gian vẫn không qua được các bước trước.

- [Mã kiểm tra thời gian và mật độ](../../../src/tracking/verifier.py#L174) và [cách tính trung bình, so ngưỡng, khử trùng](../../../src/tracking/verifier.py#L417). Dùng chuỗi mẫu hợp lệ của bộ xác minh. Điểm tại một khung, điểm trung bình cả track trong bảng chấm và phần trăm diện tích giao in trên ảnh là ba đại lượng khác nhau.
- [Kế hoạch quét](plan.json) chỉ thay `temporal.min_avg_confidence` từ 0,40 đến 0,30, bước 0,01. Giữ nguyên ngưỡng detector, ByteTrack, chuyển 640/960, đầy đủ ROI khi kiểm tra không gian, tắt cắt ROI trước suy luận, xác nhận 3 giây, mật độ 75%, khoảng ngắt tối đa 1,5 giây, khử trùng 60 giây và bộ lọc chuyển động. Xem [cách ghi đè riêng trong RAM](../../../src/utils/config_loader.py#L135).
- Sáu video có [nhãn v1.1](../../../configs/ground_truth/v1.1/labels.json), 43 dương và 2 âm. [Bộ chấm](../../../src/evaluation/scoring.py) ghép một-một theo track, tính cả track xác nhận không ghép được vào FP. F1 = 2TP / (2TP + FP + FN) trên tổng sáu video. Cạnh ngắn quy đổi dưới 16 px ở ảnh cạnh dài 640 được tính là biển nhỏ. Có 9 biển như vậy trong 43 nhãn dương.
- Bảy video tình huống dùng 16 mốc trong vùng, 7 mốc ngoài, 1 di chuyển và 5 cần xem xét. Chấm riêng theo [quy ước 26.6.26](../muc_26_6_26/score26.py). Cảnh S03 dùng cửa sổ xe đã đánh dấu. Giữ 2 Hz làm nhịp chính và 8 Hz làm kiểm tra độ nhạy, trên nguồn 24 FPS. Không gộp hai nhịp hoặc bốn mô hình thành các mẫu độc lập.

## 2. Kết quả trên sáu video có nhãn

| Mô hình | TP/FP/FN gốc | F1 gốc | TP/FP/FN ở 0,37 | F1 ở 0,37 | Biển nhỏ trước → sau | Biển nhận thêm ở 2 Hz |
|---|---|---:|---|---:|---|---|
| YOLOv8n | 38/0/5 | 93,83% | 38/0/5 | 93,83% | 7 → 7 | Không có |
| YOLO11n | 38/0/5 | 93,83% | 39/0/4 | **95,12%** | 7 → 7 | [V1_OBJ_6](examples/37_B_11n_video_test_V1_OBJ_6.jpg) |
| YOLO12n | 37/0/6 | 92,50% | 38/0/5 | 93,83% | 6 → 7 | [V4_OBJ_5](examples/37_B_12n_videotest4_V4_OBJ_5.jpg) |
| YOLO26n | 36/1/7 | 90,00% | 37/1/6 | 91,36% | 6 → 7 | [V6_OBJ_14](examples/37_B_26n_videotest6_V6_OBJ_14.jpg) |

Các số tổng hợp trong bảng trùng nhau ở 2 Hz và 8 Hz. Tại 2 Hz, YOLOv8n báo V6_OBJ_14 ở khung 73 thay cho khung 133, sớm 2,5 giây, nên TP vẫn giữ nguyên. YOLO26n còn một [FP trên video 6](examples/37_B_26n_videotest6_UNMATCHED.jpg), khung 73, ID 10, trung bình 0,44893. Đây là trường hợp cũ ở cả hai nhịp.

**Vì sao chọn 0,37?** Với từng mô hình và cả hai nhịp, loại mức làm mất nhãn dương đã đúng hoặc mất cảnh báo đúng, tạo FP hay sự kiện thừa mới, cảnh báo lặp, báo xe S03 hoặc không khôi phục cùng ID và một cảnh báo cho biển 03.1. Trong số mức đạt, ưu tiên nhiều lượt TP tăng thêm nhất ở 2 Hz. Nếu hòa, lấy ngưỡng cao hơn. Đây là quy tắc chọn ngưỡng cho bước phát triển. [Quy tắc chọn mô hình 26.6.27](../muc_26_6_27/README.md) vẫn được giữ riêng.

| Ngưỡng | ΔTP 2 Hz | ΔFP 2 Hz | ΔTP 8 Hz | ΔFP 8 Hz | Nhận xét |
|---|---:|---:|---:|---:|---|
| 0,40–0,39 | 0 | 0 | 0 | 0 | Chưa tăng TP trên sáu clip |
| 0,38 | +2 | 0 | 0 | 0 | Chỉ tăng ở 2 Hz |
| **0,37** | **+3** | **0** | +3 | 0 | Ưu tiên khi hòa ở 2 Hz |
| 0,36 | +3 | 0 | +4 | 0 | Thêm V5_OBJ_3 của YOLO26n ở 8 Hz |
| 0,35 | +3 | +1 | +4 | 0 | YOLO26n thêm FP ở 2 Hz |
| 0,34 | +4 | +1 | +5 | 0 | Còn FP mới ở 2 Hz |
| 0,33 | +5 | +1 | +6 | +1 | YOLO26n thêm FP ở cả hai nhịp |
| 0,32 | +5 | +1 | +7 | +1 | Vẫn có FP mới |
| 0,31–0,30 | +5 | +2 | +7 | +2 | YOLO11n cũng thêm FP |

Các chênh lệch trên là tổng số thay đổi theo bốn mô hình so với 0,40, theo [options.csv](options.csv). [Từng quyết định](official.csv) · [Từng cảnh báo](events.csv) · [Từng biển và mốc](items.csv) · [Biển thêm hoặc báo sớm](changes.csv). Cột `threshold` ghi số thập phân, `pct` ghi số phần trăm. Cột `time` là thời điểm hiển thị từ khung 1 ở giây 0. Cột `verifier_time` là mốc video thực tế chuyển vào bộ xác minh.

## 3. Trường hợp cần xem riêng

**YOLOv8n ở 0,33.** Đây là khảo sát bổ sung sau khi xem lưới. Ở 2 Hz, 0,34 cho 39 TP, từ 0,33 đến 0,30 cùng đạt 40 TP, 0 FP và 3 FN. Mức 0,33 là mức cao nhất trong nhóm đạt 40 TP. Precision 100%, recall 93,02%, F1 **96,39%**, biển nhỏ 8/9 và 15/16 mốc tình huống ở cả hai nhịp. Hai biển được thêm tại 2 Hz là [V3_OBJ_16](examples/33_B_v8n_video_test3_V3_OBJ_16.jpg) ở khung 73, trung bình 0,33041 và [V6_OBJ_11](examples/33_B_v8n_videotest6_V6_OBJ_11.jpg) ở khung 181, trung bình 0,34046. Vẫn sót V1_OBJ_6, V2_OBJ_9 và V4_OBJ_4 ở 2 Hz. Không lấy điểm tối ưu riêng này để tuyên bố thắng một mô hình khác chạy ngưỡng chung.

**Hai vị trí báo thừa khi hạ sâu.** Ở 2 Hz, YOLO26n tại 0,35 tạo [ID 5 trên video 5](examples/35_B_26n_videotest5_UNMATCHED.jpg), khung 109, trung bình 0,35147. YOLO11n tại 0,31 tạo [ID 10 trên video 6](examples/31_B_11n_videotest6_UNMATCHED.jpg), khung 157, trung bình 0,313225. Hai vị trí nằm sát biên ROI. Ghi FP vì không ghép được nhãn. Không tự bổ sung nhãn và không suy đoán loại vật thể từ hộp nhỏ. Phần trăm trên ảnh là tỷ lệ giao ROI do [EvidenceSaver](../../../src/evidence/saver.py) in lên ảnh.

**Bảy tình huống.** Ở 0,37 và 2 Hz, cả bốn đạt 15/16. YOLO26n nhận thêm [biển đỏ 01.7](examples/37_B_26n_S01_01.7.jpg), còn sót biển Cơm tấm 07.3. Ba mô hình còn lại sót 01.7. Ở 8 Hz, YOLO26n đạt 16/16. Mức 0,36 giúp YOLO26n đạt 16/16 ngay ở 2 Hz. Không có báo động trên các mốc ngoài ROI, di chuyển hoặc cần xem lại ở 11 mức. [S03](truck.csv) không phát cảnh báo tại vùng xe tải đã đánh dấu, mỗi lượt giữ cùng ID biển trước và sau che khuất, phát đúng một lần. Điều này không loại trừ việc detector sinh hộp nhầm trên xe. [Bảng bảy cảnh](regression.csv).

**Độ nhạy theo video.** [Bỏ lần lượt một trong sáu clip](sensitivity.csv) và giữ 0,37 cố định. Ở 2 Hz, YOLO11n dẫn đầu riêng trong 4/6 phép tính. Bỏ video 1 thì đồng hạng với YOLOv8n và YOLO12n. Bỏ video 3 thì đồng hạng với YOLO12n. Kết quả đủ để ưu tiên kiểm tra tiếp. Cỡ mẫu nhỏ, chỉ hai nhãn âm, video AI đã dùng khi phát triển nên chưa thể kết luận về báo giả mỗi camera mỗi ngày hay hiệu quả ngoài thực địa.

## 4. Đối chiếu đầu cuối và cách tái lập

1. [capture34.py](capture34.py) chạy lại 4 × 13 × 2 lượt ONNX trên CPU. So từng dấu vết với [bản gốc](../muc_26_6_30/group_b/traces.zip). Lưu [5.120 đầu vào trước xác minh](tracker_inputs.json.gz), gồm mốc thời gian, hộp đo trước Kalman khi có, hộp bám vết, ID, điểm và trạng thái giữ tạm. Hộp đo cần cho [kiểm tra thay đổi vị trí](../../../src/tracking/verifier.py#L336). [Mã băm](capture.json).
2. [replay34.py](replay34.py) đưa cùng chuỗi đầu vào vào [evaluate_single_video](../../../src/evaluation/evaluate_videos.py#L116) và bộ xác minh thật, tạo mới trạng thái cho mỗi ngưỡng và video. Replay thay bước giải mã và bám vết bằng dữ liệu đã ghi. Không dùng thời gian chạy replay để ước lượng FPS. [sweep34.py](sweep34.py) so ngưỡng 0,40 với toàn bộ 104 lượt cũ và sáu bảng gốc trước khi đo các ngưỡng khác. Có 1.144 lượt phát lại, 56.320 bước xác minh. [Mã băm các bảng](sweep.json).
3. [analyze34.py](analyze34.py) xét từng sự kiện thừa theo video, ID và nhãn để tránh một lỗi biến mất che đi lỗi mới. [changes.csv](changes.csv) theo dõi mốc có nhãn, [events.csv](events.csv) bao gồm cả cảnh báo ngoài cặp ghép. [sensitivity34.py](sensitivity34.py) tính lại F1 sau khi bỏ từng video và không chọn lại ngưỡng.
4. [monitor34.py](monitor34.py) chạy độc lập qua [main.py](../../../main.py#L616) với cờ `--min-avg-conf 0.37`. Mỗi lượt dùng một SQLite và thư mục ảnh riêng. Kiểm tra đúng khung, ID, hộp, thứ tự gọi lưu, trạng thái chờ duyệt, toàn vẹn DB, băm và đọc được từng ảnh. Kết quả [104 lượt](writes.csv) gồm 213 hồ sơ ở 2 Hz và 214 hồ sơ ở 8 Hz, tổng 427 hồ sơ và 1.281 ảnh thử nghiệm. Không tính các bản ghi lặp giữa các lượt như số biển độc lập. [Nhật ký đối chiếu](monitor.json).
5. [spot34.py](spot34.py) kiểm chứng bổ sung sau khi xem kết quả. YOLOv8n ở 0,33 chạy đủ 13 clip × 2 nhịp, 55 hồ sơ mỗi nhịp gồm 40 đúng GT và 15 mốc kỹ thuật. Hai lượt khác chạy riêng video 5 với YOLO26n ở 0,35 và video 6 với YOLO11n ở 0,31 tại 2 Hz để xác minh hai FP. [Bảng 28 lượt bổ sung](spot.csv) · [Nhật ký](spot.json) · [Chín ảnh mẫu và SHA-256](examples.csv). Các ngưỡng còn lại chỉ được đánh giá qua phát lại.
6. [evidence34.py](evidence34.py) kiểm tra lại cơ sở dữ liệu thử nghiệm ở chế độ chỉ đọc và sao chép nguyên tệp ảnh minh chứng. [verify34.py](verify34.py) tính lại chỉ số, kiểm tra dữ liệu và các tệp xuất. Mã băm cho phép đối chiếu với bản lưu. Thời điểm, tên tệp và băm ảnh có đóng dấu thời gian sẽ khác khi chạy mới.

Mở `index.html` tại chỗ, giữ thư mục `examples` bên cạnh. Để kiểm tra từ gốc dự án, dùng môi trường Python của mục 26.6.30 với bốn ONNX, video, cấu hình, mã nguồn và kết quả gốc còn nguyên vẹn.

```powershell
$a = "docs/reports/muc_26_6_34_1"
python -B -X utf8 "$a/test_rule34.py"
python -B -X utf8 "$a/verify34.py"
# Có thư mục artifacts/runs/sweep_26_6_34_1 trên máy đo
python -B -X utf8 "$a/verify34.py" --with-db
```

Muốn tái tạo kết quả, chạy lần lượt `capture34.py`, `sweep34.py`, `analyze34.py`, `sensitivity34.py`, `monitor34.py`, `spot34.py`, `evidence34.py`, `page34.py` rồi kiểm tra lại. Có thể tái dùng các lượt đã hoàn tất của capture và monitor. Để đo mới từ đầu, chạy trong bản sao có đủ đầu vào và chưa có thư mục trung gian mục 26.6.34.1. Tái tạo sẽ cập nhật báo cáo, cần kiểm tra lại trước khi lập danh sách băm mới. Kiểm tra giao diện tùy chọn bằng `node "$a/check_ui.cjs"` với Playwright, Chromium hoặc biến môi trường `EDGE_PATH` trỏ tới Edge.

**Giới hạn áp dụng.** Chưa đo CCTV thực địa, chưa có số đo phần cứng Pi 4, chưa mở tập test ảnh, không sửa Ground Truth và không thay đổi phần mềm giám sát. Bước tiếp theo đề xuất kiểm tra các trường hợp có hộp YOLO nhưng thiếu track thật. Giữ ngưỡng 0,40 làm đối chứng và tách phép thử liên kết khỏi phép thử hiện tại.