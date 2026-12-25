# Mục 26.4 · Notebook Colab cho bốn YOLO nano

[Notebook độc lập](DATN_26_4_YOLO_Final.ipynb) · [ZIP đầu vào](../../../data/datasets/v14_final.zip) · [Giao thức 26.3](../muc_26_3/README.md) · [Nhật ký kiểm tra CPU](verification.txt)

## Bắt đầu

1. Trong **Drive của tôi**, tạo thư mục `DATN26`, tải đúng một tệp `v14_final.zip` vào đó. Giữ nguyên tệp gốc 269.749.417 byte. Không cần tải cả repo, video, manifest hoặc mô hình đang chạy. Notebook mang sẵn cấu hình 26.3 và nhóm nguồn của ảnh valid.
2. Mở [Google Colab](https://colab.research.google.com/), chọn **Tệp → Tải sổ tay lên**, chọn `DATN_26_4_YOLO_Final.ipynb`. Chọn **Thời gian chạy → Thay đổi loại thời gian chạy → GPU**. Dùng Drive riêng, mỗi thời điểm một phiên ghi vào thư mục này.
3. Giữ `KIEM_TRA` ở ô 1 rồi chạy tất cả ô. Cho phép kết nối Drive. Chờ kiểm tra mã băm, 1.030 ảnh train, 137 ảnh valid và 8 lượt chạy thử mô hình. Cần thấy tên GPU và **KIỂM TRA ĐẠT**. Chế độ này dùng trọng số ngẫu nhiên và CPU để thử xuất, chưa kiểm tra COCO, CUDA hay khả năng ghi checkpoint lên Drive.
4. Chọn `HUAN_LUYEN` và `B_v8n`, chạy lại tất cả. Khi xong kiểm tra `complete.json` và bốn dòng đầu của `valid.csv`. Làm tiếp `B_11n`, `B_12n`, `B_26n`. Có thể chọn `ALL` khi đủ thời gian GPU. Mỗi lần chạy lại từ đầu notebook tạo thư mục tạm mới trên Colab. Có thể chỉ chạy lại ô chọn thao tác và ô 4 nếu môi trường và thư mục Drive chưa thay đổi.
5. Sau bốn mạng, dùng `TONG_HOP` để kiểm tra đủ 16 dòng. Chọn `BOOTSTRAP` để lấy khoảng 95% cho sáu cặp YOLO ở ONNX 640. Phép tính dùng CPU, lưu sau mỗi 50 lần lấy mẫu. Có thể chạy lại chế độ này để tiếp tục. Chưa bao gồm đối chứng A hoặc số đo thiết bị.

## Những gì được đo

- Khởi tạo từ trọng số COCO do Ultralytics tải trong tiến trình riêng. Mỗi lượt ghi tên, SHA-256, môi trường và bản sao mã. Mọi mạng nhóm B huấn luyện 960, tối đa 100 epoch, patience 25, AdamW, seed 42, batch và nbs 8. Phiên bản lấy từ [protocol.yaml](../muc_26_3/protocol.yaml). Nếu cài đặt thất bại hoặc thiếu CUDA, lưu lỗi và phiên bản. Không đổi gói hoặc giảm kích thước rồi gộp với các lượt cũ.
- Mã băm ZIP bao gồm cả tập test. Chỉ giải nén train và valid. Chỉ valid được suy luận để chọn checkpoint và đối chiếu. Tệp fit.yaml không có đường dẫn test.
- Chấm lại best.pt và ONNX FP32 động, batch 1 trên CPU ở 640 và 960, cùng đầu vào vuông đệm 114. YOLO26n dùng end-to-end. Ba mạng còn lại dùng NMS ngoài. COCOeval tính AP và AP50. Ghép một-một ở điểm 0,25 và IoU 0,50, đếm FP trên 9 ảnh âm, đo Recall trên đúng 89 biển nhỏ. Cột passed yêu cầu chênh AP ≤ 0,005 và chênh Recall nhỏ ≤ 0,02 ở từng cỡ. Hai mô hình cùng dự đoán kém vẫn có thể đạt kiểm tra chuyển đổi.
- BOOTSTRAP lấy mẫu ghép cặp có hoàn lại trên 73 nhóm nguồn của valid, mỗi lần sao chép toàn bộ ảnh và cấp ID mới. Seed 42, 2.000 lần. Dấu chênh lệch là trái trừ phải. Bước này chỉ phản ánh biến thiên do mẫu ảnh.

## Xử lý gián đoạn

| Tình huống | Cách làm |
|---|---|
| Có complete.json | Giữ nguyên lượt đã xong. TONG_HOP đối chiếu băm các tệp đánh giá và best.pt. |
| Có trained.json, chưa có complete.json | Dùng CHAM_LAI cho mã đó. HUAN_LUYEN cũng bỏ qua fit. |
| Mất phiên giữa lúc fit | Xem nhật ký. Dùng THU_LAI cho đúng một mã. Lưu lại thư mục dở, khởi tạo lại từ COCO. Không nối các epoch của hai lần chạy. |
| Có batch8/OOM.json | Chọn HUAN_LUYEN với ALL. Mọi mạng nhóm B phải có kết quả mới trong batch4. Không trộn hai thư mục. |
| Có batch4/OOM.json | Dừng và báo cáo. Không hạ thêm batch hoặc kích thước. |
| Kết quả chênh quá ngưỡng | Giữ cả hai tệp dự đoán, kiểm tra đầu ra và bước chuyển đổi trước khi đề xuất triển khai. |
| Colab bị ngắt cứng, không có tệp lỗi | Xem thông báo cuối của Colab. Không tự kết luận hết VRAM khi chưa có bằng chứng. |

## Đọc thư mục kết quả

Trong `MyDrive/DATN26/26_4/batch8/` hoặc `batch4/`, mỗi mã có thư mục riêng. Với B_v8n, các đường dẫn tương đối từ thư mục mã gồm

- `run.json`, `request.json`, `epochs.json`, `trained.json` lưu môi trường, cấu hình, số bước optimizer thực hiện, EMA, epoch tốt nhất, thời gian trôi qua của phiên huấn luyện và mã băm. Thời gian này gồm cả I/O và validation.
- `B_v8n/weights/best.pt`, `B_v8n/weights/last.pt`, `B_v8n/args.yaml`, `B_v8n/results.csv` và các đồ thị do trainer tạo. Điểm native chỉ chọn checkpoint.
- `complete.json` trỏ tới `eval_…/` có best.onnx, valid_gt.json, bốn tệp dự đoán và metrics.json. Ảnh không dự đoán được giữ trong danh sách images của valid_gt.json.
- `valid.csv` và `bootstrap_640_onnx.json` nằm ở cấp batch. Chưa có số đo video hay Pi 4. Chưa thể xếp hạng triển khai bằng CSV này.

## Tái tạo và kiểm tra tại máy phát triển

Python 3.11 trở lên, các phiên bản của 26.3, ONNX 1.24.0, pycocotools 2.0.11 và nbformat 5.11.1. Chạy từ thư mục gốc với môi trường đã có các gói này.

```powershell
python -B -X utf8 docs/reports/muc_26_4/build_notebook.py
python -B -X utf8 docs/reports/muc_26_4/test_colab.py -v
```

[Trình tạo](build_notebook.py) nhúng [điều phối](runner26.py) và [chấm điểm](scoring26.py) vào notebook. [Kiểm thử](test_colab.py) đối chiếu đúng nội dung nhúng. Bản tạo lại cần giữ nguyên byte của protocol.yaml và manifest.csv theo khóa 26.3. Các tệp chạy thật trên Drive có mã băm riêng, chưa có chữ ký số.

