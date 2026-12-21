# 22.4.4 · T11 ở video 6 và giới hạn của phép thử đáy hộp

**Quyết định** — Giữ ngưỡng giao 30%, dung sai 15 px và quy tắc ít nhất một trong ba điểm đáy. Không phương án nào trong chín phép thử vừa chặn T11 vừa giữ đủ 40 biển báo đúng. T11 vẫn được tính là một FP trên bộ nhãn hiện tại.

[Mở khung 73 và thử các quy tắc](T11.html) · [Kết quả tổng hợp](summary.csv) · [Từng biển](objects.csv) · [76 lượt quan sát T11](t11.csv) · [Cảnh báo và mã băm](results.json)

## Điều gì xảy ra ở khung 73?

[SỐ LIỆU THỰC NGHIỆM: t11.csv, results.json, T11.html] Ở khung 73, hộp của T11 là [802, 317, 823, 353], rộng 21 px, cao 36 px. Đáy hộp cách biên gần nhất của ROI phải lần lượt 24,61 px, 16,08 px và 7,55 px về phía trong. Diện tích giao bằng 74,8% diện tích hộp. Qua 76 lần thấy T11, điểm gần mép nhất vẫn nằm sâu ít nhất 6,97 px trong vùng, tỷ lệ giao dao động 72,5–75,6%. Bốn lượt còn lại là hộp duy trì khi mất dấu, không được cộng vào số mẫu.

[SỐ LIỆU THỰC NGHIỆM: T11.html, ../gt_v1_diagnostics/README.md] Hộp nét đứt là đề xuất V6_OBJ_6 đã loại trong bản nháp, tọa độ [781, 353, 828, 400]. Hộp T11 nằm ngay phía trên, hai hộp chỉ chạm cạnh tại y = 353 ở khung này. V6_OBJ_6 không được đưa lại vào Ground Truth. T11 bị chấm FP vì đã xác nhận nhưng không ghép được nhãn nào. Ảnh không cho thấy rõ chân đế hay cách gắn của vật thể, nên chưa thể kết luận đó là biển treo hoặc chính là bảng trắng.

[ĐÃ XÁC MINH TRONG CODE: src/roi/geometry.py:69–73, src/violation/checker.py:67–84,113–142] Phép thử dùng cạnh dưới của hộp 2D. Một điểm có thể nằm trong đa giác vỉa hè trên ảnh dù đối tượng ở cao hơn mặt đất. Điều kiện diện tích và điều kiện đáy phải cùng đạt trên một đa giác. Tỷ lệ giao dùng diện tích hộp làm mẫu số.

## Đối chứng

[ĐÃ XÁC MINH TRONG CODE: scripts/compare_contact.py:28–106,116–181] Chạy mới 6 video mô phỏng AI với cấu hình mặc định, 80 lượt suy luận mỗi video, giữ cả thời điểm, hộp đo trước làm mượt và cờ mất dấu. Mỗi phương án dùng lại cùng đầu ra bám vết và một bộ xác nhận thời gian mới cho từng clip. Cấu hình chuẩn tái hiện trạng thái từng track và sự kiện của lần chạy mới, đồng thời khớp 47 dòng đối chiếu và danh sách cảnh báo mặc định mục 22.4.3. Các phương án chỉ thay quy tắc tại bộ xét vi phạm. Chỉnh `base_margin` trong YAML còn tác động tới tracker, nên kết quả thử 0 px ở đây chỉ áp dụng cho bộ xét vi phạm.

[SỐ LIỆU THỰC NGHIỆM: summary.csv, objects.csv, results.json] Mỗi phương án đều có 2 TN. Cột mẫu T11 chỉ đếm các lượt qua điều kiện hình học, sau đó vẫn cần đủ điều kiện thời gian. Các phương án tăng tỷ lệ giao giữ quy tắc một điểm và dung sai 15 px. Bốn phương án không dung sai giữ tỷ lệ giao tối thiểu 30%.

| Phương án | Mẫu T11 đạt / 76 | TP | FP | FN | F1 |
|---|---:|---:|---:|---:|---:|
| Mặc định | 76 | 40 | 1 | 4 | 94,12% |
| Ít nhất một điểm, 0 px | 76 | 40 | 1 | 4 | 94,12% |
| Điểm giữa, 0 px | 76 | 40 | 1 | 4 | 94,12% |
| Ít nhất hai điểm, 0 px | 76 | 40 | 1 | 4 | 94,12% |
| Cả ba điểm, 0 px | 76 | 37 | 1 | 7 | 90,24% |
| Giao ≥ 50% | 76 | 38 | 1 | 6 | 91,57% |
| Giao ≥ 70% | 76 | 36 | 1 | 8 | 88,89% |
| Giao ≥ 75% | 6 | 35 | 0 | 9 | 88,61% |
| Giao ≥ 80% | 0 | 33 | 0 | 11 | 85,71% |

[SỐ LIỆU THỰC NGHIỆM: summary.csv, results.json] Khi yêu cầu giao 75%, T11 chỉ còn 6 mẫu hợp lệ và mất cảnh báo. Đồng thời hệ thống bỏ sót thêm V2_OBJ_1, V3_OBJ_2, V5_OBJ_4, V6_OBJ_9 và V6_OBJ_11. Ví dụ ở khung 73, biển đỏ V6_OBJ_9 có cả ba điểm đáy nằm trong ROI nhưng tỷ lệ giao chỉ 46,9%. Ngưỡng 50% đã làm mất cảnh báo đó. Không có cảnh báo mới hoặc đổi khung phát trong nhóm cảnh báo giữ lại.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Sáu clip dùng chung cho lựa chọn và đối chứng, chỉ có một cảnh báo dư. Chưa có phép đo chiều cao, dữ liệu CCTV thực hoặc kết quả Pi 4. Tránh tạo vùng loại trừ đúng tọa độ T11 vì có thể che biển hợp lệ xuất hiện tại đó về sau. Khi duyệt, xem toàn cảnh để kiểm tra chân đế. Cần thêm cảnh độc lập có biển treo, quầy và vật thể hình chữ nhật gần mái trước khi khẳng định hiệu quả của bộ lọc.

## Chạy lại trên PowerShell

Từ thư mục gốc, dùng thư mục đầu ra mới. Công cụ tạo ba CSV và một JSON. Trang HTML đi kèm là bản xem ngoại tuyến của lượt đã đo với khung 73 trích từ video 6.

```powershell
$py = '.venv-demo/Scripts/python.exe'
& $py -B -X utf8 -m pytest -q tests/test_compare_contact.py
& $py -B -X utf8 -u scripts/compare_contact.py artifacts/runs/recheck_22_4_4
```
