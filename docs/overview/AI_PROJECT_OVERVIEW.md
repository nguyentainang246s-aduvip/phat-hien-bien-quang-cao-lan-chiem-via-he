# Luồng xử lý của DATN20224083 v2.0

[Kiến trúc tổng thể](../../README.md) · [Bảng tra mã nguồn](Bang_tra_cuu_kien_thuc.md) · [Biên bản kiểm chứng](../maintenance/TEST_BASELINE.md) · [Kịch bản demo](../maintenance/DEMO_21_7_5.html)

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

[ĐÃ XÁC MINH TRONG CODE: main.py:304–405, src/tracking/verifier.py:245–325,377–448, src/evidence/recorder.py:21–75, src/dashboard/web_app.py:4273–4334]

## 1. Nguồn dữ liệu và thời gian

- Với tệp 24 FPS và `frame_skip=2`, mỗi ba khung có một lần suy luận. Thời gian video quyết định khoảng quan sát. Tốc độ đọc tệp khi tắt đồng bộ có thể cao hơn 24 FPS.
- Với camera trực tiếp, luồng nền giữ khung mới. `MAX_CAPTURE_GAP_SECONDS=0.6` xét khoảng giữa hai lần giải mã thành công. `MAX_FRAME_AGE_SECONDS=0.6` giới hạn tuổi khung chờ. Đổi phiên, khoảng gián đoạn thu hình hoặc đổi kích thước có thể yêu cầu đặt lại trạng thái. Một lượt ghi JPEG lâu ở luồng xử lý tự nó chưa chứng minh camera mất tín hiệu.
- Từng ID có giới hạn riêng `max_observation_gap_seconds=1.5`. Quá giới hạn giữa các quan sát hợp lệ thì bắt đầu lại. Giới hạn này không thay thế kiểm tra sức khỏe nguồn.

[ĐÃ XÁC MINH TRONG CODE: src/camera/stream_reader.py:25–26,135–205, src/camera/video_file.py:28–116, main.py:304–365, src/tracking/verifier.py:163–181,266–287]

## 2. Từ ảnh đến ứng viên

| Bước | Quy tắc với cấu hình mặc định |
|---|---|
| Cấu hình | YAML cung cấp mặc định. Tham số CLI và tùy chọn trình phát có thể thay đổi cấu hình phiên. Khi so sánh cần ghi cả ngưỡng thực dùng |
| Nhận diện | 640 và 960 là kích thước đầu vào suy luận, khác độ phân giải video. Với cơ sở 640, tracker chọn 960 mỗi 16 lượt AI nếu có vết trong ROI còn thấy với điểm dưới 0,42 và mỗi 32 lượt dù không có vết yếu. CLAHE chỉ áp dụng khi mức xám trung bình trên mẫu lấy cách 4 pixel theo mỗi trục dưới 65 |
| Bám vết | Bộ đếm ID theo phiên. Làm trơn EMA với α = 0,45 khi đủ điều kiện và tâm lệch tối đa 20 px. Nối lại ID dựa trên hình học. Hộp giữ tạm được đánh dấu `is_coasted` |
| Ngưỡng | `detector.conf_threshold` là 0,25. Khi bật lọc hai ngưỡng, tracker truyền 0,08 cho bước nhận diện. Với đa giác hợp lệ, ngưỡng ứng viên mới trong ROI là max(0,22, 0,20) = 0,22. Chỉ vết khớp mới được xét giữ ở 0,08. Ngoài ROI cần ít nhất 0,45 cho cả hai trường hợp |
| Không gian | Xét từng đa giác riêng. Phần giao chia cho diện tích hộp phải đạt ít nhất 30% ở một vùng. Khi bật kiểm tra chân, ít nhất **một trong ba** điểm đáy thỏa quy tắc tiếp xúc với biên dung sai 15 px |
| Chuyển động | Trong cửa sổ 1 giây, vận tốc trên 35 px/s **hoặc** độ dời vượt ngưỡng hiệu dụng làm mất chuỗi ứng viên. 40 px là giới hạn trên khi ngưỡng co theo kích thước hộp |

[ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:17–94, src/utils/config_loader.py:96–258, src/tracking/session_bytetrack.py:10–19, src/tracking/tracker.py:183–266,325–365,424–454, src/violation/checker.py:67–88,113–136, src/tracking/motion_filter.py:114–134]

**Ba tham số dễ đọc nhầm** · `track_buffer=60` tính theo lần cập nhật ByteTrack. Khi bỏ khung, không quy đổi cố định thành 2,5 giây theo FPS nguồn. `match_thresh=0.80` là ngưỡng chi phí ghép vòng đầu. Với `fuse_score` bật, chi phí là 1 − IoU × điểm phát hiện. Mức này khác ngưỡng giao 30% giữa hộp và vỉa hè. Riêng trên Web, chọn “Ngưỡng theo cấu hình” giữ ngưỡng kích hoạt 0,22. Truyền tường minh `--conf 0.25` từ CLI sẽ đặt ngưỡng kích hoạt thành 0,25.

[ĐÃ XÁC MINH TRONG CODE: configs/bytetrack_custom.yaml:6–11, src/tracking/session_bytetrack.py:23–31, requirements.txt:14, src/dashboard/web_app.py:92–108, src/utils/config_loader.py:118–132] Đối chiếu trong Ultralytics 8.4.152 tại `ultralytics/trackers/byte_tracker.py:262–268,376,507–512` và `ultralytics/trackers/utils/matching.py:145–167` của môi trường demo.

Với monitor, `--edge-roi` yêu cầu mô hình ONNX và ROI cắt được, đúng nguồn và có độ phân giải tham chiếu. Nếu không ghi đè bằng `--no-sync` hoặc `--skip-frames`, tệp phát đồng bộ với `skip=11` theo YAML. Khi cắt ROI và có CLAHE, tracker có thể tìm lại biển vừa mất ở 960 px vào lượt tiếp theo. Monitor thông thường xử lý toàn khung với `skip=2`. `--edge` riêng chỉ bật ONNX và đồng bộ theo mặc định. Với nguồn 24 FPS và `skip=11`, nhịp lấy mẫu là 2 Hz. Lúc này tracker giới hạn giữ hộp tạm ở 4 lượt và nhớ nối vết trong 45 lượt, thay cho 16 và 180 lượt ở 8 Hz. Đây là giới hạn lưu trạng thái, không bảo đảm giữ được ID.

[ĐÃ XÁC MINH TRONG CODE: main.py:66–91,145–171,627–628, src/roi/source.py:74–93, src/tracking/tracker.py:141–150,202–225,325–365]

## 3. Vì sao 3 giây cần 25 mẫu ở 8 Hz hoặc 7 mẫu ở 2 Hz?

Ở 24 khung nguồn/giây, bỏ 11 khung sau mỗi lượt AI cho 2 lượt/giây video. Nếu hợp lệ liên tiếp từ đầu, 7 mẫu tạo 6 khoảng nửa giây. Trên tệp, thời gian này tính theo video. Tốc độ xử lý theo đồng hồ máy có thể thấp hơn.

Lần đầu mở chuỗi nên chưa có khoảng thời gian nào. Hai bước liên tiếp đủ điều kiện đóng góp tối đa một chu kỳ, tức 0,125 giây ở 8 Hz. Trong điều kiện liên tục, 24 khoảng cần **25 mẫu**. Một khoảng trống không được cộng bù bằng thời gian đã trôi qua. `confirm_frames=20` chỉ dùng khi tắt chế độ tính giây.

Ngoài 3 giây quan sát, cửa sổ yêu cầu ít nhất 75% bước hợp lệ, đứng yên ít nhất 2 giây và độ tin cậy trung bình đạt 0,40. Các điều kiện có thể cùng tích lũy. Không cộng 3 với 2 để kết luận phải chờ 5 giây. `CONFIRMED` của thuật toán vẫn có thể chỉ tạo hồ sơ chờ người duyệt.

[ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:145–181,266–325,377–426, configs/settings.yaml:42–81]

## 4. Chống lặp và xác minh ảnh

1. Xét cảnh báo đã gửi, vị trí đã giữ trong cùng bước và thời gian chờ 60 giây. Hai hộp cùng vị trí cần IoU ≥ 0,40 và lệch tâm trên mỗi trục không quá 35% kích thước lớn hơn tương ứng. Riêng bộ xác minh còn xét khoảng cách giữa hai tâm trong bán kính chờ thích ứng.
2. Khi cho phép ghi, kiểm tra trong CSDL theo camera và hình học. Nếu video đổi độ phân giải nhưng cùng trường nhìn, quy đổi hộp cũ khi biết kích thước hai khung. `pending` và `confirmed` có bằng chứng hợp lệ chặn trùng không giới hạn thời gian. Nếu ảnh hỏng, có thể tạo hồ sơ bổ sung liên kết bản cũ. `dismissed` chặn mặc định 24 giờ tính từ khi duyệt, dùng thời gian hồ sơ nếu thiếu. `resolved` không chặn tại tầng SQLite.
3. `raw` là JPEG từ khung chưa vẽ, `crops` là ảnh cắt, `records` là JPEG có chú thích. Với cấu hình mặc định, SQLite lưu ba mã SHA-256 tương ứng trong `raw_sha256`, `crop_sha256` và `evidence_sha256`. Khi chuyển sang `confirmed` hoặc `resolved`, máy chủ đối chiếu từng lớp đã đăng ký. Thiếu tệp, thiếu mã băm hoặc sai nội dung sẽ chặn quyết định và trả HTTP 422.
4. Khách phát AI chỉ xem. Phiên đăng nhập được kiểm tra lại trước khi ghi. Cán bộ và đội trưởng xử lý hồ sơ. Chỉ đội trưởng được mở lại. Quản trị viên phụ trách tài khoản và lưu ROI trên Web. Quyết định và nhật ký duyệt được ghi trong cùng giao dịch. Nếu trạng thái đã đổi, tải lại hồ sơ sau HTTP 409.

[ĐÃ XÁC MINH TRONG CODE: src/incident.py:4–19, src/tracking/verifier.py:187–243,427–448, src/evidence/recorder.py:21–75, src/evidence/saver.py:135–198, src/database/db.py:257–300,313–391,405–441, src/dashboard/web_app.py:4321–4334,4580–4585,4947–4954,5004–5077,5098–5108]

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Hai biển sát nhau, camera bị xê dịch hoặc hồ sơ cũ chưa đóng có thể làm sai việc ghép vụ việc. Cần xem lại ảnh gốc và hoàn cảnh trước khi quyết định.
