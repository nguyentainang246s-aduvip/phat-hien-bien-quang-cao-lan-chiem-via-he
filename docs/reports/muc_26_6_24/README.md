# 26.6.24 · Kiểm toán sáu lượt 26.6.23 trên v15_1_final

[Notebook Colab một ô](Kiem_tra_26_6_24.ipynb) · [Mã để sao chép](Kiem_tra_26_6_24.txt) · [Kiểm thử](verification.txt) · [Giao thức gốc](../muc_26_6_23/protocol.json)

## Cách dùng

- Có thể chờ các lượt kết thúc rồi gửi nguyên ZIP từng thư mục mô hình hoặc cả thư mục `26_6_23`. Giữ cả các tệp checkpoint đánh số, session, state, args và dự đoán. Công cụ không cần GPU, ảnh test hay tải lại dataset để đọc các lượt đã xuất.
- Để tự xem trên Colab, mở notebook riêng trên CPU, kết nối Drive rồi chạy một ô. Mặc định đọc `MyDrive/DATN26/26_6_23`. Không đổi loại máy trong phiên T4 đang train. Nếu chỉ có ba lượt trên Drive này, ba lượt kia sẽ ghi “Chưa nhận”. Để xem chung, có thể đặt hai ZIP của hai tài khoản trong một thư mục riêng và đổi THU_MUC theo đường dẫn tính từ MyDrive. Mỗi tài khoản cần có quyền đọc đầu vào mình kiểm tra.
- Báo cáo mới nằm trong `MyDrive/DATN26/26_6_24/<thời điểm>`. Tải `report.html` rồi mở bằng trình duyệt. Các tệp còn lại gồm `training.csv` theo lượt, `valid.csv` theo mô hình, kích thước và định dạng cùng `audit.json` chứa nguồn tệp, mã băm và chuỗi số liệu.
- Thư mục đang đồng bộ có thể thiếu tệp hoặc lệch state và CSV. Đợi ghi xong rồi chạy lại kiểm toán trước khi kết luận. Chương trình chỉ đọc đầu vào. Nó không nối các mảnh ZIP bị chia của cùng một lượt, không tự chọn giữa các bản trùng và không tự tiếp tục huấn luyện.
- Từ máy tính, dùng Python 3.11 trở lên với PyYAML và pycocotools 2.0.11. Chương trình tạo thư mục đầu ra mới. Mã thoát 0 khi cả sáu lượt đạt đối chiếu, 2 nếu còn lượt chưa nhận hoặc có vấn đề. Ví dụ chạy tại thư mục gốc dự án

```powershell
python docs/reports/muc_26_6_24/audit24.py "tai_khoan_1.zip" "tai_khoan_2.zip" --out "artifacts/runs/kiem_tra_24_lan_1"
```

## Phạm vi kiểm toán

1. [build.py](build.py) chốt giao thức và SHA-256 của mã nhúng trong cả sáu ô đã phát hành. Mã nguồn được chuẩn hóa xuống dòng khi đóng gói ở mục 26.6.23. Bản sửa MPLBACKEND chỉ đổi phần gọi tiến trình. Dựng lại Ground Truth từ valid trong ZIP fit có SHA-256 khớp, dùng hàm truth gốc. Không dùng test. [reference24.py](reference24.py) chứa bộ chấm và mã băm tham chiếu. Khi kiểm tra kết quả không thực thi mã trong ZIP, không giải nén ZIP đầu vào và không nạp pickle từ trọng số.
2. [audit24.py](audit24.py) đối chiếu protocol, thông tin phiên, cấu hình YOLO đã lưu, epoch liên tục, CSV với state và CSV gốc YOLO, lịch pha lẻ/chẵn 924 ảnh chính gồm 262 biến thể, 116 batch, SHA-256 checkpoint đang được tham chiếu, lịch nối, epoch tốt nhất, điều kiện dừng. Đầu vào SSD không có args.yaml và loss valid. Không yêu cầu lưu những trường mà phiên bản này không tạo.
3. Số bước tối đa ước tính theo lịch tích lũy của Ultralytics 8.4.152, có xét warmup và lần khởi động lại. Nếu đủ 100 epoch, không bị ngắt, nhóm B có tối đa 1.513 lần gọi bước tối ưu, nhóm A có 11.600. Đây là giới hạn theo cấu hình. Lấy số thực ghi nhận từ steps, không suy ngược nguyên nhân giảm chỉ từ một cột. AMP có thể bỏ qua một số lần cập nhật.
4. Kiểm tra danh sách và SHA-256 đầu ra, đối chiếu Ground Truth 198 ảnh, 598 hộp, 17 ảnh âm và 127 hộp nhỏ. COCOeval có thể thêm hai cờ tạm khi chấm SSDLite trước khi xuất, chỉ chấp nhận đúng giá trị theo vùng diện tích. Sau đó tính lại AP50, AP50–95, P/R/F1, TP/FP/FN, recall nhỏ và ảnh âm có cảnh báo từ các tệp dự đoán. Điểm vận hành 0,25 và IoU 0,50. Chấm riêng PT, ONNX tại 320 cho A, 640 và 960 cho B. Khi ΔAP > 0,005 hoặc ΔRecall nhỏ > 0,02 ở bất kỳ kích thước nào, lượt được ghi “Cần kiểm tra” và loại khỏi valid.csv. Xem chi tiết trong audit.json.
5. Đồ thị AP nội bộ và loss theo epoch dùng các trục riêng. Loss YOLO là tổng ba thành phần box, cls, dfl. Không so sánh trị số loss khác kiến trúc. Báo cáo trung bình và độ lệch chuẩn tổng thể của tối đa 10 epoch cuối. Từ 20 epoch, so hai cửa sổ 10 epoch liền nhau. Cảnh báo khi loss train giảm trên 3% và AP giảm trên 0,01, hoặc AP cuối dưới 0,25, thay đổi dưới 0,005 và loss train thay đổi tối đa 3%. Cũng đánh dấu loss valid tăng trên 5% hoặc độ lệch chuẩn AP trên 0,02. Đây là tiêu chí gợi ý rà soát, chưa đủ kết luận quá khớp hay học chưa đủ.
6. “Đã đối chiếu” nghĩa là tệp và số liệu nhất quán. Công cụ sử dụng lại công thức chấm của dự án, chưa suy luận lại từ trọng số và chưa kiểm tra tốc độ. SHA-256 do lượt chạy cung cấp không chứng thực nguồn phát hành. Phiên 26.6.23 kiểm tra trọng số COCO khi tải nhưng không lưu tệp khởi tạo, danh sách từng ảnh thực đọc hoặc log AMP đầy đủ. Chỉ có thể xác nhận các khai báo, mã và lịch sử đã lưu. Không thể suy ra trạng thái GPU đang chạy từ một ZIP.

## Tái kiểm tra

Chạy `python build.py` trong thư mục này khi cần dựng lại gói, rồi `python test_audit24.py` trong môi trường kiểm thử của 26.6.23. Bộ thử dùng Store gốc và bộ nhãn valid thật cùng dự đoán giả lập trong thư mục tạm. Điểm giả lập chỉ phục vụ kiểm tra và không được dùng làm kết quả nghiên cứu.
