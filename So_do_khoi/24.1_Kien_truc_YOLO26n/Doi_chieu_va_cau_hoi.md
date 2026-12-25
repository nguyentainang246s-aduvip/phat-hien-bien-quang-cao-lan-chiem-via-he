# 24.1 · Kiến trúc mô hình YOLO26n

*Hình 2.4a. Kiến trúc YOLO26n khi suy luận với ảnh 640 × 640 pixel*

[Draw.io](Kien_truc_YOLO26n.drawio) · [SVG](Kien_truc_YOLO26n.svg) · [PNG](Kien_truc_YOLO26n.png) · [PDF](Kien_truc_YOLO26n.pdf) · [Word](Thuyet_minh_Kien_truc_YOLO26n.docx) · [Thuyết minh PDF](Thuyet_minh_Kien_truc_YOLO26n.pdf) · [Kết quả kiểm tra ONNX](Kiem_tra_ONNX.json)

## Vị trí trong báo cáo

Trong [bản thảo Chương 1 và 2](../../Chuong_1_va_2_DATN_CCTV_v2.docx), mục “Kiến trúc mô hình YOLO26n” đã có Hình 2.4 về cơ chế gán nhãn kép và mục tiếp theo có Hình 2.5 về so sánh các thế hệ YOLO. Đề xuất đặt hình mới sau phần đặc điểm YOLO26n, ngay trước “Cơ sở lựa chọn mô hình YOLO26n”. Số 2.4a là số tạm để bảo toàn các tham chiếu cũ. Nếu dùng chú thích tự động trong Word, chèn SVG và cập nhật số hình cùng danh mục hình khi ghép báo cáo.

*Nguồn đề xuất ghi dưới hình — Tác giả tổng hợp từ cấu hình YOLO26 của Ultralytics và đồ thị ONNX của mô hình đã huấn luyện trong đồ án.*

## Cách đọc

1. **Backbone** trích xuất đặc trưng từ ảnh RGB. Hình gộp các lớp đầu đến mức 1/8 để làm rõ ba đường nối sang phần kết hợp đặc trưng. Conv thực hiện tích chập, C3k2 xử lý đặc trưng theo các nhánh. Ở mức 1/32, SPPF tổng hợp thông tin trên các vùng có kích thước khác nhau, sau đó C2PSA sử dụng cơ chế chú ý.
2. **Neck** kết hợp các đặc trưng theo hai hướng. Đi từ phải qua trái, phép nội suy láng giềng gần nhất tăng gấp đôi chiều cao và chiều rộng. Concat ghép các bản đồ cùng kích thước theo chiều kênh, rồi C3k2 xử lý kết quả. Đi từ trái qua phải, tích chập bước trượt 2 giảm mỗi chiều còn một nửa trước khi ghép. Các mũi tên dọc chuyển tiếp đặc trưng tại cùng mức. P3 là đầu ra của chính khối C3k2 ở lưới 80 × 80.
3. **Head** nhận đồng thời P3, P4 và P5. Trong bản ONNX đầu cuối, nhánh một đối một dự đoán hộp bao và điểm lớp. TopK giữ các dự đoán có điểm cao nhất. Mỗi hàng gồm x₁, y₁, x₂, y₂, điểm tin cậy và mã lớp. Lớp duy nhất có mã 0, tên `bien-quang-cao`.
4. **Sau mô hình**, phần mềm lọc dự đoán và bám vết. Quyết định lập hồ sơ phụ thuộc thêm vào ROI, chuyển động, thời gian và kiểm tra trùng. Các bước này thuộc hệ thống giám sát, nằm ngoài hình kiến trúc mạng.

## Kết quả đo trực tiếp trên CPU

Bảng dùng thứ tự cao × rộng × kênh để trình bày bản đồ đặc trưng. Tệp JSON giữ thứ tự gốc của ONNX Runtime là lô × kênh × cao × rộng. Mỗi lần thử dùng một ảnh.

| Điểm lấy đặc trưng | Đầu vào 640 × 640 | Đầu vào 960 × 960 |
|---|---|---|
| Backbone, lớp 4 | 80 × 80 × 128 | 120 × 120 × 128 |
| Backbone, lớp 6 | 40 × 40 × 128 | 60 × 60 × 128 |
| Sau C2PSA, lớp 10 | 20 × 20 × 256 | 30 × 30 × 256 |
| Sau ghép lần đầu, lớp 13 | 40 × 40 × 128 | 60 × 60 × 128 |
| P3, lớp 16 | 80 × 80 × 64 | 120 × 120 × 64 |
| P4, lớp 19 | 40 × 40 × 128 | 60 × 60 × 128 |
| P5, lớp 22 | 20 × 20 × 256 | 30 × 30 × 256 |
| Đầu ra Detect, lớp 23 | 1 × 300 × 6 | 1 × 300 × 6 |

**Phương pháp.** Kiểm tra định dạng [mô hình ONNX](../../models/best.onnx), đọc siêu dữ liệu, kiểm tra bốn phép ghép và hai nhánh hồi quy, phân lớp ở mỗi mức. Bổ sung bảy đầu ra trung gian trên bản sao đồ thị trong RAM. Chạy ONNX Runtime trên CPU với cùng một ảnh train được đổi kích thước về hai hình vuông. Các tensor đều hữu hạn. Việc đổi kích thước này chỉ phục vụ kiểm tra cấu trúc. Không dùng kết quả để tính độ chính xác, FPS hay tốc độ trên Raspberry Pi 4.

**Đối chiếu kiến trúc.** Tệp `ultralytics/cfg/models/26/yolo26.yaml` trong môi trường dự án định nghĩa Backbone và Head. Hình tách phần kết hợp đa tỉ lệ trong Head thành Neck để dễ đọc. Lớp 23 nhận các lớp 16, 19 và 22. Cấu hình chung có thể khai báo nhiều lớp đối tượng. Số lớp thực tế lấy từ siêu dữ liệu ONNX và [nhãn v13_clean](../../data/datasets/v13_clean/data.yaml#L8). Mã băm của [trọng số PyTorch](../../models/best.pt) trùng với [bản YOLO26n huấn luyện ở 960](../../artifacts/experiments/model_comparison/results/yolo26n_960/weights/best.pt). Mã băm từng tệp và tên các tensor được lưu trong [phiếu kiểm tra](Kiem_tra_ONNX.json).

| Nội dung đối chiếu | Căn cứ trong dự án |
|---|---|
| Kích thước huấn luyện | [Cấu hình lần chạy](../../artifacts/experiments/model_comparison/results/yolo26n_960/args.yaml#L9) |
| Xuất ONNX đầu vào động | [Kịch bản xuất](../../scripts/train_colab.py#L107) |
| Đầu vào cơ sở và xác nhận | [Cấu hình 640](../../configs/settings.yaml#L20), [cấu hình 960](../../configs/settings.yaml#L94), [chọn kích thước](../../src/tracking/tracker.py#L208) |
| Chuyển kết quả sang bám vết | [Ngưỡng và cấu hình theo dõi](../../src/tracking/tracker.py#L339) |
| Trình tự xử lý tiếp theo | [Lưu đồ 3.3](../23.3_Luu_do_xu_ly_video/Luu_do_xu_ly_video.pdf), [lưu đồ 3.4](../23.4_Luu_do_xac_dinh_lan_chiem/Luu_do_xac_dinh_lan_chiem.pdf) |

## Năm câu hỏi bảo vệ

**1. Vì sao hình chỉ vẽ nhánh một đối một khi tài liệu có hai nhánh?**

Hình 2.4 trong bản thảo trình bày cơ chế huấn luyện. Hình 2.4a trình bày đường suy luận. Đồ thị ONNX đang dùng có các nút dự đoán một đối một ở cả ba mức và hai phép TopK. Không có toán tử NonMaxSuppression trong đồ thị đã kiểm tra.

**2. P3 có chuyên phát hiện biển nhỏ không?**

P3 có lưới dày nhất trong ba mức. Một biển nhỏ có thể còn nhiều chi tiết ở mức này. Đầu phát hiện vẫn sử dụng cả ba mức. Muốn biết đóng góp riêng của P3, cần thí nghiệm loại bỏ nhánh và so sánh trên cùng dữ liệu.

**3. Tăng từ 640 lên 960 có bảo đảm tìm đủ biển ở xa không?**

Số vị trí trên lưới P3 tăng từ 6.400 lên 14.400. Số điểm lấy mẫu tăng nhưng chi tiết đã mất do nhòe hoặc che khuất có thể vẫn thiếu. Để kết luận cần đối chiếu từng biển nhỏ với nhãn chuẩn và đo thêm chi phí xử lý.

**4. Tại sao một lớp vẫn cần sáu giá trị cho mỗi dự đoán?**

Bốn số xác định hai góc hộp, một số biểu diễn điểm tin cậy và số cuối là mã lớp. Mã lớp bằng 0 cho biển quảng cáo. Số 300 biểu thị số hàng dự đoán đầu ra cho mỗi ảnh, kể cả hàng có điểm rất thấp.

**5. YOLO26n có tự kết luận biển lấn chiếm hay không?**

Mô hình định vị biển. Hệ thống kết hợp kết quả theo thời gian và vị trí để lập hồ sơ nghi vấn. Cán bộ xem ảnh minh chứng và đưa ra quyết định duyệt.

