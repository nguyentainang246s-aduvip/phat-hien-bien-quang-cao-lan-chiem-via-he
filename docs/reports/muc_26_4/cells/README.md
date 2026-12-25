# Mục 26.4 · Mỗi mô hình một ô Colab

Mở [trang sao chép](COPY_4_CELLS.html) trên máy tính hoặc mở một tệp TXT rồi nhấn Ctrl+A, Ctrl+C. Mỗi tệp IPYNB tương ứng cũng chỉ có một ô mã. Chọn một trong hai cách.

| Mô hình | Mã để sao chép | Notebook để tải lên Colab | Thư mục mã |
|---|---|---|---|
| YOLOv8n | [TXT](YOLOv8n.txt) | [IPYNB](YOLOv8n.ipynb) | B_v8n |
| YOLO11n | [TXT](YOLO11n.txt) | [IPYNB](YOLO11n.ipynb) | B_11n |
| YOLO12n | [TXT](YOLO12n.txt) | [IPYNB](YOLO12n.ipynb) | B_12n |
| YOLO26n | [TXT](YOLO26n.txt) | [IPYNB](YOLO26n.ipynb) | B_26n |

1. Đặt [ZIP gốc](../../../../data/datasets/v14_final.zip) tại `Drive của tôi/DATN26/v14_final.zip` trong Drive mà phiên đang dùng. Không đổi tên hoặc giải nén.
2. Mở [Google Colab](https://colab.research.google.com/), tạo sổ tay mới và dán toàn bộ mã của một mô hình vào một ô trống. Hoặc chọn File → Upload notebook với IPYNB tương ứng.
3. Chọn Runtime → Change runtime type → GPU, chọn T4 nếu có. Kiểm tra đúng mã mô hình trước khi chạy. Không cần tải thêm tệp Python.
4. Chế độ mặc định **HUAN_LUYEN** tự kiểm tra ZIP, GPU và xuất thử ONNX rồi huấn luyện. Để chỉ kiểm tra, đặt MODE thành **KIEM_TRA** trước khi nhấn Shift+Enter. Chấp nhận gắn đúng Drive. Khi muốn train, trả MODE về HUAN_LUYEN rồi chạy lại ô.
5. Chờ **HOÀN TẤT** và kiểm tra cả complete.json lẫn valid_B_….csv trong thư mục mã. Dòng cảnh báo sai lệch ONNX cần được xem xét riêng. Nếu xuất hiện lỗi ở phần cài thư viện, giữ log và đối chiếu môi trường với giao thức 26.3 trước khi đổi phiên bản.

## Tiếp tục khi Colab mất phiên

Để phiên cũ chạy nếu vẫn đang hoạt động. Có thể theo dõi cột epoch của `DATN26/26_4/batch8/B_v8n/B_v8n/results.csv` hoặc xem epochs.json ở thư mục mã. Thay mã và batch theo lượt chạy.

- **HUAN_LUYEN** tự tiếp tục khi có thư mục resume do ô mới tạo. **RESUME** chỉ tiếp tục lượt đã tồn tại, không bắt đầu lượt mới. Dùng đúng ô, Drive, mã mô hình và batch. Chỉ đọc checkpoint tin cậy do bạn tạo. Không chạy đồng thời hai phiên cho cùng một mã.
- Khi bị ngắt giữa epoch 85 và đã lưu epoch 84, chạy lại từ đầu epoch 85. Không phục hồi từng batch dở. Hai bản lưu luân phiên có SHA-256, kèm best.pt và nhật ký. Nếu bản mới nhất hỏng, ô sẽ báo khi dùng bản trước. Kiểm tra dòng RESUME và resume_log.json. Nếu chưa có epoch hoàn chỉnh, không có điểm tiếp tục.
- Nếu ô cũ bị ngắt, mở bản mới và chọn **RESUME**. Giữ nguyên toàn bộ thư mục cũ. Ô kiểm tra last.pt, best.pt, request.json, run.json, epochs.json và results.csv. Lượt cũ không có mã băm checkpoint trước khi ngắt. Nếu thiếu trạng thái cần thiết, ô dừng để bạn kiểm tra. Không tự chuyển sang học lại.
- Khôi phục theo cơ chế Ultralytics, bao gồm optimizer, AMP scaler nếu bật, EMA, vị trí lịch học và lịch sử early stopping. Thứ tự ảnh, biến đổi ngẫu nhiên và trọng số sau resume có thể khác phiên chạy liền mạch. Ghi nhận lần gián đoạn khi báo cáo. Dòng ĐÃ LƯU EPOCH cho biết đã ghi qua Drive gắn trong Colab, cần kiểm tra Drive trước khi chủ động ngắt.

## Tách các lượt

Mỗi ô chỉ điều phối một mã. Chạy đồng thời cần các phiên GPU độc lập được phép. Hai tab cùng một runtime vẫn dùng chung bộ nhớ. [Google Colab](https://research.google.com/colaboratory/faq.html) cấm sử dụng nhiều tài khoản để vượt giới hạn truy cập hoặc tài nguyên. Không chạy cùng một mã ở hai nơi, không chạy tổng hợp, THU_LAI hoặc thay đổi thư mục khi lượt cũ còn chạy.

Mặc định mỗi mã lưu vào `DATN26/26_4/batch8/<mã>/`. Sau khi train, hệ thống tự xuất và đánh giá trên 137 ảnh valid. Mỗi bảng riêng có bốn dòng cho PyTorch và ONNX ở 640 và 960. Các ô không ghi vào valid.csv chung.

- Có complete.json thì ô kiểm tra lại kết quả và lập bảng riêng, bỏ qua huấn luyện.
- Có trained.json nhưng thiếu complete.json thì HUAN_LUYEN chuyển thẳng sang chấm.
- Lượt bị ngắt trước khi có trained.json cần xem lỗi và chắc chắn phiên cũ đã dừng. Ưu tiên RESUME. THU_LAI chỉ dành cho lúc muốn lưu riêng thư mục dở và huấn luyện lại từ COCO.
- Khi có batch8/OOM.json, dừng các lượt đang chạy. Nếu kết quả rải ở nhiều Drive thì marker này chỉ có hiệu lực trong Drive chứa nó. Chọn một thư mục gốc chứa marker để chạy lại cả nhóm với batch 4 theo giao thức. Không đổi tên batch8 thành batch4. Nếu batch 4 cũng lỗi, dừng và ghi nhận. Không gộp lượt khác batch.

## Tổng hợp

Sau khi các phiên đã kết thúc, gom nguyên bốn thư mục mã vào cùng một Drive, cùng cấp batch. Khi di chuyển giữa Drive, tải bản sao từng thư mục cần thiết, giải nén bản tải về rồi tải lên đúng thư mục đích. Không ghi đè bản đã tồn tại. Giữ đủ checkpoint, nhật ký và thư mục eval. Ví dụ với batch 8

```text
MyDrive/DATN26/
  v14_final.zip
  26_4/batch8/
    B_v8n/complete.json
    B_11n/complete.json
    B_12n/complete.json
    B_26n/complete.json
```

Kiểm tra run.json từng mã có batch giống nhau. Mở [notebook 26.4 gốc](../DATN_26_4_YOLO_Final.ipynb) trong Drive đó, đặt MODE = TONG_HOP, MODEL = ALL, DRIVE_FOLDER = DATN26 rồi chạy tất cả ô. Kiểm tra valid.csv có 16 dòng dữ liệu. Tiếp tục BOOTSTRAP nếu cần khoảng tin cậy. Mã nguồn nhúng của bốn ô giữ nguyên bốn tệp tạo code_id của bản gốc.

## Kiểm tra kỹ thuật

[Trình tạo](build_cells.py) đối chiếu SHA-256 bản 26.4 trước khi dựng lại các ô. [Bộ kiểm thử](verify_cells.py) kiểm tra mã nhúng, cấu trúc notebook, chọn đúng một mô hình, gián đoạn, marker OOM và bảng riêng với kết quả giả lập. Chạy bằng Python 3.11+ có nbformat trong thư mục này. Các phép thử ONNX trên CPU dùng trọng số ngẫu nhiên. Chưa xác nhận cài đặt CUDA, quyền Drive hoặc chạy đồng thời trên hạ tầng Colab.

