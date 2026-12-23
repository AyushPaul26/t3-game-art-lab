# Cấu trúc T3

- `.agents/skills/` chứa hướng dẫn theo công việc và tài nguyên đi kèm.
- [Manifest](../t3-manifest.json) khai báo tập file phân phối. [Danh mục](../README.md) liệt kê skill theo mục đích sử dụng.
- `scripts/` chứa bộ cài, validator và test. `templates/` chứa nội dung do bộ cài quản lý.

Codex trên Windows dùng bản chép skill. Claude Code dùng con trỏ đến nguồn trong repo. Cả hai cách dùng biên nhận để nhận diện file do bộ cài quản lý. [Chi tiết nâng cấp](portability.md)
