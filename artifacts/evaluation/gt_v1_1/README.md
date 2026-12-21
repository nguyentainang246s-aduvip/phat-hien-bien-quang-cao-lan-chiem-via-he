# Đánh giá lại sáu video AI theo Ground Truth v1.1

[Đối chiếu từng biển v1.0 và v1.1](doi_chieu_v1_0_v1_1.csv) · [Số liệu từng video](verified/per_video.csv) · [Từng đối tượng](verified/per_object.csv) · [Báo cáo tự động](verified/BAO_CAO_DANH_GIA_VIDEO_MO_PHONG.md) · [Kết quả ba lượt](verified/system_eval_results.json) · [Nhật ký](verified/evaluation_run.log)

**F1 tăng từ 94,12% lên 95,24% do thay đổi bộ nhãn.** Cả hai lần chấm đều ghi nhận 41 cảnh báo, trong đó 40 đúng và 1 thừa. Trên 45 nhãn chung, mã vết ghép, trạng thái và kết quả từng nhãn giữ nguyên. Không có thêm biển nào được hệ thống phát hiện đúng nhờ lần sửa này.

## Dữ liệu đầu vào

[SỐ LIỆU THỰC NGHIỆM: [bản xuất chung lần 87](../../../configs/ground_truth/v1.1/sources/gt_all_20261221_203711_026469.json), [GT v1.1](../../../configs/ground_truth/v1.1/labels.json), [GT v1.0](../../../configs/ground_truth/v1.0/labels.json)] Tệp người dùng gửi khớp từng byte với bản xuất trong thư mục ứng dụng. Cả 45 nhãn khớp bản nháp đã duyệt. Kiểm tra mã đối tượng, loại nhãn, thời gian, tọa độ và trùng hộp. Cả 45 nhãn có khoảng 0–10 giây. Đã rà toàn cảnh ở khung 121 của mỗi video và xem hai vị trí thay đổi tại các khung 1, 61, 121, 181, 240. Đây là rà mẫu, không phải gán nhãn độc lập lần hai.

| Đối tượng | Thay đổi | Tác động |
|---|---|---|
| V5_OBJ_3 | Hộp [788, 271, 842, 361] thành [790, 267, 844, 357]. Dịch phải 2 px và lên 4 px, giữ kích thước. | Vẫn ghép T3 và báo đúng. IoU không gian từ 0,829 xuống 0,797. |
| V6_OBJ_13 | Không còn trong bản duyệt. V1.0 gán VIOLATION và chấm FN. | T16 vẫn ở trạng thái SUSPECTED. Giảm một nhãn dương và một FN. |
| Video 6, T11 | Cảnh báo không có nhãn ghép. Đây là vị trí khác với V6_OBJ_13. | Giữ FP trong cả hai phiên bản. |

Các mô tả do người dùng xuất được giữ nguyên ở v1.1. V1.0 từng chuẩn hóa câu chữ, nên cột thay đổi trong CSV chỉ so các trường tham gia chấm. Không có nhãn mới hoặc thay đổi lớp hay thời gian ở các biển còn lại.

## Kết quả

[SỐ LIỆU THỰC NGHIỆM: verified/system_eval_results.json, mục metrics_version_b_official và stability_analysis] Sử dụng YOLO26n ONNX trên CPU, toàn khung, ROI B ở clip đầu, bỏ hai trong ba khung, lịch 640/960 mặc định. Mỗi lượt xử lý 1.440 khung, 480 lượt suy luận trên sáu clip dài tổng cộng 60 giây. Ba lượt cho cùng trạng thái ở 45/45 nhãn, 1 báo ngoài nhãn mỗi lượt.

| Tệp video | Dương | Âm | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| video test.mp4 | 5 | 1 | 4 | 0 | 1 | 1 | 100% | 80% | 88,89% |
| videotesst2.mp4 | 5 | 0 | 5 | 0 | 0 | 0 | 100% | 100% | 100% |
| video test3.mp4 | 8 | 1 | 6 | 0 | 2 | 1 | 100% | 75% | 85,71% |
| videotest4.mp4 | 9 | 0 | 9 | 0 | 0 | 0 | 100% | 100% | 100% |
| videotest5.mp4 | 5 | 0 | 5 | 0 | 0 | 0 | 100% | 100% | 100% |
| videotest6.mp4 | 11 | 0 | 11 | 1 | 0 | 0 | 91,67% | 100% | 95,65% |
| **Tổng v1.1** | **43** | **2** | **40** | **1** | **3** | **2** | **97,56%** | **93,02%** | **95,24%** |
| Đối chiếu v1.0 | 44 | 2 | 40 | 1 | 4 | 2 | 97,56% | 90,91% | 94,12% |

Precision = 40/41. Recall = 40/43. F1 = 80/84. Có 46 dòng chấm gồm 45 nhãn và 1 cảnh báo chưa ghép. Ba FN là V1_OBJ_6, V3_OBJ_16, V3_OBJ_17. Một trong hai TN là V3_OBJ_14 không ghép được vết, được tính TN vì nhãn NORMAL không phát cảnh báo. Khoảng Wilson 95% mô tả Precision là 87,40–99,57% và Recall là 81,39–97,60%. Các biển trong cùng cảnh có thể tương quan.

[ĐÃ XÁC MINH TRONG CODE: scripts/evaluate_gt_v1_1.py:16–66, src/evaluation/evaluate_videos.py:494–576, src/evaluation/scoring.py:223–273] Dùng cùng giao thức object_alert_v3. So với lượt v1.0 trước khi sửa nhãn, mã băm của các đầu vào chung khớp. Cả 49 vết trong lượt chính khớp các trường đã lưu, ngoại trừ đường dẫn ảnh cắt. Giữ bộ nhãn v1.0, báo cáo 22.5 và biểu đồ 22.6 làm mốc cũ. Không thay số tổng v1.1 vào các thí nghiệm tham số chưa chấm lại.

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Nhãn thay đổi sau khi xem kết quả cũ. Bản xuất không ghi lý do loại V6_OBJ_13. Các khung kiểm tra chưa cho thấy rõ chân đế. Nên công bố kèm kết quả v1.0 và lý do rà nhãn khi có xác nhận. Không dùng thay đổi F1 để kết luận cải tiến thuật toán. Dữ liệu AI chưa kiểm chứng hiệu quả ngoài đường hoặc trên Raspberry Pi 4.

## Tái lập

Từ thư mục gốc, chạy lệnh sau trong PowerShell. Từ mục 22.6.1, Dashboard và CLI đều dùng GT v1.1. Lệnh ghi vào thư mục mới trong `artifacts/runs/evaluation/`.

```powershell
.venv-demo/Scripts/python.exe -B -X utf8 scripts/evaluate_gt_v1_1.py
```

Chỉ dùng kết quả có tệp COMPLETE. Bộ [nhãn đã đóng băng](../../../configs/ground_truth/v1.1/SHA256SUMS) và đường dẫn danh mục được kiểm tra trước và sau khi chạy. Dùng [bảng đối chiếu](doi_chieu_v1_0_v1_1.csv) để kiểm tra tác động của từng thay đổi.
