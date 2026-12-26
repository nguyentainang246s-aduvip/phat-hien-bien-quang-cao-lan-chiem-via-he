# Chấm cảnh báo theo từng biển trên 11 video mô phỏng

**YOLO11n v15 · object_alert_v4 · IoU trung vị ≥ 0,50**

[Báo cáo Word](Ket_qua_11_video_IoU_050.docx) · [PDF](Ket_qua_11_video_IoU_050.pdf) · [Điểm từng cảnh](results/scores.csv) · [Đối chiếu từng biển](results/objects.csv) · [12 FN](results/misses.csv) · [Mã băm đầu vào](results/summary.json)

## Kết quả gộp

| Đợt | Clip | TP | FP | FN | TN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 6 | 33 | 4 | 12 | 5 | 89,19% | 73,33% | 80,49% |
| B | 5 | 6 | 0 | 0 | 6 | 100% | 100% | 100% |
| Gộp | 11 | 39 | 4 | 12 | 11 | 90,70% | 76,47% | 82,98% |

[SỐ LIỆU THỰC NGHIỆM: results/scores.csv, results/objects.csv] Có 62 nhãn, gồm 51 biển vi phạm và 11 biển hợp lệ. Ghép được 47 nhãn với đường bám. Có 43 cảnh báo, trong đó 4 cảnh báo không ghép được, tạo thêm 4 dòng FP. Hai cảnh đã duyệt trống H01 và H11 không tạo TN. Dòng gộp tính trực tiếp từ số đếm. Các ô tỷ lệ thiếu mẫu số được để trống.

## Quy tắc chấm

1. Trong từng video, với mỗi cặp nhãn và đường bám, chỉ xét hộp quan sát thực có thời điểm thuộc khoảng nhãn, kể cả hai đầu.
2. Lấy trung vị IoU của từng hộp với hộp nhãn, giữ cả giá trị 0. Cặp thiếu quan sát không được ghép.
3. Loại cặp có trung vị dưới 0,50 trước khi làm tròn. Ghép một-một sao cho số cặp hợp lệ nhiều nhất, sau đó tối đa tổng IoU trung vị. Không dùng trạng thái, ID kỳ vọng hay điểm tin cậy để chọn cặp.
4. Đường bám từng đạt `CONFIRMED` trong clip đóng góp TP nếu ghép nhãn vi phạm, FP nếu ghép nhãn hợp lệ hoặc không ghép. Nhãn thiếu cảnh báo tương ứng đóng góp FN nếu vi phạm, TN nếu hợp lệ. TN không chứng minh hệ thống đã nhìn thấy biển.

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:51–140,160–268] Trong tệp đối chiếu, đọc `match_score` cho cặp đã ghép. Giá trị `spatial_iou` bằng 0 trên dòng không ghép chỉ là giá trị mặc định. Muốn rà các hộp bị loại, xem `misses.csv`.

## Vì sao có 12 FN?

[SỐ LIỆU THỰC NGHIỆM: results/misses.csv, results/objects.csv, ../muc_26_6_50/results/proof/H03.json]

| Nhãn | Quan sát trong bản ghi | Cách kiểm tra tiếp |
| --- | --- | --- |
| H03_08, H04_06, H06_07, H06_09 | Bốn đường bám đã xác nhận có IoU trung vị lần lượt 0,469, 0,440, 0,491, 0,489. Mỗi trường hợp tạo một FN và một FP. | Đối chiếu quy ước vẽ chân và khung biển với hộp bám. Giữ nguyên nhãn đã duyệt trong phép đo này. |
| H03_05 | Khớp đường bám 6, IoU trung vị 0,650. Cả 20 lượt đều có tỷ lệ giao với vỉa hè từ 20,5% đến 27,1%, dưới mức 30%. Trạng thái NORMAL. | Rà đường biên ROI ở cảnh này. Tỷ lệ giao vỉa hè khác với IoU ghép nhãn. |
| H02_08, H06_08 | IoU lớn nhất trên mọi hộp lần lượt là 0,344 và 0,044. Đường bám 8 ở H06 cũng xuất hiện gần H06_07. | Kiểm tra khả năng nhầm biển bên cạnh trước khi kết luận nhận diện đúng đối tượng. |
| H02_07, H02_11, H02_12, H02_13, H06_06 | Không có hộp quan sát lưu trong đường bám giao với nhãn. | Cần xem đầu ra thô của bộ phát hiện để phân biệt thiếu phát hiện với bị lọc trước khi ghi đường bám. |

`candidate_id` chỉ là đường bám có trung vị cao nhất trong các đường bám có ít nhất một hộp giao nhãn. Cột này được tính sau khi chấm, có thể lặp lại giữa các nhãn và không thay đổi điểm. `max_iou_any_track` là IoU lớn nhất ở bất kỳ lượt quan sát nào trong cửa sổ nhãn.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Nếu thử tăng Recall trên Pi 4, ưu tiên rà ROI và cách đặt hộp trước. Sau đó thử cắt một vùng nhỏ ở nhịp thưa trên tập phát triển riêng. Đo thêm FP, độ trễ p95, RAM và nhiệt độ trên thiết bị. Không hạ đồng loạt ngưỡng và không dùng 11 clip này để vừa chỉnh vừa báo cáo kết quả độc lập.

## Cách kiểm chứng

Từ thư mục gốc, dùng môi trường Python của dự án và chọn một thư mục đầu ra chưa tồn tại.

```powershell
python -B docs/reports/cham_iou_v4/rescore.py artifacts/runs/kiem_chung_v4
python -B docs/reports/muc_26_6_50/verify50.py
```

Lệnh đầu dùng bộ chấm hiện tại trên các đường bám đã lưu, không chạy lại YOLO. Cần giữ [nhãn A](../muc_26_6_43_48/reviewed_6/labels.json), [nhãn B](../muc_26_6_50/labels_B.json), [khóa đầu vào](../muc_26_6_50/lock50.json) và [thư mục kết quả gốc](../muc_26_6_50/results/) gồm tệp kiểm tra, bảng đối chứng và 11 bản ghi H01–H11. Chương trình kiểm tra SHA-256 và đối chiếu từng cặp ghép với phép đo bổ sung ở ngưỡng 0,50 đã lưu. Lệnh thứ hai tính lại bằng chương trình đối chứng riêng.

Bộ 6 video mặc định của Dashboard khác đợt A. Bộ khởi chạy cấu hình thực nghiệm `launch_v15.py` chỉ nhận trọn bộ mã nguồn đã khóa hoặc trọn bộ cập nhật v4. Các lệnh tái chạy thí nghiệm gốc có kiểm tra khóa 43 vẫn yêu cầu đúng phiên bản gốc.

Phép chấm này sử dụng lại 110 giây video mô phỏng. Nhóm chọn ngưỡng chính sau khi đã xem kết quả. Khi viết báo cáo, ghi rõ đây là phân tích lại và cần dữ liệu mới để kiểm chứng độc lập.
