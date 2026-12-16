# Mục 16 · Kiểm chứng cấu hình Edge cắt ROI

**Quyết định.** Bổ sung `--edge-roi` cho monitor, giữ toàn khung `skip=2` làm mặc định. Trên 7 video AI, cắt ROI ở `skip=11` khôi phục cảnh báo ở biển đỏ nhỏ `01.7`. Cần xem lại riêng góc máy ban đêm vì `05.2` giảm số lượt xác nhận thật dù đã có hồ sơ. Các cảnh báo đều chờ người duyệt.

[SỐ LIỆU THỰC NGHIỆM: [điều kiện lựa chọn](decision.json), [từng biển](clips/signs.csv), [kiểm tra cờ mới](preset/check.json)]

[Mở báo cáo tương tác ngoại tuyến](report.html) · [7 video](clips/clips.csv) · [Cảnh báo](clips/alerts.csv) · [Đối chiếu ảnh](clips/evidence.csv) · [Kiểm thử](pytest.txt)

## 1. Thử bền trên một video 10 phút

Đo trên i5-10300H, 8 CPU logic, Windows 11, ONNX CPU. Cùng tệp 14.400 khung, 1280 × 720, 24 FPS, lặp clip 01 đúng 60 lần trong một phiên. Hai dòng đầu dùng số đo mục 15. Dòng cuối đo mới, dùng chính tệp đó và cắt vùng `[563, 3, 1280, 720]`. Các tệp xử lý, mô hình và cấu hình được băm trong ba lượt dài đều khớp. Mỗi lượt có DB riêng và bật đồng bộ phát tệp.

| Cấu hình | Thời gian xử lý | Khung nguồn/s | Lượt AI/s | CPU tiến trình | RSS cao nhất đã lấy mẫu | Hồ sơ |
|---|---:|---:|---:|---:|---:|---:|
| Toàn khung, skip 2 | 618,91 s | 23,27 | 7,76 | 84,14% | 467,46 MiB | 4/4 |
| Toàn khung, skip 11 | 606,92 s | 23,73 | 1,98 | 34,60% | 463,77 MiB | 3/4 |
| Cắt ROI, skip 11 | 616,52 s | 23,36 | 1,95 | 34,42% | 479,00 MiB | 4/4 |

[SỐ LIỆU THỰC NGHIỆM: [môi trường](../muc_15/environment.json), [tệp vào](../muc_15/input.json), [toàn khung 2](../muc_15/skip2/summary.json), [toàn khung 11](../muc_15/skip11/summary.json), [ROI 11](skip11/summary.json), [nhật ký cấu hình](skip11/run.json)]

- **CPU và tốc độ.** So với mặc định, CPU giảm 49,72 điểm phần trăm. Phần lớn chênh lệch xuất hiện khi đổi từ 4.800 xuống 1.200 lượt AI. Ở cùng skip 11, CPU chỉ chênh 0,19 điểm phần trăm. Thời gian trung bình của một lần gọi tracker tăng từ 29,46 lên 46,66 ms khi cắt ROI. Video dài 600 giây chạy chậm hơn nhịp nguồn khoảng 16,52 giây. Mỗi cấu hình mới đo một lần, chưa đủ để kết luận cắt ROI tiết kiệm CPU.
- **RAM.** RSS cao nhất quan sát được tăng 11,54 MiB so với mặc định. Trung vị RSS phút 2 và phút 10 là 476,09 và 476,37 MiB. Lấy mẫu mỗi 240 khung có thể bỏ qua đỉnh tức thời. Mười phút chưa đủ để kết luận về rò rỉ bộ nhớ 24/7.
- **Hồ sơ.** Bốn vị trí `01.4–01.7` cùng được ghi ở khung 73, giây 3,000. Có 4 hồ sơ chờ duyệt, 0 trùng và 0 lỗi lưu. Kiểm tra SQLite WAL và 12 ảnh. Ảnh gốc và ảnh cắt được đối chiếu với JPEG mã hóa lại từ khung nguồn. Ảnh có lớp phủ được đối chiếu SHA-256 trong DB.

[SỐ LIỆU THỰC NGHIỆM: [60 khoảng đo](skip11/samples.csv), [sự kiện](skip11/events.jsonl), [kiểm tra hồ sơ](skip11/summary.json)]  
[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_15/soak.py:42–65,75–109,117–154, docs/reports/muc_15/analyze.py:27–47,98–143, docs/reports/muc_16/edge_soak.py:13–33]

**Biển đỏ phía xa 01.7.** Số vòng có ít nhất một lượt xác nhận thật lần lượt là 1/60, 0/60 và 60/60. Khi cắt ROI, bám thật 1.200/1.200 lượt và xác nhận 1.194/1.194 lượt kể từ mốc 3 giây. Mỗi vòng lặp nối tiếp vòng trước, không khởi động lại bộ đếm. Ở chiều ngược lại, biển `01.5` chỉ bám 1.179/1.200 lượt khi cắt ROI, trong khi toàn khung cùng skip bám đủ 1.200 lượt. 60 vòng là một cảnh lặp lại.

[SỐ LIỆU THỰC NGHIỆM: [kết quả dài](skip11/summary.json), [đối chứng cùng nhịp AI](../muc_15/skip11/summary.json), [mặc định](../muc_15/skip2/summary.json)]

## 2. Chạy lại trên 7 video AI

Chạy 21 phiên monitor không khóa nhịp để chấm theo thời gian nguồn. Mỗi cấu hình đọc 1.632 khung trong 7 tệp, tổng thời lượng 68 giây. Ghép mỗi hộp vào tối đa một vị trí có IoU cao nhất từ 0,30. Với nhiều track cùng vị trí, lấy track thật có IoU cao nhất. Giữ nguyên 29 vị trí tham chiếu của mục 13.5.

| Chỉ số | Toàn khung 2 | Toàn khung 11 | Cắt ROI 11 |
|---|---:|---:|---:|
| Vị trí báo đúng theo tham chiếu | 16/16 | 15/16 | 16/16 |
| Cảnh báo ở 7 vị trí ngoài ROI và 1 biển đang di chuyển | 0 | 0 | 0 |
| Cảnh báo ở 5 vị trí chưa rõ, tính riêng | 0 | 0 | 0 |
| Cảnh báo lặp hoặc không ghép được | 0 | 0 | 0 |
| Ảnh đã đối chiếu | 48 | 45 | 48 |
| Lượt xác nhận thật từ giây 3 ở ba biển nhỏ | 127/168 | 28/42 | 42/42 |

Nhóm nhỏ được quy ước có cạnh ngắn dưới 32 px trên ảnh gốc và thuộc nhóm trong ROI, gồm `01.6`, `01.7` và `03.4`. Mẫu số gồm mọi lượt suy luận từ giây thứ 3 của từng clip, kể cả mất bám. Loại hộp dự đoán tạm và ID không dương khỏi tử số. Ba biển này cho mức 75,6%, 66,7% và 100%. Đây là mức duy trì trạng thái trong các mẫu quan sát. Tần suất 2 Hz có thể bỏ qua sự kiện ngắn giữa hai lần đo.

[SỐ LIỆU THỰC NGHIỆM: [kết quả](clips/metrics.json), [theo biển](clips/signs.csv), [theo video](clips/clips.csv), [nguồn tham chiếu](../muc_13_5/references.json)]  
[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_16/edge_eval.py:15–135, docs/reports/muc_13_5/measure.py:33–46,74–120, docs/reports/muc_14/evaluate.py:19–30,39–94]

### Hai điểm cần lưu ý khi trình diễn

- `03.1` có hồ sơ ở cả ba lượt nhưng chỉ có 4/14 lần xác nhận thật sau giây 3 ở cả hai cấu hình skip 11. Ở mặc định là 10/56.
- `05.2` (Bún riêu) có hồ sơ ngay giây 3 ở cả ba lượt. Toàn khung skip 11 giữ 14/14 lần, cắt ROI giữ 3/14. Ở các khung 85, 97, 133, 145, ByteTrack không trả hộp khớp vị trí. Hệ thống chỉ giữ hộp tạm. Hai khung 85 và 133 không có hộp YOLO khớp trong đầu ra đã ghi, hai khung còn lại có độ tin cậy 0,1655 và 0,1807. Đến khung 217 mới có xác nhận thật trở lại. Chưa có cơ sở quy toàn bộ hiện tượng cho ánh sáng hoặc cho riêng một ngưỡng.

**Sai số tại biên thời gian còn tồn tại.** Khi phát lại các track của `05.2`, phép trừ `109/24 - 73/24` cho `1.5000000000000004`. So sánh nghiêm ngặt với 1,5 giây làm thời gian tích lũy ở khung 109 về 0. Chỉ đổi gốc thời gian đi một khung trong RAM, khoảng cách trở thành đúng 1,5 và thời gian tích lũy giữ ở 3,0 giây. Cả hai vẫn cho 3/14 lượt xác nhận và một hồ sơ ở khung 73. Tại khung 109 chỉ còn 5/7 mẫu hợp lệ trong cửa sổ, dưới tỷ lệ 0,75. Cần kiểm thử riêng phép so sánh sát biên trong bộ xác nhận và bộ lọc chuyển động trước khi sửa chung. Mục này giữ nguyên logic đó.

[SỐ LIỆU THỰC NGHIỆM: [phát lại video 05](clips/probe_05.json), [từng vị trí](clips/signs.csv), [khung cảnh báo](clips/alerts.csv)]  
[ĐÃ XÁC MINH TRONG CODE: main.py:345–365, src/tracking/verifier.py:139–173,245–251,267–285,351–385, src/tracking/motion_filter.py:82,156, docs/reports/muc_16/probe_05.py:5–48]

## 3. Khi nào bật cấu hình Edge

Tám điều kiện kỹ thuật dùng cho quyết định thử nghiệm nằm trong [compare_edge.py](compare_edge.py). Chúng kiểm tra sự nhất quán của mặc định, số vị trí báo đúng, cảnh báo ngoài dự kiến, tỷ lệ xác nhận nhóm nhỏ, hồ sơ dài, độ ổn định của `01.7`, CPU và nhịp đọc. Cả tám đạt trong lượt này. Điều kiện chưa bao gồm kiểm chứng ngoài đường hay mức tối thiểu riêng cho từng biển lớn. Vì vậy cấu hình mới chỉ bật theo yêu cầu.

[SỐ LIỆU THỰC NGHIỆM: [quyết định](decision.json)] [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_16/compare_edge.py:28–43]

```bash
python main.py --mode monitor --edge-roi --source data/videos/gemini_generated_video_144e1ad8.mp4 --config configs/roi_gemini_generated_video_144e1ad8.json --db artifacts/muc16/demo.db --evidence-dir artifacts/muc16/evidence
```

- `--edge-roi` dùng ONNX, `performance.pi4_frame_skip` (11), cắt ROI và đồng bộ phát tệp. `--skip-frames` và `--no-sync` vẫn ghi đè được. Chế độ này từ chối ROI dự phòng, thiếu độ phân giải, không cắt được ảnh hoặc trọng số PT. Phải kiểm tra bằng mắt xem đa giác có đúng cảnh, kể cả khi hai tệp có cùng kích thước.
- Dùng `--headless` khi chạy không có màn hình. Bỏ `--edge-roi` để trở về mặc định. Các dịch vụ Pi, Dashboard, YAML, trọng số và ngưỡng giữ nguyên. Dùng DB và thư mục ảnh mới khi cần đo độc lập.
- Lượt 10 phút và 21 lượt ban đầu chạy bằng cờ tường minh trước khi thêm tùy chọn. Sau khi thêm cờ, chạy lại 7 tệp đồng bộ. Cả 7 chuỗi quan sát khớp SHA-256 với lượt cắt ROI không khóa nhịp, cùng 16 cảnh báo và 48 ảnh qua kiểm tra. Giữa hai lần, trong nhóm tệp ứng dụng đối chiếu chỉ `main.py` đổi.

[ĐÃ XÁC MINH TRONG CODE: main.py:66–91,169–190,562–565,595–596, configs/settings.yaml:26–30,59–61, docs/reports/muc_16/edge_eval.py:137–158]  
[SỐ LIỆU THỰC NGHIỆM: [trước](clips/monitor.json), [sau](preset/monitor.json), [đối chiếu](preset/check.json), [325 bài kiểm thử](pytest.txt), [kiểm tra giao diện](ui_check.txt)]

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Dữ liệu AI đã dùng trong quá trình phát triển. Chưa có tập CCTV độc lập, số báo sai theo camera/ngày, thử tải 24 giờ, nhiệt độ hoặc tình trạng giảm xung trên Raspberry Pi 4. Kết quả không chứng minh độ chính xác ngoài thực địa.

## 4. Lệnh tái lập từ thư mục gốc

Dùng Python 3.12 cùng môi trường dự án và psutil. Chọn thư mục đầu ra mới. Nếu đã có MP4 10 phút kèm `input.json` của mục 15, trỏ `$input15` đến đó và bỏ bước ghép. Để kiểm tra lại đúng SHA-256 của tệp ghép, ưu tiên tệp đã đo. Các lượt kiểm tra dùng đầu vào AI cục bộ.

```powershell
$input15 = 'artifacts/runs/muc_15'
$out = 'artifacts/runs/muc_16'
$env:OMP_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '1'
python docs/reports/muc_15/prepare.py --out $input15
python docs/reports/muc_16/edge_soak.py --input $input15 --out $out
python docs/reports/muc_16/edge_eval.py --out $out
python docs/reports/muc_16/probe_05.py --out $out
python docs/reports/muc_16/compare_edge.py --out $out
python docs/reports/muc_16/edge_eval.py --out $out --preset
python docs/reports/muc_16/build_report.py --out $out
node docs/reports/muc_16/test_report.cjs $out docs/reports/muc_15
python -m pytest -q tests/ docs/reports/muc_14/test_stage14.py docs/reports/muc_15/test_soak.py docs/reports/muc_16/test_edge_eval.py
```

Bước Node dùng Playwright và Edge để kiểm tra báo cáo, có thể mở HTML trực tiếp. Pytest kiểm tra các bảng lưu trong dự án. Sau khi giải nén gói bàn giao, chạy `python compare_edge.py --out . --base muc_15` trong thư mục gói để tính lại các chỉ số từ dữ liệu lưu. Gói không chứa video, DB, ảnh hồ sơ hay toàn bộ mã nguồn dự án.
