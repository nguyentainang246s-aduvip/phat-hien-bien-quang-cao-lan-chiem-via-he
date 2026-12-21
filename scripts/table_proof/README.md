# Kiểm chứng 14 bảng · Mục 22.6.2

Nhấp đúp **KIEM_CHUNG_SO_LIEU.cmd** ở thư mục gốc. Dùng môi trường Python của đồ án có Shapely để tính diện tích ở bảng 8. Không cần bật Dashboard, đăng nhập, chạy YOLO hoặc kết nối Internet. Trình duyệt đọc tệp cục bộ.

## Thao tác khi bảo vệ

1. Mở bảng 4. Đọc công thức và mở **Đối chiếu từng biển**. Chọn TP để xem 40 báo đúng, FN để xem 3 biển bỏ sót và FP để xem T11. Có 45 nhãn và một cảnh báo ngoài nhãn. Hai TN có bao gồm một biển không ghép được vết.
2. Chọn bảng 9 để kiểm tra từng video. Gõ `video test3.mp4` và chọn FN. Hai dòng còn lại là V3_OBJ_16 và V3_OBJ_17.
3. Chọn bảng 14 và bấm mã biển để xem toàn cảnh, vùng phóng to và 80 lượt quan sát. Hộp màu cam của T11 là dự đoán. Chân đế còn khó xác định.
4. Chọn bảng 13 và mở **Tệp nguồn và SHA-256**. Trong mỗi round, chọn default, sau đó xem clips. Cộng wall_sec của sáu clip trong mỗi lượt rồi lấy trung vị hai lượt. Máy tính có thể cho thời gian khác khi đo lại.
5. Dùng **In bảng này** để in hoặc lưu PDF phần đang xem. Đóng các mục chi tiết nếu chỉ muốn in bảng chính.

## Phạm vi kiểm chứng

- [Mã kiểm chứng](audit.py) đọc tệp thí nghiệm và tính lại số đếm, tỷ lệ, khoảng Wilson 95%, thời điểm báo và chi phí từ các kết quả đã lưu. Việc ghép vết với nhãn dùng kết quả ghép đã lưu. Bảng 8 tính lại giao hình học từ hộp nhãn và các ROI. Bảng 14 chỉ dùng dấu vết của bốn trường hợp còn lại từ bộ cũ.
- Với bảng 1 và 12, mAP và các phép đo đã tổng hợp được lấy từ JSON gốc. Bảng 2 dùng nhóm bề ngang đã lưu và đối chiếu tổng với small.csv. Bảng 3 dùng thời lượng theo thiết kế kịch bản. Bảy cảnh hồi quy và ảnh tĩnh tách riêng khỏi sáu clip GT v1.1.
- Công cụ so sánh số liệu với [tables.json](../../docs/reports/muc_22_6_1/tables.json) và 14 bảng Word, gồm 621 ô tính cả tiêu đề cột và 14 chú thích nguồn. PDF chỉ để đọc. Công cụ không xác minh toàn bộ lời văn, tính đúng đắn của từng nhãn ngoài thực địa hay nguồn gốc độc lập của phép đo. GT v1.1 đã được sửa sau khi xem v1.0.
- [Danh sách SHA-256](inputs.json) giữ mốc 29 tệp cục bộ đã chốt. Mốc này phát hiện thay đổi tệp so với lần chốt. Nếu có người thay cả mốc lẫn dữ liệu thì kiểm tra nội bộ không chứng minh được tính xác thực. Giữ bản sao đã chốt ở nơi độc lập nếu cần đối chứng.
- Khi tệp Word hoặc tables.json thay đổi, toàn trang cảnh báo tệp chung. Xem bảng có lỗi ô cụ thể. Hàng 1 tính từ dòng dữ liệu đầu tiên, cột 1 tính từ bên trái. Nếu chỉ đổi định dạng hoặc xuống dòng, SHA-256 có thể khác dù số vẫn khớp. Đừng sửa mốc để bỏ cảnh báo. Kiểm tra phiên bản, phục hồi đúng tệp từ bản lưu hoặc thực hiện một lần đánh giá mới có ghi nhận thay đổi.

## Chạy lại

Mỗi lần chạy thay hai tệp kết quả `artifacts/runs/kiem_chung_22_6_2/index.html` và `index.json`. Trang này là ảnh chụp dữ liệu tại thời điểm ghi. Sau khi sửa tệp, chạy lại lệnh để kiểm tra. Với bản ZIP, giải nén cả cây thư mục rồi mở **MO_KET_QUA.html** để xem lần kiểm tra đã lưu. Muốn chạy lại trên máy khác cần Python 3.10 trở lên có Shapely.

```powershell
.\KIEM_CHUNG_SO_LIEU.cmd --no-open
.venv-demo/Scripts/python.exe -B -X utf8 -m scripts.table_proof --table 13 --open
.venv-demo/Scripts/python.exe -B -X utf8 -m pytest -q tests/test_table_proof.py
```

Mã thoát 0 khi khớp. Mã 1 khi có sai lệch hoặc lỗi xử lý. Mã 2 khi không mở được trình duyệt hoặc tham số sai. Nếu muốn **chạy lại suy luận**, dùng lệnh dưới đây tại dự án đầy đủ có model và sáu video. Lệnh ghi một lượt đánh giá mới, không ghi đè bộ bằng chứng đã chốt.

```powershell
.venv-demo/Scripts/python.exe -B -X utf8 src/evaluation/evaluate_videos.py
```

