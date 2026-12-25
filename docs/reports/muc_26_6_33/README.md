# 26.6.33 · Truy vết biển bị bỏ sót ở bốn YOLO mới

[Mở bảng tra cứu từng khung](index.html) · [Số đếm](summary.csv) · [Từng biển](misses.csv) · [Từng bước](steps.csv) · [Kiểm tra](verification.txt)

**Giữ nguyên bốn mô hình và ngưỡng.** Ở 2 Hz, 10 trong 23 lượt bỏ sót từng đến bước xét độ tin cậy trung bình và bị chặn ở đó. Chỉ 3 lượt có trung bình cao nhất từ 0,35 đến dưới 0,40 tại các bước đủ điều kiện trước đó. Chưa đo tác động của thay đổi ngưỡng lên báo giả. Đây là chẩn đoán, chưa có kết quả tối ưu.

## Sáu video Ground Truth

Mỗi lượt tương ứng một mô hình, một nhịp và một nhãn dương bị bỏ sót theo [official.csv](../muc_26_6_30/group_b/official.csv). Ở 2 Hz có 11 nhãn khác nhau bị bỏ sót ít nhất một lần. Bốn mô hình cùng đánh giá 43 nhãn dương và 2 nhãn âm. Không gộp hai nhịp thành mẫu độc lập.

| Mô hình ở 2 Hz | Thiếu hộp YOLO | Không có track ByteTrack khớp | Thiếu thời gian | Gắn cờ di chuyển | TB dưới 0,40 | Tổng |
|---|---:|---:|---:|---:|---:|---:|
| YOLOv8n | 2 | 0 | 0 | 0 | 3 | 5 |
| YOLO11n | 0 | 1 | 0 | 0 | 4 | 5 |
| YOLO12n | 1 | 1 | 2 | 1 | 1 | 6 |
| YOLO26n | 1 | 0 | 4 | 0 | 2 | 7 |
| Tổng 2 Hz | 4 | 2 | 6 | 1 | 10 | 23 |
| Tổng 8 Hz | 0 | 6 | 5 | 1 | 11 | 23 |

- **V1_OBJ_6** bị cả bốn mô hình bỏ sót. YOLOv8n không có hộp khớp ở 2 Hz. YOLO11n có 20/20 bước khớp hộp, 14 bước quan sát thật, tối đa 6,5 giây. Độ tin cậy trung bình cao nhất khi bị từ chối là 0,382925. YOLO12n và YOLO26n chỉ tích lũy tối đa 1,5 và 0,5 giây.
- **YOLO26n mới** có bốn lượt thiếu thời gian. V5_OBJ_3 khớp hộp 19/20 bước, nhưng chỉ 6 bước có track thật và tối đa 1 giây được cộng. V6_OBJ_8 khớp 17/20 bước, 4 bước thật và tối đa 1 giây. Ưu tiên xem sự gián đoạn giữa hộp và track trước khi thay thời gian xác nhận. Chưa xác định lỗi nằm ở thuật toán liên kết hay chất lượng đầu vào.
- **V2_OBJ_7, YOLO12n** có 20/20 bước quan sát thật, cả 20 đạt điều kiện không gian. Có 6 bước bị gắn cờ di chuyển, tốc độ ghi nhận đạt 48,1 px/s, chuỗi dài nhất chỉ đạt 2,5 giây. Ở 8 Hz có 45/80 bước bị gắn cờ. Cần kiểm tra độ rung hộp và khả năng đổi ID trước khi nới lọc chuyển động.
- **Ba lượt sát ngưỡng** ở 2 Hz là YOLO11n V1_OBJ_6 (0,382925), YOLO12n V4_OBJ_5 (0,381800) và YOLO26n V6_OBJ_14 (0,375700). Những số này là giá trị quan sát, không phải ngưỡng đề xuất triển khai. Không có lượt bỏ sót nào được xếp vào nguyên nhân không gian đơn thuần.
- Cả [419 cảnh báo của phép đo gốc](../muc_26_6_30/group_b/writes.csv) đều có hồ sơ thử nghiệm. Các nhãn FN không có cảnh báo ghép đúng. Không quy lỗi cho ghi đĩa hoặc SQLite.

## Bảy video kiểm tra tình huống

Chấm riêng 16 mốc trong vùng. Ở 2 Hz có 5 lượt không phát cảnh báo, gồm biển đỏ 01.7 ở cả bốn mô hình và biển Cơm tấm 07.3 ở YOLO26n. Ở 8 Hz còn 4 lượt, đều là 01.7. Không cộng các mốc này vào FN chính thức. Riêng YOLO26n ở 8 Hz, 01.7 bị từ chối với trung bình cao nhất 0,398289, rất gần 0,40.

[Kiểm tra biên](boundary.csv) xác định tại khung 205 của S01, YOLO12n 2 Hz, track 9 hiển thị 3,00 s nhưng thời gian thật là 2,999999999999999 s. Hàm kiểm tra cho phép sai số 1e-9 ở [verifier.py dòng 174–182](../../../src/tracking/verifier.py#L174), sau đó chỉ có 5/7 quan sát hợp lệ, dưới 75%. Nhánh tạo lý do [dòng 464–466](../../../src/tracking/verifier.py#L464) dùng so sánh trực tiếp nên để trống lý do. Đây là điểm thiếu nhất quán khi giải thích kết quả. Ở khung 217 và 229 đã đủ mật độ nhưng bị chặn vì độ tin cậy. Không sửa logic trong mục này.

## Phương pháp và giới hạn

1. [probe33.py](probe33.py) chạy lại 49 tổ hợp mô hình, nhịp, video có ít nhất một lượt bỏ sót, ghi thêm lý do thực từ TemporalVerifier và số mẫu hợp lệ. Giữ cấu hình mục 26.6.30, bật kiểm tra ROI, tắt cắt ảnh ROI, tự chuyển 640/960. So từng khung với traces.zip gồm đầu ra detector, ByteTrack, ID, hộp, trạng thái, thời gian và cảnh báo. Đủ 2.416 bước suy luận. [proof.json](proof.json) ghi mã băm. [boundary33.py](boundary33.py) kiểm tra riêng tình huống làm tròn.
2. [analyze33.py](analyze33.py) giữ nguyên phép chấm chính thức, dùng [quy tắc ghép vị trí](../muc_13_5/measure.py#L42) IoU ≥ 0,30 để phân tích. Hộp YOLO lấy sau hậu xử lý detector. Thiếu hộp khớp có thể do điểm dưới ngưỡng hoặc sai vị trí. Thiếu track ở đầu ra ByteTrack không đủ để kết luận ByteTrack có lỗi. Các số đếm khớp vị trí theo từng tầng không bảo đảm cùng một hộp đi xuyên suốt mọi tầng.
3. Mỗi lượt được xếp một lần theo bước xa nhất đạt được. Khi có nhiều lý do, ưu tiên lần thật sự bị chặn ở độ tin cậy, rồi chờ đứng yên, mật độ, di chuyển và thiếu thời lượng. Lý do từng khung và số bước bị chặn khác vẫn giữ trong CSV. Theo [verifier.py](../../../src/tracking/verifier.py#L164), mất mẫu thật làm gián đoạn cộng thời gian. Hộp giữ tạm không thay cho mẫu thật. Tổng 2.716 dòng theo biển vì có thể nhiều biển bị bỏ sót trong một video.
4. Dữ liệu gồm video AI mô phỏng đã dùng trong phát triển. Chưa thay ngưỡng, chưa đo lại FP sau tối ưu, chưa huấn luyện, chưa chọn mô hình, chưa mở test. Nếu thử hiệu chỉnh ở bước kế tiếp, giữ một cấu hình đối chứng, thay từng yếu tố riêng, so cả số cảnh báo đúng, thừa, lặp và các mốc xe tải, biển di chuyển, ngoài ROI. Cần đánh giá độc lập trước khi tuyên bố cải thiện ngoài thực địa.

## Kiểm tra lại

Chạy từ gốc dự án trong môi trường đo video của mục 26.6.30. Để xem bảng và ảnh gốc, mở index.html và liên kết đến báo cáo trước. Không cần tải thêm mô hình.

```powershell
$a = "docs/reports/muc_26_6_33"
python -B -X utf8 "$a/verify33.py"
node "$a/check_ui.cjs"
```

Để tái tạo toàn bộ, chạy theo thứ tự probe33.py, boundary33.py, analyze33.py, page33.py rồi hai lệnh kiểm tra. probe33.py dùng lại các lượt đã lưu tại artifacts/runs/audit_26_6_33 khi mã băm nguồn và mã đo khớp. Tệp quan sát nén và bảng CSV của mục này được cập nhật khi tái tạo.
