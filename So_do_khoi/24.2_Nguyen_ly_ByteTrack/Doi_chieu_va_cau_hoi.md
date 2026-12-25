# 24.2 · Nguyên lý ghép nối của ByteTrack

*Hình 2.6a. Ghép nối hai lượt và xử lý che khuất trong cảnh 03*

[Draw.io](Nguyen_ly_ByteTrack.drawio) · [SVG](Nguyen_ly_ByteTrack.svg) · [PNG](Nguyen_ly_ByteTrack.png) · [PDF](Nguyen_ly_ByteTrack.pdf) · [Thuyết minh Word](Thuyet_minh_Nguyen_ly_ByteTrack.docx) · [Thuyết minh PDF](Thuyet_minh_Nguyen_ly_ByteTrack.pdf) · [Dữ liệu đối chứng](Doi_chung_ByteTrack.json)

## Cách đưa vào báo cáo

Đặt sau Hình 2.6 về nguyên lý ByteTrack trong [bản thảo Chương 2](../../Chuong_1_va_2_DATN_CCTV_v2.docx), trước đoạn nói về các kỹ thuật bổ trợ. Số 2.6a là số tạm. Hình 2.6 trong bản thảo trích bài báo, còn các ảnh trong hình này được trích trực tiếp từ [video AI của đồ án](../../7_mau_test_video/gemini_generated_video_bb75d25e.mp4). Ghi nguồn theo video mô phỏng và kết quả chạy của đồ án.

**Điểm cần lưu ý khi ghép báo cáo.** Trong đoạn mô tả lượt 1, bản thảo dùng cận dưới đóng cho nhóm điểm thấp. Với bản Ultralytics đã kiểm tra, nên viết “Với hộp hợp lệ, nhóm cao có c ≥ 0,20 và nhóm thấp có 0,08 < c < 0,20”. Ở lượt 2, chỉ các vết còn hoạt động nhưng chưa ghép được ở lượt 1 mới được xét. Bản thảo gốc chưa được chỉnh sửa.

## Phép đo

- Dùng [video cảnh 03](../../7_mau_test_video/gemini_generated_video_bb75d25e.mp4), [ROI tương ứng](../../configs/roi_gemini_generated_video_bb75d25e.json), [mô hình ONNX](../../models/best.onnx) và [cấu hình mặc định](../../configs/settings.yaml#L19). Video mô phỏng có 240 khung ở 24 khung/giây. Đánh số từ 1. Lấy các khung 1, 4, 7… 238, tổng cộng 80 lượt suy luận. Thời điểm của khung n bằng (n − 1)/24 giây.
- Chạy ba phiên độc lập trên CPU. Phiên chuẩn sử dụng bộ bám vết của dự án. Phiên thứ hai truyền danh sách hộp điểm thấp rỗng vào bước ghép thứ hai. Phiên thứ ba chỉ tắt nối vết của ứng dụng. Mỗi phiên khởi tạo lại tracker. Việc thay đổi chỉ có hiệu lực trong tiến trình đo.
- Ghi lại tọa độ và điểm của hộp trước ByteTrack, cặp ghép trước cập nhật Kalman, ID do ByteTrack trả về và ID của ứng dụng. Chuỗi tọa độ và điểm đầu vào trùng nhau ở cả 80 lượt của ba phiên. Dữ liệu JSON chứa số liệu của từng phiên, các mã SHA-256 và thông tin khung hình. Mọi điểm trên hình làm tròn bốn chữ số sau dấu phẩy.
- Đây là thử nghiệm bám vết trên một cảnh. Phép đo không chạy lại toàn bộ bước xét vi phạm, không đo độ chính xác trên camera thật và không ước lượng mức tăng F1.

## Bằng chứng theo khung hình

| Khung | Thời gian | Quan sát đối với biển “Sửa xe” |
|---|---:|---|
| 49 | 2,000 s | Điểm 0,8503. Hộp ghép ở lượt 1 với ID 3. |
| 82 | 3,375 s | Điểm 0,1487. Hộp ghép ở lượt 2 với ID 3. Cũng tại khung này, biển “Rửa xe” đạt 0,9242 và ghép ở lượt 1 với ID 1. |
| 103 | 4,250 s | Có các hộp nhỏ ở phần đỉnh biển, nhưng ByteTrack không cập nhật được ID 3. Ứng dụng chỉ hiển thị tạm hộp cũ. |
| 109–133 | 4,500–5,500 s | ID 3 biến mất. Khung 109 xuất hiện ID 12 cho phần đỉnh biển (hộp 68 × 25 pixel). Ở khung 133, ID 12 chỉ còn là hộp giữ tạm. |
| 136 | 5,625 s | Ứng dụng đã ánh xạ ID ByteTrack 15 về ID 3. |
| 139 | 5,750 s | Biển hiện rõ, điểm 0,8090. ByteTrack ghép ID 15 ở lượt 1. Người xem thấy ID 3. |

**Cách kiểm chứng khung 82.** Tính IoU giữa hộp dự đoán của vết 3 và hộp phát hiện trước khi cập nhật. Diện tích giao chia cho diện tích hợp cho kết quả 0,7445. Chi phí 1 − IoU xấp xỉ 0,2555, dưới ngưỡng 0,5 của ghép lượt 2. Nhật ký ghi nhận cặp ghép này. Ngưỡng 0,80 trong YAML áp dụng cho chi phí ghép lượt 1, có kết hợp điểm tin cậy, không phải mức IoU tối thiểu chung.

| Chế độ | Khung 82 | Khung 139 |
|---|---|---|
| Mặc định | ID 3 có hộp mới từ lượt 2 | ID 15 của ByteTrack, ID 3 của ứng dụng |
| Tắt ghép lượt 2 | ID 3 chỉ còn hộp giữ tạm | ID 15 của ByteTrack, ID 3 của ứng dụng |
| Tắt nối vết | ID 3 có hộp mới từ lượt 2 | Cả hai ID đều là 15 |

## Căn cứ kỹ thuật

| Cơ chế | Nơi đối chiếu |
|---|---|
| Ngưỡng hai lượt | [Cấu hình ByteTrack](../../configs/bytetrack_custom.yaml#L7) và Ultralytics 8.4.152, tệp `ultralytics/trackers/byte_tracker.py`, dòng 313–318, 375–376, 427–432 và 510–511 |
| Cấp ID và lưu hộp đo | [Bộ bám vết theo phiên](../../src/tracking/session_bytetrack.py#L10) |
| Đưa hộp điểm thấp vào bộ bám vết | [Ngưỡng duy trì](../../configs/settings.yaml#L66), [chọn ngưỡng suy luận](../../src/tracking/tracker.py#L339) |
| Gán lại ID ở tầng ứng dụng | [So khớp vị trí và kiểm tra nhập nhằng](../../src/tracking/tracker.py#L269), [cập nhật ánh xạ](../../src/tracking/tracker.py#L414) |
| Giữ hộp khi thiếu quan sát | [Giữ hộp trên màn hình](../../src/tracking/tracker.py#L434), [bỏ qua khi tính thời gian xác nhận](../../src/tracking/verifier.py#L304) |
| Đối chiếu cảnh | [Mô tả các biển ở cảnh 03](../../docs/reports/muc_13_5/references.json), [kết quả theo biển của mục 16](../../docs/reports/muc_16/clips/signs.csv) |

## Năm câu hỏi bảo vệ

**1. Vì sao hộp 0,1487 vẫn dùng được khi ngưỡng của lượt 1 là 0,20?**

Cấu hình cho phép chuyển hộp điểm thấp vào lượt 2 để duy trì vết đang hoạt động. Tại khung 82, sự chồng lấp đủ lớn giúp ghép hộp này với vết 3. Hộp điểm thấp đó không tự khởi tạo vết mới.

**2. Nhìn thấy ID trên màn hình có chứng minh mô hình vẫn phát hiện được biển không?**

Không. Tại khung 103, hộp được giữ tạm và gắn cờ che khuất. Phần xác minh giữ trạng thái cũ và không cộng thêm thời gian quan sát.

**3. Có thể nói ByteTrack giữ nguyên ID xuyên suốt đoạn xe tải đi qua không?**

Không. ID gốc đổi từ 3 sang 15. Việc khôi phục ID 3 sau đó đến từ cơ chế nối vết của đồ án. Có cả một đoạn ID 3 biến mất khỏi màn hình.

**4. Tại sao cần hai phép đối chứng riêng?**

Tắt từng cơ chế cho thấy lượt ghép thứ hai giúp cập nhật hộp ở khung 82, còn nối vết quyết định ID hiển thị ở khung 139. Nhìn riêng ảnh kết quả cuối sẽ khó phân biệt hai đóng góp này.

**5. Hai biển đứng gần nhau có bị nối nhầm không?**

Rủi ro vẫn tồn tại. Phần mềm so sánh IoU và tránh nối khi các ứng viên có điểm quá gần nhau. Cần kiểm tra thêm nhiều cảnh có hai biển sát nhau và đếm số lần đổi hoặc nhập nhầm ID.

