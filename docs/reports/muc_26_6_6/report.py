"""Rebuild the numerical tables from measured CSVs."""
from summarize_cpu import D, M, csvrows
from chart import name

def f(x,n=2):
    return f"{float(x):.{n}f}".replace(".",",")
def pair(row,key):
    return f(row[key+"_ms_p50"])+" / "+f(row[key+"_ms_p95"])
def report():
    imgs=csvrows(D/"detector.csv")
    videos=csvrows(D/"pipeline.csv")
    runs=csvrows(D/"pipeline_trials.csv")
    total=sum(int(v["records"]) for v in videos)
    lines=[f"""# 26.6.6 · Hiệu năng bốn mô hình YOLO nhóm B trên CPU máy tính

{(D/"conclusion.md").read_text("utf8").strip()}

[Độ trễ detector](detector.csv) · [Từng vòng ảnh](detector_trials.csv) · [Pipeline](pipeline.csv) · [Từng lượt video](pipeline_trials.csv) · [Đầu vào và môi trường](raw/inputs.json)

## 1. Độ trễ phát hiện trên ảnh

Đơn vị ms/ảnh. Mỗi cặp số lần lượt là P50 và P95. P50 là trung vị. P95 là mốc mà khoảng 95% số lần đo không vượt quá. Tổng được đo trên từng ảnh rồi mới lấy phân vị. Không cộng các phân vị thành phần.

| Mô hình | Cỡ | Chuẩn bị | ONNX | Hậu xử lý | Tổng | Ảnh/s |
|---|---:|---:|---:|---:|---:|---:|"""]
    for r in imgs:
        lines.append(f'| {name(r["run"])} | {r["size"]} | {pair(r,"pre")} | {pair(r,"onnx")} | {pair(r,"post")} | {pair(r,"total")} | {f(r["detector_fps"])} |')
    lines.append("""
![Biểu đồ độ trễ phát hiện trên CPU](latency.svg)

### Tài nguyên và độ chính xác trên validation

| Mô hình | Cỡ | ONNX (MiB) | CPU tiến trình (%) | RSS cao nhất (MiB) | mAP50–95 (%) | Biển nhỏ đúng / 89 |
|---|---:|---:|---:|---:|---:|---:|""")
    for r in imgs:
        lines.append(f'| {name(r["run"])} | {r["size"]} | {f(r["onnx_mib"])} | {f(r["cpu_pc"],1)} | {f(r["rss_max_mib"],1)} | {f(r["ap_pct"])} | {r["small_tp"]}/89 |')
    lines.append(f"""
Độ chính xác lấy từ [bảng ONNX CPU mục 26.6.3](../muc_26_6_3/ket_qua_B_20261222/onnx_cpu.csv) của cùng bốn lượt B. Không chạy chấm lại nhãn để đo tốc độ. Các chênh lệch nhỏ cần được đọc cùng [khoảng tin cậy mục 26.6.4](../muc_26_6_4/README.md). Nhóm biển nhỏ có cạnh ngắn quy về cỡ 640 dưới 16 px. Mẫu số được giữ nguyên giữa hai cỡ.

## 2. Pipeline video trên máy tính

Phát tệp videotesst2.mp4 ở tốc độ tối đa, toàn khung và cắt ROI đệm 8%. Mỗi cấu hình chạy 3 tiến trình độc lập, mỗi lượt 240 khung, 24 FPS nguồn, skip 11. Mỗi lượt có 20 bước AI. Cột 640/960 đếm cả 60 bước trong 3 lượt. Mốc đầu là trung vị của 3 lần xử lý AI đầu tiên. P50 và P95 tính trên 57 bước còn lại. Cột P95 xấu nhất lấy giá trị lớn nhất trong ba P95 từng lượt. Phân vị được nội suy tuyến tính. Với 19 mẫu, P95 nằm giữa giá trị cao thứ hai và cao nhất, với trọng số 10% cho giá trị cao nhất. Vì vậy P95 tính lại trên 57 mẫu có thể lớn hơn cả ba P95 từng lượt.

| Chế độ | Mô hình | 640/960 | Đầu (ms) | P50 (ms) | P95 (ms) | P95 xấu nhất (ms) | Bước AI/s | Khung nguồn/s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|""")
    def mode(r):
        return "Toàn khung" if r["mode"]=="full" else "Cắt ROI"
    for r in videos:
        values=" | ".join(f(r[k]) for k in ("first_median_ms","p50_ms","p95_ms","worst_trial_p95_ms","ai_hz","source_fps"))
        lines.append(f'| {mode(r)} | {name(r["run"])} | {r["at640"]}/{r["at960"]} | {values} |')
    lines.append("""
| Chế độ | Mô hình | CPU tiến trình (%) | Giây CPU/clip | RSS cao nhất (MiB) | Hồ sơ 3 lượt | TP / FP / FN trên 6 clip | F1 trên 6 clip (%) |
|---|---|---:|---:|---:|---:|---:|""")
    for r in videos:
        lines.append(f'| {mode(r)} | {name(r["run"])} | {f(r["cpu_pc"],1)} | {f(r["cpu_s_per_clip"])} | {f(r["rss_max_mib"],1)} | {r["records"]} | {r["gt6_tp"]} / {r["gt6_fp"]} / {r["gt6_fn"]} | {f(r["gt6_f1_pct"])} |')
    lines.append(f"""
- 24 lượt phát cùng video, tổng cộng {total} hồ sơ thử nghiệm và {3*total} tệp ảnh được kiểm tra sau khi dừng đồng hồ. [Đối chiếu theo ID](handoff.csv) ghi nhận {sum(int(r['duplicate']) for r in runs)} lần chặn trùng. Tổng số lần ghi lỗi là {sum(int(r["failures"]) for r in runs)}. Mỗi lượt dùng SQLite WAL và thư mục minh chứng tạm biệt lập. Giây CPU/clip cộng thời gian dùng CPU của tất cả luồng rồi lấy trung bình trên 3 lượt. Cấu hình có % CPU cao hơn vẫn có thể tiêu tốn ít giây CPU hơn nếu xử lý xong sớm. Các hồ sơ này lặp theo lần chạy, không đại diện cho số sự kiện độc lập.
- Cả ba lượt YOLOv8n toàn khung đều có 5 cảnh báo và 4 hồ sơ mới. [Nhật ký](raw/events.txt) ghi nhận chặn ID 5 tại tầng lưu, trùng với ID bị chấm FP trên clip này ở mục 26.6.5. Giữ nguyên điểm F1 của tầng cảnh báo.
- TP, FP, FN và F1 lấy từ [6 video phát triển mục 26.6.5](../muc_26_6_5/README.md). Độ trễ và tài nguyên chỉ đo trên một clip chuẩn của [giao thức 26.3](../muc_26_3/README.md). Số lần ghi ảnh và kích thước đầu vào có thể khác nhau theo mô hình. So sánh tốc độ detector thuần ở bảng 1.
- Bước AI gồm tracker, ByteTrack, vẽ lớp ROI, kiểm tra không gian, xác minh thời gian và ghi hồ sơ nếu có. Thời gian giải mã khung nằm trong thông lượng toàn lượt. Không tính thời gian tạo đối tượng trước vòng đọc, truy vấn kiểm tra sau vòng đọc, mạng RTSP, web hoặc trình duyệt.
- Khung nguồn/s bằng tổng 720 khung chia tổng thời gian 3 vòng, gồm cả khởi động trong vòng đọc. Bước AI/s bằng 60 chia cùng thời gian. File chạy không giới hạn nhịp nên đây là thông lượng xử lý tệp. Với skip 11 và nguồn phát đúng 24 FPS, hệ thống chỉ yêu cầu 2 bước AI mỗi giây video.

## 3. Điều kiện đo và giới hạn

- {M["cpu"]}, {M["cores"]} nhân, {M["logical"]} luồng logic, RAM hệ thống {f(M["ram_bytes"]/2**30)} GiB, {M["platform"]}. Python {M["python"]}, ONNX Runtime {M["packages"]["onnxruntime"]}, Ultralytics {M["packages"]["ultralytics"]}. CPUExecutionProvider, batch 1, 4 luồng nội bộ ONNX và 1 luồng liên toán tử. Đặt OpenCV và PyTorch một luồng khi khởi tạo phép đo.
- Đã đối chiếu SHA-256 của ảnh valid với manifest v14_final và 4 tệp ONNX với mục 26.6.5. Chạy tuần tự, một tiến trình riêng cho mỗi tổ hợp mô hình và cỡ ảnh. Thứ tự ở 960 đảo ngược so với 640. Với mỗi tổ hợp, làm nóng 20 ảnh rồi đo 3 vòng × 137 ảnh theo thứ tự tên. Tổng 3.288 mẫu sau làm nóng. Từng dòng samples trong raw có cùng thứ tự với danh sách images ở raw/inputs.json.
- Dùng [letterbox và decode của 26.4](../muc_26_4/scoring26.py), đầu vào ảnh vuông FP32, ngưỡng điểm 0,001, tối đa 300 dự đoán. Ba đầu ra thông thường dùng NMS IoU 0,5. YOLO26n dùng đầu end-to-end. Tốc độ ảnh/s là nghịch đảo thời gian trung bình từ chuẩn bị đến hết hậu xử lý, loại thời gian đọc và giải mã ảnh. Với video này, đầu vào toàn khung ở cỡ 640 là 384 × 640, cắt ROI là 448 × 640 (cao × rộng). Tương ứng ở 960 là 544 × 960 và 640 × 960. Vì tỷ lệ khung thay đổi, cắt ROI không mặc nhiên giảm số pixel cần xử lý.
- CPU tiến trình = 100 × thời gian CPU tiến trình / (thời gian thực × {M["logical"]}). Mẫu số là toàn bộ năng lực luồng logic của máy. CPU tính trên toàn vòng gồm đọc dữ liệu. RSS là bộ nhớ tiến trình gồm thư viện, bộ đệm và mô hình, lấy mẫu sau từng ảnh hoặc bước AI. Đỉnh giữa hai lần lấy mẫu có thể cao hơn. 1 MiB = 1.048.576 byte.
- Kết quả chỉ có giá trị trên máy tính này, không kiểm soát nhiệt độ và các tiến trình nền. Chưa đo Raspberry Pi 4 ARM64, chưa nghiệm thu 3 × 1.800 giây theo nhịp video, chưa đo throttling hoặc tăng trưởng RAM dài hạn. Không suy ra FPS Pi 4 từ CPU máy tính. Chưa mở tập test và chưa thay đổi trọng số chính thức.

## 4. Đối chứng

Từ thư mục gốc, lệnh sau kiểm tra 32 bản ghi, tính lại các chỉ số thời gian và tài nguyên bằng NumPy, kiểm tra các bảng, liên kết và SHA-256. Không cần chạy lại suy luận.

```powershell
.venv-demo/Scripts/python.exe -B -X utf8 docs/reports/muc_26_6_6/verify.py
```

Để tái lập, dùng bản sao dự án có đủ dữ liệu và thư mục raw mới trống. Chạy [bench.py](bench.py) rồi [video.py](video.py) lần lượt. Chuyển hướng đầu ra UTF-8 của video.py vào artifacts/runs/bench_26_6_6/video.log để đối chiếu ID. Hai chương trình tái sử dụng bản ghi có sẵn cùng mã đầu vào để phục hồi khi bị gián đoạn. Nếu chạy tiếp, giữ các dòng nhật ký của những lượt đã hoàn thành và nối thêm các lượt còn lại. Cần môi trường CPU của dự án, pycocotools và các thư viện trong [tệp thông số](raw/inputs.json). [Benchmark video](../../../deploy/pi4/benchmark_pi4.py) được gọi trực tiếp với model từng lượt, không sửa tệp cấu hình. Tạo bảng bằng [summarize_cpu.py](summarize_cpu.py), sau đó [chart.py](chart.py) và [report.py](report.py). Đánh giá lại nội dung conclusion.md theo kết quả mới trước khi xuất báo cáo và lập bảng mã băm bằng verify.py --seal.
""")
    return "\n".join(lines)
if __name__=="__main__":
    (D/"README.md").write_text(report(),"utf8")
