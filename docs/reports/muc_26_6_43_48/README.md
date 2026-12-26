# 26.6.43–48 · Đo YOLO11n v15_1_final trên sáu cảnh mô phỏng mới

**Trạng thái · Kết quả sơ bộ theo nhãn AI, chờ người duyệt.** Các hộp và ROI được dựng trước khi chạy dự đoán. Trang duyệt không hiện kết quả của mô hình. Nếu đang duyệt nhãn, nên mở trang trước khi đọc bảng điểm.

[Mở trang duyệt](DUYET_6_VIDEO.html) · [Nhãn gốc](draft.json) · [Vùng vỉa hè](roi/) · [Tệp kiểm chứng](proof/) · [Gợi ý bổ sung 6 video](BO_SUNG_6_CANH.md)

## Cách duyệt

1. Mở `DUYET_6_VIDEO.html` bằng Edge hoặc Chrome trên máy có dự án. Giữ nguyên vị trí trang và 6 video ở thư mục `ground truth`. Điền tên hoặc mã người duyệt. Dùng trang này cho H01–H06. Bộ cũ trong GAN_NHAN.cmd vẫn giữ nguyên.
2. Xem hết từng clip. Bật, tắt ROI và nhãn để xem nền. Chỉ tính biển quảng cáo có chân đặt đất. Bỏ qua biển cố định trên cao và ốp tường. Với mỗi biển, kiểm tra mép hộp, chân, loại và vị trí. Chú ý 16 mục có dấu ★. Nếu thấy ROI lệch, ghi mã clip để xử lý riêng, không đổi nhãn nhằm bù sai lệch.
3. Chọn hộp trên video hoặc bên danh sách. Kéo hộp để di chuyển, kéo góc dưới phải để đổi kích thước. Dùng **Vẽ biển** để thêm, chọn **Lấn chiếm** hoặc **Hợp lệ** và sửa tên nếu cần. Trang này dành cho biển đứng yên suốt clip. Ghi riêng trường hợp chỉ xuất hiện một phần thời gian.
4. Bấm **Duyệt** sau khi kiểm tra. Chỉ xác nhận **cảnh trống** nếu không có biển đặt đất nào, kể cả biển hợp lệ. Sửa sau khi duyệt sẽ yêu cầu duyệt lại cảnh đó. Sau 6 cảnh, bấm **Xuất JSON** để tải `GT_V15_6_reviewed.json`. Lưu bản tải xuống. Trình duyệt có thể hạn chế lưu tự động trên trang cục bộ.

## 26.6.43 · Khóa cấu hình

[ĐÃ XÁC MINH TRONG CODE: main.py:66–92,503–508, src/dashboard/web_app.py:74–85, launch_v15.py:11–32] Dùng [cấu hình thực nghiệm riêng](preset.json) chung cho đánh giá, CLI và Dashboard. YOLO11n ONNX chạy CPU, đầu vào 640, xác nhận đa tỉ lệ 960, bật xác minh ROI, tắt cắt ROI, xác nhận 3 giây, giao 30%, ngưỡng tin cậy trung bình 0,40. Bỏ 11 khung sau mỗi lần suy luận trên nguồn 24 fps, tương ứng 2 Hz theo thời gian video. [Khóa 43](lock43.json) lưu mã băm mã nguồn, cấu hình, mô hình và đầu vào kiểm toán. Không sửa thiết lập chung, lệnh khởi chạy cũ hoặc bộ đo Pi 4 đang được nhóm sử dụng.

[SỐ LIỆU THỰC NGHIỆM: proof/old_runs.csv] Chạy lại 13 video cũ trên Windows CPU, 256 lượt chính. Từng danh sách cảnh báo khớp mục 26.6.40 về ID, khung và hộp. Kết quả này kiểm tra hồi quy. Chưa đo phần cứng Pi 4.

Dùng các lệnh sau từ gốc dự án trong môi trường đã cài của máy tính hoặc Pi 4 có đủ cây mã nguồn. Chọn một trong hai. Trình khởi chạy kiểm tra mã băm tệp chạy, bỏ qua bộ nhớ đệm kiểm toán. Dashboard cho phép đổi tham số sau khi mở. Nếu cần tái lập, giữ nguyên cấu hình và chọn đúng ROI. Chế độ monitor là chạy ứng dụng thực, có thể ghi hồ sơ. Đo ngoại tuyến bằng capture.py sẽ không ghi hồ sơ ứng dụng.

```bash
python -B docs/reports/muc_26_6_43_48/launch_v15.py dashboard
python -B docs/reports/muc_26_6_43_48/launch_v15.py monitor "ground truth/gemini_generated_video_0e98d619.mp4" docs/reports/muc_26_6_43_48/roi/H02.json
```

## 26.6.44–45 · Nguồn video và nguy cơ trùng cảnh

[SỐ LIỆU THỰC NGHIỆM: inventory.json, neighbors.csv, geometry45.csv] Sáu tệp 1280×720, 24 fps, 240 khung/tệp, tổng cộng 60 giây. Đối chiếu 1.440 khung theo cả chiều gốc và lật ngang với 2.069 ảnh gồm train, valid, test và dự phòng, 3.072 khung của 13 clip cũ và các clip mới với nhau. Không thấy trùng điểm ảnh toàn khung. Không có video nào bị loại.

[ĐÃ XÁC MINH TRONG CODE: screen45.py:8–95] Đối chiếu mã băm ảnh v15 và tệp video cũ, tái sử dụng đặc trưng mục 41. So khoảng cách dHash + pHash cho tất cả khung. Sàng lọc ứng viên ảnh bằng băm và phiếu SIFT. Đối chiếu hình học SIFT hai chiều, RANSAC trên khung 1, 120 và 240. [831 hàng kiểm tra](geometry45.csv) gồm 507 ứng viên từ v15 và 324 khung tham chiếu video. Tối đa 7 điểm phù hợp với ảnh v15, 8 với video cũ và 7 giữa các cảnh mới. Rà hình các ứng viên gần nhất chưa thấy cụm đặc trưng đủ thuyết phục để kết luận trùng cảnh.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Chưa có lịch sử ảnh tạo đầu vào để chứng minh độc lập tuyệt đối. Một số mẫu biển và bố cục tương tự, nhất là H03 và H05. Kiểm tra hình học chỉ áp dụng cho ứng viên và một số khung. Không loại trừ mọi trường hợp trùng vùng nhỏ. Cần lưu ảnh nguồn khi mở rộng bộ video.

## 26.6.46 · Nhãn tham chiếu trước suy luận

[SỐ LIỆU THỰC NGHIỆM: draft.json, geometry46.csv, lock46.json] 52 hộp tĩnh trên khoảng 0–10 giây, gồm 47 biển dự kiến cần cảnh báo và 5 biển trên thềm riêng. H01 dự kiến trống. H06 có ba đa giác. Xem hình nguồn ở các khung 1, 60, 120, 180, 240 và phóng to các vùng khó quan sát. Chưa có người xác nhận trọn video. Các hộp đều phù hợp với phép kiểm tra hình học của chương trình, điều này không xác lập đúng sai nghiệp vụ. Nhãn phản ánh quy ước DSS, không kết luận pháp lý.

[Khóa đầu vào trước lần suy luận mới](lock46.json) bao gồm nhãn, video, ROI, mã chấm, cấu hình và kết quả sàng lọc. SHA-256 của chính tệp khóa là `e581128cfd47c091997b9348494936327f5950b61a8d35f8f89db2757a980551`. Mã băm cục bộ hỗ trợ phát hiện thay đổi khi đối chiếu. Không có dấu thời gian của bên thứ ba.

## 26.6.47–48 · Đánh giá sơ bộ

[SỐ LIỆU THỰC NGHIỆM: proof/new_runs.csv, preliminary/scores.csv, preliminary/details.csv] Chạy mới 120 lượt chính, 116 ở 640 và 4 ở 960, thêm 8 lượt xác minh ROI. Cùng cấu hình cho toàn bộ 6 cảnh. Dùng phép ghép một-một v3 của hệ thống, kiểm tra chéo với phép tính mục 42. Cảnh trống đếm track cảnh báo sai, ghi riêng số thông báo, không tạo TN theo khung. Mỗi cảnh đúng 10 giây. Không cộng lại 13 clip phát triển.

| Cảnh · mã tệp | Mô tả | TP | FP | FN | TN |
|---|---|---:|---:|---:|---:|
| H01 · 0d1e7730 | Cảnh trống dự kiến, tủ điện và tấm gỗ | 0 | 0 | 0 | 0 |
| H02 · 0e98d619 | Nhiều biển nhỏ liên tiếp | 9 | 0 | 6 | 0 |
| H03 · 96ec5f31 | Vỉa hè và thềm cửa hàng | 5 | 0 | 2 | 2 |
| H04 · 981d2ff0 | Đêm, đèn xe | 7 | 0 | 0 | 0 |
| H05 · acc0280d | Đường ướt, người cầm ô, bậc cửa | 6 | 0 | 0 | 3 |
| H06 · b9491381 | Ngã tư, ba vùng | 10 | 0 | 2 | 0 |
| **Tổng** | **Quy tắc v3** | **37** | **0** | **10** | **5** |

| Cách chấm đã chọn trước | Precision | Recall | F1 | TP / FP / FN / TN |
|---|---:|---:|---:|---|
| v3 | 100% | 78,72% | 88,10% | 37 / 0 / 10 / 5 |
| IoU trung vị bắt buộc ≥ 0,50 | 89,19% | 70,21% | 78,57% | 33 / 4 / 14 / 5 |

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:50–72,123–161,228–289, score48.py:9–70] Cộng số đếm rồi tính Precision = TP/(TP+FP), Recall = TP/(TP+FN), F1 = 2TP/(2TP+FP+FN). Với 0/0 để trống. Hai phép chấm dùng cùng 37 sự kiện. Siết IoU loại 4 cặp ghép, mỗi cặp thành một FP và một FN. Không có thêm 4 thông báo ngoài luồng. Xem [cảnh báo](preliminary/alarms.json) và [liên kết tại khung báo](preliminary/event_links.csv).

[SỐ LIỆU THỰC NGHIỆM: preliminary/details.csv, preliminary/event_links.csv] Bốn liên kết cần xem kỹ là H03_08, H04_06, H06_07 và H06_09 với IoU trung vị lần lượt 0,469, 0,440, 0,491 và 0,489. Ở thời điểm cảnh báo, 37/37 có nhãn ghép cũng là hộp GT có IoU lớn nhất. Kết quả này không thay thế kiểm tra danh tính bằng mắt. Cả 5 TN v3 đều ghép được track NORMAL. H01 có 0 thông báo trong 10 giây, chưa có căn cứ ngoại suy theo ngày.

[SỐ LIỆU THỰC NGHIỆM: draft.json, preliminary/details.csv] Trong 10 FN có 8 nhãn không ghép track, H02_08 ghép SUSPECTED và H03_05 ghép NORMAL. Sáu FN ở H02. Phân tích thăm dò theo chiều cao hộp GT trên ảnh gốc cho thấy tỷ lệ tìm đúng 8/14 nếu dưới 48 px, 14/18 nếu từ 48 đến dưới 80 px và 15/15 nếu từ 80 px trở lên. Các mốc chiều cao được chọn sau khi đo, không dùng để lọc nhãn hoặc thay đổi ngưỡng.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Sáu video đủ cho một vòng kiểm tra ban đầu. Thiếu tình huống hoàn toàn âm, chỉ có một cảnh trống ngắn. Không tuyên bố Precision 100% trên CCTV thực địa hay tổng quát hóa từ 6 cảnh. Người duyệt sau khi xem điểm có thể bị ảnh hưởng. Nên nhờ thêm một người chưa xem kết quả kiểm tra độc lập. Đợt bổ sung cần khóa nhãn trước khi chấm và báo riêng. Giữ nguyên mô hình.

## Tái lập và lưu trữ

[ĐÃ XÁC MINH TRONG CODE: capture.py, score48.py, launch_v15.py] Chạy từ gốc trên máy kiểm toán. Dữ liệu gốc và bộ nhớ đệm chưa được đẩy lên Git. Tệp trong [proof](proof/) là bản sao nhật ký và dữ liệu suy luận, có tiền tố old hoặc new. Tệp làm việc nằm ở `artifacts/runs/holdout_26_6_43_48`. Bộ chấm đối chiếu cả mã băm của bộ nhớ đệm SIFT mục 41. Không xóa các tệp này. Lần chạy mới cần dùng bản sao dự án với thư mục đầu ra riêng chưa tồn tại. Các tệp khóa, bản nháp và bảng đầu tiên được giữ để truy xuất. Để chấm lại từ bản duyệt, thay đường dẫn JSON và chọn thư mục kết quả mới.

```bash
python -B docs/reports/muc_26_6_43_48/score48.py "GT_V15_6_reviewed.json" "artifacts/runs/holdout_reviewed_v1"
```

Chấm lại dùng dự đoán đã lưu và kiểm tra nguồn, không cần suy luận lại nếu chỉ thay nhãn. Nếu cần sửa ROI, phải lập phiên bản mới và chạy lại suy luận. Không dùng lại kết quả với ROI sai. Thứ tự mã tạo báo cáo là screen45.py, draft46.py, capture.py old hoặc new, score48.py. Tệp khóa được lập trước suy luận, không tự tạo lại khi chấm. Các lệnh tái tạo trên cùng thư mục có thể gặp đầu ra đã tồn tại.

[SỐ LIỆU THỰC NGHIỆM: proof/pytest.txt, proof/pytest_reports.txt, proof/pytest_focus.txt] Kiểm thử theo nhóm gồm 808 bài trong tests và 4 kiểm thử con, 36 bài bổ sung theo pytest.ini, sau đó kiểm lại 100 bài trọng tâm gồm 2 bài mới về CLI và Dashboard. Tổng số bài riêng biệt 846. Kiểm tra Edge cục bộ gồm phát video, đổi loại, thêm, xóa, hoàn tác, lưu lại, giao diện hẹp và xuất JSON trên dữ liệu thử. Không ghi xác nhận giả vào nhãn.
