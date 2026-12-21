# 22.4.2.1 · Hai biển thay chỗ trước khi xác nhận

**Quyết định** — Giữ ByteTrack và ngưỡng 3 giây. Khi cùng ID chuyển sang hộp không khớp vị trí ban đầu, ứng viên chưa phát cảnh báo phải tích lũy thời gian từ đầu.

## Trường hợp tái hiện

[SỐ LIỆU THỰC NGHIỆM: [pairs.csv](pairs.csv), [dữ liệu trước sửa](../bytetrack_22_4_2/pairs.json)]

Tại 8 lượt suy luận/giây, biển A xuất hiện trong 22 lượt, sau đó biển B xuất hiện trong 12 lượt. Mỗi hộp rộng 24 px, cao 40 px. Từng biển riêng lẻ đều chưa đủ 3 giây. Với cấu hình mặc định, khi B lệch ngang 12 hoặc 14 px, ByteTrack dùng lại ID và bản cũ báo ở lượt 25 hoặc 27. Bản mới không phát cảnh báo trong hai chuỗi này. Nếu B tiếp tục đứng yên, kiểm thử kéo dài cho thấy B được báo sau 24 khoảng quan sát riêng, ở lượt 47 hoặc 48. Lượt đầu không có ID hợp lệ không được tính.

| Tình huống mô phỏng | Số ca | Trước sửa | Sau sửa |
|---|---:|---:|---:|
| Đổi biển, cấu hình mặc định | 7 | 2 cảnh báo sớm | 0 |
| Đổi biển, tổng 6 cấu hình kể cả mặc định | 42 | 14 cảnh báo sớm | 0 |
| Hai biển cùng xuất hiện | 42 | 2 cảnh báo mỗi ca | Giữ nguyên từng lượt báo |
| Một biển bị che rồi trở lại với điểm thấp | 42 | 2 cảnh báo mỗi ca | Giữ nguyên từng lượt báo |

Bảy khoảng lệch là 12, 14, 16, 18, 20, 24 và 28 px. Mỗi cấu hình chạy lại cùng các chuỗi hộp mô phỏng qua ByteTrack, ghép ID, EMA và bộ xác nhận. Bước nhận diện YOLO được thay bằng hộp có sẵn. 14 ca vẫn dùng lại ID sau sửa. Phép thử kiểm tra thời gian xác nhận, không đo độ chính xác nhận dạng danh tính.

## Cách xử lý

- [ĐÃ XÁC MINH TRONG CODE: src/tracking/session_bytetrack.py:16–24, src/tracking/tracker.py:372–394] Phiên ByteTrack chỉ lưu bảng ID và hộp YOLO của lượt hiện tại. Nếu không có bảng này, dùng tọa độ trước EMA. Hộp hiển thị và kiểm tra ROI vẫn dùng luồng xử lý cũ.
- [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:304–349, 408–416, src/incident.py:4–18] So hộp đo với hộp đầu chuỗi bằng `same_sign_box`. Cùng vị trí khi IoU ≥ 0,40 và lệch tâm trên mỗi trục ≤ 35% kích thước lớn hơn trên trục đó. Bỏ qua hộp dự đoán và mẫu trùng thời điểm trước khi xét đổi vị trí.
- [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:152–162, src/tracking/motion_filter.py:136–141] Khi đổi vị trí, xóa thời gian, số mẫu, lịch sử độ tin cậy và chuỗi đứng yên. Giữ quỹ đạo để kiểm tra chuyển động. Giữ cơ chế khóa sau khi đã phát cảnh báo.

## Đối chứng video

[SỐ LIỆU THỰC NGHIỆM: [summary.json](summary.json), [47 dòng đối chiếu](objects.csv), [mốc 22.2](../gt_v1/system_eval_results.json)]

Ba lượt chạy trên CPU Windows, 6 video AI, 46 nhãn Ground Truth v1.0. Mã băm các đầu vào và cấu hình trùng với lần đo 22.2. Kết quả mỗi lượt là 40 TP, 1 FP, 4 FN, 2 TN. Precision 97,56%, Recall 90,91%, F1 94,12%. Khi bỏ qua đường dẫn ảnh lưu, toàn bộ 47 dòng chấm và thông tin tổng hợp của 49 track giữ nguyên. Cảnh báo T11 ở video 6 vẫn được chấm FP. Ba lượt lặp lại cùng tập dữ liệu chỉ kiểm tra tính ổn định.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Hai biển ở cùng vị trí hoặc đủ giống nhau về hộp vẫn có thể dùng chung thời gian. Ngược lại, một lần đo hộp sai lệch lớn do che khuất có thể làm bộ đếm bắt đầu lại và báo chậm. Chưa kiểm chứng trên CCTV thực địa hoặc Pi 4.

## Chạy lại bằng PowerShell từ thư mục dự án

Dùng thư mục đầu ra mới cho mỗi lần chạy. Đối chiếu trường `alerts` trong hai tệp `pairs.json` theo cấu hình, loại ca và độ lệch. Đối chiếu `per_object.csv` với mốc 22.2 theo video và mã nhãn.

```powershell
$py = '.venv-demo/Scripts/python.exe'
$old = 'artifacts/evaluation/bytetrack_22_4_2'
$out = 'artifacts/runs/check_22_4_2_1'
New-Item -ItemType Directory -Path "$out/pairs" -ErrorAction Stop
Copy-Item -Path "$old/*.yaml","$old/summary.json" -Destination "$out/pairs"
& $py -B -X utf8 -m pytest -q tests/test_candidate_identity.py tests/test_compare_bytetrack.py
& $py -B -X utf8 scripts/bytetrack_pair_probe.py "$out/pairs"
& $py -B -X utf8 -u src/evaluation/evaluate_videos.py --out-dir "$out/videos"
```
