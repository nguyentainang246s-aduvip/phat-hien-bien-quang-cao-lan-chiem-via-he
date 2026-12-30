# Ôn bảo vệ theo cặp · DATN20224083

Mốc mã chung là thẻ Git `v15-defense-28`. Để có một bản riêng tại đúng mốc, chạy `git fetch origin --tags` rồi `git worktree add --detach ../DATN-hoc v15-defense-28` từ kho dự án. Mỗi máy chỉ cần tạo thư mục mới này một lần. Cài môi trường trong chính thư mục đó theo README. Xem [kịch bản trình diễn](bao_ve_v15.md) và [19 mã băm đối chiếu](bao_ve_v15.sha256).

## Cách chia

A là thành viên phụ trách học sâu dữ liệu, AI và đánh giá. B là thành viên phụ trách học sâu tích hợp, quy trình hồ sơ và Pi 4. Mỗi người chủ trì 10 buổi, học chéo 10 buổi. Đây là phân công ôn tập. Khi báo cáo đóng góp, mỗi người chỉ nhận việc mình thực sự làm và đưa ra minh chứng.

Mỗi buổi dành 120 phút cho từng người. Cùng học nền 20 phút. Trong 55 phút tiếp theo, người chủ trì lần theo mã, tính một ví dụ và thử một trường hợp biên. Người học chéo dùng 30 phút để hiểu đầu vào, xử lý, đầu ra và 25 phút luyện lại phần mình phụ trách. Sau đó chủ trì giảng 10 phút, người kia giảng lại 10 phút, cả hai đổi vai thao tác và phản biện 15 phút, ghi chỗ còn vướng trong 10 phút cuối.

**Mức sâu** • Trong 2 phút tự vẽ được luồng, mở đúng hàm, giải thích một điều kiện biên, nêu căn cứ và trả lời hai câu hỏi tiếp theo.
**Mức học chéo** • Trong 45 giây nêu được mục đích, đầu vào, đầu ra và một giới hạn. Trong 1 phút tiếp theo, chỉ đúng một tệp, bảng hoặc thao tác thay bạn. Chưa cần thuộc cú pháp hay mọi ngưỡng.

## Hai mươi buổi cùng học

| Buổi | Chủ trì | Bài phải làm sâu | Người còn lại phải tự làm được |
|---|---|---|---|
| 01 | A | Vẽ luồng từ video đến quyết định của cán bộ | Phân biệt biển đặt đất với biển gắn cao, nêu vì sao AI chưa đủ để xử phạt |
| 02 | B | Lần theo CLI, YAML và giá trị có hiệu lực | Tìm nơi phiên 6 ghi đè mức bỏ khung từ 2 thành 11 |
| 03 | B | Phân biệt đọc tệp, lấy khung trực tiếp, khoảng ngắt và nhịp AI | Tính 24/(11+1) = 2 Hz, đọc tọa độ một hộp |
| 04 | A | Giải thích nhãn, nhóm cảnh, ảnh biến thể và luân phiên mẫu | Vẽ 924/198/198, giải thích vì sao 1.448 tệp train chỉ dùng 924 mẫu chính mỗi epoch |
| 05 | A | Lần từ huấn luyện đến trọng số được chọn và xuất ONNX | Phân biệt GPU khi học, CPU khi chạy, tệp PT và ONNX |
| 06 | A | Tính P/R/F1 và giải thích lựa chọn YOLO11n bằng tập xác thực | Đọc Bảng 5.1 và 5.9, nêu vì sao chưa thể gọi YOLO11n nhanh nhất trên Pi |
| 07 | A | Giải thích xử lý ánh sáng và điều kiện chuyển 640 lên 960 | Phân biệt độ phân giải video với cỡ suy luận và chi phí tăng cỡ |
| 08 | A | Vẽ hai biển qua nhiều khung, ghép ID và duy trì vết | Chỉ ra vì sao giữ ID khi bị che không chứng minh vẫn quan sát được biển |
| 09 | B | Vẽ ROI, ba điểm chân và tính tỷ lệ giao trên cùng đa giác | Tính 2.400/8.000 = 30%, thử mất điều kiện điểm chân, phân biệt IoU |
| 10 | A | Giải thích S02 bằng độ dời, vận tốc và phối cảnh | Nêu vì sao 3 ID báo ngay không tương ứng 3 biển vi phạm, không quy hết cho lọc chuyển động |
| 11 | B | Lập dòng thời gian S03 với các khung 73, 97, 121, 133 và 205 | Kể lại vì sao cùng ID 1 quay về nghi vấn, xác nhận lại và không phát trùng |
| 12 | B | So sánh cắt ROI, xác minh phụ, ngưỡng 0,40 và cấu hình hiệu lực | Vẽ hai nhánh và giải thích vì sao F1 bằng nhau nhưng có lỗi khác nhau |
| 13 | B | Lần theo ba ảnh, khung tham chiếu và kiểm tra toàn vẹn | Chỉ đúng ảnh gốc, ảnh cắt, ảnh tổng hợp và một giới hạn SHA-256 |
| 14 | B | Giải thích ba tầng chống trùng và giao dịch SQLite | Xử lý ví dụ biển trở lại sau 70 giây với hồ sơ chờ duyệt còn đủ ảnh |
| 15 | B | Diễn quy trình xét duyệt, phân quyền, xung đột và nhật ký | Nêu ai được duyệt và mở lại, phân biệt CONFIRMED với quyết định của người duyệt |
| 16 | A | Ghép một–một bằng IoU trung vị và tính chỉ số GT14 | Từ 63 TP, 4 FP, 13 FN tự tính F1, giải thích 87 nhãn và 91 dòng |
| 17 | A | Dùng H03_08 và H06_07 bảo vệ phép so sánh loại bỏ thành phần | Giải thích 89,66% so với 88,11% khác đầu vào, khi giữ vết thì 6 FP còn 4 |
| 18 | B | Giải thích ABBAABBA, P95, 500 ms, tải lặp trên Pi 4 | Đọc 303,670 và 593,359 ms, nêu đánh đổi mất 1 TP đo riêng trên PC |
| 19 | B | Dẫn demo, đổi vai vận hành máy và xử lý thiếu quyền hoặc sai vùng | Một mình mở phiên 6, chọn cảnh, mở hồ sơ, tìm GT14 đã chốt, dùng ảnh dự phòng |
| 20 | A | Điều phối thi thử, canh giờ và kiểm tra độ chắc của lập luận | Chủ trì nửa sau, hỏi ngược A, tự trả lời cả câu AI và câu phần cứng |

## Quy tắc đổi vai và chia thời gian

- Sau buổi 5, 10, 15 và 20, mỗi người bốc hai câu ở phần của bạn. Đạt khi trả lời được một cơ chế, một bằng chứng và một giới hạn mà người kia không nhắc. Câu trượt được ôn lại đầu buổi kế tiếp.
- Trong 10 phút trình diễn, A mở bài và giải thích S01 trong 3 phút. B phân tích S03 và S04 trong 3 phút. B mở hồ sơ và đối chiếu minh chứng trong 2 phút. A trình bày GT14 và liên hệ đánh đổi trên Pi 4 trong 2 phút. Người không nói điều khiển máy. Lần tập thứ hai đổi cả nội dung lẫn người điều khiển.
- Mỗi người thi riêng 10 câu, gồm 5 câu chuyên sâu, 3 câu học chéo và 2 tình huống chung. Mỗi câu 10 điểm. Mục tiêu luyện tập từ 80/100 và tối thiểu 21/30 phần học chéo. Không lấy điểm người này bù người kia.
- Nếu Hội đồng chỉ định đích danh, người được hỏi trả lời trước bằng điều đã kiểm chứng, nói rõ giới hạn rồi mời bạn bổ sung nếu cần. Cả hai phải biết chạy demo, đọc số liệu cốt lõi và thừa nhận dữ liệu mô phỏng.
