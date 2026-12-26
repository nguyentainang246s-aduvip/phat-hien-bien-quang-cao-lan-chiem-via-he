# 26.6.42 · Quy trình đề xuất cho bộ video đánh giá độc lập

**Đối tượng cần đánh giá là cảnh báo về biển quảng cáo đặt trên mặt đất trong vùng vỉa hè được quy ước.** Con người xem lại hồ sơ. Nhãn mô phỏng không xác lập tính hợp pháp của một cơ sở.

## 1. Khóa thiết kế trước khi chạy mô hình

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Đây là kế hoạch cho lần thu dữ liệu mới. Sáu video có nhãn hiện tại dùng theo dõi hồi quy. Bảy video mô phỏng khác dùng kiểm tra tình huống. Không dùng lại 13 cảnh này để chọn mẫu đánh giá độc lập.

1. Lập danh sách cảnh trước khi tạo video. Mỗi cảnh ghi mã nguồn ảnh, băm tệp, mô tả vị trí, ngày tạo, công cụ, phiên bản và quan hệ với các biến thể. Gộp ảnh gốc, bản lật, cắt, chỉnh sáng, clip tạo từ cùng ảnh và đoạn lặp thành cùng nhóm. Phân nhóm trước khi chia dữ liệu.
2. Đối chiếu nhóm mới với train, valid, test, ảnh dự phòng của v15_1_final và 13 video cũ. Dùng so khớp ảnh, vùng cục bộ, đối chiếu bằng mắt và nhật ký nguồn theo [26.6.41](../muc_26_6_41/README.md). Tránh sử dụng các danh sách đầu vào cũ để chấm bộ mới. Khi nghi cùng cảnh, cách ly cả nhóm chờ xác minh.
3. Lập các nhóm có biển trong ROI, biển đặt đất ngoài ROI, cảnh trống có vật dễ nhầm, biển chuyển động hoặc dừng tạm, biển kề nhau, che khuất, ban đêm và mưa nếu thực sự nhìn thấy. Ghi rõ dữ liệu do AI tạo. Chọn theo tình huống và nguồn trước khi xem kết quả. Báo số cảnh độc lập, số biển, thời lượng từng nhóm và số cảnh bị loại.
4. Chốt ROI từ ranh giới không gian quan sát được. Ghi ảnh tham chiếu, độ phân giải, lý do chọn đường biên và vùng khuất. Không dịch ROI để thay đổi nhãn từng biển. Chốt trước thời gian tối thiểu theo đặc tả đang đánh giá, cách xử lý che khuất, tiêu chí ghép, các chỉ số chính và phụ.

## 2. Hướng dẫn hai người duyệt nhãn

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Mỗi người xem độc lập toàn bộ clip gốc, ẩn dự đoán và nhãn của người kia. Kiểm tra chậm các đoạn ra vào, chuyển động và che chân. Với mỗi biển, ghi mã vật thể, khoảng nhìn thấy, hộp bao cả chân quan sát được, vị trí chân so với ranh giới, mô tả và lý do. Dùng một ID cho một biển vật lý, tách hai biển cạnh nhau. Ghi các đoạn khuất riêng. Không kéo hộp qua phần chân bị khuất nếu thiếu căn cứ.

| Trường hợp | Cách ghi |
|---|---|
| Biển đặt đất trong vùng, đứng đủ thời gian đã khóa, có căn cứ về chân | VIOLATION, kỳ vọng có một cảnh báo trong khoảng hợp lệ. |
| Biển đặt đất thấy rõ chân ngoài vùng, không bước vào vùng trong khoảng chấm | NORMAL, kỳ vọng không cảnh báo. Chọn cả trường hợp mặt biển chiếu lên ROI nhưng chân ở ngoài. |
| Biển được mang đi, dừng ngắn hoặc đổi vị trí | Đánh dấu tình huống động và lập mốc theo thời gian. Chấm riêng theo sự kiện khi có công cụ hỗ trợ quỹ đạo. |
| Biển ốp tường, biển treo cao, ô tô, xe máy, tủ hàng | Ghi là vật gây nhiễu. Không tạo nhãn NORMAL cho từng vật này để tăng TN. Cảnh báo không có biển mục tiêu tương ứng được tính FP. |
| Khuất chân, cắt mép, khó phân định loại biển, ảnh AI biến dạng | Ghi chờ phân xử kèm khung và lý do. Không tự động gán NORMAL. |
| Không có biển nào thuộc phạm vi trong cả clip | Áp dụng quy trình cảnh trống ở mục 4. |

Hai người đối chiếu số biển, ID, loại, khoảng thời gian và IoU giữa các hộp. Lưu cả bất đồng ban đầu và quyết định cuối. Ghi riêng tỷ lệ đồng thuận nhãn trên các cặp đã thống nhất danh tính và số vật thể chỉ một người gán. Nếu chưa thống nhất, tách cảnh tranh chấp trước khi xem dự đoán và ghi lý do. Chỉ dùng nhãn đã duyệt cho tập chính.

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_26_6_42/protocol42.py:15–25, src/evaluation/scoring.py:123–161,175–223] Bộ kiểm tra hiện dùng hai nhãn VIOLATION và NORMAL, một hộp đại diện mỗi nhãn. Trạng thái chờ phân xử hoặc đối tượng ngoài phạm vi thuộc sổ rà soát riêng. Không đưa IGNORE vào tệp chấm. Không biến clip chưa gán đủ thành clip trống. Với ca động hoặc khoảng ngắn, kiểm tra thời điểm cảnh báo thực tế và quỹ đạo, chưa gộp với bảng hiện hành.

## 3. Chấm và báo cáo

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Quy ước cần ghi trước khi mở bộ độc lập.

- Khóa mã băm video, ROI, nhãn, trọng số, mã chấm, cấu hình, mã phiên bản và lịch lấy mẫu. Ghi riêng cấu hình chạy trên máy tính và Pi 4. Đặt trước một cấu hình chính. Không chọn cấu hình theo điểm tập độc lập.
- Báo TP, FP, FN, TN theo [quy ước đã kiểm toán](README.md), số TN có track và TN không ghép. Ghi riêng FP không ghép, cảnh báo lặp, độ trễ và số clip lỗi. Đối chiếu từng cặp cạnh tranh hoặc đồng điểm. Báo bổ sung phép ghép bắt buộc IoU trung vị ≥ 0,50 và kiểm tra hộp tại thời điểm cảnh báo.
- Cộng số đếm trước khi tính Precision = TP/(TP+FP), Recall = TP/(TP+FN), F1 = 2TP/(2TP+FP+FN). Ghi “không xác định” nếu mẫu số bằng 0. Không nhầm Precision cảnh báo với mAP của bộ phát hiện hoặc tỷ lệ biển nhìn thấy. Không trộn số track và số lần phát thông báo.
- Với cùng một cấu hình, báo số liệu từng cảnh và từng nhóm. Nếu ước tính bất định, lấy mẫu lại theo nhóm nguồn độc lập, giữ các biến thể cùng nhóm. Khi số nhóm quá ít, trình bày số đếm và giới hạn. Không coi mỗi khung hay các lần chạy lại là mẫu độc lập.
- Sau khi mở kết quả, giữ nguyên bảng đã khóa. Nếu phát hiện thiếu nhãn, làm biên bản, phát hành phiên bản nhãn mới và chấm lại tất cả cấu hình liên quan. Khi đã dùng kết quả để chỉnh mô hình, chuyển tập đó sang hồi quy và chuẩn bị nhóm mới cho kiểm thử độc lập.

## 4. Đo video không có biển mục tiêu

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_26_6_42/background42.py:10–73, docs/reports/muc_26_6_42/protocol42.py:95–141] Dùng clip tốc độ khung hình cố định, đủ số khung, có ROI và có quyền sử dụng. Video có biển đặt đất hợp lệ ngoài ROI vẫn cần nhãn NORMAL. Công cụ dưới đây chỉ dùng khi **không có bất kỳ biển đặt đất thuộc phạm vi nào** trong toàn clip.

Từ thư mục gốc, thay đường dẫn minh họa bằng tệp thật. Dùng tên tệp đầu ra mới cho từng clip và từng cấu hình.

```bash
python -B docs/reports/muc_26_6_42/background42.py prepare "video/nen01.mp4" "roi/nen01.json" "nen01_review.json"
```

Xem trọn video và ROI. Sau khi hai người đã thống nhất, điền mã người duyệt vào `reviewer` và đặt `reviewed_empty` thành `true` trong JSON. Giữ `ground_truth_items` là danh sách trống và giữ nguyên mã băm, định danh, thời lượng và số khung do công cụ tạo. Công cụ kiểm tra hồ sơ đã xác nhận, không thể tự xác thực người duyệt đã xem hết clip.

```bash
python -B docs/reports/muc_26_6_42/background42.py score "video/nen01.mp4" "roi/nen01.json" "nen01_review.json" --skip 11 --recheck --out "nen01_result.json"
```

Cấu hình dùng mô hình trong dự án, toàn khung và bật kiểm tra lại ROI khi có `--recheck`. Với nguồn 24 fps, bỏ 11 khung sau mỗi lần lấy mẫu tương ứng 2 Hz. Kiểm tra nhịp cho nguồn khác. Công cụ từ chối hồ sơ chưa xác nhận, sai nguồn, thiếu lượt lấy mẫu hoặc lỗi kiểm tra ROI. Giữ lại mọi lần chạy lỗi trong biên bản, không ghi 0 FP cho lần chạy lỗi.

Đếm tất cả sự kiện cảnh báo, kể cả lặp trên cùng ID. Đọc `metrics.false_alerts`, `metrics.seconds`, `metrics.any_false_alert` và danh sách `events`. Tính **báo giả/giờ = 3.600 × tổng số sự kiện / tổng số giây video nguồn duy nhất** trong cùng cấu hình. Báo thêm tỷ lệ clip có ít nhất một cảnh báo. Không cộng TN theo khung, không gán Precision 100% khi không có dự đoán, không dùng thời gian chạy CPU làm mẫu số. Chỉ báo theo camera-ngày khi có đủ quan sát camera thực. Không quy đổi clip mô phỏng ngắn hoặc lặp thành độ tin cậy 24/7.

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_26_6_42/smoke42.py] Đã kiểm tra đường chạy bằng tín hiệu xám nhân tạo 240 khung trong 10 giây, từ chối hồ sơ chờ duyệt, sau đó thực hiện 20 lượt suy luận và ghi 0 sự kiện. Phép thử này kiểm tra công cụ. Chưa có số liệu thực địa về tỷ lệ báo giả trên video trống.
