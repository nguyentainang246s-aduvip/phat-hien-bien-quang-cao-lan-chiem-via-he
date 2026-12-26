# 26.6.49 · Duyệt trước suy luận đợt B

[Mở trang duyệt H07–H11](DUYET_5_VIDEO_B.html) · [Danh mục và SHA-256](inventory.json) · [Nhãn nháp](draft.json) · [Đối chiếu với ROI](geometry_gt.csv)

**Chờ người dùng xác nhận nội dung.** Chưa chạy bộ phát hiện trên đợt B. Ảnh và video gốc, nhãn đã duyệt H01–H06 và cấu hình mục 43 được giữ nguyên. Không dùng lại lệnh tạo danh mục đợt A trên thư mục hiện có cả hai đợt.

## Duyệt một lần cho 5 video

Mở trang bằng Chrome hoặc Edge ngay trong thư mục dự án. Xem hết từng clip, kiểm tra vị trí chân so với bậc cửa, đặc biệt các dấu ★. Kéo bên trong để di chuyển, kéo góc dưới phải để thay đổi kích thước. Có thể thêm, xóa, đổi loại và ghi chú cho từng video. Chỉ xác nhận cảnh trống khi không có bất kỳ biển đặt đất nào. Cảnh chỉ có biển hợp lệ vẫn phải giữ nhãn NORMAL.

Nếu thấy ROI sai, ghi rõ vị trí trong ô ghi chú. Không thay nhãn để khớp điểm phần mềm. Với biển đứng yên bị che tạm thời, giữ hộp ở vị trí thật và ghi chú lúc bị che. Trang dùng một hộp tĩnh suốt clip. Nếu có biển được di chuyển hoặc chỉ xuất hiện một phần clip, ghi riêng để xử lý trước khi chấm. Nhập tên người duyệt, duyệt 5 cảnh và xuất **GT_V15_B_5_reviewed.json**. Tệp xuất chứa thông tin người duyệt, giữ cục bộ.

[SỐ LIỆU THỰC NGHIỆM: inventory.json, draft.json, geometry_gt.csv] 5 video mô phỏng 1280×720, 24 fps, mỗi clip 240 khung, tổng thời lượng 50 giây. Tạm gán 8 VIOLATION và 4 NORMAL. Đây là quy ước vị trí trong vùng giám sát, chưa phải kết luận pháp lý.

| Mã | Đuôi tệp | Trong vùng | Ngoài vùng | Điểm cần xác nhận |
|---|---|---:|---:|---|
| H07 | 206c219f | 6 | 0 | Bảng xanh cà phê có chân ở hai phía ranh giới. Bảng đỏ xa sát tủ kính. |
| H08 | 6c5481c8 | 0 | 3 | Kiểm tra chân trên nền riêng của quán, nhất là bảng sửa xe sát dốc. |
| H09 | 803102db | 2 | 0 | Xe tải che một phần hai biển rồi đi qua. |
| H10 | 87618e00 | 0 | 1 | Bảng trắng cạnh cửa nhà thuốc trên thềm cao, có thể là vật cố định. Nếu không phải biển đặt đất, xóa và xác nhận cảnh trống khi phù hợp. |
| H11 | b824a28e | 0 | 0 | Dự kiến cảnh trống có tủ điện, ô tô trên vỉa hè, đèn xe. |

[ĐÃ XÁC MINH TRONG CODE: prepare49.py, src/violation/checker.py:67–84] H07_03 là trường hợp duy nhất nhãn dự kiến khác kết quả hình học. Có 2 trong 3 điểm đáy trong dung sai, nhưng chỉ 14,5% diện tích hộp giao ROI. Tạm giữ theo chân quan sát được, chờ xác nhận độc lập. Không nới đa giác hoặc ngưỡng 30%.

## Kiểm tra trùng nguồn

[ĐÃ XÁC MINH TRONG CODE: batch49.py, screen49.py] Giữ mã đợt A bằng mã băm. Đọc hết 1.200 khung, so cả ảnh gốc và ảnh lật ngang với 2.069 ảnh v15 gồm tập dự phòng, 3.072 khung từ 13 clip cũ, 1.440 khung đợt A và các cảnh còn lại trong B. So mã băm điểm ảnh, dHash và pHash. Chọn ứng viên gần nhất, thêm ứng viên theo SIFT. Đối chiếu hình học tại khung 1, 120 và 240. Nhãn dự kiến được rà bằng hình tại khung 1, 60, 120, 180, 240 và phóng to khu vực khó phân biệt. Chưa có người duyệt trọn đoạn.

[SỐ LIỆU THỰC NGHIỆM: inventory.json, neighbors.csv, geometry49.csv, review_pairs.csv] Không thấy khung trùng toàn bộ điểm ảnh. Bảng hình học gồm 392 ứng viên ảnh và 345 đối chiếu với khung video. Đối chiếu bổ sung 4 cặp ở độ phân giải gốc với tối đa 1.900 đặc trưng SIFT mỗi ảnh. H07 và H05 có nhiều kiểu biển giống nhau, H11 và H04 có bố cục đêm giống nhau. Cặp H07 và H08 có 13 điểm khớp trên vùng nhỏ. Sau rà trực quan chưa thấy đủ bằng chứng loại cảnh nào. [Ảnh so sánh cục bộ](../../../artifacts/runs/holdout_26_6_49/pairs.jpg) lần lượt là clip mới có lớp phủ, hai ứng viên đầu từ ảnh và clip cũ, cảnh đợt A và cảnh khác trong B.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Không có lịch sử ảnh đầu vào nên chưa xác nhận được các cảnh độc lập hoàn toàn. Không dùng 50 giây mô phỏng để ngoại suy số báo giả mỗi camera một ngày.

## Sau khi duyệt

Tại gốc dự án, kiểm tra tệp nhận được bằng lệnh dưới đây. Lệnh chỉ xác thực nguồn, trạng thái duyệt, nhãn, tính toàn vẹn và các cảnh trống.

```bash
python -B docs/reports/muc_26_6_49/batch49.py "GT_V15_B_5_reviewed.json"
```

Kiểm tra ghi chú và khóa bản đã duyệt trước khi chạy. Giữ mô hình, cấu hình và hai quy tắc ghép của đợt A. Báo riêng đợt B, ghi số thông báo trên cảnh trống, không tính TN theo khung. Tổng hợp 11 clip bằng cách cộng số đếm rồi tính tỷ lệ và ghi rõ khác biệt về thời điểm duyệt giữa hai đợt.
