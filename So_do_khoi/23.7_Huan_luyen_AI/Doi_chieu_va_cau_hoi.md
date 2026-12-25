# 23.7 · Xây dựng và huấn luyện YOLO26n

*Hình 4.1. Lưu đồ xây dựng và huấn luyện mô hình YOLO26n*

[Draw.io](Huan_luyen_AI.drawio) · [SVG](Huan_luyen_AI.svg) · [PNG](Huan_luyen_AI.png) · [PDF](Huan_luyen_AI.pdf) · [Thuyết minh Word](Thuyet_minh_Huan_luyen_AI.docx) · [Thuyết minh PDF](Thuyet_minh_Huan_luyen_AI.pdf)

## Cách đọc hình

Đ và S lần lượt là đúng và sai. Vòng lặp bên trái dành cho người chuẩn bị dữ liệu. Khi phát hiện lỗi, người gán nhãn sửa hộp hoặc lớp rồi kiểm tra lại. Vòng lặp bên phải dành cho quá trình học. Mỗi epoch dùng tập train để cập nhật trọng số và tập valid để đánh giá. Khi dừng, chương trình lấy lại trọng số tốt nhất theo kết quả xác thực. Tập test nằm sau vòng lặp này.

Lưu đồ tổng hợp quy trình chuẩn bị dữ liệu, huấn luyện và đưa mô hình vào sử dụng. Các bước thu thập, gán nhãn và sửa nhãn thuộc khâu chuẩn bị. Kịch bản huấn luyện nhận dữ liệu đã chia sẵn. Hình không mô tả một công cụ tự động thu thập hoặc tự sửa nhãn.

## Căn cứ cho các khối

| Khối | Nội dung có thể kiểm chứng | Nguồn |
|---|---|---|
| Chuẩn hóa và chia tập | Một lớp biển quảng cáo. Nhãn gồm mã lớp, tâm hộp, chiều rộng và chiều cao theo tỷ lệ. Tài liệu dữ liệu mô tả cách chia theo nhóm với seed 42. | [Cấu hình lớp](../../data/datasets/v13_clean/data.yaml#L4), [thống kê và cách chia](../../data/datasets/v13_clean/README.txt#L3) |
| Khởi tạo và huấn luyện | Nạp YOLO26n đã học trước, đầu vào 960, batch 8, AdamW, tối đa 100 epoch, patience 25. | [Cấu hình lần chạy](../../artifacts/experiments/model_comparison/results/yolo26n_960/args.yaml#L3), [mã huấn luyện thí nghiệm](../../artifacts/experiments/model_comparison/colab_train_compare.py#L272) |
| Xác thực và dừng | Nhật ký có 82 epoch. Cột mAP50–95 trên valid đạt giá trị cao nhất 0,62692 ở epoch 57. Khoảng cách 25 epoch phù hợp với cấu hình dừng sớm. | [Epoch 57](../../artifacts/experiments/model_comparison/results/yolo26n_960/results.csv#L58), [epoch cuối](../../artifacts/experiments/model_comparison/results/yolo26n_960/results.csv#L83) |
| Chọn trọng số và kiểm thử | Chương trình đọc lại bản tốt nhất. Thí nghiệm chạy trọng số PyTorch trên tập test ở hai kích thước. | [Chọn trọng số](../../scripts/train_colab.py#L75), [chạy kiểm thử](../../artifacts/experiments/model_comparison/run_test_eval_all.py#L40) |
| Xuất ONNX và kiểm tra CPU | Kịch bản xuất với đầu vào động. Cấu hình đặt kích thước cơ sở 640 và xác nhận 960. Bộ bám vết quyết định khi nào tăng kích thước. | [Xuất ONNX](../../scripts/train_colab.py#L107), [cấu hình](../../configs/settings.yaml#L18), [xác nhận](../../configs/settings.yaml#L94), [chọn kích thước](../../src/tracking/tracker.py#L208) |

## Kiểm kê dữ liệu và kết quả

Đếm trực tiếp các ảnh và tệp nhãn cùng tên trong v13_clean cho kết quả sau.

| Tập | Ảnh | Hộp | Tệp nhãn rỗng |
|---|---:|---:|---:|
| train | 2.140 | 6.655 | 164 |
| valid | 267 | 724 | 17 |
| test | 267 | 718 | 20 |
| **Tổng** | **2.674** | **8.097** | **201** |

Mỗi dòng nhãn có năm trường, mã lớp 0, tâm hộp trong khoảng [0, 1] và hai kích thước trong khoảng (0, 1]. Không thấy ảnh trùng từng byte giữa các tập. Phép kiểm này vẫn có thể bỏ qua các ảnh gần trùng, cùng cảnh hoặc sai nhãn về nội dung. Chưa có cơ sở để coi 267 ảnh test là 267 cảnh độc lập.

Các số liệu sau lấy từ kết quả đã lưu của lần đánh giá trên 267 ảnh test và 718 hộp. Mục 23.7 không chạy lại phép đo mAP.

| Đầu vào PyTorch | Precision | Recall | mAP50 | mAP50–95 |
|---|---:|---:|---:|---:|
| [960 × 960](../../artifacts/experiments/model_comparison/results/all_models_test_direct.json#L31) | 85,39% | 83,86% | 88,65% | 63,56% |
| [640 × 640](../../artifacts/experiments/model_comparison/results/all_models_test_direct.json#L89) | 88,85% | 80,99% | 86,33% | 57,69% |

## Truy nguyên mô hình

- SHA-256 của [trọng số hiện tại](../../models/best.pt) trùng với [trọng số YOLO26n của thí nghiệm](../../artifacts/experiments/model_comparison/results/yolo26n_960/weights/best.pt) là `76f8787dd4c76690b45a8fa66d88b1d213d0ef03e437cfab3ddf6ee926487a12`.
- SHA-256 của [bản ONNX hiện tại](../../models/best.onnx) là `8c3b397d354b47a26cbb63239180bfaec616013ac0dd1e4ac58daf5f9f7ec958`. Siêu dữ liệu ghi YOLO26n, một lớp và đầu vào động. ONNX Runtime trên CPU nhận hai tensor toàn số 0 có kích thước 1 × 3 × 640 × 640 và 1 × 3 × 960 × 960. Cả hai đầu ra có dạng 1 × 300 × 6 và chỉ chứa giá trị hữu hạn. Phép thử này kiểm tra khả năng chạy. Để kết luận độ chính xác tương đương giữa hai định dạng cần đánh giá ONNX riêng trên ảnh có nhãn.
- [Cấu hình cũ](../../artifacts/evaluation/train_v13_clean/content/runs/detect/runs/detect/train_v13_clean/args.yaml#L3) ghi YOLOv8n ở 1280. [Nhật ký kiểm thử cũ](../../artifacts/evaluation/test_eval_v13_clean.log#L2) ghi đầu vào 1280 và mAP50 90,44%. Không gán kết quả đó cho YOLO26n ở 960.
- [Kịch bản đối chiếu nhiều mô hình](../../artifacts/experiments/model_comparison/run_test_eval_all.py#L27) đã kiểm thử nhiều ứng viên. Khi bảo vệ, chỉ khẳng định tập test nằm ngoài vòng cập nhật trọng số. Không khẳng định tập test chỉ được mở một lần hoặc chưa bao giờ được dùng để so sánh mô hình.

## Năm câu hỏi bảo vệ

**1. Vì sao cần cả valid và test khi hai tập cùng có 267 ảnh?**

Hai tập có nhiệm vụ khác nhau. Valid cung cấp phản hồi trong quá trình học để theo dõi tiến bộ và chọn trọng số. Test đánh giá bản đã chọn sau khi kết thúc huấn luyện.

**2. Tại sao cấu hình 100 epoch nhưng nhật ký chỉ có 82?**

100 là giới hạn trên. Cấu hình cho phép dừng nếu kết quả không cải thiện trong 25 epoch. Từ đỉnh mAP50–95 trên valid ở epoch 57 đến epoch cuối 82 cách nhau đúng 25 epoch. Vì vậy cần phân biệt epoch đạt đỉnh với epoch kết thúc.

**3. Tại sao huấn luyện ở 960 nhưng lúc chạy lại thấy 640?**

Kích thước huấn luyện và suy luận có thể khác nhau. Bản ONNX nhận đầu vào động. Cấu hình dùng 640 cho phần lớn lượt xử lý và tăng lên 960 khi xác nhận. Bảng trên cho thấy Recall của bản PyTorch cao hơn 2,87 điểm phần trăm ở 960 trên tập ảnh này.

**4. mAP50 88,65% có nghĩa là hệ thống xác định đúng 88,65% vụ lấn chiếm không?**

Không. Chỉ số này đánh giá hộp phát hiện biển trên ảnh ở ngưỡng IoU 0,5. Đánh giá vụ việc cần đối chiếu cảnh báo với nhãn video, có xét vùng vỉa hè, chuyển động, thời gian và trùng lặp.

**5. Làm thế nào chứng minh đúng mô hình đang báo cáo?**

Đối chiếu mã băm của hai tệp trọng số PyTorch, mở cấu hình và nhật ký cùng thư mục thí nghiệm, rồi chọn đúng dòng YOLO26n và kích thước đầu vào trong tệp kết quả test. Khi thay mô hình hoặc tập dữ liệu, cần lưu kết quả đánh giá mới riêng.
