# 26.6.21 · Thiết kế đối chứng tăng cường dữ liệu E_26n

**Đề xuất chạy một lượt E_26n.** Dùng lại 749 biến thể JPEG có ảnh đại diện còn trong v14_final. Luân phiên hai phiên bản của mỗi ảnh theo epoch, giữ 1.030 mẫu chính mỗi epoch. Giữ nguyên tăng cường trực tuyến của YOLO. Không tạo thêm ảnh mờ hoặc điều chỉnh độ sáng nhân tạo trong lượt này.

[Giao thức E](protocol_E.yaml) · [Tổng hợp kiểm toán](audit.json) · [Danh sách vị trí train](slots.csv) · [109 cặp loại](excluded.csv) · [Lịch và ngân sách](budget.csv) · [Hai hộp sát ngưỡng](boundary.csv)

**Trạng thái**. Hoàn thành thiết kế, kiểm toán nguồn và thử lịch bằng chỉ số. Chưa tạo bộ dữ liệu huấn luyện mới, chưa chạy Colab hay huấn luyện E. Không thay đổi D, bản Demo, cấu hình chạy, giao thức 26.3, nhãn valid hoặc test. Không mở ảnh hay nhãn test. Thông tin nguồn của test dùng manifest đã có.

## 1. Câu hỏi nghiên cứu

Với cùng nhãn v14_final, cùng số mẫu chính và cùng cấu hình YOLO26n, luân phiên các biến thể JPEG đã loại có làm tăng recall biển nhỏ trên valid khi đo ONNX 960 so với D_26n hay không?

D là đối chứng trực tiếp. Demo v13_clean chỉ làm mốc tham khảo vì tập train, valid và tiêu chí chọn mẫu khác. Cả D và E đã có fliplr 0,5, hsv_v 0,4, mosaic 1,0 và cùng những phép biến đổi còn lại. Thí nghiệm đo tác động tổng hợp của việc tiếp cận các biến thể lưu sẵn trên nền cấu hình này. Không tách riêng tác động lật, độ sáng, nén hoặc blur. Cấu hình Roboflow cũ không cung cấp lịch sử tham số từng ảnh. Không thể xác định chắc chắn bên A hoặc B là ảnh gốc.

## 2. Kết quả kiểm toán train

[SỐ LIỆU THỰC NGHIỆM: [audit.json](audit.json), [slots.csv](slots.csv), [excluded.csv](excluded.csv)] Đối chiếu manifest 26.3, kiểm kê 26.6.13 và cặp 26.6.16. Đã băm lại toàn bộ 1.030 JPEG và nhãn train v14_final, 749 JPEG B của v13_7 và nhãn cũ hai bên dùng kiểm tra hình học. Đã giải mã hai ảnh trong từng cặp. Mã băm B khớp kiểm kê v13_clean. Tương quan ảnh xám sau căn hướng thấp nhất 0,96502. Không thấy trùng byte với các mẫu giữ lại hoặc giao source_id đã biết với valid/test. Nhóm nguồn là ước lượng, chưa bảo đảm độc lập tuyệt đối.

| Phạm vi | Ảnh đại diện | Nhóm nguồn | Hộp | Ảnh âm | Hộp nhỏ tại 640 / 960 |
|---|---:|---:|---:|---:|---:|
| Train D và E | 1.030 | 572 | 3.200 | 94 | 677 / 242 |
| Có B đủ điều kiện | 749 | 458 | 2.325 | 61 | 481 / 167 |
| Chỉ giữ A | 281 | 230 | 875 | 33 | 196 / 75 |

Nhóm nguồn giữa hai hàng cuối có thể trùng. Cột hộp nhỏ mô tả lần lượt hai phép quy cỡ độc lập. Khi chấm E, cố định nhóm nhỏ theo 640 cho cả hai cỡ.

- Trong 858 cặp cũ, loại toàn bộ 109 cặp thiếu A. Gồm 105 liên hệ nguồn với tập đánh giá, 3 ảnh lẫn biển ở nhiều độ cao và 1 ảnh ghép. Không đưa bất kỳ ảnh nào từ valid hoặc test vào train.
- Trong 749 cặp có 392 B cùng hướng và 357 B lật ngang. Giữ cả 28 cặp biến đổi yếu theo quy tắc đã có để tránh chọn mẫu theo độ khác biệt sau khi xem kết quả. Không có cặp trùng byte hoặc trùng hoàn toàn pixel sau căn hướng theo 26.6.16.
- Có 33 tệp nhãn của A thay đổi so với v13_7. A luôn dùng nhãn v14_final. B cùng hướng dùng cùng nội dung. B lật ngang áp dụng x mới = 1 − x cũ cho tâm hộp YOLO, giữ lớp, y, chiều rộng và chiều cao. Không lật lại JPEG B. Ảnh âm vẫn để nhãn rỗng. Đã thử phép chuyển tọa độ trong bộ nhớ. Kiểm tra này chưa thay thế kiểm tra ảnh có phủ hộp ở mục sau.
- [Đối chiếu biên](boundary.csv) xác nhận hai hộp ở ID 1269 và 1756 rộng chính xác 16 px. Trừ hai tọa độ góc bằng số thực cho 15,999999999999943. Theo cách tính trực tiếp từ chiều rộng và chiều cao bằng số thập phân, cả hai nằm ngoài nhóm dưới 16 px. Dùng 481 thay cho 483 của báo cáo lịch sử. Đã kiểm lại 3.200 hộp ở hai cỡ. Không sửa nhãn hay kết quả đo mô hình.

## 3. Thiết kế thay đổi duy nhất

[Giao thức D](../muc_26_6_15/protocol_D.yaml) được kế thừa bằng SHA-256. Đã kiểm tra các giá trị hiệu lực trong ZIP D. Giữ 111 trường cấu hình, thay bốn định danh và đường dẫn data, project, name, save_dir theo ngữ cảnh chạy. Dùng đúng yolo26n.pt COCO cùng mã băm với D. Huấn luyện E từ khởi tạo này, không fine-tune best.pt của D.

| Tham số | D và E |
|---|---|
| GPU và thư viện dự kiến | T4, Ultralytics 8.4.152, PyTorch 2.14.0, torchvision 0.29.0 |
| Cỡ, batch, nbs | 960, 8, 64 |
| Huấn luyện | AdamW, seed 42, deterministic, AMP, 2 workers, cache tắt |
| Dừng và checkpoint | Tối đa 100 epoch, patience 25, best theo AP50–95 nội bộ trên valid |
| Lịch | Warmup 3 epoch, tắt Mosaic từ epoch 91 nếu chạy đến đó |
| Dữ liệu | 1.030 mẫu chính, valid 137 ảnh với 395 hộp, test giữ kín |

**Phân phối ảnh chính.** Mỗi mẫu giữ một vị trí định danh bằng ID A. Sắp xếp 749 ID có B theo SHA-256 của chuỗi E_26n|42|block|a_id. Block tính từ 0, mỗi block gồm hai epoch liên tiếp. Ở epoch lẻ dùng B cho 374 vị trí đầu, epoch chẵn dùng B cho 375 vị trí còn lại. Lấy A ở mọi vị trí khác. Đổi thứ tự sau mỗi block. Dùng ID dạng chuỗi số trong slots.csv, không dùng chỉ số do trình đọc tệp tự gán. Bộ chọn này không tiêu thụ số ngẫu nhiên của YOLO.

Nếu đủ 100 epoch, mỗi cặp đóng góp 50 A và 50 B, mỗi mẫu đơn đóng góp 100 A. Tổng 103.000 lượt lấy mẫu chính gồm 65.550 A và 37.450 B. Nếu dừng sớm sau epoch lẻ, số lần A và B của mỗi cặp lệch tối đa một. Các ảnh phụ Mosaic lấy từ bộ đệm, không tính chúng vào cam kết 50/50.

**Điều kiện triển khai tiếp theo.** Ở mục 26.6.22 chỉ đóng gói phần bổ sung train ngoài thư mục ảnh được YOLO quét mặc định, không sửa v14_final. Phải đối chiếu lại mã băm, số hộp, hướng lật, 61 ảnh âm và 33 nhãn đã sửa. Dừng khi có mẫu sai thay vì tự bỏ mẫu. Mục 26.6.23 phải truyền epoch cùng chỉ số chính trước khi worker đọc trước dữ liệu. Tách khóa bộ đệm theo phiên bản ảnh thật để tránh lấy pixel A với nhãn B. Giữ nguyên cách trộn mẫu của D và kiểm tra đối chứng khi tắt chọn B. Kiểm tra lệnh reset lúc tắt Mosaic, phục hồi từ epoch hoàn tất gần nhất, ghi ID thực sự được đưa vào batch và so mã băm tập B từng epoch theo budget.csv. Ghi riêng phần phụ Mosaic.

## 4. Ngân sách cập nhật

[SỐ LIỆU THỰC NGHIỆM: [budget.csv](budget.csv), [training.json D](../muc_26_6_17_D/training.json)] Đã đối chiếu lịch dự kiến với bộ đếm EMA trong cả 100 epoch của D. Có 129 batch mỗi epoch, batch cuối 6 ảnh, 387 vòng warmup. Sau warmup tích lũy 8 batch cho một lần đến bước tối ưu.

| Cách bố trí | Mẫu chính mỗi epoch | Batch mỗi epoch | Lượt đến bước tối ưu nếu chạy liên tục 100 epoch |
|---|---:|---:|---:|
| D và lịch E đề xuất | 1.030 | 129 | 1.683 |
| Nối toàn bộ B vào train | 1.779 | 223 | 2.909 |

[ĐÃ XÁC MINH TRONG CODE: Ultralytics 8.4.152, engine/trainer.py:456–458,500–503,576–578,874–885 và resume26.py:146–151 trong ZIP D] Bộ đếm EMA và hook sau optimizer.step đo hai việc khác nhau. D ghi 1.683 lượt EMA và 1.677 cập nhật optimizer. Khoảng lệch 6 phù hợp với việc AMP có thể bỏ qua bước. Nhật ký hiện có không xác nhận nguyên nhân từng lần. Không ép E chạy thêm hoặc chỉnh batch nhằm đạt 1.677.

Nếu dừng sớm hoặc resume, đối chiếu ở cùng epoch đã hoàn tất với lịch D, công bố số cập nhật, EMA và điểm dừng từng bên. Chỉ gọi ngân sách bằng nhau nếu cùng epoch và số bước tương ứng thực sự khớp. Dùng best cho so sánh chính theo quy tắc giống nhau. D best ở epoch 86 với 1.452 cập nhật. Không gọi hai best là cùng số bước nếu số thực tế khác. Nếu cả hai đạt epoch 100 và còn đủ trọng số, chấm bổ sung hai last tại cùng mốc. Không tự đổi quy tắc chọn checkpoint.

## 5. Tiêu chí chốt trước khi có kết quả E

**Chỉ số chính** là recall biển nhỏ ONNX 960 trên 137 ảnh valid, cùng 89 hộp có cạnh ngắn dưới 16 px khi quy cạnh dài về 640. Ngưỡng điểm 0,25 và IoU ghép 0,50. D đạt 59/89, tương đương 66,29%, với 40 FP toàn bộ kích cỡ. Mốc tham khảo Demo là 76/89. Không dùng tập test để chọn phép biến đổi.

- Báo cáo chênh E trừ D theo điểm phần trăm, các hộp mỗi bên tìm riêng và khoảng phân vị 95% qua 10.000 lần lấy mẫu ghép cặp theo nhóm nguồn mở rộng, seed 42 theo mục 26.6.20. Phép bổ sung này tách khỏi 2.000 lượt trong giao thức gốc. Nếu khoảng cắt 0, ghi nhận chưa phân biệt rõ hai mô hình. Nếu toàn khoảng dương hoặc âm, nêu chiều thay đổi có điều kiện trên mẫu này.
- Kiểm tra mAP50–95, F1, TP/FP/FN ở 640 và 960, chênh PT/ONNX theo giới hạn D, độ trễ CPU, 101 ảnh lọc nguồn và 19 ảnh valid có độ sáng trung bình dưới 65 theo mục 26.6.18. Nhóm thiếu sáng chỉ có 8 hộp nhỏ. Ghi rõ khi tăng recall kèm tăng FP.
- Chấm riêng sáu video GT v1.1 ở 8 Hz và 2 Hz, theo dõi F1, báo ngoài nhãn, độ trễ xác nhận và trường hợp ID bị ngắt. Bảy cảnh mô phỏng giữ bảng riêng, phân biệt hộp xe, ID xe và cảnh báo mới ở S03. Không quy đổi nhịp lấy mẫu laptop thành FPS Pi 4.
- Một lượt E với một seed chỉ đánh giá phương án luân phiên đã nêu. Không đủ kết luận nguyên nhân duy nhất của chênh lệch v13_clean và v14_final, không chọn lại checkpoint theo từng chỉ số và không tự thay mô hình triển khai.

## 6. Kiểm tra và tái lập

Chạy từ gốc dự án. [Bộ kiểm tra](verify21.py) dựng lại lịch bằng phân số và kiểm tra tập B từng epoch. [Thử bộ đọc](probe_loader.py) dùng InfiniteDataLoader thật với chỉ số giả lập, 2 workers, prefetch 4. Đã thử các epoch 89–92, reset tại 91 và khởi động lại từ 91. Đây là kiểm tra lịch chỉ số. Chưa chạy ảnh qua Mosaic, GPU, resume checkpoint hoặc notebook E.

```powershell
$py = ".venv-demo/Scripts/python.exe"
$dir = "docs/reports/muc_26_6_21"
& $py -B -X utf8 "$dir/verify21.py"
& $py -B -X utf8 "$dir/probe_loader.py"
```

Hai lệnh dưới tái tạo bảng kiểm toán trong thư mục này từ nguồn cục bộ. Chỉ đọc JSON từ ZIP D đã xác minh. Chạy verify21.py sau khi tái tạo để phát hiện sai khác so với danh mục băm đã lưu.

```powershell
& $py -B -X utf8 "$dir/audit21.py" "$HOME/Downloads/D_26n-20261223T170149Z-1-001.zip"
& $py -B -X utf8 "$dir/boundary21.py"
```
