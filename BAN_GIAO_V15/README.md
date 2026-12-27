# DATN20224083 · Bàn giao nội bộ

**Hệ thống phát hiện biển quảng cáo, biển hiệu có dấu hiệu lấn chiếm vỉa hè.** YOLO11n trên bộ ảnh v15_1_final. Mỗi cảnh báo cần người xét duyệt. Gói dùng cho trình diễn và đối chiếu số liệu. Giữ nguyên một bản ZIP, chạy trên bản giải nén riêng.

| Muốn làm gì | Mở ở đâu |
|---|---|
| Đọc và chỉnh báo cáo | [Bản Word](03_BAO_CAO/Do_an.docx) · [PDF để rà trang](03_BAO_CAO/Do_an.pdf) |
| Kiểm tra Bảng 4a và 4b | [Đối chứng từng thành phần](02_THUC_NGHIEM/du_lieu/gt14/ablation/doi_chieu.csv) · [Thay đổi theo biển](02_THUC_NGHIEM/du_lieu/gt14/ablation/changes.csv) |
| Kiểm tra 7 tình huống | [Mở 12 ảnh minh họa](02_THUC_NGHIEM/du_lieu/tinh_huong/minh_hoa.html) · [Bảng A.1](02_THUC_NGHIEM/du_lieu/tinh_huong/tong_hop.csv) · [Kết quả chạy lại](02_THUC_NGHIEM/du_lieu/tinh_huong/chay_lai.csv) |
| Xem 14 video đã chấm | [Từng video](02_THUC_NGHIEM/du_lieu/gt14/scenes.csv) · [Từng biển và cảnh báo](02_THUC_NGHIEM/du_lieu/gt14/objects.csv) · [13 biển bỏ sót](02_THUC_NGHIEM/du_lieu/gt14/misses.csv) · [16 phương án](02_THUC_NGHIEM/du_lieu/gt14/metrics.csv) |
| Đối chiếu 14 yêu cầu của thầy | [Bảng và cách đo](03_BAO_CAO/14_bang.pdf) · [Bảng Word](03_BAO_CAO/14_bang.docx) · [Dữ liệu và nguồn từng bảng](02_THUC_NGHIEM/14_bang.csv) |
| Chạy thử trên Windows | [Menu BAT_DAU](01_HE_THONG/BAT_DAU.cmd) và hướng dẫn bên dưới |
| Xem bốn trường hợp khung lệch | [Đối chiếu ba thời điểm trên trình duyệt](02_THUC_NGHIEM/nguon/gt/doi_chieu_4_canh_bao.html) |
| Sửa 8 sơ đồ | [Thư mục So_do](03_BAO_CAO/So_do) có từng cặp Draw.io và SVG, đánh số 01–08 theo danh sách thiết kế |
| Đo bổ sung trên Pi | [Bộ đo A/B](01_HE_THONG/docs/doi_chung_pi4_v15/README.md) · [Hướng dẫn PDF](01_HE_THONG/docs/doi_chung_pi4_v15/Huong_dan_Pi4_AB.pdf) |
| Kiểm tra lịch sử và đường dẫn | [Danh sách tệp gốc và mã băm](doi_chieu_tep.csv) · [Cấu hình đã khóa](02_THUC_NGHIEM/khoa.json) |

## 1. Bắt đầu trong khoảng năm phút nếu máy đã có môi trường

Giải nén vào đường dẫn ngắn, ví dụ `C:\DATN\BAN_GIAO_V15`. Mở PowerShell tại thư mục có tệp README này. Trước khi tạo hồ sơ hay thay vùng, kiểm tra bằng Python 3.12. Lệnh chỉ đọc và không cần cài thư viện.

```powershell
py -3.12 -B kiem_tra.py
```

Trên máy ban đầu, nếu vẫn giữ cấu trúc dự án và môi trường `.venv-demo` ở thư mục cha, có thể chạy trực tiếp từ BAN_GIAO_V15. Lệnh thứ nhất tạo hồ sơ, lệnh thứ hai mở giao diện.

```powershell
& ..\.venv-demo\Scripts\python.exe -B .\01_HE_THONG\demo.py monitor --headless
& ..\.venv-demo\Scripts\python.exe -B .\01_HE_THONG\demo.py dashboard
```

Trên máy mới, mở `01_HE_THONG\BAT_DAU.cmd`. Menu sử dụng Python 3.12 x64 và tạo môi trường cục bộ riêng sau khi người dùng chọn Y. Lần cài đầu cần Internet và thời gian tải thư viện. Cài xong trước buổi demo. Nếu muốn chủ động cài đặt, dùng cách dưới đây.

```powershell
Set-Location .\01_HE_THONG
py -3.12 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe -B demo.py --check monitor
& .\.venv\Scripts\python.exe -B demo.py monitor --headless
& .\.venv\Scripts\python.exe -B demo.py dashboard
```

- **Mục 1** phát clip mẫu có hình. Bản `--headless` chỉ ghi hồ sơ, dùng được nếu máy chiếu hoặc cửa sổ OpenCV lỗi. Đợi video kết thúc. Trên cơ sở dữ liệu mới đã ghi được 5 hồ sơ, 15 ảnh. Lần chạy lại cùng dữ liệu bỏ qua 5 hồ sơ trùng. Nếu đã xử lý một số hồ sơ, số đếm có thể khác.
- **Mục 2** mở địa chỉ 127.0.0.1 tại cổng trống, xem URL thực in trong terminal nếu trình duyệt chưa mở. Chọn đăng nhập bằng tài khoản mẫu được cấp riêng. Nếu chỉ xem, đóng hộp đăng nhập. Mở một hồ sơ, xem ảnh gốc và ảnh cắt, kiểm tra SHA-256. Cán bộ được xác nhận, bác bỏ và đánh dấu đã xử lý. Đội trưởng có thể mở lại hồ sơ. Quản trị viên quản lý tài khoản, video và ROI. Quay lại terminal và nhấn Enter để thoát web.
- **Mục 3** mở vùng ROI. Có thể chọn video, bấm chuột trái thêm đỉnh, chuột phải chốt, hoàn tác nếu nhầm. Nếu muốn lưu vùng tùy ý, dùng một bản sao trình diễn. Luồng monitor mẫu luôn chỉ tới `configs/roi_video_test_version_b.json`. Trình phát web và nguồn do người dùng tải lên có thể dùng vùng riêng. Kiểm tra tên nguồn, tùy chọn và vùng đang hiện trước khi so kết quả.
- Dữ liệu mới nằm trong `01_HE_THONG/artifacts/demo`, gồm `demo.db` và ảnh dưới `evidence`. Muốn làm lại từ đầu, giải nén thêm một bản ZIP khác. Không xóa DB đang có. Nếu cần sao lưu DB đang chạy, dùng chức năng backup của SQLite. Sao chép riêng cả cây ảnh và các cấu hình ROI. Đọc lại đường dẫn, chạy `PRAGMA integrity_check` và đối chiếu mã băm sau phục hồi.
- Đây là phần mềm chạy nội bộ có tài khoản demo tạo sẵn khi DB trống. Không mở cổng ra mạng, không dùng chung tài khoản demo cho dữ liệu thực. Ảnh không tự che mặt hay biển số. Không gửi thư mục phát sinh khi chạy cho người ngoài. Không kèm DB thật, tài liệu mật khẩu, phiên đăng nhập hay kho ảnh huấn luyện trong gói.

## 2. Phiên bản và quyết định

Bản chạy lấy từ dự án DATN20224083. Bản sửa hiện tại được xác định bằng các mã băm trong `02_THUC_NGHIEM/khoa.json`. Mã commit gốc dùng để tra lịch sử. Số đo CPU và Raspberry Pi 4 tại các bảng hiệu năng thuộc lần đo đã lưu, chưa đo lại trên Pi 4 sau thay đổi hiển thị và ảnh tham chiếu.

**Giữ nguyên** trọng số YOLO11n, nhãn, cấu hình gốc và mẫu video. Tệp `demo.py` nạp cấu hình bằng tham số dòng lệnh. Dùng ONNX 640, chuyển 960 theo điều kiện, bỏ 11 khung, xác minh ROI bật, cắt ROI lượt chính tắt, giao tối thiểu 30%, thời gian tích lũy 3 giây. Tự gọi `main.py` không truyền tham số sẽ dùng các mặc định khác. Một số README lịch sử đã khóa có liên kết về kho gốc. Với bộ bàn giao, ưu tiên tài liệu ở đây.

**Bộ 14 video Ground Truth** gồm H01–H14, tổng cộng 140 giây mô phỏng, 76 biển dương và 11 biển âm. H01, H11 được duyệt trống. H12, H13 và H14 lần lượt là videotest4, videotest5 và videotest6. Ba video này đã tham gia phát triển nên phép đo có tính hồi cứu. Loại video test.mp4, videotesst2.mp4 và video test3.mp4 vì có nguy cơ trùng cảnh với dữ liệu ảnh. Bảy video tình huống vẫn tách riêng. [Danh sách và nhãn](02_THUC_NGHIEM/nguon/GT_V15_14.json) giữ ID nguồn để tra đúng tệp.

**Cách đo**. Chạy mới trên CPU từ 14 MP4, kiểm tra mã băm video, ROI, nhãn và mô hình. Có 12 cấu hình chạy riêng và 4 phương án dùng chung lượt phát hiện trên mỗi video, cho 224 kết quả theo cặp video và phương án. Mỗi video lấy 20 mẫu chính. Các đường bám của cấu hình đầy đủ khớp lần đo trước theo ID, quan sát, hộp, trạng thái và cảnh báo. [Nhật ký lần chạy](02_THUC_NGHIEM/du_lieu/gt14/run.json) ghi môi trường và mã băm.

**Đọc kết quả**. Ghép một đối tượng với tối đa một đường bám theo IoU trung vị ≥ 0,5 trong khoảng xuất hiện, chỉ xét các hộp thực sự quan sát được. Chấm trạng thái CONFIRMED trước khâu chống trùng khi lưu hồ sơ. Cấu hình đầy đủ có 63 TP, 4 FP, 13 FN, 11 TN. Precision đạt 94,03%, Recall 82,89%, F1 88,11%. Bốn FP là đường bám đã xác nhận chưa ghép được nên số dòng chấm là 91, gồm 87 nhãn và 4 cảnh báo dư. Phần 4a cho thấy cách gom theo ID có F1 cao hơn trên mẫu này. Ở phần 4b, khi giữ nguyên đường bám, xác minh đầy đủ giảm FP từ 6 xuống 4 so với báo ngay ở mức 0,25. Giữ nguyên cấu hình và tách kết quả video khỏi điểm test ảnh và tốc độ Pi 4.

**Còn thiếu kết quả hiện trường**. Phiên Pi ABC dùng tệp có sẵn và đúng mã băm mô hình. P95 619,678 ms vượt ngân sách 500 ms, dù trung bình đạt 2 Hz. Cần nhận đúng ZIP tám lượt so 640 cố định với 640→960 trên Pi 4. Đợt này chỉ thay cỡ suy luận của YOLO11n. Nếu cần kết luận giữa hai mô hình trên Pi, phải có phép chạy video của YOLO26n cùng điều kiện. Chưa có số đo công suất hoặc vận hành 24/7.

### Bảy tình huống kiểm tra chức năng

Mở [ảnh đối chiếu](02_THUC_NGHIEM/du_lieu/tinh_huong/minh_hoa.html) hoặc Phụ lục A.3 và A.4, trang in 33–34. Bản báo cáo gồm 14 bảng chính và một bảng phụ lục. Bảy video tình huống được tách khỏi 14 video chấm theo biển. Không cộng hai bộ khi tính độ chính xác.

- **Tái hiện trên Web**. Dùng trang Video AI, chọn `gemini_generated_video_bb75d25e.mp4`, bật nhận diện, 640 px, bỏ 11 khung, bật Cắt ROI và tắt Xác minh ROI. Tại khung 97, ba biển còn nhìn thấy và bốn cảnh báo trong lượt. Mốc 2 Hz tính theo thời gian video. Hộp vẽ trên khung xen giữa vẫn dùng quan sát gần nhất, có thể trễ tới 11 khung hình nguồn.
- **Tua lại**. Bộ đếm lượt bắt đầu lại, tổng cảnh báo và hồ sơ tính cho cả phiên. S03 phát hai vòng ở chế độ chỉ xem cho 4 và 4 cảnh báo, tổng phiên 8, lưu mới 0. Đăng nhập và bật lưu là một phép thử khác. Bình thường, hồ sơ trùng còn hiệu lực sẽ chặn lần ghi mới.
- **Ảnh tham chiếu**. Với vết đang nghi vấn, giữ tối đa một ảnh nhỏ cho mỗi ID và 16 ID cùng lúc, cạnh dài tối đa 160 px. Mất quan sát, đổi vị trí, chuyển động hoặc tua lại sẽ loại ảnh cũ. Điểm chọn ảnh là độ tin cậy nhân với 1 + 0,25 × V / (V + 100), với V là phương sai Laplacian ảnh xám. Chỉ thêm dải tham chiếu khi cùng vị trí, cách tối đa 4 giây và điểm trước lớn hơn 1,12 lần điểm lúc xác nhận. Đây là quy tắc hỗ trợ nhìn, chưa được kiểm chứng bằng người đọc. Mã băm ảnh chú thích bao gồm dải này. Hai lớp ảnh gốc và cắt giữ đúng thời điểm xác nhận.
- **Bám vết thưa**. Khi mất đúng một lượt ở nhịp 1,5–3 Hz, hệ thống có thể nối lại ID từ hướng và độ dời của hai hộp thật. Ưu tiên cặp đã ghép. Loại các trường hợp mơ hồ, khác lớp hoặc biến dạng lớn. Không chạy YOLO thêm. Kết quả S02 khi cắt ROI giữ một ID. Chế độ toàn khung có hai quan sát rời rạc và hai ID. Cả hai chỉ lưu cảnh báo cho biển đứng yên.
- **Giá hàng**. Ở S07, giá phụ kiện là mẫu dễ nhầm. Tỷ lệ giao đo trên 12 hộp của chế độ cắt nằm trong khoảng 25,9–27,8%. Giữ nguyên điều kiện chân và 30%. Cần kiểm chứng riêng khi đổi góc đặt camera. Không dùng kết quả này để tuyên bố loại được mọi giá hàng.

Tại thư mục BAN_GIAO_V15, chạy bằng Python của môi trường đã cài. Tệp kết quả mới nằm ngoài thư mục bàn giao. Có thể thêm `--scene S03` để thử riêng một cảnh.

```powershell
$py = (Resolve-Path .\01_HE_THONG\.venv\Scripts\python.exe).Path
$out = Join-Path (Split-Path -Parent $PWD.Path) ("tinh_huong_" + (Get-Date -Format yyyyMMdd_HHmmss))
& $py -B .\02_THUC_NGHIEM\chay_tinh_huong.py $out
```

Lệnh đọc lại bảy video trong Monitor, chạy không khóa tốc độ phát với bốn lượt mỗi cảnh. Các tên trong CSV gồm `monitor` (cắt ROI), `replay` (phát lại trên cùng DB), `full` (toàn khung, tắt xác minh) và `demo` (toàn khung, bật xác minh). Cột khớp vết so cả tọa độ, điểm, trạng thái và hồ sơ với dữ liệu lưu. Nếu máy khác trả sai khác số thực, kiểm tra `observations.json` trước khi kết luận. Lệnh không phát lại Web. Vết Web thu riêng qua MJPEG và API, lưu trong [doi_chieu.json](02_THUC_NGHIEM/du_lieu/tinh_huong/doi_chieu.json). Khi đọc `canh_bao.csv`, thời gian tương đối tính từ khung đầu. Bảng đo GT14 dùng mốc đầu tiên 1/24 giây và không dùng cột này.

### Tra cứu 8 sơ đồ trong báo cáo

| Hình | Trang in | Nội dung | Phạm vi | Bản sửa | Bản chèn |
|---|---:|---|---|---|---|
| 3.1 | 7 | Ca sử dụng | Quyền chung, quyền xét duyệt và quyền quản trị | [Draw.io](03_BAO_CAO/So_do/01_Use_Case.drawio) | [SVG](03_BAO_CAO/So_do/01_Use_Case.svg) |
| 3.2 | 8 | Sơ đồ khối | Vai trò của ROI và hai nơi lưu dữ liệu | [Draw.io](03_BAO_CAO/So_do/02_So_do_khoi.drawio) | [SVG](03_BAO_CAO/So_do/02_So_do_khoi.svg) |
| 3.3 | 9 | Xử lý video | Chờ nguồn, đặt lại theo dõi, chọn cỡ ảnh và ghi hồ sơ | [Draw.io](03_BAO_CAO/So_do/03_Luu_do_xu_ly_video.drawio) | [SVG](03_BAO_CAO/So_do/03_Luu_do_xu_ly_video.svg) |
| 3.5 | 12 | Xác định lấn chiếm | Kiểm tra mẫu, vị trí, chuyển động, thời gian, điểm và chống trùng | [Draw.io](03_BAO_CAO/So_do/04_Luu_do_xac_dinh_lan_chiem.drawio) | [SVG](03_BAO_CAO/So_do/04_Luu_do_xac_dinh_lan_chiem.svg) |
| 3.6 | 14 | Cơ sở dữ liệu | Bốn bảng SQLite, khóa và liên hệ do ứng dụng quản lý | [Draw.io](03_BAO_CAO/So_do/05_ERD.drawio) | [SVG](03_BAO_CAO/So_do/05_ERD.svg) |
| 3.7 | 15 | Tuần tự xét duyệt | Kiểm tra ảnh, xung đột trạng thái và nhật ký quyết định | [Draw.io](03_BAO_CAO/So_do/06_So_do_tuan_tu.drawio) | [SVG](03_BAO_CAO/So_do/06_So_do_tuan_tu.svg) |
| 4.1 | 18 | Huấn luyện và lựa chọn | Bốn ứng viên YOLO, tăng cường tập train và kiểm tra ONNX | [Draw.io](03_BAO_CAO/So_do/07_Huan_luyen_AI.drawio) | [SVG](03_BAO_CAO/So_do/07_Huan_luyen_AI.svg) |
| 4.3 | 26 | Triển khai | Phân biệt phiên giám sát trên PC với phạm vi đo trên Pi 4 | [Draw.io](03_BAO_CAO/So_do/08_So_do_trien_khai.drawio) | [SVG](03_BAO_CAO/So_do/08_So_do_trien_khai.svg) |

Đọc theo **số trang in** ở chân trang. PDF có 6 trang đầu không đánh số. Các số 01–08 ở tên tệp là thứ tự sơ đồ. Hình 3.4, 3.8 và 4.2 dành cho ảnh giao diện và đồ thị nên số hình trong báo cáo có khoảng cách.

Ba lưu đồ 3.3, 3.5 và 4.1 dùng Đ cho nhánh đúng, S cho nhánh sai. Ở Hình 3.7, `opt` chỉ bước có điều kiện, `break` dừng xử lý yêu cầu và `alt` tách các kết quả thay thế.

Muốn chỉnh một khối hoặc mũi tên, mở tệp Draw.io tương ứng. Sau khi chỉnh, xuất lại SVG, thay ảnh trong bản sao Word và cập nhật danh mục hình trước khi xuất PDF. Báo cáo hiện dùng ảnh kết xuất từ các SVG, rộng 15 cm trên trang A4. Cột nguồn trong bảng đối chiếu tệp chỉ tới bản lưu lịch sử để truy nguyên. Dùng các bản ở bảng trên cho v15.

## 3. Đối chiếu và tái lập

Mở PowerShell từ BAN_GIAO_V15. Lệnh `kiem_tra.py` đọc mã băm, tính lại số đếm và đối chiếu từng ô của cả hai tệp Word với mã lập bảng. Việc này kiểm tra nhất quán nội bộ, không phải chữ ký số. Sau khi sửa báo cáo hãy kiểm tra lại trên bản gốc giải nén riêng.

Bộ 635 kiểm thử của bản bàn giao dùng Python 3.12, Node.js trên PATH và các gói thử. Bài kiểm tra tracker đọc video trong bộ mẫu và yêu cầu ID qua ba lần dùng một khung. Nếu thiếu video, kiểm thử sẽ thất bại.

```powershell
Set-Location .\01_HE_THONG
& .\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
node --version
& .\.venv\Scripts\python.exe -B -m pytest -W error::pytest.PytestReturnNotNoneWarning -q -p no:cacheprovider
Set-Location ..
```

Bộ lệnh dưới đây giả định đã tạo `.venv` trong 01_HE_THONG. Từng lệnh ghi vào đường dẫn mới tính từ lần chạy, không ghi thay kết quả đã chốt. Chỉ chạy thí nghiệm tốc độ khi không có phép đo khác đang sử dụng máy. Ghi tải nền và tùy chọn CPU nếu so sánh.

```powershell
$py = (Resolve-Path .\01_HE_THONG\.venv\Scripts\python.exe).Path
$run = Join-Path $PWD ("do_lai_" + (Get-Date -Format yyyyMMdd_HHmmss))
New-Item -ItemType Directory -Path $run
& $py -B .\02_THUC_NGHIEM\bang.py "$run\bang.csv"
& $py -B .\02_THUC_NGHIEM\tong_hop_gt14.py .\02_THUC_NGHIEM\du_lieu\gt14 "$run\cham_lai"

& $py -B .\02_THUC_NGHIEM\toc_do.py "$run\may_tinh"
```

- Chấm lại từ dữ liệu trong gói bằng `bang.py` để lập bảng và `tong_hop_gt14.py` để ghép lại nhãn từ hộp theo thời gian. Đối chiếu các tệp sinh ra với `02_THUC_NGHIEM/du_lieu/gt14/`. Các tệp dev, holdout và bộ so sánh cũ chỉ để truy nguyên.
- Muốn chạy lại mạng từ đầu, đặt thư mục chứa 11 MP4 H01–H11 cạnh BAN_GIAO_V15 và đặt tên là “ground truth”. Ba MP4 còn lại đã có trong gói. Chạy hai lệnh dưới từ cùng phiên PowerShell. Nếu một mã băm sai, dừng và kiểm tra nguồn dữ liệu. Phiên bản thư viện khác có thể dẫn tới khác biệt trong dự đoán.

```powershell
& $py -B .\02_THUC_NGHIEM\chay_gt14.py "$run\moi" --media "..\ground truth"
& $py -B .\02_THUC_NGHIEM\tong_hop_gt14.py "$run\moi" "$run\diem_moi"
```

- `toc_do.py` chạy một lượt 300 giây rồi hai tiến trình đồng thời 60 giây trên máy tính. Mỗi tiến trình có kho tạm tách biệt. Không diễn giải trường thời gian bao ngoài tiến trình thành thời lượng đọc khung. Bảng 13 dùng thời gian của vòng xử lý. Không cộng CPU toàn máy của hai tiến trình.
- Chấm lại ảnh từ đầu và tính đối chứng YOLO26n cần kho riêng. Các lệnh sau áp dụng khi BAN_GIAO_V15 nằm tại gốc dự án ban đầu, chưa di chuyển dữ liệu. Đối chiếu `nguon/SHA256SUMS` trước khi dùng các ZIP gốc. Không tải bản mô hình trùng tên từ Internet.

```powershell
& $py -m pip install pycocotools==2.0.11
$data = (Resolve-Path ..\data\datasets\v15_1_final).Path
$other = (Resolve-Path ..\artifacts\runs\audit_26_6_29\pack_b\models\B_26n.onnx).Path
& $py -B .\02_THUC_NGHIEM\anh.py $data "$run\anh"
& $py -B .\02_THUC_NGHIEM\doi_chieu_gt14.py $other "$run\doi_chieu" --media "..\ground truth"
```

Để tạo gói Pi 4 từ 01_HE_THONG, chạy `py -3.12 -B docs/doi_chung_pi4_v15/dong_goi.py`. Bộ tạo đã được kiểm tra bằng chính bản rút gọn. Mã ZIP đối chiếu nằm trong `PI4_DOI_CHUNG.zip.sha256`. Chỉ gửi gói cần thiết cho người cùng nhóm đã được phép sử dụng. Trước khi nhập kết quả, chạy `py -3.12 -B deploy/pi4/compare_scales.py verify "ĐƯỜNG_DẪN_ZIP_KẾT_QUẢ"`. Kiểm tra đạt theo từng lượt, bao gồm P95 ≤ 500 ms, nhịp tối thiểu 1,98 Hz và tốc độ nguồn tối thiểu 23,76 FPS.

### Đọc Bảng 4.4 và tái lập thí nghiệm loại bỏ từng thành phần

Hai phần nằm ở trang 2 của bộ 14 bảng và trang in 21 của báo cáo. Cả hai dùng 14 video mô phỏng, giữ nguyên nhãn, ROI, trọng số và phép ghép một–một theo IoU trung vị ≥ 0,50. Các tổng TP, FP và FN được cộng trên cả bộ trước khi tính P, R, F1. Độ trễ tính từ đầu khoảng nhãn tới lần xác nhận đầu tiên trên từng TP, sau đó lấy trung vị. Đây là thời gian nguồn video. Khung đầu tiên mang mốc 1/24 giây. Các phương án có thể bắt được những tập TP khác nhau.

**Phần 4a** giữ năm dòng đã công bố. Ba dòng đầu đếm hộp. Dòng gom ID chỉ giữ các quan sát thỏa điều kiện không gian, điểm từ 0,25 và có ID ByteTrack. Hệ thống đầy đủ giữ mọi quan sát thật trên đường bám để chấm, gồm cả các điểm duy trì thấp hơn. Vì thế, hai dòng cuối thay đổi cả dữ liệu bám vết và cách xác nhận. Ở H03_08, phần đơn giản dùng 9 quan sát, phần đầy đủ có 19. Nếu chỉ xét 9 mốc chung, cả hai có IoU trung vị 0,5117. H06_07 có đủ 20 mốc ở cả hai cách nhưng tọa độ khác nhau. Cả hai đường bám gần nhãn đều đã xác nhận, vẫn tính FP và FN theo ngưỡng 0,50. Xem [đối chiếu khung bao](02_THUC_NGHIEM/du_lieu/gt14/ablation/localization.csv).

**Phần 4b** giữ nguyên 81 đường bám của hệ thống đầy đủ, gồm ID, mốc quan sát, tọa độ hộp, điểm và tỷ lệ giao. Kiểm tra mã băm từng video trước khi so sánh. Hai cách báo ngay là đối chứng tổng hợp, thay nhiều điều kiện xác minh. Một ID được báo từ quan sát đầu đạt điều kiện không gian, với hoặc không có yêu cầu điểm ≥ 0,25. Lịch sử dùng để ghép vẫn bao gồm mọi quan sát. So với báo ngay ở ngưỡng 0,25, xác minh đầy đủ bỏ hai cảnh báo dư tại H02 và H14, cùng ID 10 trong từng video. Số TP giữ nguyên. Thời gian chờ tăng từ 0,042 lên 3,042 giây theo trung vị.

- Khi bỏ riêng mốc tích lũy 3 giây, vẫn yêu cầu đứng yên và giữ cửa sổ mật độ 7 mẫu. Chọn 0 giây trong cấu hình thông thường sẽ chuyển sang đếm khung nên thí nghiệm chỉ vô hiệu hóa phép so thời gian. Trễ giảm 0,5 giây, số đếm giữ nguyên.
- Khi bỏ riêng mức 75%, vẫn cần tích lũy đủ 3 giây. Khi bỏ quyết định chuyển động và đứng yên, vẫn giữ xác minh ROI. Cờ lọc chuyển động trong cấu hình thông thường chi phối cả ROI, nên công cụ thí nghiệm chỉ thay kết quả quyết định của bộ lọc trong bộ nhớ và hoàn nguyên sau mỗi lượt. Ba đối chứng này chỉ đánh giá quyết định. Không dùng thời gian CPU của chúng để ước lượng tốc độ khi gỡ mã.
- Xác minh ROI là bước kiểm tra bổ sung khi điểm trung bình dưới 0,40. So dòng tắt xác minh ROI với dòng đầy đủ để xét riêng ROI. Để xét riêng ngưỡng 0,40, so hai dòng đều tắt ROI. Bỏ tiếp ngưỡng 0,40 làm TP tăng từ 61 lên 64 và FP từ 3 lên 5. So với hệ thống đầy đủ, cấu hình bỏ cả hai có thêm 1 TP và 1 FP.
- Mẫu ngắn, các nhãn đều kéo dài trọn 10 giây. Chưa đủ căn cứ kết luận về người bê biển, biển dừng tạm hay tần suất báo sai ngoài đường. Thử tắt CLAHE cho cùng điểm vì bộ gốc không kích hoạt CLAHE lần nào. Chống trùng theo vị trí là bước sau xác nhận. Muốn đánh giá bước đó phải xem số lần phát sau chống trùng, không suy từ F1 theo ID.

**Các đối chứng bổ sung** nằm trong [tệp mở bằng Excel](02_THUC_NGHIEM/du_lieu/gt14/ablation/doi_chieu.csv). Cột đối chứng chỉ rõ cấu hình mốc. Chênh F1 tính từ số chưa làm tròn. Tắt chuyển cỡ, EMA, giữ hộp, nối ID, ngưỡng theo vùng, hạ điểm duy trì, CLAHE hoặc từng điều kiện không gian có thể thay đổi đầu vào xác minh, nên không gộp các dòng đó vào 4b. Khi bỏ mốc giao 30%, hộp vẫn phải có diện tích giao dương. Đặt điểm duy trì bằng 0,22 thay đổi cả ngưỡng lấy ứng viên cho ByteTrack và lượt xác minh. Đếm trước khi chống trùng để chấm, không ghi hồ sơ vào cơ sở dữ liệu trong thí nghiệm.

**Tái lập** [Nhật ký](02_THUC_NGHIEM/du_lieu/gt14/ablation/run.json) lưu 16 cấu hình gồm mốc đầy đủ và 15 phép thay đổi, 224 lượt từ MP4. [Tổng hợp](02_THUC_NGHIEM/du_lieu/gt14/ablation/metrics.csv) thêm 28 kết quả báo ngay từ lịch sử đã có. Xem [từng video](02_THUC_NGHIEM/du_lieu/gt14/ablation/by_video.csv), [từng biển](02_THUC_NGHIEM/du_lieu/gt14/ablation/by_object.csv) hoặc [dòng đổi kết quả](02_THUC_NGHIEM/du_lieu/gt14/ablation/changes.csv). ID chỉ có nghĩa trong từng video và phương án. Cột trống ở dòng cảnh báo dư biểu thị cảnh báo không xuất hiện ở bên so sánh.

Dùng PowerShell từ thư mục BAN_GIAO_V15 với biến `$py` và `$run` như trên. Chỉ cần lệnh sau để chấm lại từ gói đã giải nén bằng môi trường của dự án.

```powershell
& $py -B .\02_THUC_NGHIEM\cham_ablation.py .\02_THUC_NGHIEM\du_lieu\gt14\ablation "$run\cham_bang4"
```

Để chạy lại từ MP4, cần thêm 11 video bên ngoài như hướng dẫn GT14. Mỗi lệnh ghi vào một thư mục mới.

```powershell
& $py -B .\02_THUC_NGHIEM\chay_ablation.py "$run\do_bang4" --media "..\ground truth"
& $py -B .\02_THUC_NGHIEM\cham_ablation.py "$run\do_bang4" "$run\ket_qua_bang4"
```

Lượt gốc, lượt 640 cố định và lượt tắt xác minh ROI được kiểm tra lại với các quan sát và cảnh báo đã đóng gói. Nếu khác phiên bản thư viện làm dự đoán thay đổi, công cụ sẽ dừng để đối chiếu trước khi sử dụng kết quả mới.

## 4. Diễn tập hai người trong bảy phút

Đây là phân vai đề xuất. Phụ lục B của báo cáo để phần đóng góp thực tế cho từng người xác nhận, không suy diễn từ phân vai này.

| Thời gian | Người đề xuất | Mở và giải thích |
|---|---|---|
| 0–1 phút | Năng | Hình 3.2. Một biển dưới đất có thể cần kiểm tra. Biển treo cao nằm ngoài phạm vi. |
| 1–2 phút | Tuấn | Hình 3.4 và 3.5. Vẽ ROI, chỉ ba điểm đáy, giải thích vì sao tại 2 Hz cần bảy mẫu liên tiếp để tích lũy 3 giây. |
| 2–4 phút | Cả hai | Phát tệp mẫu. Mở Dashboard, đối chiếu ảnh gốc và ảnh cắt, kiểm tra SHA-256. Chỉ thao tác duyệt trên DB thử. Phát lại để minh họa chống trùng. |
| 4–5 phút | Năng | Bảng 4.1 và 4.9. Đọc 528/597 ở cấp hộp test và 63/76 ở cấp biển trên video. Hai phép đo khác nhau. |
| 5–6 phút | Tuấn | Mở ví dụ H03_08 và Bảng 4.12. Nêu một trường hợp khung lệch và một trường hợp vượt thời gian xử lý. |
| 6–7 phút | Cả hai | Nêu hạn chế video mô phỏng, thiếu đối chứng Pi, điều kiện để đo trên camera mới. |

**Năm câu hỏi cần trả lời được**

1. *Vì sao dùng YOLO11n?* F1 valid ở điểm đã chọn cao nhất trong bốn mô hình. Trên 14 video, YOLO11n đạt 63 TP, 4 FP và 13 FN. YOLO26n đạt 60 TP, 5 FP và 16 FN. YOLO26n có AP50–95 valid cao hơn và nhanh hơn khi đo ảnh trên Pi. Chưa đủ bằng chứng chọn cho mọi thiết bị.
2. *Vì sao dùng 30% mà chấm 50%?* 30% là phần diện tích hộp trong vỉa hè, có thêm điểm đáy. 50% là mức giao trên hợp giữa dự đoán và nhãn để ghép đúng biển. Hai phép chia khác nhau. Bảng 4.5 cho thấy giảm từ 30% xuống 20% bắt thêm H03_05 nhưng báo nhầm H07_06.
3. *Bốn FP có phải là bốn lần báo nhầm người hay xe?* Bốn ID gần biển dương nhưng trung vị chỉ 0,440–0,491. Quy tắc vẫn tính 4 FP và 4 trong 13 FN. Chưa có thẩm định độc lập để sửa kết quả nghiệp vụ.
4. *Đạt 2 Hz sao vẫn chưa đạt?* Tệp đọc đều có thể bù thời gian ở lượt nhanh. P95 đo thời gian thường gặp ở phần chậm của phân bố. Pi vượt 119,678 ms so với ngân sách. Năm phút lặp tệp chưa chứng minh độ bền ngoài đường.
5. *Số liệu có kiểm tra lại được không?* Mở H03_05 trong `02_THUC_NGHIEM/du_lieu/gt14/objects.csv`, xem ID 6 trong `full/H03.json` của traces.zip trong cùng thư mục. IoU với nhãn đạt 0,650 nhưng giao vỉa hè chỉ 20,5–27,1%. Trạng thái NORMAL tạo một FN. Chạy `kiem_tra.py` để đối chiếu các bảng.

## 5. Trước khi in và nộp

- Xác nhận với giảng viên việc dùng YOLOv8n làm mốc, chọn YOLO11n, dùng video mô phỏng và thử hai tiến trình tệp trên PC. Chưa đủ căn cứ coi đó là hoàn thành yêu cầu video thật và giám sát đồng thời nhiều camera.
- Điền MSSV của Đinh Văn Tuấn, giảng viên, bộ môn, thời gian, phần việc thực tế và chữ ký. Đối chiếu mẫu chính thức của đơn vị. Bản này tham khảo đề cương và mẫu ĐATN năm 2025 do nhóm cung cấp. Chưa có văn bản riêng xác nhận đầy đủ 12 nguyên tắc được nhắc trong trao đổi.
- Dùng bản sao Word để sửa nội dung. Chọn Ctrl+A rồi F9 và cập nhật cả mục lục, danh mục hình và bảng. Xuất lại PDF, rà số trang và chữ ký trước khi in. Không chỉnh số trong một bản mà quên cập nhật bản còn lại.
- Kho gốc và lịch sử giữ riêng. Mục tiêu là giảm số tệp cần mở cho buổi bảo vệ, không thay thế hoặc xóa nguồn nghiên cứu. Bản sao an toàn lưu riêng ngoài thư mục dự án. Kiểm kê có 56.511 tệp, 291 bản SQLite đã kiểm tra tính toàn vẹn, còn 253 đường dẫn trong `artifacts/runs` bị từ chối truy cập. Môi trường ảo, thông tin tài khoản và lịch sử Git nằm ngoài phạm vi sao lưu này.
