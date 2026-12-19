# Bàn giao DATN20224083 · Bản v2.1

**[Bộ trình diễn Windows v2.1](https://github.com/nguyentainang246s-aduvip/phat-hien-bien-quang-cao-lan-chiem-via-he/releases/tag/v2.1)** gồm [ZIP v2.1](https://github.com/nguyentainang246s-aduvip/phat-hien-bien-quang-cao-lan-chiem-via-he/releases/download/v2.1/DATN20224083_v2.1.zip), [SHA-256](https://github.com/nguyentainang246s-aduvip/phat-hien-bien-quang-cao-lan-chiem-via-he/releases/download/v2.1/DATN20224083_v2.1.zip.sha256) và [danh sách tệp](https://github.com/nguyentainang246s-aduvip/phat-hien-bien-quang-cao-lan-chiem-via-he/releases/download/v2.1/manifest.json). Chọn tệp `DATN20224083_v2.1.zip` trong Assets. Tệp Source code do GitHub tạo tự động có nội dung và mã băm riêng.

1. Đối chiếu mã băm, giải nén vào thư mục trống và mở PowerShell trong thư mục con có `CHAY_DEMO.cmd`.
2. Chạy `py -3.12 -B -X utf8 check_package.py`. Nếu đủ 271 tệp, làm theo **Cài lần đầu** ở mục 1 của README trong ZIP. Máy cần Python 3.12 x64 và mạng để tải các gói còn thiếu.
3. Mở `CHAY_DEMO.cmd`, nhấn Enter rồi chọn **Chỉ xem**. Trên bản giải nén mới, cảnh 01 tạo 4 hồ sơ và 12 ảnh. Phát lại có thể bị chặn trùng.

**Tải video lên Dashboard** · Đăng nhập Quản trị. Trong Video AI hoặc Vùng ROI, chọn **＋ Thêm video**. Dùng một tệp MP4 tối đa 512 MiB, ưu tiên H.264. Sau khi tải, mở trong ROI Studio, vẽ vùng, lưu và chọn **Thử ROI với AI**. Thư mục `data/videos/uploads/` giữ các tệp cục bộ qua lần mở sau. Người xem Dashboard có thể xem các tệp này. Khi nâng cấp, giải nén vào thư mục mới để giữ nguyên dữ liệu của bản cũ.

**Kiểm tra gói v2.1** · Nếu dùng bản lấy từ Git, đặt ZIP vào `artifacts/releases/DATN20224083_v2.1/` cùng manifest và SHA-256. Từ thư mục gốc của tag `v2.1`, chạy `py -3.12 -B -X utf8 docs/maintenance/build_21_9_3.py verify --version 2.1`.

## Các mốc kiểm thử v2.0

[SỐ LIỆU THỰC NGHIỆM: [bản vá 21.9.5](evidence/21_9_5_patch.json), [đối chứng 21.9.4](evidence/21_9_4_zip_acceptance.json)] Hai lần đóng Edge khi thẻ vừa xuất hiện đều không còn ghi lỗi 10053. Khi đợi tải xong, cả 8 ảnh hiển thị trên 4 thẻ đều giải mã được. Các thử nghiệm chạy trên cùng máy Windows. Xem [biên bản nghiệm thu](TEST_BASELINE.md).

[SỐ LIỆU THỰC NGHIỆM: [cài mới 21.9.2](evidence/21_9_2_clean_install.json)] Đã cài lại từ [README](../../README.md) trong bản sao tạm trên cùng máy Windows. Chỉ cài bộ demo đã chạy được Monitor, ghi 4 hồ sơ và mở Dashboard. Sau khi thêm bộ kiểm thử đạt 658 bài và 4 kiểm thử con. Xem [biên bản](TEST_BASELINE.md) để biết các thành phần có sẵn trên máy.

[SỐ LIỆU THỰC NGHIỆM: [nghiệm thu cục bộ 21.9.1](evidence/21_9_1_regression.json)] Trên Windows, bộ chính đạt 658 bài và 4 kiểm thử con. Cả 5 kịch bản Edge đạt. SHA-256 của 251 tệp giữ nguyên qua lượt kiểm thử. Xem [phạm vi, cách chạy và lưu ý khi bàn giao](TEST_BASELINE.md).

**Tái lập bản phát hành từ Git.** Mã nguồn gắn tag `v2.0` gồm hai tệp CLI, các kịch bản 21.7 và biên bản nghiệm thu. Git lưu danh mục và mã băm trong `artifacts/releases/`. Tải ZIP riêng từ Release. Khi kiểm tra bằng `build_21_9_3.py verify --version 21.9.5`, đặt ZIP cùng thư mục với danh mục 21.9.5. Các quy tắc trong `.gitattributes` giữ đúng ký tự xuống dòng dùng khi đóng gói.

Để chạy bản hiện tại, đọc [README](../../README.md), [kịch bản 4 phút](DEMO_21_7_5.html) và [biên bản kiểm chứng](TEST_BASELINE.md). [Bảng tra mã nguồn](../overview/Bang_tra_cuu_kien_thuc.md) dẫn đến các hàm đang dùng. [Giới hạn thực nghiệm](../overview/known_limitations.md) tách kết quả M18 và các lần diễn tập.

Khi chuẩn bị slide, dùng [bảng số liệu 21.8.4 và cách kiểm tra](TEST_BASELINE.md) cho sáu clip vừa chạy lại. Giữ nhãn M18 cho bảy clip hồi quy và phép đo 10 phút. Số hồ sơ lưu khi phát lại trên Web lấy từ [tổng duyệt 21.7.5](evidence/21_7_5_demo.json).

[Hướng dẫn Word về tài khoản và lệnh chạy](../../taikhoan%26terminal/Tai_Khoan_RBAC_va_Lenh_Terminal_Trien_Khai.docx) đã được cập nhật ở mục 21.8.3. Nếu muốn trình diễn quá trình tạo hồ sơ trên Web, hãy dùng kho dữ liệu mới, bỏ qua lệnh Monitor và đăng nhập trước khi mở luồng AI. Nếu đã chạy Monitor, dùng lại thư mục đó để duyệt các hồ sơ đã tạo.

Từ 21.8.2, hai lệnh chấm video và thử tải tạo thư mục riêng cho mỗi lượt. Chỉ lấy kết quả ở thư mục có tệp `COMPLETE`. Xem [cách chạy và mã thoát](../../README.md#4-tái-lập-và-kiểm-thử).

## Hồ sơ kiểm toán và sửa lỗi 21.5–21.6.7

[SỐ LIỆU THỰC NGHIỆM: git rev-parse và git ls-remote] Mốc trước đợt sửa là [25cf84c của mục 21.4](https://github.com/nguyentainang246s-aduvip/phat-hien-bien-quang-cao-lan-chiem-via-he/commit/25cf84c962743528f0e4b65bdfc05f358089da00). Thư mục này lưu kết quả kiểm toán 21.5 và kiểm chứng từng bản sửa 21.6.1–21.6.7.

## Đọc theo thứ tự

1. [Hiện trạng tại 21.4 và phạm vi tuyên bố](PROJECT_STATE.md) giải thích cấu hình, số liệu có thể dùng khi bảo vệ và điểm kỹ thuật.
2. [Biên bản kiểm thử](TEST_BASELINE.md) có lệnh, kết quả, giới hạn và cách tái hiện.
3. [Các vấn đề A01–A07](AUDIT_FINDINGS.md) ghi nguyên nhân, mức ảnh hưởng và vị trí trong mã.
4. [Lộ trình và điều kiện nghiệm thu](ROADMAP.md) chia bản sửa thành từng lượt.
5. [Skill đã cài](SKILLS_INVENTORY.md) ghi nguồn và phạm vi sử dụng.

[SỐ LIỆU THỰC NGHIỆM: TEST_BASELINE.md] Mốc trước sửa 21.5 có 544 ca chính đạt. Hai nhóm lịch sử lần lượt 15 đạt và 9 đạt / 1 lỗi đối chiếu phiên bản. Bốn chế độ chạy trên bản sao. [Mã băm và kết quả giao diện](evidence/result.json) · [Phép đo CPU](evidence/benchmark.md) · [Hộp dự đoán](evidence/coasts.json) · [Kiểm kê dữ liệu](evidence/inventory.json).

## Mục 21.6.7 · Đã xử lý A07 trên máy

[SỐ LIỆU THỰC NGHIỆM: [đối chiếu M18](evidence/21_6_7_release.json)] Bản phát triển đạt 606 ca và 4 kiểm tra con. ZIP gốc khớp 106 tệp gồm 13 video. Cả 10 ca lịch sử đạt trên bản sao nguồn `9c931ce`. Xem [lệnh kiểm tra](TEST_BASELINE.md). Đã hoàn thành A01–A07 trên máy.

## Mục 21.6.6 · Đã sửa A06 trên máy

[ĐÃ XÁC MINH TRONG CODE: main.py:526-543,627-630, src/evaluation/benchmark.py:49-60,287-289,398-402,489-514, scripts/launch_demo.py:105-142] Cả hai lệnh benchmark mặc định tối đa 100 khung. Giới hạn phải là số nguyên dương. Không xuất khi thiếu mẫu. Riêng menu 5 tự cấp tên mới nếu đã có báo cáo cùng dấu thời gian.

[SỐ LIỆU THỰC NGHIỆM: [kiểm tra benchmark](evidence/21_6_6_benchmark.json)] Mười lượt kiểm tra hai lệnh trên bản sao và hai tiến trình ONNX cùng mốc giờ đều đạt. Tệp có sẵn được giữ nguyên. Xem [biên bản](TEST_BASELINE.md) để phân biệt mã thoát và phạm vi thử.

## Mục 21.6.5 · Đã sửa A05 trên máy

[ĐÃ XÁC MINH TRONG CODE: scripts/launch_demo.py:33-81,89-103,120-138,158-166] `--check`, Demo nhanh và Monitor kiểm tra khả năng cắt cảnh 01 trên khung hình đầu tiên. Nếu vùng không cắt được, menu chỉ rõ tệp và hướng dẫn chọn **4** để chỉnh. Người dùng vẫn có thể mở Dashboard hoặc ROI Studio. Bước kiểm tra giữ nguyên vùng đã lưu.

[SỐ LIỆU THỰC NGHIỆM: [kiểm tra cắt ROI](evidence/21_6_5_crop.json), TEST_BASELINE.md] Bộ chính đạt 581 ca. Trên bản sao, vùng toàn khung và vùng quá rộng sau thêm đệm đều bị chặn trước khi tạo thư mục demo. Vẽ lại và tải lại được vùng 5 đỉnh trong ROI Studio. Monitor chạy thành công, 4 hồ sơ và 12 ảnh khớp mã băm.

## Mục 21.6.4 · Đã sửa A04 trên máy

[ĐÃ XÁC MINH TRONG CODE: src/evaluation/evaluate_videos.py:244-260,340-350,732-750, src/evaluation/benchmark.py:249-266,326-333] Quy tắc `observed_only_v1` loại hộp tạm trước khi tính thống kê và ghép nhãn. Benchmark tách riêng hộp tạm thỏa điều kiện không gian. Không thay đổi tracker, bộ xác nhận hay trọng số.

[SỐ LIỆU THỰC NGHIỆM: [đối chiếu 21.6.4](evidence/21_6_4_observations.json), TEST_BASELINE.md] Bộ chính đạt 575 ca. Ba clip mô phỏng có nhãn cho 1.417 lượt quan sát và 112 hộp tạm. Không đổi kết luận trên 18 dòng chấm. F1 theo cảnh báo đối tượng vẫn là 89,66%.

## Mục 21.6.3 · Đã sửa A03 trên máy

[ĐÃ XÁC MINH TRONG CODE: src/evidence/recorder.py:21-41,56-68, src/database/db.py:87-94,142-143,171-187,256-301,343-390] Bộ ghi lấy kích thước từ khung hình gốc. Khi mở SQLite, ứng dụng tự bổ sung hai cột `frame_width` và `frame_height` nếu thiếu. Hộp cũ được quy đổi trong truy vấn, giữ nguyên tọa độ trên ảnh đã lưu. Cả bước kiểm tra trước khi mã hóa JPEG lẫn bước kiểm tra lại trong giao dịch đều dùng cùng phép so.

[SỐ LIỆU THỰC NGHIỆM: TEST_BASELINE.md, evidence/21_6_3_resolution.json] Bộ chính đạt 571 ca. Mô phỏng hai biển cạnh nhau, ba lần đổi độ phân giải cho hai hồ sơ và sáu lượt chặn trùng. [Chi tiết từng lượt](evidence/21_6_3_resolution.json) · [Bốn chế độ](evidence/21_6_3_modes.json).

[GIỚI HẠN PHẠM VI ĐỒ ÁN] Cần giữ nguyên camera và trường nhìn. Phiên bản này không tự sửa hồ sơ trùng đã tồn tại. Không suy đoán kích thước từ tệp cũ. Hàng thiếu kích thước vẫn dùng so khớp pixel, có thể bỏ sót trùng hoặc gộp nhầm khi độ phân giải thay đổi. Cơ chế ép lưu lại vẫn cho phép tạo hồ sơ mới.

## Mục 21.6.2 · Đã sửa A02 trên máy

[ĐÃ XÁC MINH TRONG CODE: src/roi/storage.py:23-44,106-133, src/roi_drawer.py:198-201, src/dashboard/web_app.py:3825-3830,4985-4992] Web và OpenCV dùng chung khóa theo tệp. Sau khi lấy khóa, hệ thống đọc lại mã băm của phiên bản người dùng đã mở. Nếu phiên khác đã lưu, Web trả 409 và OpenCV báo xung đột. Mở lại video để xem vùng hiện tại trước khi chỉnh tiếp. Các thao tác chấm đỉnh, hoàn tác và vẽ nhiều vùng giữ nguyên.

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/roi_audit.py:33-55,74-78] Đối soát dùng cùng khóa với lần lưu. Dashboard mở sau không thể xóa nhầm ý định của phiên đang ghi. Mỗi ROI có một tệp ẩn dạng `.tên-tệp.roi.lock` cạnh tệp JSON. SQLite giữ khóa trên kết nối, đóng kết nối sẽ nhả khóa. Để nguyên tệp này kể cả khi không có người chỉnh. Thời gian chờ khóa tối đa được cấu hình là 5 giây. Nếu tiến trình dừng đột ngột trước khi thay JSON, lần lưu hợp lệ kế tiếp dọn tệp `.roi.pending.tmp` của đúng ROI đó.

[SỐ LIỆU THỰC NGHIỆM: TEST_BASELINE.md, evidence/21_6_2_concurrent.json] Kiểm tra hai máy chủ cục bộ đồng thời, 12/12 lượt có đúng một lần ghi và một xung đột. [Chi tiết từng lượt](evidence/21_6_2_concurrent.json) · [Bốn chế độ](evidence/21_6_2_modes.json).

[GIỚI HẠN PHẠM VI ĐỒ ÁN] Đã thử trên Windows với ổ cục bộ. Chưa đo trên Linux ARM64, chia sẻ mạng hay mất điện vật lý. Cơ chế chống ghi đè cần các bên cùng dùng bản mới và gửi phiên bản đã mở. Sửa JSON bằng trình soạn thảo ngoài không tham gia khóa.

## Mục 21.6.1 · Đã sửa A01 trên máy

[ĐÃ XÁC MINH TRONG CODE: src/database/db.py:209-222, src/roi/storage.py:84-110, src/dashboard/roi_audit.py:20-108] Dashboard ghi ý định lưu vào bảng SQLite `roi_audit_pending` trước khi thay tệp. Mỗi lần lưu có mã riêng, gắn với nguồn và hai phiên bản SHA-256. Nếu không ghi được ý định, giữ nguyên vùng cũ. Sau khi thay tệp, ghi nhật ký và xóa ý định trong cùng giao dịch.

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/web_app.py:2545-2555,2847-2855,3791-3796,3825-3836,4985-4992,5069] HTTP 200 khi hoàn tất. HTTP 202 kèm phiên bản mới nếu đã lưu vùng và còn chờ ghi nhật ký. Khi thấy cảnh báo, chọn lại video sau khi SQLite hoạt động hoặc khởi động lại Dashboard với cùng DB. Không gửi lại thay đổi cũ. Khi đối soát chưa xong, nút lưu bị khóa và yêu cầu ghi tiếp với phiên bản hiện hành nhận 503. Phiên bản cũ vẫn nhận 409.

[ĐÃ XÁC MINH TRONG CODE: src/dashboard/roi_audit.py:20-57] Khi khôi phục, nếu tệp khớp bản mới thì ghi một `ROI_SAVE`. Nếu tệp vẫn ở bản cũ thì bỏ ý định chưa thực hiện. Nếu tệp khác cả hai, ghi `ROI_SAVE_UNVERIFIED` để kiểm tra. Quá trình này chỉ đọc tệp ROI.

[SỐ LIỆU THỰC NGHIỆM: TEST_BASELINE.md, evidence/21_6_1_modes.json] 549 ca chính đạt khi kết thúc 21.6.1, trong đó có 5 ca mới. Bốn chế độ chạy được trên bản sao.

[GIỚI HẠN PHẠM VI ĐỒ ÁN] Cơ chế đối soát áp dụng cho lần lưu qua Dashboard từ 21.6.1, không khôi phục nhật ký đã thiếu trước đó.
