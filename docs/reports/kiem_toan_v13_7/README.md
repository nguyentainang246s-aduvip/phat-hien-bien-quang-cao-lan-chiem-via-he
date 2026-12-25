# Kiểm toán dữ liệu biển quảng cáo đứng trước lần huấn luyện cuối

> **Đã duyệt toàn bộ.** Dùng [v14_final](../v14_final/README.md) để chuẩn bị huấn luyện. Nội dung bên dưới ghi lại trạng thái trước khi duyệt.

**Khuyến nghị dùng v14_final_candidate sau khi duyệt 20 ảnh ưu tiên.** Mở [review.html](review.html) ngay tại thư mục này, chọn **Ưu tiên đối chiếu**, bấm phím trái/phải để chuyển, nhấp ảnh để phóng to. Trang chỉ đọc. Nếu có ý kiến khác, ghi ID ảnh và phần cần sửa. Không sửa trực tiếp trong ZIP.

Ảnh nguồn, nhãn v13_7, trọng số và cấu hình triển khai giữ nguyên. Bản ứng viên có [data.yaml](../../../data/datasets/v14_final_candidate/data.yaml) và [ZIP riêng](../../../data/datasets/v14_final_candidate.zip). Các ảnh và ZIP nằm trên máy cục bộ. Trang HTML dùng đường dẫn tương đối đến ảnh gốc.

## 1. Chọn tỷ lệ theo nguồn ảnh

| Tập | Ảnh cũ | Khung cũ | Ảnh mới | Tỷ lệ mới | Nhóm nguồn ước tính mới | Khung mới | Ảnh âm mới | Ảnh từ 2 biển |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Train | 2.042 | 6.254 | 1.030 | 78,03% | 572 | 3.200 | 94 | 733 |
| Valid | 257 | 704 | 137 | 10,38% | 73 | 395 | 9 | 89 |
| Test | 267 | 718 | 153 | 11,59% | 87 | 415 | 12 | 95 |
| Tổng | 2.566 | 7.676 | 1.320 | 100% | 732 | 4.010 | 115 | 917 |

Nguồn số liệu gồm [audit.json](audit.json), [manifest.csv](manifest.csv) và [verified.json](verified.json). Nhóm nguồn là ước lượng theo quy tắc dưới đây, chưa chứng minh được số camera hay số địa điểm độc lập.

| Phương án | Train / valid / test dự kiến trên 1.320 ảnh | Đánh đổi |
|---|---|---|
| 70/20/10 | 924 / 264 / 132 | Valid lớn hơn, mất khoảng 106 ảnh học so với phương án giữ nguồn. Nếu ép tỷ lệ sẽ phải thay đổi tập giữ lại. |
| 75/15/10 | 990 / 198 / 132 | Hợp lý nếu còn nhiều vòng chọn cấu hình. Cần lập lại mốc so sánh. |
| 80/10/10 | 1.056 / 132 / 132 | Gần phân bố cũ. Lợi thêm 26 ảnh học không đáng để chuyển ảnh đã dành cho đánh giá. |
| Giữ tập gốc của ảnh đại diện | **1.030 / 137 / 153** | Không chuyển ảnh train cũ sang test, không đưa ảnh valid/test cũ vào học. Khuyến nghị cho lần chạy cuối. |

Ba hàng đầu là phép tính số lượng mục tiêu, chưa chạy train so sánh. Khi khóa theo nhóm sẽ có sai số. Valid chỉ có 73 nhóm ước tính, 9 ảnh âm, test có 87 nhóm và 12 ảnh âm, nên chênh lệch nhỏ giữa hai mô hình cần được diễn giải thận trọng. Ảnh âm chiếm 9,13% train, 6,57% valid và 7,84% test. Không bổ sung khung từ video đánh giá để cân tỷ lệ.

## 2. Vì sao bớt 1.246 ảnh

- Ghép đủ tệp JPG và TXT, giải mã toàn bộ ảnh, kiểm tra chiều EXIF, lớp 0, tọa độ, kích thước, nhãn lặp, biên ảnh và đối chiếu mọi tệp với ZIP nguồn. Có 198 ảnh không có hộp. Giữ ảnh âm, trừ các trường hợp lặp, trùng nguồn hoặc phát hiện biển bị thiếu. Đã kiểm tra 81 dòng lịch sử ứng với 78 ảnh từng loại, không tên nào quay lại.
- Có 4 bản sao trùng byte và cùng nhãn, gồm 1 valid và 3 test. Đây là một phần trong 1.079 phiên bản lặp, không cộng hai lần. Các cặp cùng tên trước phần .rf. chỉ được gộp nếu tương quan ảnh xám sau căn hướng đạt ít nhất 0,85 và số hộp bằng nhau, từng hộp có đối tác IoU trên 0,999. Hai ảnh âm cùng nguồn cũng được xét. Đã bỏ khỏi ứng viên 559 bản cùng hướng và 520 bản lật, giữ đại diện đầu theo thứ tự tên. Khác biệt phơi sáng có thể bị mất, nên giữ v13_7 để truy vết. Không xem các bản lặp là 1.079 ảnh hỏng.
- Từ mã ảnh sinh, họ tên đặc trưng và tương quan cao thu được 40 nhóm cắt qua nhiều tập. Không gom chỉ vì trùng tên số ngắn. Đối chiếu thêm đặc trưng SIFT, đối sánh hình học RANSAC trên vùng cắt giảm chữ CCTV và xem các cặp nghi vấn. Sau khi liên kết các cảnh tương tự bằng mắt, có 58 nhóm giao tập theo quy tắc bảo thủ. Một số chỉ có cùng mẫu sinh ảnh. Ví dụ nhóm ID 96 và 2082 có cùng bố cục nút giao ban đêm, 205 và 2540 cùng dãy cửa hàng. Xem [source_conflicts.csv](source_conflicts.csv) và [policy.py](policy.py). Ưu tiên test rồi valid rồi train. Tạm cách ly thêm 149 ảnh train và 10 ảnh valid. Không di chuyển ảnh giữa các tập.
- Cách ly thêm 4 ảnh train lẫn biển trên cao và 1 ảnh ghép nhiều góc. Bỏ 3 cảnh test lặp với ảnh khác trong test. Ví dụ giữ 2551 thay cho 2547 có nhãn chân biển bị tách riêng. Không dùng điểm dự đoán để chọn ảnh test. Giữ các biến thể cùng cảnh có thay đổi thật ở tập học khi không giao nguồn với tập khác.
- Sau xử lý, không có nhóm đã nhận diện đi qua hai tập và không còn ảnh trùng pixel hoặc lật đúng từng pixel. Vẫn có thể còn góc phố hoặc các ảnh sinh từ cùng tham chiếu mà phương pháp không tìm ra. [groups.py](groups.py), [scan.py](scan.py), [geometry.py](geometry.py) và [deep.py](deep.py) ghi quy tắc và công cụ tìm ứng viên.

## 3. Chất lượng nhãn và phần cần chốt

Phạm vi là biển quảng cáo đứng ở mặt đất, tính cả phần chân/khung nhìn thấy, mỗi biển một khung. Không suy diễn phần chân bị che, không gộp hai biển độc lập sát nhau, không tính bảng treo cao. Nhãn nhận diện đối tượng tách riêng với kết luận lấn chiếm theo ROI và thời gian.

Đã sửa 71 tệp, gồm 51 train, 18 valid và 2 test. [changes.csv](changes.csv) chứa toàn bộ tọa độ trước và sau theo tâm x, tâm y, rộng, cao chuẩn hóa. ID và chỉ số khung bắt đầu từ 0. Có 41 lần thêm biển, 11 lần gộp hai phần của cùng biển, 6 lần bỏ hộp thừa hoặc biển trên cao, 1 lần mở rộng đến chân, 17 lần chỉnh sai số làm tròn ở biên. Nguồn có 32 hộp vượt biên ở mức dưới một phần triệu đơn vị chuẩn hóa, 17 hộp trong số này thuộc ảnh giữ lại. Ví dụ 137 gộp chân biển hủ tiếu, 1458 thêm biển nệm, 2067 mở rộng biển vật liệu xây dựng, 2176 bổ sung hai biển nhỏ. Hai ảnh test 2475 và 2533 chỉ gộp nhãn chân với thân.

Dùng mô hình đang có để tìm ứng viên trên toàn bộ 2.299 ảnh train và valid ở 640 và 960. Letterbox vuông, ONNX Runtime CPU, lấy điểm từ 0,20 và IoU lớn nhất với nhãn gốc dưới 0,20. Lần lượt có 322 và 409 đề xuất, trong đó 12 và 97 đạt mức 0,50 sau khi làm tròn 4 chữ số. Một biển có thể xuất hiện nhiều lần. Đây là gợi ý tìm lỗi, không phải số FP, FN hay kết quả đánh giá mô hình. Mô hình cũ từng học trên dữ liệu có nguồn liên quan, có thể lặp lại lỗi nhãn cũ. Không quét dự đoán test để sửa nhãn.

[proposals.csv](proposals.csv) ghi gợi ý trên ảnh nguồn. Sau quy đổi về đại diện và so lại nhãn đã sửa, còn 40 ảnh có ít nhất một gợi ý từ 0,50. [review_notes.csv](review_notes.csv) phân loại 20 ảnh giữ nguyên vì nhầm vật nền, biển gắn cao hoặc thiếu căn cứ, 20 ảnh ưu tiên xác nhận gồm 16 train và 4 valid. Cả 20 ảnh ưu tiên vẫn nằm trong ứng viên với nhãn hiện tại. Không nhân bản hoặc tự thêm khung chưa chắc chắn.

- ID 2251, 2254 cần thống nhất phạm vi tấm quảng cáo liền quầy hàng. Nếu thay đổi quy ước, rà cả nhóm cùng nguồn kể cả 2250 và 2253.
- ID 1821, 1823, 633, 1675, 1120 cần kiểm tra điểm tựa, mép ảnh hoặc vị trí so với xe.
- ID 51, 142, 275, 276, 286, 289, 305, 657, 662, 756, 1026, 2065, 2072 là các vùng xa, bị che hoặc chói sáng.

Kiểm tra tự động phủ toàn bộ dữ liệu và có xem trực quan các nhóm rủi ro. Chưa có hai người gán nhãn độc lập từng khung. Các biển bị bỏ sót đồng thời bởi mô hình và người gán nhãn vẫn có thể tồn tại. Tên 827/1.320 ảnh có dấu hiệu Gemini, ChatGPT hoặc Duck AI. Đây là tín hiệu từ tên tệp, phần còn lại cũng chưa xác minh là CCTV thật. Không dùng bộ này để khẳng định độ chính xác thực địa.

## 4. Khóa phiên bản và dùng cho lần huấn luyện cuối

1. Xem 20 ảnh ưu tiên. Nếu chỉnh thêm, cập nhật quyết định và dựng một bản riêng, cấp SHA-256 mới, xác minh lại trước khi train. Không thay đổi tập test theo kết quả sau khi train.
2. Dùng ZIP mới ở thư mục giải nén trống. Tệp data.yaml nằm ngay ở gốc ZIP. Không chạy nguyên trạng [scripts/train_colab.py](../../../scripts/train_colab.py#L28) vì đường dẫn còn trỏ v13_clean. Chọn trọng số nền YOLO26n gốc nếu muốn tách ảnh hưởng của checkpoint cũ. Giữ seed, ghi phiên bản thư viện, thông số và SHA-256 dữ liệu. Không tiếp tục từ best.pt cũ cho phép so sánh sạch theo nhóm.
   Có thể tải ZIP và [prepare_colab.py](prepare_colab.py) lên /content của phiên Colab mới rồi chạy `%run /content/prepare_colab.py`. Khi hiện PASS, dùng biến DATA_YAML làm đối số data trong lệnh huấn luyện sau này. Tiện ích chỉ kiểm tra, giải nén, không train và từ chối thư mục đích đã có. SHA-256 được khóa theo ứng viên này.
3. Đề xuất train 960 nếu GPU đủ bộ nhớ và thời gian. Theo tỷ lệ co cạnh dài, số hộp có cạnh ngắn dưới 8 px giảm từ 110 ở 640 xuống 22 ở 960. Với ngưỡng 16 px, số hộp tương ứng là 845 và 303. Đây là kích thước hình học ước tính, không đảm bảo tăng recall. 960 xử lý diện tích đầu vào gấp 2,25 lần 640. Có thể giảm batch tùy GPU, giữ tăng cường lật ngang và ánh sáng trực tuyến hợp lý, tránh lật dọc cảnh CCTV. So hai cỡ suy luận trên valid, đo độ trễ riêng trên phần cứng đích.
4. Chọn checkpoint, kích thước và ngưỡng bằng valid. Đánh giá test ứng viên sau khi chốt. Báo cáo AP50, AP50–95, precision, recall, lỗi biển nhỏ, ảnh âm có dự đoán nhầm và lỗi do xe che. Đối chiếu mô hình cũ và mới trên cùng một phiên bản nhãn. Không so trực tiếp số trên 153 ảnh mới với số trên 267 ảnh cũ. Tập test kế thừa đã xuất hiện trong quy trình trước nên không được mô tả là tập mù hoàn toàn mới. Nếu cần tái hiện kết quả cũ, dùng v13_7 nguyên bản với đúng quy trình cũ.
5. Chạy lại video cố định với cùng ROI và GT. Đặc biệt kiểm tra xe bị bắt nhầm và mất ID4 trong gemini_generated_video_bb75d25e.mp4. Không chuyển các frame này vào train. Sửa nhãn chưa chứng minh đã khắc phục lỗi tracking hoặc che khuất. Chưa train, chưa thay model vận hành, chưa đo Pi 4.

## 5. Truy vết và kiểm tra

SHA-256 ZIP ứng viên là `b572ae30653ba5dc8fc1210347f74448b2d3317d45837023c4debfb433ffc69d`. [verified.json](verified.json) ghi kết quả giải nén tạm và đọc ba tập bằng Ultralytics 8.4.152. Kiểm tra lại từ thư mục gốc bằng PowerShell với môi trường cục bộ.

```powershell
$py = '.venv-demo/Scripts/python.exe'
$dir = 'docs/reports/kiem_toan_v13_7'
Get-FileHash -Algorithm SHA256 data/datasets/v14_final_candidate.zip
& $py -B -X utf8 "$dir/verify.py"
```

Nếu cần dựng lại trên bản sao dự án, giữ nguyên v13_7, ZIP gốc, Ho_so_13_2B.zip và đúng mô hình ONNX có hash trong audit.json. Chạy scan.py, infer.py 640, infer.py 960, build.py write, verify.py, finalize.py theo thứ tự. build.py write chỉ tạo đích chưa tồn tại. Với đích hiện có dùng build.py check để đối chiếu sau khi đã tạo dữ liệu trung gian. finalize.py kiểm tra trang bằng Node và đối chiếu lại tọa độ. Dữ liệu trung gian được ghi trong artifacts/runs/audit_v13_7. Các liên kết thủ công đã ghi cố định trong policy.py. Việc chạy lại tìm cặp SIFT chỉ phục vụ kiểm tra, không tự thay đổi quyết định. Không dùng tối ưu hóa Python -O vì các bước kiểm tra sử dụng assert.

