# Mục 22.4.3 · So sánh kích thước đầu vào YOLO trên CPU

**Giữ cấu hình mặc định 640/960 với chu kỳ 16.** Không có cấu hình nào tăng tổng số biển được báo đúng. 960 cố định loại được một báo nhầm nhưng giảm số biển báo đúng từ 40 xuống 39, đồng thời tăng 83,58% thời gian CPU. Thử nghiệm này chưa cho thấy lợi thế về số cảnh báo của mặc định so với 640 cố định.

[Mở bảng lọc 46 nhãn](Doi_chieu_640_960.html) · [Tổng hợp CSV](verified/summary.csv) · [Đối chiếu theo biển](verified/objects.csv)

## Cách đo

[ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:94–97, src/tracking/tracker.py:202–225, scripts/compare_scale.py:24–86]

- Thử 640 cố định, 960 cố định và hai lịch 640/960. Mặc định xét nâng lên 960 mỗi 16 lượt suy luận nếu có track trong ROI vừa quan sát với điểm dưới 0,42, đồng thời quét 960 mỗi 32 lượt. Biến thể chu kỳ 4 dùng các mốc 4 và 8. Đây là số lượt AI, không phải số khung nguồn.
- Giữ nguyên mô hình, ByteTrack, ROI toàn khung khi suy luận, các ngưỡng và Ground Truth v1.0. Sáu video AI 1280 × 720, mỗi video 10 giây và 240 khung. Bỏ qua hai khung sau mỗi lần suy luận. Chấm 46 nhãn theo `object_alert_v3`.
- Mỗi cấu hình chạy hai lượt, đảo thứ tự ở lượt sau. Đối chiếu yêu cầu từng lần với tensor vào ONNX Runtime. Cả 3.840 lần khớp cạnh dài 640 hoặc 960. Hình vào thực tế rộng × cao là 640 × 384 hoặc 960 × 544. Tệp JSON lưu chiều cao trước chiều rộng.
- Thời gian CPU là tổng thời gian xử lý của tiến trình trên các luồng. Thời gian chạy là thời gian trôi qua cộng cho sáu vòng xử lý video, không khóa nhịp, không lưu ảnh, không gồm toàn bộ thời gian khởi tạo và xuất báo cáo. Bộ đo có ghi kích thước đầu vào. Các lần chạy truy nguyên điều kiện xác nhận tách khỏi phép đo này.

## Đối chứng trên cùng mẫu

[SỐ LIỆU THỰC NGHIỆM: [lượt 1](verified/round_1.json), [lượt 2](verified/round_2.json), [mã băm và môi trường](verified/summary.json)]

| Cấu hình | Số lần 960 trên 480 | TP / FP / FN / TN | Precision | Recall | F1 | CPU trung vị (s) | Thời gian chạy trung vị (s) |
|---|---:|---|---:|---:|---:|---:|---:|
| Mặc định | 22 | 40 / 1 / 4 / 2 | 97,56% | 90,91% | 94,12% | 144,844 | 21,484 |
| 640 cố định | 0 | 40 / 1 / 4 / 2 | 97,56% | 90,91% | 94,12% | 149,125 | 21,552 |
| Chu kỳ 4 | 87 | 40 / 1 / 4 / 2 | 97,56% | 90,91% | 94,12% | 174,445 | 25,428 |
| 960 cố định | 480 | 39 / 0 / 5 / 2 | 100% | 88,64% | 93,98% | 265,898 | 38,532 |

Hai lượt của từng cấu hình cho cùng kết quả từng nhãn và cùng danh sách cảnh báo. Khi ghép cảnh báo theo vị trí với IoU ≥ 0,50, 960 cố định thêm hai vị trí và mất bốn vị trí so với mặc định, gồm ba biển dương và một báo nhầm T11 video 6. Chu kỳ 4 tăng 20,44% thời gian CPU, có cảnh báo ở video 6 muộn hơn 54 khung (2,25 giây) so với mặc định.

## Vì sao từng biển đổi kết quả

[SỐ LIỆU THỰC NGHIỆM: [truy nguyên 7 biển](verified/diagnostics.json), [kết quả từng track](verified/objects.csv)]

| Nhãn | Mẫu thấy trên track ghép, mặc định → 960 | Điều kiện xác nhận |
|---|---:|---|
| V1_OBJ_6 | 34 → 7 | Mặc định tích lũy đến 3,625 giây nhưng thiếu mật độ. 960 chỉ đạt 0,625 giây. |
| V3_OBJ_16 | 39 → 79 | Từ 2,625 giây lên 9,625 giây. 960 xác nhận được. |
| V3_OBJ_17 | 25 → 57 | 960 đạt 6,375 giây nhưng điểm trung bình cao nhất khi xét xác nhận chỉ 0,36351. |
| V6_OBJ_13 | 46 → 80 | Điểm trung bình cao nhất khi đủ điều kiện khác tăng từ 0,30080 lên 0,50911. Biển được xác nhận ở 960. |
| V4_OBJ_4 | 77 → 78 | 960 đạt 9,5 giây nhưng điểm cao nhất khi xét xác nhận là 0,39787, dưới 0,40. |
| V6_OBJ_11 | 78 → 2 | 960 tích lũy được 0,125 giây trên track ghép. |
| V6_OBJ_14 | 80 → 80 | 960 quan sát đủ 80 lượt nhưng điểm trung bình cao nhất khi xét xác nhận là 0,33868. |

[ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:174–182, 307–326, 431–443, scripts/trace_scale.py:15–63] Mỗi dòng theo track bộ chấm chọn. Số mẫu không phải số lần YOLO sinh hộp thô. Điểm trung bình khi xét xác nhận chỉ tính tại các lượt đủ thời lượng, mật độ và thời gian đứng yên. Điểm trung bình cả clip trong CSV có thể khác.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Chỉ có hai lượt đo trên CPU Windows, sáu clip mô phỏng và hai nhãn âm. Không suy ra ưu thế tốc độ từ chênh lệch nhỏ giữa 640 và mặc định. Precision 100% của 960 chỉ áp dụng cho mẫu này. Chưa đo Pi 4, chưa có CCTV thực địa. Không điều chỉnh ngưỡng 0,40 theo một trường hợp sát biên.

## Tái lập trên PowerShell

Dùng thư mục đầu ra mới. Lệnh đầu tạo JSON cho từng lượt và tổng hợp. Lệnh thứ hai chạy lại các clip có biển cần truy nguyên và đối chiếu từng dòng với lượt đầu trước khi xuất `diagnostics.json`.

```powershell
$py = '.venv-demo/Scripts/python.exe'
$out = 'artifacts/runs/recheck_22_4_3'
& $py -B -X utf8 -u scripts/compare_scale.py $out --repeats 2
& $py -B -X utf8 -u scripts/trace_scale.py $out
& $py -B -X utf8 -m pytest -q tests/test_compare_scale.py
```
