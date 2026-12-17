# Mục 19.1 — Kiểm toán tài liệu trước bảo vệ DATN20224083

**Ngày 17/12/2026.** Mốc kiểm tra `efe6349`, bản chạy v2.0 mục 18 tại `9c931ce`. Chỉ lập biên bản. Chưa sửa tệp gốc, thay mô hình, cập nhật số liệu lịch sử hay đẩy GitHub.

**Ưu tiên sửa kịch bản trình diễn trước.** Lời thoại trong lộ trình ôn thi và tệp tài khoản có thể khiến người trình bày tìm nút đăng nhập nhanh đã bỏ, hứa có che mặt rồi mở một ảnh nguyên mặt, hoặc chạy lệnh chỉ kiểm tra nhưng lại tưởng đã cài dịch vụ.

[Tra cứu và mở từng tài liệu](tra_cuu.html) · [Danh mục 87 tệp](danh_muc.csv) · [Đích liên kết](lien_ket.csv) · [Thành viên ZIP](tai_lieu_trong_zip.csv) · [Số kiểm tra](doi_chieu.json) · [Nhật ký pytest](pytest.txt)

## 1. Nên dùng gì ngay bây giờ?

| Việc cần làm | Nguồn ưu tiên | Giới hạn |
|---|---|---|
| Tập demo và duyệt hồ sơ | [Hướng dẫn mục 18](../muc_18/HUONG_DAN.md) và [biên bản duyệt](../muc_18/review.json) | Dùng một thư mục phiên mới cho mỗi lần tập. Cùng phiên phải trỏ đúng DB và thư mục ảnh |
| Trích kết quả vào báo cáo | [Báo cáo mục 18](../muc_18/bao_cao.md), [bảng số liệu](../muc_18/so_lieu.csv) và [29 vị trí](../muc_18/signs.csv) | Giữ cùng đơn vị chấm, tập dữ liệu và cấu hình |
| Giải thích thuật toán | [Luồng xử lý](../../overview/AI_PROJECT_OVERVIEW.md) và [cấu hình](../../../configs/settings.yaml) | Kiểm tra hàm hiện tại khi dùng số dòng trong giáo trình cũ |
| Tra nguồn video và giới hạn | [Nguồn video](../../overview/nguon_video.md) và [giới hạn](../../overview/known_limitations.md) | Tất cả clip đánh giá là mô phỏng theo khai báo. Không có phép đo hiện trường |
| Trình bày hướng triển khai Pi 4 | [README Pi 4](../../../deploy/pi4/README_PI4.md) | Mô tả quy trình. Các giá trị CPU đã đo ở mục 18 thuộc máy Windows |

[SỐ LIỆU THỰC NGHIỆM: doi_chieu.json, mục release, video_files và pytest] Không có thay đổi giữa hai commit đối với `main.py`, `src/`, `configs/`, `models/`, `tests/` và thư mục báo cáo 18. Mã băm của 106 tệp khớp danh mục ở cả workspace và gói phát hành. Đã kiểm CRC, SHA-256 của ZIP và 24 tệp tham chiếu trong phép chạy bảy cảnh. Đây là đối chiếu nội dung tệp.

## 2. Mười tệp cần sửa trước khi sử dụng

Số thứ tự bên dưới tính theo **tệp**, gồm hai định dạng của cùng Báo cáo 3. Số bảng Word đếm từ đầu tài liệu, kể cả bảng dùng bố trí tiêu đề. Trang PDF tính từ 1.

| STT | Tệp và vị trí | Vấn đề và hậu quả | Cách xử lý đề xuất |
|---|---|---|---|
| 1 | [Lộ trình ôn thi](../../study_guides/LO_TRINH_ON_THI_BAO_VE_15_01.md), dòng 14, 59, 79–81, 89–90, 103, 106, 113, 131, 158 | Lời thoại hứa tự che mặt, nhắc 34 bài kiểm thử, giảm 99,1% spam và ROI tốn 0% CPU. Khi mở giao diện hoặc hỏi cách đo, các khẳng định này không đứng vững | Sửa ngay lời thoại dòng 103, 106 và 131. Dùng các đối chiếu A, D, E, F bên dưới |
| 2 | [Tài khoản và lệnh chạy](../../../taikhoan%26terminal/Tai_Khoan_RBAC_va_Lenh_Terminal_Trien_Khai.docx), bảng 3, 7–10, 12 | Hướng dẫn nhập nhanh tài khoản, hứa che mặt, đưa lệnh kiểm tra thay cho lệnh cài dịch vụ Pi 4 và mở lại hồ sơ vừa xác nhận. Có thể làm gián đoạn buổi demo | Theo A, B, C. Dùng cảnh 01 và DB riêng. Không chiếu bảng tài khoản |
| 3 | [Báo cáo 3 Word](../../../baocao_chuyende/Bao_Cao_3_Bang_Chung_Phap_Ly_Bao_Mat_va_Web_RBAC.docx), mục 1, 2.1, 3.1, 4.2, 4.3, 5 | Lẫn phép đếm với hiệu quả nhân lực, quy tắc chống trùng hồ sơ đã cũ, diễn giải quá phạm vi của SHA-256 và nhật ký | Sửa bản Word trước theo mục 3. So lại các bảng và hình |
| 4 | [Báo cáo 3 PDF](../../../baocao_chuyende/Bao_Cao_3_Bang_Chung_Phap_Ly_Bao_Mat_va_Web_RBAC.pdf), trang 1–6 | Có cùng bất nhất với Word. Trang 5 có thông tin đăng nhập mẫu. Trang 6 đã ghi rõ chưa tích hợp làm mờ | Không chiếu trang 5 hiện tại. Xuất lại từ bản Word sau khi duyệt, giữ đoạn giới hạn đúng ở trang 6 |
| 5 | [Bổ trợ ngày 01 V3](../../../tailieuhoc30ngay/Tài%20liệu%20Bổ%20trợ%20Ngày%2001%20V3%20-%20Giải%20mã%20từng%20dòng%20code%20cho%20người%20từ%20con%20số%200.pdf), trang 5 | Gán làm mờ cho `recorder.record()`, hiểu trả về True là luôn có bản ghi mới | Ghi rõ trường hợp hồ sơ đã có. Đối chiếu A và D |
| 6 | [Giáo trình ngày 01 V5](../../../tailieuhocgemini/DATN20224083_Ngay_01_V5_Local_9c931ce1.pdf), trang 13, phần C | Mẫu nói gọi `track_frame` ở mỗi khung đọc được, dễ làm người nghe hiểu 24 FPS tương ứng 24 lần chạy AI mỗi giây | Đổi thành “Ở mỗi khung được chọn để suy luận, hệ thống gọi track_frame”. Xem D |
| 7 | [Prompt gia sư 34 ngày](../../prompts/PROMPT_GIA_SU_34_NGAY_DATN20224083_THEO_FORM.md), dòng 62–63 | Đề cương còn YuNet và nhóm video thật. Dùng lại dễ sinh bài giảng sai | Ghi rõ tính năng cũ và ba nhóm video AI theo A, F |
| 8 | [Prompt ôn từng ngày](../../prompts/PROMPT_GIA_SU_ON_THI_BAO_VE_TUNG_NGAY_15_01.md), dòng 37 | Vẫn yêu cầu dạy YuNet trong khối lưu bằng chứng | Chuyển sang ba lớp ảnh, phạm vi băm và giới hạn riêng tư theo A |
| 9 | [Prompt review ZIP](../../prompts/PROMPT_REVIEW_AI_CHO_FILE_ZIP.md), dòng 37–38, 61 | Định hướng phản biện theo YOLOv8n và Face Blurring. Người nhận có thể chấm nhầm phiên bản | Trỏ đến `ObjectTracker`, YOLO26n, bằng chứng và giới hạn đã đo theo A, G |
| 10 | [Prompt tuần 9–11](../../prompts/PROMPT_NHAN_XET_BAO_CAO_TUAN_9_11.md), dòng 3, 7 | Yêu cầu một DOCX không có trong workspace. Không thể tái lập yêu cầu này từ kho hiện tại | Đánh dấu dùng cho đợt cũ hoặc yêu cầu người dùng chọn tài liệu đầu vào. Không tự gán Báo cáo 3 thay thế |

[SỐ LIỆU THỰC NGHIỆM: danh_muc.csv, lien_ket.csv] Phân loại còn lại gồm 9 tệp dùng chính, 25 tệp tham chiếu có điều kiện, 24 tệp lịch sử, 16 tệp học tập và 3 tệp mẫu. Các nhãn dùng để chọn tài liệu, không xác nhận từng câu trong một tệp đều đúng.

## 3. Căn cứ kỹ thuật và câu trả lời khi bị hỏi

### A. Khi lưu một cảnh báo, hệ thống giữ lại những gì?

[ĐÃ XÁC MINH TRONG CODE: main.py:355–365,387–389, src/evidence/recorder.py:21–52, src/evidence/saver.py:77–106,135–194, src/database/db.py:253–296]

- Cấu hình mặc định lưu JPEG từ khung chưa vẽ, ảnh cắt và ảnh toàn cảnh có chú thích khi ghi hồ sơ mới thành công. Không tự che mặt hay biển số. Tệp JPEG đã qua mã hóa. Không dùng từ “nguyên bản” theo nghĩa giữ nguyên byte luồng video.
- `record()` có thể trả True khi đã có hồ sơ. Chỉ riêng trạng thái `CONFIRMED` chưa đảm bảo có thêm hàng trong DB. Có kiểm tra trùng và nhánh xử lý lỗi ghi.
- Mã băm đầy đủ trong SQLite dùng cho ảnh `records`. Trên ảnh có chú thích, `RawSHA` là 10 ký tự đầu của mã băm JPEG gốc. Băm ba lớp trong công cụ kiểm thử là phép kiểm tra bổ sung. Thay câu “phát hiện mọi chỉnh sửa ảnh” bằng “đối chiếu ảnh có lớp phủ với giá trị lưu trong CSDL”.
- Báo cáo 3 trang 1–2 có con số 0,854 ms cho ảnh 426,9 KB. Chưa xác lập nhật ký đo tương ứng trong bộ mục 18. Giữ cùng nguồn đo cũ nếu có, không trình bày như số đo lại.

### B. Vì sao có thể chạy sai hướng dẫn demo Pi 4?

[ĐÃ XÁC MINH TRONG CODE: deploy/pi4/install_services.sh:2–13,41–55, deploy/pi4/setup_pi4.sh:30–40, main.py:66–91,169–190,562–565]

| Hướng dẫn Word | Hành vi thực tế | Đề nghị |
|---|---|---|
| Bảng 9 nói bộ cài kiểm tra YuNet | Bước kiểm tra hiện nêu ONNX CPU, ROI, Dashboard, WAL, ba ảnh và SHA-256 | Bỏ YuNet |
| Bảng 10 dùng lệnh không đối số để cài dịch vụ | Script chạy nhánh kiểm tra rồi thoát. Truyền trực tiếp URL cũng không đúng cú pháp | Dùng `bash deploy/pi4/install_services.sh --check` để kiểm tra. Cú pháp cài là `bash deploy/pi4/install_services.sh --install "$HOME/camera.json"` sau khi chuẩn bị tệp theo README Pi 4 |
| Bảng 7 dùng `--edge` | Cờ này vẫn có hiệu lực. Cấu hình mặc định sử dụng skip 2. Mục 18 dùng `--edge-roi` trên nguồn và đa giác phù hợp | Ghi tên phép thử cạnh lệnh. Không áp kết quả của cấu hình này cho cấu hình kia |

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Chỉ đọc script và đối chiếu kiểm thử. Chưa cài dịch vụ hoặc đo thiết bị ARM64 trong mục 19.1.

### C. Quyền duyệt và cách xác định cùng một vụ việc

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:2027–2038,4586–4597,4778–4816, src/database/db.py:92–103,230–231,316–330,575–612, src/incident.py:4–19]

- Hộp đăng nhập có hai ô nhập, **Chỉ xem** và **Đăng nhập**. Không có ba nút điền nhanh. Khi tập, bác bỏ hồ sơ 2 với lý do rồi để đội trưởng mở lại. Lưu ý trạng thái `confirmed` khác `dismissed` hoặc `resolved`.
- Báo cáo 3 trang 4 ghi biên 30 px hoặc 15%. Trong CSDL, hai hộp phải cùng camera, IoU ít nhất 0,40 và độ lệch tâm trên mỗi trục không vượt 35% kích thước lớn hơn theo trục đó. `pending` và `confirmed` không hết hạn mặc định. Với `dismissed`, cửa sổ mặc định là 24 giờ từ lần duyệt, dùng thời gian hồ sơ khi thiếu. Cooldown bộ xác minh là bước riêng.
- `busy_timeout` mặc định 10.000 ms, đường chèn hồ sơ đặt lại 250 ms trước `BEGIN IMMEDIATE`. Tránh trả lời rằng mọi lần ghi đều đợi tối đa 10 giây.
- Tài khoản thông thường lấy danh tính duyệt từ phiên. Đường tương thích PIN khi cấu hình có ngoại lệ cho danh tính hiển thị. Nhật ký ứng dụng ghi thêm dòng vào SQLite. Chưa chứng minh chống sửa khi người có quyền thay đổi cả tệp và CSDL.

[SỐ LIỆU THỰC NGHIỆM: [review.json](../muc_18/review.json)] Bốn thao tác được ghi nhật ký trên bản sao. Thử thay ảnh có lớp phủ phát hiện mã băm sai. Không có phép đo loại bỏ hoàn toàn nguy cơ ra quyết định sai như ngụ ý ở Báo cáo 3 trang 2. Các trường địa điểm trong [nhãn video](../../../configs/video_ground_truth.json) để trống, nên không khẳng định đã thu CCTV tại Hà Nội.

### D. Tốc độ đọc, suy luận và thời gian xác nhận

[ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:26–30,43–47, main.py:346–365,456–457, src/utils/fps_tracker.py:11–25, src/tracking/verifier.py:139–168,258–285, src/camera/stream_reader.py:23–24,146–149,177–185]

- Ở 24 khung nguồn/giây video, `skip=2` chọn một trong ba khung, tương ứng 8 lượt AI/giây video. `skip=11` chọn một trong 12 khung, tương ứng 2 lượt. Phải tích lũy 3 giây quan sát hợp lệ. Nếu liên tục thì tối thiểu 25 hoặc 7 mẫu tương ứng. Hộp giữ tạm không được cộng thời gian như quan sát thật.
- Ngưỡng 0,6 giây trong luồng trực tiếp áp dụng riêng cho tuổi khung chờ và khoảng cách giữa hai lần giải mã thành công. Mốc 1,5 giây liên quan đến chuỗi quan sát từng ID. Không đổi cấu hình dựa vào việc thấy hai số này khác nhau.
- Dòng tổng kết CLI in FPS làm trơn cuối phiên. Khi báo cáo toàn phiên, dùng số khung hoặc lượt AI chia thời gian đo thực. Không lấy FPS nguồn thay cho tốc độ chạy mô hình.

[SỐ LIỆU THỰC NGHIỆM: [run.json](../muc_18/skip11/run.json), [summary.json](../muc_18/skip11/summary.json)] 600 giây video lặp mất 623,33 giây. 14.400 khung và 1.200 lượt suy luận tương ứng 23,10 khung nguồn/s và 1,93 lượt AI/s. CPU tiến trình 32,32% trên i5-10300H. Có 4 hồ sơ mới, 0 lỗi ghi, 0 lần tầng ghi báo trùng. Cảnh ban ngày có 0 lượt CLAHE. Chưa đo tải đêm kéo dài hay hoạt động 24/7.

### E. Các con số không nên đưa vào lời kết

[SỐ LIỆU THỰC NGHIỆM: [benchmark cũ](../../../artifacts/evaluation/benchmark_report.md), [lượt 100 khung ONNX](../muc_12_6f5cbfe/final_onnx.md), [thử tải cũ](../BAO_CAO_STRESS_TEST_MULTI_ROI_SYNTHETIC.md), [thử tải mục 18](../muc_18/evaluation/synthetic_stress_test_results.json)]

| Câu dễ bị hỏi lại | Điều kiểm tra được | Cách trình bày |
|---|---|---|
| “Giảm 99,1% báo nhiễu hoặc công việc cán bộ” | Báo cáo 3 trang 2 dùng 339 → 3. Bảng 7.3 trong báo cáo ONNX mục 12 ghi 439 lượt hộp thỏa điều kiện không gian → 4 sự kiện mới. Cả hai tỷ lệ chênh lệch khi làm tròn có thể cùng là 99,1% | Nêu số đếm và đơn vị của một lần chạy. Không có nhãn FP hoặc phép đo thời gian làm việc trong benchmark |
| “ROI tốn 0% CPU” | Lượt ONNX mục 12 ghi 0,86 ms ở bước không gian và 2,09 ms ở bước vẽ. Đây là thời gian bước xử lý, không phải % CPU | “Dùng đa giác đã cấu hình để xét hình học, không cần chạy mô hình phân đoạn trên từng khung” |
| “Bật các kỹ thuật làm tăng cảnh báo từ 24 lên 26” | Báo cáo 11/12 ghi 27 track xác nhận và 26 cảnh báo. Mục 18 ghi 26 và 26. Ba clip không có nhãn đối chiếu | Ghi ngày chạy và số đếm. Không quy đổi thành mức tăng độ chính xác hay đóng góp riêng của từng kỹ thuật |

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/benchmark.py:465–480, src/violation/checker.py:67–84, src/roi/geometry.py:69–73, configs/settings.yaml:37–39] Với cấu hình hiện tại, ít nhất **một** trong ba điểm đáy phải nằm trong vùng, trên biên hoặc cách biên ra ngoài tối đa 15 px. Phần giao với chính vùng đó phải chiếm từ 30% diện tích hộp. Không cộng diện tích từ nhiều vùng.

### F. Kết quả đã có và phạm vi của từng phép đo

[SỐ LIỆU THỰC NGHIỆM: [đối chiếu tại mục 19.1](doi_chieu.json), [kết quả theo nhãn](../muc_18/evaluation.json), [vị trí và lượt xác nhận](../muc_18/signs.csv)]

| Nguồn | Có thể trình bày | Không suy ra |
|---|---|---|
| 3 clip có nhãn, 30 giây, toàn khung skip 2 | ROI B, 16 nhãn, 21 track, 18 dòng chấm. 13 TP, 2 FP, 1 FN, 2 TN. Precision 86,67%, Recall 92,86%, F1 = 26/29 = **89,66%** (làm tròn). ROI A có F1 85,71% | F1 của chế độ cắt ROI hoặc độ chính xác camera ngoài đường |
| 3 clip thử tải, 30 giây | 26 sự kiện sau chống trùng ở mục 18 | Precision, Recall hay F1 |
| 7 cảnh hồi quy, 68 giây, `--edge-roi`, skip 11 | 16/16 vị trí dự kiến có cảnh báo, 0/8 đối chứng, 5 vị trí tách riêng. Biển 03.1 giữ xác nhận 4/14 lượt, 05.2 giữ 10/14 từ giây 3 | 100% chính xác, theo dõi liên tục mọi biển hoặc khả năng hoạt động trong mưa |
| 20 MP4 được Git theo dõi | 13 mã băm khác nhau. Bảy tệp trong `7_mau_test_video/` trùng byte với bảy đầu vào ở `data/videos/` | 20 cảnh độc lập hay 60 cảnh mới từ tệp lặp |

Hai FP là cảnh báo chưa được ghép nhãn. FN `V2_OBJ_8` có cửa sổ 2,63 giây và vẫn được tính. Một TN không ghép được track. Khi dùng [báo cáo hệ thống cũ](../../../artifacts/evaluation/system_eval_report.md) cần lưu ý dòng 2, 35 mô tả phiên bản khác. Tệp Markdown và JSON cùng thư mục có thể thuộc hai đợt khác nhau.

[SỐ LIỆU THỰC NGHIỆM: [pytest.txt](pytest.txt), [phạm vi thu thập](doi_chieu.json), [lệnh tái lập](../muc_18/tai_lap.md)] Ngày 17/12/2026 chạy lại bộ kết hợp, **357 đạt**. Trong đó có 311 ca từ `tests/` và 46 ca từ các tệp kiểm thử mục 14–18, lần lượt 6, 12, 12, 6, 10. Tệp `tests/test_audit_regressions.py` đóng góp 13 ca đã có trong 311. Số 33 hoặc 34 đạt và 1 bỏ qua thuộc tài liệu cũ. Không cộng các lần chạy lại.

### G. Phiên bản mô hình và bộ dữ liệu

[ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:17–22, src/tracking/tracker.py:130–133,314–337, data/datasets/v13_clean/data.yaml:4–10, data/datasets/v13_7/data.yaml:2–7]

[SỐ LIỆU THỰC NGHIỆM: [đếm tệp và so mã băm](doi_chieu.json), [test ảnh](../../../artifacts/experiments/model_comparison/results/all_models_test_direct.json), [mục 13.7](../muc_13_7/bao_cao.md), [validation 13.9](../muc_13_9/validation.json)]

- Bản chạy dùng YOLO26n. SHA-256 của `models/best.pt` khớp trọng số thí nghiệm `yolo26n_960`. Cả PT và ONNX khớp mốc 13.9. Không thấy căn cứ gọi đây là mô hình vừa huấn luyện trên `v13_7`.
- Đếm lại `v13_clean` có 2.674 ảnh, 8.097 hộp. `v13_7` có 2.566 ảnh, 7.676 hộp. Trong cả hai tập, test có 267 ảnh, 718 hộp nhưng chỉ 146 tiền tố tên trước `.rf.`. Không phát hiện trùng tiền tố giữa các phần chia của cùng bộ. Phép kiểm tra tên không chứng minh độc lập về cảnh.
- PT trên **test v13_clean** ở 960 px có mAP50 88,65% và mAP50–95 63,56%. ONNX trên **valid v13_7** gồm 257 ảnh, 704 hộp có mAP50–95 58,23% ở 640 px và 62,76% ở 960 px. Không trừ hai kết quả khác tập để kết luận mức suy giảm khi xuất ONNX.
- [Bảng kết quả Word](../../../Bang_ket_qua_de_xuat_DATN_CCTV.docx) là mẫu đề xuất gồm 14 bảng. Bảng 1 ghi YOLOv8n. Bảng 6 khảo sát số khung trong khi cấu hình chạy đang dùng giây. Bảng 9–13 có các thí nghiệm theo camera, phần cứng và đối chứng chưa được chứng minh bằng lượt chạy mục 18. Không điền số giả định hoặc dùng 0 thay cho chưa đo.

## 4. Tài liệu lịch sử và liên kết

[SỐ LIỆU THỰC NGHIỆM: [danh sách liên kết](lien_ket.csv), [thành viên ZIP](tai_lieu_trong_zip.csv)]

| Nguồn dễ nhầm | Thiếu đích trong dự án | Đường dẫn tuyệt đối còn mở được trên máy | Ngoài dự án, chưa kiểm tra |
|---|---:|---:|---:|
| [Tiến độ FINAL](../BAO_CAO_TIEN_DO_DATN_FINAL.md) | 18 | 1 | 0 |
| [Kiểm tra train “mới nhất”](../kiem_tra_so_lieu_train_moi_nhat.md) | 16 | 5 | 5 |
| [Lộ trình ôn bảo vệ](../../study_guides/LO_TRINH_ON_THI_BAO_VE_15_01.md) | 7 | 40 | 0 |
| **Tổng lượt liên kết** | **41** | **46** | **5** |

- `FINAL` dòng 1–5, 14–17, 23–34 là kết quả YOLOv8n v8, ngày 06/10/2026, test 55 ảnh. Không dùng tệp `models/best.pt` hiện nay như trọng số của báo cáo cũ. Nên chú thích mốc và giữ nguyên số liệu gốc.
- Tài liệu “mới nhất” dòng 50–54 trỏ tới nhật ký riêng ngoài kho. Nên trích JSON hoặc log đi cùng đúng phép thử. Không tự thay bằng kết quả của lần chạy khác.
- Lộ trình dòng 29, 151 nhắc `src/detection/detector.py` hai lần. Xem `src/tracking/tracker.py`. Dòng 170, 173 chuyển sang `src/camera/stream_reader.py`, `src/dashboard/web_app.py`. Dòng 174 có ba tệp đánh giá không tồn tại. Dùng `src/evaluation/evaluate_videos.py` cho phép chấm video, không suy diễn rằng đã quét ngưỡng.
- Trong các ZIP có 12 thành viên tài liệu, 5 trùng byte với tệp trực tiếp. Mục 07 còn một báo cáo lưu trữ có tên “VIDEO_THAT”. Mục 13.2B trong ZIP là hồ sơ đề xuất ở thời điểm rà nhãn. Giữ chúng như lịch sử, tránh dùng tên tệp để xác nhận nguồn video hoặc trạng thái cuối của dataset.

## 5. Phạm vi và cách kiểm tra

[SỐ LIỆU THỰC NGHIỆM: [danh_muc.csv](danh_muc.csv), [doi_chieu.json](doi_chieu.json)] Kiểm kê 54 Markdown, 10 HTML, 3 DOCX, 19 PDF và 1 README dạng TXT của dự án. Trích văn bản 398/398 trang PDF và đọc nội dung, bảng Word theo vị trí. Quét tên phiên bản, số đo, đường dẫn, trạng thái và từ khóa, sau đó kiểm tra ngữ cảnh các điểm có nguy cơ dùng sai. Đối chiếu trực tiếp với mã, cấu hình, kết quả JSON, CSV và thử lại pytest. Không chạy lại huấn luyện, suy luận đầy đủ 13 video hay phép đo 10 phút ở mục này.

Kiểm tra 575 lượt liên kết tệp tĩnh trong Markdown và HTML. Có 483 đích tương đối tồn tại, cộng các lượt trong bảng trên. Không tính URL web, neo nội trang, liên kết tạo bằng JavaScript hoặc tên tệp chỉ nằm trong đoạn văn. Không mở đường dẫn riêng bên ngoài dự án. Tách các tài liệu trong ZIP, chỉ kiểm tên, nội dung chọn lọc và mã băm. Không tính thư viện, kỹ năng của công cụ, nhật ký thô và dữ liệu máy đọc vào 87 tài liệu.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Đây là kiểm toán tính nhất quán kỹ thuật theo phạm vi trên. Chưa thẩm định văn bản pháp luật, nguồn học thuật bên ngoài, nội dung mọi ảnh nhúng hoặc từng câu của 398 trang. Chưa có luận văn hoàn chỉnh hoặc slide PPTX để đối chiếu trong danh mục. Không công bố mật khẩu mẫu trong biên bản này.

**Sau khi duyệt, nên sửa lộ trình ôn, tệp tài khoản và Báo cáo 3 trước.** Tiếp theo là hai giáo trình và bốn prompt. Giữ các bản lịch sử theo mốc. Mục 19.2 chưa triển khai.
