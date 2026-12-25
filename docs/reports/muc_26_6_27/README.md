# 26.6.27 · Quy tắc chọn ứng viên cho v15_1_final

[Quy tắc máy đọc](protocol.json) · [Mã chọn](decision27.py) · [Đối chiếu nguồn](evidence27.py) · [Kiểm thử](verification.txt)

**Trạng thái** · Đã định nghĩa tiêu chí trước khi tổng hợp sáu kết quả mới. Chưa xếp hạng. Các lần đo TRIAL trước đây chỉ dùng kiểm thử. Chưa có số liệu Raspberry Pi 4.

## Hai câu hỏi cần tách riêng

| Phép so sánh | Các lượt | Mục đích |
|---|---|---|
| Đối chứng ảnh 320 | A_26n, A_ssdlite | Đối chiếu YOLO26n và SSDLite cùng kích thước. Hai quy trình vẫn khác kiến trúc, hàm mất mát và cách chọn checkpoint. |
| Đối chiếu bốn YOLO | B_v8n, B_11n, B_12n, B_26n | So sánh ONNX tại 640, báo thêm 960 riêng. Đo hệ thống video tự chuyển 640/960. |
| Ưu tiên đo tiếp trên thiết bị | B_v8n, B_11n, B_12n, B_26n, A_ssdlite | So sánh năm cấu hình hoàn chỉnh ở độ phân giải dự kiến sử dụng. SSDLite 320 có quyền đứng đầu. |

Theo [kế hoạch 26.3](../muc_26_3/protocol.yaml), A_26n là đối chứng ở 320. Tránh chọn có lợi cho YOLO26n bằng cách thử hai kích thước cơ sở rồi lấy kết quả cao hơn. Kế thừa danh sách và thứ tự ưu tiên của 26.3. Dữ liệu, lịch huấn luyện và phép kiểm tra chuyển đổi tuân theo [26.6.23](../muc_26_6_23/protocol.json). Các ngưỡng dưới đây là quyết định thiết kế. Chúng chưa chứng minh mô hình phù hợp với camera ngoài đường.

## Điều kiện trước khi xếp hạng

1. [Kiểm toán 26.6.24](../muc_26_6_24/README.md) cần đủ sáu lượt hợp lệ, sáu mã SHA-256 ONNX khác nhau và đúng bộ fit. Mỗi cỡ đánh giá phải có chênh lệch tuyệt đối PT so với ONNX về AP50–95 không quá 0,005 và Recall nhỏ không quá 0,02. Dùng kết quả valid chung gồm 198 ảnh, 598 hộp, 17 ảnh âm, 127 biển có cạnh ngắn dưới 16 px sau quy đổi về cạnh dài 640. Mốc vận hành ảnh là confidence 0,25, IoU ghép 0,50.
2. [Đo CPU 26.6.25](../muc_26_6_25/README.md) cần đủ 10 cấu hình trên cùng máy. Mỗi cấu hình chạy 4 luồng ORT, làm nóng 20 lần rồi đo 3 vòng × 198 ảnh. Đối chiếu lại từ mẫu thời gian gốc. Báo FPS, P95 toàn detector và RSS đỉnh mẫu. Máy tính và Pi 4 có phần cứng khác nhau nên số đo laptop không dùng phân thắng thua khi hòa.
3. [Đo video 26.6.26](../muc_26_6_26/README.md) cần 6 × 13 × 2 = 156 lượt thu vết và 156 lượt monitor riêng. So khớp nguồn ONNX, mã băm gói, video, ROI, ID và tổng cảnh báo, số hồ sơ, ảnh đã kiểm tra. Kiểm tra trên các bảng và mã băm đã xuất. Khâu kiểm tra SQLite, JPEG và nội dung thô do report26 thực hiện. Giữ toàn bộ thư mục gốc. Khi thiếu hoặc sai dữ liệu, dừng tổng hợp, không bỏ riêng mô hình bất lợi.
4. **Hai điều kiện sàng lọc mới cho danh sách đo tiếp.** Loại ứng viên có cảnh báo ở vùng xe tải S03 đã đánh dấu tại bất kỳ nhịp nào. Yêu cầu có ít nhất một cảnh báo đúng GT được lưu ở 2 Hz để tránh đề cử hệ thống không tạo được hồ sơ đúng. Đây chỉ là mức kiểm tra chức năng tối thiểu. Xem lại các sự kiện chưa ghép và ảnh thực tế, do phạm vi S03 chỉ bao phủ một số khung và vị trí. Không coi 0 cảnh báo trong vùng này là không nhận nhầm mọi phương tiện.

## Xếp nhóm ưu tiên

Dùng 2 Hz làm nhịp chính theo mục tiêu một luồng 24 FPS, lấy một khung mỗi 12 khung. Đây là lịch lấy mẫu trong video. Đo thêm 8 Hz để thấy chênh lệch khi lấy một khung mỗi 3 khung. Không chọn nhịp có điểm cao hơn cho từng mô hình.

| Thứ tự | Đại lượng | Cách dùng |
|---|---|---|
| 1 | F1 video tại 2 Hz | Cộng TP, FP, FN từ 6 clip v1.1 rồi tính 2TP/(2TP+FP+FN). Tính cả track xác nhận dư. Chọn giá trị cao hơn. |
| 2 | Recall biển nhỏ trên valid | Khi F1 bằng nhau, so số biển nhỏ bắt được trên cùng 127 biển ở ONNX cơ sở 640 hoặc 320. |
| 3 | AP50–95 trên valid | Nếu vẫn hòa, so AP ONNX ở đúng cỡ cơ sở. Không lấy AP 960 thay AP 640. |
| 4 | Giữ đồng hạng | Nếu ba chỉ số đều bằng nhau, đưa tất cả ứng viên đồng hạng vào danh sách. Không phá hòa bằng thứ tự tên, RSS hoặc FPS laptop. |

F1 và Recall được so dưới dạng phân số. AP dùng giá trị gốc. Thứ tự hiển thị theo mã trong cùng nhóm không tạo ưu tiên. Bảy cảnh hồi quy báo riêng. Không gộp ảnh và video vào điểm có trọng số. Không cộng cảnh báo của hai nhịp. Dùng F1 theo track từng đạt CONFIRMED để tương thích với [bộ chấm](../../../src/evaluation/scoring.py). Đọc thêm event_fp, event_fn, saved_gt_hits và dedup vì việc xác nhận, phát cảnh báo và ghi hồ sơ có thể khác nhau.

**Độ nhạy theo cảnh.** Trong sensitivity.csv, mỗi cột tên video là F1 gộp tính lại trên năm clip còn lại sau khi bỏ clip mang tên cột. Nếu ứng viên dẫn đầu thay đổi, nêu rõ trong báo cáo. Không dùng kết quả này để đổi tiêu chí. Sáu clip chỉ có 43 biển dương và 2 biển NORMAL. Cả 13 clip đều do AI tạo và đã dùng khi phát triển. Không ước tính báo giả mỗi camera mỗi ngày hay tuyên bố khác biệt có ý nghĩa thống kê từ những bảng này.

## Cách chạy

Chạy tại gốc dự án với Python 3.11+ và NumPy. Kiểm tra giao thức riêng bằng lệnh sau.

~~~powershell
python -B docs/reports/muc_26_6_27/select27.py --check
~~~

Khi có đủ kết quả chính thức, theo hướng dẫn 26.6.24–26.6.26, tạo audit.json, kết quả CPU mặc định đầy đủ và báo cáo video có --monitor. Dùng thư mục chứa report.md của report26, không trỏ vào thư mục capture. Nếu dùng --archive thì giữ traces.zip cùng báo cáo. Ví dụ với các đường dẫn của hướng dẫn trước, chạy một dòng sau.

~~~powershell
python -B docs/reports/muc_26_6_27/select27.py --audit artifacts/runs/audit_moi/audit.json --cpu artifacts/runs/cpu_ketqua --video artifacts/runs/video_moi/report --out artifacts/runs/uu_tien_v15
~~~

- report.md và priority.csv trình bày điểm cùng lý do loại. CONTROL là đối chứng, S03_ALERT có cảnh báo trong vùng xe, NO_SAVED_HIT thiếu hồ sơ đúng.
- images.csv có 10 dòng ảnh cùng FPS, P95, RSS và mã băm của mô hình. videos.csv có 12 dòng theo mô hình và nhịp. sensitivity.csv gồm 6 dòng.
- decision.json lưu các nhóm, danh sách ưu tiên, máy đo và mã băm. Nếu không có ứng viên đạt, shortlist rỗng. pi4_selection luôn là null ở bước này. Không cập nhật models, đặt ngưỡng mới, mở bộ test hay thay đổi dashboard.
- Không ghi đè thư mục đã tồn tại. Chạy kiểm thử bằng python -B docs/reports/muc_26_6_27/test_selection27.py. Bộ thử sử dụng dữ liệu giả lập trong thư mục tạm và đọc kết quả TRIAL để kiểm tra từ chối. Không dùng số liệu kiểm thử trong luận văn.

## Điều kiện để kết luận trên Pi 4 sau này

Tham chiếu [decision.py](../muc_26_3/decision.py) và [giao thức phần cứng](../muc_26_3/protocol.yaml). Chỉ xét ứng viên đã tích hợp thực tế, đối chiếu xe tải cả hai chế độ cắt ROI và xác minh nguồn phép đo. 26.6.26 tắt cắt ROI khi suy luận. Nhóm A hiện dùng bộ chuyển đổi đánh giá riêng.

Cần 3 lượt paced độc lập, mỗi lượt 1.800 giây trên Pi 4 thật, kiểm tra tối thiểu 1,98 lượt suy luận/giây và 23,76 khung/giây, P95 suy luận không quá 500 ms, RSS tăng không quá 32 MiB theo cửa sổ quy định, không throttling, không lỗi ghi, đủ ảnh xác minh. Mọi lượt phải đạt. Chỉ khi đó mới áp dụng điều kiện Pi và dùng P95 xấu nhất trên Pi để phá hòa, cuối cùng theo mã lượt. Nếu chưa có Pi, chỉ báo cáo đối chiếu trên máy đã đo.

## Dấu vết

[SHA256SUMS](SHA256SUMS) đối chiếu các tệp quy tắc và mã nguồn liên quan. SHA-256 của danh sách là 4d7a96fa34969d9ad9249b682a965b69346d306a7bc1167f0c3dd3437a29ead7. Mã băm giúp phát hiện thay đổi so với bản đang lưu, không chứng minh thời điểm đăng ký. Nếu cần đổi quy tắc sau khi đã thấy kết quả, lưu phiên bản riêng và công bố lý do.
