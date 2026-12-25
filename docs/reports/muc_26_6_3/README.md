# 26.6.3 · Kiểm tra và tổng hợp sáu lượt A/B

[Notebook một ô](DATN_26_6_3.ipynb) · [Mã để sao chép](DATN_26_6_3.txt) · [Kiểm thử cục bộ](verification.txt)

## Khi còn đang train

1. Mở [Google Colab](https://colab.research.google.com/) trong **notebook riêng**, chọn File → Upload notebook và tải lên tệp `DATN_26_6_3.ipynb`. Dùng CPU. Giữ nguyên phiên GPU đang huấn luyện.
2. Giữ `MODE = "KIEM_TRA"` và `DRIVE_FOLDER = "DATN26"`. Nhấn Shift+Enter, cấp quyền cho đúng Drive. Chạy lại ô để cập nhật. Mỗi lần chạy chỉ đọc một Drive.
3. Kiểm tra dòng mã đang chạy. Ví dụ nếu epoch ghi nhận là 12 và slot ghi nhận là 11, nhật ký đã đến 12 và thông tin về bản dự phòng đọc được mới đến 11. Chưa có cơ sở để kết luận epoch 12 khôi phục được. Chờ đồng bộ. Cột trống có thể do dùng ô cũ hoặc chưa lưu xong.
4. Tiến độ lấy từ `epochs.json`, dự phòng bằng các dòng đầy đủ của `results.csv` khi chưa có lịch sử. Slot là epoch cao nhất trong hai tệp mô tả bản lưu. Chỉ ô train mới xác minh khả năng nạp optimizer và tiếp tục. Ảnh chụp tiến độ trên Drive không xác định được phiên GPU đang chạy hay đã ngắt.

| Trạng thái | Diễn giải và việc cần làm |
|---|---|
| MISSING | Chưa thấy mã ở Drive và batch đang đọc. Nếu chia kết quả trên hai Drive, kiểm tra cả hai. |
| PARTIAL | Chưa có dấu hoàn thành train. Xem phiên gốc và nhật ký trước khi quyết định resume. |
| WAIT_EVAL | Đã có trained.json. Đợi bước đánh giá hoặc dùng lại ô huấn luyện tương ứng sau khi phiên cũ dừng. |
| READY | Đã có complete.json. Cần TONG_HOP để xác minh. |
| OOM_STOP | Nhóm có dấu hết VRAM ở batch 4. Dừng và xem báo cáo lỗi. |
| ERROR | Xem mã lượt và thông báo. Kiểm tra đã sao chép đầy đủ, đúng thư mục và đúng phiên bản. |
| VERIFIED | Đối chiếu được số liệu valid và đạt giới hạn chuyển đổi. |
| ONNX_WARNING | Số liệu khớp nhưng chênh lệch PT và ONNX vượt giới hạn. Giữ dòng cảnh báo trong báo cáo. |

## Sau khi cả sáu lượt đã kết thúc

Chọn một Drive chính. **Sao chép nguyên các thư mục mã còn thiếu** vào đó, chờ đồng bộ. Giữ các bản gốc. Tránh tạo thêm một lớp thư mục khi giải nén bản tải về. Đừng ghi đè mã đã tồn tại. Cấu trúc mặc định như sau.

```text
MyDrive/DATN26/
  26_5/batch8/
    A_ssdlite/
    A_26n/
  26_4/batch8/
    B_v8n/
    B_11n/
    B_12n/
    B_26n/
```

Trong mỗi mã cần có run.json, request.json, epochs.json, trained.json, complete.json, bản sao mã và cấu hình, thư mục con cùng mã chứa results.csv, weights/best.pt và weights/last.pt, cùng thư mục eval được chỉ ra bởi complete.json. Giữ luôn nhật ký phục hồi. Không cần ZIP dữ liệu khi dùng notebook tổng hợp.

Mỗi nhóm tự chọn batch 8 hoặc 4 theo [giao thức 26.3](../muc_26_3/README.md). Nếu có `batch8/OOM.json`, giữ cả tệp này trên Drive chính và gom **toàn bộ nhóm đó** vào `batch4` từ các lượt đã chạy lại ở batch 4. Không đổi tên thư mục batch. Hai nhóm có thể dùng batch khác nhau.

Đặt `MODE = "TONG_HOP"` và chạy lại ô. Chế độ này dùng pycocotools 2.0.11 và cài gói nếu thiếu. Chỉ xuất khi đã kiểm tra đủ sáu lượt. Lỗi hoặc thiếu dữ liệu sẽ chặn xuất. Sai lệch chuyển đổi đã xác minh được vẫn xuất kèm cảnh báo. Mỗi lần thành công tạo một thư mục mới ở `MyDrive/DATN26/26_6_3/<thời điểm UTC>/`. Kiểm tra có manifest.json trước khi dùng kết quả.

| Tệp | Nội dung |
|---|---|
| runs.csv | 6 dòng, batch, GPU khai báo, epoch, bước tối ưu, số bản ghi resume, cảnh báo, mã băm |
| valid_A.csv | 4 dòng gồm SSDLite và YOLO26n ở 320, mỗi mô hình có PT và ONNX |
| valid_B.csv | 16 dòng gồm bốn YOLO ở 640 và 960, mỗi cỡ có PT và ONNX |
| manifest.json | Mã băm dữ liệu, cấu hình, dự đoán, trọng số, các CSV và đường dẫn nguồn tương đối |

## Ý nghĩa và giới hạn

- Chỉ đọc kết quả gốc. Không chạy lại train, không nạp trọng số bằng PyTorch, không sửa các bảng cũ. Các tệp dự đoán được chấm lại bằng hàm của 26.4 và 26.5, đối chiếu với metrics.json. Các CSV có sẵn trên Drive không quyết định số liệu. Mã băm phát hiện thay đổi so với mốc đối chiếu, không chứng minh nguồn gốc dự đoán hay phiên GPU.
- Ground truth phải khớp 137 ảnh valid, 395 khung, 89 khung nhỏ và 9 ảnh âm của v14_final. AP50–95 và AP50 dùng COCOeval. Precision, Recall, F1 và Recall biển nhỏ dùng ngưỡng điểm 0,25 và IoU 0,5. Precision có thể để trống khi không có dự đoán dương. negative_fp_images đếm số ảnh âm có báo nhầm.
- Cột passed so chênh lệch tuyệt đối AP50–95 và Recall biển nhỏ giữa PT và ONNX với 0,005 và 0,02. Cột này chỉ phản ánh kiểm tra chuyển đổi. Không dùng để kết luận mô hình thắng hoặc đạt yêu cầu Pi 4. Các bước bootstrap, đo độ trễ, đánh giá video và mở test nằm ngoài phạm vi.
- Dùng lại [bốn ô nhóm B](../muc_26_4/cells/README.md) và [hai ô nhóm A](../muc_26_6_2/README.md) để xử lý lượt chưa hoàn thành. Hai lượt YOLO26n khác công thức huấn luyện.

## Dùng cục bộ

Từ thư mục này với Python 3.11 trở lên. Thêm pycocotools 2.0.11 khi dùng --full. Thay đường dẫn minh họa bằng thư mục thực tế.

```text
python review.py "D:/DATN26"
python review.py "D:/DATN26" --full
```

Để dựng lại notebook từ hai bản nguồn đã khóa, chạy `python -B build.py`, sau đó `python -B test_review.py`. Cần PyYAML, nbformat, pycocotools và ZIP v14_final gốc. Trình dựng đối chiếu SHA-256 của ZIP và chỉ mở các nhãn valid để lập mã băm tham chiếu. Bộ kiểm thử tạo tệp mô phỏng trong thư mục tạm, không cung cấp số liệu huấn luyện.
