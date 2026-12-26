# 26.6.41 · Kiểm toán trùng nguồn giữa 13 video và v15_1_final

**Kết luận.** Có bằng chứng mạnh về nội dung chung giữa hai video GT và ảnh **train**, cùng một video GT với ảnh **test**. Chưa phát hiện khung hình nào giống toàn bộ điểm ảnh với ảnh trong v15. Hình học và nhiều biển đặc trưng lặp lại dù góc máy, ánh sáng hoặc phương tiện đã thay đổi. Chưa có nhật ký tạo video để xác nhận tệp cha, quá trình tạo ảnh hoặc chiều sao chép.

[Mở đối chiếu 3 cảnh trên máy kiểm toán](../../../artifacts/runs/audit_26_6_41/doi_chieu_26_6_41.html) · [13 video](scenes.csv) · [51 cặp rà kỹ](detail.csv) · [Phân tích độ nhạy](sensitivity.csv) · [Mã băm](SHA256SUMS)

## 1. Bằng chứng và quyết định

| Video | Liên hệ trong v15 | Đối chiếu trực quan | Quyết định |
|---|---|---|---|
| videotesst2.mp4 | train · nhóm 324 · A00324, A00407, A02380 và hai biến thể B | Cụm Cơm cháo – Phở – Lươn, Hoa tươi, bảng đen và cây. Khung 1 và A00407 có 82 điểm khớp hình học. | Rủi ro cao khi đánh giá cảnh chưa thấy |
| video test3.mp4 | train · nhóm 1936 · A01936, A01938, A01940 và hai biến thể B | Cụm Chăn – Ga – Gối – Đệm, Sofa giá rẻ, bảng Tổng đại lý đệm, mặt tiền và hộp xanh. Khung 1 và A01936 có 29 điểm khớp. | Rủi ro cao khi đánh giá cảnh chưa thấy |
| video test.mp4 | test · nhóm 2445 · A02445, A02446, A02448 | Biển Tóc, Cơm và mái hiên xanh. Cảnh khác ánh sáng. Khung 1 và A02446 có 45 điểm khớp. | Phụ thuộc giữa cảnh phát triển và test ảnh. Chưa thấy bằng chứng nhóm này vào train |
| videotest4.mp4, videotest5.mp4, videotest6.mp4 | Chưa tìm thấy liên hệ rõ | Các cặp gần nhất có chữ, tông màu hoặc dấu thời gian giống nhau nhưng thiếu cụm vật thể tương ứng. | Giữ trong bộ phát triển |
| S01–S07 | Chưa tìm thấy liên hệ rõ | Đã kiểm tra toàn khung và các vùng tham chiếu. | Giữ riêng để hồi quy |

[SỐ LIỆU THỰC NGHIỆM: [detail.csv](detail.csv), [manifest.csv](../muc_26_6_22_2/manifest.csv), [vùng biển](regions.csv), [đối chiếu các nhóm](../../../artifacts/runs/audit_26_6_41/related.jpg), [cặp dễ nhầm](../../../artifacts/runs/audit_26_6_41/borderline.jpg)]

Mỗi nhóm bao gồm toàn bộ họ ảnh theo manifest để quản lý thận trọng. Mức tương đồng của từng thành viên khác nhau. Chẳng hạn A02448 chỉ có 6 điểm khớp khi rà kỹ. Không coi cả 13 tệp của ba nhóm là 13 bản trùng chính xác. Ba nhóm đã nằm riêng từng tập theo manifest. Phép kiểm toán này tập trung vào liên hệ video – ảnh, chưa kiểm toán lại toàn bộ cặp ảnh nội bộ v15.

**Liên hệ với mô hình.** SHA-256 của gói fit khớp [hồ sơ kiểm toán huấn luyện](../muc_26_6_29/group_b/audit.json). Đã kiểm tra từng ảnh train trong ZIP và lịch luân phiên 924 vị trí mỗi epoch. Cả 10 tệp của hai nhóm train đều có trong lịch lẻ/chẵn. Mã băm best.onnx của B_11n khớp mô hình đang dùng và [đầu vào mục 26.6.39](../muc_26_6_39/inputs.json). Danh sách này cho biết dữ liệu được đưa vào lịch học, chưa đo được mức mô hình ghi nhớ mỗi biển.

## 2. Ảnh hưởng tới số liệu báo cáo

Tổng hợp lại các kết quả theo đối tượng đã lưu tại [26.6.38](../muc_26_6_38/scores.csv), đối chiếu tổng với [26.6.39](../muc_26_6_39/scores.csv). Không chạy lại huấn luyện, thay Ground Truth hoặc chọn ngưỡng. Bảng dưới dùng YOLO11n, bật xác minh ROI, nhịp 2 Hz theo thời gian nguồn.

| Phạm vi | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Đủ 6 video | 40 | 0 | 3 | 2 | 100% | 93,02% | 96,39% |
| Tách video 2 và 3 có liên hệ train | 29 | 0 | 1 | 1 | 100% | 96,67% | 98,31% |
| Tách cả 1, 2, 3 | 24 | 0 | 1 | 0 | 100% | 96,00% | 97,96% |

[SỐ LIỆU THỰC NGHIỆM: [12 tổ hợp, gồm 8 Hz và đối chứng tắt xác minh](sensitivity.csv)]

Điểm tăng khi tách video 2 và 3 vì đã tách cả hai trường hợp bỏ sót. Ba clip cuối chỉ có 25 nhãn dương, không có nhãn NORMAL. Cảnh báo xác nhận không ghép được vẫn có thể tạo FP. Chưa thể quy Precision 100% cho trùng dữ liệu, cũng chưa thể suy ra mức báo sai của cảnh mới. Các hàng sau là phân tích độ nhạy hậu nghiệm. Giữ nguyên hàng đầu làm kết quả phát triển. Không chọn hàng có F1 cao nhất thay cho kết quả chính.

[ĐÃ XÁC MINH TRONG CODE: [scoring.py dòng 175–223 và 248–290](../../../src/evaluation/scoring.py#L175), [verify41.py](verify41.py)]

## 3. Phạm vi và quy trình

| Tập | Ảnh | Hộp biển | Vai trò |
|---|---:|---:|---|
| train | 1.448 | 4.403 | A và các biến thể B theo lịch |
| valid | 198 | 598 | Đánh giá khi phát triển |
| test | 198 | 597 | Kiểm toán liên hệ hình ảnh |
| reserve | 225 | 693 | 112 biến thể của valid và 113 của test |
| Tổng | 2.069 | 6.291 | Không dùng YOLO để dự đoán trên test |

1. **Định danh.** Kiểm tra tệp theo SHA-256 của [manifest ảnh](../muc_26_6_22_2/manifest.csv), [13 nguồn video](../muc_26_6_37/inputs.json) và [GT v1.1](../../../configs/ground_truth/v1.1/labels.json). Kiểm tra tên tệp, kích thước, lớp và số hộp. So SHA-256 điểm ảnh BGR kèm kích thước giữa 3.072 khung và toàn bộ ảnh, gồm cả khung lật ngang. Không có cặp trùng chính xác.
2. **Sàng lọc toàn khung.** Mỗi khung và phiên bản lật ngang so với 2.069 ảnh bằng dHash 64 bit và pHash 64 bit dùng DCT. Tổng 12.711.936 cặp có hướng. Khoảng cách tối thiểu lần lượt là 10 và 12 bit. Hai cực tiểu có thể thuộc hai cặp khác nhau. Chỉ dựa vào băm sẽ bỏ sót ba cảnh trên. [Ảnh](images.csv) · [Khung](frames.csv) · [Cực tiểu theo cảnh và tệp](nearest.csv).
3. **Tìm ảnh cùng cảnh.** Sàng lọc thêm 429 tệp ảnh ứng viên cục bộ, 415 nội dung tệp riêng. Có 14 ảnh rất gần khung đầu của 13 video, trong đó có hai tệp gần video 2. Từ 150 đến 220 điểm khớp và SSIM sau căn chỉnh từ 0,8345 đến 0,94682. Chưa có tệp nào trong kho ứng viên trùng SHA-256 tệp với v15. Đối chiếu riêng 14 ảnh với v15 theo tên, băm, đặc trưng và hình học trên 441 cặp rút gọn. [Ảnh cùng cảnh](stills.csv) · [Kết quả lọc](still_pairs.csv) · [Hình đối chiếu cục bộ](../../../artifacts/runs/audit_26_6_41/sources.jpg).
4. **Hình học.** Trích SIFT với cạnh dài 544 px. Tìm gần đúng bằng FLANN theo khối, lấy 12 láng giềng, mỗi điểm chỉ bỏ một phiếu cho mỗi ảnh. Chọn bốn tệp đứng đầu theo từng tiêu chí trong từng phân vùng, thêm các trường hợp tổng khoảng cách ≤22, một mã ≤6 hoặc ≥12 phiếu. Kiểm tra 992 cặp cảnh–ảnh, gồm 835 cặp v15 và 157 cặp ảnh ứng viên. Thử khung đầu, giữa, cuối ở cả hai hướng, ghép hai chiều, kiểm tra tỷ lệ 0,8 và homography RANSAC trên tọa độ chuẩn hóa, dung sai 0,012. Ưu tiên số điểm khớp nhân căn bậc hai diện tích phủ. SSIM cục bộ 11×11 trên phần giao sau căn chỉnh nếu đủ hỗ trợ, nếu không so trực tiếp và ghi aligned=0. SSIM thấp có thể do đổi góc, thời điểm hoặc tái tạo nền. [geometry.csv](geometry.csv).
5. **Vùng biển.** Trích đặc trưng MobileNetV3 Small ImageNet cố định, độc lập trọng số dự án, ảnh 160×160, cosine trên vector 576 chiều. Dùng 45 hộp GT và 29 vùng tham chiếu kỹ thuật trên 7 clip, gồm một biển di chuyển trong khoảng có tọa độ. So với 6.291 hộp v15. Lưu ba ứng viên mỗi tập cho từng biển và toàn cảnh. 1.044 dòng gồm cả biến thể có thể cùng nhóm, không phải 1.044 mẫu độc lập. Đối chiếu thêm SSIM sau chuẩn hóa kích thước. Ví dụ V2_OBJ_1 gần B00324 với cosine 0,968052. Điểm cao riêng lẻ có thể chỉ do kiểu chữ hay màu sắc. [regions.csv](regions.csv) · [74 vùng](../../../artifacts/runs/audit_26_6_41/signs.jpg).
6. **Rà kỹ.** Chọn 51 cặp từ các cặp ≥7 điểm khớp, vùng biển có cosine ≥0,90 và các thành viên cùng ba nhóm nghi vấn. Tính lại trên khung đầu với chiều rộng 1.024 px, tránh dải 12% trên và 8% dưới. Đã xem các cặp này cùng bảng 74 vùng, ảnh toàn cảnh và ảnh nguồn ứng viên. Kết luận dựa trên đối chiếu nhiều biển và vật thể lân cận. Ví dụ video 6 và A02445 vẫn có 10 điểm khớp nhưng khác mặt tiền và cụm biển. [detail.csv](detail.csv).
7. **Đối chứng.** Với từng khung đầu, tạo trong RAM một bản lật, giảm sáng, làm mềm, đổi kích thước, nén JPEG và một bản cắt thêm khoảng 11% mỗi cạnh. Kiểm tra 26 cặp cùng nguồn được 126–230 điểm khớp. 13 cặp khác cảnh theo thứ tự vòng có 0–5 điểm. Đây là kiểm tra bước ghép cặp đã biết, chưa đo độ nhạy của toàn quy trình truy hồi hoặc của AI tạo lại cảnh. [controls.csv](controls.csv).

## 4. Cách dùng khi bảo vệ

> Trên sáu video mô phỏng dùng phát triển thuật toán, cấu hình xác minh ROI 2 Hz đạt 40 TP, 0 FP và 3 FN. Kiểm toán phát hiện hai cảnh có nhiều đặc điểm trùng với ảnh huấn luyện và một cảnh có liên hệ với tập test ảnh. Nhóm giữ nguyên kết quả để mô tả quá trình cải tiến và chưa dùng kết quả này để kết luận về khả năng tổng quát hóa.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Cả sáu video đã tham gia phát triển thuật toán. Bảy video khác chỉ dùng hồi quy. Chưa có cơ sở tuyên bố mười cảnh không có liên hệ rõ là độc lập tuyệt đối. Truy hồi gần đúng, cảnh tái tạo mạnh, biển nhỏ, che khuất và thiếu dữ liệu nguồn có thể gây bỏ sót. Với video mới, lưu ảnh đầu vào, mã băm, nhóm nguồn, đối chiếu trước khi sinh video, có cảnh âm khó, khóa cấu hình và nhãn trước khi chấm. Nếu chỉ có mô phỏng, ghi rõ phạm vi mô phỏng. Phép đo Pi 4 trả lời câu hỏi về phần cứng.

## 5. Kiểm chứng lại

Chạy tại thư mục gốc, Python 3.12. Lệnh đầu kiểm tra các bảng, mã băm và tính lại khoảng cách bằng số nguyên Python. Lệnh thứ hai kiểm thêm dữ liệu cục bộ, mô hình và ba ZIP. Cả hai chỉ đọc.

```powershell
python -B docs/reports/muc_26_6_41/verify41.py --distances
python -B docs/reports/muc_26_6_41/verify41.py --local
```

Tái tạo phép đo trên **bản sao** vì các bước sau ghi lại CSV. Dùng NumPy 2.5.3, OpenCV 5.0.0, PyTorch 2.14.0 CPU, torchvision 0.29.0, Pillow và trọng số MobileNetV3 Small có sẵn trong bộ nhớ đệm Torch với SHA-256 047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f. Cần đúng kho ảnh nguồn cục bộ, gồm data/images và các tệp ứng viên từ các thư mục anhchuacat, data, anhtest, anhtest2, một số ảnh Gemini và ChatGPT cùng cấp thư mục dự án. Xem hàm sources trong audit41.py. Nếu kho thay đổi, mã P và thứ tự truy hồi có thể đổi. Các chỉ tiêu số lượng trong verify41.py dành riêng cho lần đo này. Không sao chép phán quyết sang kho mới mà chưa xem lại.

```powershell
$dir = 'docs/reports/muc_26_6_41'
foreach ($step in 'audit41','embed41','match41','stills41','regions41','controls41','inspect41','review41','page41') {
    python -B "$dir/$step.py"
    if ($LASTEXITCODE -ne 0) { throw $step }
}
```

Thư mục artifacts/runs/audit_26_6_41 chứa ảnh đối chiếu, bảng đường dẫn riêng và bộ nhớ đệm, chỉ lưu tại máy. Sau khi đối chiếu thủ công, tùy chọn --build của verify41.py tạo lại hai bảng tổng hợp và SHA256SUMS trên bản sao. Không dùng --build để kiểm chứng bộ bằng chứng gốc.
