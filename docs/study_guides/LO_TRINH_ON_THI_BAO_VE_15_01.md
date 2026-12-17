# Lộ trình ôn bảo vệ DATN20224083 ngày 15/01/2027

**34 ngày ôn từ 12/12/2026 đến 14/01/2027.** Mỗi tuần kết thúc bằng một bài tập nói hoặc thao tác. Bản trình diễn v2.0 dùng [hướng dẫn mục 18](../reports/muc_18/HUONG_DAN.md). Các mốc đo dưới đây thuộc máy Windows và video mô phỏng bằng AI.

**Câu mở đầu gợi ý** “Em xây dựng hệ thống hỗ trợ cán bộ rà soát biển quảng cáo trên vỉa hè từ một camera cố định. Phần mềm tìm biển, theo dõi vị trí và lưu ảnh khi đủ điều kiện. Người duyệt đối chiếu bối cảnh rồi quyết định cách xử lý hồ sơ.”

```mermaid
flowchart LR
    W1["12–18/12 · Dữ liệu và mô hình"] --> W2["19–25/12 · Theo dõi và ROI"]
    W2 --> W3["26/12–01/01 · Hồ sơ và phân quyền"]
    W3 --> W4["02–08/01 · Đọc số liệu"]
    W4 --> W5["09–14/01 · Diễn tập"]
```

## Tuần 1 · Kiến trúc, dữ liệu và YOLO26n

| Ngày | Việc cần làm | Nguồn để kiểm tra |
|---|---|---|
| 12–13/12 | Vẽ năm bước từ đọc khung, nhận diện và bám vết, xét vị trí, xác minh thời gian đến lập hồ sơ. Nêu một trường hợp cần người kiểm tra giấy phép hoặc ranh giới. | [Kiến trúc](../overview/AI_PROJECT_OVERVIEW.md), [điểm vào](../../main.py) |
| 14–15/12 | Phân biệt ảnh huấn luyện với video kiểm thử. Đếm ảnh và hộp theo từng tập. Cùng tiền tố tên có thể là các biến thể của một ảnh. Khác tên chưa đủ để khẳng định độc lập về cảnh. | [Kiểm kê dữ liệu](../reports/muc_19_1/doi_chieu.json), [nguồn video](../overview/nguon_video.md) |
| 16–17/12 | Tìm cách `ObjectTracker` chọn trọng số, nhận hộp YOLO26n và gọi ByteTrack. So sánh kết quả ảnh tĩnh cùng tập ở 640 và 960 px. Phân biệt mô hình PyTorch (PT) và bản xuất ONNX. | [Bộ theo dõi](../../src/tracking/tracker.py), [test PT](../../artifacts/experiments/model_comparison/results/all_models_test_direct.json), [valid ONNX](../reports/muc_13_9/validation.json) |
| 18/12 | Theo một tham số từ YAML qua hàm nạp đến CLI. Giải thích vì sao mặc định bỏ 2 khung, còn `--edge-roi` lấy mức 11 và cần ROI đúng nguồn. | [Cấu hình](../../configs/settings.yaml), [bộ nạp](../../src/utils/config_loader.py), [CLI](../../main.py) |

**Tự kiểm trong 2 phút** Vẽ lại đường đi của một khung hình. Chỉ chỗ có thể bỏ qua suy luận và chỗ cần khung chưa vẽ để lưu ảnh.

## Tuần 2 · Theo dõi, hình học và thời gian

| Ngày | Câu hỏi cần trả lời | Nguồn để kiểm tra |
|---|---|---|
| 19–20/12 | Vì sao có nhiều ngưỡng? ByteTrack dùng 0,20 và 0,08 cho hai vòng ghép. Lớp lọc của dự án có ngưỡng kích hoạt 0,22, sàn trong vùng 0,20 và ngoài vùng 0,45. Phân biệt nối lại ID với giữ hộp tạm để hiển thị. | [ByteTrack](../../configs/bytetrack_custom.yaml), [theo dõi](../../src/tracking/tracker.py), [phiên bám vết](../../src/tracking/session_bytetrack.py) |
| 21–22/12 | Theo dấu các nhánh làm mượt EMA (α = 0,45), tăng tương phản CLAHE khi độ sáng dưới 65 và xét tăng kích thước từ 640 lên 960 px theo chu kỳ 16 lượt khi có độ tin cậy thấp. Chỉ ra nhánh thực sự chạy trên một cảnh. | [Cấu hình](../../configs/settings.yaml), [cắt ROI](../../src/tracking/roi_crop.py), [lần thử ban ngày](../reports/muc_18/skip11/summary.json) |
| 23/12 | Thử vẽ một hộp cắt hai vùng. Với từng vùng riêng, phần giao chiếm ít nhất 30% **diện tích hộp** và ít nhất một trong ba điểm đáy trái, giữa, phải nằm trong vùng hoặc cách biên ra ngoài tối đa 15 px. Không cộng diện tích qua hai vùng. | [Điểm đáy](../../src/roi/geometry.py), [xét giao](../../src/violation/checker.py), [đa giác](../../src/roi/roi_manager.py) |
| 24/12 | Giải thích vì sao biển do người khiêng có thể bị loại. Ngưỡng cơ sở là 35 px/s và 40 px trong cửa sổ 1 giây, có điều chỉnh theo kích thước hộp. Xác nhận cần 3 giây quan sát hợp lệ, tỷ lệ mẫu hợp lệ tối thiểu 75% và độ tin cậy trung bình tối thiểu 0,40. Hộp giữ tạm không được cộng thời gian. | [Chuyển động](../../src/tracking/motion_filter.py), [xác minh](../../src/tracking/verifier.py), [kiểm thử thời gian](../../tests/test_observation_time.py) |
| 25/12 | Chạy `python -m pytest tests/test_audit_regressions.py -v` trong môi trường dự án. Chọn hai trong 13 ca và giải thích lỗi chúng ngăn tái diễn. | [13 ca hồi quy](../../tests/test_audit_regressions.py) |

**Tự kiểm** Nguồn 24 FPS, bỏ 2 khung sau mỗi lượt suy luận cho 8 lượt mỗi giây video. Bỏ 11 khung cho 2 lượt. Quan sát liên tục từ giây 0 đến giây 3 cần tối thiểu 25 hoặc 7 mẫu tương ứng. Thử bỏ một mẫu giữa chuỗi và giải thích vì sao không được cộng cả khoảng bị che.

## Tuần 3 · Hồ sơ, phân quyền và vận hành

| Ngày | Việc cần làm | Nguồn để kiểm tra |
|---|---|---|
| 26–27/12 | Phân biệt luồng trực tiếp với đọc tệp. Luồng nền giữ khung mới nhất. Mốc 0,6 giây dùng cho độ cũ của khung và gián đoạn giải mã. Mốc 1,5 giây dành cho quan sát từng ID. Khi kết nối lại, thời gian đợi bắt đầu từ 2 giây, nhân 1,5 và giới hạn 30 giây. YAML đặt tối đa 10 lần thử. | [Đầu đọc](../../src/camera/stream_reader.py), [YAML](../../configs/settings.yaml), [kiểm thử luồng](../../tests/test_live_stream.py) |
| 28/12 | Tìm ba lớp JPEG. Phân biệt 10 ký tự đầu RawSHA trên ảnh có lớp phủ với mã SHA-256 đầy đủ của chính ảnh có lớp phủ trong SQLite. Không có bước tự che mặt hoặc biển số. | [Lưu ảnh](../../src/evidence/saver.py), [ghi hồ sơ](../../src/evidence/recorder.py), [xác minh](../../src/database/db.py) |
| 29–30/12 | Thử ba vai trò theo kịch bản tuần 5. Phân biệt trạng thái AI `CONFIRMED` với quyết định của người duyệt `confirmed`. Đọc cách kiểm tra trạng thái cũ để tránh hai người ghi đè quyết định. | [Máy chủ](../../src/dashboard/web_app.py), [nút duyệt](../../src/dashboard/review.js), [lịch sử diễn tập](../reports/muc_18/review.json) |
| 31/12–01/01 | Nêu điều đã thử trên Windows và điều cần đo lại trên bo ARM64. Trên Pi, `bash deploy/pi4/install_services.sh --check` chỉ kiểm tra. Cần tệp camera JSON và `--install` để cài dịch vụ. Hai dịch vụ dùng `Restart=on-failure`. | [Hướng dẫn Pi 4](../../deploy/pi4/README_PI4.md), [trình cài](../../deploy/pi4/install_services.sh), [đo phần cứng](../../deploy/pi4/benchmark_pi4.py) |

**Tự kiểm** Giải thích vì sao cùng một biển qua nửa đêm có thể vẫn chỉ có một hồ sơ. Với cùng camera, [hàm so hộp](../../src/incident.py) yêu cầu IoU ≥ 0,40 và độ lệch tâm trên mỗi trục ≤ 35% kích thước lớn hơn theo trục đó. Hồ sơ chờ duyệt hoặc đã xác nhận tiếp tục chặn trùng. Hồ sơ đã bác bỏ có cửa sổ mặc định 24 giờ. Cơ chế này tách biệt với thời gian chờ 60 giây của bộ xác minh.

## Tuần 4 · Chọn số liệu cho báo cáo và slide

**02–04/01** Ghi rõ mẫu số, phiên bản mô hình và chế độ chạy dưới mỗi bảng. Mở [bảng số liệu mục 18](../reports/muc_18/so_lieu.csv) và [đối chiếu mục 19.1](../reports/muc_19_1/doi_chieu.json) trước khi chép số.

| Phép thử | Kết quả và phạm vi | Nguồn |
|---|---|---|
| Dữ liệu ảnh | `v13_clean` có 2.674 ảnh (2.140/267/267) và 8.097 hộp. `v13_7` có 2.566 ảnh (2.042/257/267) và 7.676 hộp. Hai tập test cùng có 267 ảnh và 718 hộp. Chưa có căn cứ nói đã huấn luyện lại trên bản 13.7. | [Đối chiếu trọng số và dữ liệu](../reports/muc_19_1/doi_chieu.json) |
| YOLO26n PT, test v13_clean | 960 px, mAP50 **88,65%**, mAP50–95 **63,56%**. | [Kết quả test](../../artifacts/experiments/model_comparison/results/all_models_test_direct.json) |
| ONNX, valid v13_7 | 257 ảnh, 704 hộp. mAP50–95 là **58,23%** ở 640 px và **62,76%** ở 960 px. Khác tập chấm với dòng PT. | [Lần đo 13.9](../reports/muc_13_9/validation.json) |
| 3 clip AI có nhãn, 30 giây | Toàn khung, skip 2. ROI B có 16 nhãn, 21 track, 18 dòng chấm. 13 TP, 2 FP, 1 FN, 2 TN. Precision 13/15 = **86,67%**, Recall 13/14 = **92,86%**, F1 = 26/29 = **89,66%**. ROI A cho F1 **85,71%** trên cùng ba clip. | [Kết quả hệ thống](../reports/muc_18/evaluation.json) |
| 3 clip thử tải, 30 giây | 26 cảnh báo sau chống trùng. Thiếu nhãn để tính F1. | [Thử tải](../reports/muc_18/evaluation/synthetic_stress_test_results.json) |
| 7 cảnh hồi quy, 68 giây | Cắt ROI, skip 11. Có cảnh báo ở 16/16 vị trí dự kiến, 0/8 đối chứng, 5 vị trí chưa kết luận. Biển 03.1 chỉ giữ xác nhận 4/14 lượt kể từ giây thứ 3. | [29 vị trí](../reports/muc_18/signs.csv) |
| Thử bền ngắn trên i5-10300H | Cảnh 01 lặp 60 lần thành 600 giây. Xử lý mất **623,33 giây**. 14.400 khung nguồn, 1.200 lượt AI, tương ứng **23,10 khung/s** và **1,93 lượt AI/s**. Có 4 hồ sơ. Chưa theo kịp toàn bộ tệp ở 24 FPS. | [Số đo](../reports/muc_18/skip11/summary.json) |
| Kiểm thử phần mềm | 311 ca trong `tests/` đã bao gồm 13 ca hồi quy. Thêm 46 ca mục 14–18 thành **357 ca đạt**. | [Nhật ký](../reports/muc_19_1/pytest.txt), [lệnh đầy đủ](../reports/muc_18/tai_lap.md) |

**05–06/01** Tập thuyết trình theo sáu phần trong 10–12 phút. Dành một slide cho từng nhóm video nếu cần.

1. Bài toán và quyết định con người cần thực hiện.
2. Kiến trúc năm tầng và lựa chọn mô hình cho CPU.
3. Ví dụ hình học, chuyển động, thời gian xác nhận và che khuất.
4. Cách đọc ba lớp ảnh, phạm vi mã băm và phân quyền.
5. Kết quả ảnh, ba nhóm video và phép lặp cảnh 01.
6. Sai số, giới hạn mô phỏng và kế hoạch đo Pi 4.

**07–08/01** Soát [giới hạn nghiên cứu](../overview/known_limitations.md). Khi nói về [benchmark 100 khung](../reports/muc_12_6f5cbfe/final_onnx.md), dùng đúng đơn vị “439 lượt hộp thỏa điều kiện không gian, 4 sự kiện mới”. Muốn đo tỷ lệ giảm báo sai cần so FP trên cùng dữ liệu có nhãn. Muốn đo thời gian tiết kiệm cho người duyệt cần đo thời gian làm việc.

## Tuần 5 · Luyện phản biện và trình diễn

### Kịch bản 5 phút cho ngày 09–12/01

**Chuẩn bị trước khi chiếu** Ở thư mục chứa `main.py`, dùng một cửa sổ PowerShell, Python 3.12 và môi trường đã cài [thư viện](../../requirements.txt). Dùng lại đúng biến `$run` cho hai lệnh cùng phiên. Khi tập lại từ đầu, tạo phiên mới. Dừng nếu lệnh đầu báo lỗi.

```powershell
$py = '.\.venv\Scripts\python.exe'
$run = "artifacts/runs/demo-" + [guid]::NewGuid().ToString("N")
$clip = 'data/videos/gemini_generated_video_144e1ad8.mp4'
$roi = 'configs/roi_gemini_generated_video_144e1ad8.json'
& $py main.py --mode monitor --edge-roi --source $clip --config $roi --db "$run/case.db" --evidence-dir "$run/ev" --headless
```

Đợi clip chạy hết, kiểm tra có 4 hồ sơ và 12 JPEG. Có thể bỏ `--headless` để xem khung có lớp phủ khi chạy. Lệnh tiếp theo mở giao diện trên chính dữ liệu vừa tạo.

```powershell
& $py main.py --mode dashboard --port 8501 --db "$run/case.db" --evidence-dir "$run/ev"
```

Mở [Dashboard cục bộ](http://127.0.0.1:8501). Tài khoản mẫu chỉ khởi tạo khi bảng người dùng trống, xem `default_users` trong [db.py](../../src/database/db.py) trước buổi tập. Nhập thủ công, không chiếu thông tin đăng nhập. Nếu thấy số hồ sơ khác, kiểm tra đường dẫn phiên và bộ lọc trước khi tiếp tục.

| Thời gian | Thao tác | Lời trình bày gợi ý |
|---|---|---|
| 0:00–0:45 | Đăng nhập cán bộ, mở **Hồ sơ → Chờ duyệt**. Chỉ bốn vị trí trên ảnh. | “Đây là cảnh 01 do AI tạo. Sau khi xét vị trí và thời gian, hệ thống chuyển bốn đề xuất cho người duyệt.” |
| 0:45–1:45 | Ở hồ sơ 1, chọn **So ảnh gốc**, đóng hộp đối chiếu và chọn **Kiểm tra SHA-256**. | “Bên trái có đa giác và hộp biển. Bên phải là khung chưa vẽ. Nút kiểm tra băm lại ảnh bên trái và so với dữ liệu đã lưu. Ảnh vẫn có thể chứa mặt người và biển số.” |
| 1:45–3:00 | Chọn **Xác nhận** hồ sơ 1. **Bác bỏ** hồ sơ 2 và chọn lý do minh họa. Qua **Đã xác nhận**, chọn **Đánh dấu đã xử lý** cho hồ sơ 1. | “Đây là quyết định mô phỏng để thử quy trình. Người duyệt có thể bác bỏ đề xuất, kể cả khi thuật toán đã xác nhận đủ thời gian.” |
| 3:00–4:15 | Đăng xuất, vào vai quản trị để chỉ quyền xem hồ sơ. Đăng xuất, vào vai đội trưởng. Chọn **Đã bác bỏ → hồ sơ 2 → Mở lại hồ sơ**. | “Quản trị viên cấu hình hệ thống. Cán bộ xét hồ sơ. Đội trưởng có quyền mở lại trường hợp đã bác bỏ.” |
| 4:15–5:00 | Đối chiếu **Kiểm toán** và bộ lọc hồ sơ. Kết quả dự kiến còn 3 chờ duyệt, 1 đã xử lý. | “Bốn lần đổi trạng thái có nhật ký. Để minh họa sai mã băm, em dùng kết quả thử trên bản sao và giữ nguyên tệp của phiên trình diễn.” |

Nguồn [kiểm thử quyết định và ảnh bản sao](../reports/muc_18/review.json). Dùng Ctrl+C để dừng Dashboard. Nếu thiếu thời gian, mở [ảnh đối chiếu](../reports/muc_18/So_anh_18.png) và [ảnh màn hình](../reports/muc_18/Dashboard_18.png), nói rõ đây là kết quả lưu từ lần chạy trước.

### Mười hai câu hỏi để tập trả lời trong 30–45 giây

1. **Vì sao chọn YOLO26n?** Em ưu tiên chạy trên CPU và đã thử cả PT lẫn ONNX. Trên 267 ảnh test, PT ở 960 px đạt mAP50 88,65%. Độ chính xác phát hiện ảnh và khả năng lập hồ sơ đúng là hai phép đo khác nhau. Để đổi mô hình, em sẽ đo trên cùng đầu vào, cùng thiết bị và cùng quy tắc chấm.
2. **Vì sao vẽ ROI bằng tay?** Camera cố định cho phép đánh dấu vùng cần quan sát một lần. Kiểm tra đa giác có chi phí xử lý và vẫn phụ thuộc góc lắp. Nếu camera bị lệch, cần kiểm tra lại vùng trước khi dùng kết quả. Đa giác không xác định quyền sử dụng đất.
3. **Vì sao chưa đọc chữ trên biển?** Quy tắc hiện tại dùng hình học, độ tĩnh và thời gian. Hồ sơ có ảnh cắt để xem nội dung khi đủ nét. Nếu cần tìm kiếm bằng chữ, em sẽ thử OCR trên hồ sơ mới và đo thêm thời gian, RAM cùng tỷ lệ đọc sai.
4. **Bị che khuất có được cộng thời gian không?** Bộ theo dõi có thể giữ hộp tạm. Bộ xác minh chỉ tính khoảng giữa hai lượt quan sát hợp lệ liên tiếp, có giới hạn theo chu kỳ suy luận. Nếu mất dấu, phần bị che không được tính. Nguy cơ còn lại là đứt vết hoặc xác nhận muộn.
5. **Xe chở biển dừng 30 giây có thể bị báo nhầm không?** Có. Ngưỡng 3 giây phục vụ clip ngắn và không phân biệt được mọi lý do dừng. Em sẽ bổ sung ca dừng tạm, thử nhiều ngưỡng trên video dài và đo số báo sai trên mỗi camera mỗi ngày. Người duyệt vẫn cần xem bối cảnh.
6. **Có đủ căn cứ nói chạy liên tục nhiều tháng không?** Em đã thử một cảnh lặp trong 10 phút video. Bộ đọc có cơ chế kết nối lại, bộ theo dõi dọn vết cũ và SQLite dùng WAL. Cần thử mất mạng, đầy ổ đĩa, nhiệt độ và mức sử dụng bộ nhớ trong thời gian dài hơn trên thiết bị đích.
7. **Hai FP và một FN là gì?** Hai cảnh báo chưa ghép được nhãn là track 4 ở video 2 và track 5 ở video 3. Em tính cả hai là FP và cần kiểm tra lại nhãn. Nhãn V2_OBJ_8 dài 2,63 giây, ngắn hơn 3 giây. Em vẫn giữ FN và chưa đủ căn cứ quy toàn bộ lỗi cho bộ đếm.
8. **Thay đa giác có làm kết quả thiên lệch?** Có nguy cơ nếu dùng cùng cảnh để điều chỉnh rồi chấm. Em công bố cả hai kết quả trên cùng bộ nhãn. Khi đổi ROI của clip 1, F1 tăng từ 85,71% lên 89,66%. Để đánh giá khả năng áp dụng, cần chốt trước ROI và chấm trên cảnh chưa dùng để chỉnh.
9. **Có bao nhiêu video độc lập?** Có 13 nội dung mô phỏng khác nhau theo mã băm. Ba clip có nhãn dùng tính F1, ba clip thử tải và bảy cảnh dùng hồi quy. Việc lặp cảnh 01 chỉ kéo dài thời gian thử. Chưa có cơ sở suy rộng ra CCTV thực địa.
10. **Pi 4 chạy được bao nhiêu FPS?** Em chưa đo trên Pi 4. Với 24 khung nguồn mỗi giây và skip 11, mục tiêu là hai lần suy luận mỗi giây video. Trên i5-10300H, lượt lặp 600 giây mất 623,33 giây, trung bình 1,93 lượt AI mỗi giây thực. Em sẽ đo lại bằng bộ công cụ ARM64.
11. **Nếu ảnh hoặc cơ sở dữ liệu bị sửa thì sao?** Phép thử thay đổi bản sao của ảnh có lớp phủ trả về `HASH_MISMATCH_TAMPERED`. Nếu cả ảnh lẫn mã tham chiếu cùng bị thay, đối chiếu cục bộ không đủ để kết luận. Ảnh chưa tự ẩn danh. Khi trình chiếu em chỉ dùng cảnh mô phỏng.
12. **Ai có thể thay đổi quyết định?** Tài khoản quản trị không được duyệt. Cán bộ hoặc đội trưởng có thể xét hồ sơ, chỉ đội trưởng mở lại hồ sơ đã đóng trên giao diện. Máy chủ kiểm tra vai trò và trạng thái cũ. Nhật ký SQLite hỗ trợ truy vết nhưng còn phụ thuộc quyền truy cập máy chủ.

### Kiểm tra ngày 13–14/01

- [ ] Chạy thử khi ngắt mạng ngoài, bấm giờ và kiểm tra ảnh, vai trò, bộ lọc, cổng 8501.
- [ ] Dùng một phiên mới để chuẩn bị 4 hồ sơ chờ duyệt. Ghi lại đường dẫn `$run` để có thể mở lại đúng phiên.
- [ ] Chuẩn bị ảnh dự phòng, [báo cáo mục 18](../reports/muc_18/bao_cao.md) và bảng số liệu. Đóng tài liệu tài khoản trước khi chiếu.
- [ ] Tập trả lời hai câu về dữ liệu mô phỏng và giới hạn Pi 4. Tránh sửa mô hình hoặc ngưỡng sát giờ bảo vệ.

## Phụ lục · Mở mã nguồn theo câu hỏi

| Câu hỏi | Tệp cần xem |
|---|---|
| Dữ liệu đi từ video đến cảnh báo thế nào? | [Danh mục video](../../src/video_catalog.py), [đọc khung](../../src/camera/stream_reader.py), [theo dõi](../../src/tracking/tracker.py), [xác minh](../../src/tracking/verifier.py) |
| Vì sao chân biển ở ngoài mà vẫn có cảnh báo? | [Vẽ ROI](../../src/roi_drawer.py), [quản lý ROI](../../src/roi/roi_manager.py), [dung sai](../../src/roi/geometry.py), [tỷ lệ giao](../../src/violation/checker.py) |
| Vì sao tốc độ hiển thị khác số lượt AI? | [Tính FPS](../../src/utils/fps_tracker.py), [vẽ kết quả](../../src/utils/visualizer.py), [vòng lặp](../../main.py) |
| Khi nào ghi thêm một hồ sơ? | [Bộ ghi](../../src/evidence/recorder.py), [so hộp](../../src/incident.py), [SQLite](../../src/database/db.py), [lưu JPEG](../../src/evidence/saver.py) |
| Phân quyền và bảo vệ nguồn camera ở đâu? | [API](../../src/dashboard/web_app.py), [giao diện xét duyệt](../../src/dashboard/review.js), [che thông tin URL](../../src/utils/security.py) |
| Tính F1 và đo tải thế nào? | [Đánh giá video](../../src/evaluation/evaluate_videos.py), [ghép nhãn](../../src/evaluation/scoring.py), [benchmark](../../src/evaluation/benchmark.py), [thử tải](../../src/evaluation/stress_test_synthetic.py) |
| Tìm quy trình chuẩn bị dữ liệu ở đâu? | [Kiểm tra nhãn](../../scripts/dataset/verify_annotations.py), [ảnh gần trùng](../../scripts/verify_perceptual_hash.py), [huấn luyện](../../scripts/train_colab.py), [test ảnh](../../scripts/eval_test_set.py) |
| Muốn chạy lại các phép kiểm tra? | [Thư mục kiểm thử](../../tests/), [tái lập mục 18](../reports/muc_18/tai_lap.md), [phạm vi kiểm toán](../reports/muc_19_1/bao_cao.md) |
