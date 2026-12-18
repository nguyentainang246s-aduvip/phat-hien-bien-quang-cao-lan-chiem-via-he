# Kiểm kê skill cho mục 21.5

[SỐ LIỆU THỰC NGHIỆM: kiểm kê thư mục và Git blob trong phiên 21.5] Đã cài ba skill ở cấp tài khoản trong `%USERPROFILE%\.codex\skills` bằng trình cài Codex từ [obra/superpowers tại phiên bản cố định](https://github.com/obra/superpowers/tree/522986dabe61efd8bee711a6ffe30df679cf6195/skills). Có thể dùng từ lượt tiếp theo. Không đưa skill vào mã ứng dụng hoặc bộ cài Pi.

| Skill | Việc phù hợp | Git blob của SKILL.md |
|---|---|---|
| [systematic-debugging](https://github.com/obra/superpowers/tree/522986dabe61efd8bee711a6ffe30df679cf6195/skills/systematic-debugging) | Tái hiện, tìm nguyên nhân trước khi sửa | `49ac00f03e8d6cd4e5bcc231baab562530e0841d` |
| [test-driven-development](https://github.com/obra/superpowers/tree/522986dabe61efd8bee711a6ffe30df679cf6195/skills/test-driven-development) | Viết ca hồi quy cho từng lỗi | `46838cc9e893c06259e3bdad0fc2425b36242f15` |
| [verification-before-completion](https://github.com/obra/superpowers/tree/522986dabe61efd8bee711a6ffe30df679cf6195/skills/verification-before-completion) | Đối chiếu đầu ra mới trước khi báo hoàn tất | `7d45333cc4a49c57a80df6c1fe2fa777a207afbc` |

[SỐ LIỆU THỰC NGHIỆM: kiểm kê Git blob 21.5] Kiểm tra cây tệp và nội dung hướng dẫn trước cài, tải theo commit `522986dabe61efd8bee711a6ffe30df679cf6195`. Đối chiếu 9/9 tệp bằng `git hash-object --no-filters` với blob nguồn. Không chạy script phụ đi kèm. Việc khớp nội dung chỉ xác nhận đúng bản tải.

## Các công cụ đã có và lựa chọn trong phiên

- [SỐ LIỆU THỰC NGHIỆM: thư mục .agents/skills] Có 14 skill ở dự án. Nhóm YOLO gồm `yolo`, `yolo-datasets`, `yolo-export`, `yolo-inference`, `yolo-models`, `yolo-training`, `yolo-tuning`. Nhóm còn lại gồm `academic-paper`, `academic-paper-reviewer`, `academic-pipeline`, `deep-research`, `docx`, `gia-su-34-ngay-datn`, `sr-screener`.
- [SỐ LIỆU THỰC NGHIỆM: phiên 21.5] Đã dùng hướng dẫn `skill-installer`, `plugin-management`, `yolo-inference` và `yolo-datasets`. Đã cân nhắc [OpenAI Skills](https://github.com/openai/skills), [GitHub Awesome Copilot](https://github.com/github/awesome-copilot), [Anthropic Skills](https://github.com/anthropics/skills) và [Ultralytics](https://github.com/ultralytics/ultralytics). Không cài lại bộ YOLO hoặc thêm trình duyệt vì có sẵn môi trường chạy thử.
- [GIỚI HẠN PHẠM VI ĐỒ ÁN] Ba skill trên được tải từ GitHub, phục vụ quy trình kỹ thuật. Chưa cài `gh-address-comments` hoặc `gh-fix-ci`. Trong môi trường kiểm tra không tìm thấy `gh` trên PATH, dự án không có workflow GitHub Actions được theo dõi và phiên này không xử lý bình luận PR. Git CLI đã đủ để đẩy và kiểm tra mục 21.4.
