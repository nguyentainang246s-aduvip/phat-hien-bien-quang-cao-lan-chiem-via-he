# Sáu cảnh bổ sung nếu muốn mở rộng lên 12 video

Đợt A đã có 6 clip, nhiều biển nhỏ và 1 cảnh trống dự kiến. Đợt B ưu tiên thử báo nhầm. Đây là đề xuất về độ phủ, không phải số mẫu tối thiểu do thống kê quy định. Để giữ khả năng kiểm tra trên cảnh mới, không thay cấu hình sau khi xem kết quả đợt A. Báo riêng hai đợt.

Đặt tệp mới vào thư mục riêng `ground truth_B` ở gốc dự án. Lưu ảnh gốc kèm mã cảnh và lịch sử tạo. Dùng 6 ảnh nguồn khác nhau, tránh dùng lại ảnh, bố cục cửa hàng, cụm biển và kiểu nền của v15 hoặc 19 clip đã xem. Đặt tên H07.mp4 đến H12.mp4. Ưu tiên 10 giây, 24 fps, 1280×720. Kiểm tra tệp xuất thực tế.

## Đoạn dùng chung khi tạo ảnh và video

Ghép đoạn sau với một đoạn riêng bên dưới. Khi tạo ảnh chỉ cần mô tả bố cục. Khi tạo video dùng ảnh làm khung đầu.

> Một khung hình giám sát giao thông cố định 16:9 ở đô thị Việt Nam, camera gắn cao 7–9 m nhìn chéo xuống. Thấy mái xe, hai làn đường, xe máy, ô tô và toàn bộ bề rộng vỉa hè, phân biệt rõ bó vỉa, lát gạch công cộng và bậc riêng của nhà. Hình ảnh tự nhiên, đủ chi tiết. Giữ biển quảng cáo rõ nét tối đa ở mọi thời điểm, tuyệt đối không tự làm mờ biển. Giữ nguyên chữ, màu, số lượng biển và hình dạng biển. Camera đứng yên suốt 10 giây, không lia, không zoom, không cắt cảnh. Người và xe di chuyển tự nhiên. Không tự sinh hoặc xóa vật thể, không vẽ đường ROI, khung nhận diện, chữ hay số đếm lên ảnh.

## Đoạn riêng từng cảnh

| Tệp | Mô tả bổ sung |
|---|---|
| H07 | Buổi sáng ở khu chung cư có tủ điện, thùng rác, cây chống cọc, hàng rào kim loại và xe giao hàng. Không có biển quảng cáo đặt đất trong toàn khung. Xe tải thùng trắng chạy dọc mép vỉa hè. |
| H08 | Buổi tối trước tòa nhà văn phòng, mặt đường ướt, đèn pha quét ngang trụ điện và cửa kính. Chỉ có chữ hoặc logo gắn cao trên tòa nhà. Không có bảng quảng cáo đặt đất. |
| H09 | Ban ngày trước cửa tiệm kính mắt, hai biển quảng cáo có chân riêng đứng hoàn toàn trên bậc gạch đỏ cao hơn lối đi. Thấy trọn từng chân và mép bậc, cách mép bậc ít nhất nửa mét. Vỉa hè công cộng thông thoáng. |
| H10 | Khu phố nhiều hiệu sách, ba bảng có chân nằm hoàn toàn trong sân riêng phía sau đường ranh lát đá khác màu. Một bảng nhìn xiên, mặt bảng chiếu lên nền hè trong hình nhưng chân ở phía trong sân. Thấy rõ điểm tiếp đất. |
| H11 | Một biển bán nước đứng giữa vỉa hè, hai biển khác đặt trên bục cửa hàng cao hơn mặt hè. Các chân rõ và không chạm nhau. Người đi bộ đi qua ở phía sau biển, không khuất chân. |
| H12 | Hai biển cạnh nhau ở hai phía của ranh giới vỉa hè và sân riêng. Một xe tải màu trắng đi trên đường gần bó vỉa, che khuất một phần biển trong khoảng một giây rồi rời khỏi khung. Biển giữ nguyên vị trí. |

## Khi nhận video

1. Xem trọn clip và kiểm tra ảnh nguồn, cảnh trùng, biến dạng, số lượng, vị trí chân thực sự xuất hiện. Nhãn dựa trên video đã xuất. Không gán theo nội dung yêu cầu trong prompt.
2. Khóa đa giác trước khi chạy. Lập nhãn độc lập, ghi người duyệt, vị trí không chắc và tình huống ngoài phạm vi. Cảnh trống khác với cảnh có biển hợp lệ. Không tự loại clip vì có nhiều xe hoặc biển nhỏ.
3. Duyệt xong đợt B trước khi chấm. Chạy cùng trọng số và cấu hình, giữ toàn bộ kết quả. Nếu video không phải 24 fps, ghi riêng quy tắc lấy mẫu tương đương trước khi đo.
4. Tổng hợp theo đợt và theo nhóm tình huống. Thời gian video ngắn không đại diện cho số cảnh báo giả trên mỗi camera trong một ngày.
