# v14_final — Bộ dữ liệu đã duyệt

Đã chốt toàn bộ nhãn hiển thị trong cột ứng viên của [giao diện đối chiếu](../kiem_toan_v13_7/review.html), bao gồm 20 ảnh ưu tiên. Còn 0 ảnh chờ duyệt. Giữ các quyết định loại và cách ly. Các khung cam nét đứt chỉ là dự đoán hỗ trợ đối chiếu. Không bổ sung nhãn từ các khung này sau khi duyệt.

| Tập | Ảnh | Khung | Ảnh âm |
|---|---:|---:|---:|
| Train | 1.030 | 3.200 | 94 |
| Valid | 137 | 395 | 9 |
| Test | 153 | 415 | 12 |
| Tổng | 1.320 | 4.010 | 115 |

Bản chính thức giữ nguyên nội dung tệp ZIP ứng viên, với mã SHA-256 `b572ae30653ba5dc8fc1210347f74448b2d3317d45837023c4debfb433ffc69d`.

## Chuẩn bị cho Colab

Tải [v14_final.zip](../../../data/datasets/v14_final.zip) và [prepare_colab.py](prepare_colab.py) lên /content trong phiên mới. Chạy ô sau để xác minh SHA-256, giải nén và kiểm tra số lượng.

```python
%run /content/prepare_colab.py
print(DATA_YAML)
```

Khi hiện PASS, biến DATA_YAML chứa đường dẫn cấu hình đã kiểm tra. Tiện ích này chưa huấn luyện. Chọn mô hình và ngưỡng bằng valid, dành test để báo cáo sau khi chốt. Đây là tập test kế thừa đã qua kiểm toán.

## Truy vết

- [Biên bản chốt nhãn](approval.json) lưu mã ảnh ưu tiên cùng dấu kiểm tra dữ liệu đã duyệt.
- [Kết quả kiểm tra](verified.json) ghi số liệu đọc bằng Ultralytics.
- [Danh mục ảnh nguồn](../kiem_toan_v13_7/manifest.csv) và [báo cáo kiểm toán trước duyệt](../kiem_toan_v13_7/README.md) giữ nguyên lịch sử.
- [Cấu hình trên máy](../../../data/datasets/v14_final/data.yaml) dùng cho bộ ảnh đã giải nén.

Để xác minh lại từ thư mục gốc dự án, chạy lệnh sau với môi trường Python hiện tại.

```powershell
& .venv-demo/Scripts/python.exe -B -X utf8 docs/reports/v14_final/freeze.py
```

Ảnh và ZIP được lưu cục bộ theo quy tắc bỏ qua tệp của Git. Khi đổi máy, chuyển riêng ZIP và kiểm tra mã SHA-256. Không giải nén lẫn với phiên bản cũ.
