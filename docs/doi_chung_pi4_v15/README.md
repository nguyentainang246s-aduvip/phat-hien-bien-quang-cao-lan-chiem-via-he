# Đo cuối YOLO11n v15 trên Raspberry Pi 4 Model B

**Dùng `PI4_DOI_CHUNG_FINAL.zip` và [prompt cho AI của Tuấn](PROMPT_AI_TUAN.txt).** Có thể gửi kèm [tin nhắn ngắn](GUI_BAN_CUNG_NHOM.txt). Tệp [BAT_DAU.txt](BAT_DAU.txt) cũng nằm trong ZIP. Các tệp Word, PDF và mã băm của `PI4_DOI_CHUNG.zip` trong thư mục này thuộc lần đo trước.

Bản `pi4_scales_v2` đo cùng chuỗi xác minh, lọc hộp khi che khuất, chọn ảnh tham chiếu và ghi bằng chứng với Monitor. Gói dùng mã bám vết và điều kiện tin cậy trung bình từ 0,40 của bản v15 hiện tại. Các kết quả `pi4_scales_v1` được giữ riêng. Không gộp hai lần đo vào cùng bảng tổng hợp.

## Lấy gói

Nếu đã nhận ZIP chuẩn từ nhóm, đối chiếu [SHA-256 của tệp](PI4_DOI_CHUNG_FINAL.zip.sha256) rồi chép nguyên tệp vào Home trên Pi. Phép đo ngày 29/12/2026 dùng bản `7be2731`. Khi cần tái tạo đúng gói đo từ Git, dùng thư mục riêng theo các lệnh dưới đây. Nhánh hiện tại đã sửa giao diện, lưu ảnh và trình chạy Pi, do đó không thay khóa cũ bằng mã băm từ nhánh hiện tại. Trình đóng gói chỉ cần thư viện chuẩn của Python 3.11+.

```bash
git worktree add --detach ../DATN_PI4_7be2731 7be2731
cd ../DATN_PI4_7be2731
python3 -B docs/doi_chung_pi4_v15/dong_goi.py
```

Trên Windows có thể dùng `python`. ZIP được tạo tại `docs/doi_chung_pi4_v15/PI4_DOI_CHUNG_FINAL.zip`. Nếu tự tạo bằng thư viện nén khác, mã ZIP có thể khác. Luôn kiểm tra mã ZIP trước và sau khi truyền. Mã của `SHA256SUMS` và toàn bộ **63 tệp** bên trong phải khớp chính xác.

## Chạy trên Pi

Tại Home trên Pi, sau khi đối chiếu ZIP, tạo thư mục riêng rồi chạy từng khối. Dừng nếu có lỗi. Chỉ chạy từ thư mục đã giải nén, giữ nguyên các thư mục của đợt trước.

```bash
RUN_DIR="$(mktemp -d "$HOME/datn-pi4-final.XXXXXXXX")" &&
python3 -m zipfile -e "$HOME/PI4_DOI_CHUNG_FINAL.zip" "$RUN_DIR" &&
cd "$RUN_DIR/PI4_DOI_CHUNG_FINAL" &&
echo '448ba97f26e2ebf628611ceb1c65dbac9b96bbadb8ebfefad026eec67c9adccf  SHA256SUMS' | sha256sum -c - &&
sha256sum --check --quiet SHA256SUMS && pwd && echo OK
```

1. Đọc [hướng dẫn](BAT_DAU.txt) từ bước 2. Dùng lại môi trường của Pi, giữ cùng nguồn và quạt. Kiểm tra bo, nhiệt độ và `throttled=0x0` trước khi chạy.
2. Chạy `bash CHAY.sh thu` và kiểm tra `THU 2/2`. Đợi bo nguội, kiểm tra lại cờ nguồn. ZIP thử không dùng để báo cáo hiệu năng.
3. Chạy `bash CHAY.sh do` **một lần**. Nếu dùng SSH, có thể thay bằng lệnh `nohup` trong hướng dẫn. Ghi lại thư mục và tên log. Dự trù 40 phút đo cộng thời gian khởi động và chờ nguội.
4. Khi có `DA_DO_XONG 8/8`, xác minh ZIP theo mục bên dưới rồi trả `ket_qua/KQ_PI4_AB_FINAL_*.zip`, SHA-256, thông tin bo, RAM, nguồn và quạt. Nếu có lỗi, giữ `DO_DANG_FINAL_*.zip` cùng thư mục phiên để chẩn đoán.

## Hai cấu hình

| Điều kiện | A | B |
|---|---|---|
| Cỡ đầu vào chính | 640 cố định | 640, tự chuyển lên 960 theo tracker |
| Xác minh bổ sung trên ROI | Bật, 640 | Bật, 640 |
| Cắt ROI cho lượt chính | Tắt | Tắt |
| Mô hình, video, vùng | YOLO11n v15, video test.mp4, ROI phiên B | Giống A |
| Nhịp | 24 khung/s, bỏ 11 khung, 2 Hz | Giống A |
| Thời lượng | 4 × 300 giây | 4 × 300 giây |

Bốn cặp AB, BA, AB, BA cân bằng vị trí chạy trước và chạy sau. Mỗi lượt là một tiến trình độc lập, đặt lại bám vết và SQLite khi sang lượt khác. Trong mỗi lượt, video mô phỏng 10 giây lặp liên tục. Chỉ đổi `enable_multiscale_confirm` trong RAM. Nhánh xác minh ROI khác với cơ chế tự tăng cỡ. Số lần gọi nhánh này có thể thay đổi do kết quả nhận diện.

## Đọc kết quả

- `KET_QUA.txt` ghi trung vị của bốn P95 từng chế độ, số lượt đạt nhịp, chênh lệch từng cặp và trung vị chênh lệch B trừ A. Giá trị dương nghĩa là P95 cao hơn khi bật tự tăng cỡ. Xem thêm biến động giữa các cặp, nhiệt độ ban đầu và số lần ghi hồ sơ.
- `tong_hop.csv` có 8 dòng. Các cột n, n_640, n_960, P95 và số lượt vượt 500 ms bỏ lượt khởi động đầu tiên của mỗi tiến trình. Các cột Hz, FPS, số hồ sơ và tổng số lần gọi ROI tính cả lượt đầu. `saved` đếm hồ sơ đã kiểm tra. `reference_images` đếm ảnh chú giải cao hơn ảnh gốc do có thêm dải tham chiếu. Không phải hồ sơ nào cũng cần dải này.
- `luot_ai.csv` giữ cả lượt đầu, đánh dấu warmup=1. Nhãn px là cỡ đầu vào do tracker sử dụng, không phải độ phân giải video gốc. Khi phân tích độ trễ, lọc warmup=0. Ba khoảng tracking_ms, overlay_verify_ms và record_stage_ms cộng lại thành latency_ms. Khoảng cuối gồm cập nhật ảnh tham chiếu và xử lý hồ sơ. `visible_count` đếm hộp quan sát thật sau lọc, `coasted_count` đếm hộp dự đoán đã loại. Đối chiếu thêm saved, alerts và roi_calls. Các lượt 960, xác minh và ghi hồ sơ có thể chồng lên nhau. Không cộng các nhóm này như các tập rời nhau.
- `start_lag_ms` đo mức trễ lúc bắt đầu AI so với lịch phát tệp, không phải trễ mạng. Số lượt AI vượt 500 ms không phải số khung RTSP bị rơi.
- `01_A.json` đến `08_A.json` lưu cấu hình, mẫu cảm biến, dấu vết từng lượt và sự kiện. `hashes.json` kiểm tra nội dung khi nhận lại tệp. Không kèm video, trọng số hay ảnh hồ sơ trong ZIP kết quả.

Điều kiện đạt nhịp **cho từng lần chạy** theo [benchmark](../../deploy/pi4/benchmark_pi4.py) gồm tốc độ đọc ≥ 23,76 khung/s, tần suất AI ≥ 1,98 Hz (dung sai 1%) và P95 ≤ 500 ms. Không loại bỏ lần chạy chậm khỏi so sánh. Nếu B không kích hoạt 960, có lỗi lưu, không có hồ sơ trên clip chuẩn, cấu hình khác, thiếu mẫu cảm biến hoặc cờ `get_throttled` khác 0 thì kiểm tra gói lỗi. Mã đo chờ tối đa 180 giây giữa lượt để nhiệt độ ban đầu về trong mức 3 °C cao hơn lần đầu. Xem nhiệt độ thực ghi trong báo cáo.

## Kiểm chứng khi nhận kết quả

Giải nén gói đầu vào đã gửi trên laptop. Mở Terminal trong thư mục có CHAY.sh. Chạy Python 3.11+ và dùng đường dẫn tuyệt đối tới ZIP kết quả.

```text
python -B deploy/pi4/compare_scales.py verify "DUONG_DAN_TUYET_DOI/KQ_PI4_AB_FINAL_MA_PHIEN.zip"
```

Bộ kiểm tra dùng thư viện chuẩn Python, không cần chạy ONNX. Đối chiếu thêm mã SHA-256 của ZIP với dòng cuối bên gửi. Chương trình kiểm tra tệp, môi trường, chuỗi khung, cỡ đầu vào, số hồ sơ và tính lại kết quả từ dấu vết.

Trình đóng gói dùng [danh sách SHA-256 đã chốt](SHA256SUMS). Khi Git đổi kiểu xuống dòng, chương trình chỉ nhận dạng văn bản khớp đúng mã đã chốt sau khi đổi LF hoặc CRLF trong bộ nhớ. Nếu mã nguồn, cấu hình, trọng số hoặc video khác bản đo thì chương trình dừng. Giữ riêng gói đã chạy để đối chiếu khi nhận kết quả.

**Giới hạn.** Phép đo trả lời câu hỏi về tốc độ xử lý một tệp cục bộ. Nếu A nhanh hơn, cần đối chiếu thêm Precision và Recall trên các video có nhãn bằng cùng giao thức IoU trước khi đổi mặc định. Không suy ra chất lượng cảnh báo từ số hồ sơ hoặc coi các vòng lặp là cảnh mới độc lập.
