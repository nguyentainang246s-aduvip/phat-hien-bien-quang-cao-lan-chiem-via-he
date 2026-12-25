# 26.6.2 · Hai ô Colab độc lập cho nhóm đối chứng 320 × 320

[Mở trang sao chép](COPY_2_CELLS.html) · [Giao thức 26.3](../muc_26_3/README.md) · [Kiểm chứng cục bộ](verification.txt)

| Mô hình | Mã thư mục | Notebook một ô | Mã để dán |
|---|---|---|---|
| SSDLite320 MobileNetV3-Large | A_ssdlite | [SSDLite320.ipynb](SSDLite320.ipynb) | [SSDLite320.txt](SSDLite320.txt) |
| YOLO26n 320 | A_26n | [YOLO26n_320.ipynb](YOLO26n_320.ipynb) | [YOLO26n_320.txt](YOLO26n_320.txt) |

Hai lượt này thuộc nhóm A. Giữ riêng kết quả YOLO26n của nhóm B trong `26_4`. Hai nhóm khác kích thước và cách tăng cường ảnh. Đọc [thiết kế đối chứng](../muc_26_5/README.md) trước khi diễn giải số liệu.

## Bắt đầu

1. Đặt nguyên [v14_final.zip](../../../data/datasets/v14_final.zip) vào **Drive của tôi → DATN26** trên mỗi tài khoản dùng để chạy. Có thể dùng lại bản ZIP của 26.4. Giữ đúng tên tệp, chưa cần giải nén.
2. Trong [Colab](https://colab.research.google.com/), chọn File → Upload notebook và tải lên một tệp .ipynb ở trên. Cách khác là mở trang HTML cục bộ, sao chép một ô và dán vào notebook trống. Nếu trình duyệt chặn clipboard, nhấn Ctrl+C khi mã được chọn.
3. Chọn Runtime → Change runtime type → T4 GPU. Giữ `MODE = "HUAN_LUYEN"` và `DRIVE_FOLDER = "DATN26"`. Nhấn Shift+Enter và cho phép gắn đúng Drive. Chỉ chạy một phiên cho cùng mã và cùng thư mục. Không chạy song song notebook tổng 26.5 với hai ô này.
4. Ô tự cài môi trường, kiểm tra ZIP, giải nén train và valid vào đĩa tạm, kiểm tra GPU và thử xuất ONNX khi bắt đầu lượt mới. Dòng `BẮT ĐẦU probe` là kiểm tra. Khi thấy `epoch … • batch …`, quá trình huấn luyện đã chạy. Dòng `ĐÃ LƯU EPOCH` xuất hiện sau khi ghi bản dự phòng và thông tin kiểm tra. Chờ `HOÀN TẤT` sau bước chấm valid. Nếu có cảnh báo sai lệch ONNX, giữ nguyên cảnh báo khi báo cáo.
5. Đọc `MyDrive/DATN26/26_5/batch8/<mã>/`. Mỗi mã có `valid_<mã>.csv` gồm hai dòng PT và ONNX. `complete.json` chỉ đến thư mục `eval_…` chứa `best.onnx`, dự đoán, nhãn tham chiếu và `metrics.json`. Trọng số tốt nhất ở `<mã>/weights/best.pt` bên trong thư mục lượt chạy. Giữ cả thư mục khi sao lưu.

## Nếu Colab bị ngắt

Trước khi chạy lại, kiểm tra phiên cũ đã dừng, Drive đã đồng bộ và đang dùng đúng tài khoản. Chỉ nạp checkpoint từ lượt do mình tạo và kiểm soát. Mã băm giúp phát hiện sai lệch tệp, không xác thực người tạo.

| Dấu hiệu hoặc nhu cầu | Thao tác |
|---|---|
| Chỉ thử môi trường | Chọn `KIEM_TRA` để kiểm tra dữ liệu và xuất ONNX thử. Không cần GPU cho bước này. |
| Đã có epoch lưu ở bản 26.6.2 | Chạy lại cùng ô với `HUAN_LUYEN`. Muốn chặn khởi tạo khi chưa có lượt dở thì dùng `RESUME`. |
| Ngắt trong epoch 12, epoch 11 đã lưu xong | Bắt đầu lại epoch 12. Nếu bản 11 hỏng và bản 10 hợp lệ, bắt đầu lại epoch 11. Kiểm tra `resume_log.json`. |
| Chưa lưu xong epoch đầu tiên hoặc cả hai bản hỏng | Dừng và kiểm tra Drive. Nếu không còn bản tốt, chỉ chọn `THU_LAI` khi chấp nhận học lại từ COCO. Thư mục dở được đổi tên có hậu tố `_incomplete_…`. |
| Dở từ notebook 26.5 ban đầu | YOLO có thể dùng `RESUME` nếu còn đủ last, best, optimizer, EMA, nhật ký và cấu hình khớp. SSDLite cũ thiếu optimizer, cần `THU_LAI` nếu chưa huấn luyện xong. |
| Có trained.json nhưng chưa có complete.json | Chạy lại cùng ô để xuất và chấm tiếp. Nếu đã có complete.json, ô kiểm tra lại tệp và tạo lại CSV riêng. |
| Có batch8/OOM.json | Dừng nhóm. Cả hai mã phải dùng batch 4. Nếu dùng hai Drive, sao chép đúng tệp OOM.json gốc vào cùng đường dẫn batch8 trên Drive còn lại trước khi chạy lại. Không trộn hai batch. Nếu batch 4 cũng hết VRAM, dừng và lưu lỗi. |

Hai bản lưu luân phiên trong `resume/` đi kèm mã băm và lịch sử CSV. SSDLite lưu AdamW, AMP khi bật, bước tối ưu, epoch tốt nhất, trạng thái sinh số ngẫu nhiên của PyTorch và bộ đọc ảnh. YOLO dùng checkpoint Ultralytics, khôi phục optimizer, EMA và kiểm tra lịch học. Không cam kết kết quả giống từng bit sau khi đổi runtime. Đồng bộ từ máy ảo lên Drive còn phụ thuộc kết nối. Nếu lưu lượng Drive chậm, đợi ghi xong trước khi đóng phiên.

## Tổng hợp khi dùng hai tài khoản

- Chọn một Drive chính. Sau khi cả hai phiên dừng, chép **nguyên thư mục mã còn thiếu** về cạnh thư mục kia trong cùng `DATN26/26_5/batch8/` hoặc cùng `batch4/`. Không ghi đè lượt đã có hay chỉ chép CSV. Hai Drive riêng không tự đồng bộ dấu hết VRAM.
- Tải [notebook tổng 26.5](../muc_26_5/DATN_26_5_Doi_chung_320.ipynb) lên Colab, chọn `ALL` và `TONG_HOP`. Chạy các ô, kiểm tra `valid.csv` đủ 4 dòng. Sau đó dùng `DO_TRE` và `BOOTSTRAP` nếu cần theo giao thức. Độ trễ CPU Colab chỉ đại diện máy đo.
- Không dùng AP nội bộ để thay bảng valid chung. Chưa dùng test, video hay Raspberry Pi để chọn mô hình ở bước này.

## Tái kiểm tra

Từ thư mục này, chạy bằng Python của dự án có nbformat, pycocotools và các phiên bản trong giao thức 26.3.

```text
python -B build_cells.py
python -B verify_cells.py
python -B test_pair.py
python -B probe_local.py
```

`build_cells.py` kiểm tra mã băm notebook 26.5 rồi đóng gói mã chạy riêng. `test_pair.py` chỉ huấn luyện trên dữ liệu tự sinh. `probe_local.py` cần ZIP gốc và thư mục cache mặc định `artifacts/runs/verify_26_5_local` hoặc đường dẫn cache truyền ở đối số đầu tiên, có `yolo26n.pt` và `torchhub/checkpoints/ssdlite320_mobilenet_v3_large_coco-a79551df.pth`. Phép thử này chỉ kiểm tra đầu vào và bộ xuất.
