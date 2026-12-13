# Kịch bản bảo vệ · DATN20224083

**Ý chính cần nhớ** · Em xây dựng hệ thống hỗ trợ rà soát biển hiệu qua camera cố định. Mục tiêu là đưa một trường hợp có đủ quan sát cho người duyệt, giữ được ảnh để đối chiếu và đo được cả những trường hợp chấm sai.

[Biên bản và đóng góp](bao_cao.md) · [Bản dự phòng mở bằng trình duyệt](demo_du_phong.html) · [Lưu đồ](../../overview/AI_PROJECT_OVERVIEW.md) · [Phiếu rà số liệu](doi_chieu_tai_lieu.md)

## 1. Chuẩn bị trước khi lên trình bày

Từ thư mục gốc, chạy trong môi trường đã cài. Nếu đã tập với `demo_cli.db`, dùng tên mới cho **cả CSDL và thư mục ảnh trong hai lệnh**. Giữ nguyên dữ liệu cũ.

```powershell
python main.py --mode monitor --source data/videos/videotesst2.mp4 --config configs/roi_videotesst2.json --onnx --skip-frames 2 --sync-fps --headless --db data/demo_cli.db --evidence-dir artifacts/demo_cli
python main.py --mode dashboard --port 8501 --db data/demo_cli.db --evidence-dir artifacts/demo_cli
```

Lệnh đầu kết thúc rồi mới chạy lệnh sau. Mở `http://127.0.0.1:8501`, chọn **Chỉ xem**. Buổi tập trong bản sao với CSDL trống đã tạo 5 hồ sơ, truy cập được 15 ảnh qua HTTP và xác minh 5/5 ảnh đánh dấu. Cổng kiểm tra được cấp tạm. Dừng máy chủ bằng `Ctrl+C` sau buổi demo.

[SỐ LIỆU THỰC NGHIỆM: [lượt tập và môi trường](kiem_chung.json), [đối chiếu ba video](cli_dashboard.json)]

## 2. Trình diễn trong 5 phút

| Thời gian | Thao tác | Lời dẫn gợi ý |
|---|---|---|
| 0:00–0:30 | Mở tab Video AI, cho xem nguồn | “Cả sáu video đều do AI tạo từ ảnh theo góc nhìn CCTV. Ba clip có nhãn để chấm và ba clip khác dùng thử tải. Em chưa có dữ liệu thu trực tiếp.” |
| 0:30–1:10 | Chọn lớp phủ AI, 640, skip 2, phát `videotesst2.mp4` ở chế độ chỉ xem. Giữ nguyên tab đến hết clip | “Ở 24 FPS, cứ ba khung em suy luận một lần. Em kiểm tra chân hộp và phần giao với vỉa hè. Khi bị che, hộp giữ tạm không được cộng thời gian. Chế độ đang chiếu không ghi hồ sơ.” |
| 1:10–2:00 | Mở Hồ sơ đã tạo bằng CLI, lọc `videotesst2` hoặc `track 4`. Chọn theo **track**, không dùng `#4` vì đó là mã hồ sơ | “Em đã chạy monitor trước để có hồ sơ mà không cần ghi lặp trong lúc trình bày. Đây là một trường hợp hệ thống đề xuất nhưng phép ghép nhãn chấm FP.” |
| 2:00–2:40 | So ảnh gốc, ảnh cắt và ảnh đánh dấu. Bấm kiểm tra SHA-256 | “Mã băm lưu trong SQLite dùng cho ảnh có lớp phủ. Kiểm tra này giúp phát hiện tệp lệch với giá trị đã lưu. Nguồn ảnh và quyết định nghiệp vụ vẫn cần được xác minh riêng.” |
| 2:40–3:20 | Chỉ vào trạng thái chờ duyệt. Nếu muốn minh họa thao tác, đăng nhập cán bộ từ trước khi chia sẻ màn hình, mở hộp thoại rồi hủy | “CONFIRMED của thuật toán khác với quyết định của cán bộ. Quản trị viên quản lý tài khoản và ROI. Đội trưởng có thể mở lại hồ sơ.” |
| 3:20–4:20 | Mở [bảng đếm](bao_cao.md) rồi [ví dụ 02](demo_du_phong.html) | “Có 16 nhãn, 14 cặp ghép và 2 cảnh báo dư. Precision 13/15, Recall 13/14, F1 89,66%. V2_OBJ_8 chỉ có cửa sổ 2,63 giây, chưa ghép được. Em giữ nguyên FN.” |
| 4:20–5:00 | Chốt bằng hai số benchmark và mốc 01 | “Cùng 100 khung trên CPU, PT đạt 20,5 FPS và ONNX 26,8 FPS. F1 giữ nguyên so với mốc đầu. Phần em kiểm chứng thêm là tính nhất quán giữa hai đường chạy, xử lý lỗi ghi và khả năng rà lại từng sai số. Pi 4 vẫn là hướng triển khai.” |

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4303–4306,4470–4472,4695–4778, src/dashboard/review.js:123–163, src/tracking/verifier.py:155–173,269–289]

[SỐ LIỆU THỰC NGHIỆM: [đối chiếu từng nhãn](ket_qua_video.json), [PT](final_pt.md), [ONNX](final_onnx.md)]

## 3. Khi trục trặc, chuyển phương án sau 20 giây

| Hiện tượng | Cách xử lý ngắn |
|---|---|
| Cổng 8501 bận | Đổi `--port 8502` và mở đúng địa chỉ mới. Không dừng tiến trình lạ |
| Màn hình có hình nhưng không có hồ sơ mới | Chỉ xem không ghi. Kiểm tra CSDL của hai lệnh, ngày lọc và hồ sơ đã tồn tại. Không bật ghi lại hàng loạt |
| Hình giật hoặc máy chậm | Đóng các tab phát khác. Nếu thử skip 3, nói rõ đang giảm tải xuống 6 mẫu/giây. Giữ bảng số liệu chuẩn ở skip 2 |
| Ảnh không mở, kiểm tra hash báo lỗi | Giữ nguyên tệp và CSDL. Kiểm tra cặp đường dẫn. Không cập nhật lại mã băm để làm mất dấu lỗi |
| Không khởi động được Python, thiếu mô hình, trình phát treo hoặc hết thời gian | Mở trực tiếp `demo_du_phong.html` trong Edge. Chọn ví dụ 01 rồi 02, đổi ảnh gốc và ảnh đánh dấu, tính lại mã băm. Nói rõ đây là bản lưu của lần chạy trước |
| Trình duyệt không cho tính hash hoặc máy chiếu không nhận trang web | Dùng [biên bản](bao_cao.md) và [đối chiếu CLI – web](cli_dashboard.json). Không nhận là vừa kiểm tra thành công tại chỗ |

[SỐ LIỆU THỰC NGHIỆM: kiem_chung.json] Bản lưu có 3 hồ sơ, mỗi hồ sơ có 3 JPEG gốc của lần chạy thử. Đã kiểm tra trong Edge tắt mạng ở hai kích thước cửa sổ 1280 × 800 và 390 × 844. Thao tác kiểm tra chỉ so ảnh nhúng với mã trong bản lưu, không kết nối CSDL.

## 4. Tám câu hỏi phản biện · khoảng 30–45 giây mỗi câu

### 1. Video AI thì hội đồng tin được điều gì?

Em dùng video AI để kiểm tra đường xử lý có thể lặp lại. Ba clip có nhãn chỉ dài tổng cộng 30 giây. Em tách ba clip thử tải ra khỏi mẫu tính độ chính xác. Trên bộ có nhãn, F1 đạt 89,66%. Ba lần chạy cho cùng ma trận đếm giúp kiểm tra độ lặp. Em chưa có cơ sở suy ra tỷ lệ báo sai mỗi ngày hoặc mức chính xác ngoài đường.

[SỐ LIỆU THỰC NGHIỆM: ket_qua_video.json]

### 2. Vì sao có 16 nhãn mà lại báo 18 dòng và 21 track?

Track là chuỗi ID mà hệ thống tạo ra. Bộ chấm ghép từng nhãn với tối đa một track trong cùng video. Có 14 cặp ghép, hai nhãn chưa ghép vẫn phải chấm. Hai track xác nhận còn dư đi vào hai dòng FP. Vì thế có 16 cộng 2 dòng. Một trong hai TN không có track, nên em không nói mô hình nhìn thấy đủ cả hai biển hợp lệ.

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/scoring.py:71–115,131–246] [SỐ LIỆU THỰC NGHIỆM: ket_qua_video.json]

### 3. Vì sao không giảm ngưỡng 3 giây để cứu FN?

Nhãn V2_OBJ_8 kéo dài 2,63 giây và chưa ghép được track. Khoảng ngắn là yếu tố cần xem xét, chưa đủ kết luận nguyên nhân. Nếu đổi ngưỡng ngay theo một ca khó, có thể làm tăng báo dư với biển dừng tạm. Em giữ nguyên điểm, xem lại vị trí và thời gian nhãn, sau đó mới thử các ngưỡng trên một bộ mô phỏng tách riêng.

[SỐ LIỆU THỰC NGHIỆM: ket_qua_video.json, [kiểm toán 08](../muc_08_ec61cf0/bao_cao.md)]

### 4. Chạy chậm 0,9 giây có bị hiểu nhầm là mất camera?

Mốc 0,6 giây kiểm tra luồng giải mã nền và tuổi khung chờ. Nếu luồng nền vẫn thu đều, riêng việc vòng xử lý chậm 0,9 giây không đủ kết luận mất nguồn. Từng ID có kiểm tra gián đoạn 1,5 giây riêng. Thời gian được cộng còn bị giới hạn theo chu kỳ lấy mẫu. Máy chậm vẫn có thể làm xác nhận muộn. Em chưa đo hiện tượng này trên Pi.

[ĐÃ XÁC MINH TRONG CODE: src/camera/stream_reader.py:23–24,146–185, src/tracking/verifier.py:155–173,245–251]

### 5. Biển treo và xe quảng cáo dừng tạm có thể bị báo nhầm không?

Có. Em yêu cầu ít nhất một trong ba điểm đáy thỏa quy tắc tiếp xúc, phần giao đạt 30%, đủ thời gian quan sát và đứng yên. Góc chiếu có thể làm đáy hộp khác chân biển thật. Xe dừng lâu cũng có thể đạt điều kiện. Vì vậy hồ sơ chờ cán bộ xem toàn cảnh và kiểm tra ngữ cảnh, kể cả việc sử dụng vỉa hè có được phép hay không.

[ĐÃ XÁC MINH TRONG CODE: src/violation/checker.py:67–84, src/tracking/verifier.py:343–398] [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]

### 6. Có thể nói giảm 99,1% báo sai không?

Không. 439 là số lượt hộp thỏa điều kiện theo khung, 4 là số sự kiện mới trong cùng 100 khung. Một biển có thể xuất hiện nhiều lần. Benchmark không ghép nhãn nên hai số này không đo FP. Em tính FP bằng phép đánh giá đối tượng riêng. Kết quả là hai FP trên 15 cảnh báo ở ba clip có nhãn.

[SỐ LIỆU THỰC NGHIỆM: final_onnx.md, ket_qua_video.json]

### 7. Nếu sửa cả ảnh và SQLite thì sao?

Người có quyền sửa cả hai có thể thay giá trị đối chiếu. Em lưu ba lớp ảnh và kiểm tra SHA-256 đầy đủ của ảnh có chú thích. Nhật ký giúp rà thao tác ứng dụng trong giới hạn máy cục bộ. Em không tuyên bố tính bất biến. Khi có yêu cầu cao hơn cần tách quyền lưu trữ và xem xét ký, đóng dấu thời gian và lưu nhật ký độc lập.

[ĐÃ XÁC MINH TRONG CODE: src/evidence/saver.py:142–194, src/database/db.py:253–298,575] [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]

### 8. F1 không tăng thì đóng góp nằm ở đâu? Đã đủ chạy trên Pi 4 chưa?

Kết quả 18 dòng chấm được giữ nguyên qua hai mốc. Em kiểm tra thêm việc không cộng thời gian cho hộp tạm, ghi lỗi có thể thử lại và hai đường chạy cùng tạo 15 hồ sơ tương ứng. Công cụ thử cấu hình Pi đã chạy 300 giây trên Windows với 600 lượt AI. Muốn kết luận cho Pi cần đo trực tiếp FPS, độ trễ, nhiệt độ, hạ xung và lỗi ghi khi chạy dài.

[SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, cli_dashboard.json, [thử 300 giây](../muc_11_6f5cbfe/bao_cao.md)]

## 5. Danh sách kiểm tra

- [ ] **Trước một ngày** · Kiểm tra đúng môi trường Python, mô hình, clip, ROI. Chạy thử hai lệnh trên với tên dữ liệu riêng. Mở được 5 hồ sơ của clip 2 và ảnh gốc.
- [ ] **Trước một ngày** · Sao chép tệp HTML dự phòng và thư mục mục 12 sang nơi dự phòng. Thử mở HTML khi tắt mạng. Đọc [phiếu đối chiếu](doi_chieu_tai_lieu.md) để tránh trình chiếu số cũ hoặc mật khẩu.
- [ ] **Trước 15 phút** · Cắm nguồn, kiểm tra máy chiếu và cỡ chữ, tắt thông báo, đóng ứng dụng tải nặng. Mở sẵn Dashboard, HTML và bảng kết quả. Giữ một trình phát AI.
- [ ] **Trước khi chiếu** · Kiểm tra màn hình không lộ mật khẩu, URL camera hay thông tin ngoài đồ án. Không sửa ROI hoặc nhãn đối chiếu.
- [ ] **Khi kết luận** · Nói rõ video mô phỏng, CPU Windows, Pi 4 chưa đo, 2 FP và 1 FN, quyết định cuối thuộc con người.
- [ ] **Sau buổi trình diễn** · Đăng xuất nếu có, đóng tab phát và dừng máy chủ demo. Giữ nguyên bản dữ liệu dùng đối chiếu.
