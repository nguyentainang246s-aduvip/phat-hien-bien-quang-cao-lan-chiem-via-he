# Mục 21.2 – Bộ cài Windows cho demo, kiểm thử và tải dữ liệu

Ngày 18/12/2026 · Python 3.12.10 x64 · Mốc mã nguồn trước thay đổi `fc75a48`

**Dùng `.venv-demo` để trình diễn và chạy kiểm thử trên máy này.** Khi cần tải bộ dữ liệu từ Roboflow, dùng `.venv-data`. Xem [lệnh cài đặt và kiểm tra](../../../README.md#2-chạy-từ-thư-mục-gốc).

## Kết quả cài mới

[SỐ LIỆU THỰC NGHIỆM: [nhật ký kiểm tra](kiem_tra.txt), [phiên bản thực cài và SHA-256](phien_ban.json)] Hai môi trường mới ban đầu chỉ có pip 25.0.1, không dùng gói toàn hệ thống. pip dùng cả tệp wheel đã lưu đệm và tệp tải mới. Đã kiểm tra demo trước khi bổ sung pytest và kiểm tra lại sau khi cài thêm.

| Môi trường | Cấu hình kiểm tra | Gói trực tiếp | Kết quả |
|---|---|---:|---|
| `.venv-demo` | `demo` | 12 | Đạt, nạp được mô hình ONNX bằng CPUExecutionProvider, OpenCV WIN32 và lap 0.5.13 |
| `.venv-demo` | `test` | 13 | Đạt, gồm pytest 9.1.1 và kiểm tra Node.js trên PATH |
| `.venv-data` | `data` | 3 | Đạt, Roboflow 1.4.2, NumPy 2.2.6, OpenCV headless 4.12.0.88 |
| `.venv` cũ | `demo` | 12 | Trả mã 1 đúng với hai lỗi Roboflow đã ghi tại [21.1](../muc_21_1/bao_cao.md) |

[SỐ LIỆU THỰC NGHIỆM: [kiểm tra phụ thuộc](kiem_tra.txt)] Hai môi trường mới đều đạt `pip check`. Bản demo không có Roboflow. Bản tải dữ liệu không có Torch hoặc Ultralytics. Đã thử `download_dataset.py --help` với mã thoát 0. Không sử dụng khóa API hay tải dữ liệu.

Không cài hoặc gỡ gói trong `.venv` cũ. SHA-256 gộp của `pyvenv.cfg`, `Scripts/python.exe` và các tệp `METADATA` của môi trường cũ (83 tệp theo thứ tự trên, sắp xếp đường dẫn metadata) khớp ở hai lần đối chiếu trong mục này, cùng giá trị `a4b5daa80e4e9433f6f9d024e26f119dc6fddddf152e065cabb5401bfac0f4db`.

## Những thay đổi đã kiểm chứng

- [ĐÃ XÁC MINH TRONG CODE: requirements.txt:7–24, requirements-test.txt:1–3, requirements-data.txt:1–4] Bộ demo ghim lap cho ByteTrack. Bộ kiểm thử kế thừa bộ demo. Bộ tải dữ liệu chọn riêng NumPy và OpenCV tương thích Roboflow. Các tiện ích Word cũ có hướng dẫn cài thêm python-docx tại README.
- [ĐÃ XÁC MINH TRONG CODE: scripts/check_env.py:20–112] Công cụ đọc phiên bản từ tệp phụ thuộc, phát hiện gói thiếu hoặc sai, trùng biến thể OpenCV, lỗi nhập thư viện, thiếu CPUExecutionProvider và xung đột do pip báo. Bộ kiểm thử kiểm tra thêm Node.js. Chạy công cụ không cài gói.
- [ĐÃ XÁC MINH TRONG CODE: tests/test_check_env.py:11–80] Thêm 11 ca kiểm tra phân tách bộ cài, lỗi tệp phiên bản, lỗi DLL, kiểm tra Node.js và mã thoát của pip.

## Hồi quy

[SỐ LIỆU THỰC NGHIỆM: [pytest.txt](pytest.txt)] **529 bài đạt trong 73,32 giây** trên `.venv-demo`. Chạy tại thư mục gốc bằng PowerShell.

```powershell
$env:YOLO_OFFLINE = 'true'
$env:YOLO_AUTOINSTALL = 'false'
$env:OMP_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '1'
.\.venv-demo\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --tb=short tests/ docs/reports/muc_14/test_stage14.py docs/reports/muc_15/test_soak.py docs/reports/muc_16/test_edge_eval.py docs/reports/muc_17/test_stage17.py
```

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Mục này kiểm chứng cài đặt trên một máy Windows x64. Tệp JSON ghi lại phiên bản đã cài, các phụ thuộc gián tiếp có thể thay đổi khi cài ở thời điểm khác. Chưa kiểm tra tải Roboflow trực tuyến, diễn tập đầy đủ bốn chế độ hoặc cài trên Raspberry Pi 4. Bộ cài Pi 4 được giữ nguyên.
