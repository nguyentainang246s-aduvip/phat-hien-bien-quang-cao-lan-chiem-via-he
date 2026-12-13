# Mục 07 · Nguồn gốc dữ liệu thực nghiệm

**DATN20224083 · 13/12/2026 · Phạm vi đồ án cử nhân, hệ thống hỗ trợ người duyệt**

Cả 6 clip đều được tác giả khai báo là video mô phỏng góc nhìn CCTV tạo bằng AI từ ảnh. Trong đó, 3 clip có nhãn dùng để tính chỉ số, 3 clip khác chỉ dùng thử tải. Tại thời điểm kiểm tra, 8 tệp dự kiến đều chưa có. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, mục catalog và decoded]

## Cách trình bày khi bảo vệ

> Em dùng ba video mô phỏng có nhãn, tổng cộng 30 giây. Trên bộ này, hệ thống đạt F1 89,66% theo quy tắc chấm hiện hành. Em dùng ba video mô phỏng khác để thử tải. Chạy lặp cùng đầu vào giúp kiểm tra độ ổn định. Em chưa có dữ liệu camera trực tiếp để ước lượng báo sai mỗi ngày hay kiểm chứng hiệu quả ngoài đường.

## Đã thay đổi gì

| Hạng mục | Thay đổi và bằng chứng |
|---|---|
| Kiểm kê | [Danh mục sáu video](../../../configs/video_catalog.json) lưu nhóm, tên tệp, ROI và mã băm. Mỗi lần đánh giá theo nhóm đều đối chiếu mã băm trước khi ghi kết quả. [ĐÃ XÁC MINH TRONG CODE: src/video_catalog.py:78] |
| Nhãn | Giữ cả 16 đối tượng, tọa độ, thời gian, nhãn và ID. Để trống địa điểm ở ba nguồn. Chỉ bỏ phần tên phố trong mô tả `V2_OBJ_1` và `V3_OBJ_1`. Không đổi cách tính TP, FP, FN, TN. [SỐ LIỆU THỰC NGHIỆM: kiem_chung.json, mục source_correction] |
| Đánh giá | Lượt chạy chính lấy đúng nhóm có nhãn. Khi mở một clip, cần khớp cả đường dẫn và nội dung mới được dùng nhãn cũ. [ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:649, src/video_catalog.py:95] |
| Dashboard | Nếu tệp không khớp danh mục hoặc không có nhãn, không hiển thị điểm TP/FP/FN/TN của lần xem trước. [ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:4718] |
| Xuất bảng | [CSV mô phỏng](../../../artifacts/evaluation/ground_truth_events_simulated.csv) sinh từ kết quả phiên bản B, không gán tên phố. [ĐÃ XÁC MINH TRONG CODE: scripts/generate_ground_truth_csv.py:22] |
| Kế hoạch | [Danh sách 8 clip](../../../configs/video_intake_plan.json) được kiểm kê riêng. Clip 08 dự kiến lặp từ 01 hoặc 03 để đo tải dài hơn. [ĐÃ XÁC MINH TRONG CODE: src/video_catalog.py:104] |

## Đối chiếu với mục 06

[SỐ LIỆU THỰC NGHIỆM: [kiểm chứng 07](kiem_chung.json), [kiểm chứng 06](../muc_06_2bdafb0/kiem_chung.json), [nhật ký kiểm tra](nhat_ky.txt)]

| Phép kiểm | Kết quả |
|---|---|
| Giải mã 6 tệp | Mỗi clip có 240 khung hình ở 24 FPS, 10 giây. Mỗi nhóm có 720 khung hình. |
| ROI B | 13 TP, 2 FP, 1 FN, 2 TN. Precision 86,67%, Recall 92,86%, F1 89,66%. |
| ROI A đối chứng | 12 TP, 2 FP, 2 FN, 2 TN. F1 85,71%. |
| 18 dòng đối chiếu phiên bản B | Khớp cả 9 trường đã kiểm tra trên từng dòng. Có 16 đối tượng gán nhãn và 2 dự đoán dư. |
| Xác nhận đầu tiên | Đủ 15 track khớp khung 73 với mục 06. |
| Thử tải | 9, 5 và 12 cảnh báo sau cooldown, tổng cộng 26. Giữ nguyên ID, thời điểm, hộp và tỷ lệ giao. Chưa có nhãn để suy ra số đúng. |
| Kiểm thử hồi quy | 14 ca mới đạt, tổng cộng 175 ca đạt, 0 bỏ qua. Đã chạy công cụ kiểm kê, đánh giá, thử tải, xuất CSV và benchmark 100 khung hình trên bản sao cục bộ. |
| Giao diện và tài liệu | Kiểm tra cú pháp JavaScript và chuyển trạng thái với DOM mô phỏng. Kết xuất 4 cặp tài liệu Word bằng Word, kiểm tra vùng sửa. Số trang trước và sau lần lượt là 3, 4, 6 và 4. Báo cáo 3 đã dùng đúng nguồn nên giữ nguyên. |

## Đọc các phiên bản kết quả

- [Bảng tháng 11](../../../artifacts/evaluation/system_eval_report.md) có 12 TP ở phiên bản B. [Báo cáo tháng 12](../BAO_CAO_DANH_GIA_VIDEO_MO_PHONG.md) có 13 TP ở phiên bản B. Đây là hai lần đo khác nhau. Bảng tháng 11 dùng [CSV lịch sử](../../../artifacts/evaluation/ground_truth_events_cctv.csv).
- Bản JSON đang dùng của tháng 12 đã hiệu đính nguồn, giữ nguyên thời gian đo cùng 439 giá trị số của kết quả có nhãn và 581 giá trị số của thử tải. Hai dòng tiêu đề lượt lặp trong bản nhật ký hiển thị được sửa nguồn. Bản nguyên gốc của 11 tệp, gồm cả hai JSON thí nghiệm so sánh mô hình, được [lưu riêng](luu_tru_goc.zip). Chữ “thực địa” và địa danh trong bản lưu cũ đã bị đính chính.
- `integrity_hashes` của JSON lịch sử chỉ đến phiên bản nhãn **lúc đo**. Mã băm nhãn sau hiệu đính có trong `metadata.corrected_ground_truth_sha256`. Mã băm clip được bổ sung ngày rà soát, không xác nhận hồi tố tệp video tháng 11 hoặc 12. Các lần chạy mới tính mã băm trên đầu vào hiện hành.
- Xem riêng [JSON chạy lại nhóm có nhãn](lan_chay_lai/system_eval_results.json) và [JSON chạy lại nhóm thử tải](lan_chay_lai/synthetic_stress_test_results.json). Không ghép thời gian xử lý của các lượt chạy khác nhau. Các đường dẫn tệp trong JSON tính từ thư mục gốc dự án.

## Giới hạn và cách kiểm tra

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Chưa xác minh ảnh nguồn, địa điểm, công cụ tạo từng clip, tỷ lệ báo sai ngoài đường hoặc hiệu năng Pi 4. Kiểm tra giao diện ở mức hàm hiển thị với DOM mô phỏng. Không suy ra tính đúng đắn của mọi chỉ số từ việc kết quả lặp lại. Việc xem xét quy tắc chấm riêng thuộc mục 08.

Từ thư mục gốc, dùng hai lệnh chỉ để kiểm tra danh mục và chạy các ca hồi quy liên quan. Xem [hướng dẫn nhận clip](../../overview/nguon_video.md).

```powershell
python scripts/check_video_catalog.py
python -m pytest tests/test_video_provenance.py -v
```
