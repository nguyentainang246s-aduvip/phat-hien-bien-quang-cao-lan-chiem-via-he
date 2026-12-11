# Hướng Dẫn Triển Khai Thiết Bị Biên — Raspberry Pi 4 (ARM64 24/7)

Tài liệu này cung cấp quy trình cài đặt, đo kiểm hiệu năng thực tế và vận hành tự động 24/7 cho hệ thống **DATN20224083 (YOLO26n End-to-End ONNX + ByteTrack + YuNet + SQLite WAL)** trên **Raspberry Pi 4 Model B (RAM 4GB hoặc 8GB)**.

---

## 1. Yêu cầu Phần cứng & Hệ điều hành

| Hạng mục | Yêu cầu khuyến nghị |
| :--- | :--- |
| **Bo mạch** | Raspberry Pi 4 Model B (4GB / 8GB RAM; 2GB chạy được với `MemoryMax=1536M`) |
| **Hệ điều hành** | **Raspberry Pi OS (64-bit / `aarch64`)** — Bookworm hoặc mới hơn *(Bắt buộc 64-bit để có wheel `onnxruntime` ARM64 NEON)* |
| **Nguồn & Tản nhiệt** | Nguồn chuẩn **5V – 3A (USB-C)** + tản nhiệt nhôm/quạt nhỏ (tránh `throttled` khi chạy liên tục) |
| **Thẻ nhớ** | microSD Class 10 / A2 tối thiểu 32 GB |

---

## 2. Cài đặt Tự động Trong 2 Lệnh

SSH vào Raspberry Pi 4 rồi chạy:

```bash
# 1. Tải mã nguồn mới nhất từ GitHub
git clone https://github.com/nguyentainang246s-aduvip/phat-hien-bien-quang-cao-lan-chiem-via-he.git
cd phat-hien-bien-quang-cao-lan-chiem-via-he

# 2. Cài đặt môi trường ARM64 (.venv + opencv-headless + onnxruntime + YuNet check)
bash deploy/pi4/setup_pi4.sh
```

---

## 3. Đo Kiểm Hiệu Năng Thật Trên Raspberry Pi 4 (Lấy Số Liệu Đưa Vào Báo Cáo)

Chạy script đo tự động 3 cấu hình Edge (`640px skip=2`, `640px skip=11`, `960px skip=11`) — tự ghi nhận **FPS hiệu dụng, độ trễ AI (mean/p50/p95 ms), CPU%, RAM RSS (MB), nhiệt độ SoC (`vcgencmd measure_temp`) và cờ sụt áp (`vcgencmd get_throttled`)**:

```bash
.venv/bin/python deploy/pi4/benchmark_pi4.py
```

Kết quả được xuất tự động vào:
- `artifacts/evaluation/pi4_hardware_benchmark.json`
- `docs/reports/BAO_CAO_DO_PHAN_CUNG_PI4.md` *(tự động gắn nhãn `[MEASURED_ON_PI4]` khi chạy trên Pi 4 thật)*

> **Gợi ý tối ưu thêm (tùy chọn):** Theo tài liệu Ultralytics, định dạng **NCNN** thường cho độ trễ thấp hơn trên CPU ARM64 Cortex-A72. Sau khi chạy ONNX, bạn có thể bỏ dấu `#` ở dòng `ncnn` trong `deploy/pi4/requirements-pi4.txt`, xuất mô hình bằng `yolo export model=models/best.pt format=ncnn imgsz=640` và đối sánh trực tiếp với `models/best.onnx`.

---

## 4. Vận Hành Tự Động 24/7 Với `systemd` (Tự Khởi Động Lại Khi Mất Điện / Rớt Mạng)

Hệ thống đã tích hợp sẵn **Exponential Backoff Auto-Reconnect** (`src/camera/stream_reader.py`) và **24/7 Garbage Collection** (`src/tracking/tracker.py`). Cài đặt 2 dịch vụ nền (`surveillance-monitor` + `surveillance-dashboard`):

```bash
# Chạy với video kiểm thử có sẵn:
bash deploy/pi4/install_services.sh

# Hoặc chạy với luồng camera CCTV RTSP thực tế:
bash deploy/pi4/install_services.sh "rtsp://admin:pass@192.168.1.10:554/stream1" "configs/roi_cam1.json"
```

### Lệnh quản trị nhanh
```bash
# Theo dõi nhật ký trực tiếp:
journalctl -u surveillance-monitor -f
journalctl -u surveillance-dashboard -f

# Kiểm tra trạng thái & nhiệt độ SoC:
sudo systemctl status surveillance-monitor surveillance-dashboard
vcgencmd measure_temp && vcgencmd get_throttled
```

---

## 5. Xem Web Dashboard Từ Laptop Qua Mạng LAN (An Toàn Qua SSH Tunnel)

Vì Web Dashboard chủ đích chỉ bind tại `127.0.0.1:8501` kèm kiểm tra Host/Origin và mã PIN cán bộ (`DASHBOARD_OFFICER_PIN=TTDT-2026` trong service), cách an toàn nhất để truy cập từ laptop trong mạng LAN là dùng **SSH Port Forwarding** (mã hóa toàn bộ kết nối):

```powershell
# Chạy trên PowerShell của Laptop Windows:
ssh -L 8501:127.0.0.1:8501 pi@<IP_CUA_RASPBERRY_PI_4>
```

Sau đó mở trình duyệt trên Laptop tại **`http://127.0.0.1:8501`** để xem hồ sơ vi phạm, kiểm chứng `SHA-256`, đối chiếu ảnh gốc `raw/` và duyệt/bác bỏ hồ sơ từ xa.
