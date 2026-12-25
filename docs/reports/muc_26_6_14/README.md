# 26.6.14 — Đối chứng C_26n trên v14_final

**Đã tạo và thử gói chạy trên CPU. Chưa huấn luyện C_26n trên T4.** Kết quả mô phỏng chỉ kiểm tra phần mềm. Không đưa các điểm mô phỏng vào bảng thực nghiệm.

[Notebook một ô](C_26n.ipynb) · [Sao chép cell](copy.html) · [Mã văn bản](C_26n.txt) · [Cấu hình](protocol_C.yaml) · [Kiểm chứng](verification.txt)

## Chạy trên Google Colab

1. Dùng tài khoản Drive đang có `MyDrive/DATN26/v14_final.zip`. Có thể dùng lại ZIP đã chạy B_26n. Nếu thiếu, tải [ZIP gốc](../../../data/datasets/v14_final.zip) lên đúng thư mục, không giải nén.
2. Vào [Google Colab](https://colab.research.google.com/), chọn **File → Upload notebook** và mở `C_26n.ipynb`. Hoặc tạo notebook trống và dán toàn bộ nội dung từ [trang sao chép](copy.html) vào một ô mã. Không cần tải kèm các script khác.
3. Chọn **Runtime → Change runtime type → T4 GPU**, lưu lại. Giữ `MODE = "HUAN_LUYEN"`, `DRIVE_FOLDER = "DATN26"`. Chạy ô duy nhất và cho phép kết nối Drive của bạn.
4. Chờ cài môi trường, xác minh SHA-256 và kiểm tra ONNX ở 640, 960. Dòng PROBE là kiểm tra trước train. Sau khi xử lý từng epoch, dòng ĐÃ LƯU EPOCH xác nhận đã ghi bản lưu. Giá trị tích lũy có thể tăng dần trong warmup. Sau warmup, cấu hình danh định là 8 batch mỗi lần cập nhật. Đọc thêm số cập nhật thực tế trong epochs.json.
5. Đợi dòng **HOÀN TẤT C_26n** và 4 dòng valid. Tải cả thư mục `MyDrive/DATN26/26_6_14/batch8/C_26n` thành ZIP. Giữ lại complete.json, trained.json, request.json, run.json, resume_log.json nếu có, thư mục trọng số và thư mục eval được complete.json trỏ tới. Không ghi đè models/best.onnx của hệ thống.

## Nếu phiên bị ngắt

- Chờ phiên cũ đã dừng, mở lại cùng notebook bằng cùng Drive, chọn T4 và chạy lại với HUAN_LUYEN. Chỉ dùng một phiên cùng lúc. Nếu đã lưu xong epoch 17 và bị ngắt giữa epoch 18 thì chạy lại từ đầu epoch 18. Nếu bản mới nhất hỏng, dùng bản hợp lệ trước đó trong hai bản luân phiên. Không đảm bảo quỹ đạo tối ưu giống hệt phiên không bị ngắt.
- RESUME dùng khi có lượt dở cần kiểm tra. Chỉ khôi phục checkpoint do chính bạn tạo. Nếu chưa lưu được epoch nào, THU_LAI sau khi phiên cũ đã dừng sẽ đổi tên thư mục dở và khởi tạo lại từ trọng số COCO. THU_LAI không dùng để tiếp tục checkpoint.
- Nếu đã có trained.json, chạy lại chỉ xuất và chấm valid còn thiếu. Khi có complete.json, ô kiểm tra các tệp và tổng hợp lại CSV. KIEM_TRA chỉ kiểm tra dữ liệu, tham số và thử ONNX. Nếu hết VRAM, dừng phiên và kiểm tra T4. Không tự giảm batch vì sẽ thay đổi phép đối chứng.

## Điều kiện so sánh

[ĐÃ XÁC MINH TRONG CODE: build.py, check_cell.py, protocol_C.yaml] Tạo giao thức riêng từ lượt B_26n đã lưu. Đối chiếu các đối số model.train với request.json của B, ngoài tên và đường dẫn thì chỉ thay nbs từ 8 thành 64. Cố định YOLO26n COCO cùng mã băm ban đầu, 960 px, batch vật lý 8, AdamW, lr0 0,002, seed 42, patience 25, tối đa 100 epoch, cùng tăng cường dữ liệu. Không thay đổi giao thức 26.3, các lượt A/B, tập test hay trọng số triển khai.

[SỐ LIỆU THỰC NGHIỆM: verification.txt] Đã kiểm tra ZIP thật, giải nén riêng 1.030 ảnh train và 137 ảnh valid trong vùng tạm. Chạy thử CPU 3 epoch trên ảnh mô phỏng 64 px, không dùng AMP và warmup. Thử ngắt, đổi đường dẫn, phát hiện checkpoint hỏng, khôi phục epoch 3. Xuất ONNX FP32 động opset 18 và kiểm tra đường ghi valid_C_26n.csv ở 640 và 960 với PT/ONNX. Đây không phải thử nghiệm CUDA, tải gói từ Colab hoặc đồng bộ Google Drive thực.

Khi có kết quả thật, dùng cùng giao thức valid để đối chiếu C với B, ghi riêng nếu có resume. So sánh Demo bổ sung trên cùng ảnh và các video v1.1. Một lượt seed 42 chỉ kiểm tra giả thuyết về nbs ở cấu hình này. Không chấm test hay thay mô hình tự động.

## Tái lập gói cục bộ

Từ gốc dự án, cần giữ hồ sơ B_26n trong artifacts/runs/check_B_20261222_162428, bộ cài 26.4, ZIP và trọng số COCO ở artifacts/runs/verify_26_5_local. Gói Colab đã nhúng mã chạy và không phụ thuộc các thư mục cục bộ này.

```powershell
$env:PYTHONPATH = (Resolve-Path 'artifacts/runs/verify_26_4_local').Path
$py = '.venv-demo/Scripts/python.exe'
$d = 'docs/reports/muc_26_6_14'
& $py -B -X utf8 "$d/build.py"
& $py -B -X utf8 "$d/check_cell.py"
& $py -B -X utf8 -m pytest -q
```
