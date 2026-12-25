# 26.6.16 · Truy vết tăng cường dữ liệu của v13_clean

[Mở đối chiếu ảnh](review.html) · [46 cặp cần xem độ sáng](priority.csv) · [Bảng cặp](pairs.csv) · [Bảng biển](signs.csv) · [Tổng hợp](summary.json) · [Kiểm tra độ nhạy](controls.json)

**Quyết định đề xuất** — Giữ v14_final và để D_26n hoàn tất. Việc dùng tăng cường dữ liệu trên tập huấn luyện là hợp lý. Bằng chứng hiện có cho thấy nhiều cặp đã mất một biến thể lật hoặc sáng tối. Chưa có bằng chứng phải thay hàng loạt ảnh vì độ mờ, chia lại dữ liệu hay tạo v14_augmented ngay. Không thể từ phép kiểm toán này quy nguyên nhân chênh lệch mAP cho Roboflow.

## 1. Lịch sử nào kiểm chứng được?

[NGUỒN NGƯỜI DÙNG] Ảnh chụp cấu hình Roboflow ghi Auto-Orient, hai đầu ra mỗi mẫu train, lật ngang, độ sáng từ −15% đến +15%, blur tối đa 1,2 px. Đây là thông tin mức phiên bản. Thiếu ánh xạ ảnh nguồn tới từng đầu ra, thứ tự thao tác và tham số đã lấy mẫu cho từng ảnh. Tên trùng phần trước .rf. chỉ là manh mối. Không xác định được ảnh nào là bản gốc, ảnh nào được xoay theo EXIF, hay ảnh nào từng qua bộ lọc mờ cụ thể. Hai đầu ra cũng không chứng minh mọi ảnh hiện tại phải có đúng một ảnh ghép cặp.

[ĐÃ XÁC MINH TRONG CODE: ../kiem_toan_v13_7/base.py:21–27, groups.py:12–35, policy.py:54–65,71–95] Bước làm sạch xếp tên tệp, lấy ID nhỏ hơn làm đại diện của nhóm. Quy tắc ghép yêu cầu cùng tiền tố, tương quan ảnh xám (NCC) từ 0,85, số hộp bằng nhau và các hộp khớp IoU trên 0,999 sau căn hướng. Sau đó mới xét đại diện theo nhóm nguồn và các ngoại lệ. Chọn ảnh theo thứ tự tên không bảo đảm chọn được ảnh gốc hay ảnh nét hơn. Nhãn có thể được bổ sung từ thành viên khác.

[SỐ LIỆU THỰC NGHIỆM: pixels.csv, pairs.csv, summary.json] Đã kiểm tra SHA-256 ảnh và nhãn của toàn bộ **5.873 mục train/valid** qua ba phiên bản đối với kiểm kê 26.6.13, gồm 2.407 + 2.299 + 1.167 mục. Đây là số mục qua các phiên bản, có tệp lặp. Không đọc ảnh hoặc nhãn test. Trong 2.140 JPG train cũ không có thẻ EXIF, chỉ có một cấu hình bảng lượng tử JPEG. Không thể khôi phục lịch sử tăng cường từ hai dấu hiệu này.

| Dòng dữ liệu train | Số ảnh | Diễn giải |
|---|---:|---|
| v13_clean | 2.140 | 2.120 giá trị SHA-256 ảnh khác nhau |
| Rời tập trước v13_7 | 98 | Bao gồm 20 bản dư giống hệt theo byte, 17 có bản còn trong v14_final và 3 có bản bị loại do nhóm nguồn |
| v13_7 | 2.042 | 1.716 ảnh thuộc 858 cặp và 326 ảnh còn lại |
| Loại thành viên B | 858 | 441 cùng hướng, 417 lật ngang so với A |
| Loại thêm đại diện hoặc ảnh đơn | 154 | 149 do nhóm nguồn, 4 mixed_height, 1 montage |
| v14_final | 1.030 | 749 đại diện của cặp và 281 ảnh ngoài các cặp |

[ĐÃ XÁC MINH TRONG CODE: audit.py:53–100,142–166,228–265] A là đại diện, B là thành viên bị loại. ID bắt đầu từ 0 theo manifest v13_7. Cả hai ảnh hiển thị đều đọc từ v13_clean. Nếu A còn ở v14_final thì byte ảnh đã đối chiếu trùng nhau. Trong 749 A được giữ, 98 tệp nhãn khác byte so với v13_clean, 33 khác byte so với v13_7. Khác byte có thể chỉ do định dạng. Nếu thử biến thể sau này phải lấy nhãn đã duyệt và căn chiều, không chép nhãn cũ trực tiếp.

## 2. 858 cặp có thực sự giống hệt nhau?

[SỐ LIỆU THỰC NGHIỆM: pairs.csv, summary.json] **0/858** cặp giống hệt theo byte, pixel BGR giải mã hoặc pixel BGR sau căn lật. Cả 858 đều cùng kích thước, có NCC sau căn từ 0,965020, trung vị 0,999481. Đối chiếu thêm một-một các nhãn v13_clean sau căn đạt IoU trên 0,999 cho những cặp có hộp. Cặp âm không cung cấp bằng chứng hình học từ nhãn.

| Hướng của B so với A | Chênh độ sáng trung bình tuyệt đối dưới 10 | Từ 10 trở lên | Tổng |
|---|---:|---:|---:|
| Cùng hướng | 128 | 313 | 441 |
| Lật ngang | 122 | 295 | 417 |
| Tổng | 250 | 608 | 858 |

[ĐÃ XÁC MINH TRONG CODE: audit.py:142–203] So sánh hai hướng trên ảnh xám 256 × 160, đo sáng trên ảnh gốc đã căn. Độ sáng là trung bình mức xám 0–255. Delta mang dấu B trừ A. MAE là trung bình trị tuyệt đối từng hiệu pixel. Ước lượng dịch sáng bằng trung vị hiệu trên lưới cách 4 pixel, cộng vào A, chặn về 0–255 rồi đo MAE so với B. Đây là phép thử gần đúng cho thay đổi sáng toàn ảnh. Ngưỡng 10 và MAE 3 là tiêu chí mô tả.

[SỐ LIỆU THỰC NGHIỆM: summary.json] Trung vị |delta| là **17,85** mức xám. Độ dịch ước lượng tuyệt đối tối đa 38, tương thích với 15% × 255 ≈ 38,25 nhưng không chứng minh công thức Roboflow. Sau bù sáng, MAE trung vị giảm từ 17,92 xuống 0,95. Có 613/858 cặp còn MAE ≤ 3. Các biến đổi màu, nén, cắt ngưỡng sáng tối hoặc khác biệt khác có thể tạo phần dư. Có 28 cặp cùng hướng, MAE ban đầu dưới 3, NCC ≥ 0,995 và không có bên vượt ngưỡng chi tiết. Đây là nhóm ít thay đổi theo phép đo này. Mức hữu ích cho học máy cần đo qua thí nghiệm huấn luyện.

## 3. Việc chọn A có làm mất ảnh rõ hơn?

[SỐ LIỆU THỰC NGHIỆM: signs.csv, summary.json] Trong 749 cặp còn A, 392 cùng hướng và 357 lật. 61 cặp không có hộp theo nhãn cuối. **688 cặp có biển, 2.325 hộp, đo được độ chi tiết của 2.318 hộp**. Có 483 hộp nhỏ ở 640 và 167 ở 960, lần lượt thuộc 246 và 103 ảnh. Cạnh ngắn quy đổi bằng cạnh ngắn hộp nhân kích thước đích rồi chia cạnh dài ảnh, ngưỡng nhỏ dưới 16 px. 640 và 960 là hai phép quy đổi từ cùng ảnh. Trong 109 cặp loại cả hai, dùng nhãn v13_7 của A để tham khảo riêng.

[ĐÃ XÁC MINH TRONG CODE: audit.py:106–138,166–203] Cắt hai vùng trùng nhau theo hộp A sau khi căn B, giữ số pixel gốc. Bỏ phép đo chi tiết nếu một vùng có cạnh dưới 10 px, độ lệch chuẩn xám dưới 8 hoặc thiếu tín hiệu đạo hàm. Đo RMS Laplacian và RMS độ lớn gradient Sobel trên phần trong, chia từng chỉ số cho độ lệch chuẩn mức xám của vùng tương ứng. Lấy trung vị từng tỷ số B/A qua các hộp đủ điều kiện trong cặp. B vượt ngưỡng nếu hai tỷ số cùng đạt 1,20 và 1,10, A vượt nếu cả hai đạt điều kiện nghịch đảo. Đây là ngưỡng sàng lọc tương đối. Nhiễu, JPEG, vùng ít họa tiết và mờ giống nhau ở cả hai ảnh có thể làm phép đo mất tác dụng.

| Ngưỡng Laplacian / Sobel | A vượt | B vượt | Chưa phân biệt được | Không có biển |
|---|---:|---:|---:|---:|
| 1,10 / 1,05 | 0 | 1 | 687 | 61 |
| 1,20 / 1,10 | 0 | 0 | 688 | 61 |
| 1,30 / 1,15 | 0 | 0 | 688 | 61 |

[SỐ LIỆU THỰC NGHIỆM: controls.json, controls.py] Dùng chính 688 ảnh A tạo đối chứng trong RAM, không ghi ảnh. Khi giữ nguyên hoặc cộng/trừ 25 mức xám, mỗi lần đều có 0/688 cặp vượt ngưỡng chính. Khi chủ động làm mờ bản sao bằng Gaussian với σ = 0,6 và 1,2 pixel gốc, phép đo xếp A chi tiết hơn lần lượt **610/688** và **688/688**. Phép kiểm tra này không tái tạo quy trình Roboflow. Không thể kết luận chưa từng áp dụng blur, cũng không thể loại trừ mờ nhẹ.

### 46 cặp cần xem độ sáng

[SỐ LIỆU THỰC NGHIỆM: priority.csv, signs.csv] Với ít nhất một vùng biển trong mỗi cặp này, diện tích có mức xám ≤ 5 hoặc ≥ 250 của B thấp hơn A từ 15 điểm phần trăm. Có **72 vùng** thỏa điều kiện, trong đó 28 vùng nhỏ ở 640 và 11 ở 960. Chiều ngược lại có 47 cặp A ít pixel sát biên hơn B ở ít nhất một biển. Hai nhóm có thể giao nhau khi một ảnh có nhiều biển. Đây là dấu hiệu cần nhìn lại, không phải 46 nhãn sai hoặc 46 ảnh phải thay.

- Cặp 1178 / 1179, biển 5 có tỷ lệ 82,6% và 0,7%. Khi xem phóng to, mặt biển ở cả hai vẫn gần trống. Dịch màu trắng sang xám không tự phục hồi chữ.
- Cặp 1802 / 1803 là trường hợp B vượt ngưỡng nhẹ. Mức xám trung bình vùng biển tăng từ 14,44 lên 43,85. Hiệu ứng sáng tối ảnh hưởng tới hai chỉ số. Chưa có cơ sở thay ảnh.
- Để xem từng cặp, mở review.html trong thư mục dự án, chọn nhóm, dùng ← / → và danh sách biển. Bỏ chọn “Căn B theo A” để xem hướng lưu trên đĩa. Tìm ID theo manifest hoặc một phần tên ảnh. Giao diện chỉ đọc và cần thư mục v13_clean cục bộ.

## 4. Rủi ro chia tập

[SỐ LIỆU THỰC NGHIỆM: pairs.csv, ../kiem_toan_v13_7/manifest.csv] Trong 109 cặp train không còn bên nào, **105** cặp có chung source_id với tập đánh giá cuối, gồm 31 cặp liên quan valid và 74 liên quan test. Bốn cặp còn lại gồm 3 mixed_height và 1 montage. Không có liên hệ source_id như vậy trong 749 cặp còn A. Không khôi phục hàng loạt 858 ảnh.

[SỐ LIỆU THỰC NGHIỆM: ../muc_26_6_13/coverage.csv, links.csv, cross_pairs.csv] Theo nhóm nguồn mở rộng của mục 26.6.13, 83/267 ảnh valid cũ thuộc 30 nhóm liên hệ train cũ. Đối chiếu train cũ với valid cuối có 36/137 ảnh thuộc 21 nhóm, trong đó bảng đối chiếu trực tiếp ghi 6 cặp tương quan cao. Với test cuối, hồ sơ có 55/153 ảnh thuộc 38 nhóm source_id liên hệ train cũ, phạm vi truy vết bị giới hạn với 98 ảnh rời trước v13_7. Đối chiếu train cuối với valid và test cuối cho 0 liên hệ theo các cách đo tương ứng. Nhóm nguồn ước lượng có thể gộp nhầm hoặc bỏ sót. Các con số không phải số ảnh sao chép nguyên vẹn và không đủ để cam kết độc lập tuyệt đối.

[SỐ LIỆU THỰC NGHIỆM: summary.json] Kiểm tra bổ sung 110 cặp valid cũ thấy 52 cặp lật, 80 cặp lệch sáng từ 10 trở lên, 1 cặp trùng byte. Manifest cũng đánh dấu 111 thành viên twin hoặc twin_flip trong test cũ. Không suy ra Roboflow đã tăng cường trực tiếp valid/test, vì có thể đã chia lại sau khi xuất. Không mở nội dung test và không sử dụng test để lựa chọn biến thể.

## 5. Quyết định thí nghiệm

[ĐÃ XÁC MINH TRONG CODE: ../muc_26_6_15/protocol_D.yaml:48,64,132–143] D_26n khai báo imgsz 960, fliplr 0,5, hsv_v 0,4 và mosaic 1,0. Đây là cấu hình dự kiến trong lúc huấn luyện. Các phép tăng cường trực tuyến khác với việc lưu sẵn hai JPEG. Chưa kiểm tra nhật ký Colab đang chạy.

[ĐỀ XUẤT CHƯA ĐO] Giữ D làm mốc. Nếu D vẫn bỏ sót biển nhỏ hoặc thiếu sáng trên valid, thử riêng một thay đổi tăng cường cho train. Ưu tiên tăng cường trực tuyến có kiểm soát hoặc sinh từ nhãn v14_final đã duyệt. Nếu đối chiếu ảnh lưu sẵn, giữ cùng seed, khởi tạo, số bước cập nhật, tiền xử lý, valid và cấu hình suy luận. Báo cáo độ nhạy theo nhóm biển nhỏ, ánh sáng, mAP50–95, FP trên cảnh xe đã gán nhãn và chi phí huấn luyện. Dùng test cuối sau khi chốt phương án. Việc bổ sung biến thể không làm tăng số cảnh nguồn độc lập. Không suy diễn FPS Pi 4 từ lần kiểm toán này.

## Tái lập trên bản dữ liệu cục bộ

Dùng Python với NumPy, OpenCV và Pillow, chạy từ gốc dự án. Hai lệnh đầu chỉ tái tạo bảng và dữ liệu giao diện trong thư mục này. Lệnh cuối kiểm tra bảng, liên kết ảnh và SHA-256 của mốc đã lưu. Môi trường đo dùng NumPy 2.5.3, OpenCV 5.0.0 và Pillow 12.3.0. Phiên bản thư viện, cách ghi xuống dòng và giải mã JPEG có thể làm thay đổi mã băm khi tái tạo trên máy khác.

```powershell
python -B docs/reports/muc_26_6_16/audit.py
python -B docs/reports/muc_26_6_16/controls.py
python -B docs/reports/muc_26_6_16/verify.py
```

Muốn kiểm tra nhanh bản hiện có thì chỉ chạy verify.py. Để băm lại ảnh và nhãn, chạy đủ ba lệnh. Chỉ số pixel, EXIF và bảng lượng tử có trong pixels.csv. Tệp review_data.js chứa các hàng đo và tọa độ hộp. Không nhúng ảnh dữ liệu vào báo cáo.
