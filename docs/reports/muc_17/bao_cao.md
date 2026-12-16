# Mục 17 · Giữ bộ đếm khi mất dấu ngắn và tìm lại biển trong cảnh tối

**Kết luận.** Đã sửa lỗi đặt lại thời gian ở biên 1,5 giây. Trên video AI 05, hai lượt suy luận 960 px giúp biển Bún riêu có 10/14 lượt xác nhận thật sau giây thứ 3, so với 3/14 ở mục 16. Video 03 vẫn phải xác nhận lại sau khoảng che dài. Cờ `--edge-roi` tiếp tục là tùy chọn. Giữ nguyên trọng số, ngưỡng và chế độ toàn khung mặc định.

[SỐ LIỆU THỰC NGHIỆM: [video 05](night.json), [từng biển](clips/signs.csv), [tệp đầu vào và mã băm](clips/monitor.json)]

[Mở đối chiếu tương tác](report.html) · [Cảnh báo](clips/alerts.csv) · [Ảnh đã kiểm tra](clips/evidence.csv) · [Kết quả pytest](pytest.txt)

## 1. Lỗi ở biên thời gian

Tại 24 FPS, khung 73 và 109 cách nhau đúng 36 khung. Trong biểu diễn số thực, `109/24 - 73/24` trả về `1.5000000000000004`. Trước đây so sánh trực tiếp với 1,5 giây làm mất thời gian đã tích lũy. Đổi gốc thời gian đi một khung từng cho kết quả khác trên cùng chuỗi quan sát.

Hàm `exceeds_gap` so sánh phần vượt ngưỡng với một bước biểu diễn số thực tại các mốc liên quan. Bộ xác nhận, bộ lọc chuyển động và truy vấn lịch sử sử dụng cùng quy tắc. Bài kiểm thử có trường hợp đúng ngưỡng và hai bên cách ngưỡng một microgiây. Hộp tạm, lượt mất quan sát và khoảng nối qua lần tái xuất đều không làm tăng bộ đếm. Khi có 5/7 quan sát thật, tỷ lệ chưa đủ 75% để xác nhận.

[ĐÃ XÁC MINH TRONG CODE: src/tracking/motion_filter.py:17–22,91,165–167, src/tracking/verifier.py:155–173,245–251,267–286, tests/test_observation_time.py:103–151]  
[SỐ LIỆU THỰC NGHIỆM: [phép thử gốc](../muc_16/clips/probe_05.json), [phát lại sau sửa](night.json)]

## 2. Vì sao phải thử thêm ở video 05

| Chỉ số của biển 05.2 | Mục 16 | Chỉ sửa thời gian | Sửa thời gian và quét phục hồi |
|---|---:|---:|---:|
| Lượt bám thật trên cả video | 16/20 | 16/20 | 18/20 |
| Thời gian tích lũy ở khung 109 | 0,0 s | 3,0 s | 3,5 s |
| Xác nhận thật từ giây 3 | 3/14 | 3/14 | 10/14 |
| Chuỗi dài nhất thiếu xác nhận thật | 11 lượt | 11 lượt | 3 lượt |
| Số lần chuyển từ xác nhận thật sang mất bám hoặc nghi vấn | 1 | 1 | 2 |
| Cảnh báo đầu tiên và duy nhất | Khung 73 | Khung 73 | Khung 73 |

Ở nhánh chỉ sửa thời gian, giữ 640 px suốt clip để tái hiện đầu ra nhận diện cũ. Mọi khung được kiểm tra lại về điểm YOLO tại vị trí tham chiếu, số hộp ByteTrack khớp, ID và tình trạng giữ hộp tạm. Hai nhánh sau sửa đều cho cùng trạng thái và bộ đếm khi dịch gốc thời gian một khung. Mẫu số 14 bao gồm mọi lượt AI từ giây 3 trên clip 10 giây, kể cả lúc mất bám. Chỉ tính `CONFIRMED` có quan sát thật.

[SỐ LIỆU THỰC NGHIỆM: [20 khung mỗi phương án](night.json), [đầu ra monitor](clips/edge/traces/05_B.json)]  
[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_17/night.py:17–82, docs/reports/muc_16/edge_eval.py:37–88]

**Cơ chế mới.** Khi đang cắt ROI, CLAHE hoạt động và mô hình cho phép đổi kích thước, một vết trong ROI đã thấy ít nhất hai lần, vừa mất đúng một lượt và còn đạt ngưỡng kích hoạt có thể yêu cầu ảnh lớn cho lượt tiếp theo. Các vết dùng chung giới hạn theo camera. Ở nhịp 2 Hz, cần cách lượt ảnh lớn trước ít nhất 4 lượt AI mới được kích hoạt phục hồi. Quét định kỳ vẫn theo lịch cũ. Nếu mô hình không hỗ trợ đổi kích thước, cơ chế dự phòng cũ trả về kích thước cơ sở.

Không chạy hai lần nhận diện trên cùng khung trong phép đo này. Trong 20 lượt của clip 05, kích thước tăng ở khung 97 và 145, với điểm YOLO của biển lần lượt là 0,7969 và 0,8461. Ở khung 145 đã bám lại nhưng chưa đủ mật độ để xác nhận. Từ khung 169 xác nhận thật trở lại. Hệ thống chỉ lưu một hồ sơ tại giây 3.

[ĐÃ XÁC MINH TRONG CODE: src/tracking/tracker.py:96–100,143–149,202–225,325–367,469–474, tests/test_roi_crop.py:114–158]  
[SỐ LIỆU THỰC NGHIỆM: [đo riêng video 05](night.json), [danh sách cảnh báo](clips/alerts.csv)]

**Chi phí.** Trên i5-10300H, Windows 11, một lượt làm nóng cho mỗi nhánh, tiếp theo 6 cặp đo đảo thứ tự. Tổng thời gian thực chạy `tracker.track` cho 20 khung mỗi lượt có trung vị tăng từ 1.357,72 lên 1.454,55 ms (+7,13%). Trung vị thời gian CPU cộng dồn các luồng của tiến trình tăng từ 9.218,75 lên 9.554,69 ms (+3,64%). Đây là chi phí theo clip, không phải tỷ lệ phần trăm sử dụng CPU máy. Phép đo gồm callback quan sát, loại thời gian giải mã video, xác nhận và lưu hồ sơ. Các lần đo dùng lại cùng video, không tạo mẫu dữ liệu độc lập.

[SỐ LIỆU THỰC NGHIỆM: [12 lượt đo](night.json)] [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_17/night.py:29–82]

## 3. Hồi quy trên 7 video mô phỏng

Chạy monitor với ba cấu hình, mỗi cấu hình đọc 1.632 khung qua 7 tệp, tổng 68 giây. Dùng lại 29 vị trí của mục 13.5. Đối chứng gồm 7 vị trí ngoài ROI và 1 biển di chuyển. Tách riêng 5 vị trí chưa rõ, không có cảnh báo tại nhóm này. Đo theo thời gian nguồn, không khóa nhịp ở ba lượt đối chiếu. Chạy thêm 7 tệp bằng `--edge-roi` có đồng bộ và DB riêng.

| Cấu hình | Báo đúng theo tham chiếu | Báo ở đối chứng | Lặp | Chưa ghép | Ảnh qua kiểm tra |
|---|---:|---:|---:|---:|---:|
| Toàn khung, skip 2 | 16/16 | 0 | 0 | 0 | 48 |
| Toàn khung, skip 11 | 15/16 | 0 | 0 | 0 | 45 |
| Cắt ROI, skip 11 | 16/16 | 0 | 0 | 0 | 48 |

- Cùng 47 dòng cảnh báo với mục 16. Đối chiếu SHA-256 của 47 ảnh nguồn và 47 ảnh cắt đều khớp giữa hai mục. Ảnh có lớp phủ được kiểm tra riêng với mã băm trong DB của từng phiên. Bảy chuỗi quan sát của cờ mới khớp chính xác với cấu hình Edge thủ công, gồm 16 cảnh báo và 48 ảnh đã kiểm tra. Chạy đồng bộ mất tổng cộng 74,42 giây trong vòng đọc và xử lý cho 68 giây video.
- Biển nhỏ `01.7` tiếp tục được xác nhận ở 14/14 lượt từ giây 3 với cắt ROI. Toàn khung skip 11 vẫn bỏ sót biển này.
- Với biển `03.1` ở cấu hình Edge, lần thấy thật trước che là khung 73 và lần thấy lại là khung 133. Khoảng cách 2,5 giây vượt ngưỡng. Bộ đếm khởi động lại và đủ 3 giây tại khung 205. Có 4/14 lượt xác nhận thật, không tạo thêm hồ sơ.

[SỐ LIỆU THỰC NGHIỆM: [7 video](clips/metrics.json), [bảng theo clip](clips/clips.csv), [từng vị trí](clips/signs.csv), [video 03](clips/edge/traces/03_B.json), [chạy đồng bộ](preset/monitor.json), [kiểm tra chéo](preset/check.json)]  
[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_14/evaluate.py:39–94, docs/reports/muc_17/test_stage17.py:19–86]

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Chỉ video AI 05 kích hoạt CLAHE trong 7 video này. Chưa xác minh trên CCTV độc lập hay Raspberry Pi 4. Số liệu 10 phút mục 16 thuộc phiên bản trước. Mục 17 không chạy lại phép đo 10 phút, không huấn luyện lại và không thay đổi cấu hình mặc định. Khi trình bày, nên mô tả đây là phép thử hồi quy trên tình huống đã biết.

## 4. Cách chạy lại

Từ thư mục gốc, dùng môi trường Python của dự án và một thư mục đầu ra mới. Các lệnh sau tái sử dụng bộ đo mục 16. Mốc so sánh được lưu trong thư mục báo cáo cũ. Bước Node dùng Playwright với trình duyệt Edge để kiểm tra giao diện, có thể mở HTML trực tiếp.

```powershell
$out = 'artifacts/runs/muc_17'
$env:OMP_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '1'
python docs/reports/muc_16/edge_eval.py --out $out
python docs/reports/muc_16/edge_eval.py --out $out --preset
python docs/reports/muc_17/night.py --out $out
python docs/reports/muc_17/build_report.py --out $out
node docs/reports/muc_17/test_report.cjs $out
python -m pytest -q tests/ docs/reports/muc_14/test_stage14.py docs/reports/muc_15/test_soak.py docs/reports/muc_16/test_edge_eval.py docs/reports/muc_17/test_stage17.py
```

Bộ kiểm thử xác minh mã nguồn và số liệu lưu trong dự án. Khi chạy lại các phép đo, thời gian có thể thay đổi theo tải hệ thống.

[SỐ LIỆU THỰC NGHIỆM: [347 kiểm thử đạt](pytest.txt), [kiểm tra báo cáo ngoại tuyến](ui_check.txt)]
