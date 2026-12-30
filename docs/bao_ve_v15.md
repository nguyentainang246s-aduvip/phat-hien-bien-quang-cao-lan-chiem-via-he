# Kịch bản bảo vệ DATN20224083 · YOLO11n v15

## 1. Chuẩn bị trước khi trình diễn

Chạy từ thư mục gốc của dự án trên Windows. Dùng lại môi trường đã cài và kiểm tra trước khi ngắt mạng.

```powershell
.\.venv-demo\Scripts\python.exe -B -X utf8 scripts/launch_demo.py --check
.\.venv-demo\Scripts\python.exe -B -X utf8 scripts/check_gt14.py
```

Lệnh đầu kiểm tra phiên bản gói, mô hình, tài nguyên và clip mẫu. Lệnh sau chấm lại vết GT14 và đối chiếu S02, không suy luận. Để đo lại cả hai cấu hình, dùng thêm `--rerun` với lệnh sau. Cần đủ nguồn theo `GT_V15_14.json`. Kết quả ở `artifacts/runs/gt14_…/`, tách khỏi vết gốc. Chỉ dùng thư mục có dấu `COMPLETE`. Các số đếm được tính lại từ hộp quan sát thật.

Mở `CHAY_DEMO.cmd` và chọn **6**. Mỗi lần chọn tạo riêng `artifacts/demo/gt14-…/` chứa cơ sở dữ liệu và ảnh mới. Đăng nhập bằng tài khoản thử của phiên cục bộ để ghi hồ sơ. Không đưa tài khoản demo ra mạng. Mục 1 và 2 dùng cắt ROI, dữ liệu thường được dùng lại. Chế độ chỉ xem không lưu hồ sơ.

Trình phát ưu tiên vùng tự vẽ trong `configs/local_roi/`. Nếu có tùy chỉnh, kiểm tra hình trước khi đối chiếu. Không ghi đè vùng gốc. GT14 luôn dùng ROI đã khóa. Không cần bật “Ghi nhận lại”. Nếu chủ động bật, chỉ vòng đầu của lần phát đó được bỏ qua chống trùng.

## 2. Kịch bản 10 phút cho hai người

| Phút | Người trình bày | Người đối chiếu |
|---|---|---|
| 0–1 | Nêu nhiệm vụ sàng lọc biển đặt trên mặt đất. Mở Video AI. | Kiểm tra YOLO11n ONNX 640, bỏ 11 khung, tắt cắt ROI, bật xác minh ROI. |
| 1–3 | S01, `gemini_generated_video_144e1ad8.mp4`. Phát đủ một vòng rồi xem lần tua lại. | 3 hồ sơ mới. Vòng hai không sinh thêm, 3 lượt trùng. |
| 3–5 | S03, `gemini_generated_video_bb75d25e.mp4`. Quan sát lúc xe tải che biển. | 4 hồ sơ. Không cộng thời gian dự đoán. Khi mất liên tục quá lâu phải tích lũy nghi vấn lại, có thể giữ ID cũ. |
| 5–6 | S04, `gemini_generated_video_77101ae7.mp4`. Chỉ vùng đi bộ và chân biển. | Không tạo hồ sơ trong cảnh này. |
| 6–8 | Dừng video, mở một hồ sơ và đối chiếu ba ảnh cùng SHA-256. | Phân biệt cảnh báo kỹ thuật, hồ sơ đã lưu và quyết định của người duyệt. Chỉ thao tác trên phiên thử. |
| 8–10 | Chọn Video AI → Đánh giá video → Xem GT14 đã chốt. | Đọc 87 nhãn và 91 dòng. Nêu giới hạn dữ liệu, giải thích cấu hình Pi 4. |

Để luyện lần hai, chọn lại 6 để kiểm tra phiên sạch hoặc phát lại ngay trong phiên cũ để kiểm tra chống trùng. Hai trường hợp có số hồ sơ mới khác nhau. Nút “Chạy đánh giá” dùng video gốc và chỉ mở cho quản trị hoặc giám sát. Nếu thiếu tệp, phiên đo dừng. Kết quả có nhãn “Chấm lại vết đã lưu” không phải lần suy luận mới.

## 3. Cách giải thích số liệu

| Cấu hình trên PC | TP | FP | FN | TN | P | R | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| GT14 toàn khung + xác minh ROI | 63 | 4 | 13 | 11 | 94,03% | 82,89% | 88,11% |
| H01–H11 cùng cấu hình | 39 | 4 | 12 | 11 | 90,70% | 76,47% | 82,98% |
| GT14 cắt ROI, tắt xác minh phụ | 63 | 4 | 13 | 10 | 94,03% | 82,89% | 88,11% |

- GT14 là phép chấm hồi cứu trên 14 video AI, nhãn được người dùng duyệt từ gợi ý. Ba cảnh H12–H14 đã dùng trong phát triển. H01–H11 là tập con phân tích độ nhạy. Không cộng hai dòng.
- Ghép một-một theo IoU trung vị ≥ 0,50 trong thời gian của nhãn, bỏ hộp suy đoán. Toàn khung có 4 cảnh báo lệch định vị chưa ghép, giữ nguyên 4 FP. Cộng 87 nhãn với 4 cảnh báo dư được 91 dòng. 4/11 TN không ghép được vết. Khoảng Wilson 95% của Recall là 72,90–89,72%, chưa điều chỉnh tương quan giữa các biển cùng cảnh.
- Cắt ROI có 3 cảnh báo chưa ghép và 1 FP ghép với H07_06. Hai cấu hình bằng F1 nhưng khác loại lỗi. So sánh cùng lúc hai tùy chọn, chưa tách được nguyên nhân riêng.
- GT14 có 87 nhãn phủ đủ 10 giây. Gom theo ID cho F1 89,66% với đầu vào khác. Khi giữ nguyên vết, cả chuỗi xác minh giảm 6 xuống 4 FP so với báo ngay ở 0,25 và giữ 63 TP. Chưa có căn cứ nói từng bộ lọc đều làm tăng F1.
- S02 báo ngay theo ID có quan sát thật, điểm ≥ 0,25 và thỏa hình học. Toàn khung cho 3 ID so với 1 ID xác nhận, trong đó biển được mang đi tách thành hai ID. Cắt ROI cho 2 so với 1. Bảy cảnh chức năng tách khỏi GT14. Không suy ra báo giả/camera/ngày từ clip ngắn.

## 4. Phạm vi phần cứng

Kết quả Tuấn gửi ngày 29/12/2026 là `pi4_scales_v2` trên bản `7be2731`. Bốn cặp ABBAABBA dùng một tệp mô phỏng lặp, 4.792 mẫu sau khởi động. Trung vị bốn P95 xử lý lần lượt 303,670 ms (A, 4/4 lượt đạt) và 593,359 ms (B, 0/4 đạt). A vẫn có 8/2.396 lượt trên 500 ms. F1 trên GT14 đo bằng máy tính, không lấy từ Pi.

Cờ `--fixed-640` cho phép chọn A trên trình chạy Pi. Giữ mặc định đa cỡ để tái lập đánh giá trên PC. Xem [hướng dẫn Pi 4](../deploy/pi4/README_PI4.md) để thử bản mới, xuất vùng hiệu chuẩn và thử ngắt nguồn hình. Chưa nghiệm thu cờ mới với camera vật lý hoặc chạy liên tục 24/7.
