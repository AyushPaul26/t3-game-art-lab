# Kiến trúc

| Phần | Trách nhiệm |
| --- | --- |
| [T3](../t3/README.md) | Skill và tài nguyên hướng dẫn cho từng công việc |
| [Lab](../lab/README.md) | Công cụ dòng lệnh, cấu hình và hợp đồng định dạng |
| [CLI](../scripts/) | Tìm và chạy công cụ, kiểm repo và chạy test |
| [Ví dụ](../examples/README.md) | Mẫu đèn lồng, dữ liệu tổng hợp và lệnh chạy thử |

[Vòng soát](../lab/tools/review-loop/README.md) gắn dấu và file duyệt với SHA-256 của đúng file JSON. `compare` tính vị trí đỉnh theo từng frame nên phát hiện thay đổi dù key nằm ở xương khác.

Bộ cài đăng ký các skill trỏ vào nguồn trong repo. Codex trên Windows còn nhận một bản chép các skill T3 để tự chọn theo nội dung công việc. Biên nhận ghi hash của file bộ cài quản lý. Lệnh nâng cấp kiểm hash trước khi thay thế.

Asset nguồn, cấu hình máy và kết quả xuất nằm ngoài Git. Công cụ nhận đường dẫn đầu vào và đầu ra theo hướng dẫn của từng lệnh.

[Cài đặt và cập nhật](getting-started.md) · [Kiến trúc T3](../t3/docs/architecture.md) · [Cấu trúc Lab](../lab/docs/repo-structure.md)
