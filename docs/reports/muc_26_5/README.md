# Mục 26.5 · Đối chứng SSDLite và YOLO26n ở 320 × 320

[Notebook độc lập](DATN_26_5_Doi_chung_320.ipynb) · [Giao thức](../muc_26_3/README.md) · [Nhật ký kiểm tra CPU](verification.txt)

## Cách chạy

1. Dùng lại [v14_final.zip](../../../data/datasets/v14_final.zip) trong `MyDrive/DATN26/`. Không giải nén. Notebook tự kiểm tra SHA-256, chỉ giải nén train và valid. Nếu đã chuẩn bị cho mục 26.4, giữ nguyên tệp đó.
2. Trong [Google Colab](https://colab.research.google.com/), tải lên tệp ipynb ở trên và chọn GPU. Chạy tất cả ô với `KIEM_TRA`. Cho phép gắn Drive. Chờ tên GPU và dòng **KIỂM TRA ĐẠT**. Nếu phiên bản gói CUDA không có, lưu lỗi và lập phụ lục trước khi thay đổi phiên bản.
3. Chọn `HUAN_LUYEN` và `A_ssdlite`, chạy lại tất cả ô. Khi hoàn tất, làm tương tự với `A_26n`. Chọn `ALL` để chạy tuần tự cả hai khi đủ thời gian GPU. Mỗi lần chỉ chạy một phiên. Không đưa best.pt cũ vào notebook.
4. Chạy `TONG_HOP` để kiểm tra đủ bốn dòng, sau đó `DO_TRE` và `BOOTSTRAP`. Hai chế độ cuối dùng cả hai mạng trong cùng thư mục batch. Có thể chạy lại ô 1 và ô 4 nếu môi trường, thư mục Drive và dữ liệu tạm vẫn giữ nguyên.
5. Giữ cả thư mục `MyDrive/DATN26/26_5/` để đối chiếu về sau. Mục 26.4 lưu riêng trong `26_4/`.

### Nếu bị ngắt

| Dấu hiệu | Thao tác |
|---|---|
| Đã có complete.json | Giữ nguyên. Chọn TONG_HOP để kiểm tra mã băm. |
| Có trained.json, chưa có complete.json | CHAM_LAI với đúng mã mô hình. HUAN_LUYEN cũng nhận biết và bỏ qua bước fit. |
| Fit dở, chưa có trained.json | Đọc tệp failure nếu có. THU_LAI cho một mã để lưu riêng thư mục dở rồi chạy từ COCO. Không nối optimizer của hai lượt. |
| Có batch8/OOM.json | Chạy HUAN_LUYEN với ALL. Cả hai mô hình chuyển sang batch 4. Không ghép kết quả giữa hai batch. |
| Có batch4/OOM.json | Dừng thử nghiệm và ghi lý do. |
| Mất phiên đột ngột, thiếu nhật ký | Kiểm tra thông báo Colab. Chưa đủ bằng chứng để kết luận lỗi bộ nhớ. |

## Phương pháp đối chứng

Câu hỏi của nhóm A là khả năng phát hiện biển trong cùng ngân sách ảnh 320 × 320. Nhóm B ở mục 26.4 dùng ảnh huấn luyện 960 và phép tăng cường khác. Không gộp hai lượt YOLO26n thành một. Chưa dùng tập test, video hoặc kết quả Pi để chấm bảng này.

| Nội dung | A_ssdlite | A_26n |
|---|---|---|
| Khởi tạo | SSDLite320 MobileNetV3-Large COCO_V1, thay đầu phân loại | YOLO26n COCO, tinh chỉnh một lớp |
| Lớp khi huấn luyện | Nền 0, biển 1 | Biển 0 |
| Dữ liệu | 1.030 train, 137 valid | Cùng danh sách |
| Tiền xử lý | RGB, giữ tỷ lệ, đệm 114, chỉ lật ngang xác suất 0,5 khi train | Cùng bộ đọc, không dùng tăng cường mặc định |
| Tối ưu | AdamW, lr0 0,002, warmup 3 epoch, seed 42, AMP, tối đa 100 epoch | Cùng ngân sách và tham số chính |
| Checkpoint | AP50–95 valid theo COCOeval, không EMA | Fitness AP50–95 native, có EMA |
| ONNX FP32 | Đầu vào cố định 1×3×320×320, NMS nội bộ 0,50 | Đầu vào động chạy tại 320, end-to-end |
| Chấm chung | Hộp xyxy về ảnh gốc, lớp 0, không NMS lần hai | Cùng phép đổi và bộ chấm |

Đây là phép so sánh hai quy trình huấn luyện. Hàm mất mát, EMA, cách học nền và cách chọn checkpoint còn khác nhau. Cùng xác suất lật không đảm bảo mọi ảnh được lật ở cùng epoch. Giữ cả ảnh âm trong loader. Trong phép thử nhãn rỗng ở mục 26.3, SSD cho loss phân loại bằng 0. Do đó cần xem báo nhầm trên 9 ảnh âm cùng với AP và Recall. Một seed chỉ cho biết kết quả của lượt chạy đã đăng ký.

## Đọc kết quả

Trong thư mục batch, mỗi mã có run.json, request.json, epochs.json, trained.json, complete.json, cấu hình và mã nguồn đã băm. Trong thư mục con cùng tên mã có results.csv, results.png và weights. Checkpoint SSDLite chứa state_dict Torchvision, chỉ nạp bằng kiến trúc tương ứng. Không thay thế model demo bằng checkpoint này. Cần bộ chuyển đổi riêng trước khi đo SSDLite trong pipeline theo dõi.

- **valid.csv** có hai dòng mỗi mạng, pt và onnx. AP50–95, AP50 dùng COCOeval. Precision, Recall và F1 ghép một-một ở score ≥ 0,25 và IoU ≥ 0,50. small_recall dùng 89 biển có cạnh ngắn dưới 16 px khi quy ảnh về cạnh dài 640. negative_fp_images đếm ảnh âm có dự đoán vượt ngưỡng. Ô trống biểu thị mẫu số 0.
- **passed** chỉ kiểm tra |ΔAP| ≤ 0,005 và |ΔRecall nhỏ| ≤ 0,02 khi xuất ONNX. Không suy ra mạng phát hiện tốt từ cột này. Nếu vượt ngưỡng cần điều tra trước khi xét triển khai.
- **complete.json** trỏ tới thư mục eval chứa best.onnx, nhãn valid, dự đoán từng backend, metrics.json và các mã băm.
- **timing_320_*.json** đo xen kẽ trên cùng CPU, ONNX Runtime 2 luồng nội bộ, 10 lượt làm nóng mỗi mạng rồi 137 lượt mỗi mạng. Thống kê trung vị và P95 của lệnh chạy ONNX gồm phép toán trong đồ thị. Không tính đọc ảnh, letterbox, tracking hoặc lưu hồ sơ. Chưa dùng làm số liệu Pi 4.
- **bootstrap_320_onnx.json** báo chênh lệch SSDLite trừ YOLO26n trên ONNX 320. Lấy mẫu ghép cặp 2.000 lần theo 73 nhóm nguồn, seed 42, lưu sau mỗi 50 lần. Khoảng 95% chứa 0 thì chưa có bằng chứng rõ ràng về chiều chênh lệch trên bộ mẫu này.

## Tái kiểm tra ngoài Colab

[Trình tạo](build_notebook.py) nhúng [điều phối](control.py), [bộ dữ liệu và SSDLite](pairdata.py) và [bộ chấm 26.4](../muc_26_4/scoring26.py) vào ipynb. Chỉ tên tệp Bootstrap của bộ chấm được đổi cho cỡ 320. Không cần tải các tệp Python lên Drive. Khi tạo lại tại máy phát triển cần giữ nguyên byte của giao thức và manifest nguồn theo khóa 26.3.

Dùng Python 3.11 trở lên, các gói đã ghim ở 26.3, onnx 1.24.0, pycocotools 2.0.11 và nbformat 5.11.1. Từ thư mục gốc chạy

```powershell
python -B -X utf8 docs/reports/muc_26_5/build_notebook.py
python -B -X utf8 docs/reports/muc_26_5/test_control.py
```

[Kiểm thử](test_control.py) dùng ảnh valid để kiểm tra hình học và kiểm tra công thức bằng dự đoán giả. Mỗi mạng chỉ fit thử một epoch trên bốn hình tự tạo, CPU, batch 2, không AMP, trọng số ngẫu nhiên. Các giá trị trong lần thử không được đưa vào bảng thực nghiệm. Chế độ KIEM_TRA riêng đã kiểm tra COCO chính thức và thử xuất với đầu phân loại chưa huấn luyện. Torchvision phát cảnh báo tạo bản sao tensor và cảnh báo TorchScript khi xuất, do đó vẫn phải kiểm tra sai lệch trên best.pt sau huấn luyện thật.

