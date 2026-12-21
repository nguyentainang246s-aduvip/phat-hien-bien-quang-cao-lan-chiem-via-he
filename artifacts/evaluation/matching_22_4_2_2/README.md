# 22.4.2.2 · Ghép Ground Truth theo từng lượt quan sát

**Kết luận** — Giữ cấu hình chạy hiện tại. Dùng `object_alert_v3` khi đánh giá mới. F1 mặc định vẫn là 94,12%. Điểm của hai cấu hình thử nghiệm thay đổi do ghép lại đúng một nhãn trên mỗi cấu hình. Không dùng kết quả này để tuyên bố bộ phát hiện đã nhận diện thêm biển.

## Biển trắng phía sau bảng bún ở video 4

[SỐ LIỆU THỰC NGHIỆM: [summary.json](summary.json) · profiles.match90.changed_pairs và profiles.no_fuse.changed_pairs]

Nhãn `V4_OBJ_4` có hộp [445, 265, 466, 316] trong khoảng 0–10 giây. Mỗi clip có 240 khung và 80 lượt suy luận. T10 xuất hiện tại F142, F190, F238. Đó cũng là ba lượt duy nhất T7 vắng mặt. Phương pháp cũ xem khoảng F142–F238 như một đoạn kéo dài 4 giây nên T10 được tính IoU thời gian 0,40 dù chỉ có ba mẫu.

| Track | Mẫu trong nhãn | IoU không gian | IoU thời gian v2 | IoU thời gian v3 | Điểm ghép v2 | Điểm ghép v3 |
|---|---:|---:|---:|---:|---:|---:|
| T7 | 77/80 | 0,418 | 0,975 | 0,9625 | 1,056 | **1,052** |
| T10 | 3/80 | 0,880 | 0,400 | 0,0375 | **1,072** | 0,963 |

IoU v3 trong bảng tính trực tiếp từ số lượt. Tệp máy đọc làm tròn IoU đến ba chữ số thập phân sau khi tính điểm. V2 ghép T10 chưa xác nhận vào nhãn, tính một FN và tính thêm một FP cho T7 chưa ghép. V3 ghép T7, chấm một TP. T10 chưa xác nhận nên không sinh FP.

## Quy tắc áp dụng cho mọi nhãn

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:243–263, 307–325, src/evaluation/scoring.py:74–159]

- G là tập các lượt chạy AI có thời điểm nằm trong khoảng nhãn, gồm cả hai đầu mút. T là tập các lượt thực sự thấy track trong clip. Hộp duy trì khi che khuất không được tính vào T. Khung bỏ qua do frame skip không thuộc tập lượt suy luận.
- IoU thời gian = |G ∩ T| / |G ∪ T|. Nếu không có mẫu chung, loại cặp. Chỉ tính trung vị IoU không gian và vị trí tâm từ các hộp trong phần giao. Một track một mẫu vẫn có thể khớp một nhãn ngắn.
- Giữ nguyên trọng số và ngưỡng hình học. Điểm = 0,4 × IoU không gian + 0,3 × max(0, 1 − khoảng cách tâm theo px / 1000) + 0,3 × IoU thời gian + 0,3 nếu tâm nằm trong hộp nhãn. Điểm tối đa là 1,3.
- Ghép một-một bằng thuật toán Hungarian, ưu tiên số cặp hợp lệ rồi đến tổng điểm. Không dùng trạng thái CONFIRMED, nhãn dương/âm hoặc ID kỳ vọng để chọn cặp. Dữ liệu cũ thiếu cả lịch sử lượt và mốc suy luận dùng cách tính khoảng của v2 để đối chứng.

## Kết quả trên 6 video mô phỏng AI

[SỐ LIỆU THỰC NGHIỆM: [566 dòng chấm v2 và v3](objects.csv), [thông số, mã băm đầu vào và kết quả từng cấu hình](summary.json)]

| Cấu hình | Số cảnh báo | TP / FP / FN / TN v2 | TP / FP / FN / TN v3 | F1 v2 | F1 v3 |
|---|---:|---|---|---:|---:|
| default | 41 | 40 / 1 / 4 / 2 | 40 / 1 / 4 / 2 | 94,12% | 94,12% |
| match85 | 41 | 40 / 1 / 4 / 2 | 40 / 1 / 4 / 2 | 94,12% | 94,12% |
| match90 | 41 | 39 / 2 / 5 / 2 | 40 / 1 / 4 / 2 | 91,76% | 94,12% |
| no_fuse | 41 | 39 / 2 / 5 / 2 | 40 / 1 / 4 / 2 | 91,76% | 94,12% |
| high12 | 41 | 40 / 1 / 4 / 2 | 40 / 1 / 4 / 2 | 94,12% | 94,12% |
| high12_no_fuse | 41 | 40 / 1 / 4 / 2 | 40 / 1 / 4 / 2 | 94,12% | 94,12% |

Mỗi cấu hình chạy một lượt trên 6 video. Hai bộ chấm nhận cùng kết quả bám vết. Đã đối chiếu kết quả v2 với mã trước sửa và [lượt 1 mục 22.4.2](../bytetrack_22_4_2/round_1.json). Các cảnh báo khớp theo từng cấu hình đến ID, khung và hộp. Ba lượt kiểm tra riêng cấu hình mặc định cho cùng 40 TP, 1 FP, 4 FN và 2 TN. T11 video 6 vẫn là FP.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Tất cả 46 nhãn trong bộ này kéo dài trọn clip. Khoảng nhãn ngắn và có khoảng trống được kiểm tra bằng dữ liệu giả lập trong pytest. Các lần chạy lại cùng video không tăng số mẫu độc lập. Kết quả ghép dựa trên hộp và thời gian, chưa có nhãn định danh theo từng khung để xác nhận T7 và T10 là cùng vật thể. Hệ thống vẫn chấm trạng thái cao nhất của track trong clip, chưa chấm thời điểm từng sự kiện. Chưa đo trên CCTV thực địa hay Pi 4.

## Tái lập từ thư mục dự án

Dùng đường dẫn mới cho mỗi lần đo. Tùy chọn `--reuse` chỉ dùng với thư mục raw đã thu ở lệnh đầu và thư mục báo cáo mới.

```powershell
$py = '.venv-demo/Scripts/python.exe'
$out = 'artifacts/runs/recheck_22_4_2_2'
& $py -B -X utf8 scripts/compare_matching.py "$out/raw" "$out/report"
& $py -B -X utf8 -u src/evaluation/evaluate_videos.py --out-dir "$out/default"
& $py -B -X utf8 -m pytest -q tests/test_evaluation_scoring.py tests/test_video_time.py tests/test_six_video_eval.py
```
