# Kế hoạch viết Chương 3 — Phân tích và thiết kế hệ thống

**Đề tài** · Phát hiện biển quảng cáo/biển hiệu lấn chiếm vỉa hè qua camera an ninh CCTV cố định

**Mốc đối chiếu** · Ứng dụng v2.1, mã nguồn `fc57e79`, bộ sơ đồ trên máy từ 23.1 đến 23.8, báo cáo thực nghiệm 22.6.1 và Ground Truth v1.1. Các số 23.x là mã thư mục. Khi viết, dùng số hình theo chương.

**Câu hỏi xuyên suốt** · Từ một biển xuất hiện trong khung hình, hệ thống dựa vào đâu để tạo đúng một hồ sơ có thể kiểm tra, ai được quyết định và quyết định được lưu như thế nào?

## 1. Phạm vi và mạch viết

[Hai chương đã sửa](Chuong_1_va_2_DATN_CCTV_v2.docx) kết thúc ở cơ sở thuật toán và các chỉ số đánh giá. Chương 3 đi theo một tình huống xuyên suốt. Một biển xuất hiện trong vùng vỉa hè, người mang biển dừng lại, đặt biển xuống rồi rời đi. Phân tích sự khác biệt giữa lúc biển đang di chuyển, lúc đã đặt ổn định và lúc có đủ bằng chứng để tạo hồ sơ. Đây là tình huống minh họa thiết kế, không gán số liệu đo hoặc mã video cho ví dụ này.

| Chương | Câu hỏi cần trả lời | Tài liệu sử dụng |
|---|---|---|
| 2 | Các thuật toán và chỉ số có cơ sở gì? | Dẫn lại Hình 2.7, Hình 2.8, Bảng 2.3 và phương trình liên quan khi cần. |
| 3 | Các khối phối hợp ra sao, khi nào tạo hồ sơ, ai có quyền xử lý? | Hình 3.1–3.6, ba bảng thiết kế, các quy tắc và trường hợp ngoại lệ. |
| 4 | Cài đặt, huấn luyện, cấu hình và vận hành thế nào? | [Hình 4.1 – Huấn luyện AI](So_do_khoi/23.7_Huan_luyen_AI/Huan_luyen_AI.svg), [Hình 4.2 – Triển khai](So_do_khoi/23.8_So_do_trien_khai/So_do_trien_khai.svg) và ảnh chụp thật giao diện. |
| 5 | Kết quả đo được đến đâu và hệ thống sai ở đâu? | [Bộ 14 bảng](docs/reports/muc_22_6_1/Bang_ket_qua_DATN_22_6_1.docx), dữ liệu gốc và phân tích phạm vi áp dụng. |

**Dung lượng dự kiến** · 14–17 trang gồm sáu hình và ba bảng. Điều chỉnh theo độ đọc được khi dàn trang A4. Mỗi hình cần có câu dẫn, chú thích và đoạn giải thích một quyết định thiết kế cụ thể. Giữ nét, màu và tên khối của bộ sơ đồ hiện có. Dùng tệp SVG khi chèn vào Word, kiểm tra lại chữ trong bản PDF in đen trắng.

## 2. Đề cương chi tiết

### 3.1. Phân tích yêu cầu hệ thống · khoảng 2 trang

- **3.1.1. Đầu vào, đầu ra và giới hạn bài toán.** Nguồn video có góc nhìn cố định, đa giác vỉa hè gắn với nguồn và thời gian nguồn. Đầu ra là hồ sơ nghi vấn kèm ảnh để người có thẩm quyền kiểm tra. Hộp bao hai chiều chỉ ước lượng vị trí chân biển. Trình bày rủi ro che khuất, phối cảnh và biển treo.
- **3.1.2. Tác nhân và chức năng.** Dẫn [Hình 3.1 – Sơ đồ ca sử dụng](So_do_khoi/23.1_Use_Case/Use_Case.svg). Phân biệt khách chỉ xem với ba vai trò tài khoản. Dùng một ví dụ để làm rõ vì sao quản trị viên được lưu ROI nhưng không được quyết định hồ sơ.
- **3.1.3. Yêu cầu vận hành.** Chuyển tám tiêu chí Chương 1 thành yêu cầu có thể kiểm tra. Phân biệt yêu cầu thiết kế, chức năng đã triển khai và nội dung đã có phép đo. Không tự đặt thêm chỉ tiêu nghiệm thu.

**Bảng 3.1 – Phân quyền theo chức năng.** Các cột gồm chức năng, người chỉ xem, cán bộ thẩm định, đội trưởng, quản trị viên. Nhóm các quyền xem video, truy cập và xử lý hồ sơ, mở lại, tải MP4, lưu ROI, quản lý tài khoản, xem nhật ký và đánh giá. Nếu trùng với Hình 3.1, chỉ đưa những thao tác dễ nhầm quyền vào bảng.

Đối chiếu [ma trận ca sử dụng](So_do_khoi/23.1_Use_Case/Doi_chieu_va_cau_hoi.md) và [phân quyền web](src/dashboard/web_app.py).

### 3.2. Thiết kế kiến trúc tổng thể · khoảng 2 trang

- **3.2.1. Các khối chức năng.** Dùng [Hình 3.2 – Sơ đồ khối tổng thể](So_do_khoi/23.2_So_do_khoi_tong_the/So_do_khoi.svg). Lần theo luồng nguồn video → xử lý ảnh và theo dõi → kiểm tra điều kiện → lưu bằng chứng → xét duyệt.
- **3.2.2. Dữ liệu trao đổi giữa các khối.** Ghi rõ nơi sinh mã vết bám, hệ tọa độ hộp, thời gian nguồn, nơi đọc ROI, nơi lưu ảnh và nơi lưu thông tin hồ sơ. Phân biệt ID bám vết trong phiên với ID hồ sơ trong cơ sở dữ liệu.
- **3.2.3. Luồng giám sát và luồng xem video.** Chỉ rõ phạm vi của bộ theo dõi trong từng luồng. Việc phát lại video trên web không tự chứng minh rằng đã có hồ sơ được ghi bởi tiến trình giám sát.

Đối chiếu [thuyết minh kiến trúc](So_do_khoi/23.2_So_do_khoi_tong_the/Doi_chieu_va_cau_hoi.md), [chương trình giám sát](main.py) và [ứng dụng web](src/dashboard/web_app.py).

### 3.3. Thiết kế quy trình xử lý video · khoảng 2–3 trang

- **3.3.1. Khởi tạo nguồn và vùng giám sát.** Trình bày cách chọn ROI theo nguồn, bảo toàn tọa độ khi cắt ảnh và quy đổi hộp về khung hình gốc trước khi kiểm tra hình học.
- **3.3.2. Lịch suy luận và theo dõi.** Dùng [Hình 3.3 – Lưu đồ xử lý video](So_do_khoi/23.3_Luu_do_xu_ly_video/Luu_do_xu_ly_video.svg). Giải thích lượt suy luận 640 px, điều kiện chuyển sang 960 px theo mục 2.7.4, vai trò YOLO26n và ByteTrack. Phân biệt khung hình đọc được, lượt chạy mô hình và quan sát thực có ID.
- **3.3.3. Xử lý gián đoạn.** Nêu cách xử lý khi bỏ qua suy luận, tạm mất dấu, chờ khung hình, kết thúc tệp hoặc có bước nhảy thời gian. Hộp giữ lại để hiển thị không cộng thời gian xác nhận. Kết mục bằng dữ liệu của một đối tượng được chuyển sang mục 3.4.

Đối chiếu [các nhánh xử lý](So_do_khoi/23.3_Luu_do_xu_ly_video/Doi_chieu_va_cau_hoi.md), [bộ theo dõi](src/tracking/tracker.py), [cắt ROI](src/tracking/roi_crop.py) và [tham số ByteTrack](configs/bytetrack_custom.yaml).

### 3.4. Thiết kế cơ chế xác định dấu hiệu lấn chiếm và tạo cảnh báo · khoảng 4–5 trang

Đây là phần trọng tâm. [Hình 3.4 – Lưu đồ xác định lấn chiếm](So_do_khoi/23.4_Luu_do_xac_dinh_lan_chiem/Luu_do_xac_dinh_lan_chiem.svg) triển khai chi tiết bước kiểm tra từng đối tượng của Hình 3.3. Hình 2.8 đã giải thích các trạng thái. Ở đây cần giải thích dữ liệu nào làm thay đổi trạng thái và khi nào được ghi hồ sơ.

- **3.4.1. Kiểm tra quan sát và vị trí.** Dùng quan sát mới, có ID hợp lệ. Với cùng một đa giác, ít nhất một trong ba điểm đáy phải đạt điều kiện vị trí có dung sai 15 px và phần diện tích hộp giao ROI phải đạt từ 30%. Ví dụ minh họa, hai ROI riêng rẽ mỗi vùng giao 20% đều không đạt. Mô tả dung sai khi biển dao động sát biên.
- **3.4.2. Kiểm tra chuyển động.** Khi phát hiện chuyển động, xóa phần đã tích lũy và giữ trạng thái nghi vấn với lý do di chuyển. Phân biệt dấu hiệu đứng yên với việc tạm không quan sát được biển.
- **3.4.3. Xác nhận theo thời gian.** Giải thích riêng thời gian tích lũy, mật độ quan sát hợp lệ, thời gian đứng yên và độ tin cậy trung bình. Hai điều kiện 3 giây và 2 giây có thể được thỏa mãn đồng thời. Không cộng thành 5 giây.
- **3.4.4. Chống trùng và thử ghi lại.** Sau khi thuật toán đạt `CONFIRMED`, xét cờ đã báo, thời điểm có thể thử lại và vùng đã cảnh báo gần đây. Phân biệt trường hợp trùng vị trí do đổi ID với trường hợp ghi thất bại. Nêu điều kiện lần quan sát mới được phép thử lại.

**Bảng 3.2 – Các điều kiện tạo cảnh báo trong cấu hình mặc định.** Dùng các cột điều kiện, giá trị, tác dụng và xử lý khi chưa đạt. Bảng dưới đây là khung đối chiếu trước khi viết.

| Điều kiện | Giá trị cần trình bày | Ý nghĩa |
|---|---|---|
| Vị trí chân biển | Ít nhất 1 trong 3 điểm, dung sai 15 px | Kiểm tra trên cùng ROI với điều kiện diện tích. |
| Tỷ lệ giao | ≥ 30% diện tích hộp | Không cộng diện tích từ các ROI riêng rẽ. |
| Thời gian tích lũy | ≥ 3 giây theo thời gian nguồn | Khung hình lặp và hộp dự đoán không tạo thêm bằng chứng. |
| Mật độ quan sát | ≥ 75% trong cửa sổ xét | Hạn chế xác nhận khi vết bám chập chờn. |
| Thời gian đứng yên | ≥ 2 giây | Kiểm tra độc lập với thời gian tích lũy. |
| Độ tin cậy trung bình | ≥ 0,40 | Giải thích trường hợp giữ nghi vấn vì độ tin cậy thấp. |
| Chống trùng | 60 giây kết hợp khoảng cách không gian thích ứng | Tránh tạo thêm hồ sơ gần vị trí đã báo khi đổi ID. |

**Ví dụ tính từ cấu hình.** Với nguồn 24 khung hình/giây và chạy một lần sau mỗi ba khung hình, lịch suy luận danh định là 8 lượt/giây. Cửa sổ 3 giây tính cả hai đầu có 25 vị trí, cần tối thiểu 19 quan sát hợp lệ. Đây là cách tính cho cấu hình này. Kết quả cụ thể của biển V1_OBJ_6 dành cho phân tích lỗi Chương 5. Nếu cần đánh số phương trình mới, bắt đầu từ PT 3.1 theo mẫu của đồ án.

Đối chiếu [các trường hợp biên](So_do_khoi/23.4_Luu_do_xac_dinh_lan_chiem/Doi_chieu_va_cau_hoi.md), [tham số mặc định](configs/settings.yaml), [hình học](src/roi/geometry.py), [kiểm tra giao](src/violation/checker.py), [chuyển động](src/tracking/motion_filter.py) và [xác nhận theo vết](src/tracking/verifier.py).

### 3.5. Thiết kế cơ sở dữ liệu và lưu trữ bằng chứng · khoảng 2 trang

- **3.5.1. Mô hình dữ liệu.** Dùng [Hình 3.5 – Sơ đồ thực thể và liên kết](So_do_khoi/23.5_ERD/ERD.svg). Giải thích bốn bảng `violations`, `users`, `audit_logs`, `roi_audit_pending` theo chức năng. Phân biệt trường tự tham chiếu `supplements_id` với quan hệ do ứng dụng quản lý. Tránh khẳng định mọi đường liên kết đều là khóa ngoại được SQLite cưỡng chế.
- **3.5.2. Tổ chức ảnh minh chứng.** Theo một hồ sơ từ ảnh gốc, ảnh cắt vùng biển, ảnh toàn cảnh có chú thích đến đường dẫn và mã SHA-256 lưu trong cơ sở dữ liệu. Nêu cách xử lý khi ảnh bị thiếu hoặc không khớp mã băm.
- **3.5.3. Truy vết thao tác.** Phân biệt nhật ký xét duyệt với cơ chế ghi nhận thay đổi ROI đang chờ. Mô tả đúng phạm vi giao dịch của cơ sở dữ liệu, tránh gộp việc ghi tệp ảnh vào giao dịch SQLite.

Đối chiếu [giải thích ERD](So_do_khoi/23.5_ERD/Doi_chieu_va_cau_hoi.md), [cơ sở dữ liệu](src/database/db.py), [lưu ảnh](src/evidence/saver.py) và [nhật ký ROI](src/dashboard/roi_audit.py).

### 3.6. Thiết kế quy trình xét duyệt trên web · khoảng 2 trang

- **3.6.1. Tạo và tiếp nhận hồ sơ.** Dùng [Hình 3.6 – Sơ đồ tuần tự tạo và xét duyệt hồ sơ](So_do_khoi/23.6_So_do_tuan_tu/So_do_tuan_tu.svg). Theo luồng thành công từ thuật toán đến người duyệt, sau đó giải thích nhánh trùng cảnh báo và nhánh thẩm định không thành công.
- **3.6.2. Xác nhận, bác bỏ và mở lại.** Nêu thông tin cần hiển thị để đối chiếu, kiểm tra quyền, điều kiện toàn vẹn ảnh khi xác nhận, lý do khi bác bỏ và việc ghi quyết định cùng nhật ký. Để ảnh chụp các màn hình thao tác ở Chương 4.

**Bảng 3.3 – Chuyển trạng thái hồ sơ và quyền thao tác.** Bảng này mô tả dữ liệu nghiệp vụ, tách riêng với trạng thái bám vết ở Bảng 2.3.

| Trạng thái trước | Trạng thái sau | Người thực hiện |
|---|---|---|
| `pending` | `confirmed` hoặc `dismissed` | Cán bộ thẩm định hoặc đội trưởng |
| `confirmed` | `resolved` hoặc `dismissed` | Cán bộ thẩm định hoặc đội trưởng |
| `dismissed` | `pending` | Đội trưởng |
| `resolved` | `confirmed` | Đội trưởng |

**Điểm phải giải thích khi bảo vệ.** Thuật toán đạt `CONFIRMED` khi đủ điều kiện kỹ thuật. Một cảnh báo qua kiểm tra chống trùng và được ghi thành công mới sinh hồ sơ `pending`. Hồ sơ chuyển sang `confirmed` khi người có quyền xác nhận. Cảnh báo tự động không phải kết luận xử phạt.

Đối chiếu [các nhánh tuần tự](So_do_khoi/23.6_So_do_tuan_tu/Doi_chieu_va_cau_hoi.md), [quy tắc chuyển trạng thái](src/dashboard/web_app.py) và [giao dịch xét duyệt](src/database/db.py).

### 3.7. Kết luận chương · khoảng nửa trang

Tóm tắt ba quyết định chính gồm xử lý theo từng ID, xác nhận bằng nhiều điều kiện trước khi ghi và thẩm định bằng ảnh có nhật ký. Dẫn sang Chương 4 về huấn luyện mô hình, tích hợp các khối và triển khai trên máy tính. Không công bố lại các kết quả đo ở phần này.

## 3. Đối chiếu thiết kế với 14 bảng thực nghiệm

Số thứ tự dưới đây bám theo [tables.json](docs/reports/muc_22_6_1/tables.json). Khi ghép quyển, đánh lại số bảng theo chương và cập nhật tham chiếu. Cột vị trí là đề xuất biên tập, giữ đủ dữ liệu trong báo cáo hoặc phụ lục.

| Bảng gốc | Nội dung kiểm chứng | Liên hệ với thiết kế | Vị trí đề xuất |
|---|---|---|---|
| 1 | Bốn mô hình PyTorch trên 267 ảnh kiểm thử v13_clean | 3.3.2 và quy trình huấn luyện Chương 4 | Chương 5, lựa chọn mô hình |
| 2 | Phát hiện biển nhỏ bằng ONNX trước bám vết | 3.3.2, lý do cần xem xét hai độ phân giải | Chương 5, tầng phát hiện |
| 3 | Bảy kịch bản kiểm tra khi cắt ROI | 3.3.1, kiểm tra cảnh báo dự kiến và đối chứng khi xử lý 1 trong 12 khung hình nguồn | Phụ lục, tóm tắt ở Chương 5 |
| 4 | Cảnh báo theo đối tượng trên sáu video gán nhãn | 3.4, chất lượng cảnh báo trước xét duyệt | Chương 5, kết quả chính |
| 5 | Thay đổi ngưỡng giao ROI | 3.4.1, đánh đổi giữa báo nhầm và bỏ sót | Chương 5, phân tích ngưỡng |
| 6 | Thay đổi thời gian xác nhận | 3.4.3, thời gian chờ và mật độ quan sát | Chương 5, phân tích thời gian |
| 7 | Đối chứng hai điều kiện hình học | 3.4.1, đối chứng trên cùng vết bám | Phụ lục, giải thích ở Chương 5 |
| 8 | Phân bố độ giao của 45 nhãn | 3.4.1, mức độ đại diện của các ca sát biên | Phụ lục, dẫn khi nhận xét Bảng 5 và 7 |
| 9 | Cảnh báo theo từng video | 3.4, xác định cảnh xảy ra lỗi | Chương 5, đặt cạnh Bảng 4 |
| 10 | Lượt suy luận và số quan sát theo cảnh | 3.3.2–3.3.3, kiểm tra lịch xử lý | Phụ lục, dẫn ở phần hiệu năng |
| 11 | Độ nhạy với sáu cấu hình ByteTrack | 3.3.2, ảnh hưởng của tham số theo dõi | Phụ lục, dẫn ở phần độ nhạy |
| 12 | Chất lượng và thời gian suy luận trên i5-10300H | 3.2–3.3 và triển khai Chương 4 | Chương 5, hiệu năng mô hình |
| 13 | Lịch suy luận và thời gian chạy toàn quy trình | 3.3.2, đối chiếu 640, 960 và lịch kết hợp | Chương 5, hiệu năng hệ thống |
| 14 | Ba trường hợp bỏ sót và một cảnh báo không ghép được nhãn | 3.4.3–3.4.4, giới hạn của cơ chế xác nhận | Chương 5, phân tích lỗi |

### Những kết luận cần giữ đúng phạm vi

1. **Hai tầng đánh giá.** F1 84,62% của YOLO26n ở Bảng 1 đánh giá phát hiện trên ảnh. F1 95,24% của Bảng 4 đánh giá cảnh báo theo đối tượng trên video. Hai con số có đơn vị đánh giá và tập dữ liệu khác nhau. Không lấy hiệu để báo cáo mức cải thiện.
2. **Cách tính kết quả chính.** Sáu video AI có 45 nhãn gồm 43 trường hợp cần cảnh báo và 2 đối chứng. Có 41 cảnh báo, trong đó 40 ghép đúng và một không ghép được nhãn. Ba trường hợp cần cảnh báo bị bỏ sót. Precision = 40/41 = 97,56%, Recall = 40/43 = 93,02%, F1 = 80/84 = 95,24%. Bảng 9 phân rã cùng lượt đánh giá của Bảng 4. Không cộng lần nữa. Bảy kịch bản hồi quy ở Bảng 3 được báo cáo riêng.
3. **Phiên bản nhãn.** Ground Truth v1.1 có chỉnh sửa nhãn sau đối chiếu phiên bản trước. Khi so sánh hai lần chấm trên cùng 41 cảnh báo, sự thay đổi F1 từ 94,12% lên 95,24% phản ánh việc sửa nhãn. Cần ghi đây là bộ đánh giá phát triển, chưa chứng minh khả năng tổng quát trên tập kiểm thử độc lập.
4. **Độ nhạy.** Có 38/45 nhãn giao từ 75% trở lên. Ngưỡng 20% và 30% cho cùng F1. Tại 75%, Precision đạt 100% nhưng bỏ sót 8 trường hợp. Các thời gian xác nhận từ 1 đến 5 giây cho cùng F1 trong phép khảo sát. Trình bày 30% và 3 giây là cấu hình mặc định. Phép đối chứng chân biển giữ nguyên đầu vào bám vết, còn Bảng 11 chỉ so sánh tham số ByteTrack. Kết quả bằng nhau chưa đủ căn cứ để bỏ một khối.
5. **Hiệu năng.** Trong 480 lượt suy luận mặc định có 458 lượt 640 px và 22 lượt 960 px. Lịch cố định 640 px cũng đạt F1 95,24% trên nhóm sáu video. Phân biệt tốc độ mô hình, thời gian toàn quy trình và nhịp lấy mẫu. Thời điểm cảnh báo tính từ đầu clip chỉ tương đương độ trễ kể từ khi biển xuất hiện nếu hai mốc bắt đầu trùng nhau. Các cấu hình phát lại cùng quan sát không đại diện cho các lần chạy độc lập.
6. **Phân tích lỗi.** V1_OBJ_6 đủ thời gian tích lũy nhưng mật độ tốt nhất chỉ 11/25, thấp hơn mức 19/25. V3_OBJ_16 và V3_OBJ_17 chỉ tích lũy lần lượt 2,625 và 0,875 giây. Với T11 ở video 6, mô tả là cảnh báo không ghép được nhãn theo quy tắc chấm. Chỉ kết luận nguyên nhân vật lý sau khi kiểm tra hình ảnh đủ căn cứ.
7. **Khoảng trống so với Chương 1.** Các bảng hỗ trợ trực tiếp cho độ chính xác, độ tin cậy cảnh báo và hiệu năng trong phạm vi đã đo. Các cấu hình cho thấy khả năng điều chỉnh. Độ ổn định dài hạn, khả năng truy xuất hồ sơ, tính dễ sử dụng và chi phí cần bằng chứng riêng. Không dùng F1 thay cho các tiêu chí đó. Chưa có phép đo trên camera thực địa hoặc Raspberry Pi 4 trong bộ này.

## 4. Cách triển khai bản Word khi bắt đầu viết

1. Viết mục 3.4 và 3.6 trước để thống nhất hai nhóm trạng thái và xác định ranh giới trách nhiệm. Sau đó viết mục 3.3, 3.5, 3.2, 3.1 và 3.7. Trình bày trong Word theo thứ tự 3.1–3.7.
2. Dùng định dạng Chương 1–2, tên thuật ngữ nhất quán, đánh số hình, bảng và tham chiếu tự động. Mỗi sơ đồ do nhóm xây dựng ghi nguồn theo quy ước của quyển. Tên tệp mã và đường dẫn kiểm chứng chi tiết giữ trong kế hoạch này hoặc phụ lục.
3. Soát lại ba tình huống xuyên suốt gồm biển đang di chuyển, biển tĩnh đủ điều kiện và biển tĩnh bị mất dấu. Kiểm tra thêm một lượt ghi trùng và một hồ sơ bị bác bỏ rồi mở lại.
4. Kiểm tra bản PDF ở khổ A4, nhất là chữ trong lưu đồ 3.4 và ERD 3.5. Ưu tiên cho hình đủ diện tích trang trước khi thu nhỏ chữ. Giữ chú thích đi cùng hình và lặp hàng tiêu đề khi bảng sang trang.

**Hồ sơ kiểm chứng** · [Mô tả báo cáo](docs/reports/muc_22_6_1/README.md) · [Dữ liệu bảng](docs/reports/muc_22_6_1/tables.json) · [Kết quả theo cấu hình](docs/reports/muc_22_6_1/sweep.json) · [Nhãn v1.1](configs/ground_truth/v1.1/labels.json) · [Ghi chú đánh giá](artifacts/evaluation/gt_v1_1/README.md) · [Chương trình đối chiếu](docs/reports/muc_22_6_1/verify.py).

Kế hoạch này dựa trên việc đọc tài liệu, đối chiếu mã nguồn, dữ liệu đã lưu và kiểm tra tính nhất quán của báo cáo. Không phát sinh lượt huấn luyện hoặc suy luận mới.
