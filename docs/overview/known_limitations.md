# GIỚI HẠN KỸ THUẬT HIỆN TẠI & HƯỚNG PHÁT TRIỂN (KNOWN LIMITATIONS — VERSION 2.0 YOLO26n)

> Tài liệu này công khai minh bạch các giới hạn kỹ thuật của hệ thống ở trạng thái hiện tại (**YOLO26n End-to-End Dynamic ONNX + ByteTrack + Spatial 3-Point/Overlap + Temporal Verifier**), phân biệt rõ các vấn đề **đã khắc phục** trong mã nguồn và các giới hạn **còn tồn tại / chưa đo** kèm hướng phát triển.

---

## 1. Phân biệt "biển đặt cố định" vs "phương tiện/vật thể dừng tạm thời > 3 giây"

- **Hiện trạng:** Hệ thống dùng `MotionFilter` (`max_velocity_pixels_per_sec = 35.0 px/s`, `max_displacement_pixels = 40.0 px`, `min_stationary_seconds = 2.0s`) kết hợp `TemporalVerifier` (`confirm_seconds = 3.0s`) và chặn hoàn toàn hộp ảo Visual Coasting (`is_coasted = True`) không cho bơm thời gian đứng yên giả.
- **Giới hạn còn lại:** Ngưỡng `confirm_seconds = 3.0s` được thiết lập phù hợp để kiểm chứng trên các đoạn video thực nghiệm ngắn (10 giây/video). Trong vận hành thực địa 24/7, xe tải/xe ba gác dán quảng cáo dừng đèn đỏ hoặc giao hàng trên mép vỉa hè lâu hơn 3 giây vẫn có thể vượt qua bộ lọc đứng yên.
- **Biện pháp vận hành & Hướng phát triển:**
  1. Khi triển khai thực tế 24/7 trên camera cố định, nâng `temporal.confirm_seconds` trong `configs/settings.yaml` lên `30.0 – 60.0s` (biển quảng cáo lấn chiếm thật đứng yên hàng chục phút đến nhiều giờ).
  2. Quy trình **Human-in-the-Loop** trên Web Dashboard giữ mọi hồ sơ mới ở trạng thái `pending` để cán bộ Đội Trật tự Đô thị đối chiếu ảnh toàn cảnh và ảnh nguyên bản trước khi duyệt.

---

## 2. Suy luận hình học 2D thay vì mặt phẳng mặt đất 3D (2D Bounding Box vs Ground Plane)

- **Hiện trạng:** `ViolationChecker` kết hợp 2 điều kiện: (1) ít nhất 1 trong 3 điểm đáy (`bottom_left`, `bottom_center`, `bottom_right`) tiếp xúc đa giác ROI vỉa hè với dung sai `base_margin = 15.0px`, và (2) tỷ lệ diện tích đè `Area(Box ∩ ROI) / Area(Box) >= 30%`.
- **Giới hạn biết trước:**
  - Với góc quay camera nghiêng (oblique view), biển gắn tường tầm thấp hoặc biển sát thềm nhà có cạnh đáy nằm trong biên `15px` của ROI và thân biển chiếu đè lên vỉa hè $\ge 30\%$ vẫn có nguy cơ bị phân loại nhầm là vi phạm (False Positive).
  - Khi người đi bộ hoặc xe máy dừng chắn ngang phần chân tấm biển trong thời gian dài vượt quá dung sai `tolerance_frames`, cạnh đáy `y2` của hộp giới hạn có thể co lên khỏi vùng ROI gây bỏ sót tạm thời.
- **Hướng phát triển:** Áp dụng biến đổi phối cảnh mặt đất (Homography / Inverse Perspective Mapping) dựa trên 4 mốc thực địa của từng góc camera hoặc huấn luyện bài toán phân đoạn thực thể (Instance Segmentation) tách riêng phần chân đế tiếp đất.

---

## 3. Phạm vi ẩn danh dữ liệu cá nhân & Bảo mật truy cập

- **Hiện trạng:** Hệ thống lưu đồng thời 3 lớp ảnh bằng chứng (`artifacts/evidence/raw/`, `crops/`, `records/`) kèm mã băm toàn vẹn **`SHA-256`** trong SQLite WAL và tích hợp **phân quyền RBAC 3 vai trò (`admin`, `officer`, `supervisor`) + Audit Trail bất biến** trên Web Dashboard cục bộ (`127.0.0.1:8501`).
- **Giới hạn & hướng phát triển:** Phiên bản đồ án tập trung vào độ chính xác phát hiện biển hiệu và toàn vẹn chứng cứ nên **chưa tích hợp tự động làm mờ khuôn mặt người đi đường hay biển số xe** trên ảnh toàn cảnh; khi triển khai thực địa cần bổ sung mô-đun ẩn danh dữ liệu cá nhân và cấu hình truyền tải HTTPS/TLS.

---

## 4. Phần cứng thiết bị biên đích (Raspberry Pi 4) — `[CHƯA ĐO TRỰC TIẾP]`

- **Hiện trạng:** Các số liệu tốc độ lịch sử nêu ở đây (ONNX Runtime CPU `51.8 – 54.1 FPS`, steady-state `55.8 – 58.4 FPS` với `frame_skip = 2` trên 3 clip mô phỏng có nhãn, và `22.7 FPS` / E2E Latency `44.04 ms` khi chạy `frame_skip = 0` trong `benchmark.py`) được **đo trực tiếp trên CPU laptop phát triển (`Intel Core i5-10300H`)**.
- **Giới hạn:** Thiết bị biên mục tiêu là **Raspberry Pi 4** hiện **chưa có phần cứng thật để đo trực tiếp** FPS, mức chiếm dụng RAM và nhiệt độ dưới tải ghi ảnh + SQLite WAL liên tục 24/7. Mọi cấu hình chạy biên (như `--skip-frames 11`, `--onnx`) là cấu hình thiết kế sơ bộ dựa trên độ phức tạp mô hình thấp của YOLO26n (`2.38M` tham số sau fuse, `5.3 GFLOPs`).

---

## 5. Các mối đe dọa đến tính hợp lệ thực nghiệm (Threats to Validity)

1. **Quy mô tập video kiểm thử hệ thống còn nhỏ:**
   - Đánh giá đầu-cuối (`src/evaluation/evaluate_videos.py`) hiện chạy trên **3 video mô phỏng góc nhìn CCTV tạo bằng AI từ ảnh** (`720 frames`, tổng thời lượng `30.0 giây`, `16` đối tượng trong `configs/video_ground_truth.json` gồm `14 VIOLATION` và `2 NORMAL`). Ba clip AI khác chỉ dùng thử tải. Chưa có dữ liệu quay thực địa để đo tỷ lệ báo sai theo camera/ngày. Xem [nguồn video](nguon_video.md).
   - Wilson 95% tham khảo cho Precision là 62,12%–96,26% và Recall là 68,53%–98,73%. Các đối tượng trong cùng clip có thể phụ thuộc nhau. Với hai nhãn NORMAL, không thể ước lượng đáng tin cậy tỷ lệ báo sai ngoài đường.
   - `V2_OBJ_8` có khoảng nhãn 7,29–9,92 giây, ngắn hơn ngưỡng 3 giây. Hộp nằm hoàn toàn trong hộp `V2_OBJ_2`. Chưa đủ bằng chứng quy nguyên nhân cho cắt cụt cuối clip. Giữ FN trong kết quả chính.
   - `V3_OBJ_14` không có track ghép được. TN ở đây có nghĩa không có cảnh báo ghép với nhãn NORMAL. Chưa chứng minh mô hình đã nhận diện và phân biệt được biển hợp lệ.
   - Hai cảnh báo ngoài cặp ghép là FP theo quy tắc chấm. Độ đầy đủ của nhãn cần được xem lại. Xem [mục 08](../reports/muc_08_ec61cf0/bao_cao.md).
2. **Khoảng cách miền dữ liệu huấn luyện (Dataset Domain Shift):**
   - Bộ dữ liệu `v13_clean` gồm **2.674 ảnh** (`2.140 train`, `267 valid`, `267 test`, `8.097` nhãn `bien-quang-cao`) đã được kiểm tra không rò rỉ theo gốc tên ảnh (base stem), nhưng vẫn có tỷ lệ đáng kể ảnh tăng cường/tổng hợp bên cạnh ảnh đường phố thực. Khi triển khai sang các địa bàn có kiểu biển hiệu hoặc cảm biến camera đêm khác biệt, cần thu thập bổ sung dữ liệu thực địa để tinh chỉnh (fine-tune).
3. **Độ nhạy với hiệu chuẩn vùng ROI & xê dịch góc máy:**
   - Kết quả đối sánh Version A vs Version B trên Video 1 chứng minh hệ thống phụ thuộc trực tiếp vào độ chính xác của đa giác ROI lúc lắp đặt. Nếu camera ngoài trời bị gió bão hoặc tác động vật lý làm xoay góc mà chưa vẽ lại ROI, độ chính xác phán quyết không gian sẽ suy giảm; cần bổ sung cảnh báo lệch góc camera tự động trong phiên bản tiếp theo.
