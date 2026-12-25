# 26.6.23 · Sáu ô Colab cho v15_1_final

[Mở trang sao chép](copy.html) · [Notebook chung](DATN_26_6_23.ipynb) · [Sáu notebook riêng](DATN_26_6_23.zip) · [Cấu hình](protocol.json) · [Kiểm thử](verification.txt)

## Chạy một mô hình

1. Trên mỗi tài khoản dùng để chạy, đặt nguyên [v15_1_final_fit.zip](../../../data/datasets/v15_1_final_fit.zip) trong **Drive của tôi → DATN26**. Không đổi tên, không giải nén. Các ô kiểm tra SHA-256 của gói, chỉ đọc train và valid.
2. Mở [copy.html](copy.html) trên máy bằng trình duyệt, chọn nút sao chép. Nếu cần, mở tệp TXT tương ứng và bấm Ctrl + A, Ctrl + C.
3. Mở [Colab](https://colab.research.google.com/), tạo notebook, chọn GPU T4 ở phần thay đổi loại môi trường chạy. Dán nguyên mã vào **một ô**, bấm Shift + Enter, cấp quyền Drive. Nếu dùng ZIP notebook thì giải nén trên máy rồi mở một tệp ipynb trong Colab. Tránh Run all ở notebook chung.
4. Xem `MyDrive/DATN26/26_6_23/<mã lượt>/results.csv`. Ví dụ `MyDrive/DATN26/26_6_23/B_26n/results.csv`. Tệp xuất hiện sau epoch đầu tiên đã lưu. Làm mới Drive và mở lại tệp nếu bản xem trước còn cũ. Đừng chuyển đổi hoặc ghi đè tệp gốc. Có thể mở bản sao bằng Google Sheets.
5. Khi ngắt, đợi phiên cũ dừng rồi chạy lại cùng ô trên cùng Drive. Mỗi mô hình dùng thư mục riêng. Không mở hai phiên cùng ghi một thư mục. Không chỉnh tay hoặc dọn các tệp trạng thái, chỉ dùng checkpoint do mình tạo.

| Mã và mã nguồn | Mô hình | Train | Chấm PT và ONNX |
|---|---|---:|---|
| [B_v8n](cells/B_v8n.txt) | YOLOv8n | 960 | 640, 960 |
| [B_11n](cells/B_11n.txt) | YOLO11n | 960 | 640, 960 |
| [B_12n](cells/B_12n.txt) | YOLO12n | 960 | 640, 960 |
| [B_26n](cells/B_26n.txt) | YOLO26n | 960 | 640, 960 |
| [A_26n](cells/A_26n.txt) | YOLO26n | 320 | 320 |
| [A_ssdlite](cells/A_ssdlite.txt) | SSDLite320 MobileNetV3 Large | 320 | 320 |

## Đọc kết quả và tiếp tục

- Mã cài thư viện, huấn luyện và chấm điểm chạy trong tiến trình riêng. Log chi tiết ở `/content/datn_<mã lượt>.log` trên máy ảo, mất khi máy ảo bị thu hồi. Ô chỉ hiện yêu cầu kết nối Drive, thông báo hoàn thành hoặc lỗi. Nếu lỗi, lưu phần cuối thông báo. Tốc độ cài đặt, tải trọng số COCO và ghi Drive phụ thuộc phiên.
- `results.csv` có mỗi epoch một dòng. `phase` là pha lẻ/chẵn, `steps` đếm tích lũy các bước tối ưu đã gọi, `resumed=1` đánh dấu epoch đầu sau khi khôi phục. YOLO có cột mAP50-95(B), SSDLite có ap_native. Cột time của YOLO tính theo phiên, có thể về gần 0 sau khi nối. Không xếp hạng chéo bằng hai chỉ số nội bộ.
- `state.json` chỉ tới các bản last và best đã kiểm tra. Nếu ngắt giữa epoch, chạy lại epoch đó từ đầu. Ví dụ đã lưu 17, đang ở 18 thì chạy lại từ 18. Nếu chưa có epoch nào lưu thành công, bắt đầu ở 1. Khôi phục YOLO theo cơ chế Ultralytics, SSDLite khôi phục mô hình, AdamW, AMP và lịch theo epoch. Không cam kết tái lập từng bit sau ngắt phiên.
- Sau khi đã lưu epoch cuối hoặc dừng sớm, chạy lại chỉ hoàn thiện phần xuất và chấm còn thiếu. Khi đã có `complete.json`, ô kiểm tra lại các tệp. Nếu mất hoặc sai mã băm, ô dừng để người dùng kiểm tra. Giữ cả thư mục lượt chạy.
- Sau cùng kiểm tra `best.pt`, `best.onnx`, `metrics.json`, `complete.json`. So sánh trong từng nhóm ở cùng kích thước bằng metrics.json, dùng COCO AP50–95, F1, FP và recall biển nhỏ. Hai đầu ra PT/ONNX dùng cùng 198 ảnh valid, 598 hộp, 17 ảnh âm, 127 hộp có cạnh ngắn dưới 16 px quy về 640. Điểm vận hành 0,25, IoU ghép 0,50. Nếu conversion_passed là false, kiểm tra xuất ONNX trước khi dùng. Bộ test chưa tham gia chọn mô hình.

## Lựa chọn kỹ thuật

Theo [lịch 26.6.22.2](../muc_26_6_22_2/README.md), mỗi epoch lấy 924 ảnh chính, gồm 662 A và 262 B, với 2.786 hộp và 81 ảnh âm. Sau hai pha phủ đủ 1.448 tệp train. Hai bộ dữ liệu độc lập giữ Mosaic trong pha tương ứng. Chọn workers=0 để tránh đọc trước sai pha, giảm bộ nhớ và chấp nhận khả năng nạp ảnh chậm hơn. Batch 8, giữ batch cuối 4 ảnh, 116 batch/epoch. Tối đa 100 epoch, patience 25, seed 42, AdamW, lr0=0,002, AMP cho huấn luyện GPU. Dừng nếu phát hiện đổi batch.

- Nhóm B dùng chung nbs=64, tăng cường và warmup chính theo cấu hình D, tắt Mosaic 10 epoch cuối. Đây là so sánh mới trên v15_1_final, không dùng trọng số từng train với dữ liệu đồ án.
- Nhóm A dùng chung letterbox 320, đệm 114 và lật ngang xác suất 0,5. YOLO26n dùng nbs=8 để cập nhật mỗi batch như SSDLite. Hai kiến trúc vẫn khác hàm mất mát, EMA, warmup và cách chọn checkpoint nội bộ. Không coi số mini-batch là số bước cập nhật thực tế.
- [pairdata.py](pairdata.py) và [scoring26.py](scoring26.py) kế thừa phần biến đổi ảnh, chuyển trọng số, xuất SSDLite và bộ chấm của các mục 26.5 và 26.4. Các ô chứa sẵn mã nguồn, không tải script dự án từ GitHub. Giữ phiên bản gói chính theo môi trường thực nghiệm cũ.

## Xác minh cục bộ

[verify.py](verify.py) đối chiếu các bản mã, kiểm tra ZIP, thống kê nhãn, nạp ảnh 320, thử batch 960 ở ba pha lẻ–chẵn–lẻ và kiểm tra nguồn ảnh Mosaic. Có mô phỏng lỗi trước khi ghi trạng thái, trước khi ghi CSV và checkpoint hỏng. [smoke.py](smoke.py) dùng CPU, khởi tạo ngẫu nhiên, hai epoch rút gọn trên tập con, chuyển thư mục sau epoch 1, xuất và chạy PT/ONNX trên hai ảnh. Nhóm B thu nhỏ đầu vào train còn 96 px trong phép thử này. Kết quả thử chỉ xác minh đường chạy. Chưa đo T4, Google Drive thật, toàn bộ 100 epoch hoặc Pi 4.

Dựng lại bằng Python ở thư mục này với các gói cho kiểm thử đã cài đặt, gồm nbformat. Chạy `python build.py` rồi `python verify.py <thư_mục_tạm>`. Để chạy `python smoke.py <thư_mục_tạm>`, giải nén riêng gói fit vào thư mục tạm đó trước. Cần thư mục con v15_1_final. Không dùng thư mục dữ liệu gốc vì Ultralytics tạo cache. ZIP notebook là sản phẩm sinh cục bộ từ build.py.
