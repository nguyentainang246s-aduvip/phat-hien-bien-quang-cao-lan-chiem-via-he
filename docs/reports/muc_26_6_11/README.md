# 26.6.11 • Chọn cấu hình tạm thời cho laptop

[Bản Word](Cau_hinh_laptop.docx) · [PDF](Cau_hinh_laptop.pdf) · [Số liệu và nguồn](results.json)

**Giữ mô hình demo hiện hành và cấu hình mặc định.** Chạy ONNX trên CPU, toàn khung có kiểm tra đa giác, 640 px và xác nhận thích ứng 960 px, bỏ 2 khung giữa hai lần suy luận. Với nguồn 24 FPS, nhịp lấy mẫu tương ứng 8 Hz. Giữ ngưỡng xác nhận 3 giây. Không đổi trọng số, YAML, CSDL đang dùng hay nhãn. Không mở tập test cho phép so sánh này.

## Căn cứ và giới hạn

- Ở nhịp laptop, [sáu clip có nhãn v1.1](video.csv) cho Demo toàn khung 40 TP / 1 FP / 3 FN, F1 95,24%. B_26n toàn khung đạt 35 / 0 / 8, F1 89,74%. Năm biển chênh lệch là V4_OBJ_4, V4_OBJ_5, V6_OBJ_5, V6_OBJ_11 và V6_OBJ_14. FP của Demo là track 11 ở video 6, tính theo nhãn đã khóa. Giữ FP trong phép chấm. DSS cần người xem xét từng hồ sơ.
- [Theo từng biển](objects.csv), cắt ROI trên Demo tìm lại V3_OBJ_17 nhưng mất V4_OBJ_4 và phát sinh FP ở video 5 thay cho video 6. Hai cách cùng F1, toàn khung giữ 8/9 biển nhỏ thay vì 7/9. B_26n khi cắt ROI đạt 38 / 1 / 5. [Từng clip](per_clip.csv) giúp kiểm tra vị trí sai khác. Sáu clip do AI tạo đã được dùng trong phát triển, có hỗ trợ gán nhãn. Bản demo cũ nằm ngoài danh sách ứng viên của giao thức 26.3. Đây là đánh giá bổ sung cho laptop.
- [Bảy cảnh hồi quy](stress.csv) dùng mốc riêng. Demo toàn khung đạt 16/16 ở nhịp 8 Hz, 15/16 ở nhịp 2 Hz, [15/16 khi giữ 640 ở 8 Hz](fixed_scenes.json). Hai trường hợp sau đều thiếu 01.7. Cùng một biển có thể đã có hộp phát hiện nhưng chưa đủ điều kiện cảnh báo. [Quan sát](anchors.csv) và [sự kiện](events.csv) được lưu riêng. Thử 640 cố định trên cả 6 clip với 4 tổ hợp và thử thêm 7 cảnh cho Demo toàn khung. Chưa thử ép 960 liên tục trên video.
- [Kết quả ảnh](images.csv) dùng cùng 137 ảnh v14_final, 395 hộp, IoU ghép 0,50 và điểm 0,25 cho F1. [Chấm lại trên 103 ảnh](sensitivity.json) bỏ 34 ảnh thuộc 20 nhóm nguồn ước tính liên hệ với train v13_clean bằng SHA-256 và manifest v13_7. Không ảnh nào trong 137 ảnh trùng byte với train cũ. Phương pháp chưa bao phủ được các nguồn không có trong bảng đối chiếu. Không quy lợi thế của Demo cho riêng dữ liệu hay thuật toán.
- [Thời gian trên từng clip](timing.csv) có ghi dấu vết chẩn đoán và loại khung khởi động khỏi P50/P95. Ảnh đo xen kẽ hai mô hình với 20 lượt làm nóng mỗi cỡ, một vòng 137 ảnh. Có tải nền trong quá trình chạy. Chỉ dùng độ trễ để tham khảo. Cần đo riêng trên Pi 4 trước khi kết luận về thiết bị.
- Bốn lần chạy monitor trên cảnh xe tải S03 ở nhịp laptop dùng bốn CSDL tách biệt. Có tổng cộng 15 hồ sơ và 45 ảnh, lặp theo cấu hình. Cả bốn lần chỉ lưu các vị trí biển tham chiếu. Kết quả này không loại trừ việc vẫn thấy hộp tạm trên xe.

## Chạy thử và quay lại

Giữ nguyên hai tệp của bản demo trong models. Lệnh dưới chạy ứng viên B_26n trên một video với ROI đi kèm. Chỉ đường dẫn mô hình của tiến trình thử thay đổi. CSDL và ảnh của lần chạy nằm trong thư mục riêng. Chạy PowerShell từ thư mục dự án.

```powershell
$py = '.venv-demo/Scripts/python.exe'
$candidate = 'artifacts/runs/check_B_20261222_162428/inbox/26_4/batch8/B_26n/eval_e315f48aed/best.onnx'
if ((Get-FileHash -LiteralPath $candidate).Hash -ne '8d8a6e9fd3dc59848288f18e3a2e2b9ef9898eb55457f13011f593606a52fa7c') { throw 'Sai trọng số B_26n' }
$folder = Join-Path 'artifacts/runs' ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $folder | Out-Null
& $py main.py --mode monitor --source data/videos/videotesst2.mp4 --config configs/roi_videotesst2.json --model $candidate --skip-frames 2 --no-roi-crop --db "$folder/isolated.db" --evidence-dir "$folder/photos" --opencv
```

Để quay lại, kết thúc tiến trình thử và mở demo như bình thường. Không cần chép đè hoặc xóa tệp nào. Có thể kiểm tra trước khi chạy lại bằng lệnh sau.

```powershell
if ((Get-FileHash -LiteralPath 'models/best.onnx').Hash -ne '8c3b397d354b47a26cbb63239180bfaec616013ac0dd1e4ac58daf5f9f7ec958') { throw 'Sai trọng số demo' }
& .venv-demo/Scripts/python.exe -B -X utf8 docs/reports/muc_26_6_11/verify.py
```

## Truy vết

- [Bộ dấu vết](traces.zip) chứa 104 lượt video ở hai nhịp, 24 lượt 640 cố định và dự đoán ảnh. [Bảy lượt bổ sung](fixed_scenes.zip) lưu riêng. [Chương trình kiểm tra](verify.py) kiểm tra dữ liệu và tài liệu, thêm --db để đối chiếu với bốn CSDL tạm và các ảnh còn trên máy. Máy này dùng pypdf trong Python đi kèm Codex, có thể chỉ định PDF_PYTHON.
- Thứ tự tái lập trong bản sao riêng của dự án là paired.py, images.py, sources.py, fixed.py, monitor.py, score.py --build, check_full.py rồi document.py và xuất PDF. Các bước đo dùng môi trường .venv-demo và thư viện pycocotools trong artifacts/runs/verify_26_4_local. Các kết quả đo mới có thời gian và mã băm khác. Mục 26.6.11 chưa thay đổi trạng thái chọn ứng viên triển khai ở [mục 26.6.9](../muc_26_6_9/selection.json).