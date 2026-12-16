# Luồng xử lý của DATN20224083 v2.0

[Kiến trúc tổng thể](../../README.md) · [Bảng tra mã nguồn](Bang_tra_cuu_kien_thuc.md) · [Kết quả kiểm chứng](../reports/muc_12_6f5cbfe/bao_cao.md)

## Đọc lưu đồ theo một lần suy luận

```mermaid
flowchart TD
    IN["Đọc khung và thời điểm"] --> DIS{"Phiên live bị gián đoạn?"}
    DIS -->|Có| RESET["Xóa trạng thái bám vết và xác minh cũ"]
    RESET --> K
    DIS -->|Không| K{"Đến lượt suy luận?"}
    K -->|Không| SHOW["Hiển thị hoặc đọc tiếp"]
    K -->|Có| T["Tiền xử lý, YOLO26n, ByteTrack, ghép ID"]
    T --> G["Kiểm tra đa giác, điểm đáy và phần giao"]
    G --> C{"Hộp giữ tạm hoặc ID lặp trong bước?"}
    C -->|Có| HOLD["Giữ hiển thị, không cộng giây hay phát cảnh báo"]
    HOLD --> SHOW
    C -->|Không| S{"Đạt điều kiện không gian?"}
    S -->|Không| O["Cập nhật chuỗi ngoài vùng"]
    O --> SHOW
    S -->|Có| M{"Đang di chuyển?"}
    M -->|Có| R["Xóa chuỗi ứng viên, báo lý do"]
    R --> SHOW
    M -->|Không| V["Cộng thời gian hợp lệ và cập nhật cửa sổ"]
    V --> F{"Đủ thời gian, tỷ lệ, độ tĩnh và độ tin cậy?"}
    F -->|Chưa| U["SUSPECTED"]
    U --> SHOW
    F -->|Đủ| A["CONFIRMED ở tầng thuật toán"]
    A --> D{"Có sự kiện mới và cho phép lưu?"}
    D -->|Không| SHOW
    D -->|Có| E["Kiểm tra trùng, lưu ảnh và ghi SQLite"]
    E --> P{"Đã ghi hoặc có hồ sơ tương ứng?"}
    P -->|Có| ACK["Xác nhận đã tiếp nhận sự kiện"]
    P -->|Lỗi| RETRY["Báo lỗi và cho phép thử lại"]
    RETRY --> SHOW
    ACK --> SHOW
```

Sơ đồ mô tả nhánh có đối tượng trong monitor hoặc trình phát AI. Khi không có quan sát mới, trạng thái cũ còn chịu giới hạn thời gian. Phát tệp gốc và chạy đánh giá có nhãn không đi qua nhánh tạo hồ sơ của monitor.

[ĐÃ XÁC MINH TRONG CODE: main.py:280–365, src/tracking/verifier.py:245–289,343–410, src/evidence/recorder.py:21–75, src/dashboard/web_app.py:4071–4105,4303]

## 1. Nguồn dữ liệu và thời gian

- Với tệp 24 FPS và `frame_skip=2`, mỗi ba khung có một lần suy luận. Thời gian video quyết định khoảng quan sát. Tốc độ đọc tệp khi tắt đồng bộ có thể cao hơn 24 FPS.
- Với camera trực tiếp, luồng nền giữ khung mới. `MAX_CAPTURE_GAP_SECONDS=0.6` xét khoảng giữa hai lần giải mã thành công. `MAX_FRAME_AGE_SECONDS=0.6` giới hạn tuổi khung chờ. Đổi phiên, khoảng gián đoạn thu hình hoặc đổi kích thước có thể yêu cầu đặt lại trạng thái. Một lượt ghi JPEG lâu ở luồng xử lý tự nó chưa chứng minh camera mất tín hiệu.
- Từng ID có giới hạn riêng `max_observation_gap_seconds=1.5`. Quá giới hạn giữa các quan sát hợp lệ thì bắt đầu lại. Giới hạn này không thay thế kiểm tra sức khỏe nguồn.

[ĐÃ XÁC MINH TRONG CODE: src/camera/stream_reader.py:23–24,123–190, main.py:280–340, src/tracking/verifier.py:139–173,245–251]

## 2. Từ ảnh đến ứng viên

| Bước | Quy tắc ở cấu hình dùng chấm |
|---|---|
| Cấu hình | YAML cung cấp mặc định. Tham số CLI và tùy chọn trình phát có thể thay đổi cấu hình phiên. Khi so sánh cần ghi cả ngưỡng thực dùng |
| Nhận diện | ONNX cơ sở 640 px. Có thể quét 960 px theo chu kỳ khi có ứng viên yếu trong ROI hoặc đến kỳ quét rộng. CLAHE có điều kiện khi độ sáng trung bình dưới 65 |
| Bám vết | Bộ đếm ID theo phiên. Làm trơn EMA với α = 0,45 khi đủ điều kiện và tâm lệch tối đa 20 px. Nối lại ID dựa trên hình học. Hộp giữ tạm được đánh dấu `is_coasted` |
| Ngưỡng | `conf` cấu hình 0,25. Khi bật thích ứng, kích hoạt trong/ngoài ROI ở 0,22/0,45. Ngưỡng giữ 0,08 còn chịu ràng buộc ngoài vùng. Đây là các bước lọc khác nhau |
| Không gian | Phần giao chia cho diện tích hộp phải đạt ít nhất 30%. Khi bật kiểm tra chân, ít nhất **một trong ba** điểm đáy thỏa quy tắc tiếp xúc với biên dung sai 15 px |
| Chuyển động | Trong cửa sổ 1 giây, vận tốc trên 35 px/s **hoặc** độ dời vượt ngưỡng hiệu dụng làm mất chuỗi ứng viên. 40 px là giới hạn trên khi ngưỡng co theo kích thước hộp |

[ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:17–94, src/utils/config_loader.py:96–258, src/tracking/session_bytetrack.py:10–19, src/tracking/tracker.py:172–250,284–325,387–413, src/violation/checker.py:67–84, src/tracking/motion_filter.py:114–134]

Với monitor, `--edge-roi` yêu cầu mô hình ONNX và ROI cắt được, đúng nguồn và có độ phân giải tham chiếu. Tệp phát đồng bộ, `skip=11` theo YAML. Khi cắt ROI và có CLAHE, tracker có thể tìm lại biển vừa mất ở 960 px vào lượt tiếp theo. Chế độ mặc định vẫn xử lý toàn khung với `skip=2`.

[ĐÃ XÁC MINH TRONG CODE: main.py:66–91,169–190,562–565,595–596, src/tracking/tracker.py:202–225,329–337]

## 3. Vì sao 3 giây cần 25 mẫu ở 8 Hz hoặc 7 mẫu ở 2 Hz?

Ở 24 khung nguồn/giây, bỏ 11 khung sau mỗi lượt AI cho 2 lượt/giây video. Nếu hợp lệ liên tiếp từ đầu, 7 mẫu tạo 6 khoảng nửa giây. Trên tệp, thời gian này tính theo video. Tốc độ xử lý theo đồng hồ máy có thể thấp hơn.

Lần đầu mở chuỗi nên chưa có khoảng thời gian nào. Hai bước liên tiếp đủ điều kiện đóng góp tối đa một chu kỳ, tức 0,125 giây ở 8 Hz. Trong điều kiện liên tục, 24 khoảng cần **25 mẫu**. Một khoảng trống không được cộng bù bằng thời gian đã trôi qua. `confirm_frames=20` chỉ dùng khi tắt chế độ tính giây.

Ngoài 3 giây quan sát, cửa sổ yêu cầu ít nhất 75% bước hợp lệ, đứng yên ít nhất 2 giây và độ tin cậy trung bình đạt 0,40. Các điều kiện có thể cùng tích lũy. Không cộng 3 với 2 để kết luận phải chờ 5 giây. `CONFIRMED` của thuật toán vẫn có thể chỉ tạo hồ sơ chờ người duyệt.

[ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:139–173,269–289,343–398, configs/settings.yaml:42–81]

## 4. Chống lặp và xác minh ảnh

1. Xét cảnh báo đã gửi, vị trí đã giữ trong cùng bước và thời gian chờ 60 giây. Hai hộp cùng vị trí cần IoU ≥ 0,40 và lệch tâm trên mỗi trục không quá 35% kích thước lớn hơn tương ứng. Riêng bộ xác minh còn xét khoảng cách giữa hai tâm trong bán kính chờ thích ứng.
2. Khi cho phép ghi, kiểm tra trong CSDL theo camera và hình học. `pending` và `confirmed` còn hiệu lực không có hạn mặc định. `dismissed` được xét trong 24 giờ tính từ khi duyệt, dùng thời gian hồ sơ nếu thiếu. Có kiểm tra lại khi ghi để xử lý hai phiên ghi cạnh tranh.
3. `raw` là JPEG từ khung chưa vẽ, `crops` là ảnh cắt, `records` là JPEG có chú thích. SQLite lưu SHA-256 của `records`. Việc băm thêm hai lớp kia ở mục 12 chỉ phục vụ đối chiếu hai lần chạy.
4. Cán bộ và đội trưởng xử lý hồ sơ. Đội trưởng có quyền mở lại. Quản trị viên phụ trách tài khoản và ROI. Nhật ký lưu dấu thao tác trong cùng CSDL cục bộ.

[ĐÃ XÁC MINH TRONG CODE: src/incident.py:4–19, src/tracking/verifier.py:179–212,385–410, src/evidence/recorder.py:21–75, src/evidence/saver.py:135–194, src/database/db.py:253–344,575, src/dashboard/web_app.py:4507–4528,4695–4778]

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Hai biển sát nhau, camera bị xê dịch hoặc hồ sơ cũ chưa đóng có thể làm sai việc ghép vụ việc. Cần xem lại ảnh gốc và hoàn cảnh trước khi quyết định.
