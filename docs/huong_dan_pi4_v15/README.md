# Đo YOLO11n v15 trên Raspberry Pi 4

Nhánh nhóm dùng là `codex/gt-v1-1-22-6-2`. Bộ đo video lấy mã từ commit `0a0088027e578b35e985d027bf99b8a873b4636b`. Các tài liệu và công cụ bàn giao được bổ sung sau mốc này.

**Dùng hai ZIP đã nhận riêng trong nhóm.** Git bỏ qua tệp ZIP. Gói đo ảnh có 198 ảnh valid và 6 mô hình, chỉ chia sẻ trong nhóm. Không chép đè thư mục Git khi giải nén.

1. Đọc [hướng dẫn PDF](Huong_dan_Pi4.pdf) hoặc [bản Word](Huong_dan_Pi4.docx). Nếu dùng AI hỗ trợ, gửi [prompt](PROMPT_AI_PI4.txt) cùng hai gói và tài liệu.
2. Đặt hai ZIP trong Home của Pi. Mở Terminal tại đó, chạy `sha256sum DATN_PI4.zip DO_ANH_V15.zip` và đối chiếu bảng dưới trước khi giải nén.
3. Làm theo [BAT_DAU.txt](BAT_DAU.txt) trong thư mục giải nén `DATN_PI4`. Chạy đợt ngắn rồi đợt liên tục. Giữ hai tệp `ngan_*.zip` và `ben_*.zip`.
4. Để Pi nguội rồi làm theo [DO_ANH.txt](../reports/ssdlite_v15/DO_ANH.txt) trong `DO_ANH_V15`. Dùng lại môi trường của bước 3. Giữ `OK_*.zip` hoặc gói lỗi nếu phép đo dừng.

| Gói | SHA-256 |
|---|---|
| DATN_PI4.zip | `0b4b247473befaeed09f997486c1f2a2d604d7e8dd03bcf2b4873fb7754335ff` |
| DO_ANH_V15.zip | `166d3f26648e6d3ca80942351da7967ee056561ec5cbeff43238240f572b9652` |

[do_pi4.py](do_pi4.py), [SHA256SUMS](SHA256SUMS) và [PHIEN_BAN.txt](PHIEN_BAN.txt) là bản đối chiếu của gói video. Đường dẫn trong SHA256SUMS tính từ gốc gói đã giải nén. [do_so_sanh.py](../reports/ssdlite_v15/do_so_sanh.py) cần thư mục mô hình và ảnh đi kèm gói thứ hai. Chạy các công cụ trong thư mục giải nén tương ứng.

Khi gửi lại kết quả, kèm cấu hình bo, nguồn, tản nhiệt và cờ nguồn trước/sau. Tách tốc độ xử lý ảnh khỏi tốc độ toàn hệ thống video. [Phân tích video 26.6.40](../reports/muc_26_6_40/README.md) và [đối chứng SSDLite](../reports/ssdlite_v15/README.md) dùng dữ liệu phát triển, chưa phải kết quả đo trên Pi 4.
