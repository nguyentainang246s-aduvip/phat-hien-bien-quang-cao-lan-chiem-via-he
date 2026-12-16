# Mục 13.7 — Chuẩn hóa nhãn chân biển

Đã tạo bản riêng [v13_7](../../../data/datasets/v13_7/data.yaml) từ `v13_2b_filtered`. Có 26 hộp được mở rộng tới phần chân hoặc khung đỡ còn thấy. Số ảnh, số hộp và phân chia train/valid/test giữ nguyên. Chưa huấn luyện, chưa đổi trọng số hay cấu hình chạy.

[SỐ LIỆU THỰC NGHIỆM: [result.json](result.json), [decisions.csv](decisions.csv)]

## Phạm vi quyết định

| Nhóm | Đã xem | Sửa | Giữ |
|---|---:|---:|---:|
| Ưu tiên ở mục 13.6 | 12 | 12 | 0 |
| Chưa rõ ở mục 13.6 | 7 | 4 | 3 |
| Bản cùng hướng hoặc lật ngang kiểm tra thêm | 11 | 10 | 1 |
| **Tổng số hộp trên 30 ảnh** | **30** | **26** | **4** |

[SỐ LIỆU THỰC NGHIỆM: [danh sách 13.6](../muc_13_6/nhan_chan_bien.csv), [quyết định từng hộp](decisions.csv)] Mã ban đầu giữ theo mục 13.6. Đối chiếu thêm các ảnh cùng tập có chung tiền tố tên trước phần `.rf.`, cùng kích thước và tọa độ hộp trùng sau căn hướng. So tương quan ảnh xám 96 × 64 ở hai hướng rồi kiểm tra trực quan từng cặp. Hậu tố `b` là bản đi kèm, gồm 4 bản cùng hướng và 7 bản lật. Có cả các cặp nằm sẵn trong 19 ảnh đầu, ví dụ 026 và 028. Các bản lặp không phải những quan sát độc lập.

### Bảy hộp từng chưa rõ

| Mã | Đáy trước → sau (px) | Căn cứ trên ảnh |
|---|---|---|
| 037, 038 | 394 → 394 | Nét kéo dài trùng với đường gạch. Giữ nguyên vì không tách được thêm phần chân. |
| 042 | 209 → 225 | Hai cạnh kim loại tiếp tục xuống trước bồn cây. |
| 092 | 323 → 332 | Thấy thanh khung nối hai chân. Dừng trước đế ô nằm bên phải. |
| 095, 096 | 327 → 344 | Hai phiên bản cho thấy chân đèn và đế ngắn tách khỏi trụ ô. |
| 104 | 320 → 320 | Chưa xác định được cụm bánh có gắn liền với biển. Giữ cả 104b như cũ. |

[SỐ LIỆU THỰC NGHIỆM: decisions.csv] Tọa độ trước và sau lần lượt là trái, trên, phải, dưới theo pixel ảnh gốc. Dòng nhãn đếm từ 1. Từng hộp chỉ bao phần thấy được, giữ mép trên, mở cạnh bên nếu chân chìa ngang. Ví dụ 071 có trụ đen và đế rời khỏi mép dưới mặt in, đáy tăng từ 456 tới 517 px. Với 078, xe che chân phải nên dùng điểm thấp nhất còn thấy ở chân trái.

[ĐÃ XÁC MINH TRONG CODE: src/violation/checker.py:65–86] Bộ kiểm tra xét điểm đáy và phần diện tích hộp nằm trong vùng. Nhãn chân biển ảnh hưởng cách xác định biên của vật thể. Việc sửa nhãn trong thư mục dữ liệu chưa thay đổi hộp dự đoán của ONNX hiện tại.

## Kiểm tra toàn bộ bản mới

| Tập | Ảnh | Hộp | Tệp nhãn rỗng | Tệp sửa | Dòng sửa |
|---|---:|---:|---:|---:|---:|
| Train | 2.042 | 6.254 | 161 | 18 | 18 |
| Valid | 257 | 704 | 17 | 8 | 8 |
| Test | 267 | 718 | 20 | 0 | 0 |
| **Tổng** | **2.566** | **7.676** | **198** | **26** | **26** |

[SỐ LIỆU THỰC NGHIỆM: [result.json](result.json), [ultralytics.json](ultralytics.json)] Toàn bộ ảnh và 267 nhãn test khớp từng byte với nguồn. Gói ZIP chứa 5.133 tệp, khớp từng tệp trong thư mục. Ultralytics đọc được cả 2.566 cặp, không có cảnh báo, tệp thiếu hay hỏng. Không có ảnh trùng SHA-256 giữa các tập. Tệp nhãn rỗng được giữ như nguồn. Việc kiểm tra định dạng không xác nhận mọi ảnh nền đã được gán đúng.

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_13_7/build_dataset.py:55–100,125–178] Trình tạo đối chiếu tọa độ cũ, hướng lật, lớp, biên, dòng nhãn, tính toàn vẹn ảnh, tập test và từng thành viên ZIP. SHA-256 toàn tập được tính trên chuỗi tên tệp tương đối UTF-8, byte NUL và 32 byte SHA-256 nội dung, nối theo thứ tự tên. Giá trị của ZIP tính riêng trên dữ liệu nén.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Chưa đánh giá cải thiện recall, mAP hoặc cảnh báo từ mô hình mới. Các ảnh nén lại hoặc lật ngang có thể khác SHA-256. Không suy ra toàn bộ kho sạch nhãn hoặc độc lập theo cảnh. Khi so sánh hai mô hình cần dùng chung một bộ valid vì 8 hộp valid đã thay đổi. Tiếp tục giữ test để đánh giá cuối và 7 video AI để kiểm thử hồi quy.

## Tái lập tại thư mục gốc dự án

Dùng Python có Pillow và PyYAML. Dữ liệu nguồn nằm ở `data/datasets/v13_2b_filtered`. Lệnh sau chỉ đọc thư mục `data/datasets/v13_7` và tệp `data/datasets/v13_7.zip` để kiểm tra với nguồn.

```powershell
python docs/reports/muc_13_7/build_dataset.py --verify
```

Khi cần dựng mới từ nguồn ở thư mục trống, dùng lệnh sau. Chương trình từ chối ghi đè một bản dữ liệu đã có.

```powershell
python docs/reports/muc_13_7/build_dataset.py --dest artifacts/runs/rebuild_13_7/v13_7
```

Bản ZIP chứa `data.yaml` tại gốc và ba thư mục train, valid, test. Theo quy tắc Git của dự án, ảnh, nhãn và ZIP nằm cục bộ. Tệp quyết định và trình tạo cho phép dựng lại khi đã có bản nguồn.
