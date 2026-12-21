# Mục 22.3 · Vì sao bốn biển bị bỏ sót và một cảnh báo bị tính thừa?

[Mở đối chiếu từng khung](Xem_5_truong_hop.html) · [400 dòng theo lượt suy luận](trace.csv) · [Tổng hợp](summary.json) · [Kết quả gốc](../gt_v1/per_object.csv)

**Quyết định kỹ thuật** — Giữ nguyên GT v1.0, mô hình và ngưỡng vận hành. Ưu tiên thử cách cải thiện khả năng quan sát biển nhỏ trước khi quyết định huấn luyện lại. Chỉ hạ ngưỡng tin cậy trung bình ở bước cuối có thể tác động trực tiếp đến một trong bốn FN trên các chuỗi đã ghi.

## 1. Phép đo

[SỐ LIỆU THỰC NGHIỆM: summary.json, trace.csv, ../gt_v1/system_eval_results.json] Chạy lại sáu MP4 mô phỏng từ đầu với ONNX CPU, toàn khung, ROI B ở clip đầu, 640 px và các lượt 960 px do bộ điều phối lựa chọn. Đã kiểm tra các tệp đầu vào theo SHA-256 của mốc 22.2. Cả 47 dòng khớp về mã đối tượng, ID ghép, kết quả, trạng thái, số quan sát, điểm và tỷ lệ chồng trung bình theo độ chính xác của bảng gốc. Có 46 nhãn và 1 cảnh báo ngoài nhãn. Giữ 40 TP, 1 FP, 4 FN, 2 TN, F1 94,12%.

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:218–261,318–325, src/tracking/verifier.py:145–181,280–287,306–325,395–424, configs/settings.yaml:43–50] Mỗi clip dài 10 giây, 240 khung. Đánh số từ 1, suy luận ở khung 1, 4, …, 238. Tại 8 lượt/giây, chỉ hai lần thấy thật hợp lệ liền nhau mới cộng tối đa 0,125 giây. Hộp tạm không cộng thời gian. Nếu khoảng trống vượt 1,5 giây thì phải tích lũy lại. Để xác nhận cần đủ 3 giây, mật độ ít nhất 75% (19/25 khi đủ cửa sổ), đủ đứng yên và điểm trung bình ít nhất 40%. Điểm dùng cho quyết định lấy từ chuỗi hợp lệ đang xét, có thể khác trung bình cả clip. Chấm dương nếu track đã từng được xác nhận.

## 2. Kết quả của từng biển

[SỐ LIỆU THỰC NGHIỆM: trace.csv, summary.json] Mỗi hàng dưới đây có 80 lượt suy luận. "Trống" là lượt không có cả hộp thật lẫn hộp tạm của ID đó. Thời gian tối đa là số giây tích lũy cao nhất trước khi bị đặt lại hoặc hết clip.

| Đối tượng | Track | Thấy thật | Hộp tạm | Trống | Tối đa | Kết quả |
|---|---:|---:|---:|---:|---:|---|
| V1_OBJ_6 | 13 | 34 | 13 | 33 | 3,625 s | FN do mật độ |
| V3_OBJ_16 | 13 | 39 | 25 | 16 | 2,625 s | FN do thời gian |
| V3_OBJ_17 | 9 | 25 | 29 | 26 | 0,875 s | FN do thời gian |
| V6_OBJ_13 | 16 | 46 | 27 | 7 | 3,625 s | FN do điểm trung bình |
| Video 6, ngoài nhãn | 11 | 76 | 4 | 0 | 9,000 s | FP, xác nhận ở khung 73 |

[SỐ LIỆU THỰC NGHIỆM: trace.csv] Cả 144 lần quan sát thật của bốn FN đều đạt điều kiện không gian, không lần nào bị đánh dấu di chuyển. Mỗi track ghép với một ID nguồn duy nhất trong các lượt quan sát thật. Mất dấu vẫn có thể xảy ra khi ID không đổi. Chưa có căn cứ quy lỗi trực tiếp cho bộ lọc chuyển động hoặc mở rộng ROI để cứu các lượt đã quan sát được.

### Video 1 · V1_OBJ_6 · Biển xanh sau mái hiên

[SỐ LIỆU THỰC NGHIỆM: trace.csv, khung 202–223] Khung 202 vừa đủ 3 giây nhưng chỉ có 7/25 lượt hợp lệ. Cả 7 lần đạt thời gian đều trượt mật độ, cao nhất 11/25. Điểm trung bình ở các lần này cao nhất 30,55%, cũng dưới 40%. Nới riêng mật độ sẽ vẫn vướng điểm trung bình nếu giữ nguyên chuỗi.

### Video 3 · V3_OBJ_16 · Bảng nền tối cạnh bảng trắng

[SỐ LIỆU THỰC NGHIỆM: trace.csv, khung 142–190] Khung 142 đã tích lũy 2,625 giây, còn thiếu 0,375 giây. Tại khung 145, hộp gần nhãn có IoU 0,6053, điểm 0,24126, nhưng chi phí ghép vòng đầu với T13 là 0,84875, cao hơn mức cho phép 0,80. Trong 15 lượt từ khung 145 đến 187, lượt nào cũng có hộp gần nhãn trước ByteTrack nhưng chỉ còn hộp tạm của T13 ở đầu ra. Khung 190 thấy lại T13 sau 2 giây, thời gian về 0. Đây là trường hợp nên kiểm tra việc liên kết hộp trước khi cân nhắc bổ sung dữ liệu huấn luyện.

### Video 3 · V3_OBJ_17 · Biển cam sau biển Nghỉ trọ

[SỐ LIỆU THỰC NGHIỆM: trace.csv, khung 1, 49–94, 112–181] Lượt đầu ByteTrack đã trả ID 9 nhưng điểm 0,20765 dưới mức kích hoạt 0,22. Có 31 lượt hộp gần nhãn ở nhóm điểm thấp khi T9 đã mất dấu và 23 lượt không có hộp đủ gần. Hai khoảng cách giữa lần thấy thật dài 1,875 và 2,875 giây. Tích lũy tối đa 0,875 giây. Tổng số 25 lần thấy thật không tương đương 25 lần liên tục.

### Video 6 · V6_OBJ_13 · Bảng đỏ dưới mái xa

[SỐ LIỆU THỰC NGHIỆM: trace.csv, khung 127–142] Hộp nhãn chỉ 23 × 38 px. Tại khung 127 có 3 giây tích lũy, 22/25 lượt hợp lệ, điểm trung bình 30,08%. Đây là giá trị cao nhất trong 6 lần qua đủ các điều kiện trước khi xét điểm. Cả 6 đều dưới 40%. Điểm cao nhất của một ảnh riêng lẻ không đại diện cho độ tin cậy cả chuỗi.

### Video 6 · T11 · Vùng hẹp ngay trên bảng trắng

[SỐ LIỆU THỰC NGHIỆM: summary.json, trace.csv, khung 73, artifacts/runs/ground_truth/draft.json] Khung 73 phát cảnh báo tại [802, 317, 823, 353], đạt 3 giây, 25/25 lượt, điểm trung bình 54,17%, chồng ROI 74,8% và đạt kiểm tra đáy. Hộp trên tiếp giáp bảng trắng V6_OBJ_6 [781, 353, 828, 400]. IoU lớn nhất của 76 hộp quan sát với từng hộp trong 5 biển đã loại của video 6 đều bằng 0. Kiểm tra riêng từng cặp với 12 nhãn chính thức cũng không có cặp đủ điều kiện. Giữ FP, không thêm lại nhãn hay loại cảnh báo khỏi mẫu tính.

[ĐÃ XÁC MINH TRONG CODE: src/violation/checker.py:66–84, src/evaluation/scoring.py:83–100,212–217] Bộ kiểm tra dùng đáy hộp và diện tích giao với đa giác 2D. Một hộp nằm phía trên mái vẫn có thể đạt hai điều kiện này. Track từng xác nhận mà không ghép được nhãn sẽ được tính FP.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Vùng màu nâu có dây và tán cây che khuất. Ảnh không đủ để khẳng định đó là vật gì hoặc có chân đứng trên hè. Không dùng tên gọi suy đoán làm nhãn mới. Việc hai hộp không giao nhau cũng không xác lập hai vật thể vật lý riêng biệt.

## 3. Tách lỗi quan sát khỏi lỗi xác nhận

[SỐ LIỆU THỰC NGHIỆM: trace.csv, summary.json] Chỉ xét các lượt không có quan sát thật của ID mục tiêu, gồm cả hộp tạm. Dò hộp có IoU cao nhất với nhãn, yêu cầu IoU ≥ 0,30. Riêng T11 lấy hộp khung 73 làm mốc hình ảnh. Đây là phép dò chẩn đoán, tách biệt với phép ghép để chấm điểm.

| Track | Không có hộp đủ gần trước ByteTrack | Có hộp gần nhưng ByteTrack không trả hộp đó | Có ID nhưng bị lọc khi kích hoạt |
|---|---:|---:|---:|
| V1 · T13 | 26 | 20 | 0 |
| V3 · T13 | 3 | 38 | 0 |
| V3 · T9 | 23 | 31 | 1 |
| V6 · T16 | 7 | 27 | 0 |
| V6 · T11 | 4 | 0 | 0 |

[ĐÃ XÁC MINH TRONG CODE: src/tracking/tracker.py:257–265,340–349,387–390, configs/bytetrack_custom.yaml:6–12, ultralytics 8.4.152 trackers/byte_tracker.py:302–317,367–378,417–439,507–512] Đầu vào ByteTrack đã qua ngưỡng suy luận 0,08. Vòng 1 xét nhóm từ 0,20 và có kết hợp điểm tin cậy. Vòng 2 chỉ xét track còn ở trạng thái Tracked cho nhóm điểm thấp. Mức 0,22 ở lớp ứng dụng là điều kiện kích hoạt trong ROI. Mức 0,40 ở bộ xác nhận áp dụng lên điểm trung bình của chuỗi.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Hộp gần có thể thuộc biển bên cạnh. Không có hộp đủ gần có thể do điểm thấp, lệch tọa độ hoặc không nhận diện. Các lượt 960 px được chọn thích ứng, nên không thể suy ra độ phân giải nào tốt hơn qua số lần xuất hiện riêng của chúng.

## 4. Hướng thử tiếp theo, chưa áp dụng

1. Chạy đối chứng toàn khung và cắt ROI bằng cùng bộ GT, giữ các ngưỡng khác cố định. Đo từng biển, cảnh báo thừa, số lần suy luận, độ trễ và tốc độ trên cùng CPU.
2. Nếu bảng tối vẫn đứt đoạn, kiểm tra riêng chi phí ghép trên cặp biển sát nhau. Kiểm tra cả nguy cơ đổi ID hoặc gộp biển. Không cộng thời gian cho hộp tạm.
3. Chỉ xem xét bổ sung ảnh biển nhỏ, biển che một phần và mẫu âm trên cao khi vẫn thiếu bằng chứng hình ảnh. Giữ sáu video này tách khỏi tập huấn luyện. Khi đã dùng chúng để chọn cấu hình, cần cảnh khác để đánh giá độc lập.

## 5. Tái lập

Chạy tại thư mục gốc trên môi trường đã cài của dự án. Chọn thư mục đầu ra chưa tồn tại. Lệnh tái tạo CSV và JSON. Trang HTML đi kèm là bản xem ngoại tuyến của lượt đo này.

```powershell
python scripts/check_frozen_gt.py
python scripts/diagnose_gt_v1.py artifacts/runs/gt_22_3/kiem_tra_01
```

[ĐÃ XÁC MINH TRONG CODE: scripts/diagnose_gt_v1.py:38–156] Công cụ chạy trong tiến trình riêng, theo dõi đầu vào và đầu ra ByteTrack, ID, chuyển động và bộ xác nhận. Các hàm gốc vẫn ra quyết định. Công cụ dừng nếu dữ liệu hoặc kết quả không khớp mốc. Tọa độ hộp đã bỏ chỉ dùng để đối chiếu. Trường `draft_checked` cho biết có kiểm tra trực tiếp với bản nháp cục bộ hay không.

`frame` đếm từ 1. `t` tính theo đồng hồ của dự án. `kind` gồm seen, coast và missing. `gate` là điều kiện đầu tiên chặn xác nhận hoặc pass. `avg` là điểm trung bình của chuỗi đang xét. `first_cost` chỉ có khi cặp tham gia vòng ghép đầu. `byte_state_before` bằng 1 khi đang theo dõi và 2 khi đã mất dấu. Ô trống không có nghĩa là điểm bằng 0.
