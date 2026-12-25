# 26.6.8 — Lựa chọn mô hình theo bằng chứng phát triển

**Chưa đủ dữ liệu để chọn mô hình triển khai.** [Bộ quyết định 26.3](../muc_26_3/decision.py) trả về giá trị rỗng cho [năm ứng viên](selection.json). Bốn YOLO nhóm B có kết quả phát triển và thiếu ba lượt đo Pi 4 cho mỗi ứng viên. SSDLite chưa có kết quả đối chứng hoặc phép đo hệ thống trong hồ sơ. Trạng thái thiếu dữ liệu không cho biết mô hình có đạt hay trượt trên Pi 4.

[Bản Word có 6 bảng](Lua_chon_mo_hinh.docx) và [PDF 3 trang](Lua_chon_mo_hinh.pdf) dùng số thứ tự bảng cục bộ. Điều chỉnh số thứ tự theo chương khi chèn vào báo cáo chính. Các bảng 1–2 trình bày huấn luyện và ảnh, 3–4 trình bày video, 5–6 trình bày CPU và khởi động. Đọc [kế hoạch Pi 4](Ke_hoach_Pi4.md) trước khi đo thiết bị.

## 1. Ba câu hỏi quyết định

| Câu hỏi | Kết quả | Cách diễn giải |
|---|---|---|
| Mô hình nào có F1 cảnh báo toàn khung cao nhất? | YOLO12n, 91,14% | 36 TP, 0 FP, 7 FN. Hơn YOLO26n đúng một biển, V6_OBJ_5. |
| Đo mô hình nào sớm trên Pi 4? | YOLO26n và YOLO12n | Mô hình thứ nhất nhanh nhất trên ảnh CPU và có tệp nhỏ nhất. Mô hình thứ hai dẫn chỉ số cảnh báo chính. Ưu tiên này dùng để xếp lịch. |
| Mô hình nào được phép triển khai theo giao thức? | Chưa có | Không đưa số liệu laptop hoặc mô phỏng vào các trường đo Pi 4. |

### Thứ tự có điều kiện trong nhóm B

Nếu cả bốn mô hình B cùng đạt tất cả điều kiện triển khai, thứ tự theo [mục 6 của giao thức](../muc_26_3/README.md) là bảng dưới. Các vị trí chưa tính SSDLite. Tỷ lệ trong bảng đã làm tròn để hiển thị. Phép sắp xếp dùng số gốc.

| Mô hình | F1 toàn khung | Recall nhỏ 640 | mAP50–95 640 | Điểm cần lưu ý |
|---|---:|---:|---:|---|
| YOLO12n | 91,14% | 48,31% | 51,71% | P95 detector ở 960 cao nhất, 238,04 ms trên laptop. |
| YOLOv8n | 90,00% | 51,69% | 54,37% | Cùng số TP với YOLO12n nhưng thêm 1 FP. Bộ lưu chặn ID dư ở lượt video chuẩn, không xóa FP đã chấm. |
| YOLO11n | 89,74% | 53,93% | 53,72% | Hòa F1 với YOLO26n, xếp trước nhờ 48/89 so với 46/89 biển nhỏ tại 640. |
| YOLO26n | 89,74% | 51,69% | 55,47% | Xử lý nhanh nhất trên ảnh CPU. Cắt ROI đạt 92,68% F1, đồng hạng YOLOv8n trong phép đo phụ. |

Sau F1, Recall nhỏ và mAP, nếu còn hòa mới xét P95 cao nhất trong 3 lượt Pi theo chiều tăng rồi mã lượt. Không dùng điểm tổng hợp tự gán trọng số. Chỉ ứng viên đủ điều kiện mới đi vào quyết định chính thức.

### Vì sao chưa thể kết luận YOLO26n vượt trội?

- [So sánh cùng từng đối tượng](paired_video.csv) cho thấy YOLO12n và YOLO26n cùng nhận đúng 35 biển và bỏ sót 7 biển. YOLO12n nhận thêm một biển. YOLOv8n và YOLO12n cùng có 36 TP nhưng nhận đúng hai tập biển khác nhau tại V3_OBJ_16 và V2_OBJ_9.
- [Khoảng tin cậy 95%](../muc_26_6_4/ci95_B.csv) của chênh lệch mAP ở 640 giữa YOLO26n và YOLOv8n chứa 0. Cả sáu khoảng so sánh Recall nhỏ ở 640 cũng chứa 0. Chưa có khoảng tương ứng cho 960 hoặc F1 video. Mỗi kiến trúc chỉ huấn luyện một lần.
- Ở 960, YOLO11n tìm được 73/89 biển nhỏ, YOLO26n tìm được 64/89. Trên 9 ảnh âm, YOLO11n báo nhầm ít nhất một hộp ở 4 ảnh, YOLO26n ở 1 ảnh. Đây là số ảnh có phát hiện nhầm tại ngưỡng điểm ảnh, không phải số hồ sơ sai.
- [7 cảnh hồi quy](../muc_26_6_5/regression.csv) và [6 clip AI](../muc_26_6_5/video_B.csv) được giữ riêng. Không suy ra tỷ lệ báo giả ngoài đường, không quy đổi FPS laptop thành FPS Pi. Hệ thống hỗ trợ người xét duyệt.
- [Tác động của bản vá](../muc_26_6_7/README.md) được đo riêng. Bảng 6 ghi thông số pipeline 26.6.6 trước bản vá và mốc khởi động 26.6.7 trước–sau. Không dùng thông lượng trước sửa để công bố thông lượng bản mới.

## 2. Phần còn thiếu

1. Thu kết quả hai lượt 320 từ [hai ô Colab](../muc_26_6_2/COPY_2_CELLS.html). A_26n chỉ so sánh ở nhóm A. A_ssdlite vừa đối chứng ngoài YOLO vừa có thể tham gia xét triển khai. So sánh A và B thay đổi cả tăng cường ảnh lẫn cỡ huấn luyện. Không suy luận lợi ích riêng của tăng độ phân giải từ hai nhóm.
2. Với SSDLite, kiểm tra chuyển đổi, adapter 320, ánh xạ lớp, ByteTrack và video trước khi đưa vào đo hệ thống. Nếu chưa tích hợp, công bố phần còn thiếu. Không gán điểm 0.
3. Chạy các lượt đo Pi hợp lệ theo [kế hoạch](Ke_hoach_Pi4.md). Kiểm tra xuất xứ báo cáo và chạy lại bộ quyết định với các lượt thực tế. Sau khi chốt cấu hình mới dùng tập test 153 ảnh một lần. Không thay tệp demo trong quá trình chọn.

## 3. Kiểm chứng

- [Dữ liệu ảnh và thời gian](images.csv) có 8 dòng, mỗi dòng là một mô hình ở một cỡ. AP, F1 và Recall ở thang 0–1, cpu_pc ở thang phần trăm. Giá trị huấn luyện và kích thước model lặp theo cỡ đầu vào, không cộng các dòng này.
- [Dữ liệu gộp](evidence.json) lưu cả hai chế độ ROI, kết quả cảnh xe, thời gian khởi động và khoảng tin cậy. [Danh mục mã băm](sources.json) nối dữ liệu với tệp gốc. [Bảng quyết định](selection.json) ghi nhận những gì đã đo, các danh sách pi_runs rỗng và ứng viên chưa đủ dữ liệu.
- [Mã tổng hợp](build.py) dùng phiên bản tracker đã ghi trong [phụ lục 26.6.7](../muc_26_6_7/revision.json), giữ nguyên khóa gốc 26.3. [Chương trình kiểm tra](verify.py) tính lại các bảng từ nguồn. Chạy từ gốc dự án có các tệp gốc, Python 3.11+ và PyYAML.

```powershell
.venv-demo/Scripts/python.exe -B -X utf8 docs/reports/muc_26_6_8/verify.py
```

Chạy lại hồ sơ đóng gói này sẽ xác minh bộ kết quả 26.6.8. Chương trình không tự nhập báo cáo Pi hoặc nhóm A được bổ sung sau ngày lập bảng. Khi có số liệu mới, lập phiên bản mới và đối chiếu xuất xứ trước khi chạy bộ quyết định.
