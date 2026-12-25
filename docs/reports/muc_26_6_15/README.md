# 26.6.15 — D_26n trên v14_final theo cấu hình YOLO26n của v13_clean

**Gói chạy Colab đã được kiểm thử cục bộ. Chưa có kết quả huấn luyện D_26n trên T4.** Không lấy chỉ số của bài thử CPU làm kết quả đồ án.

[Notebook một ô](D_26n.ipynb) · [Sao chép cell](copy.html) · [Mã văn bản](D_26n.txt) · [Đối chiếu 115 trường](parameters.csv) · [Giao thức](protocol_D.yaml) · [Kiểm tra](verification.txt)

## Chạy một lượt

1. Dùng tài khoản Google có `MyDrive/DATN26/v14_final.zip` như khi chạy B_26n. Nếu thiếu, tải [ZIP gốc](../../../data/datasets/v14_final.zip) vào thư mục đó. Không giải nén trên Drive.
2. Trên [Google Colab](https://colab.research.google.com/), chọn **File → Upload notebook** và mở D_26n.ipynb. Cũng có thể dán mã từ trang sao chép vào một ô mới. Không cần tải các script phụ.
3. Chọn **Runtime → Change runtime type → T4 GPU**. Giữ `MODE = "HUAN_LUYEN"` và `DRIVE_FOLDER = "DATN26"`, chạy ô và cấp quyền Drive. Chỉ chạy một phiên D_26n cùng lúc.
4. Các bước cài môi trường và PROBE kiểm tra trước huấn luyện. Khi bắt đầu, cell đối chiếu 115 trường trong args.yaml và tham số trong bộ nhớ. Dòng **ĐÃ LƯU EPOCH** xác nhận đã lưu một epoch. Sau đó xem mAP50–95, nbs, số batch tích lũy và số lần cập nhật. Trong warmup số batch tích lũy có thể nhỏ hơn 8.
5. Chờ **HOÀN TẤT D_26n** cùng 4 dòng valid. Tải nguyên thư mục `MyDrive/DATN26/26_6_15/batch8/D_26n` thành ZIP. Không cài trọng số vào hệ thống trước khi chấm đối chứng.

## Khôi phục

- Khi Colab bị ngắt, xác nhận phiên cũ đã dừng. Mở lại cùng notebook với T4 và tài khoản Drive cũ, chạy lại HUAN_LUYEN. Nếu đã lưu epoch 17 và ngắt giữa epoch 18, lượt mới chạy từ đầu epoch 18. Hai bộ checkpoint luân phiên có kiểm tra mã băm. Nếu bản mới hỏng, có thể phải quay lại bản cũ hơn. Sự ngẫu nhiên và phần gradient chưa cập nhật tại ranh giới có thể làm kết quả thay đổi khi resume.
- RESUME dành cho lượt dở cần kiểm tra checkpoint. Nếu không có bản hợp lệ và chấp nhận chạy từ đầu, chọn THU_LAI sau khi phiên trước đã dừng. Lượt dở được đổi tên để bảo toàn dữ liệu. Chỉ dùng checkpoint do bạn tạo. Khi hết VRAM, cell dừng, giữ batch 8.
- Nếu đã có trained.json, lần chạy tiếp xuất và đánh giá phần còn thiếu. Nếu có complete.json, cell xác minh tệp và ghi lại bảng kết quả. KIEM_TRA chỉ kiểm tra bộ dữ liệu, cấu hình và thử xuất ONNX. Không chạy train trong chế độ đó.

## Điều kiện đối chứng

[ĐÃ XÁC MINH TRONG CODE: artifacts/experiments/model_comparison/colab_train_compare.py:272–296, build.py, check_cell.py] Nguồn là [args.yaml của yolo26n_960](../../../artifacts/experiments/model_comparison/results/yolo26n_960/args.yaml). SHA-256 của best.pt cũ trùng models/best.pt. Checkpoint ghi Ultralytics 8.4.152 và 114 tham số trùng YAML. Trường bổ sung trong YAML là save_dir.

- 111 trường được kế thừa nguyên giá trị. Thay data, project, name và save_dir để dùng v14_final và thư mục D riêng. CSV dùng tên đường dẫn minh họa. Trong Colab, fit.yaml được tạo ở thư mục tạm và save_dir do Ultralytics tạo. Khi chạy tiếp, model và resume trỏ tới checkpoint của chính D.
- YOLO26n COCO, 960 px, batch 8, nbs 64, seed 42, AdamW, lr0 0,002, patience 25, tối đa 100 epoch. Mosaic 1,0, close_mosaic 10, scale 0,5, degrees 0, hsv_s 0,7, warmup_bias_lr 0,1. Giữ mặc định tăng cường của bản cũ, không ép danh sách augmentations rỗng từ B.
- Huấn luyện và chọn best.pt theo valid gốc của bộ huấn luyện với conf=null, iou=0,7, nms=null. Sau huấn luyện, dùng lại bộ chấm của B cho PT và ONNX FP32 động, opset 18, đầu ra end-to-end (nms=False) tại 640/960. Kết quả trong valid_D_26n.csv, eval_*/metrics.json, best.onnx và các dự đoán. Đọc complete.json để xác định đúng thư mục eval. Không so trực tiếp mAP trong log huấn luyện với mAP của bộ chấm chung.
- [SỐ LIỆU THỰC NGHIỆM: verification.txt] Bài thử cục bộ đối chiếu gói v14_final, chỉ giải nén 1.030 ảnh train và 137 ảnh valid, giữ test đóng. Chạy thử mô hình trên dữ liệu mô phỏng 64 px với CPU, 3 epoch, không AMP hoặc warmup. Thử đổi đường dẫn, phát hiện bản lưu hỏng, khôi phục ở epoch 3, xuất và chấm thử PT/ONNX. Việc cài trên Colab, gắn Drive và chạy GPU thực tế vẫn cần kiểm chứng.
- [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Lượt cũ dùng yolo26n.pt nhưng hồ sơ cũ chưa xác nhận mã băm tệp COCO ban đầu. D dùng cùng SHA-256 COCO đã xác minh của B. Giữ phiên bản Ultralytics cũ, dùng bộ cài PyTorch và ONNX của B. Không khẳng định đã tái tạo mọi thư viện, môi trường GPU hoặc trạng thái ngẫu nhiên của lượt v13_clean.

## Cách diễn giải khi có kết quả

Đánh giá D cùng Demo trên 137 ảnh valid và tập con 101 ảnh sau lọc nguồn của [26.6.13](../muc_26_6_13/README.md), rồi chạy cùng sáu video, cùng ROI, nhãn và cấu hình laptop. Thay đổi dữ liệu bao gồm cả train và tập chọn checkpoint. Kết quả chỉ cho biết ảnh hưởng tổng hợp trong lần thử. B và D khác nhiều tham số, không dùng B–D để kết luận riêng về nbs. C_26n ở mục 26.6.14 vẫn là thí nghiệm riêng nếu muốn kiểm tra nbs.

## Tái tạo gói tại máy phát triển

Giữ hồ sơ yolo26n_960, B_26n, mục 26.4 và 26.6.14. Notebook được tạo sẵn có thể chạy độc lập với các tệp máy phát triển.

```powershell
$env:PYTHONPATH = (Resolve-Path 'artifacts/runs/verify_26_4_local').Path
$py = '.venv-demo/Scripts/python.exe'
$d = 'docs/reports/muc_26_6_15'
& $py -B -X utf8 "$d/build.py"
& $py -B -X utf8 "$d/check_cell.py"
& $py -B -X utf8 -m pytest -q
```
