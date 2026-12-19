# Biên bản kiểm chứng DATN20224083 · Đến bản v2.1

## v2.1 · Thêm video trên Dashboard

**Nghiệm thu Windows x64.** Pytest trên bản giải nén đạt 675 bài và 4 kiểm thử con trong 129,19 giây. Đã tạo môi trường Python 3.12 mới ngoài kho, nối tạm vào `.venv-demo` trong bản thử. Lệnh `scripts/launch_demo.py --check` và kiểm tra phụ thuộc đều đạt. Xem [kiểm thử HTTP và lưu tệp](../../tests/test_video_upload.py).

- Edge sử dụng tài khoản quản trị tạm với SQLite riêng. Tệp MP4 hỏng trả 422. Video có tên tiếng Việt trả 201, lưu ROI trả 200 và phát AI qua ONNX trên CPU. Sau khi thêm tệp khác, vùng vẽ dở vẫn còn. Tải lại trang vẫn thấy video, đăng xuất ẩn nút thêm video.
- [Danh mục 271 tệp](../../artifacts/releases/DATN20224083_v2.1/manifest.json) và [SHA-256](../../artifacts/releases/DATN20224083_v2.1/DATN20224083_v2.1.zip.sha256) được đối chiếu với ZIP. Hai lần lấy tệp từ Git với `core.autocrlf=true` và `false` đều khớp. Dùng `--version 2.1` khi gọi [công cụ đóng gói](build_21_9_3.py) trên mã nguồn v2.1.
- Thử bằng clip mô phỏng trên cùng máy Windows. Việc mở được khung hình đầu chưa bảo đảm toàn bộ video giải mã được. Khả năng xem video gốc phụ thuộc codec của trình duyệt.

## 21.9.5 · Sửa hai lỗi khi trình diễn và đóng gói lại

[SỐ LIỆU THỰC NGHIỆM: [kết quả kiểm thử](evidence/21_9_5_patch.json), [danh sách tệp](../../artifacts/releases/DATN20224083_v2.0_21.9.5/manifest.json), [SHA-256](../../artifacts/releases/DATN20224083_v2.0_21.9.5/DATN20224083_v2.0_21.9.5.zip.sha256)]

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4664-4671, tests/test_dashboard_review.py:56-77] Khi gửi tiêu đề hoặc nội dung ảnh bằng chứng, Dashboard đóng kết nối nếu trình duyệt ngắt giữa chừng. Chỉ xử lý `ConnectionAbortedError`, `ConnectionResetError` và `BrokenPipeError`. Việc đọc tệp nằm ngoài khối bắt lỗi. Kiểm thử xác nhận lỗi I/O khác vẫn được báo.

[ĐÃ XÁC MINH TRONG CODE: CHAY_DEMO.cmd:11-14, tests/test_launch_demo.py:19-43] Cả hai nhánh lỗi dẫn tới phần **Cài lần đầu** trong README.md. Khi thiếu môi trường, CMD in lệnh cài và trả mã 1. Khi chương trình con trả mã 7 trong thử nghiệm, CMD giữ nguyên mã này.

| Lượt thử bằng Edge | Lỗi 10053 ở ZIP 21.9.3 | Lỗi 10053 ở ZIP 21.9.5 |
|---|---:|---:|
| Enter, đóng ngay khi hiện thẻ | 6 | 0 |
| Mở lại mục 2, đóng ngay khi hiện thẻ | 5 | 0 |
| Mở lại mục 2, chờ đủ 8 ảnh trên thẻ | 0 | 0 |

Ba lượt đều có 4 hồ sơ chờ duyệt, 12 ảnh khớp SHA-256 và SQLite trả `ok`. Bộ kiểm thử tập trung có 8 ca thất bại và 1 ca đạt trước khi sửa. Sau khi sửa, cả 9 ca đạt.

Pytest đạt **666 bài và 4 kiểm thử con** trên mã nguồn trong 127,15 giây và trên bản giải nén trong 124,96 giây. Cả hai lần trả mã 0. Trong kịch bản 21.7.5 riêng, Web chặn 4 hồ sơ trùng, trả 422 khi thiếu ảnh cắt và giữ nguyên kết quả duyệt. Khi khôi phục ảnh, 15 ảnh của 5 hồ sơ đều khớp mã băm.

Gói mới có 268 tệp và `manifest.json`. So với gói 21.9.3, 263 tệp giữ nguyên. Bốn tệp mã và kiểm thử nêu trên thay đổi, README cập nhật số phiên bản. Công cụ từ chối đóng gói bản chuẩn bị có CMD bị thay đổi. Khi khôi phục rồi dựng lại, hai ZIP mới có cùng mã SHA-256. Gói 21.9.3 vẫn giữ nguyên mã băm cũ.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Môi trường Python mới nằm ngoài kho mã trên cùng máy Windows, có bộ nhớ đệm pip và Edge. Kết quả này chỉ áp dụng cho các tình huống thử bằng video mô phỏng.

## 21.9.4 · Nghiệm thu sau giải nén

**Đạt trên cùng máy Windows 11 x64 ngày 20/12/2026, còn cảnh báo khi đóng tab sớm.** [SỐ LIỆU THỰC NGHIỆM: [biên bản, phiên bản thư viện và kết quả từng lượt](evidence/21_9_4_zip_acceptance.json)]

Giải nén ZIP 21.9.3 bằng PowerShell vào thư mục tạm có khoảng trắng, nằm ngoài kho mã. Mở thư mục con chứa `CHAY_DEMO.cmd`. Làm theo mục 1 rồi mục 3 của [README trong gói](README_21_9_3.md.in). Tạo mới `.venv-demo` bằng Python 3.12.10, tắt gói hệ thống và bỏ biến đường dẫn Python kế thừa. SHA-256 của ZIP khớp tệp riêng, cả 268 tệp khớp danh mục trước và sau khi chạy.

| Phạm vi | Kết quả quan sát |
|---|---|
| Chạy trực tiếp bằng Enter trước khi cài pytest | Launcher kiểm tra đủ 12 gói trực tiếp. Cảnh 01 xử lý 240 khung, 20 lượt suy luận, 4 hồ sơ chờ duyệt, 0 lỗi lưu. SQLite trả `ok`. Đối chiếu đủ SHA-256 của 12 ảnh với cơ sở dữ liệu. |
| Dashboard tại thư mục giải nén | Edge mở chế độ Chỉ xem, hiện 4 thẻ và 0 nút xử lý. Mở lại bằng mục 2 hai lần, 12 ảnh giữ nguyên. |
| Kịch bản 21.7.5 trên bản sao tạm lấy từ gói | Web lưu 4 hồ sơ lần đầu. Phát lại chặn 4 trùng. Sau xử lý hồ sơ, Monitor lưu thêm 1 và chặn 3. Khi tạm thiếu ảnh cắt, máy chủ trả 422, trạng thái giữ nguyên. Khôi phục xong kiểm tra đủ 15 ảnh, SQLite trả `ok`. |
| Kịch bản 21.7.2 trên bản sao tạm khác | Lưu 2 vùng tự vẽ thành công. Đa giác tự cắt trả 400, tab có phiên bản cũ trả 409. Hai lượt suy luận ONNX trên CPU và bước xác minh cùng nhận đúng 2 vùng. ROI gốc giữ nguyên. |
| Sau khi cài bộ kiểm thử | `pip check` đạt. Pytest đạt 658 bài và 4 kiểm thử con trong 119,48 giây. Danh mục xác minh 6 video đánh giá và thử tải. Script 21.8.4 đối chiếu lại số liệu có sẵn. |

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4666] Khi đóng Edge ngay lúc xuất hiện thẻ, thao tác gửi ảnh qua kết nối đã đóng ghi `WinError 10053` 6 lần ở demo nhanh và 5 lần khi mở lại. Khi chờ giải mã đủ 8 ảnh trên 4 thẻ, số lần ghi lỗi là 0. Cả ba lần menu đều thoát với mã 0. Chưa thay đổi xử lý lỗi gửi ảnh trong ZIP. [ĐÃ XÁC MINH TRONG CODE: CHAY_DEMO.cmd:11-14] Lời nhắc khi cài thiếu trỏ sang mục 2, còn phần cài của README trong ZIP nằm ở mục 1.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Đã dùng bộ nhớ đệm pip, Node.js 24.18.0, Playwright 1.62.1 và Edge có sẵn. Chưa thử trên máy vật lý khác, máy không có bộ nhớ đệm, Pi 4 hoặc CCTV thực địa. Phần thử trình duyệt dùng Edge tự động và chuyển URL mở từ launcher đến hồ sơ tạm. Kết quả này không đo trình duyệt mặc định của người nhận.

## 21.9.3 · Đóng gói bộ trình diễn

[SỐ LIỆU THỰC NGHIỆM: [biên bản ZIP](evidence/21_9_3_package.json), [danh mục từng tệp](../../artifacts/releases/DATN20224083_v2.0_21.9.3/manifest.json), [SHA-256](../../artifacts/releases/DATN20224083_v2.0_21.9.3/DATN20224083_v2.0_21.9.3.zip.sha256)]

Gói `DATN20224083_v2.0_21.9.3.zip` nặng 148.494.795 byte. Gồm 268 tệp và một `manifest.json` ở cùng cấp với `CHAY_DEMO.cmd`. Mỗi mục trong danh sách có dung lượng và SHA-256. Mã băm riêng của toàn ZIP bao gồm cả manifest. Đã đối chiếu CRC, danh sách thành viên, từng byte của tệp và 10 liên kết nội bộ trong tài liệu Markdown của gói.

- Giữ nguyên 265 tệp nguồn, model, dữ liệu và tài liệu. Trong ba tệp còn lại, [README dành cho ZIP](README_21_9_3.md.in) hướng dẫn cài mới, bản README Pi 4 bỏ hai liên kết tới báo cáo không kèm theo và [công cụ kiểm kê](check_package.py) dùng thư viện chuẩn. Kiểm thử công cụ trả 0 trên bộ đúng và trả 1 khi thiếu tệp hoặc thay nội dung có cùng độ dài.
- Giữ 13 video AI, hai model, 25 tệp cấu hình, 1 ảnh đầu vào kiểm thử, 21 ảnh cắt dùng cho Dashboard và dữ liệu đối chứng cần cho pytest và các kịch bản. Có cả `src/evaluation_cli.py` và `tests/test_evaluation_cli.py`. Các báo cáo cũ, ảnh phát sinh từ hồ sơ, SQLite, ROI cục bộ, cache, môi trường ảo và ảnh huấn luyện được loại khỏi gói. ZIP M18 giữ nguyên mã băm.
- Trước khi đóng gói đã chạy `check_21_8_4.py`, `scripts/launch_demo.py --check` và pytest trên bản chuẩn bị. Lần đầu gọi launcher từ môi trường nằm ngoài bản chuẩn bị trả 1 đúng theo [điều kiện đường dẫn](../../scripts/launch_demo.py). Khi nối tạm `.venv-demo` của bản chuẩn bị với môi trường đang dùng, launcher đạt. Đã gỡ liên kết trước khi đóng ZIP. Pytest đạt 658 bài và 4 kiểm thử con trong 111,98 giây.

[ĐÃ XÁC MINH TRONG CODE: docs/maintenance/build_21_9_3.py, docs/maintenance/check_package.py] [Công cụ đóng gói](build_21_9_3.py) đọc danh sách tệp đã chọn, so các mã băm sẵn có với mốc 21.9.1, đối chiếu bản chuẩn bị và từ chối ghi đè thư mục đích. Từ 21.9.5, công cụ mặc định đối chiếu bản vá với nguồn hiện tại. Để dựng 21.9.3, cần dùng mã nguồn tại thời điểm đóng gói và thêm `--version 21.9.3`. Để kiểm tra ZIP cũ độc lập với mã nguồn hiện tại, so SHA-256 với biên bản 21.9.3 rồi chạy `check_package.py` sau giải nén.

```powershell
py -3.12 -B -X utf8 docs/maintenance/build_21_9_3.py verify --version 21.9.5
```

Nếu cần dựng bản khác để đối chiếu, chạy vào thư mục mới.

```powershell
$work = 'artifacts/runs/rebuild-' + [guid]::NewGuid().ToString('N')
py -3.12 -B -X utf8 docs/maintenance/build_21_9_3.py stage --stage "$work/source"
py -3.12 -B -X utf8 docs/maintenance/build_21_9_3.py seal --stage "$work/source" --out "$work/package"
py -3.12 -B -X utf8 docs/maintenance/build_21_9_3.py verify --out "$work/package"
```

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Mục 21.9.4 ghi lại lượt chạy từ ZIP đã giải nén. Mã băm đối chiếu nội dung với bản tham chiếu. Quy trình này chưa có chữ ký số.

## 21.9.2 · Cài mới và chạy thử trên Windows

**Đạt trên hai môi trường Python mới trong bản sao tạm.** Chạy từ 19 đến 20/12/2026 trên Windows 11 x64, Python 3.12.10. Các bước cài ở [README mục 2](../../README.md#2-chạy-từ-thư-mục-gốc) không cần thay gói hay sửa mã ứng dụng.

[SỐ LIỆU THỰC NGHIỆM: [phiên bản đã cài, đầu vào và kết quả 21.9.2](evidence/21_9_2_clean_install.json)]

Bản sao ở đường dẫn có khoảng trắng gồm 1.264 tệp, có 22 tệp chưa được Git theo dõi. Trong đó có `src/evaluation_cli.py` và `tests/test_evaluation_cli.py`. Không sao chép thư mục Git, môi trường Python, SQLite, ROI tùy chỉnh hay ảnh huấn luyện. Cả 251 tệp của danh mục 21.9.1 khớp SHA-256. Các tệp sao chép ban đầu giữ nguyên sau khi thử.

| Bước theo thứ tự trong môi trường tương ứng | Kết quả |
|---|---|
| Tạo `.venv-demo` và `.venv-data` bằng `py -3.12 -m venv` | Mỗi môi trường ban đầu chỉ có pip 25.0.1 và không dùng gói Python toàn hệ thống |
| Cài [bộ demo](../../requirements.txt) bằng pip với `--only-binary=:all:` | Cài 48 gói tính cả phụ thuộc, đối chiếu đủ 12 gói trực tiếp. OpenCV dùng WIN32, ONNX dùng CPUExecutionProvider |
| Kiểm tra trước khi thêm pytest | `scripts/launch_demo.py --check` đạt. Vùng cắt 717 × 717 px. Hai lệnh đánh giá trả 0 với `--help`. Chưa có pytest hoặc Roboflow trong môi trường demo |
| Khởi động [CHAY_DEMO.cmd](../../CHAY_DEMO.cmd) và nhấn Enter | Monitor đọc 240 khung, gọi AI 20 lần, ghi 4 hồ sơ chờ duyệt. SQLite đạt kiểm tra toàn vẹn, 12 ảnh khớp SHA-256. Dashboard trả HTTP 200, thoát menu trả 0 và đóng cổng |
| Cài thêm [bộ kiểm thử](../../requirements-test.txt) vào `.venv-demo` | Thêm 5 gói. Kiểm tra đủ 13 gói trực tiếp. Pytest đạt **658 bài và 4 kiểm thử con** trong 147,90 giây, không có lỗi, thất bại hoặc bỏ qua |
| Cài [bộ dữ liệu](../../requirements-data.txt) riêng vào `.venv-data` | 35 gói gồm 3 gói trực tiếp, không có Torch hay Ultralytics. `download_dataset.py --help` trả 0. Không dùng khóa API và không tải dữ liệu |

Cả ba cấu hình đều qua `scripts/check_env.py` và `pip check`. Pip dùng cả bộ nhớ đệm và tệp tải mới. Biên bản JSON lưu phiên bản cài thực tế. Gói phụ thuộc gián tiếp có thể đổi ở lần cài khác. Đối chiếu trước và sau trên ba môi trường đã có ở thư mục gốc cho cùng mã băm gộp của `pyvenv.cfg`, `Scripts/python.exe` và các tệp `METADATA`.

### Kiểm tra chức năng sau cài đặt

- **Menu và Web.** Ở lượt demo nhanh, công cụ thu URL tự động không ghi được tệp nên dùng địa chỉ localhost mà Dashboard in ra để kiểm tra HTTP. Đã thử riêng đường mở trình duyệt bằng [kịch bản 21.7.5](check_21_7_5.py) trên Edge, dùng Node.js và Playwright đã có. Lưu ROI trả 200. Phát lần đầu tạo 4 hồ sơ, lần sau chặn cả 4 bản trùng. Tình huống thiếu ảnh cắt trả 422 và giữ nguyên trạng thái. Sau khôi phục xác minh được 15 ảnh của 5 hồ sơ.
- **Đánh giá.** Chạy hai lệnh ở [README mục 4](../../README.md#4-tái-lập-và-kiểm-thử) với hai thư mục đầu ra mới. Cả hai có `COMPLETE`. Ba clip AI có nhãn, toàn khung, ROI B và skip 2 cho TP 13, FP 2, FN 1, TN 2 và F1 89,66%. Ba clip thử tải riêng cho 26 track xác nhận và 26 cảnh báo. Kết quả khớp 21.8.4.
- **Monitor và benchmark.** [Kiểm tra CLI](../reports/muc_21_3/check_modes.py) với `--cli-only` đạt. Benchmark chạy 100 khung, 100 lần suy luận. Không dùng thời gian chạy đồng thời các phép thử làm mốc hiệu năng.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Lần thử dùng cùng máy Windows đã cài Python, Node.js, Playwright và Edge. Chưa thử trên máy Windows khác, Pi 4, gói phát hành mới hoặc bản tải từ GitHub. Khi đóng gói cần giữ đủ tệp của bản đã thử và kiểm tra lại từ thư mục giải nén.

## 21.9.1 · Hồi quy và toàn vẹn mã nguồn

**Đạt trên bản làm việc cục bộ ngày 19/12/2026.** Máy Windows dùng Python 3.12.10 trong `.venv-demo`. Cây nguồn gồm thay đổi chưa commit sau `0b7a05c`. Kiểm tra cài mới và đóng gói là các bước sau.

[SỐ LIỆU THỰC NGHIỆM: [kết quả, số ca theo mô-đun và SHA-256 từng tệp](evidence/21_9_1_regression.json)]

| Phạm vi | Kết quả | Điều kiện |
|---|---|---|
| [Bộ mặc định](../../pytest.ini) | **658 đạt, 4 kiểm thử con đạt**, 0 lỗi, 0 thất bại, 0 bỏ qua, 122,38 giây | 622 bài trong `tests/` và 36 bài ở mục 14–17. JUnit ghi 658 phần tử testcase, thuộc tính tests bằng 662 đã gồm 4 kiểm thử con |
| Đối chứng 13.9 và 13.10 | 15 đạt, 7,96 giây | Chạy riêng với `.venv` |
| Kiểm thử gói M18 | 10 đạt, 1,89 giây | Bản sao tạm từ Git tại `9c931ce`, cùng phạm vi nguồn như hướng dẫn ở 21.6.7 |
| ZIP gốc M18 | CRC và SHA-256 đạt cho 106 tệp gồm 13 video | Kiểm bằng [check_m18.py](../../scripts/check_m18.py) và [release.json](../reports/muc_18/release.json). Giữ nguyên ZIP |
| Môi trường hiện có | Nạp được 12 gói demo và 13 gói ở cấu hình test, cả hai đạt pip check | ONNX Runtime mở `best.onnx` bằng CPUExecutionProvider, đầu ra động theo lô với 300 hàng và 6 cột |
| Dữ liệu | Danh mục xác minh 6 clip, đối chiếu 21.8.4 khớp 20 đầu vào | Đọc kết quả đã lưu. Không chấm lại F1 |
| Monitor và benchmark | Monitor đọc 240 khung, 20 lượt AI, 4 hồ sơ, 12 ảnh khớp mã băm. Benchmark 100 khung, 100 lượt AI | Chạy [check_modes.py](../reports/muc_21_3/check_modes.py) với `--cli-only` trên bản sao. Các kịch bản Web cũng đang chạy nên không dùng tốc độ lần này làm mốc hiệu năng |

### Diễn tập trên Edge 159.0.4402.55

[SỐ LIỆU THỰC NGHIỆM: [trường ui của biên bản](evidence/21_9_1_regression.json)] Mỗi kịch bản dùng dữ liệu thử riêng. Cả năm trả mã 0.

| Kịch bản | Kết quả quan sát |
|---|---|
| [21.7.1 · Giao diện](check_21_7_1.py) | 64 trường hợp bố cục, 0 lỗi được ghi nhận |
| [21.7.2 · ROI Studio](check_21_7_2.py) | Đa giác tự cắt trả 400, lưu hai vùng trả 200, tab cũ trả 409. Sai số lớn nhất khi chấm điểm là 3 px. Vùng đã lưu khớp đầu vào của tracker và bộ xác minh |
| [21.7.3 · Bằng chứng](check_21_7_3.py) | Lần đầu tạo 4 hồ sơ. Phát lại ghi mới 0, chặn 4 trùng. Kiểm tra 12 JPEG và 3 chuyển trạng thái trong nhật ký |
| [21.7.4 · Phân quyền](check_21_7_4.py) | Hai yêu cầu duyệt đồng thời nhận 200 và 409. Quản trị viên duyệt hồ sơ nhận 403. Phiên đã khóa, hết hạn hoặc đăng xuất nhận 401 |
| [21.7.5 · CHAY_DEMO.cmd](check_21_7_5.py) | Sau khi xử lý hồ sơ, Monitor ghi được 1 hồ sơ mới và chặn 3 trùng. Thiếu ảnh cắt trả 422 và giữ nguyên trạng thái. Khi khôi phục có 15 ảnh, SQLite trả `ok` |

### Phạm vi kiểm tra mã nguồn và Git

[SỐ LIỆU THỰC NGHIỆM: [trường static_checks, matched_against_m18 và before_after](evidence/21_9_1_regression.json)] Trước và sau khi chạy, **251/251 tệp** có cùng SHA-256. Danh mục gồm mã ứng dụng, kiểm thử, công cụ, cấu hình, hai model, 13 video và một số tệp phục vụ chạy dự án. Danh sách cụ thể nằm ở `before_after.sha256`. So với M18, hai model, 13 video và cả 24 tệp cấu hình có trong manifest đều khớp. `configs/source_rois.json` nằm ngoài manifest cũ. Không dùng M18 làm chuẩn cho mã ứng dụng đã thay đổi.

- Kiểm tra cú pháp 181 tệp Python, 14 tệp JS/CJS bằng `node --check` và hai tệp shell bằng `bash -n`. Đọc được 23 JSON cấu hình và hai YAML. Riêng [ô huấn luyện Colab](../../scripts/train_colab.py) chỉ biên dịch phần Python sau khi bỏ qua hai lệnh `!` ở dòng 12 và 113 trong bộ nhớ. Không huấn luyện.
- `git fsck --full --no-dangling` và `git diff --check HEAD` trả 0. Không có tệp xung đột trong chỉ mục. Git cảnh báo một số tệp LF sẽ đổi sang CRLF khi Git ghi lại. Mã băm ở đây ghi nhận byte trên máy thử, bao gồm ký tự xuống dòng.

**Điểm cần kiểm tra khi sao chép.** [ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:39–41, src/evaluation/stress_test_synthetic.py:32–34] Tạo bản sao tạm bằng cách lấy nội dung hiện tại của các đường dẫn do `git ls-files src` trả về. Cả hai lệnh `--help` với `python -S` trả 1 do thiếu `evaluation_cli`. Khi thêm [src/evaluation_cli.py](../../src/evaluation_cli.py) vào bản sao, cả hai trả 0. Khi bàn giao phải gồm cả [bộ kiểm thử CLI](../../tests/test_evaluation_cli.py). Đây là rủi ro khi chọn thiếu tệp từ bản làm việc. Không suy ra commit cũ cũng có lỗi này.

### Chạy lại bộ chính

Từ thư mục gốc, dùng môi trường demo đã có gói kiểm thử. Đặt `NODE_PATH` tới thư mục chứa Playwright nếu Node.js chưa tìm thấy gói. Các kịch bản cần Edge cục bộ. Kiểm tra mã thoát sau mỗi lệnh. Phần kiểm thử lịch sử M18 có hướng dẫn riêng tại 21.6.7.

```powershell
$py = '.\.venv-demo\Scripts\python.exe'
$run = 'artifacts/runs/audit-' + [guid]::NewGuid().ToString('N')
New-Item -ItemType Directory -Path $run | Out-Null
$env:YOLO_OFFLINE = 'true'
$env:YOLO_AUTOINSTALL = 'false'
$env:OMP_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '1'
& $py -B -X utf8 scripts/check_env.py --profile demo
& $py -B -X utf8 scripts/check_env.py --profile test
& $py -B -X utf8 scripts/launch_demo.py --check
& $py -B -X utf8 scripts/check_video_catalog.py
& $py -B -X utf8 docs/maintenance/check_21_8_4.py
& $py -B -X utf8 -m pytest -q -p no:cacheprovider --tb=short --junitxml="$run/regression.xml"
& $py -B -X utf8 docs/reports/muc_21_3/check_modes.py --cli-only --out "$run/modes"
foreach ($i in 1..5) {
    & $py -B -X utf8 "docs/maintenance/check_21_7_$i.py" --out "$run/ui$i"
    if ($LASTEXITCODE -ne 0) { throw "Lỗi kịch bản 21.7.$i" }
}
```

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Kết quả chỉ áp dụng cho môi trường hiện có và dữ liệu mô phỏng. Chưa xác minh trên máy trống, Pi 4, CCTV thực địa hoặc vận hành dài ngày.

## 21.8.4 · Đối chiếu số liệu để bảo vệ

**Kết quả chạy lại trên Windows.** Python 3.12.10, ONNX Runtime 1.30.0, CPU, `models/best.onnx`, toàn khung, skip 2, tắt đồng bộ. Đã chạy hai lệnh CLI ở [mục 4 của README](../../README.md#4-tái-lập-và-kiểm-thử) vào hai thư mục mới. Cả hai trả mã 0 và có `COMPLETE`. Hai JSON bên dưới là bản sao nguyên tệp. Đường dẫn ảnh cắt trong JSON trỏ tới lần chạy trên máy, ảnh và nhật ký trong `artifacts/runs/` không đi kèm bản lưu này.

[SỐ LIỆU THỰC NGHIỆM: [chấm video](evidence/21_8_4/system_eval_results.json), [thử tải](evidence/21_8_4/synthetic_stress_test_results.json), [nhãn gốc](../../configs/video_ground_truth.json)]

| Phép đo | Kết quả | Mẫu số và giới hạn |
|---|---|---|
| ROI B · 8 đỉnh ở clip đầu | 13 TP, 2 FP, 1 FN, 2 TN. Precision 86,67%, Recall 92,86%, F1 **89,66%** | 3 clip AI, 30 giây. 16 nhãn gồm 14 dương và 2 âm. Hai cảnh báo chưa ghép tạo thêm 2 dòng FP. Ba lượt cùng ma trận trên cùng mẫu |
| ROI A · 7 đỉnh ở clip đầu | 12 TP, 2 FP, 2 FN, 2 TN. F1 **85,71%** | Chỉ `V1_OBJ_1` đổi từ FN ở A sang TP ở B. Cả hai cùng nhận ảnh toàn khung |
| Khoảng Wilson 95% ở B | Precision 13/15 từ 62,12% đến 96,26%. Recall 13/14 từ 68,53% đến 98,73% | Khoảng mô tả cho hai tỷ lệ. Chưa hiệu chỉnh tương quan trong một cảnh |
| Quan sát ở B, lượt đầu | 21 track, 1.417 hộp quan sát, 112 hộp tạm | 18 dòng khớp ID ghép và kết luận ở [21.6.4](evidence/21_6_4_observations.json). Một khung có thể có nhiều biển |
| Tốc độ ở B, lượt đầu | 720 khung và 240 lần AI trong 10,3893 giây. **69,30 FPS xử lý, 23,10 Hz AI** | Chia tổng từng loại cho tổng thời gian xử lý ba tệp. Không gồm trình phát Web hay ghi hồ sơ của Monitor |
| Thử tải riêng | 720 khung và 240 lần AI trong 9,9741 giây. **72,19 FPS xử lý, 24,06 Hz AI** | 3 clip AI khác, 30 giây, không có nhãn. Không cộng vào bộ tính F1 |

**Hai FP cần xem lại** là track 4 của `videotesst2` và track 5 của `video_test3`. Cả hai không ghép được nhãn. Trong hai nhãn không ghép được track, `V2_OBJ_8` có cửa sổ 2,63 giây và tính FN, còn `V3_OBJ_14` tính TN. Không loại trường hợp khó để nâng điểm. [ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:130–175,220–253, src/evaluation/evaluate_videos.py:559–575,622–640,682–716]

### Vì sao có báo cáo ghi 27 track và báo cáo ghi 26?

[SỐ LIỆU THỰC NGHIỆM: [báo cáo thử tải cũ](../reports/BAO_CAO_STRESS_TEST_MULTI_ROI_SYNTHETIC.md), [JSON ngày 11/12](../../artifacts/evaluation/synthetic_stress_test_results.json), [M18](../reports/muc_18/evaluation/synthetic_stress_test_results.json), [21.8.4](evidence/21_8_4/synthetic_stress_test_results.json)]

| Mốc | Track xác nhận ở clip 4 / 5 / 6 | Tổng track xác nhận | Cảnh báo sau chống trùng | Lượt chặn trùng |
|---|---|---:|---:|---:|
| 11/12/2026 | 10 / 5 / 12 | 27 | 26 | 1 |
| M18 | 9 / 5 / 12 | 26 | 26 | 0 |
| 21.8.4 | 9 / 5 / 12 | 26 | 26 | 0 |

Chênh lệch tập trung ở `videotest4`. Ba lượt đều phát 9, 5 và 12 cảnh báo theo thứ tự clip. Chưa cô lập nguyên nhân khiến số track thay đổi. Mã đếm trạng thái của từng track và độ dài danh sách sự kiện riêng. Không lấy hiệu hai cột để ước lượng báo giả. [ĐÃ XÁC MINH TRONG CODE: src/evaluation/stress_test_synthetic.py:187–213,232–249]

### Chọn nguồn cho từng phần báo cáo

| Nội dung | Nguồn nên trích | Cách dùng |
|---|---|---|
| Nhận diện trên ảnh | [Kiểm kê](evidence/inventory.json), [PyTorch 13.8](../reports/muc_13_8/validation.json), [ONNX 13.9](../reports/muc_13_9/validation.json) | Đếm lại `v13_clean` có 2.674 ảnh, 8.097 hộp và `v13_7` có 2.566 ảnh, 7.676 hộp. Trên 257 ảnh valid, 704 hộp của `v13_7`, mAP50–95 ONNX ở 640/960 là 58,23% / 62,76%. Đây là kết quả đã lưu |
| Cảnh báo trên video | [JSON mới](evidence/21_8_4/system_eval_results.json), [báo cáo cũ](../reports/BAO_CAO_DANH_GIA_VIDEO_MO_PHONG.md) | F1 A/B khớp. Dùng thời gian và thông lượng của đúng lượt. [Báo cáo tiến độ FINAL](../reports/BAO_CAO_TIEN_DO_DATN_FINAL.md) có thí nghiệm YOLOv8n, không dùng thay cho số ONNX hiện tại |
| Bảy clip cắt ROI | [M18, 29 vị trí](../reports/muc_18/signs.csv) | Có cảnh báo ở 16/16 vị trí dự kiến, 0/8 đối chứng, tách 5 vị trí chưa rõ. Từ giây 3, biển 03.1 chỉ xác nhận 4/14 lượt, biển 05.2 đạt 10/14. Bộ này đã dùng trong phát triển |
| Thử bền 10 phút | [M18 trên Windows](../reports/muc_18/skip11/summary.json) | Cảnh 01 lặp 60 lần. 14.400 khung, 1.200 lượt AI, 623,33 giây, **23,10 FPS xử lý và 1,93 Hz AI**. Chậm 23,33 giây so với nguồn. Bốn hồ sơ mới, không trùng, không lỗi lưu |
| Trình diễn trên Web | [21.7.5](evidence/21_7_5_demo.json), [hướng dẫn Word](../../taikhoan%26terminal/Tai_Khoan_RBAC_va_Lenh_Terminal_Trien_Khai.docx) | Lượt đầu 4 cảnh báo, 4 hồ sơ mới. Phát lại 4 cảnh báo, 0 hồ sơ mới, 4 trùng. Đã đối chiếu 12 ảnh. Dùng để minh họa quy trình duyệt |
| Tài liệu Word trước đây | [Bảng đề xuất](../../Bang_ket_qua_de_xuat_DATN_CCTV.docx), [Báo cáo 3](../../baocao_chuyende/Bao_Cao_3_Bang_Chung_Phap_Ly_Bao_Mat_va_Web_RBAC.docx) | Bảng đề xuất là mẫu chưa điền. Báo cáo 3 ghi [357 ca ở 19.1](../reports/muc_19_1/pytest.txt) và [4 ảnh phủ ở M18](../reports/muc_18/review.json). Giữ mốc khi trích dẫn |

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Lần này chạy lại sáu clip, đối chiếu tệp lưu cho các phép đo khác. Chưa có F1 độc lập cho Edge cắt ROI, FP/camera/ngày, thử nghiệm CCTV ngoài đường, kết quả Pi 4 hay bằng chứng vận hành 24/7. Xem [giới hạn](../overview/known_limitations.md).

### Kiểm tra lại bản lưu

Chạy từ thư mục gốc. [Chương trình đối chiếu](check_21_8_4.py) dùng thư viện chuẩn, đọc các tệp tại chỗ, tính lại chỉ số từ từng dòng đã ghép và xác minh SHA-256 của 20 đầu vào. Lệnh này không chạy mô hình. Khi chạy lại AI theo README, so sánh kết luận và cấu hình riêng với thông lượng vì thời gian phụ thuộc máy.

```powershell
.\.venv-demo\Scripts\python.exe -B -X utf8 docs/maintenance/check_21_8_4.py
```

[SỐ LIỆU THỰC NGHIỆM: pytest 21.8.4] Đạt 150 bài và 4 kiểm thử con trong 19,33 giây với năm tệp trong `tests/` gồm `test_evaluation_scoring.py`, `test_evaluation_cli.py`, `test_video_time.py`, `test_observation_time.py` và `test_benchmark.py`. Đây là nhóm kiểm thử tập trung.

## 21.8.3 · Hướng dẫn tài khoản và lệnh chạy

[ĐÃ XÁC MINH TRONG CODE: src/database/db.py:239–250, src/dashboard/web_app.py:125–136,5004–5077, main.py:66–91, scripts/launch_demo.py:91–109,145–165] [Bản Word](../../taikhoan%26terminal/Tai_Khoan_RBAC_va_Lenh_Terminal_Trien_Khai.docx) phân biệt khách với ba vai trò đăng nhập, tách cách duyệt hồ sơ tạo sẵn bằng Monitor khỏi cách tạo hồ sơ lần đầu trên Web. Kịch bản ROI và duyệt hồ sơ ở trang 3 dựa trên [lần diễn tập 21.7.5](evidence/21_7_5_demo.json).

[SỐ LIỆU THỰC NGHIỆM: biên bản 21.8.3 trên Windows, môi trường `.venv-demo` có sẵn]

- Kiểm tra cấu trúc DOCX đạt. Đã xem cả 4 trang kết xuất bằng Word và kiểm tra cú pháp 19 câu lệnh PowerShell ở trang 2.
- Chạy Monitor với `--edge-roi --headless` trên video AI `gemini_generated_video_144e1ad8.mp4` và ROI tương ứng, dùng thư mục mới. Đọc 240 khung hình, suy luận 20 lần, tạo 4 hồ sơ chờ duyệt. Tính lại SHA-256 từ 12 tệp gốc, ảnh cắt và ảnh phủ, cả 12 khớp với SQLite. Ba tài khoản có vai trò đúng như hướng dẫn.
- Mở Dashboard với cùng kho dữ liệu. Trang chủ trả HTTP 200 ở cổng 8501, có hộp duyệt và chọn sẵn mức bỏ qua 11 khung hình.
- Chạy `pytest` cho `test_dashboard_review.py`, `test_launch_demo.py`, `test_evaluation_cli.py` và `test_evidence_delivery.py` trong `tests/`. Đạt 157 bài trong 35,38 giây.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Lượt này chưa cài lại trên máy trống, chưa chạy trên Pi 4 và chưa diễn tập lại toàn bộ quy trình Web. Các con số trên chỉ dùng để kiểm tra hướng dẫn.

## 21.8.2 · Bảo vệ đầu ra của hai lệnh đánh giá

[ĐÃ XÁC MINH TRONG CODE: src/evaluation_cli.py:10–47, src/evaluation/evaluate_videos.py:39–44,332–335,468–487,521–529,569–570,965–966, src/evaluation/stress_test_synthetic.py:32–36,63–68,279–285,351–352] Hai lệnh đọc tham số trước khi nạp thư viện AI. Mỗi lần chạy CLI dành riêng một thư mục mới. Tệp `COMPLETE` chỉ được tạo sau khi hàm đánh giá trả về thành công. Xem [hướng dẫn sử dụng](../../README.md) và [bộ hồi quy](../../tests/test_evaluation_cli.py).

[SỐ LIỆU THỰC NGHIỆM: biên bản 21.8.2, Windows 11, Python 3.12.10] Trước sửa, trên bản thử có đủ đầu vào, `--help` của cả hai lệnh làm thay đổi tệp mẫu lưu từ trước. Sau sửa, trợ giúp hoạt động cả khi chạy Python với `-S`. Đã thử sai tham số, dùng lại thư mục, chạy hai lần liên tiếp, lỗi ghi Markdown, lỗi ghi JPEG, ngắt bằng KeyboardInterrupt và đường dẫn có dấu.

| Chạy với ONNX trên bản sao tạm của sáu clip AI | Kết quả |
|---|---|
| `evaluate_videos.py --out-dir "lần chấm 01"` | Ba clip có nhãn, 720 khung mỗi lượt B. Cả ba lượt có TP 13, FP 2, FN 1, TN 2. Đọc lại được 21 ảnh đại diện được trỏ tới từ JSON |
| `stress_test_synthetic.py` | Ba clip thử tải khác, 720 khung và 26 cảnh báo sau chống trùng. Không tính F1 |
| Chạy lại với cùng thư mục | Cả hai trả mã 2. SHA-256 của 112 tệp chấm và 3 tệp thử tải giữ nguyên, gồm cả dấu hoàn tất. Sáu tệp mẫu ở đường dẫn dùng chung vẫn nguyên vẹn |
| Hai tiến trình cùng chọn một thư mục trong bản thử thiếu đầu vào | Một tiến trình từ chối thư mục đã tồn tại với mã 2, tiến trình còn lại báo thiếu danh mục với mã 1. Không tạo `COMPLETE` |

```powershell
.\.venv-demo\Scripts\python.exe -B -X utf8 -m pytest -q -p no:cacheprovider tests/test_evaluation_cli.py --tb=short
.\.venv-demo\Scripts\python.exe -B -X utf8 -m pytest -q -p no:cacheprovider --tb=short
```

[SỐ LIỆU THỰC NGHIỆM: pytest 21.8.2] Riêng mục này đạt 20 ca trong 7,84 giây. Toàn bộ đạt 658 bài và 4 kiểm thử con trong 142,62 giây.

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4005,4706–4708] Phạm vi bảo vệ theo thư mục riêng là hai lệnh CLI. Dashboard và lời gọi Python mặc định vẫn dùng đường dẫn cũ. Nhật ký cục bộ đã bị ghi đè ở 21.8.1 không được phục hồi bằng lượt chạy mới.

## 21.8.1 · Đối chiếu hướng dẫn với bản phát triển

[ĐÃ XÁC MINH TRONG CODE: scripts/launch_demo.py:64–109, main.py:66–91, src/dashboard/web_app.py:68–108, src/database/db.py:313–441] Đã tách hướng dẫn menu và CLI trong [README](../../README.md), chỉnh [lưu đồ và ngưỡng](../overview/AI_PROJECT_OVERVIEW.md), [bảng tra](../overview/Bang_tra_cuu_kien_thuc.md) và [cách đọc báo cáo Pi](../../deploy/pi4/README_PI4.md). Các mục phía dưới giữ kết quả theo thời điểm chạy. Commit `25cf84c` là mốc trước sửa.

[SỐ LIỆU THỰC NGHIỆM: biên bản 21.8.1 trên Windows, Python 3.12.10] Chạy từ thư mục gốc theo mục 2 và 4 của README.

| Kiểm tra | Kết quả và phạm vi |
|---|---|
| `scripts/check_env.py` | Demo 12 gói, test 13 gói trong `.venv-demo`, data 3 gói trong `.venv-data`. Cả ba đạt trên môi trường đã cài |
| `scripts/launch_demo.py --check` | Khung 1280 × 720, cắt 717 × 717 với đệm 8%. Đây là kiểm tra đầu vào |
| Danh mục và gói đối chứng | `scripts/check_video_catalog.py` xác minh 6 tệp. 8 tên dự kiến còn `pending`. Đối chiếu riêng SHA-256 của 7 video và 7 ROI với [danh sách M18](../reports/muc_18/preset/monitor.json) đều khớp. `scripts/check_m18.py` kiểm ZIP gốc đạt 106 tệp, gồm 13 video |
| `deploy/pi4/run_pi4.py check` | Windows, CPUExecutionProvider, một ROI, một hồ sơ thử tổng hợp trong SQLite WAL tạm, ba JPEG đọc lại được và kiểm tra toàn vẹn đạt |
| `python -B -X utf8 -m pytest -q -p no:cacheprovider --tb=short` | 638 bài và 4 kiểm thử con đạt trong 133,95 giây. Phép thử trình duyệt 21.7.5 có biên bản riêng bên dưới |

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:469–471,948–949, src/evaluation/stress_test_synthetic.py:342–343] Ở mốc 21.8.1, hai chương trình này chưa xử lý `--help`. Khi rà lệnh, lần gọi `evaluate_videos.py --help` đã khởi chạy đánh giá và bị dừng. Ảnh trong cây dự án đã đối chiếu lại với Git. Tệp `artifacts/evaluation/evaluation_run.log` cục bộ bị ghi đè và chỉ còn nhật ký dở dang. Không dùng tệp này để đối chứng. JSON và báo cáo M18 giữ nguyên. Dùng bản sao riêng khi chạy lại.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Chưa cài mới trên máy trống, chưa chạy systemd hoặc đo trên Pi. Ở mốc 21.8.1, tài liệu Word về tài khoản còn dùng hướng dẫn cũ. Mục 21.8.3 đã cập nhật và kiểm tra lại tài liệu này.

## 21.7.5 · Tổng duyệt bằng CHAY_DEMO.cmd

[Kịch bản nói và thao tác trong 4 phút](DEMO_21_7_5.html) · Các mốc là thời lượng đề xuất. Mở menu trước khi trình bày. Trình diễn bằng video mô phỏng, dùng tài khoản theo vai trò. Khi cần trình diễn lần đầu tạo hồ sơ trong trình duyệt, chọn **2** trước **1**.

[ĐÃ XÁC MINH TRONG CODE: scripts/launch_demo.py:88–107,143–166, main.py:281–287, src/dashboard/web_app.py:5192–5215] Phím Enter ở menu chạy Monitor rồi mở Dashboard. Phím Enter trong cửa sổ lệnh khi đang chạy Web dừng máy chủ và trở về menu. Đã sửa thông báo Monitor để phân biệt camera trực tiếp với tệp và chỉ hướng dẫn q hoặc ESC khi có cửa sổ OpenCV. Địa chỉ Dashboard được ghi là nơi duyệt hồ sơ cảnh báo.

[SỐ LIỆU THỰC NGHIỆM: [kết quả Windows và Edge](evidence/21_7_5_demo.json)] Khởi chạy tệp CMD trong bản sao tạm với SQLite trống và tài khoản riêng. Nhập sai phím 9 rồi chọn 4. ROI Studio chặn bản nháp một đỉnh trước khi gửi. Hoàn tác, lưu và nạp lại đúng vùng 4 đỉnh của cảnh 01. Chọn 2, đăng nhập cán bộ, phát clip có cắt ROI, đối chiếu 12 ảnh, xác nhận #1 và bác bỏ #2 kèm lý do thử. Đội trưởng xem được nhật ký.

| Thao tác trên cùng cảnh 01 | Lưu mới | Bỏ qua do trùng | Lỗi lưu |
|---|---:|---:|---:|
| Web, lần đầu | 4 | 0 | 0 |
| Web, phát lại trước khi đánh dấu đã xử lý | 0 | 4 | 0 |
| Monitor, chọn Enter ở menu sau khi đã xử lý #1 | 1 | 3 | 0 |

[ĐÃ XÁC MINH TRONG CODE: src/database/db.py:355–390] Hồ sơ đã xử lý không chặn sự kiện mới. Monitor đọc 240 khung, suy luận 20 lượt và tạo #5 cho biển của #1. Bốn hồ sơ trước giữ nguyên. Đây là phát lại cùng clip để thử trạng thái hồ sơ. Không tính thành năm biển khác nhau.

[SỐ LIỆU THỰC NGHIỆM: [tình huống gián đoạn](evidence/21_7_5_demo.json)] Khi tạm đưa ảnh cắt #5 ra khỏi thư mục bằng chứng trên bản sao, máy chủ trả HTTP 422, hồ sơ vẫn chờ duyệt và không phát sinh quyết định thứ tư. Khôi phục ảnh, đối chiếu 15 tệp JPEG và chạy kiểm tra SQLite đều đạt. Cả ba lượt mở Web đều giải phóng cổng khi về menu. Phím 0 kết thúc thành công. Bảy trường hợp kiểm thử tái hiện thông báo sai trước sửa. Sau sửa, toàn bộ pytest trên Windows đạt 638 bài và 4 kiểm thử con trong 125,50 giây.

[Kịch bản Windows](check_21_7_5.py) dùng [Edge](check_21_7_5.cjs) và chạy lại [luồng duyệt 21.7.3](check_21_7_3.cjs). Cần Python 3.12, môi trường demo, Node.js, Playwright và Edge. Nếu cần, đặt `NODE_PATH` trỏ tới `node_modules` chứa Playwright. Chọn thư mục đầu ra chưa tồn tại. Mở `Bao_ve_4_phut.html` trong đó để xem kịch bản kèm 8 ảnh ngoại tuyến.

```powershell
.\.venv-demo\Scripts\python.exe -B -X utf8 docs/maintenance/check_21_7_5.py --out artifacts/demo/21_7_5/recheck
```

[GIỚI HẠN PHẠM VI ĐỒ ÁN] Trình duyệt thử nhận URL tự mở qua biến BROWSER riêng của tiến trình. Bản sao dùng lại môi trường cài sẵn và hai tệp video, chỉ phát cảnh 01. Web tự lặp khi hết clip nên số khung tại thời điểm dừng có thể vượt 240. Chưa thử trình duyệt mặc định của người dùng, máy chiếu, CCTV thực địa hoặc Pi 4. Kết quả phụ thuộc vùng đã lưu và lịch sử hồ sơ trên máy trình diễn.

## 21.7.4 · Phân quyền, duyệt đồng thời và thu hồi phiên

[SỐ LIỆU THỰC NGHIỆM: [diễn tập trên Edge và đối chiếu SQLite](evidence/21_7_4_rbac.json)] Tạo 4 hồ sơ thử từ cùng một khung video trong thư mục tạm. Đăng nhập 3 vai trò qua các cửa sổ có cookie riêng. Kiểm tra cả nút hiển thị và phản hồi của máy chủ. Mọi vai trò đều đọc được hồ sơ. Bảng dưới ghi quyền thực hiện, kể cả khi người dùng có thể xem hoặc vẽ nháp ROI.

| Thao tác | Quản trị viên | Cán bộ | Đội trưởng |
|---|---|---|---|
| Xác nhận, bác bỏ, đánh dấu đã xử lý | Không | Có | Có |
| Mở lại hồ sơ đã đóng | Không | Không | Có |
| Lưu ROI, quản lý tài khoản | Có | Không | Không |
| Xem nhật ký | Có | Không | Có |

[SỐ LIỆU THỰC NGHIỆM: [kết quả hai người duyệt](evidence/21_7_4_rbac.json)] Cán bộ xác nhận #1 cùng lúc đội trưởng bác bỏ. Trong lần ghi nhận này, cán bộ nhận HTTP 200, đội trưởng nhận 409. SQLite chỉ ghi một quyết định cho #1. Không ấn định ai phải thắng khi chạy lại. Hồ sơ #2 được bác bỏ rồi mở lại về chờ duyệt. Hồ sơ #3 đã xác nhận, xử lý rồi mở lại về đã xác nhận. Hồ sơ #4 vẫn chờ duyệt sau khi khóa tài khoản lúc đang mở hộp xác nhận. Kiểm tra toàn vẹn SQLite trả về `ok`. Có 18 dòng nhật ký gồm 5 đăng nhập thành công, 1 đăng nhập bị từ chối, 2 đăng xuất, 1 tạo tài khoản, 2 thay đổi trạng thái tài khoản, 1 lưu ROI và 6 quyết định hồ sơ.

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:126–181,2311–2379,4331–4333,4894–4977, src/dashboard/review.js:287–290] Khóa qua Dashboard thu hồi mọi phiên của tài khoản trong tiến trình. Mở khóa không khôi phục phiên cũ. Khi nhận HTTP 401 ở màn hình kiểm toán, giao diện xóa bảng tài khoản và nhật ký, chuyển về hồ sơ và mời đăng nhập lại. Khi duyệt, hộp thoại báo lỗi để người dùng hủy. Luồng AI kiểm tra lại phiên ngay trước khi gọi bộ ghi. Đăng xuất hủy phiên ngay cả khi SQLite không ghi được nhật ký và báo lỗi ghi cho người dùng.

[ĐÃ XÁC MINH TRONG CODE: src/database/db.py:597–642, src/dashboard/web_app.py:131–136,4790–4829,4949–4979,5015–5065] Thao tác tạo, khóa và mở khóa qua Dashboard cùng giao dịch với nhật ký tương ứng. API từ chối hành động không hỗ trợ, trạng thái khóa sai kiểu và bước chuyển hồ sơ ngoài quy trình. PIN tương thích chỉ có quyền cán bộ. API dùng tên người duyệt từ phiên hoặc danh tính PIN cố định. Hộp thoại cũ gửi trạng thái đã thay đổi sẽ nhận 409.

[SỐ LIỆU THỰC NGHIỆM: pytest trên Windows, mục 21.7.4] Trước sửa, 17 trường hợp tái hiện lỗi trong [kiểm thử Dashboard](../../tests/test_dashboard_review.py) và [kiểm thử ghi bằng chứng](../../tests/test_evidence_delivery.py). Đã tách kiểm tra ảnh hỏng ở bước xác nhận và bước đánh dấu đã xử lý để mỗi phép thử bắt đầu đúng trạng thái. Sau sửa, `python -m pytest -q -p no:cacheprovider` đạt 638 bài và 4 kiểm thử con trong 121,50 giây. Chạy lại kịch bản 21.7.3 sau sửa cũng đạt, lưu mới 4 hồ sơ, kiểm tra 12 tệp JPEG và bỏ qua 4 lượt trùng khi phát lại.

Chạy từ thư mục gốc với môi trường demo, mô hình, video cục bộ, Edge, Node.js và Playwright như mục 21.7.1. [Kịch bản Python](check_21_7_4.py) sao chép nguồn, thiết lập SQLite riêng, đối chiếu quyền và nhật ký. [Kịch bản Edge](check_21_7_4.cjs) ghi năm ảnh chụp và `browser.json`. Python ghi `result.json` sau khi đối chiếu thành công.

```powershell
.\.venv-demo\Scripts\python.exe -B -X utf8 docs/maintenance/check_21_7_4.py --out artifacts/demo/21_7_4/recheck
```

[GIỚI HẠN PHẠM VI ĐỒ ÁN] Thử trên một tiến trình Dashboard cục bộ. Kịch bản đổi mốc hết hạn của phiên quản trị trong RAM để thử phản hồi, chưa chờ đủ 8 giờ. Trang đang mở nhận biết phiên hết hạn khi có yêu cầu cần quyền. Thu hồi phiên không hoàn tác tác vụ đã bắt đầu ghi. Kịch bản dùng dữ liệu dựng sẵn để thử nghiệp vụ, không dùng để đo nhận diện. Các yêu cầu bị từ chối không được tính là quyết định hồ sơ.

## 21.7.3 · Từ cảnh báo AI đến quyết định duyệt hồ sơ

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:2115,3780,5037-5055, src/database/db.py:26,659-665] Trước sửa, API có thể nhận lý do bác bỏ trống hoặc sai kiểu, lưu lý do nháp khi xác nhận và cắt mất phần cuối lý do trong nhật ký. Khi bác bỏ, API hiện yêu cầu chuỗi dài 1–300 ký tự sau khi bỏ khoảng trắng hai đầu. Dữ liệu sai trả HTTP 400 và giữ nguyên hồ sơ cùng nhật ký. Khi xác nhận, máy chủ bỏ qua lý do nháp. Nhật ký chuyển trạng thái dành đủ chỗ cho cả mô tả và 300 ký tự lý do. Thay đổi chỉ áp dụng cho lần ghi mới.

[SỐ LIỆU THỰC NGHIỆM: [kết quả hai lượt phát trên Edge](evidence/21_7_3_review.json)] Trên bản sao riêng, phát clip mô phỏng `gemini_generated_video_144e1ad8.mp4` 1280×720 với ONNX CPU, bật cắt ROI, bỏ qua 11 khung và bật chống trùng. Mỗi lượt có 21 lần suy luận và 4 cảnh báo với chân biển trong ROI, thời gian xác nhận 3,0 giây. Trình phát tự lặp sau 240 khung nguồn nên bộ đếm ghi nhận 249 khung mỗi lượt khi dừng. Số khung dư phụ thuộc thời điểm dừng.

| Lượt | Cảnh báo | Lưu mới | Bỏ qua do trùng | Lỗi lưu |
|---|---:|---:|---:|---:|
| Đầu, cơ sở dữ liệu trống | 4 | 4 | 0 | 0 |
| Phát lại, 1 đã xác nhận, 1 đã bác bỏ, 2 chờ duyệt | 4 | 0 | 4 | 0 |

[SỐ LIỆU THỰC NGHIỆM: [đối chiếu ảnh và nhật ký](evidence/21_7_3_review.json)] Kiểm tra 4 hồ sơ chờ duyệt, mỗi hồ sơ có ảnh gốc, ảnh cắt và ảnh có lớp phủ. SHA-256 của 12 tệp JPEG khớp giữa ảnh nhận qua HTTP, API kiểm tra, SQLite và tệp trên đĩa. Bốn ảnh gốc cùng mã băm vì dùng chung khung hình. Đã thử so ảnh, tìm theo mã hồ sơ và camera, tìm không có kết quả, lọc ngày và trạng thái. Cán bộ xác nhận #1, bác bỏ #2 kèm lý do. Phát lại giữ nguyên cả 4 hồ sơ. Sau đó cán bộ đánh dấu #1 đã xử lý. Đội trưởng thấy đúng 3 lần chuyển trạng thái khớp SQLite. Kết quả `PRAGMA integrity_check` là `ok`.

[SỐ LIỆU THỰC NGHIỆM: pytest trên Windows] Sáu trường hợp hồi quy mới trong [kiểm thử duyệt hồ sơ](../../tests/test_dashboard_review.py) đều tái hiện lỗi trước sửa. Sau sửa, nhóm kiểm thử duyệt, giao ảnh và cơ sở dữ liệu đạt 92 bài trong 21,94 giây. Toàn bộ bộ kiểm thử đạt 612 bài và 4 kiểm thử con trong 111,63 giây.

Chạy từ thư mục gốc với môi trường demo, mô hình và video cục bộ, Edge, Node.js và Playwright như mục 21.7.1. [Kịch bản Python](check_21_7_3.py) tạo bản sao tạm, tài khoản và SQLite riêng. [Kịch bản Edge](check_21_7_3.cjs) thực hiện thao tác trên Dashboard. Thư mục đầu ra chứa sáu ảnh chụp, `browser.json` và `result.json` sau khi đối chiếu.

```powershell
.\.venv-demo\Scripts\python.exe -B -X utf8 docs/maintenance/check_21_7_3.py --out artifacts/demo/21_7_3/recheck
```

[GIỚI HẠN PHẠM VI ĐỒ ÁN] Chỉ thử phát lại ngay trên một video mô phỏng. Bốn cảnh báo là đầu ra của hệ thống, chưa đối chiếu nhãn thực địa. Tỷ lệ giao ROI không đo độ chính xác nhận diện. Theo [quy tắc chống trùng](../../src/database/db.py), hồ sơ đã bác bỏ có cửa sổ mặc định 24 giờ, hồ sơ đã xử lý có thể phát sinh cảnh báo mới. Chưa thử chờ hết cửa sổ này hoặc phát lại sau khi xử lý #1.

## 21.7.2 · Vẽ, lưu và phát thử nhiều vùng ROI

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:862,2465-2471,2548-2572,2815-2890,2941-2958,3333-3361] Trước sửa, chọn video khác làm mất bản nháp, máy chủ từ chối vùng tự cắt nhưng giao diện đã chuyển vùng đó sang danh sách chốt. Một thông báo che mất cú nhấp trên cửa sổ thấp. Giao diện còn cho sửa trong khi đang gửi và nhận Ctrl+C như phím xóa. Đã sửa các trường hợp này và đồng bộ số vùng sau khi quét lại thư mục. Khi đổi video, chọn hủy trong hộp xác nhận để giữ bản nháp. Khi lưu thành công, giao diện mới chốt vùng đang vẽ.

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:1715-1716,3333-3361,4232-4249] Nút **Thử ROI với AI** từ chối vùng chưa lưu và đối chiếu SHA-256 của video cùng phiên bản ROI trước khi mở luồng. Nếu tab cũ nhận lỗi 409, chọn lại video để tải bản mới. Nút này chuyển sang lớp phủ AI ngay cả khi trước đó đang xem video gốc. Phiên AI có thể tạo hồ sơ chờ duyệt theo quyền của tài khoản.

[SỐ LIỆU THỰC NGHIỆM: [kiểm tra ROI Studio trên Edge](evidence/21_7_2_roi.json)] Dùng bản sao tạm của clip `gemini_generated_video_144e1ad8.mp4` 1280×720 và một video khác để thử chuyển nguồn. Đã thử chuột phải, Ctrl+Z, Backspace, mở lại vùng đã chốt, xóa một vùng, xóa vùng dở, hủy và xác nhận xóa hết. Hai đỉnh chưa đủ để gửi. Đa giác tự cắt trả HTTP 400. Lưu hai vùng bốn đỉnh trả HTTP 200 với một nhật ký ROI_SAVE. Tab cũ bị chặn ghi đè bằng HTTP 409 và không mở được luồng từ vùng cũ.

[SỐ LIỆU THỰC NGHIỆM: [tọa độ đo được](evidence/21_7_2_roi.json)] Chấm lần lượt trong cửa sổ 1366×768 và 640×320. Sai số lớn nhất theo từng trục so với điểm nhắm là 3 px trên ảnh nguồn. Sau khi chấm, tọa độ gửi đi, đọc lại qua API, đổi video, tải lại trang, nạp từ tệp và đưa vào tracker cùng bộ xác minh đều trùng nhau. Quan sát hai lượt suy luận ONNX CPU với vùng cắt từ (518, 41) đến (1220, 692), không gồm biên phải và dưới. SHA-256 của ROI đối chứng giữ nguyên.

Chạy từ thư mục gốc với Edge, Node.js và Playwright như mục 21.7.1. [Kịch bản Python](check_21_7_2.py) dùng bản sao mã nguồn, cấu hình, mô hình, video và SQLite riêng. [Kịch bản Edge](check_21_7_2.cjs) ghi ảnh `reloaded.jpg`, `ai.jpg` và kết quả vào thư mục đầu ra.

```powershell
.\.venv-demo\Scripts\python.exe -B -X utf8 docs/maintenance/check_21_7_2.py --out artifacts/demo/21_7_2/recheck
```

[GIỚI HẠN PHẠM VI ĐỒ ÁN] Hai vùng vẽ thử dùng để đối chiếu tọa độ, không dùng làm nhãn chấm độ chính xác. Chỉ thử chuột và bàn phím trên Windows. Bản nháp nằm trong trang, cần lưu trước khi tải lại hoặc đóng trang. Phép đối chiếu trước khi phát không khóa tệp nếu một tiến trình khác ghi đúng lúc luồng AI đang mở.

## 21.7.1 · Kiểm tra bố cục Web Dashboard

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:734-754,985-990,3030] Trước sửa, khung vẽ ROI cao tối thiểu 520 px, còn chiều cao ảnh bị giới hạn bởi chiều cao cửa sổ trừ 340 px. Ở cửa sổ 640×320 ảnh biến mất. Đã đặt giới hạn trên của ảnh tối thiểu 240 px và cho khung co theo chiều rộng. Tên video trong danh sách được xuống dòng, ưu tiên ngắt sau dấu gạch dưới để giữ mã tệp dễ đọc. Tên tệp truyền cho trình phát giữ nguyên.

[SỐ LIỆU THỰC NGHIỆM: [kết quả Edge](evidence/21_7_1_layout.json)] Đo 8 trạng thái ở 8 kích thước cửa sổ. Trước sửa có 4 trường hợp ảnh ROI biến mất hoặc khung cao hơn gấp đôi ảnh và 5 trường hợp tiêu đề bị cắt. Ở 1366×768 có 7 tên bị cắt. Sau sửa, 64/64 trường hợp đạt, ảnh ROI ở cửa sổ 640×320 cao 240 px. Trong cả 8 kích thước, danh sách hiển thị đủ tên 13 tệp và giữ liền mã cuối của 6 clip Gemini. Bảng kiểm toán rộng vẫn có thể cuộn riêng.

Chạy từ thư mục gốc với môi trường demo, Node.js, Playwright và Microsoft Edge. Nếu Playwright nằm ngoài dự án, đặt `NODE_PATH` trỏ đến thư mục `node_modules` chứa gói đó. [Máy chủ thử](check_21_7_1.py) tạo SQLite, tài khoản và ba hồ sơ trong thư mục tạm. [Kiểm thử trình duyệt](check_21_7_1.cjs) ghi `layout.json` và ảnh ở ba kích thước đại diện vào thư mục đầu ra.

```powershell
.\.venv-demo\Scripts\python.exe -B -X utf8 docs/maintenance/check_21_7_1.py --out artifacts/demo/21_7_1/recheck
```

[GIỚI HẠN PHẠM VI ĐỒ ÁN] Các kích thước là cửa sổ Edge trên Windows. Ảnh và hộp đánh dấu được dựng từ một khung video có sẵn để kiểm tra hiển thị. Chưa kiểm tra cảm ứng trên điện thoại, thao tác lưu ROI, kết quả AI hay quyết định duyệt trong lượt này.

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
