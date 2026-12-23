# Cài T3 cho Codex trên Windows

Chạy lệnh từ thư mục `t3/` bằng PowerShell 5.1 trở lên. Lệnh đầu xem trước các thay đổi.

```powershell
.\scripts\install-user.ps1
.\scripts\install-user.ps1 -Apply -Upgrade
```

Hoặc dùng [bộ cài ở thư mục gốc](../../docs/getting-started.md) để cài T3 và Lab cùng lúc. Khi nâng cấp, bộ cài kiểm hash theo biên nhận, sao lưu file do nó quản lý và có thể gỡ những file đã rút khỏi gói. Backup có hậu tố `.backup-<timestamp>`. Nếu có xung đột, kiểm file đã sửa tay trước khi thử lại.

## Vị trí

- `~/.agents/skills/` chứa bản chép skill.
- `CODEX_HOME`, mặc định `~/.codex`, chứa đoạn chỉ dẫn có đánh dấu trong `AGENTS.md` và biên nhận `t3/installation.json`.
- `-TargetHome <đường-dẫn-tuyệt-đối>` dùng cả hai vị trí bên trong một thư mục thử. Giữ thư mục này tách khỏi nguồn T3.

Biên nhận ghi phiên bản, đường dẫn nguồn và hash. Đoạn chỉ dẫn quản lý được thay riêng, văn bản ngoài dấu mốc được giữ. Sau khi cài, mở phiên mới để kiểm danh sách skill.

Nếu gặp lỗi ghi, xem đường dẫn được báo và bản backup trước khi phục hồi. Trên macOS, dùng [bộ cài Claude Code](../../docs/getting-started.md#macos-claude-code).
