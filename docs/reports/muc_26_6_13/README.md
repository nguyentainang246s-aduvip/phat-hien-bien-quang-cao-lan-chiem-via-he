# 26.6.13 — Kiểm toán v13_clean và v14_final

**Giữ v14_final làm bộ dữ liệu chính cho thí nghiệm. Giữ Demo cho trình diễn trên laptop ở thời điểm này.** Bộ dữ liệu mới giảm lặp và giảm liên hệ nguồn giữa các tập. Lượt huấn luyện B_26n chưa vượt được Demo trong phép đo hiện có. Chưa đủ căn cứ để khôi phục hàng loạt ảnh cũ, chia lại dữ liệu hoặc huấn luyện lại cả bốn mô hình.

[Mở 6 cặp ảnh](pairs.html) · [Thống kê](split_stats.csv) · [Cấu hình](training.csv) · [Đánh giá theo nguồn](sensitivity.csv) · [Kiểm tra](verify.py)

## 1. Dữ liệu nào đã được kiểm tra?

[SỐ LIỆU THỰC NGHIỆM: inventory.csv, archives.json, ../kiem_toan_v13_7/manifest.csv] Đọc 5.873 cặp ảnh–nhãn train/valid của ba phiên bản, tính cả các ảnh kế thừa. So sánh 7.148 tệp train/valid của hai đầu mốc với ZIP tương ứng bằng SHA-256, tất cả khớp. ZIP v14_final khớp mã đã đăng ký ở mục 26.3. Ảnh giữ lại của v14_final khớp byte với ảnh cùng tên, cùng tập trong v13_clean. Không chuyển ảnh giữa các tập. Với test, chỉ kiểm tra danh sách tên, thông tin có sẵn trong manifest và mã băm gói. Không giải mã từng ảnh test, đọc nội dung nhãn test hay chạy suy luận test.

[ĐÃ XÁC MINH TRONG CODE: scan.py:46–85,152–212] Cả ba YAML dùng một lớp bien-quang-cao. Kiểm tra đủ cặp JPG/TXT, giải mã ảnh, 5 trường YOLO, lớp 0, tọa độ chuẩn hóa, chiều dương, lặp dòng và vượt biên với dung sai 0,000001. Không phát hiện lỗi định dạng theo các tiêu chí này. Đây là kiểm toán tự động về cấu trúc và phân bố, chưa xác nhận bằng mắt mọi biển có thuộc phạm vi vỉa hè hay không.

## 2. Có phải đã lọc mất một nửa dữ liệu hữu ích?

[SỐ LIỆU THỰC NGHIỆM: split_stats.csv, coverage.csv] Nhóm nguồn là ước lượng từ ảnh và tên tệp. Một nhóm có thể chứa nhiều cảnh. Biển nhỏ có cạnh ngắn dưới 16 px sau khi quy cạnh dài của ảnh về 640 px, giữ tỷ lệ gốc. Các cột 960 dùng phép quy tương tự, trước tăng cường dữ liệu.

| Train | Ảnh | Hộp | Ảnh âm | Ảnh ≥ 2 biển | Hộp nhỏ 640 | Hộp nhỏ 960 | Nhóm nguồn | Nhóm có hộp nhỏ 640 / 960 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v13_clean | 2.140 | 6.655 | 164 | 1.481 | 1.361 | 538 | 655 | 315 / 179 |
| v13_7 | 2.042 | 6.254 | 161 | 1.422 | 1.240 | 436 | 631 | 295 / 155 |
| v14_final | 1.030 | 3.200 | 94 | 733 | 677 | 242 | 572 | 277 / 145 |

| Valid | Ảnh | Hộp | Ảnh âm | Hộp nhỏ 640 | Nhóm nguồn | Ảnh liên quan train cùng phiên bản |
|---|---:|---:|---:|---:|---:|---:|
| v13_clean | 267 | 724 | 17 | 159 | 82 | 83 |
| v13_7 | 257 | 704 | 17 | 151 | 82 | 75 |
| v14_final | 137 | 395 | 9 | 89 | 73 | 0 |

[SỐ LIỆU THỰC NGHIỆM: removed.csv, label_delta.csv] Trong 1.110 ảnh train giảm đi, 98 ảnh đã vắng trước v13_7, 441 bản lặp cùng hướng, 417 bản lật, 149 ảnh có nguồn giao tập, 4 ảnh lẫn biển ở các độ cao và 1 ảnh ghép. Hai loại bản lặp chiếm 77,3% số ảnh giảm. Chỉ có 20 bản dư trùng byte trong train cũ. Bản lặp thị giác có thể khác độ sáng hoặc hướng. Các lý do là quyết định cuối cho từng tệp theo manifest, không phải nguyên nhân độc lập cho mỗi nhóm.

- Số ảnh train giảm 51,9%, số nhóm nguồn ước tính giảm 12,7%. Hộp nhỏ ở 640 giảm 684 nhưng tỷ lệ tăng từ 20,45% lên 21,16%. Số nhóm có hộp nhỏ ở 960 giảm từ 179 xuống 145. Có giảm độ phủ tuyệt đối, chưa chứng minh đã lọc sai.
- Trên đúng 1.030 ảnh giữ lại, nhãn cũ có 3.175 hộp, 666 hộp nhỏ ở 640 và 259 ở 960. Nhãn mới có 3.200, 677 và 242. Tại 640, mất 695 hộp nhỏ cùng ảnh bị loại và tăng ròng 11 do sửa nhãn. Ở 960, riêng thay đổi nhãn làm giảm ròng 17 hộp thuộc nhóm nhỏ. Thay đổi kích thước có thể đẩy hộp qua ngưỡng 16 px.
- Tệp nhãn thay đổi byte trên 133 ảnh train và 38 ảnh valid. Ghép một–một trên cùng ảnh, ưu tiên số cặp IoU ≥ 0,50 rồi tổng IoU. Train có 3.079 cặp gần như giữ nguyên (IoU ≥ 0,999), 38 cặp thay đổi, 58 hộp riêng ở nhãn cũ, 83 hộp riêng ở nhãn mới. Valid lần lượt 349, 14, 14 và 32. Hộp không ghép được có thể do sửa mạnh. Không dùng con số này như số nhãn sai.

## 3. Mô hình cũ có lợi thế do đã gặp cảnh giống valid?

[ĐÃ XÁC MINH TRONG CODE: scan.py:88–140, compare.py:70–85] Kế thừa source_id của v13_7, bổ sung 108 ảnh train/valid cũ bị loại trước đó. Nối nhóm theo SHA-256, quy tắc họ tên tệp từ groups.py và tương quan xám cùng hướng hoặc lật ngang. Sàng ở 48 × 32 với NCC ≥ 0,72 rồi so ở 256 × 160 với NCC ≥ 0,85, gộp bắc cầu. Dùng cột extended_group khi so ba phiên bản vì các ảnh bị loại sớm chưa có source_id. Ngưỡng và tên tệp là quy tắc sàng lọc, không phải định danh địa điểm.

[SỐ LIỆU THỰC NGHIỆM: cross_pairs.csv, links.csv, coverage.csv] Không có ảnh trùng byte giữa train cũ và valid mới. Sáu cặp có NCC từ 0,898518 đến 0,990882 liên quan ba ảnh valid. Ví dụ cặp đầu có cùng bố cục cột biển qua đường, xe đỗ, vỉa hè và cửa hàng. Cả sáu ảnh train trong các cặp này đã được loại. Theo nhóm, 34 ảnh valid trong 20 nhóm ở mục 26.6.11 tăng thành 36 ảnh trong 21 nhóm. Hai ảnh bổ sung thuộc nhóm 2160, cùng tiền tố Gemini_Generated_Image_8e3pdc8e3pdc8e3p. Chỉ một trong hai có cặp trực tiếp ở bảng NCC. Mở [trang ảnh](pairs.html) khi còn thư mục dữ liệu cục bộ.

[SỐ LIỆU THỰC NGHIỆM: coverage.csv, ../kiem_toan_v13_7/manifest.csv] Trong 153 ảnh test v14_final có 55 ảnh thuộc 38 nhóm ước tính liên hệ train cũ qua phần manifest đã biết, 0 trùng byte. Train mới có 0 nhóm giao với test theo cùng phép kiểm. 108 ảnh đã loại sớm không được gán bổ sung vào test. Không tuyên bố test độc lập cho Demo. Đây là cảnh báo về phương pháp đánh giá, chưa có điểm test mới.

## 4. Chấm lại sau khi loại nhóm liên quan

[ĐÃ XÁC MINH TRONG CODE: compare.py:87–164] Dùng dự đoán ONNX lưu ở mục 26.6.11, đối chiếu nhãn valid đang có, ghép một–một theo thứ tự điểm giảm dần, điểm ≥ 0,25 và IoU ≥ 0,50. Lấy mẫu lại 10.000 lần theo nhóm nguồn, giữ cặp kết quả của hai mô hình trên cùng ảnh, seed 42. Tính lại F1 gộp từ số đếm mỗi lần. Khoảng dưới đây là phân vị 2,5%–97,5% của chênh lệch Demo trừ B_26n, theo điểm phần trăm.

[SỐ LIỆU THỰC NGHIỆM: sensitivity.csv, per_image.csv]

| Valid | Cỡ | Demo TP/FP/FN | B_26n TP/FP/FN | F1 Demo | F1 B_26n | Chênh lệch và khoảng 95% |
|---|---:|---|---|---:|---:|---|
| 137 ảnh, 73 nhóm | 640 | 320/41/75 | 310/61/85 | 84,66% | 80,94% | +3,72 [0,66 đến 7,08] |
| 137 ảnh, 73 nhóm | 960 | 339/48/56 | 334/66/61 | 86,70% | 84,02% | +2,68 [−0,26 đến 5,64] |
| 101 ảnh, 52 nhóm | 640 | 222/26/48 | 215/35/55 | 85,71% | 82,69% | +3,02 [−0,34 đến 6,47] |
| 101 ảnh, 52 nhóm | 960 | 232/35/38 | 227/43/43 | 86,41% | 84,07% | +2,33 [−1,13 đến 5,61] |

Trên 74 hộp nhỏ của tập con 101 ảnh, Demo tìm đúng 46 so với 40 ở 640, 62 so với 51 ở 960. Lợi thế quan sát vẫn còn sau lọc. Hai khoảng chênh lệch trên 101 ảnh đều chứa 0, nên chưa kết luận mô hình cũ vượt trội trên các nguồn mới. Tập con này chỉ phục vụ phân tích độ nhạy hậu nghiệm. Valid chính thức vẫn có 137 ảnh. Không dùng F1 ảnh thay cho F1 cảnh báo video.

## 5. Điều gì đã thay đổi ngoài dữ liệu?

[SỐ LIỆU THỰC NGHIỆM: training.csv, archives.json] models/best.pt khớp SHA-256 với yolo26n_960/weights/best.pt. Hồ sơ train_v13_clean khác trong artifacts/evaluation dùng YOLOv8n. Kịch bản colab_train_compare.py chỉ tới v13_clean và tạo data_resolved.yaml. Hồ sơ cũ không có dấu băm ZIP tại thời điểm huấn luyện đủ để chứng minh tuyệt đối từng tệp trên Colab. Với B_26n, run.json có mã ZIP v14_final và trained.json có mã checkpoint khớp. Cả hai lượt dùng YOLO26n, 960, AdamW, batch 8, seed 42, lr0 0,002, patience 25 và tối đa 100 epoch.

| Tham số | Demo | B_26n |
|---|---:|---:|
| nbs | 64 | 8 |
| Số batch tích lũy danh định sau warmup | 8 | 1 |
| mosaic / close_mosaic | 1,0 / 10 | 0,5 / 15 |
| scale / degrees | 0,5 / 0° | 0,3 / 3° |
| hsv_s / warmup_bias_lr | 0,7 / 0,1 | 0,5 / 0 |
| Epoch ghi nhận / đỉnh mAP50–95 trong log riêng | 82 / 57 | 92 / 67 |

[ĐÃ XÁC MINH TRONG CODE: .venv-demo/Lib/site-packages/ultralytics/engine/trainer.py:310–312,503,576] Phiên bản 8.4.152 tính tích lũy danh định bằng max(round(nbs/batch),1), có điều chỉnh khi warmup. Cùng batch vật lý 8 nhưng số mẫu danh định giữa hai lần cập nhật là 64 và 8. Đây là suy ra theo cấu hình, không phải số lần cập nhật đã đo của lượt cũ. Không so trực tiếp mAP trong hai log vì valid và nhãn đã thay đổi.

## 6. Quyết định đề xuất

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Giữ tỷ lệ theo nguồn 1.030/137/153 (78,03% / 10,38% / 11,59%). Không có dữ liệu chứng minh ép 70/20/10 tốt hơn. Dùng v14_final cho bảng so sánh các mô hình cùng giao thức. Trình bày Demo là mô hình kế thừa, kết quả đối chiếu bổ sung trên cùng valid và sáu video mô phỏng. Chưa suy ra hiệu năng Pi 4 hay chất lượng ngoài đường.

Nếu duyệt mục sau và cần thử thêm, ưu tiên một đối chứng YOLO26n trên v14_final, chỉ đổi nbs từ 8 sang 64, giữ nguyên phần còn lại của B_26n. Lưu ngoài nhóm kết quả chính, so trên cùng valid, nhóm biển nhỏ và cảnh báo video. Phép đo này chỉ thử ảnh hưởng của nbs trong cấu hình mới. Muốn tách tác động của lọc dữ liệu cần các lượt cùng cấu hình, cùng tập đánh giá độc lập theo nguồn và nhiều seed. Chưa chạy lượt nào trong mục này.

### Tái lập

Chạy từ gốc dự án trong môi trường có ảnh, ZIP, thư mục kết quả Colab và dấu vết 26.6.11. Lệnh cuối kiểm tra gói hiện tại. Ba lệnh trước tái tạo các bảng trong thư mục này. Không cần mạng hoặc GPU.

```powershell
$py = '.venv-demo/Scripts/python.exe'
$d = 'docs/reports/muc_26_6_13'
& $py -B -X utf8 "$d/scan.py"
& $py -B -X utf8 "$d/compare.py"
& $py -B -X utf8 "$d/evidence.py"
& $py -B -X utf8 "$d/verify.py"
```
