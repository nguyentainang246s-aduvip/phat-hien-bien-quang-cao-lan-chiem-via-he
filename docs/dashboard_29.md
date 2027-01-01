# Dashboard 29 · Giám sát biển hiệu trên vỉa hè

Bản giao diện trên nhánh `feature/dashboard-29` bắt đầu từ `v15-defense-28` (860196d). Hai bản có bộ mã băm riêng. Bản này dùng [dashboard_29.sha256](dashboard_29.sha256) cho 24 tệp. Thẻ 28 và kết quả đã công bố vẫn dùng bộ đối chiếu cũ.

## Chạy thử trong 3 phút

1. Mở `CHAY_DEMO.cmd` sau khi cài môi trường theo README. Chọn **6** để tạo phiên bảo vệ với cơ sở dữ liệu và thư mục ảnh riêng. Mục **2** dùng lại hồ sơ demo và cấu hình cắt ROI. Mục **4** mở ngay trình vẽ vùng.
2. Chọn **Chỉ xem** nếu muốn phát thử mà không tạo hồ sơ. Đăng nhập quản trị để thêm MP4 và lưu ROI. Chọn tệp trong danh sách rồi bấm **Thiết lập ROI**. Chấm ít nhất ba đỉnh, chốt vùng rồi lưu. Nếu chỉ xem vùng có sẵn, bấm **← Trình phát** để trở về. Tệp trùng nội dung có thể dùng chung ROI theo SHA-256.
3. Chọn **Video gốc** để xem, tua và tạm dừng. Chọn **Lớp phủ AI** để theo dõi biển. Kiểm tra **Lưu hồ sơ** trước khi bấm **Phát**. Khi đăng nhập, lựa chọn này mặc định bật. Muốn thay đổi, dừng phiên trước. Đăng nhập khi đang xem AI sẽ dừng phiên chỉ xem. Khi chuyển trang, trình phát cũng dừng.
4. Đọc hai số bên trái theo khung đang quan sát. Hai số bên phải đếm cảnh báo và hồ sơ mới trong phiên. Một cảnh báo có thể bị chặn trùng hoặc không lưu. Dấu gạch ngang ở ô hồ sơ khi chỉ xem có nghĩa là tắt ghi. Video AI qua MJPEG chỉ có dừng và phát lại từ đầu.
5. Mở **Hồ sơ**. Lọc theo ngày, trạng thái, tìm theo mã hoặc chọn nguồn trong danh sách đã tải (tối đa 300). Nhấn **Chi tiết và minh chứng** để xem thông số, so sánh ảnh và kiểm tra SHA-256. Cán bộ và đội trưởng có quyền duyệt, bác bỏ và đánh dấu đã xử lý. Chỉ đội trưởng được mở lại. Quyết định vẫn do người duyệt thực hiện.
6. **Quản trị** chỉ hiện với quản trị viên và đội trưởng. Quản trị viên quản lý tài khoản và xem nhật ký, không được duyệt hồ sơ. Đội trưởng chỉ xem nhật ký tại đây.

## Nghiên cứu trên PC

Giữ nguyên địa chỉ và cổng do chương trình cấp, thay phần sau cổng bằng `/?tab=research`. Chọn **Xem GT14 đã chốt** để đọc vết lưu. Quản trị viên hoặc đội trưởng có thể chọn **Chạy đánh giá** nếu máy có đầy đủ video GT14. Kết quả từng đối tượng nằm trong phần có thể mở rộng. Tùy chỉnh trình phát thử nghiệm nằm bên dưới, gồm kích thước, độ nhạy, bỏ khung, cắt hoặc xác minh ROI và ghi nhận lại vòng đầu. Thay đổi các mục này chỉ tác động đến trình phát thử nghiệm. Đường dẫn riêng không phải biện pháp phân quyền. Các API cũ vẫn tương thích.

## Đối chiếu với PA2

- Chương 3 giữ nguyên kiến trúc, vai trò, thuật toán và mô hình dữ liệu. Trong mô tả giao diện, gom thao tác video và ROI vào Giám sát. Tách nghiệp vụ xét duyệt khỏi trang Quản trị. Kiểm tra lại tên trang trên sơ đồ nếu có ghi trực tiếp.
- Mục 4.5 có thể trình bày gọn thành ba tiểu mục Giám sát và ROI, Hồ sơ và minh chứng, Quản trị và nhật ký. Đặt ảnh đăng nhập ở đoạn dẫn. Lấy ảnh mới thay cho các hình chứa thanh điều hướng cũ. Đặt GT14 ở phần công cụ thực nghiệm.
- Mục 5.6 giữ TC01–TC18. TC04 đi qua Giám sát, TC09 dùng **Ghi nhận lại** ở trang nghiên cứu, TC16–TC18 dùng nguồn GT14. Thêm kiểm tra tắt lưu và chuyển phiên ở phần mô tả. Cập nhật hình, số hiệu và tham chiếu sau khi dàn trang. Không gán kết quả đo Pi 4 cũ cho lần kiểm tra Dashboard trên PC này.
- Phụ lục hướng dẫn chạy nên ghi rõ mục 6 tạo hồ sơ riêng. Nếu vẫn nộp bản 28, dùng hướng dẫn và ảnh của bản đó.

## Kiểm chứng

Trên PC dùng `python -m pytest -q` và `python scripts/check_gt14.py --rerun` với đủ dữ liệu cục bộ. Bộ đối chiếu dưới đây liệt kê hàm kiểm thử chính, có ca được tham số hóa. Các hàm nằm trong thư mục `tests`. Đây là kiểm thử tự động theo nội dung PA2, không phải 18 lượt thao tác tay độc lập.

| Mã | Tình huống | Kiểm thử chính |
|---|---|---|
| TC01 | Thu hồi phiên khi khóa tài khoản | `test_dashboard_review.py::test_lock_revokes_all_sessions_even_after_unlock` |
| TC02 | Quyền chuyển trạng thái hồ sơ | `test_dashboard_review.py::test_api_respects_review_workflow` |
| TC03 | Quyền đánh giá và chế độ sai | `test_dashboard_review.py::test_eval_rejects_unknown_modes_and_keeps_rbac` |
| TC04 | Tải MP4, đọc, vẽ và tránh ghi đè | `test_video_upload.py::test_upload_list_play_draw_and_keep_original` |
| TC05 | Từ chối tệp lỗi, quá dung lượng | `test_video_upload.py::test_reject_invalid_files_and_clean_up` |
| TC06 | Quyền lưu, hình học và xung đột ROI | `test_roi_source.py::test_post_permissions_audit_conflict_and_frame_digest` |
| TC07 | Đổi nội dung video cùng tên | `test_roi_source.py::test_replaced_file_cannot_reuse_previous_roi_or_stale_tab` |
| TC08 | Loại hộp dự đoán khỏi hiển thị | `test_stream_lifecycle.py::test_web_hides_predicted_boxes_chips_and_concurrent_count` |
| TC09 | Chỉ ghi nhận lại ở vòng đầu | `test_stream_lifecycle.py::test_manual_save_is_consumed_before_automatic_replay` |
| TC10 | Ảnh tham chiếu rõ tách khỏi ảnh xác nhận | `test_evidence_delivery.py::test_clear_reference_is_separate_from_the_confirmation_and_hashed` |
| TC11 | Bổ sung minh chứng khi hai luồng cùng ghi | `test_evidence_delivery.py::test_two_writers_replace_missing_evidence_once` |
| TC12 | Thiếu ảnh gốc khi đóng hồ sơ | `test_dashboard_review.py::test_cannot_close_confirmed_case_after_losing_raw_photo` |
| TC13 | Chặn quyết định từ thẻ cũ | `test_dashboard_review.py::test_old_browser_tab_does_not_replace_decision_or_add_audit` |
| TC14 | Hai người cùng duyệt | `test_dashboard_review.py::test_two_reviewers_commit_only_one_decision_and_one_log` |
| TC15 | Phiên bảo vệ tách biệt | `test_defense_v15.py::test_defense_launch_is_fresh_and_uses_gt14` |
| TC16 | Chấm lại vết GT14 | `test_defense_v15.py::test_published_gt14_is_scored_from_traces` |
| TC17 | Thiếu video GT14 | `test_defense_v15.py::test_gt14_rejects_missing_video_instead_of_scoring_partial` |
| TC18 | Phân biệt kết quả phiên và bản đã chốt | `test_defense_v15.py::test_web_keeps_reference_separate_from_latest` |

### Kết quả trên máy kiểm tra

- Kiểm thử trên Windows, Python 3.12.16, Edge chạy tự động và ONNX Runtime trên CPU. Kiểm tra đầu vào demo riêng với Python 3.12.10. Bộ kiểm thử đạt 913 ca và 4 kiểm thử con. Chạy riêng 18 hàm trên có 23 ca đạt sau khi mở rộng tham số.
- Cùng cấu hình toàn khung, 640 px, bỏ 11 khung và xác minh ROI, phần HTML trả về của trang chính giảm từ 218.642 xuống 159.777 byte UTF-8 trước nén. Mức giảm 26,9% chỉ tính HTML gồm mã nhúng, chưa tính luồng video, chưa đo tốc độ trên Pi 4.
- Bảy video tình huống chạy đến đầu vòng phát thứ hai trong cơ sở dữ liệu tạm. Ghi nhận 15 cảnh báo và 15 hồ sơ mới ở các thời điểm lấy mẫu. Đây là kiểm tra luồng xử lý, không suy ra Precision hay Recall từ số đếm này.
- Suy luận lại GT14 toàn khung cho 63 TP, 4 FP, 13 FN, 11 TN. Precision 94,03%, Recall 82,89%, F1 88,11%, khớp vết đã lưu. Cấu hình cắt ROI có 10 TN và cùng TP, FP, FN. Hai cấu hình khác nhau ở TN, cần ghi đúng cấu hình khi trích số liệu.
