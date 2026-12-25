# 26.6.22.1 · Nghiệm thu dữ liệu trước huấn luyện

**Tạm dừng huấn luyện final trên v15_grouped.** Cấu trúc tệp đạt. Một số cảnh trong các tập khác nhau có cùng cụm biển, mặt tiền và các vật thể lân cận. Điều này có thể làm kết quả trên valid và test lạc quan hơn khi áp dụng cho tuyến phố mới. Chưa đo mức ảnh hưởng lên mAP. Chưa thay đổi ảnh, nhãn, mã phân tập hoặc trọng số.

[Mở đối chiếu ngoại tuyến](review.html) · [Tổng hợp](summary.json) · [Các nhóm cần xem](clusters.csv) · [Rà từng nhãn](label_review.csv) · [So sánh cách lấy mẫu](sampling.csv)

## 1. Kiểm tra cảnh chung giữa các tập

[SỐ LIỆU THỰC NGHIỆM: verification.json, geometry.json, inner.csv, decisions.csv, clusters.csv] Đối chiếu lại 2.069 ảnh trong ba ZIP. Không có SHA-256 ảnh lặp, không có mã nhóm cũ dùng chung giữa các tập. Điều này chỉ xác nhận khóa kỹ thuật. Mã nhóm nguồn được ước tính từ dấu hiệu có sẵn, không tương đương mã camera hoặc địa điểm đã xác minh.

[ĐÃ XÁC MINH TRONG CODE: scenes.py, inner.py] Dùng SIFT trên 1.320 ảnh A, thử cả hai hướng, kết hợp điểm tương quan toàn ảnh và láng giềng cục bộ. Từ 17.454 tổ hợp ứng viên ảnh và hướng, kiểm tra hình học bằng RANSAC. Ở vòng hai, bỏ dải cao 12,5% trên và dưới, 4% bên trái và phải, loại các cặp khác hướng có ít điểm tương ứng hai chiều hoặc điểm dồn vào vùng nhỏ. Điều kiện gồm ít nhất 9 điểm khớp hình học, chiếm tối thiểu 3 ô lưới và diện tích bao lồi ít nhất 1,2% trên cả hai phía. Việc này hạn chế các trường hợp khớp chữ camera nhưng bỏ sót được cả ảnh đúng. Đây là tìm kiếm ứng viên, không phải phép duyệt mọi cặp bằng mắt.

[SỐ LIỆU THỰC NGHIỆM: decisions.csv] Đã đối chiếu trực quan 34 cặp khác tập qua vòng hai và 3 cặp bổ sung từ kiểm tra mở rộng. Trong 37 cặp có 32 đề xuất ghép nhóm, 2 cần truy nguồn và 3 chưa đủ dấu hiệu ghép. Có 20 cặp train–test, 10 cặp train–valid và 2 cặp valid–test trong 32 đề xuất. Tiêu chí ghép là nhiều chi tiết nền và đối tượng trùng bố cục dù khác góc, lật, thời tiết hoặc biển thay đổi. Không xác định địa điểm thật từ biển chữ hay dấu thời gian tổng hợp.

| Cặp | Dấu hiệu |
|---|---|
| A00324 train và A00407 test | Cùng biển Cơm cháo, Phở lươn, Hoa tươi và nền đường. Xe đi qua thay đổi. |
| A00981 valid và A01076 train | Cụm biển Quang Nhung, Đá sạch, Chuyên ẩm thực cạnh gốc cây. |
| A00528 train, A00529 valid, A00533 test | Mặt tiền Hồng Lam lặp cả ba tập, có ảnh âm và ảnh có biển đứng. |

Có 47 ảnh A trực tiếp trong 32 cặp. Nếu giữ liên kết nguồn cũ và ghép bắc cầu theo các đề xuất này, 39 nhóm cũ tạo thành 16 cụm, bao gồm 71 ảnh A (35 train, 12 valid, 24 test). Đây là phạm vi cần rà, **không phải 71 ảnh trùng hay 71 ảnh phải xóa**. Một số nhóm cũ gom cả cảnh khác, ví dụ nhóm 170. Cần kiểm tra trước khi ghép chính thức. Chỉ xem test cho kiểm toán dữ liệu và đối chiếu cảnh, không chạy mô hình hoặc dùng điểm test để chọn.

## 2. Nhãn và ảnh âm

[SỐ LIỆU THỰC NGHIỆM: inspection.csv, screen_top.csv, label_review.csv, direction.csv] Mẫu dương ban đầu có 16 cặp A/B train, 9 A train không có B và 9 A valid. Xem bổ sung 27 ảnh train/valid có hộp rộng trên 6% ảnh và đáy ở 32% trên cùng. Hai mẫu có giao nhau. Quy tắc này chỉ ưu tiên xem, vì biển xa vẫn có thể ở cao trên ảnh. Cả 749 biến thể có tương quan theo hướng đã ghi cao hơn hướng ngược, nhỏ nhất 0,963712 ở 160 × 100. Phép đối chiếu này không khẳng định nhãn A đúng nghiệp vụ.

- 14 ảnh A có 19 khung cần kiểm tra phạm vi. Ví dụ A01076 dòng 4 và A01073 dòng 5 là biển phía trên cụm biển đứng. So với A00981. Chỉ giữ biển đặt trên hè theo phạm vi đồ án. Rà bằng điểm tựa thực tế, không tự động xóa hộp theo độ cao.
- 3 ảnh valid A01569, A01573 và A01574 có biển vàng Hớt tóc nam cần so với dòng 2 của A01571. Kiểm tra mức khuất, mép ảnh và chân đế trước khi quyết định. Nếu sửa A, tạo lại nhãn của B tương ứng. 10 trong 17 ảnh có B kể cả dự phòng.
- [Ảnh âm](negative_review.csv) gồm 81 A train và 17 A valid đã xem dạng tổng quan, phóng lớn một số ca. Chưa rà bằng mắt 17 A test âm. Ảnh A02047 chứa xe tải và tủ điện, A02101 có tủ bánh mì, A02526 có poster gắn tường. Giữ các vật thể dễ nhầm này làm âm khi đã xác nhận không có biển rời. A00502 và A00523 có dòng chữ chỉ rõ mẫu âm, cần đánh giá nguy cơ mô hình học dấu hiệu phụ. A01131 và A01133 cần xem lại bảng đỏ gắn cột. Không tự sửa các trường hợp còn mơ hồ.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] 17 ảnh âm valid thuộc nhiều bối cảnh, không thể quy thành xác suất nhận nhầm ô tô hoặc báo giả mỗi ngày. Cần thử lại video xe che khuất sau khi khóa mô hình. Chưa duyệt từng khung nhãn của toàn bộ tập, không có kết luận về độ chính xác ngoài thực địa.

## 3. Cách lấy mẫu đề xuất

[SỐ LIỆU THỰC NGHIỆM: sampling.csv] Mô phỏng danh sách đầu vào trước tăng cường trực tuyến, batch 8, giữ batch cuối. Số batch không phải số lần cập nhật trọng số.

| Cách lấy mẫu | Ảnh mỗi epoch | Batch | Ảnh âm | Ảnh tối | Hộp | Nhỏ 640 / 960 |
|---|---:|---:|---:|---:|---:|---:|
| Chỉ A | 924 | 116 | 81 | 101 | 2.807 | 591 / 204 |
| Thêm trực tiếp | 1.448 | 181 | 124 | 151 | 4.435 | 928 / 312 |
| Luân phiên, pha 1 | 924 | 116 | 81 | 99 | 2.807 | 591 / 204 |
| Luân phiên, pha 2 | 924 | 116 | 81 | 106 | 2.807 | 591 / 204 |

Đề xuất **luân phiên A/B** để mỗi đại diện có một lượt chính mỗi epoch. Chia ngẫu nhiên 524 cặp thành hai nửa bằng seed 42, đảo lựa chọn sau mỗi epoch. Mỗi pha gồm 400 ảnh đơn, 262 A có cặp và 262 B. Tỷ trọng của các đại diện có cặp giữ ở 56,71% thay vì 72,38% khi cộng trực tiếp. Mỗi nhóm cũ có tối đa 8 lượt chính so với 15 lượt khi cộng trực tiếp. Không cân bằng tuyệt đối theo địa điểm. Chưa đo mAP hoặc thời gian GPU. Nếu triển khai, đồng nhất lịch giữa các mô hình, lưu pha theo epoch khi resume và kiểm tra cả đầu vào phụ như Mosaic. Sau khi ghép cảnh phải tính lại các số trên.

## 4. Điều kiện nghiệm thu lại

1. Duyệt 32 đề xuất liên kết, 2 trường hợp chưa chắc và các nhãn được đánh dấu. Giữ bản cũ để truy vết.
2. Tạo phiên bản mới với các nhóm đã duyệt. Duy trì mục tiêu 70/15/15 trên A, ưu tiên không cắt nhóm. B chỉ vào train khi A ở train. Kiểm tra lại cả các liên kết cảnh mới và mẫu âm. Chưa dùng ZIP hiện tại để huấn luyện final.
3. Sau khi khóa danh sách, kiểm thử một lượt ngắn qua bộ huấn luyện thực tế, bao gồm resume. Lần này chỉ thử đọc dữ liệu qua hai chế độ SquareData 320, không huấn luyện hoặc suy luận trên test.

## 5. Tái lập

Chạy từ gốc dự án trong PowerShell. Các biểu đồ xem nhãn nằm tại `artifacts/runs/accept_26_6_22_1`. Trang HTML chỉ dùng ảnh nội bộ trong dự án. Việc đối chiếu bằng mắt được ghi lại trong review.py. Nếu thay nguồn hoặc cấu hình cần đánh giá lại, không áp kết luận cũ cho ảnh mới.

```powershell
$py = ".venv-demo/Scripts/python.exe"
$folder = "docs/reports/muc_26_6_22_1"
foreach ($file in "scenes","inner","plots","detail","checks","review","page","validate") {
    & $py -B "$folder/$file.py"
    if ($LASTEXITCODE -ne 0) { throw $file }
}
node "$folder/test_page.cjs"
```

checks.py dùng thư viện pycocotools từ artifacts/runs/verify_26_4_local khi có sẵn. Máy khác cần cài thư viện tương thích. validate.py kiểm tra lại các bảng và SHA-256, test_page.cjs thử logic trang với DOM mô phỏng.
