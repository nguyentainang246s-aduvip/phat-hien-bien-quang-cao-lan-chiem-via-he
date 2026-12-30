# Raspberry Pi 4 Model B · YOLO11n v15 · ONNX CPU

Mục tiêu là một camera cố định trên Linux ARM64, ưu tiên Python 3.11 64 bit. Dùng `models/best.onnx` của YOLO11n huấn luyện trên `v15_1_final`. Lệnh `check` kiểm tra SHA-256 của trọng số mặc định theo `configs/settings.yaml`. [Kết quả tích hợp v15](../../docs/reports/muc_26_6_36/README.md) được đo trên Windows. Phép đo trên Pi 4 ngày 29/12/2026 dùng tệp lặp, chưa kiểm chứng camera trực tiếp dài ngày.

## 1. Chuẩn bị môi trường

Sao chép dự án lên Pi, bỏ qua các môi trường `.venv`, `.venv-demo` và `.venv-data` của Windows. Giữ nguyên các thư mục `configs`, `src`, `deploy`, `models/best.onnx`, tệp `main.py` và clip `data/videos/videotesst2.mp4`. Chạy lệnh từ thư mục gốc bằng người dùng sở hữu dự án.

```bash
bash deploy/pi4/setup_pi4.sh
```

Script kiểm tra bo và hệ điều hành, cài gói hệ thống qua apt, tạo môi trường ảo, yêu cầu Python 64 bit từ 3.11 và cài phụ thuộc bằng gói nhị phân. Cuối quy trình, script tự chạy `run_pi4.py check`. [ĐÃ XÁC MINH TRONG CODE: deploy/pi4/setup_pi4.sh:5–40] Giữ riêng [biến thể Ultralytics headless](https://docs.ultralytics.com/quickstart/) và `opencv-python-headless`. Tránh cài chồng `requirements.txt` của Windows. Torch và torchvision vẫn là phụ thuộc của Ultralytics. Phiên suy luận bắt buộc dùng `CPUExecutionProvider`.

Kiểm tra lại sau khi đổi mô hình hoặc sao chép cấu hình bằng lệnh sau.

```bash
.venv/bin/python deploy/pi4/run_pi4.py check
```

Lệnh đọc khung hình thật từ clip mô phỏng, chạy ONNX và ByteTrack, kiểm tra ROI và tài nguyên Dashboard. Một sự kiện giả định riêng kiểm tra SQLite WAL, ghi ba tệp JPEG, giải mã lại và đối chiếu SHA-256 từng lớp `raw`, `crops`, `records` với cấu hình mặc định. CSDL và ảnh kiểm tra được dọn khi kết thúc. Trường `test_event=synthetic` phân biệt phép thử lưu với kết quả phát hiện. [ĐÃ XÁC MINH TRONG CODE: deploy/pi4/run_pi4.py:27–63, deploy/pi4/pi_runtime.py:54–67, src/database/db.py:313–342]

## 2. Trình diễn khi chưa có camera thật

```bash
.venv/bin/python deploy/pi4/run_pi4.py demo
.venv/bin/python main.py --mode dashboard --port 8501 --db artifacts/pi4/demo.db --evidence-dir artifacts/pi4/demo_evidence
```

Demo chạy `videotesst2.mp4` một lượt với ONNX, đồng bộ, bỏ 11 khung theo YAML và dùng ROI đối chứng. Chế độ này mặc định suy luận toàn khung. Lệnh Dashboard phía trên mở cùng hồ sơ nhưng trình phát lấy mức bỏ 2 khung của YAML. Thêm `--skip-frames 11` vào lệnh Dashboard nếu muốn dùng cùng nhịp lấy mẫu. [ĐÃ XÁC MINH TRONG CODE: deploy/pi4/run_pi4.py:89–101, main.py:66–91, configs/settings.yaml:24–33] Hồ sơ được giữ riêng trong `artifacts/pi4`. Khi chạy lại, hồ sơ cũ có thể chặn ghi trùng. Để xem từ laptop, dùng `ssh -L 8501:127.0.0.1:8501 <tai_khoan>@<dia_chi_pi>` rồi mở [Dashboard](http://127.0.0.1:8501). Không mở trực tiếp cổng ra Internet. Dashboard còn tài khoản mẫu và chế độ xem ảnh cho khách.

### Nhánh A cho thiết bị biên

Dùng `.venv/bin/python deploy/pi4/run_pi4.py demo --fixed-640` cho một lượt `video test.mp4`, ROI B, toàn khung, xác minh ROI, bỏ 11 khung và giữ 640 px. Với camera dùng `monitor --fixed-640 --camera-file /đường/dẫn/camera.json`. Với Dashboard dùng `dashboard --fixed-640`. Trình phát giới hạn cỡ chính ở 640 px. Các phép chấm GT14 dùng cấu hình nghiên cứu riêng. Khi vận hành, không chạy thêm đánh giá GT14 trên Pi.

Cờ này chỉ áp dụng cho tiến trình nhận cờ. Hai dịch vụ mặc định chưa dùng cờ. Để chọn A cho dịch vụ, dùng `systemctl edit` cho từng unit, đặt mục `[Service]`, một dòng `ExecStart=` trống rồi lặp lại dòng `ExecStart` hiện có từ `systemctl cat` với ` --fixed-640` ở cuối. Khởi động lại dịch vụ sau khi kiểm tra cấu hình. Tệp YAML và gói đo gốc được giữ nguyên.

Phép đo `pi4_scales_v2` trên bản 7be2731 ghi nhận trung vị bốn P95 xử lý của A là 303,670 ms và của B là 593,359 ms. Một lượt demo không thay thế tám lượt ABBAABBA và chưa kiểm tra độ trễ camera đến Web.

### Thử riêng cấu hình cắt ROI của mục 16

Nếu có clip AI 01 và tệp ROI tương ứng, có thể thử lệnh dưới đây từ thư mục gốc. Đổi đường dẫn DB và thư mục ảnh khi cần một phiên độc lập.

```bash
.venv/bin/python main.py --mode monitor --headless --edge-roi --source data/videos/gemini_generated_video_144e1ad8.mp4 --config configs/roi_gemini_generated_video_144e1ad8.json --db artifacts/pi4/edge_roi.db --evidence-dir artifacts/pi4/edge_roi_ev
```

Cờ này dành cho `main.py --mode monitor`. Nó dùng ONNX, lấy `performance.pi4_frame_skip` từ YAML và từ chối chạy nếu thiếu độ phân giải tham chiếu, dùng ROI dự phòng hoặc không cắt được ảnh. Kiểm tra đa giác đúng cảnh trước khi bật. Lệnh không thay đổi cấu hình dịch vụ systemd hoặc Dashboard. [ĐÃ XÁC MINH TRONG CODE: main.py:66–91,145–171,627–628]

[Kết quả mục 16](../../docs/reports/muc_16/bao_cao.md) đo trên Windows với i5-10300H. Cần đo riêng tốc độ suy luận, RAM, nhiệt độ và throttling trên bo thật. [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]

## 3. Đo và xuất báo cáo

```bash
# Đọc tối đa 240 khung cho từng cấu hình, chạy hết tốc độ xử lý
.venv/bin/python deploy/pi4/benchmark_pi4.py --max-frames 240

# Đo theo nhịp phát. Khi hết tệp, tiếp tục cùng cảnh trong 300 giây thực
.venv/bin/python deploy/pi4/benchmark_pi4.py --duration-seconds 300 --profile pi4

# Tùy chọn tạo tệp 5 phút để chuyển sang máy khác
.venv/bin/python deploy/pi4/prepare_loop.py --minutes 5
.venv/bin/python deploy/pi4/benchmark_pi4.py --video artifacts/pi4/08_mo_phong_5min.mp4 --duration-seconds 300 --profile pi4
```

- `--max-frames 0` đọc hết tệp một lần. Chỉ chọn một trong hai giới hạn số khung hoặc thời lượng. `--duration-seconds` mặc định chạy cấu hình `pi4`. Với `--profile all`, thời lượng áp dụng riêng cho từng cấu hình.
- `standard`, `pi4`, `highres` lần lượt dùng kích thước và mức bỏ khung chung, mức bỏ khung Pi, kích thước xác nhận cùng mức bỏ khung Pi từ YAML. Với nguồn 24 FPS, skip 11 tương ứng 2 lượt AI mỗi giây video. Xem `sizes_used` để biết số lượt ở từng kích thước suy luận. So sánh `actual_infer_hz` với `target_infer_hz` để biết nhịp suy luận thực tế và mục tiêu. [ĐÃ XÁC MINH TRONG CODE: deploy/pi4/benchmark_pi4.py:39–66,149–155]
- `prepare_loop.py` dùng FFmpeg sao chép luồng video, bỏ âm thanh, kiểm tra bằng cách giải mã toàn bộ tệp. Hỗ trợ 5–10 phút. Tệp 5 phút từ clip mẫu khoảng 198 MB. Tạo tệp ngoài `data/videos` để không làm tăng số clip dùng đánh giá. Giữ ROI tương ứng khi đổi nguồn bằng `--video` và `--roi`.
- Báo cáo tự ghi vào `artifacts/pi4/<nhãn>/<thời điểm>/` hoặc thư mục mới truyền qua `--out-dir`. Hai tệp là `pi4_hardware_benchmark.json` và `BAO_CAO_DO_PHAN_CUNG_PI4.md`. Lưu cả cặp. Chương trình từ chối dùng lại thư mục có báo cáo cùng tên.
- Nhãn `MEASURED_ON_PI4` cần thông tin thiết bị Pi 4 Model B từ device tree, Linux ARM64 và Python 64 bit. Các máy khác mang nhãn `DRY_RUN_NON_PI4_HOST`. Đây là nhận diện môi trường, chưa có xác thực phần cứng bằng chữ ký số.
- Xem `samples` để đối chiếu CPU toàn máy, RSS tiến trình, nhiệt độ SoC và cờ [get_throttled](https://www.raspberrypi.com/documentation/computers/os.html) lúc đầu, khoảng 5 giây một lần và cuối lượt. Thiếu quyền, thiếu lệnh hoặc không có cảm biến sẽ cho `null` khi không đọc được. Không diễn giải giá trị thiếu thành nhiệt độ 0 hay “không throttling”.
- `meets_file_rate` chỉ đánh giá theo kịp tệp với FPS giải mã, Hz thực và p95. Đọc thêm `save_failures`, `verified_records` và `decoded_images`. Có lỗi lưu sẽ trả mã thoát khác 0. Bài đo dùng thư mục tạm, có thể nằm trên RAM tùy hệ điều hành. Chưa đại diện cho độ trễ RTSP, tuổi khung trực tiếp hoặc độ bền thẻ nhớ.

## 4. Dịch vụ systemd cho nguồn trực tiếp

Vẽ ROI trên ảnh hoặc clip hiệu chuẩn từ **đúng camera, đúng góc và khung ảnh**. Trên máy có giao diện, chạy `python src/roi_drawer.py anh_camera.png roi_anh.json` rồi lưu bằng phím S. Xuất một tệp mới bằng `python src/roi_drawer.py roi_anh.json roi_cong_01.json --export-live cong_01`. Chép tệp mới đến vị trí cấu hình trên Pi, dùng đường dẫn này trong `camera.json` và kiểm tra lại đa giác trên hình thực. Trình xuất giữ tệp gốc và từ chối ghi đè. Không dùng ROI của clip mẫu cho góc camera khác.

Khi có thiết bị, kiểm tra Monitor tối thiểu 15 phút, ngắt hình 10 giây rồi nối lại. Ghi lại tốc độ lấy mẫu thực, khả năng nối lại và số hồ sơ bị trùng. Đây là kịch bản cần nghiệm thu tại chỗ.

Chỉ dùng khi đã có camera và ROI riêng. Với video mô phỏng, dùng phần 2 hoặc 3. Chạy lệnh kiểm tra trên máy đã cài đặt và có `systemd-analyze`. Bước này không bật dịch vụ.

```bash
bash deploy/pi4/install_services.sh --check
```

Khi cần cài, chuẩn bị tệp JSON riêng bên ngoài dự án, chỉ cho tài khoản triển khai đọc. `source` là chuỗi địa chỉ RTSP, HTTP, HTTPS hoặc chỉ số webcam. `roi` là tệp có độ phân giải và đa giác đã hiệu chỉnh cho camera này. Ví dụ cấu trúc dưới đây dùng địa chỉ minh họa.

```json
{"source":"rtsp://camera.example/stream","roi":"configs/roi_camera_thuc.json"}
```

```bash
chmod 600 "$HOME/camera.json"
bash deploy/pi4/install_services.sh --install "$HOME/camera.json"
systemctl status surveillance-monitor.service surveillance-dashboard.service
journalctl -u surveillance-monitor.service -n 60
```

Trình cài ghi cấu hình riêng vào `/etc/datn20224083/camera.json` với quyền 0600. Monitor đọc qua [LoadCredential](https://man7.org/linux/man-pages/man5/systemd.exec.5.html). URL không được đưa vào ExecStart hay nội dung unit. Không dùng tham số truy vấn chứa bí mật vì log từ thư viện đọc luồng có thể ghi lại URL. Dịch vụ không cấp PIN chung.

Hai unit dùng `Restart=on-failure` và giới hạn 1536 MiB mỗi tiến trình. Cần chỉnh giới hạn sau khi đo trên thiết bị thật. Trạng thái active chưa chứng minh camera truyền hình hoặc hệ thống đã ghi hồ sơ. Kiểm tra nhật ký, hình ảnh và phiếu duyệt. Để ngừng và bỏ tự khởi động cả hai dịch vụ, dùng `sudo systemctl disable --now surveillance-monitor.service surveillance-dashboard.service`.
