# 26.6.19 · Demo và D_26n trên 7 cảnh mô phỏng

[Xem từng khung](review.html) · [Bảng tổng hợp](summary.csv) · [Từng video](clips.csv) · [Từng biển](signs.csv) · [Cảnh báo](alerts.csv) · [Dữ liệu đo](traces.zip)

**Quyết định đề xuất cho bản hiện tại** là giữ Demo v13_clean làm mặc định và lưu D_26n làm ứng viên v14_final. Nếu ưu tiên xử lý cảnh xe tải S03, D cho kết quả tốt hơn về nhận nhầm trong cảnh này. Nếu ưu tiên tìm biển nhỏ ở nhiều bối cảnh, kết quả ảnh vẫn nghiêng về Demo. Chưa có căn cứ thay thế toàn hệ thống.

## Điều kiện đối chứng

[ĐÃ XÁC MINH TRONG CODE: [run19.py](run19.py), [paired.py](../muc_26_6_11/paired.py), [measure.py](../muc_13_5/measure.py)] Hai mô hình ONNX, cùng CPU laptop, cùng ROI và ngưỡng, toàn khung, cỡ 640/960 thích ứng, mỗi lượt khởi tạo bộ bám vết riêng. Sáu video đầu dài 10 giây ở 1280×720, video 7 dài 8 giây ở 1920×1080. Nguồn 24 FPS. Đo 8 Hz với frame_skip 2 và thử lấy mẫu thưa 2 Hz với frame_skip 11. Đây là nhịp lấy mẫu theo thời gian video, không phải FPS đo trên Pi 4.

[Phạm vi nhãn](../muc_13_5/references.json) gồm 16 biển cần cảnh báo, 7 biển ngoài ROI, 1 biển được mang và 5 mốc cần xem lại. Dùng mốc tĩnh hoặc nội suy vị trí biển chuyển động. Ghép từng hộp với mốc có IoU cao nhất khi IoU ≥ 0,30. Chọn ID dương có IoU cao nhất khi một mốc có nhiều track trực tiếp. Đếm đổi ID giữa các lần bám trực tiếp liên tiếp kể cả sau khoảng mất dấu. Vị trí dự đoán được ghi riêng. Biển nhỏ có cạnh ngắn dưới 16 px khi quy về bề rộng 640. Ba biển nhỏ trong ROI là 01.6, 01.7 và 03.4.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Bảy cảnh do AI tạo, dùng kiểm tra hồi quy theo mốc kỹ thuật đã có. Không xem 5 mốc mơ hồ là mẫu âm. Không cộng 7 cảnh vào bộ GT v1.1, không dùng để suy ra tỷ lệ báo sai theo ngày. Mỗi ngưỡng và mốc ảnh giữ nguyên trong cả 28 lượt. Chưa mở tập test hoặc đo Pi 4.

## 1. Kết quả theo nhịp lấy mẫu

[SỐ LIỆU THỰC NGHIỆM: [summary.csv](summary.csv), [signs.csv](signs.csv), [alerts.csv](alerts.csv)]

| Hz | Mô hình | Đã báo | Biển nhỏ | Báo ở giây 3 | Muộn nhất | Bám trực tiếp / số cơ hội | Đổi ID |
|---:|---|---:|---:|---:|---:|---:|---:|
| 8 | Demo | 16/16 | 3/3 | 14 | 3,875 s | 1.196/1.216 | 0 |
| 8 | D_26n | 16/16 | 3/3 | 16 | 3 s | 1.198/1.216 | 0 |
| 2 | Demo | 15/16 | 2/3 | 15 | 3 s | 300/304 | 0 |
| 2 | D_26n | 16/16 | 3/3 | 15 | 8,5 s | 299/304 | 0 |

Mỗi cơ hội là một biển trong ROI tại một khung suy luận. Muộn nhất tính trên biển đã được cảnh báo. Không có cảnh báo trùng, ngoài mốc, trên biển di chuyển, ngoài ROI hoặc thuộc nhóm cần xem lại. Cả 63 sự kiện trong bảng là tổng của bốn lần chấm cùng bộ cảnh. Không diễn giải thành 63 biển riêng biệt. Đếm sự kiện mới từ bộ xác minh, không ghi ảnh chứng cứ hoặc kiểm thử ghi DB.

| Cảnh | Số biển trong ROI | Kết quả đáng chú ý |
|---|---:|---|
| S01 · Ban ngày | 4 | 8 Hz, biển đỏ 01.7 được Demo báo ở 3,875 s và D ở 3 s. 2 Hz, Demo không xác nhận biển này. |
| S02 · Mang biển | 1 | Cả hai báo biển Bánh mì. 8 Hz, Demo bám trực tiếp Trà sữa 38/44 bước, D 36/44, không báo biển được mang. |
| S03 · Xe tải | 4 | Hai mô hình báo đủ bốn biển ở cả hai nhịp. Có khác biệt về nóc xe và che khuất dưới đây. |
| S04 · Ngoài ROI | 0 | 8 Hz, D có hộp trước bám vết cho Giày dép ở 56/80 bước, 0 bước ghép ByteTrack, 0 cảnh báo. |
| S05 · Thiếu sáng | 1 | 8 Hz, cả hai dùng CLAHE 80/80 bước và báo Bún riêu sau 3 s. Chưa tách tác dụng riêng của CLAHE. |
| S06 · Bóng đổ | 2 | Hai mô hình cùng báo Cà phê và Nước mía ở giây 3. |
| S07 · Đông xe | 4 | 8 Hz, Demo báo Ép kính lúc 3,25 s, D báo lúc 3 s. Cả hai giữ ID các biển trong ROI. |

## 2. Xe tải và biển Sửa xe

[SỐ LIỆU THỰC NGHIỆM: [truck.csv](truck.csv), [truck_steps.csv](truck_steps.csv), [truck_boxes.csv](truck_boxes.csv)] Video gemini_generated_video_bb75d25e.mp4. Ở trang xem, chọn **Nóc xe**, **Phần biển lộ ra**, **Bám lại** và **Xác nhận muộn**. Khung 1 ứng với 0 giây. Các vùng nhận nhầm được phân loại riêng theo tọa độ và thời điểm của S03 sau khi xem khung gốc, không áp dụng quy tắc này cho xe khác.

| 8 Hz | Demo | D_26n |
|---|---:|---:|
| Hộp trên xe trước bám vết | 6 | 0 |
| Bước có hộp ByteTrack trên xe | 5 | 0 |
| Bước bám trực tiếp xe / giữ vị trí xe | 2 / 16 | 0 / 0 |
| Cảnh báo trên xe | 0 | 0 |
| ID biển trước → sau | 3 → 3 | 1 → 1 |
| Khung trực tiếp cuối → khung bắt lại | 82 → 136 | 76 → 133 |
| Khoảng giữa hai quan sát trực tiếp | 2,250 s | 2,375 s |
| Số bước giữ vị trí biển / mất hộp | 8 / 9 | 6 / 12 |
| Trở lại trạng thái xác nhận sau che, tính từ đầu clip | 9,25 s | 8,5 s |
| Thời điểm phát cảnh báo mới duy nhất | 3 s | 3 s |

Demo có hộp trên xe tại khung 1, 4, 7, 10, 13 và 169. ID 4 đầu clip ứng với nóc xe trong lần chạy Demo này. Hộp đó ở trạng thái NORMAL khi bám trực tiếp. Các ID có thể khác lần chạy trước. Hộp nhỏ ID 12 ở khung 109–118 bám phần biển còn lộ trên nóc xe. Đếm riêng vì IoU với toàn biển thấp và không thể coi nó là hộp xe. D có hộp thô trên phần biển lộ ra nhưng không tạo track riêng.

D bắt lại sớm hơn 3 khung nhưng mất quan sát trực tiếp sớm hơn 6 khung. Khoảng mất quan sát của D dài hơn 0,125 giây. Cả hai trở về SUSPECTED khi bắt lại cùng ID. Bộ đếm xác nhận bắt đầu lại và không có cảnh báo trùng. Khung 121 là mốc so sánh cố định, không khẳng định xe đã rời hoàn toàn tại đây.

## 3. Vì sao hai mô hình khác nhau ở 2 Hz?

[SỐ LIỆU THỰC NGHIỆM: [gates2hz.csv](gates2hz.csv), [probe19.py](probe19.py)] Phát lại hai ca, ghi trạng thái bộ xác minh, đối chiếu khớp 40/40 bước với lần đo chính.

- **Demo, S01**. Biển đỏ 01.7 có cạnh ngắn quy đổi 9,5 px. Bám trực tiếp đủ 20/20 bước. Trong 14 lần đủ thời gian và mật độ, độ tin cậy trung bình cao nhất 39,448% ở giây 4,5, dưới ngưỡng 40%. Chưa có cơ sở hạ ngưỡng chung chỉ để khắc phục một ca.
- **D, S03**. Mới tích lũy 2,5 giây khi xe che biển. Từ giây 3 vị trí dự đoán không được cộng thời gian. Bắt lại ở giây 5,5 rồi đủ 3 giây quan sát ở giây 8,5. Đây là lần báo đầu tiên. Demo báo tại giây 3 ở cùng nhịp. Ở 2 Hz, Demo có 3 hộp trên xe, D có 0, cả hai không báo xe.

## 4. Cơ sở quyết định và kiểm chứng

[SỐ LIỆU THỰC NGHIỆM: [đối chứng trên ảnh và 6 video](../muc_26_6_17_D/README.md)] D đạt F1 96,39% so với Demo 95,24% trên 6 clip GT. Khi tạm bỏ hai cảnh có liên hệ hình ảnh cần kiểm tra, D đạt 96,55% và Demo 96,67%. Ở 960 px, D tìm 59/89 biển nhỏ so với 76/89 của Demo trên 137 ảnh valid. Trên tập con 101 ảnh là 50/74 so với 62/74. Mẫu ba biển nhỏ của bảy cảnh này chưa đủ để bác bỏ chênh lệch trên ảnh. Không đổi mô hình, cấu hình hay nhãn trong đợt đo.

Kiểm tra bản lưu từ thư mục gốc với Python tiêu chuẩn. Thêm --local để kiểm tra cả hai mô hình, video, ROI, dữ liệu giao diện và 544 ảnh xem cục bộ. Trang xem phụ thuộc thư mục artifacts/runs/report_26_6_19 trên máy đã đo.

```powershell
$dir = "docs/reports/muc_26_6_19"
$py = ".venv-demo/Scripts/python.exe"
& $py -B -X utf8 "$dir/verify19.py"
& $py -B -X utf8 "$dir/verify19.py" --local
```

Để đo mới, dùng bản sao workspace có đủ đầu vào của mục 26.6.17, gồm thư mục D_bd6a53f7067b. Giữ riêng bản lưu gốc vì chạy lại sẽ ghi lại bảng và tệp đo, kể cả thông tin thời gian chạy. Các mã băm trong SHA256SUMS thuộc bản lưu này.

```powershell
$env:PYTHONPATH = (Resolve-Path "artifacts/runs/verify_26_4_local").Path
& $py -B -X utf8 "$dir/run19.py"
& $py -B -X utf8 "$dir/score19.py"
& $py -B -X utf8 "$dir/probe19.py"
& $py -B -X utf8 "$dir/export19.py"
```
