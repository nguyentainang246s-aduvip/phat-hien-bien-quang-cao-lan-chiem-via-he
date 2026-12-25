# 26.6.39 — Tích hợp xác minh ROI 640 px cho YOLO11n

**Phạm vi** · v15_1_final, ONNX trên CPU, camera cố định, người dùng duyệt cảnh báo. Tính năng đã có trong ứng dụng và mặc định tắt. Khi bật, hệ thống tiếp tục nhận diện toàn khung và chỉ kiểm tra thêm các biển tĩnh đã đạt điều kiện quan sát nhưng có độ tin cậy trung bình thấp.

## Cách thử trên Dashboard

1. Mở lại Dashboard sau khi cập nhật mã. Tại màn hình đăng nhập chọn **Chỉ xem** để tránh ghi hồ sơ vào cơ sở dữ liệu đang dùng. Kiểm tra dòng **Chỉ xem · Không lưu hồ sơ**.
2. Chọn **Video AI → Lớp Phủ AI**, video `video test.mp4`. Giữ ngưỡng mặc định, chọn 640 px, bỏ qua 11 khung. Để cả hai công tắc tắt, xem hết một lượt.
3. Bật **Xác minh ROI**. Video phát lại từ đầu. Trên ROI mặc định đã đối chiếu, sau 10 giây video có 5 cảnh báo thay vì 4. Bộ đếm xác minh tăng 2 lượt. Số này đếm lần suy luận bổ sung, không đếm số biển.
4. **Cắt ROI** chạy trên vùng cắt ngay từ bước nhận diện chính. Hai công tắc loại trừ nhau. Nếu chọn video gốc, cả hai công tắc bị khóa. Khi đã tự vẽ ROI khác, kết quả có thể thay đổi.

Cờ dùng cho một phiên là `--roi-recheck` hoặc `--no-roi-recheck`. Ví dụ mở máy chủ với tính năng bật sẵn bằng `python main.py --mode dashboard --no-roi-crop --roi-recheck`. Khi đặt mặc định trong YAML, bật `enhancements.roi_recheck.enabled` và tắt `enhancements.roi_crop.enabled`. Không kết hợp với `--edge-roi`.

[ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:61–70, main.py:77–84,367–374,604–607, src/dashboard/web_app.py:1885–1902,3076–3109,4446–4452,4500–4504,4717–4734]

## Cách quyết định và giới hạn tài nguyên

- Giữ nguyên ngưỡng trung bình 0,40. Chỉ kiểm tra thêm khi đã đủ thời gian, mật độ quan sát, điều kiện đứng yên và vị trí trong ROI. Hộp dự đoán khi bị che và khung lặp không được bỏ phiếu.
- Dùng ảnh trước khi vẽ, cùng trọng số YOLO11n, bộ dự đoán riêng nạp khi cần. Cắt hình chữ nhật bao ROI với lề cấu hình, quy đổi tọa độ về ảnh gốc. Chỉ ghép hộp đúng lớp, đạt điều kiện không gian, độ tin cậy ≥ 0,40 và IoU ≥ 0,50. Mỗi hộp chỉ ghép với một ID. Không đưa quan sát phụ vào ByteTrack.
- Một lượt suy luận bổ sung dùng chung cho cả khung hình. Mỗi chuỗi ứng viên được thử tối đa 3 lần, cách nhau ít nhất 1 giây. Cần 2 lượt khớp trong 2,5 giây. Chỉ lưu số lần, mốc thời gian và kết quả trên bản ghi ứng viên. Hết chuỗi thì xóa trạng thái phụ.
- Sau khi đủ phiếu, không yêu cầu bỏ phiếu lại cho cùng chuỗi còn hợp lệ. Giữ quy tắc chuyển động, mật độ, ngắt quãng, chống trùng và thử ghi lại sau lỗi. Không tăng điểm tin cậy gốc.
- Nếu thiếu độ phân giải ROI hoặc tắt bộ lọc chuyển động, bỏ qua nhánh phụ. Khi vùng cắt không hợp lệ hoặc phủ toàn ảnh, không gọi YOLO lần hai. Lỗi suy luận phụ sẽ tắt nhánh phụ trong phiên và ghi nhật ký.

[ĐÃ XÁC MINH TRONG CODE: src/tracking/tracker.py:138–190, src/tracking/verifier.py:150–168,250–271,317–324,462–501, src/utils/config_loader.py:77–79,235–239,270–277]

## Kết quả chấm lại bằng mã đã tích hợp

Chạy trực tiếp bộ đánh giá trên 6 video mô phỏng với 43 nhãn dương và 2 nhãn âm. So khớp kết quả từng nhãn với thí nghiệm 26.6.38. Các nhịp là tần suất lấy mẫu theo thời gian nguồn, không phải thông lượng đo trên Pi 4.

| Xác minh ROI | Nhịp | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Tắt | 2 Hz | 38 | 0 | 5 | 2 | 100% | 88,37% | 93,83% |
| Bật | 2 Hz | 40 | 0 | 3 | 2 | 100% | 93,02% | 96,39% |
| Tắt | 8 Hz | 38 | 0 | 5 | 2 | 100% | 88,37% | 93,83% |
| Bật | 8 Hz | 39 | 0 | 4 | 2 | 100% | 90,70% | 95,12% |

Cả hai nhịp đều tìm lại V1_OBJ_6. Chỉ 2 Hz tìm lại thêm V4_OBJ_4. V2_OBJ_9, V3_OBJ_17 và V6_OBJ_14 vẫn bị bỏ sót. Không cộng hai nhịp vì dùng lại cùng video.

[SỐ LIỆU THỰC NGHIỆM: [Điểm chấm lại](scores.csv), [Đối chiếu từng nhãn](../muc_26_6_38/scores.csv), [Chương trình chấm](evaluate39.py)]

## Kiểm tra từ video đến hồ sơ

- **Monitor** chạy 13 video × 2 nhịp × 2 trạng thái = 52 lượt. Đối chiếu thứ tự cảnh báo, ID, hộp, khung phát cảnh báo và khung gọi xác minh với dữ liệu mục 26.6.38. Mỗi nhịp khi bật dùng 9 lần suy luận phụ trên cả 13 video.
- **7 video hồi quy** giữ nguyên chuỗi cảnh báo của thí nghiệm, khớp 15/16 mục tiêu mỗi nhịp. Không có thêm cảnh báo trùng hoặc cảnh báo xe tải. Không cộng nhóm này vào chỉ số của 6 video có nhãn.
- **SQLite** có 109 hồ sơ khi bật và 106 khi tắt. Tổng 215 hồ sơ chờ duyệt và 645 JPEG đã đối chiếu SHA-256 trên các thư mục riêng. Đây là số bản ghi của nhiều lượt chạy lặp.
- **Dashboard** kiểm tra trực tiếp hàm truyền MJPEG bằng chương trình nhận dữ liệu mô phỏng trình duyệt. Giải mã 240 ảnh JPEG mỗi lượt trên video 1, hai lượt đều không ghi hồ sơ. Kiểm tra mã JavaScript bằng Node với phần tử giao diện giả lập. Chưa kiểm tra trực quan trên trình duyệt.

[SỐ LIỆU THỰC NGHIỆM: [Monitor](monitor.csv), [Dashboard](dashboard.json), [Kết quả kiểm tra](verification.txt), [Dữ liệu hồi quy đối chiếu](../muc_26_6_38/regression.csv)]

**Kiểm thử hồi quy toàn dự án** đạt 813 bài và 4 kiểm thử con. [Nhật ký pytest](pytest.txt).

## Tái lập

Từ thư mục gốc dùng môi trường Python 3.12 của dự án, đủ video và các tệp đã ghi trong [danh mục đầu vào](inputs.json). Chạy lần lượt các lệnh bên dưới để tạo lại kết quả. Mỗi lần Monitor ghi vào thư mục mới dưới `artifacts/runs/sweep_26_6_39/`. Các tệp báo cáo cùng tên được ghi lại. Nếu chỉ muốn kiểm tra dữ liệu đang có trên máy đã chạy Monitor, dùng lệnh cuối.

```powershell
python docs/reports/muc_26_6_39/monitor39.py
python docs/reports/muc_26_6_39/evaluate39.py
python docs/reports/muc_26_6_39/dashboard39.py
python docs/reports/muc_26_6_39/verify39.py
```

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Bộ nhãn đã dùng khi thiết kế tính năng, chỉ có hai mẫu âm. Chưa có dữ liệu CCTV độc lập để kết luận tỷ lệ báo sai ngoài thực địa. Bộ dự đoán phụ có thể tăng RAM mỗi phiên và độ trễ ở lần đầu gọi. Cần đo RAM, nhiệt độ và tốc độ trên Pi 4 trước khi quyết định bật mặc định.
