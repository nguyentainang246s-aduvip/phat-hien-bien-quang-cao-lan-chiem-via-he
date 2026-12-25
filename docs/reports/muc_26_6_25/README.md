# 26.6.25 · Đo bộ phát hiện ONNX trên CPU

[Báo cáo đo thử](trial_local/report.md) · [Bảng CSV](trial_local/summary.csv) · [Mẫu 640](trial_local/B_26n_640.csv) · [Mẫu 960](trial_local/B_26n_960.csv) · [Kiểm thử](verification.txt)

## Phạm vi

Đo bộ phát hiện ảnh đơn, batch 1, FP32, CPUExecutionProvider. Lượt 320 gồm A_26n và A_ssdlite. Lượt 640 và 960 gồm B_v8n, B_11n, B_12n và B_26n. Tổng cộng 10 cấu hình khi có đủ 6 mô hình. Chỉ dùng 198 ảnh valid của v15_1_final, không sao chép tập test. Cùng tệp ảnh, thứ tự, điều kiện tiền xử lý và bộ chấm đầu ra cho các cấu hình. Mỗi cấu hình chạy trong tiến trình con riêng, tuần tự. Số luồng mặc định là 4 cho ONNX Runtime, 1 cho OpenCV và PyTorch. Đảo thứ tự bốn mạng khi chuyển từ 640 sang 960. Cần kiểm soát nhiệt độ, tải nền và chế độ nguồn nếu dùng để xếp hạng.

**[SỐ LIỆU THỰC NGHIỆM: trial_local/summary.csv]** Phiên TRIAL dùng [models/best.onnx](../../../models/best.onnx) sẵn có trên Windows, Intel Core i5-10300H. Mã B_26n chỉ định dạng đầu ra và kích thước cho phép đo thử. SHA-256 của mô hình là `8c3b397d354b47a26cbb63239180bfaec616013ac0dd1e4ac58daf5f9f7ec958`. Kết quả này không tham gia xếp hạng sáu lượt mới. Trong lúc đo có hoạt động kiểm thử cục bộ khác. Các con số phản ánh phiên chạy này. Chưa có phép đo trên Raspberry Pi 4 hoặc kết quả nghiệm thu v15_1_final.

| Đầu vào | Mẫu | FPS riêng ONNX | FPS detector | P50 ms | P95 ms | P99 ms | RSS đỉnh mẫu MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 640 | 594 | 24,32 | 22,44 | 44,28 | 50,83 | 59,39 | 396,6 |
| 960 | 594 | 9,91 | 8,79 | 110,69 | 132,68 | 184,64 | 500,8 |

## Quy trình khi nhận kết quả mới

Từ thư mục gốc dự án, dùng Python 3.11+ và môi trường có NumPy, OpenCV, ONNX Runtime CPU, psutil, torch và torchvision. Mục 26.6.24 cần thêm PyYAML và pycocotools. Chỉ dùng trọng số từ nguồn tin cậy. Không chạy đồng thời nhiều phép đo trên cùng máy.

```powershell
python docs/reports/muc_26_6_24/audit24.py "drive1.zip" "drive2.zip" --out "artifacts/runs/audit_moi"
python docs/reports/muc_26_6_25/prepare.py --audit "artifacts/runs/audit_moi/audit.json" --out "artifacts/runs/cpu_pack"
python artifacts/runs/cpu_pack/bench.py --out "artifacts/runs/cpu_ketqua"
python artifacts/runs/cpu_pack/bench.py --verify "artifacts/runs/cpu_ketqua"
```

- Chỉ lượt có status ok từ [26.6.24](../muc_26_6_24/README.md) được đưa vào gói. Có thể chạy trên tập con khi còn lượt chờ. Chỉ tổng hợp đủ sáu mô hình khi audit.ready đúng và bảng có đủ 10 cấu hình. Đối chiếu SHA-256 ONNX từng lượt. Thư mục hay ZIP nguồn phải còn ở đường dẫn trong audit.json. Khi di chuyển từ Colab, có thể truyền thêm `--models THU_MUC` cho prepare.py, đặt từng tệp theo cấu trúc `THU_MUC/B_26n/best.onnx` và tương tự với lượt khác. Không cần tệp .pt trong gói đo.
- Gói gồm manifest, hai tệp Python, ảnh valid và ONNX đã kiểm tra. Chạy bản bench.py trong gói đã tạo. Thư mục đầu ra phải mới. Dùng `--quick` để thử nhanh với 2 ảnh khởi động và 2 vòng × 4 ảnh, chỉ phục vụ kiểm tra. `--only A_26n A_ssdlite` chọn một số lượt, `--threads 4` đặt số luồng trong toán tử. Phải giữ nguyên các tham số giữa các lượt để so sánh.
- Để tái hiện cách đo thử mô hình sẵn có, dùng lệnh dưới đây. Không lẫn dữ liệu TRIAL hoặc QUICK vào bảng AUDITED_VALID.

```powershell
python docs/reports/muc_26_6_25/prepare.py --trial B_26n=models/best.onnx --out "artifacts/runs/pack_cu"
python artifacts/runs/pack_cu/bench.py --out "artifacts/runs/ketqua_cu"
python docs/reports/muc_26_6_25/verify_report.py docs/reports/muc_26_6_25/trial_local
```

## Chạy trên Pi 4 khi có thiết bị

Sao chép riêng thư mục cpu_pack sang Pi đã có [môi trường ARM64 của dự án](../../../deploy/pi4/README_PI4.md). Không cần chép môi trường ảo Windows. Dùng Python trong môi trường Pi đã kích hoạt. Lệnh sau yêu cầu Pi 4 Model B, Linux ARM64 và Python 64 bit.

```bash
python cpu_pack/bench.py --require-pi4 --out pi4_valid
python cpu_pack/bench.py --require-pi4 --only B_26n --seconds 1800 --out pi4_lien_tuc
python cpu_pack/bench.py --verify pi4_lien_tuc
```

Thời lượng tối thiểu tính cho từng cấu hình, hoàn tất vòng cuối và luôn đo ít nhất ba vòng. Ví dụ B_26n gồm 640 và 960 nên dự kiến tối thiểu 60 phút cho hai kích thước khi đặt 1.800 giây. Không giả lập Pi trên laptop. Nhiệt độ SoC và cờ throttled đọc lúc bắt đầu, tại ranh giới các vòng và cuối phép đo. Cột trống tương ứng thiếu dữ liệu, không được diễn giải là an toàn. Xem các cờ gốc theo thời điểm vì chúng có thể bao gồm sự kiện đã xảy ra trước phép đo. Kiểm thử camera có nhịp, ghi hồ sơ và dashboard vẫn thuộc [benchmark Pi hiện có](../../../deploy/pi4/benchmark_pi4.py).

## Cách đọc và kiểm tra số liệu

- [prepare.py](prepare.py) lấy hàm letterbox và decode từ đúng bản [scoring26.py](../muc_26_6_23/scoring26.py) đã khóa mã băm. Bộ đo dùng padding 114 và RGB float32. Ba mạng YOLO thế hệ trước áp dụng NMS ngoài với IoU 0,5. YOLO26n và SSDLite dùng đầu ra đã xử lý dạng [1,N,6], không lặp NMS. Mốc 0,001 dùng trước khi lọc, sau đó đếm ở 0,25. Đây là điều kiện so sánh theo giao thức ảnh. Hệ thống thật còn dùng ROI, ngưỡng theo vùng và chuyển kích thước.
- [bench.py](bench.py) tách thời gian tạo session và lần chạy lạnh. Bỏ 20 lần khởi động gồm cả lần chạy lạnh, đo 3 vòng × 198 ảnh. Số mẫu là 594 lượt xử lý trên 198 ảnh, không phải 594 cảnh độc lập. Độ trễ detector gồm pre + ort + post. FPS = tổng mẫu chia tổng giây tương ứng. Các phân vị P50/P95/P99 nội suy tuyến tính trên mẫu gộp. P95 là mốc khoảng 95% mẫu có thời gian không vượt quá giá trị đó. wall_fps gồm cả đọc JPEG và lấy mẫu tài nguyên trong vòng, loại thời gian xuất báo cáo giữa các vòng.
- CPU tiến trình = 100 × thời gian CPU của tiến trình / thời gian thực, có thể trên 100% khi chạy đa luồng. CPU toàn máy tính trung bình theo thời lượng. RSS gồm trình thông dịch và thư viện. Đỉnh là lớn nhất trong các mẫu sau mỗi ảnh. rss_delta_mib là chênh lệch trung vị vòng cuối trừ đầu. p50_delta_pct là thay đổi tương đối P50 giữa hai vòng đó. Không suy diễn rò rỉ bộ nhớ chỉ từ chênh lệch ngắn.
- Các cặp CSV/JSON giữ thời gian nano giây từng ảnh, RSS, số dự đoán, cấu hình và thông tin máy. complete.json chốt SHA-256. [verify_report.py](verify_report.py) kiểm tra lại bằng NumPy từ mẫu gốc mà không cần thẻ GPU hoặc tệp mô hình. [test_bench25.py](test_bench25.py) kiểm thử các trường hợp đúng và sai. Chạy `python docs/reports/muc_26_6_25/test_bench25.py`.
