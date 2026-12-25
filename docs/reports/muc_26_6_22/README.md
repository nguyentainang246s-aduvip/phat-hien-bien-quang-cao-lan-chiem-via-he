# 26.6.22 · Bộ dữ liệu dùng chung v15_grouped

**Đã đóng gói dữ liệu, chưa huấn luyện mô hình.** Phạm vi là biển quảng cáo đặt dưới vỉa hè theo nhãn đã duyệt. Bản này thay phương án luân phiên riêng cho E ở mục 26.6.21. Dữ liệu v14_final và kết quả cũ được giữ riêng. Mục tiêu mới là so sánh các bộ phát hiện trên cùng dữ liệu. Thí nghiệm này không tách được tác động riêng của augmentation so với D.

## Dùng gói nào

Các tệp nằm trong `data/datasets`. Kiểm tra [SHA-256](SHA256SUMS) trước khi giải nén. Gói dữ liệu chỉ lưu cục bộ.

- [v15_grouped_fit.zip](../../../data/datasets/v15_grouped_fit.zip) gồm train, valid và `v15_grouped/data.yaml`. Chỉ dùng gói này trong giai đoạn huấn luyện và lựa chọn. Truyền đường dẫn tuyệt đối của YAML sau giải nén cho Ultralytics.
- [v15_grouped_test.zip](../../../data/datasets/v15_grouped_test.zip) chứa test và `final.yaml`. Sau khi khóa mô hình, ngưỡng và quy trình, giải nén cùng thư mục cha với gói fit. Dùng `v15_grouped/final.yaml` với split test để nghiệm thu.
- [v15_grouped_reserve.zip](../../../data/datasets/v15_grouped_reserve.zip) giữ 113 biến thể thuộc nhóm valid và 112 thuộc nhóm test để truy vết. Không đưa vào train, điểm valid hay điểm test chính. Không tự động quét tất cả ảnh trong thư mục cha.

Mỗi tập chính có images, labels, manifest.csv và instances.json. YOLO dùng lớp 0. Bộ nạp SquareData của dự án đọc cùng nhãn YOLO và chuyển lớp đối tượng sang 1 cho SSDLite, giữ 0 cho nền. Nếu dùng bộ đọc COCO thì chọn thư mục images của từng tập làm gốc và dùng instances.json tương ứng. Ảnh âm có tệp TXT rỗng và một mục ảnh trong COCO. Tên A/B dùng cùng mã đại diện để đối chiếu, không phải tên lượt huấn luyện.

## Căn cứ chọn tỷ lệ

Nguồn gồm 1.320 ảnh đại diện A từ cả ba tập v14_final theo [manifest](../kiem_toan_v13_7/manifest.csv) và 749 JPEG B đã kiểm toán ở [26.6.21](../muc_26_6_21/slots.csv). Không tạo ảnh mới, không khôi phục 109 cặp đã loại. A và B là hai phiên bản của cùng mẫu. Lịch sử Roboflow chưa xác định chắc chắn đâu là file nguyên thủy. Các biến thể đã đối chiếu chỉ có trong danh sách train cũ. Cả ba tập mới đều được phép nhận bất kỳ nhóm nguồn nào.

Quy tắc thiết kế của đợt này là giữ tối thiểu 70% ảnh đại diện cho việc học và tối đa hóa số ảnh ở tập nhỏ hơn giữa valid và test. Đây là lựa chọn cân bằng cho việc chọn mô hình và nghiệm thu, không phải tỷ lệ tối ưu phổ quát. Không dùng điểm mô hình để chọn tỷ lệ hay phân ảnh.

| Tỷ lệ | Số ảnh A train / valid / test | Số nhóm train / valid / test | Tập đánh giá nhỏ hơn |
|---|---|---|---:|
| **70/15/15** | **924 / 198 / 198** | **506 / 113 / 113** | **198** |
| 70/20/10 | 924 / 264 / 132 | 503 / 151 / 78 | 132 |
| 75/15/10 | 990 / 198 / 132 | 541 / 113 / 78 | 132 |
| 80/10/10 | 1.056 / 132 / 132 | 581 / 75 / 76 | 132 |

So với 70/20/10, cùng 924 ảnh đại diện để học, test tăng 66 ảnh và 35 nhóm. Valid giảm 66 ảnh và còn 113 nhóm. Hai phương án còn lại dành thêm ảnh cho học nhưng chỉ có 132 ảnh test. Chưa có phép đo nào cho thấy tỷ lệ này cho mAP cao nhất. Xem [12 dòng thống kê](ratios.csv).

## Cách chia và ngăn rò rỉ

1. Kiểm tra SHA-256 của hai bảng nguồn, từng JPEG và nhãn A. Dùng 732 nhóm source_id ước lượng từ [quy tắc gom nhóm](../kiem_toan_v13_7/groups.py). Quét bổ sung tương quan ảnh xám 64 × 40 ở cả hai hướng với ngưỡng 0,90. Không có liên kết mới vượt ngưỡng giữa hai nhóm khác nhau. Không thể loại trừ hoàn toàn cùng địa điểm hoặc cảnh gần giống mà chưa biết nguồn.
2. Cố định số ảnh A mỗi tập. Phân phối nhóm theo kích thước, hoán đổi cả nhóm cùng số ảnh để giảm tổng sai lệch bình phương so với tỷ lệ mục tiêu. Dùng seed 42, 8 lần khởi tạo và 55 vòng mỗi lần. Đây là tìm kiếm gần đúng. Trọng số chia cho số lượng toàn bộ của từng tiêu chí với mẫu số tối thiểu 20, ưu tiên riêng số cặp B. Không đưa tập cũ vào hàm điểm.
3. Cân bằng ảnh âm, ảnh một biển, ảnh từ 5 biển, số hộp, cạnh ngắn quy đổi 640 dưới 8, dưới 16 và từ 32 pixel, sáng tối và các đặc trưng của B. Độ sáng là trung bình ảnh xám, ngưỡng tối dưới 65 và sáng từ 160. Sau lần thử sơ bộ thiếu ảnh rất sáng trong test, yêu cầu tối thiểu một ảnh rất sáng ở mỗi tập. Chỉ có bốn ảnh như vậy, phân bố 2/1/1. Không đủ để kết luận về môi trường nắng gắt. Cạnh ngắn quy đổi bằng min(w × W, h × H) × 640 / max(W, H), với w,h đã chuẩn hóa. Không dùng giá trị này làm ngưỡng loại ảnh.
4. Gán mọi B theo nhóm của A. Giữ JPEG B nguyên byte và lấy nhãn từ A đã duyệt. Với 357 ảnh lật, thay tọa độ tâm ngang x bằng 1 − x, giữ nguyên y, rộng, cao. Chỉ đưa B thuộc train vào thư mục học. Khác lịch 26.6.21, mỗi biến thể train là một mẫu bổ sung trong danh sách, nên nhóm có B được lấy mẫu nhiều hơn nhóm chỉ có A. Tác động này chung cho mọi mô hình nếu dùng cùng danh sách và cách lấy mẫu.

| Tập | A | B cùng nhóm | Ảnh dùng chính | Hộp chính | Hộp nhỏ ở 640 | Ảnh âm chính |
|---|---:|---:|---:|---:|---:|---:|
| Train | 924 | 524 | 1.448 | 4.435 | 928 | 124 |
| Valid | 198 | 113 | 198 | 601 | 127 | 17 |
| Test | 198 | 112 | 198 | 602 | 127 | 17 |

Tổng gồm 2.069 tệp ảnh, trong đó 1.844 ảnh dùng chính và 225 ảnh dự phòng. Nếu tính mọi tệp theo nhóm, phân bố là 1.448 / 311 / 310. Tỷ lệ 70/15/15 được tính trên ảnh A trước khi tăng cường. Không dùng số biến thể để tăng cỡ mẫu đánh giá độc lập. Chỉ có 17 ảnh âm mỗi tập đánh giá, chưa thể suy ra mức báo giả mỗi ngày của một camera.

| Tập v14 | Train mới | Valid mới | Test mới |
|---|---:|---:|---:|
| Train | 731 | 145 | 154 |
| Valid | 91 | 23 | 23 |
| Test | 102 | 30 | 21 |

**Giới hạn so sánh.** Test mới chứa 154 ảnh train cũ. Mọi lượt cần khởi tạo lại từ trọng số tiền huấn luyện ngoài dự án, không resume từ v13/v14 hay dùng kết quả cũ để xếp hạng. Test mới là tập giữ riêng cho đợt v15, không phải bộ dữ liệu thực địa độc lập hoàn toàn với lịch sử phát triển. So sánh trên valid, chốt trước tiêu chí chất lượng, độ trễ, bộ nhớ và ngưỡng trước khi mở test. Nếu giữ thiết kế 26.3, so SSDLite với YOLO26n cùng đầu vào 320 và đối chiếu bốn YOLO ở 640/960 riêng. Khác độ phân giải là một yếu tố gây nhiễu. Chưa có số đo Pi 4.

## Kiểm chứng và tái lập

- [Danh sách phân tập đã khóa](assignment.csv) · [Đặc trưng từng A](features.csv) · [Đối chiếu 2.069 ảnh](manifest_v15.csv) · [Liên kết bổ sung](extra_links.json).
- [Kiểm tra dữ liệu và ZIP](verification.json) đối chiếu tập nguồn, ảnh, nhãn, tọa độ lật, kích thước hộp COCO, số lượng và nội dung từng tệp. Không trùng SHA-256 ảnh, không giao nhóm đã biết.
- [Thử bộ đọc](loader_check.json) kiểm tra cấu hình YOLO và đọc đủ train, valid qua hai chế độ của SquareData trên CPU. Chưa huấn luyện hoặc chạy Colab. Notebook 26.4/26.5 còn khóa giao thức, tên tệp và SHA của v14. Cần phiên bản mới cho v15 trước khi chạy.
- Môi trường chia tập dùng Python 3.12.10, NumPy 2.5.3 và OpenCV 5.0.0. Đã lặp lại tối ưu trên cùng đặc trưng và khớp danh sách chia cùng bảng bốn tỷ lệ. [split.py](split.py) tạo lại bảng từ nguồn cục bộ. [build.py](build.py) kiểm tra khóa phân tập và từ chối ghi đè thư mục đã có. Có thể dựng bản sao với đối số `--output` trỏ tới thư mục mới. [verify.py](verify.py) và [smoke.py](smoke.py) kiểm tra bản trong data/datasets.

Chạy lại kiểm tra trên bản hiện tại từ gốc dự án bằng PowerShell.

```powershell
$py = ".venv-demo/Scripts/python.exe"
$dir = "docs/reports/muc_26_6_22"
& $py -B "$dir/verify.py"
& $py -B "$dir/smoke.py"
```
