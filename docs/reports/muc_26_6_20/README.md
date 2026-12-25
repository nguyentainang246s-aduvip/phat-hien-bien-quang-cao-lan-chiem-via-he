# 26.6.20 · Chốt mô hình cho bản trình diễn laptop

**Giữ YOLO26n Demo huấn luyện trên v13_clean, dùng models/best.onnx, toàn khung có ROI, 640/960 thích ứng và frame_skip 2.** Giữ v14_final làm bộ dữ liệu chính của thí nghiệm mới và D_26n làm đối chứng. Không đổi trọng số, ngưỡng, ROI, GT, bộ chia hay giao thức 26.3. Không cần huấn luyện thêm để ra quyết định cho bản này.

[So sánh theo nhóm ảnh](image_groups.csv) · [74 biển nhỏ](small_boxes.csv) · [Video GT](video.csv) · [Từng biển GT](paired_video.csv) · [Kiểm tra theo cảnh](video_groups.csv) · [Nguồn và mã băm](sources.json)

## 1. Căn cứ quyết định

**Tiêu chí dùng cho lần rà soát bổ sung này** là giữ bản đang chạy nếu ứng viên chưa thể hiện lợi thế cảnh báo ổn định giữa các cảnh và có dấu hiệu mất khả năng tìm biển nhỏ. Đây là lựa chọn kỹ thuật sau khi đã xem kết quả, không phải tiêu chí đăng ký trước. Không gộp các chỉ số thành điểm tổng hợp hoặc chọn mô hình bằng cách đếm số cột thắng.

| Vấn đề | Bằng chứng | Ý nghĩa |
|---|---|---|
| Biển nhỏ khuất xa | Trên 101 ảnh đã lọc nguồn, Demo tìm 62/74, D tìm 50/74 ở 960. Chênh lệch thu hẹp ở 640. | Giữ khả năng tìm biển nhỏ khi dùng lượt quét 960. |
| Cảnh báo theo biển | Mỗi bên bắt đúng 40/43 trên sáu clip. D có ít hơn một FP và thêm một biển nhỏ. Thứ hạng F1 đảo khi bỏ clip 3. | Chưa có lợi thế ổn định giữa các cảnh để thay mặc định. |
| Nhận nhầm xe | Trên S03 ở 8 Hz, Demo có 6 hộp trên xe, D có 0. Cả hai không báo xe. | D có ưu thế rõ ở chính tình huống này. Một cảnh chưa đủ để khái quát. |
| Lấy mẫu thưa | Ở 2 Hz D báo đủ 16/16 mốc hồi quy nhưng biển Sửa xe tới 8,5 giây mới báo. Demo báo 15/16. | Cần cân nhắc cả bỏ sót lẫn độ trễ. 2 Hz chỉ mô phỏng lịch lấy mẫu. |

[ĐÃ XÁC MINH TRONG CODE: ../muc_26_3/protocol.yaml:15,150–152] Danh sách triển khai đã đăng ký gồm A_ssdlite, B_v8n, B_11n, B_12n và B_26n. Demo và D đều nằm ngoài danh sách này. Dẫn đầu F1 video trong cặp đối chứng là D. Không gọi Demo là mô hình thắng theo xếp hạng 26.3. Chưa có kết quả thiết bị thật để chọn mô hình triển khai Pi 4. Giữ nguyên tập test cho quy trình đã đăng ký.

## 2. Độ công bằng của dữ liệu

[SỐ LIỆU THỰC NGHIỆM: [kiểm toán nguồn](../muc_26_6_13/README.md), [tham số](../muc_26_6_15/parameters.csv), [lượt D](../muc_26_6_17_D/training.json), [lượt Demo](../muc_26_6_13/training.csv)]

- Đã kiểm tra lại 137 ảnh valid của v14_final với mã băm ảnh valid cũ, nhãn của hai phiên bản và 395 hộp chuẩn. Cả 137 ảnh đều thuộc valid cũ. Hai mô hình đều có thể chịu ảnh hưởng từ bước chọn checkpoint. Đây là tập phát triển.
- Không trùng byte với train cũ theo bảng nguồn. Có 36 ảnh thuộc 21 nhóm liên hệ train v13_clean. Loại các nhóm này còn 101 ảnh, 52 nhóm, 270 hộp. Theo cùng bảng, không có nhóm giao với train v14_final. Nhóm nguồn chỉ là ước lượng. Không gọi 101 ảnh là test độc lập.
- Số ảnh train là 2.140 và 1.030. D kế thừa 111/115 trường cấu hình. Cả hai dùng YOLO26n, AdamW, imgsz 960, batch 8, nbs 64. Demo có 82 epoch ghi nhận, tốt nhất ở epoch 57, D có 100 epoch, tốt nhất ở epoch 86. Dữ liệu huấn luyện, nhãn và tập chọn checkpoint khác nhau. Chưa xác nhận cùng mã băm trọng số khởi tạo cũ hoặc tái lập mọi thư viện. Không quy chênh lệch riêng cho lọc ảnh, augmentation hoặc nbs.
- Theo kiểm toán manifest 26.6.13, 55/153 ảnh test mới có dấu hiệu liên hệ nguồn với train cũ. Đây là thông tin lưu trước đó. Không đọc ảnh, nhãn hoặc suy luận test trong mục 26.6.20. Không dùng điểm test mới để so hai bản này mà bỏ qua quan hệ nguồn.

## 3. So sánh ảnh ghép cặp

[SỐ LIỆU THỰC NGHIỆM: [từng ảnh](paired_images.csv), [nhóm nguồn](image_groups.csv), [chi tiết hộp](small_boxes.csv)] Dùng dự đoán ONNX của 26.6.17, ghép một–một theo điểm giảm dần, điểm ≥ 0,25 và IoU ≥ 0,50. Biển nhỏ có cạnh ngắn dưới 16 px khi quy cạnh dài ảnh về 640, giữ nguyên đối tượng khi đo 960. F1 ảnh là chỉ số tại một ngưỡng. Không đồng nhất với mAP hoặc F1 cảnh báo.

| Mẫu | Cỡ | F1 Demo / D | Hiệu F1 [khoảng 95%] | Biển nhỏ Demo / D | Hiệu recall nhỏ [khoảng 95%] |
|---|---:|---:|---:|---:|---:|
| 137 | 640 | 84,66 / 81,81% | +2,85 [−0,66 đến 6,63] | 56 / 51 trên 89 | +5,62 [−5,43 đến 16,46] |
| 101 | 640 | 85,71 / 81,08% | +4,63 [0,88 đến 8,57] | 46 / 41 trên 74 | +6,76 [−4,17 đến 18,06] |
| 137 | 960 | 86,70 / 84,77% | +1,93 [−1,95 đến 5,80] | 76 / 59 trên 89 | +19,10 [9,91 đến 29,23] |
| 101 | 960 | 86,41 / 84,41% | +2,00 [−2,01 đến 5,63] | 62 / 50 trên 74 | +16,22 [7,14 đến 26,42] |

Mọi hiệu trong báo cáo lấy **Demo trừ D**, đơn vị điểm phần trăm. Lấy mẫu lại 10.000 lần theo nhóm nguồn có hoàn lại, cùng nhóm cho hai mô hình, seed 42 theo phương pháp bổ sung ở 26.6.13. Tính chỉ số từ tổng số đếm của từng mẫu, lấy phân vị 2,5 và 97,5%. Đây là khoảng mô tả độ nhạy của hai checkpoint đã chọn. Không bao gồm biến thiên giữa các lần huấn luyện. Nhiều phép so sánh có liên quan nhau, không dùng để tuyên bố thắng toàn diện.

**Kiểm tra tác động của nhãn và nhóm nguồn ở 960**

- Trong 74 biển nhỏ, cả hai cùng bắt 49, chỉ Demo bắt 13, chỉ D bắt 1, cùng bỏ 11. Lần lượt bỏ từng nhóm nguồn, chênh lệch recall nhỏ còn từ +14,08 đến +18,31 điểm.
- 76 ảnh có tệp nhãn giữ nguyên cho kết quả 28/37 và 25/37. Trên 25 ảnh thay đổi tệp nhãn, kết quả là 34/37 và 25/37. Chín trong 12 biển chênh ròng thuộc nhóm ảnh từng sửa nhãn. Tệp thay đổi có thể do một biển khác trong ảnh.
- Kiểm tra đến từng hộp trên 101 ảnh. Với 58 hộp có IoU lớn nhất ≥ 0,999 so với một hộp cũ, hai mô hình đạt 46/58 và 40/58. Với 16 hộp còn lại, kết quả là 16/16 và 10/16. Đây là kiểm tra tương đồng vị trí, chưa chứng minh tác dụng của việc sửa nhãn.
- Trong 28 biển nhỏ ở ảnh có tiền tố Gemini_Generated_Image_, kết quả là 24 và 15. Với 46 biển còn lại là 38 và 35. Ở 640, riêng 46 biển này cho 26 và 29. Tên tệp chỉ là dấu hiệu phân nhóm, không xác thực nguồn ảnh. Lợi thế của Demo thay đổi theo mẫu và cỡ. Không suy rộng sang CCTV thực.

[ĐÃ XÁC MINH TRONG CODE: src/tracking/tracker.py:210–222] Hệ thống quét 960 theo điều kiện hoặc chu kỳ. [SỐ LIỆU THỰC NGHIỆM: video.csv] Ở 8 Hz mỗi mô hình dùng 458 lượt 640 và 22 lượt 960. Ở 2 Hz là 116 và 4 lượt. Do đó kết quả ảnh 960 chỉ phản ánh một phần của pipeline.

## 4. Cảnh báo và độ ổn định

[SỐ LIỆU THỰC NGHIỆM: [video.csv](video.csv), [clips.csv](clips.csv), [objects.csv](objects.csv), [video_groups.csv](video_groups.csv)] Chấm lại 12 lượt 8 Hz từ vết đã băm của 26.6.17, chạy mới 12 lượt 2 Hz trên laptop bằng cùng bộ xử lý. Giữ GT v1.1 gồm 43 dương, 2 âm và quy ước phạt cảnh báo ngoài nhãn. Cả hai nhịp có cùng số đếm và cùng các biển bỏ sót.

| Mô hình | TP / FP / FN | F1 | Biển nhỏ | Xác nhận muộn nhất 8 Hz / 2 Hz |
|---|---:|---:|---:|---:|
| Demo | 40 / 1 / 3 | 95,24% | 8/9 | 3,5 / 4 s |
| D | 40 / 0 / 3 | 96,39% | 9/9 | 7,125 / 8,5 s |

Cùng bắt 38 biển, cùng bỏ V1_OBJ_6. Demo tìm riêng V2_OBJ_9 và V6_OBJ_11, D tìm riêng V3_OBJ_16 và V3_OBJ_17. Track 11 video 6 của Demo tính FP theo nhãn khóa. Chênh lệch số TP bằng 0. Chênh F1 do một FP. V6_OBJ_4 là biển vàng cạnh cột mà D xác nhận muộn nhất.

- Liệt kê đủ 46.656 cách lấy 6 clip có hoàn lại theo thứ tự, luôn lấy cùng clip cho hai mô hình. Hiệu F1 là −1,15 điểm, khoảng phân vị 95% từ −7,11 đến +4,11 điểm. Đây vẫn chỉ là sáu clip gốc. Không tính hai nhịp là 12 clip độc lập.
- Bỏ riêng video 3, F1 Demo 97,14%, D 95,52%. Tạm bỏ cả video 2 và 3 theo nghi vấn nguồn ở [26.6.18](../muc_26_6_18/README.md), Demo 96,67%, D 96,55%. Kết luận nhạy với cảnh, đặc biệt vì cả hai biển D tìm riêng đều thuộc video 3.
- [Bảy cảnh hồi quy](../muc_26_6_19/README.md) được giữ riêng. 8 Hz cùng báo 16/16, D báo cả 16 ở giây 3. Ở 2 Hz D tìm thêm biển đỏ xa, nhưng cảnh S03 phải xác nhận lại từ đầu sau che khuất. Mốc 8,5 giây của S03 và của V6_OBJ_4 là hai tình huống độc lập trên hai bộ khác nhau.

## 5. Cách trình bày trước Hội đồng

> Em giữ bản v13_clean để trình diễn trên laptop. Sau khi loại các nhóm ảnh có liên hệ với train cũ, mô hình này tìm được 62 trong 74 biển nhỏ ở 960 px, còn bản D tìm được 50. Trên sáu video mô phỏng, bản D có ít hơn một cảnh báo ngoài nhãn và cùng phát hiện đúng 40 biển. Khi bỏ video 3, thứ hạng F1 đảo chiều. Vì vậy em giữ bản đang chạy và báo cáo cả ưu điểm của D. Em chưa có kết quả trên Pi 4 hoặc CCTV thực địa.

## 6. Tái kiểm tra

Dùng PowerShell từ thư mục gốc. Bản kiểm tra CSV cần NumPy. Chế độ --local kiểm thêm tệp nguồn, mô hình đang dùng và 24 vết video trong gt_traces.zip cục bộ. Thư mục có [danh mục băm](SHA256SUMS), mã băm ZIP nằm trong sources.json. ZIP thuộc quy tắc bỏ qua của Git. Các tệp nặng từ các mục trước cần giữ trên máy để tái lập đầy đủ.

```powershell
$py = ".venv-demo/Scripts/python.exe"
$dir = "docs/reports/muc_26_6_20"
& $py -B -X utf8 "$dir/verify20.py"
& $py -B -X utf8 "$dir/verify20.py" --local
```

Nếu cần đo lại, dùng bản sao workspace đã có đầu vào 26.6.17 và 26.6.19. Hai lệnh sau ghi lại dữ liệu phân tích. Thời gian chạy và mã băm ZIP mới có thể thay đổi, nên giữ riêng bản đã kiểm chứng. Đối chiếu CSV trước khi cập nhật danh mục băm.

```powershell
$env:PYTHONPATH = (Resolve-Path "artifacts/runs/verify_26_4_local").Path
& $py -B -X utf8 "$dir/video20.py" --capture
& $py -B -X utf8 "$dir/audit20.py"
```
