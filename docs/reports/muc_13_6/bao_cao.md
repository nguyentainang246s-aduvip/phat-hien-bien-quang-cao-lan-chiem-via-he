# Mục 13.6 — Giữ ID khi hai hộp gần trùng đổi thứ tự và rà chân biển

**Kết quả chính** · Video 07 chạy toàn khung đã báo biển Ép kính ở giây 3,25. ID sau lọc đổi từ 25 lần xuống 0 lần. Cả 31 cảnh báo cũ của hai chế độ giữ nguyên mọi trường đã ghi. Giữ nguyên mô hình, ROI, các ngưỡng xác nhận và dữ liệu huấn luyện.

[SỐ LIỆU THỰC NGHIỆM: ket_qua.json, kiem_chung.json, canh_bao.csv]

## 1. Lỗi và phạm vi bản vá

Ở lượt đầu, hai hộp ByteTrack cho cùng một biển có ID nguồn 5 và 7. Hộp 5 thắng với điểm 0,62 so với 0,25. Tới khung 4, hộp 7 thắng 0,63 so với 0,57. Bộ lọc bỏ hộp 5. Trước khi sửa, vết 5 mới có một quan sát nên chưa đủ điều kiện nối vết. Tracker cấp thêm một ID cho cùng vị trí. Từ đó hai vết cạnh tranh, thời gian tích lũy của mỗi vết không đạt 3 giây.

[SỐ LIỆU THỰC NGHIỆM: nhật ký 07_A.json của mục 13.5 và 13.6, ket_qua.json]

[ĐÃ XÁC MINH TRONG CODE: src/tracking/tracker.py:257–298,378–395] Bộ lọc giữ tạm tọa độ hộp vừa bị loại trong lượt hiện tại. Với vết mới có đúng một quan sát, chỉ cho phép nối khi cơ chế nối vết đang bật, chưa mất lượt nào, ID cũ vẫn có hộp bị loại do trùng, hộp thắng cùng lớp và IoU đạt ít nhất 0,80 với cả hộp trước lẫn hộp vừa bị loại. Vẫn kiểm tra ghép một-một và loại trường hợp cạnh tranh không rõ ràng. Giữ tọa độ và độ tin cậy của hộp thắng. Không cộng thêm lượt cho hộp bị loại.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] 0,80 là lựa chọn kỹ thuật thận trọng cho ngoại lệ này. Hai biển gần như trùng hoàn toàn theo hình chiếu vẫn có khả năng ghép sai. Ngưỡng chưa được hiệu chỉnh trên camera thực địa. Không gộp hai lịch sử đã tích lũy độc lập. Bản vá ngăn tách vết ở lượt thứ hai khi phát lại từ đầu.

## 2. Chạy lại 7 video

[SỐ LIỆU THỰC NGHIỆM: doi_chieu.csv, canh_bao.csv, ket_qua.json, kiem_chung.json] Dùng đúng 7 MP4, 7 ROI và 29 vị trí của [mục 13.5](../muc_13_5/bao_cao.md). ONNX CPU, 24 FPS nguồn, suy luận 8 lượt/giây. A xử lý toàn khung. B cắt quanh ROI, đệm 8%. Mỗi cột đếm cảnh báo mới tại bộ xác minh trong một lượt chạy.

| Video | A trước | A sau | B trước | B sau |
|---|---:|---:|---:|---:|
| 01 · Ban ngày | 4 | 4 | 4 | 4 |
| 02 · Người mang biển | 1 | 1 | 1 | 1 |
| 03 · Xe tải che khuất | 4 | 4 | 4 | 4 |
| 04 · Ngoài vùng | 0 | 0 | 0 | 0 |
| 05 · Ban đêm | 1 | 1 | 1 | 1 |
| 06 · Nắng và bóng cây | 2 | 2 | 2 | 2 |
| 07 · Đông xe | 3 | 4 | 4 | 4 |
| **Tổng** | **15** | **16** | **16** | **16** |

- Cả 1.088 lượt trùng kết quả trước và sau sửa ở tầng YOLO và ByteTrack. Trong 58 dòng đối chiếu vị trí và chế độ, chỉ 07.1 A thay đổi. Một vết ngoài tham chiếu ở video 07 toàn khung đổi số thứ tự 8 thành 6 do bộ cấp ID đã cấp ít ID hơn. Hộp, trạng thái và thời điểm của vết này giữ nguyên, không phát báo.
- Ép kính ở A vẫn có 64/64 lượt YOLO, 63 lượt bám thật, 1 lượt giữ vết. Trước sửa có 29 lượt ID 5 và 34 lượt ID 7. Sau sửa giữ ID 5 suốt 63 lượt. Thời gian tích lũy cao nhất tăng từ 2,62 lên 7,50 giây. Ở khung 4 có một lần bị đánh dấu chuyển động. Đủ 3 giây tích lũy tại khung 79, tức giây 3,25. B vẫn báo tại khung 73.
- Mỗi chế độ phát đúng một cảnh báo tại từng vị trí trong nhóm 16 biển tĩnh rõ. Nhóm 7 vị trí ngoài vùng hoặc dưới ngưỡng, 1 biển được mang đi và 5 vị trí chưa rõ đều không phát báo. Không thêm cảnh báo trên 38 lượt bám ngoài tham chiếu. Không ghi hồ sơ vào CSDL khi đo.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Các cảnh đều do AI tạo, đã dùng khi phát hiện lỗi. Đây là kiểm thử hồi quy. Chưa có nhãn độc lập để tính độ chính xác ngoài thực địa. Không dùng số lượng cảnh báo thay cho số vi phạm. Chưa đo thêm FPS hoặc Raspberry Pi 4.

## 3. Rà lại nhãn chân biển

[SỐ LIỆU THỰC NGHIỆM: audit_labels.json, nhan_chan_bien.csv, kiem_chung.json] Dùng bản `v13_2b_filtered` sau lọc. Kiểm tra ghép tên ảnh và nhãn, lớp số 0, tọa độ chuẩn hóa, chiều rộng và cao dương, biên hộp. Có 2.042 ảnh train và 257 ảnh valid, tương ứng 6.254 và 704 hộp. Cả 6.958 dòng đạt các kiểm tra này. Có 178 tệp nhãn rỗng. Không đọc nhãn test để chọn mẫu hoặc thay đổi dữ liệu.

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_13_6/inspect_labels.py:27–99] Rà hình của 118 hộp trên 114 ảnh. Chọn 70 hộp theo thao tác có chữ “chân” trong nhật ký 13.2B còn thuộc bản sau lọc. Với thao tác bỏ nhãn con, kiểm tra hộp còn lại phủ phần cũ nhiều nhất. Bổ sung 48 hộp ngoài các ảnh đã chỉnh, 12 hộp mỗi nhóm train/valid × nhỏ/lớn theo thứ tự SHA-256 của tập, tên ảnh và dòng nhãn. Mốc phân nhóm là 1.024 px² khi quy cạnh dài về 640 px.

| Kết quả rà hình | Train | Valid | Tổng |
|---|---:|---:|---:|
| Ưu tiên kiểm tra phần chân vượt hộp | 9 | 3 | 12 |
| Chưa rõ chân, bóng, vật kê hoặc khung khác | 4 | 3 | 7 |
| Không đánh dấu trong lần rà này | 69 | 30 | 99 |

[SỐ LIỆU THỰC NGHIỆM: nhan_chan_bien.csv] Xem trước các dòng có mã 071 (trụ và đế), 077 (chân trái gần bảng khác) và 117 (hai thanh đế). Mã 026 và 028 là hai hướng của cùng cảnh. Mỗi mã chỉ một hộp. Mẫu có chủ đích và có cảnh lặp nên không suy tỷ lệ lỗi toàn tập. Chưa tự sửa 12 hộp hoặc loại ảnh. Chưa xác nhận toàn bộ phần còn lại là nhãn đúng.

[SỐ LIỆU THỰC NGHIỆM: ../muc_13_5/ket_qua.json, doi_chieu.csv] Biển trắng 01.1 vẫn có 52 lượt bám thật ở B và phần giao lớn nhất 17,3%. Một số nhãn cắt mất chân trong mẫu có hình dạng tương tự. Chưa có bằng chứng nhân quả về trọng số đang chạy. Chỉ bao phần đỡ gắn với biển và nhìn thấy được. Không kéo dài hộp đến chân giả định, không hạ ngưỡng diện tích 30%. Chưa đề xuất huấn luyện lại chỉ từ kết quả này.

## 4. Kiểm tra và tái lập

[ĐÃ XÁC MINH TRONG CODE: tests/test_tracking_identity.py:119–173] Bổ sung 9 ca kiểm thử gồm đảo điểm hộp trùng, thiếu hộp cũ, mất lượt, chồng lấn yếu ở từng phép so, tắt nối vết, bộ nhớ bằng 0, biển lân cận và cảnh báo duy nhất sau 3 giây.

[SỐ LIỆU THỰC NGHIỆM: pytest.txt] Toàn bộ 285 kiểm thử đạt trong bản sao cô lập. [So sánh 58 dòng](doi_chieu.csv) · [32 cảnh báo của hai chế độ](canh_bao.csv) · [Kiểm chứng](kiem_chung.json) · [Danh sách 118 hộp](nhan_chan_bien.csv).

Chạy từ gốc dự án với môi trường và dữ liệu cục bộ của đồ án. Các lệnh dưới ghi kết quả thực nghiệm mới vào thư mục riêng. Có thể thêm `--journal` và đường dẫn `01_nhat_ky_sua.csv` cho bước duyệt nhãn để kiểm tra lại cả cách chọn mẫu.

```powershell
python -m pytest tests/ -q
python docs/reports/muc_13_6/compare.py --output artifacts/runs/muc_13_6 --logs
python docs/reports/muc_13_6/inspect_labels.py --output artifacts/runs/muc_13_6/labels
```

Các hàm đo và mốc tham chiếu đọc từ mục 13.5. Giữ nguyên báo cáo cũ để đối chiếu, dùng `compare.py` của 13.6 cho mã nguồn hiện tại.
