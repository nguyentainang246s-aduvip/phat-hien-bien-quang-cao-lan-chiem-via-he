# Mục 13.5 — Có cần huấn luyện lại để tìm biển nhỏ?

**Đề xuất giữ trọng số hiện tại.** Trên 7 video mô phỏng, chế độ cắt theo vùng vỉa hè (B) tạo cảnh báo cho 16 vị trí tĩnh rõ trong vùng, so với 15 khi xử lý toàn khung (A). Chênh lệch duy nhất là biển **Ép kính**. YOLO đã thấy biển ở mọi lượt trong cả hai chế độ. Vấn đề trực tiếp nằm ở chuỗi ID sau phát hiện. Hai vị trí cần xem thêm trước khi quyết định bổ sung nhãn là **01.1** và **01.X1**.

[SỐ LIỆU THỰC NGHIỆM: ket_qua.json, canh_bao.csv, doi_chieu.csv]

## Đọc nhanh theo video

| Video | Cảnh | Vị trí tĩnh rõ trong ROI | Báo A | Báo B | Biển được báo thêm ở B |
|---|---|---:|---:|---:|---|
| 01 | Ban ngày | 4 | 4 | 4 | — |
| 02 | Người mang biển | 1 | 1 | 1 | — |
| 03 | Xe tải che biển | 4 | 4 | 4 | — |
| 04 | Trước cửa hàng | 0 | 0 | 0 | — |
| 05 | Ban đêm | 1 | 1 | 1 | — |
| 06 | Nắng, bóng cây | 2 | 2 | 2 | — |
| 07 | Đông xe | 4 | 3 | 4 | Ép kính |
| **Tổng** | | **16** | **15** | **16** | **1 vị trí** |

[SỐ LIỆU THỰC NGHIỆM: run_summary.json, ket_qua.json] 7 video AI, tổng 68 giây, 1.632 khung nguồn ở 24 FPS. Mỗi chế độ xử lý 544 lượt, lấy 1 trong 3 khung. Chạy lại bằng `models/best.onnx` trên CPU. B dùng hình chữ nhật bao ROI có đệm 8% mỗi phía theo kích thước ảnh. Vùng đa giác kiểm tra giữ nguyên. Cả 14 lượt chạy khớp [kết quả 13.4](../muc_13_4/ket_qua.json) về khung báo, ID, hộp và vùng cắt. Thử nghiệm chỉ đếm `is_new_alert` tại bộ xác minh, chưa ghi hồ sơ vào CSDL.

[SỐ LIỆU THỰC NGHIỆM: references.json, ket_qua.json] Rà soát 22 vùng cũ, thêm 1 quỹ đạo mang biển và 6 vùng đáng chú ý. **29 vị trí quan sát** gồm 16 biển tĩnh rõ trong vùng, 7 vị trí ngoài hoặc dưới ngưỡng, 1 biển được mang đi và 5 trường hợp cần xem thêm. Cả 31 cảnh báo của hai lần chạy đều khớp nhóm 16, mỗi chế độ tối đa một lần trên mỗi vị trí. Mức IoU nhỏ nhất khi báo là 0,5083. Trong B, tất cả báo tại giây 3. Trong A, riêng 01.7 báo tại giây 3,875.

## Vì sao thấy biển mà không báo?

[ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:37–50,59–67,85–86, src/tracking/tracker.py:216–254, src/violation/checker.py:65–86, src/tracking/verifier.py:258–291,343–398] Sau ByteTrack, hệ thống còn lọc theo vị trí và độ tin cậy. Bộ kiểm tra cần ít nhất một trong ba điểm đáy chạm vùng theo dung sai 15 px và ít nhất 30% diện tích hộp nằm trong vùng. Bộ xác minh còn xét trạng thái đứng yên, mật độ quan sát, độ tin cậy và thời gian tích lũy theo ID tối thiểu 3 giây. Khung giữ vết tạm khi mất hình không được cộng thời gian.

### 07.1 · Ép kính

[SỐ LIỆU THỰC NGHIỆM: ket_qua.json, mục 07.1 và probes.07_A] Cả hai chế độ thấy biển 64/64 lượt. Trong A có 45 lượt nhiều hộp phát hiện cùng khớp biển, 40 lượt có nhiều hộp ByteTrack. Sau lọc còn 63 lượt, ID 5 xuất hiện 29 lượt và ID 7 xuất hiện 34 lượt. ID đổi 25 lần, thời gian tích lũy cao nhất 2,62 giây. B chỉ có ID 4 suốt 64 lượt và báo ở giây 3.

**Thử giả định riêng trên A.** Phát lại toàn bộ hộp gốc tái lập đúng 3 cảnh báo của video 07. Chỉ đổi ID 7 thành 5 ở 34 quan sát khớp biển này, giữ nguyên hộp và điểm tin cậy, bộ xác minh báo thêm lúc 3,25 giây. Đây là bằng chứng về tác động của việc phân mảnh ID trong clip này. Gộp ID tự động khi có hai biển sát nhau vẫn có thể gộp nhầm.

### 01.1 · Biển trắng sát cửa

[SỐ LIỆU THỰC NGHIỆM: ket_qua.json, mục 01.1 và probes.01_B] A có 21/80 lượt YOLO nhưng không qua ByteTrack. B có 59 lượt YOLO, 52 lượt bám thật, phần giao ROI tối đa 17,3%. Hộp tham chiếu tính cả chân đỡ có 39,9% nằm trong ROI. Với hộp thực `[913,281,949,323]`, giữ nguyên ba tọa độ đầu, đổi đáy từ y = 335 đến y = 336 làm phần giao tăng từ 29,3% lên 30,3%.

**Thử giả định riêng trên B.** Đặt đáy ở y = 343 theo chân đỡ quan sát được cho 52 hộp, phần giao của hộp ví dụ đạt 37,6%. Bộ xác minh báo thêm ở giây 6,50. Lần chạy gốc không báo. Cần thống nhất quy tắc gán nhãn mặt in, khung và chân đỡ trước khi coi đây là bỏ sót. Không tự động kéo dài mọi hộp hay hạ ngưỡng toàn hệ thống.

### Những trường hợp dễ hiểu nhầm khác

[SỐ LIỆU THỰC NGHIỆM: doi_chieu.csv, ket_qua.json]

- **04.1 Giày dép** và **05.1 Cháo đêm** đều có 0 lượt YOLO ở A. B lần lượt thấy 80 và 54 lượt, bám thật 47 và 41 lượt. Phần giao tối đa với ROI đều bằng 0%. Riêng Giày dép có 33 lượt ByteTrack dưới ngưỡng 0,45 áp dụng ngoài vùng. Không có căn cứ yêu cầu cảnh báo cho hai biển theo ROI đã vẽ.
- **01.2 và 01.3** vẫn có 0 lượt YOLO ở cả hai chế độ theo ngưỡng ghép. Cả hai ở ngoài vùng. **01.X1** là bảng nhỏ phía sau biển đỏ. B thấy 22 lượt nhưng chỉ bám thật 10 lượt, tích lũy tối đa 1,12 giây. Chưa xác định đây là bảng có chân riêng hay bảng gắn cột. Nếu được xác nhận là biển cần báo thì B vẫn bỏ sót trường hợp này.
- **02.M** có cờ chuyển động ở 36/38 lượt bám thật trong A và 37/42 trong B. Không phát cảnh báo cho biển được mang. Cảnh báo trong clip thuộc biển Bánh mì đứng yên.
- **03.1** được báo ở khung 73 trước đoạn xe tải che gần hết. B mất bám thật từ khung 85 đến 130, bám lại ở khung 133. Không có báo trùng. Clip chưa kiểm tra được tình huống che kín trước khi đủ 3 giây.
- **05.2** giảm từ 80 xuống 71 lượt bám thật, vẫn báo một lần. **04.X1** nằm hẳn ngoài ảnh cắt. Vì vậy nên giữ công tắc cắt ROI theo camera. Không tự bật mặc định dựa trên 7 clip.

## Đối chiếu từng vị trí

[SỐ LIỆU THỰC NGHIỆM: doi_chieu.csv, canh_bao.csv] Mỗi bộ ba số lần lượt là **lượt YOLO / lượt ByteTrack / lượt bám thật sau lọc**. Mỗi tầng đếm tối đa một lần mỗi khung cho một vị trí, kể cả khi có nhiều hộp. Ký hiệu — nghĩa là không có cảnh báo. Cột thời điểm tính bằng giây từ đầu clip.

| Mã | Vật thể | Phân nhóm | Lượt xét | A | B | Giây báo A → B |
|---|---|---|---:|---|---|---|
| 01.1 | Trắng sát cửa | Cần xem | 80 | 21 / 0 / 0 | 59 / 52 / 52 | — → — |
| 01.2 | Vàng cạnh xe | Ngoài / dưới ngưỡng | 80 | 0 / 0 / 0 | 0 / 0 / 0 | — → — |
| 01.3 | Bảng phía sau | Ngoài / dưới ngưỡng | 80 | 0 / 0 / 0 | 0 / 0 / 0 | — → — |
| 01.4 | Cơm nhà | Trong vùng | 80 | 80 / 80 / 80 | 80 / 80 / 80 | 3,0 → 3,0 |
| 01.5 | Vàng ở giữa | Trong vùng | 80 | 80 / 80 / 80 | 80 / 80 / 80 | 3,0 → 3,0 |
| 01.6 | Vàng phía xa | Trong vùng | 80 | 80 / 80 / 80 | 80 / 80 / 80 | 3,0 → 3,0 |
| 01.7 | Đỏ phía xa | Trong vùng | 80 | 80 / 78 / 78 | 80 / 80 / 80 | 3,875 → 3,0 |
| 01.X1 | Bảng xa sau biển đỏ | Cần xem | 80 | 2 / 0 / 0 | 22 / 10 / 10 | — → — |
| 02.1 | Bánh mì | Trong vùng | 80 | 80 / 80 / 80 | 80 / 80 / 80 | 3,0 → 3,0 |
| 02.M | Trà sữa | Đang mang | 44 | 40 / 38 / 38 | 43 / 42 / 42 | — → — |
| 02.X1 | Vàng sau thân cây | Cần xem | 80 | 0 / 0 / 0 | 0 / 0 / 0 | — → — |
| 02.X2 | Bảng hình bánh | Ngoài / dưới ngưỡng | 80 | 0 / 0 / 0 | 3 / 0 / 0 | — → — |
| 03.1 | Sửa xe | Trong vùng | 80 | 64 / 63 / 63 | 65 / 64 / 64 | 3,0 → 3,0 |
| 03.2 | Rửa xe | Trong vùng | 80 | 80 / 80 / 80 | 80 / 80 / 80 | 3,0 → 3,0 |
| 03.3 | Biển vàng | Trong vùng | 80 | 80 / 80 / 80 | 80 / 80 / 80 | 3,0 → 3,0 |
| 03.4 | Biển trắng xa | Trong vùng | 80 | 80 / 80 / 80 | 80 / 80 / 80 | 3,0 → 3,0 |
| 04.1 | Giày dép | Ngoài / dưới ngưỡng | 80 | 0 / 0 / 0 | 80 / 80 / 47 | — → — |
| 04.2 | Thời trang | Ngoài / dưới ngưỡng | 80 | 80 / 80 / 80 | 80 / 80 / 80 | — → — |
| 04.X1 | Biển bên kia đường | Ngoài / dưới ngưỡng | 80 | 32 / 0 / 0 | 0 / 0 / 0 | — → — |
| 05.1 | Cháo đêm | Ngoài / dưới ngưỡng | 80 | 0 / 0 / 0 | 54 / 41 / 41 | — → — |
| 05.2 | Bún riêu | Trong vùng | 80 | 80 / 80 / 80 | 73 / 71 / 71 | 3,0 → 3,0 |
| 05.X1 | Vật sáng dưới gốc cây | Cần xem | 80 | 0 / 0 / 0 | 0 / 0 / 0 | — → — |
| 06.1 | Cà phê | Trong vùng | 80 | 80 / 80 / 80 | 80 / 80 / 80 | 3,0 → 3,0 |
| 06.2 | Nước mía | Trong vùng | 80 | 80 / 80 / 80 | 80 / 80 / 80 | 3,0 → 3,0 |
| 07.1 | Ép kính | Trong vùng | 64 | 64 / 63 / 63 | 64 / 64 / 64 | — → 3,0 |
| 07.2 | Phụ kiện | Trong vùng | 64 | 64 / 64 / 64 | 64 / 64 / 64 | 3,0 → 3,0 |
| 07.3 | Cơm tấm | Trong vùng | 64 | 64 / 64 / 64 | 64 / 64 / 64 | 3,0 → 3,0 |
| 07.4 | Đỏ phía xa | Trong vùng | 64 | 64 / 64 / 64 | 64 / 64 / 64 | 3,0 → 3,0 |
| 07.X1 | Cụm bảng và giá treo | Cần xem | 64 | 47 / 40 / 40 | 30 / 17 / 17 | — → — |

[SỐ LIỆU THỰC NGHIỆM: ket_qua.json, unmatched_live] Có 38 quan sát bám thật không khớp các vùng tham chiếu, thuộc 7 nhóm theo video, chế độ và ID. Không nhóm nào phát cảnh báo. Đối chiếu ảnh cho thấy một vùng sát biên trái ở 01 A #27, xe tải ở 03 A #4 và B #11, #13, mảnh biển bị che ở 03 A/B #12, người đi xe ở 07 A #8. Không coi tất cả là phát hiện sai vì hộp nhìn thấy một phần có thể không đủ IoU.

## Phạm vi kết luận và cách kiểm tra

[ĐÃ XÁC MINH TRONG CODE: measure.py:28–118, run_ab.py:39–118] Mỗi hộp được ghép với vị trí có IoU lớn nhất nếu đạt 0,30. IoU ghép hình là giao trên hợp hai hộp, khác tỷ lệ diện tích hộp nằm trong ROI. Khi nhiều vết cùng khớp thì chọn vết thật có IoU cao nhất để thống kê ID. Số lần đổi ID tính trên hai lần thấy thật kế tiếp. Cột `live50` cho phép xem độ nhạy khi tăng IoU lên 0,50. Hộp tĩnh giữ nguyên cả lúc bị che. Biển Trà sữa nội suy từ 16 mốc đến khung 130. Khung đánh số từ 1, thời điểm hiển thị là (khung − 1) / FPS.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Các vị trí được rà lại sau khi đã xem kết quả, chưa có nhãn độc lập đầy đủ từng khung. Các con số trên chỉ mô tả 7 video AI. Không suy ra độ chính xác 100%, tỷ lệ báo sai mỗi camera mỗi ngày, hiệu năng Pi 4 hay căn cứ xử phạt. Hai thử nghiệm phát lại chỉ thay đầu vào bộ xác minh và không được cộng vào bảng cảnh báo.

**Điều kiện cân nhắc huấn luyện lại.** Ưu tiên rà cách ghi nhãn chân biển ở bộ 13.2B và xác nhận 01.X1. Chỉ thử tinh chỉnh khi các biển nhỏ có chân rõ, nằm trong vùng và đứng đủ lâu vẫn thường xuyên mất ngay ở tầng YOLO trên nhiều cảnh độc lập. Nếu YOLO thấy liên tục nhưng ID đổi thì ưu tiên kiểm tra liên kết vết. Tách các cảnh mới theo nguồn, giữ riêng 7 clip làm bộ hồi quy và không dùng khung trích từ chúng để huấn luyện.

### Tệp kiểm tra

- [Bảng 58 dòng](doi_chieu.csv) có số lượt, ID, thời gian, phần giao và ghi chú cho từng vị trí ở A và B. [31 cảnh báo](canh_bao.csv) có khung, ID, hộp và độ tin cậy.
- [Kết quả đầy đủ](ket_qua.json) có cả hai phép thử giả định. [Vị trí bổ sung và phân nhóm](references.json) dùng cùng [22 hộp gốc](../muc_13_4/anchors.json). [Thông số chạy](run_summary.json) chứa đường dẫn, SHA-256, cấu hình và phiên bản thư viện.
- Từ thư mục gốc của dự án tại `cef0a8c` với đủ video, trọng số và môi trường tương ứng, chạy lần lượt hai lệnh sau. Lệnh đầu tạo 14 nhật ký `runs/*.json` và đối chiếu 13.4. Lệnh sau tái lập bảng và hai phép thử trong bộ nhớ. Chạy trên bản sao nếu cần giữ kết quả cũ.

```powershell
python docs/reports/muc_13_5/run_ab.py
python docs/reports/muc_13_5/measure.py
```

Sau đó có thể kiểm tra từng dòng và dựng trang xem ảnh ngoại tuyến. Mở tệp `Doi_chieu_13_5.html` vừa tạo trong cùng thư mục, chọn vị trí hoặc cảnh báo để đến khung tương ứng. Trang có 37 khung trích từ video, trong đó có đủ mọi thời điểm phát cảnh báo.

```powershell
python docs/reports/muc_13_5/check.py
python docs/reports/muc_13_5/viewer.py
```
