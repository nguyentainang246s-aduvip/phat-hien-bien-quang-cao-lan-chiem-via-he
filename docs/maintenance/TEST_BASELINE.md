# Mục 21.5 · Biên bản kiểm chứng 25cf84c

## Lần kiểm tra sau sửa 21.6.7

[ĐÃ XÁC MINH TRONG CODE: pytest.ini:1-9, scripts/check_m18.py:13-51, docs/reports/muc_18/snapshot.py:100-110] Chạy lệnh phù hợp từ thư mục gốc. Hai phép kiểm độc lập.

| Mục đích | Lệnh PowerShell |
|---|---|
| Hồi quy bản phát triển, gồm `tests/` và mục 14–17 | `.\.venv-demo\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --tb=short` |
| Kiểm ZIP M18 gốc lưu ngoài Git | `.\.venv-demo\Scripts\python.exe -B -X utf8 scripts/check_m18.py` |

[SỐ LIỆU THỰC NGHIỆM: [đối chiếu 21.6.7](evidence/21_6_7_release.json)] Bản phát triển đạt **606 ca và 4 kiểm tra con trong 119,41 giây**. Trong đó có 10 ca mới dùng gói nhỏ tạm thời, gồm một gói hợp lệ và chín trường hợp thiếu gói hoặc sai dữ liệu. Kiểm riêng ZIP gốc đạt 106 tệp, trong đó có 13 video. Lệnh đọc `artifacts/releases/DATN20224083_v2.0_M18.zip` hoặc nhận `--zip` kèm đường dẫn. Nếu thiếu ZIP hoặc sai đối chiếu, lệnh trả mã 1.

### Thử đóng gói lại M18 trên đúng nguồn

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_18/test_release.py:18-22, docs/reports/muc_18/snapshot.py:28-55] Ca lịch sử đối chiếu cả mã nguồn với mốc mục 17. Chạy trên bản phát triển từng gây sai lệch ở `src/tracking/verifier.py`. Để tái hiện cần có commit dưới đây trong lịch sử Git và môi trường demo đã cài pytest. Khối lệnh lấy riêng các tệp cần thiết từ commit đó, chạy trong thư mục tạm và tự dọn khi kết thúc.

```powershell
@'
import subprocess, sys, tempfile, zipfile
from pathlib import Path

commit = "9c931ce11d308bf1c7d57664b5637e8dd57f5777"
paths = """
.gitattributes pytest.ini requirements.txt main.py data/videos models src configs
deploy/pi4 scripts/check_video_catalog.py docs/reports/muc_18
docs/reports/muc_17/clips/monitor.json docs/reports/muc_17/preset/monitor.json
docs/reports/muc_13_5/references.json docs/reports/muc_13_4/anchors.json
docs/reports/muc_13_6/canh_bao.csv
""".split()

with tempfile.TemporaryDirectory(prefix="datn-m18-") as tmp:
    root = Path(tmp) / "source"
    archive = Path(tmp) / "git.zip"
    out = Path(tmp) / "trial"
    subprocess.run(["git", "archive", "--format=zip", "-0", "--output",
                    str(archive), commit, "--", *paths], check=True)
    with zipfile.ZipFile(archive) as z:
        z.extractall(root)
    doc = root / "docs/reports/muc_18"
    python = [sys.executable, "-B"]
    subprocess.run([*python, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                    "--tb=short", str(doc / "test_release.py")], cwd=root, check=True)
    for action in ("stage", "seal"):
        subprocess.run([*python, str(doc / "snapshot.py"), action, "--out", str(out)],
                       cwd=root, check=True)
    if (out / "manifest.json").read_bytes() != (doc / "manifest.json").read_bytes():
        sys.exit("Manifest mismatch")
    print("OK: M18 manifest")
'@ | & .\.venv-demo\Scripts\python.exe -B -X utf8 -
```

[SỐ LIỆU THỰC NGHIỆM: [lần chạy trên nguồn 9c931ce](evidence/21_6_7_release.json)] 10/10 ca lịch sử đạt riêng. Bước `stage` thu 88 tệp, bước `seal` tạo gói có `manifest.json` trùng từng byte với bản chốt. SHA-256 của ZIP thử khác ZIP gốc. Giữ nguyên ZIP gốc và các tham chiếu phát hành.

[GIỚI HẠN PHẠM VI ĐỒ ÁN] Lần này dùng lại kết quả lịch sử để thử đóng gói. Muốn đo lại video và thử tải cần bản sao đầy đủ của commit trên và [quy trình M18](../reports/muc_18/tai_lap.md).

## Lần kiểm tra sau sửa 21.6.6

[ĐÃ XÁC MINH TRONG CODE: main.py:526-543,627-630, src/evaluation/benchmark.py:49-60,287-289,398-402,481-514] Benchmark chỉ nhận giới hạn nguyên dương, mặc định 100 khi bỏ qua cờ. Ba khung dùng để khởi động không tính vào mẫu đo. Khi không có mẫu sau khởi động, vòng đo báo lỗi cho cả tệp và camera. Trước khi xuất Markdown, số khung đánh giá, số khung đã xử lý và số lần suy luận phải cùng dương và bằng nhau vì benchmark chạy AI mỗi khung.

[SỐ LIỆU THỰC NGHIỆM: phiên 21.6.6 trên Windows, tests/test_benchmark.py:23-44,92-107, tests/test_video_time.py:401-413, tests/test_launch_demo.py:160-197] Trước sửa đã tái hiện lỗi giới hạn, lỗi sau khởi động, lỗi xuất tệp và va chạm tên. Sau sửa, nhóm liên quan đạt 119 ca và 4 kiểm tra con trong 22,47 giây. Bộ chính đạt **596 ca và 4 kiểm tra con trong 120,60 giây**, bao gồm nhóm trên. Hai nguồn hết mẫu sau khởi động dùng bộ đọc giả lập và đều được giải phóng.

```powershell
.\.venv-demo\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --tb=short tests/test_benchmark.py tests/test_video_time.py tests/test_launch_demo.py tests/test_live_stream.py
.\.venv-demo\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --tb=short tests/ docs/reports/muc_14/test_stage14.py docs/reports/muc_15/test_soak.py docs/reports/muc_16/test_edge_eval.py docs/reports/muc_17/test_stage17.py
```

[SỐ LIỆU THỰC NGHIỆM: [21_6_6_benchmark.json](evidence/21_6_6_benchmark.json)] Chạy hai chương trình trên bản sao của dự án. Dùng `video test.mp4`, `configs/roi_video_test.json` và ONNX CPU. Ca lỗi giải mã dùng MP4 hỏng có ROI gắn đúng SHA-256. Trước mỗi lần gọi, tạo tệp đích chứa dữ liệu đối chứng. Mỗi dòng sau được kiểm tra ở cả `main.py --mode benchmark` và `src/evaluation/benchmark.py`.

| Đầu vào | Mã thoát | Kết quả ở đường dẫn báo cáo |
|---|---:|---|
| Giới hạn −1 | 2 | Giữ nguyên |
| Giới hạn 0 | 2 | Giữ nguyên |
| Video không đọc được | 1 | Giữ nguyên |
| Giới hạn 1 | 0 | 1 khung, 1 lượt AI |
| Bỏ qua giới hạn | 0 | 100 khung, 100 lượt AI |

[SỐ LIỆU THỰC NGHIỆM: evidence/21_6_6_benchmark.json, scripts/launch_demo.py:105-142] Trên Windows, chạy đồng thời hai tiến trình gọi `run_mode("benchmark")`, cố định đồng hồ ở cùng thời điểm và tạo sẵn tệp gốc. Cả hai báo cáo mới có 100 khung, hậu tố lần lượt là `_1.md` và `_2.md`. Tệp cũ còn nguyên nội dung. Không còn thư mục tạm. Mã băm trong JSON là của báo cáo thử trên bản sao tạm.

[GIỚI HẠN PHẠM VI ĐỒ ÁN] Chỉ menu tự cấp tên mới. Khi đo thành công, hai lệnh trực tiếp vẫn ghi vào đường dẫn người dùng chọn. Không thay đổi Monitor hay bộ đo riêng của Pi 4. Chưa thử trên Pi 4 hoặc camera thực địa.

## Lần kiểm tra sau sửa 21.6.5

[ĐÃ XÁC MINH TRONG CODE: scripts/launch_demo.py:33-81,89-103,120-138,158-166, main.py:339-347, src/tracking/tracker.py:330-333, src/roi/geometry.py:45-66] Menu giải mã khung đầu tiên, co giãn ROI theo kích thước thực, gọi cùng hàm `inference_crop` với độ đệm trong YAML. Chỉ Monitor của menu bắt buộc cắt. Khi không cắt được, `--check` trả mã 1. Lựa chọn 1 và 3 quay lại menu trước khi tạo thư mục demo hoặc chạy Monitor. Lựa chọn 4 vẫn cho sửa vùng.

[SỐ LIỆU THỰC NGHIỆM: phiên 21.6.5 trên Windows, tests/test_launch_demo.py:58-135] Cả 6 ca mới đều thất bại trước sửa và đạt sau sửa. Phạm vi gồm vùng toàn cảnh, đệm kín ảnh, nhiều vùng ở góc đối diện, đổi độ đệm và co giãn, lỗi đọc khung đầu, kiểm tra lại sau khi sửa. Nhóm menu và ROI đạt **94 ca trong 43,04 giây**, nằm trong bộ chính **581 passed trong 119,70 giây**. Lệnh `--check` trên dự án trả 0, dùng bản ROI gốc của cảnh 01, khung nguồn 1280 × 720, vùng cắt 717 × 717, đệm 8% mỗi bên.

```powershell
.\.venv-demo\Scripts\python.exe -B -X utf8 scripts/launch_demo.py --check
.\.venv-demo\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --tb=short tests/test_launch_demo.py tests/test_roi_source.py tests/test_roi_crop.py
.\.venv-demo\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --tb=short tests/ docs/reports/muc_14/test_stage14.py docs/reports/muc_15/test_soak.py docs/reports/muc_16/test_edge_eval.py docs/reports/muc_17/test_stage17.py
```

[SỐ LIỆU THỰC NGHIỆM: [21_6_5_crop.json](evidence/21_6_5_crop.json)] Trên bản sao tạo bằng `check_modes.stage`, lưu lần lượt vùng từ (60,45) đến (1220,680) và vùng toàn khung. Thử Enter và 3 qua `menu()` với từng vùng. Cả hai trường hợp đều báo đúng tệp, không đổi nội dung vùng và không tạo thư mục demo. Kiểm tra đầu vào Dashboard và ROI Studio đạt. Sau đó dùng máy chủ thử `check_web.server` và Edge không giao diện để vẽ lại vùng 5 đỉnh. Lưu trả HTTP 200, tải lại khớp, không có lỗi JavaScript. Gọi `run_mode("monitor", headless=True)` với vùng mới. Monitor ONNX CPU, skip 11, cắt 718 × 718, trả 0, lưu 4 hồ sơ. Đối chiếu SHA-256 đạt 12/12 ảnh. Bản ROI đối chứng không đổi.

[GIỚI HẠN PHẠM VI ĐỒ ÁN] Kiểm tra trước chỉ xác nhận hình học trên khung đầu cảnh 01. Không xác định vỉa hè vẽ đúng thực địa, không kiểm tra toàn bộ video và không thay thế kiểm tra khi chạy Monitor. Kích thước vùng cắt tính theo pixel nguồn, độc lập với kích thước suy luận 640 và 960.

## Lần kiểm tra sau sửa 21.6.4

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/observations.py:3-8, src/evaluation/evaluate_videos.py:244-260,340-353,732-750, src/evaluation/scoring.py:47-68,81-95] Theo `observed_only_v1`, bộ đánh giá đếm hộp có ID dương, tách `is_coasted=True` trước khi chọn ảnh, tính thống kê, hình học và thời điểm đầu/cuối. Một ID chỉ có hộp tạm không được ghép nhãn. Giữ quy tắc phân loại cảnh báo `object_alert_v2`. Mỗi lượt là một hộp ở một lần suy luận. Một khung có thể có nhiều hộp.

[SỐ LIỆU THỰC NGHIỆM: phiên 21.6.4 trên Windows, tests/test_video_time.py:340-399] Bốn ca mới thất bại trước sửa và đạt sau sửa. Trước sửa, hai quan sát xen hai hộp tạm được tính thành bốn. ID chỉ có hộp tạm vẫn được tạo. Hai ca benchmark đếm thừa hai lượt mỗi ca. Bộ chính sau sửa **575 passed trong 116,23 giây**, gồm cả bốn ca mới.

```powershell
.\.venv-demo\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --tb=short tests/ docs/reports/muc_14/test_stage14.py docs/reports/muc_15/test_soak.py docs/reports/muc_16/test_edge_eval.py docs/reports/muc_17/test_stage17.py
.\.venv-demo\Scripts\python.exe -B docs/maintenance/check_21_6_4.py artifacts/evaluation/doi_chieu_21_6_4.json
```

[SỐ LIỆU THỰC NGHIỆM: [21_6_4_observations.json](evidence/21_6_4_observations.json)] [Công cụ đối chiếu](check_21_6_4.py) yêu cầu tên JSON chưa tồn tại. Chạy mỗi clip mô phỏng có nhãn một lần, ROI B, ONNX CPU, toàn khung, skip 2, không ghi ảnh. Từ cùng đầu ra bộ xác nhận, dựng lại lịch sử cũ gồm cả hộp tạm, giữ nguyên trạng thái track rồi ghép nhãn cho cả hai cách đếm. Đối chiếu với [mốc trước sửa](evidence/coasts.json).

| Clip | Lượt 640 / 960 | Quan sát | Hộp tạm | Track bị kéo dài theo cách cũ |
|---|---:|---:|---:|---|
| video_test | 77 / 3 | 430 | 17 | #13 từ khung 223 đến 229 |
| videotesst2 | 78 / 2 | 400 | 0 | Không có |
| video_test3 | 75 / 5 | 587 | 95 | #16 từ khung 112 đến 115 |
| Tổng | 230 / 10 | 1.417 | 112 | 2 track |

[SỐ LIỆU THỰC NGHIỆM: evidence/21_6_4_observations.json] Sáu track có hộp tạm. Trong 16 dòng nhãn và 2 cảnh báo dư, chỉ `V1_OBJ_4` thay đổi thống kê. Số lượt giảm từ 80 xuống 76, độ tin cậy trung bình từ 0,692 lên 0,723, IoU không gian từ 0,766 lên 0,771 và điểm ghép từ 1,201 lên 1,203. Cả 18 dòng giữ nguyên ID ghép, trạng thái và kết luận. Có 13 TP, 2 FP, 1 FN và 2 TN. Precision 86,67%, recall 92,86%, F1 89,66%.

[SỐ LIỆU THỰC NGHIỆM: phiên kiểm tra xuất báo cáo 21.6.4 trên Windows] Chạy riêng `run_full_evaluation` với đầu ra trong thư mục tạm. JSON, Markdown và nhật ký cùng ghi phiên bản quy tắc. Tổng lượt từng track khớp từng clip, ảnh đại diện tồn tại, ROI B có 18 dòng và F1 0,8966. Benchmark riêng trên 240 khung `video_test3` chạy AI mọi khung, có 1.715 lượt quan sát thỏa điều kiện không gian, loại 89 hộp tạm cũng thỏa điều kiện, ghi nhận 6 sự kiện mới. Không so trực tiếp 89 với 95 ở bảng vì khác nhịp suy luận và điều kiện lọc. Không suy ra tỷ lệ giảm báo sai từ hai số đếm.

[GIỚI HẠN PHẠM VI ĐỒ ÁN] F1 đo cảnh báo theo đối tượng trên ba clip do AI tạo. Lượt quan sát là hộp qua tracker, có thể đã làm mượt. Không dùng số lượt làm số biển, số khung hay số phát hiện đúng của YOLO. Không sửa các báo cáo lịch sử.

## Lần kiểm tra sau sửa 21.6.3

[ĐÃ TÁI HIỆN LỖI] Trước khi sửa, cùng hộp biển ở cùng vị trí tương đối đã sinh hai hồ sơ ở cả bốn phép đổi 720p ↔ 1080p và 720p ↔ 1440p. Hai vị trí tương đối khác nhau có cùng tọa độ pixel lại bị gộp. Hai bộ ghi tranh khóa ở hai độ phân giải cũng có thể cùng ghi.

[ĐÃ XÁC MINH TRONG CODE: src/database/db.py:256-301,343-390, src/incident.py:4-19] Hộp cũ được chiếu sang khung mới theo mỗi trục, ví dụ `x_mới = x_cũ × rộng_mới / rộng_cũ`. Lọc giao nhau trong SQL và tính IoU, độ lệch tâm cùng dùng tọa độ đã chiếu, không làm tròn trung gian. Chỉ lưu kích thước khung và tọa độ gốc. Khi thiếu kích thước, phép so cũ theo pixel vẫn áp dụng.

[ĐÃ XÁC MINH TRONG CODE: tests/test_evidence_delivery.py:215-337] Tăng 16 ca so với mốc 555. Kiểm tra đổi kích thước hai chiều, hai biển khác nhau, chặn trước khi mã hóa, trạng thái hồ sơ, ảnh bị mất, mở lại DB cũ, kích thước sai và hai bộ ghi tranh khóa. Mọi DB và ảnh kiểm thử được tạo trong thư mục tạm.

[SỐ LIỆU THỰC NGHIỆM: phiên 21.6.3 trên Windows] Bộ chính **571 passed trong 131,25 giây**. Nhóm con sau đạt **130 passed trong 25,18 giây**, đã nằm trong số 571.

```powershell
.\.venv-demo\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --tb=short tests/test_evidence_delivery.py tests/test_database.py tests/test_dashboard_review.py tests/test_relocation.py tests/test_pi4_deployment.py
```

[SỐ LIỆU THỰC NGHIỆM: [21_6_3_resolution.json](evidence/21_6_3_resolution.json)] Chạy Monitor qua 128 khung mô phỏng, 8 Hz theo đồng hồ nguồn, 32 khung mỗi đoạn. Hai biển ở (400,200,470,320) và (480,200,550,320) trên ảnh 1280×720. Đổi ID và báo gián đoạn tại mỗi lần đổi kích thước. Mô phỏng nguồn và đầu ra tracker, chạy thật ROI, bộ xét không gian, thời gian, JPEG và SQLite.

| Đoạn | Hồ sơ mới | Lượt chặn trùng | Tổng hồ sơ |
|---|---:|---:|---:|
| 1280×720 | 2 | 0 | 2 |
| 1920×1080 | 0 | 2 | 2 |
| 2560×1440 | 0 | 2 | 2 |
| 1280×720 | 0 | 2 | 2 |

[SỐ LIỆU THỰC NGHIỆM: [21_6_3_modes.json](evidence/21_6_3_modes.json)] Kiểm tra riêng bốn chế độ trên bản sao. Monitor 240 khung, 4 hồ sơ, 12 ảnh khớp. Benchmark đủ 100 khung. Dashboard và ROI Studio không ghi nhận lỗi JavaScript. Lưu ROI trả 200, tải lại được vùng 5 đỉnh.

[GIỚI HẠN PHẠM VI ĐỒ ÁN] Phép thử đổi kích thước kiểm chứng luồng ghi hồ sơ. Không đo khả năng phát hiện của YOLO khi camera thật đổi luồng, hiệu năng Pi 4, đổi góc máy, cắt ảnh hoặc thêm viền.

## Lần kiểm tra sau sửa 21.6.2

[ĐÃ TÁI HIỆN LỖI] Trước khi sửa, Web trả 200 ở cả hai ca cạnh tranh với OpenCV (tạo mới, sửa vùng có sẵn), rồi OpenCV ghi đè bản Web vừa nhận. Một Dashboard khác mở lại video giữa hai giao dịch còn có thể làm thao tác đang lưu trả 409 dù chưa ai sửa. Tiến trình dừng đột ngột để lại tệp tạm và lưu lại cùng tọa độ trong cùng giây có thể giữ nguyên phiên bản cũ.

[ĐÃ XÁC MINH TRONG CODE: tests/test_roi_source.py:350-504] Sáu ca mới dùng thư mục tạm. Hai ca Web và OpenCV kiểm tra cả JSON thắng, phản hồi 409, nhật ký và việc lưu tiếp sau khi tải lại. Các ca còn lại kiểm tra hai Dashboard, khóa bận khi lưu tệp khác, tiến trình con thoát ngay trước thay tệp và lưu hai lần trong cùng một giây. Chạy riêng bằng lệnh sau từ thư mục gốc.

```powershell
.\.venv-demo\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --tb=short tests/test_roi_source.py -k "concurrent_opencv or other_dashboard_cannot or busy_roi or crashed_writer or identical_drawer"
```

[SỐ LIỆU THỰC NGHIỆM: [21_6_2_concurrent.json](evidence/21_6_2_concurrent.json)] Khởi động hai tiến trình Dashboard và ROI trên hai cổng loopback, cùng bản sao cảnh 01 và SQLite tạm. Mỗi vòng hai bên mở cùng phiên bản, gửi hai đa giác khác nhau đồng thời. Cả 12 vòng đều cho một phản hồi 200, một phản hồi 409. Kiểm lại mã SHA-256 và tọa độ tệp khớp bên thành công sau mỗi vòng. Có 12 dòng ROI_SAVE, 0 ý định còn chờ, 0 tệp tạm và ROI đối chứng giữ nguyên.

[SỐ LIỆU THỰC NGHIỆM: [21_6_2_modes.json](evidence/21_6_2_modes.json)] Monitor xử lý 240 khung, lưu 4 hồ sơ, kiểm 12 ảnh. Benchmark xử lý 100 khung. Dashboard và ROI Studio chạy trên Edge. Lưu vùng 5 đỉnh trả 200 và nạp lại đúng. Sai quyền 403, phiên cũ 409, vùng tự cắt 400, 0 lỗi JavaScript.

[SỐ LIỆU THỰC NGHIỆM: phiên kiểm thử 21.6.2 trên Windows] Bộ chính lần đầu đạt 554 ca và lỗi một ca `tests/test_launch_demo.py::test_menu_individual_modes_and_reports`. Chạy lại nguyên lệnh, giữ nguyên mã và kiểm thử, **555 passed trong 110,46 giây**. Lần chạy lại không loại trừ lỗi trùng tên dưới đây.

[ĐÃ XÁC MINH TRONG CODE: scripts/launch_demo.py:73-76, tests/test_launch_demo.py:77-94] Tên báo cáo dựa vào đồng hồ. [ĐÃ TÁI HIỆN LỖI] Với đồng hồ cố định và tiến trình benchmark giả lập, hai lần gọi cùng dùng tên `benchmark_20261218_220009_087121.md`, chỉ còn nội dung lần hai. Chưa thấy va chạm khi chạy benchmark thực tế. Đã ghi lại cho mục 21.6.6, giữ nguyên launcher và ca kiểm thử này.

## Lần kiểm tra sau sửa 21.6.1

[ĐÃ TÁI HIỆN LỖI] Trên mã cũ, chặn ghi `ROI_SAVE` bằng trigger SQLite cho kết quả 500 sau khi tệp đã đổi. Bật `PRAGMA query_only=ON` vẫn làm thay tệp. Ngắt sau thay tệp rồi khởi động lại không khôi phục nhật ký.

[ĐÃ XÁC MINH TRONG CODE: tests/test_roi_source.py:203-326, tests/test_configuration.py:169-236] Năm ca mới kiểm tra ghi nhật ký thất bại, DB chỉ đọc, dừng trước và sau thay tệp, và trường hợp có phiên bản khác. Hai ca cấu hình dùng DB thật trong thư mục tạm thay cho đối tượng giả. Lỗi ghi đĩa, sai quyền, đa giác lỗi và phiên cũ vẫn được kiểm tra.

[SỐ LIỆU THỰC NGHIỆM: biên bản chạy 21.6.1 trên Windows] Chạy lại lệnh bộ chính bên dưới với mã đã sửa, **549 passed trong 95,70 giây**. Chạy riêng nhóm ROI, Dashboard, SQLite và cấu hình đạt **109 passed trong 22,33 giây**. Nhóm 109 đã nằm trong bộ chính. Không chạy lại các nhóm lịch sử mục 13 và 18.

[SỐ LIỆU THỰC NGHIỆM: [21_6_1_modes.json](evidence/21_6_1_modes.json)] Monitor xử lý 240 khung và lưu 4 hồ sơ. Kiểm tra 12 ảnh. Benchmark đủ 100 khung. Dashboard và ROI Studio chạy trên Edge, không ghi nhận lỗi JavaScript. Lưu bình thường trả 200, nạp lại 5 đỉnh. Sai vai trò 403, phiên cũ 409, đa giác tự cắt 400.

[SỐ LIỆU THỰC NGHIỆM: thử bổ sung trên Edge 159.0.4402.55 với SQLite tạm] Chặn riêng INSERT nhật ký ROI, lưu đa giác 5 đỉnh qua giao diện. Nhận 202, cảnh báo còn hiện sau tải lại, nút lưu bị khóa, tệp và phản hồi cùng phiên bản. Bỏ trigger rồi mở lại video trong cùng phiên máy chủ. Cảnh báo biến mất, nút lưu được bật, hàng chờ có 0 dòng và có đúng 1 ROI_SAVE. Không có lỗi JavaScript. Ca này được chạy riêng ngoài kịch bản bốn chế độ.

## Mốc trước sửa 21.5

[SỐ LIỆU THỰC NGHIỆM: biên bản lệnh dưới đây, evidence/benchmark.md] Windows 11 AMD64, Intel Core i5-10300H, RAM 15,8 GB, Python 3.12.10 của `.venv-demo`, ONNX Runtime 1.30.0 CPUExecutionProvider. Mô hình tải được với đầu vào `[batch,3,height,width]`, đầu ra `[batch,300,6]`. Kiểm tra môi trường demo 12 gói và test 13 gói đạt. Kiểm tra đầu vào menu đạt với vùng gốc.

| Lệnh hoặc nhóm | Kết quả đo mới |
|---|---|
| Bộ chính gồm tests và các mục 14–17 | 544 passed trong 72,90 giây |
| Mục 13.9–13.10 dùng .venv riêng | 15 passed trong 4,48 giây |
| Mục 18 trên cây nguồn hiện tại | 9 passed, 1 failed trong 0,90 giây. `test_thirteen_distinct_sources_and_restoration` dừng khi kiểm tra mã băm verifier của M17 |
| Kiểm tra độc lập bản lưu ZIP M18 | Mã băm ZIP và manifest trùng release.json. `check_zip` kiểm danh sách, CRC và SHA-256 đủ 106 tệp. [Kết quả](evidence/inventory.json) |
| Kiểm tra bốn chế độ | [Số đo và mã băm](evidence/result.json) · [Báo cáo benchmark](evidence/benchmark.md) |

[GIỚI HẠN PHẠM VI ĐỒ ÁN] Không gộp các môi trường thành tuyên bố toàn dự án đạt 100%. Chưa chạy cài mới, chưa đo Pi 4, chưa kiểm tra trực quan nhấp đúp Windows, camera vật lý hoặc chạy liên tục nhiều ngày. Phân tích tĩnh gồm đọc các luồng trọng tâm và quét cú pháp tự động, không phải kiểm tra thủ công từng dòng trong 190 tệp.

## Lệnh chạy ở thư mục gốc bằng PowerShell

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_21_3/check_modes.py:29-63] Script bốn chế độ tạo bản sao tạm, dùng máy chủ cục bộ và Edge headless. Lệnh cuối cần mô-đun Node Playwright và Edge. Thư mục kết quả được tạo riêng để không thay biên bản cũ.

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONIOENCODING='utf-8'
$env:YOLO_OFFLINE='true'
$env:YOLO_AUTOINSTALL='false'
$env:OMP_NUM_THREADS='2'
$env:MKL_NUM_THREADS='2'
$env:OPENBLAS_NUM_THREADS='1'
$demo='.\.venv-demo\Scripts\python.exe'
$scratch=Join-Path $env:TEMP ('datn-215-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $scratch | Out-Null
$env:NODE_PATH=Join-Path $HOME '.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules'
& $demo -B scripts/check_env.py --profile demo
& $demo -B scripts/check_env.py --profile test
& $demo -B -X utf8 scripts/launch_demo.py --check
& $demo -B -c "import onnxruntime as ort; model=ort.InferenceSession('models/best.onnx',providers=['CPUExecutionProvider']);print(model.get_providers(),model.get_inputs()[0].shape,model.get_outputs()[0].shape)"
& $demo -B -m pytest -q -p no:cacheprovider --tb=short tests/ docs/reports/muc_14/test_stage14.py docs/reports/muc_15/test_soak.py docs/reports/muc_16/test_edge_eval.py docs/reports/muc_17/test_stage17.py
& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --tb=short docs/reports/muc_13_9/test_comparison.py docs/reports/muc_13_10/test_misses.py
# Lệnh chẩn đoán cũ của 21.5. Dùng bản sao lịch sử theo 21.6.7 để kiểm M18.
# & $demo -B -m pytest -q -p no:cacheprovider --tb=short docs/reports/muc_18/test_release.py
& $demo -B docs/reports/muc_21_3/check_modes.py --out (Join-Path $scratch 'web1')
```

## Bốn chế độ

[SỐ LIỆU THỰC NGHIỆM: evidence/result.json, evidence/benchmark.md]

- Monitor cảnh 01 xử lý 240 khung trong 11,288891 giây, 21,260 FPS và 20 lượt AI ở 1,772 Hz. Có 4 hồ sơ chờ duyệt. Kiểm 12 JPEG khớp SHA-256. Không ghi nhận lần lưu còn tồn.
- Benchmark trên `video test.mp4` xử lý 100 khung, 100 lượt AI trong 4,042408 giây, báo 24,7 FPS và 24,74 Hz. Khác nguồn và skip với Monitor. Không dùng hai số này để suy ra mức tăng tốc.
- Dashboard trên Edge 159.0.4402.55 thử ba vai trò. Khách xem 221 khung, 19 lượt AI, 4 cảnh báo, 0 bản ghi. MP4 thử dừng và phát lại thành công. Kiểm 12 ảnh qua Web. Khách quyết định trả 401, admin quyết định 403, officer xem audit hoặc mở lại 403, trạng thái cũ 409, supervisor mở lại 200. Sau bốn lần chuyển trạng thái có 1 resolved và 3 pending.
- ROI Studio lưu từ 4 lên 5 đỉnh, tải lại thành công và ghi ROI_SAVE. Officer lưu nhận 403, bản cũ 409, đa giác tự cắt 400. Những phép thử bình thường này không mô phỏng lỗi lưu nhật ký.

## Đối chứng A04

[SỐ LIỆU THỰC NGHIỆM: [coasts.json](evidence/coasts.json)] Chạy mỗi clip đúng một lần, ONNX, ROI B, skip 2, không ghi crop. Ghi lại cờ `is_coasted` ở đầu ra `TemporalVerifier.process_frame` cho ID dương và đối chiếu từng track với `total_detections`.

| Clip | Khung / lượt AI | Tổng lượt hộp | Hộp tạm | Quan sát thật | Track có hộp tạm / kết thúc bằng hộp tạm |
|---|---:|---:|---:|---:|---:|
| video_test | 240 / 80 | 447 | 17 | 430 | 2 / 1 |
| videotesst2 | 240 / 80 | 400 | 0 | 400 | 0 / 0 |
| video_test3 | 240 / 80 | 682 | 95 | 587 | 4 / 1 |
| Tổng | 720 / 240 | 1.529 | 112 | 1.417 | 6 / 2 |

[SỐ LIỆU THỰC NGHIỆM: evidence/coasts.json] Đối chứng bằng bản sao kết quả, lọc hộp, độ tin cậy, overlap và tính lại lần cuối cùng nhìn thấy, giữ nguyên trạng thái đã xác nhận. Gọi lại `compute_metrics_from_ground_truth` cho cả hai. Cùng 13 TP, 2 FP, 1 FN, 2 TN, F1 0,896552. 18 dòng chấm gồm 16 đối tượng GT và 2 track dương dư. Đây là kiểm tra độ nhạy của bước ghép nhãn. Không thay đổi suy luận hoặc đo lại các clip sau chỉnh sửa.

## Các ca biên đã chạy độc lập

[ĐÃ TÁI HIỆN LỖI] A01, A02, A05 và A06 dùng bản sao do `check_modes.stage` tạo. A03 dùng JPEG và SQLite trong thư mục tạm. Các lệnh dưới đây mô tả trình tự và kết quả quan sát.

| Ca | Đầu vào và thao tác | Kết quả |
|---|---|---|
| A01 | Gọi trực tiếp handler lưu ROI bằng đối tượng kiểm thử admin. Cho `db.log_audit` ném `sqlite3.OperationalError('database is locked')`. Lưu vùng bốn góc 1280×720 ở cảnh 01. Lặp lại cùng revision. | 500, tệp cục bộ xuất hiện và revision đổi, sau đó 409. Lỗi SQLite được giả lập, tệp được ghi thật. |
| A02 | Hai Python con gọi `write_roi` cùng đích 100×100, phiên bản ban đầu rỗng. Chặn sau khi cả hai đã đọc revision thật. Để B chậm 250 ms. Đỉnh thứ ba của A là (10,50), B là (55,50). | Cả hai thoát 0, trả hai hash khác nhau. Tệp còn đỉnh (55,50). |
| A03 | Gọi `EvidenceRecorder.record` với cùng camera và ba ID. Hộp (400,200,470,320) hai lần trên 1280×720, sau đó nhân đôi cả kích thước và tọa độ. | Số dòng SQLite sau từng lượt là 1, 1, 2. Cả hai dòng có ảnh hợp lệ. |
| A05 | Dùng vùng toàn khung vừa lưu, gọi `check_inputs` cho bốn chế độ, rồi chạy `main.py --mode monitor --edge-roi --headless --source data/videos/gemini_generated_video_144e1ad8.mp4 --max-frames 1` trong bản sao. | Kiểm tra đầu vào qua. Monitor trả 2 và thông báo không cắt được ảnh. Chưa gọi nguyên launcher trên cấu hình lỗi. |
| A06 | Chạy `main.py --mode benchmark --onnx --source "data/videos/video test.mp4" --config configs/roi_video_test.json --max-frames -1 --report out/bench.md` trong bản sao. | Trả 0, xuất Markdown dù vòng đo không chạy. |
| A07 | Chạy riêng kiểm thử M18 trong khối lệnh trên, rồi so `sha(archive)`, `sha(manifest)` với `release.json` và gọi `snapshot.check_zip`. | Khác mã nguồn hiện tại. Gói gốc nguyên vẹn. |

## Kiểm kê tĩnh và nhãn

[SỐ LIỆU THỰC NGHIỆM: [inventory.json](evidence/inventory.json)] Duyệt tệp Python do Git quản lý bằng AST, 189/190 phân tích được. [ĐÃ XÁC MINH TRONG CODE: scripts/train_colab.py:3-12] Cú pháp `!pip` yêu cầu ô Colab. Đọc được 23 JSON và 2 YAML ở tầng gốc configs, 2 JSON ở tầng gốc artifacts/evaluation. Trường `m18.different` so đường dẫn trong gói với thư mục gốc, bao gồm cả tệp chỉ có trong gói. Không diễn giải độ dài danh sách này là số tệp nguồn đã sửa.

| Bộ | Train ảnh / hộp | Valid ảnh / hộp | Test ảnh / hộp | Tệp nhãn rỗng train / valid / test |
|---|---:|---:|---:|---:|
| v13_clean | 2.140 / 6.655 | 267 / 724 | 267 / 718 | 164 / 17 / 20 |
| v13_7 | 2.042 / 6.254 | 257 / 704 | 267 / 718 | 161 / 17 / 20 |

[SỐ LIỆU THỰC NGHIỆM: evidence/inventory.json] Trong từng bộ, tên gốc ảnh và nhãn khớp, không thấy dòng sai năm trường số, lớp khác 0, tọa độ chuẩn hóa sai miền hoặc vượt biên quá 0,00001. Không thấy ảnh trùng SHA-256 giữa các tập con trong cùng bộ. [GIỚI HẠN PHẠM VI ĐỒ ÁN] Phép này không phát hiện ảnh gần trùng, sai ý nghĩa nhãn hoặc biển nhỏ chưa gán nhãn. Không mặc định nhãn rỗng là lỗi.
