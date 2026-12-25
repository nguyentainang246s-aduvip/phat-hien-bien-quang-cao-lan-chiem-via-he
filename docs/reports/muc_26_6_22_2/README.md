# 26.6.22.2 · Nghiệm thu v15_1_final

**Kết quả**. Đạt các kiểm tra tệp, đồng bộ nhãn, tách nhóm đã biết và đọc dữ liệu trong phạm vi mục này. Giữ nguyên v15_grouped và v14_final. Không huấn luyện mô hình, không chạy dự đoán trên test.

[Mở 36 cặp nhãn trước và sau](review.html) · [Thay đổi nhãn](changes.csv) · [Liên kết cảnh](edges.csv) · [Kết quả kiểm tra](verification.json) · [Mã SHA-256 ZIP](SHA256SUMS)

## Dữ liệu để sử dụng

- [Gói fit](../../../data/datasets/v15_1_final_fit.zip) chứa train, valid, data.yaml và train/rotation.csv. Dùng gói này để chuẩn bị huấn luyện. Các cell cũ kiểm tra v14 chưa tương thích.
- [Gói test](../../../data/datasets/v15_1_final_test.zip) chứa test và final.yaml. Chỉ mở để nghiệm thu sau khi khóa cách chọn mô hình. Giải nén cùng thư mục cha với gói fit.
- [Gói dự phòng](../../../data/datasets/v15_1_final_reserve.zip) chứa 112 B của valid và 113 B của test để truy vết. Không đưa vào học hoặc chấm điểm chính.

| Tập | Nhóm ước lượng | Ảnh A | B dùng chính | Tổng dùng chính | Hộp | Ảnh âm | Hộp nhỏ ở 640 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Train | 480 | 924 | 524 | 1.448 | 4.403 | 124 | 928 |
| Valid | 108 | 198 | 0 | 198 | 598 | 17 | 127 |
| Test | 105 | 198 | 0 | 198 | 597 | 17 | 127 |

[SỐ LIỆU THỰC NGHIỆM: balance.csv, verification.json] 1.320 ảnh A chia 70/15/15 trước khi bổ sung B. Có 1.844 ảnh dùng chính và 225 dự phòng. Giữ đủ 2.069 JPEG. Hộp nhỏ có cạnh ngắn dưới 16 px khi quy cạnh dài ảnh về 640. Các cột b_boxes và b_small trong [balance.csv](balance.csv) của valid/test chỉ mô tả dự phòng. [manifest.csv](manifest.csv) dùng cột old của v14, còn [assignment.csv](assignment.csv) dùng cột old của v15_grouped. 620 ảnh A đổi tập so với v15_grouped, trong đó 144 ảnh train cũ sang test. Không dùng checkpoint đã học dữ liệu của dự án để so sánh trên tập mới.

## Xử lý cảnh và nhãn

[SỐ LIỆU THỰC NGHIỆM: edges.csv, screen.json, rescan.csv] Giữ các nhóm nguồn cũ làm ràng buộc tối thiểu. Đã xem lại hai cặp chưa rõ. A00094/A00110 có cùng biển cơm, cột và vỉa hè bên phải nhưng đường khác nhau. A00150/A00255 có nhà góc, mái và dây điện tương ứng nhưng biển hiệu thay đổi. Để thận trọng, giữ mỗi cặp cùng tập. Đây là quyết định phòng rò rỉ, chưa xác nhận nguồn địa lý.

Rà lại 1.320 A, loại viền trước khi tìm điểm khớp để giảm ảnh hưởng timestamp. Trong 57 kết quả, 6 cặp chưa nằm trong inner.csv của lần trước. Ghép thêm quầy thuốc Thu Trang A00410/A00706, khu chợ A00075/A00344 và cảnh bún bò A01175/A01591. Các cặp còn lại không đủ bằng chứng khớp cảnh. Có 53 liên kết bắt buộc, gồm 32 đề xuất đã duyệt, 2 cặp thận trọng, 16 liên kết vốn cùng tập cần giữ và 3 từ quét bổ sung. 12 cặp còn lại không dùng làm ràng buộc vì khác nền hoặc chỉ khớp chữ, logo. Mọi quyết định có trong [edges.csv](edges.csv). Sau ghép bắc cầu, 732 nhóm thành 693 nhóm. Không có nhóm hoặc liên kết bắt buộc nào cắt qua các tập. Tối ưu trên nhóm với seed 42, cân bằng phân bố ảnh, số hộp, ảnh âm, kích thước hộp, sáng tối, tỷ lệ cặp và số nhóm. Không dùng điểm dự đoán.

[SỐ LIỆU THỰC NGHIỆM: changes.csv] Bỏ 32 khung trên 20 A, gồm 19 khung đã đánh dấu và 13 khung bổ sung khi đối chiếu các ảnh liên quan. Các biển treo, biển nhô ra từ mặt tiền hoặc gắn cao trên trụ/cây được loại theo phạm vi đồ án. Không loại chỉ vì vị trí cao trong ảnh. Bổ sung 3 khung bao phần biển vàng Hớt tóc nam nhìn thấy cùng chân đế ở A01569, A01573 và A01574. Tọa độ pixel và chỉ số dòng cũ tính từ 1 có trong bảng thay đổi. 23 nhãn A và 13 nhãn B đã thay đổi. B dùng lại JPEG có sẵn, nhãn theo A sau sửa, chỉ đổi tâm ngang x thành 1 − x nếu lật. Tổng số hộp trên 1.320 A giảm từ 4.010 xuống 3.981.

## Luân phiên để huấn luyện sau này

[SỐ LIỆU THỰC NGHIỆM: rotation.csv, verification.json] Mỗi cột odd và even trong [rotation.csv](rotation.csv) chỉ định tên ảnh trong train/images ứng với epoch lẻ hoặc chẵn, đếm từ 1. Mỗi pha có 400 A đơn, 262 A có cặp và 262 B, tổng 924 ảnh, 2.786 hộp, 81 ảnh âm. Hai pha phủ đủ 1.448 tệp train. Batch 8 cho 116 batch nếu giữ batch cuối. **YAML mặc định đọc đủ 1.448 ảnh.** Bảng luân phiên chỉ có hiệu lực khi bộ nạp chọn đúng cột, kể cả sau resume. Khi có Mosaic cần giới hạn cả các ảnh phụ theo chính pha đó.

## Kiểm tra và giới hạn

- [verify.py](verify.py) kiểm tra SHA-256 của ba gói cũ và mới, từng tệp ZIP mới, ảnh và nhãn theo bản nguồn, lịch sử sửa dòng, hình học YOLO/COCO, tập dự phòng và lịch luân phiên. [smoke.py](smoke.py) thử hai chế độ SquareData trên CPU với 1.646 ảnh train/valid, kiểm tra lớp và tọa độ sau letterbox 320. Xem [loader_check.json](loader_check.json).
- [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Vẫn có thể tồn tại cảnh chung chưa phát hiện hoặc nhãn sai ngoài mẫu duyệt. Không tuyên bố nguồn độc lập tuyệt đối. Một số ảnh âm có chữ mô tả mẫu như A00502 và A00523. Giữ nguyên để tránh sửa nội dung ảnh. Các trường hợp nền khó gồm xe, tủ hàng, biển gắn cột cần được theo dõi khi đánh giá. Từng kiểm tra trực quan một số ảnh test cho mục đích kiểm toán nhãn và cảnh. Không coi đây là tập thực địa độc lập, chưa có mAP mới, FPS hoặc thử nghiệm Pi 4.

### Chạy lại kiểm tra từ thư mục gốc

```powershell
$py = ".venv-demo/Scripts/python.exe"
$dir = "docs/reports/muc_26_6_22_2"
& $py -B "$dir/verify.py"
& $py -B "$dir/smoke.py"
```

Các script dùng nguồn cục bộ ở mục 26.6.21, 26.6.22 và 26.6.22.1. Nếu cần dựng lại, giữ nguyên danh sách đã duyệt, chạy plan.py rồi export_data.py với --output trỏ đến thư mục mới. Lệnh xuất từ chối ghi đè. rescan.py phục vụ sàng lọc hình ảnh và cần đối chiếu trực quan khi thay đổi đầu vào.
