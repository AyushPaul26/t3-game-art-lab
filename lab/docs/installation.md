# Cài và kiểm Lab

Chạy [bộ cài ở thư mục gốc](../../docs/getting-started.md) khi dùng T3 và Lab cùng nhau. Mỗi bản cài tạo skill `t3-lab` trỏ đến nguồn Lab. Nếu truyền nguồn T3, bộ cài đăng ký thêm `t3-work-assistant` và các con trỏ skill cho Claude Code.

## Đăng ký trực tiếp

Các lệnh sau chạy từ thư mục `lab/`. Thay `<T3>` bằng đường dẫn nguồn T3 tuyệt đối.

```powershell
python tools/host_setup.py plan --host both --t3-source '<T3>'
python tools/host_setup.py apply --host both --t3-source '<T3>'
python tools/host_setup.py check --host both
```

Dùng `--home` với thư mục thử tuyệt đối và `--python` với interpreter cần đăng ký. Với Claude Code, bộ cài cập nhật một khối có đánh dấu trong `~/.claude/CLAUDE.md`. Biên nhận nằm ở `~/.animation-vfx-lab/host-install/receipt.json`. Nếu nguồn đã chuyển sang đường dẫn mới, chỉ định `--rebind`. Chạy `uninstall --host claude` hoặc `uninstall --host codex` để gỡ đăng ký đã chọn.

`check` báo lỗi khi file được quản lý hoặc metadata đăng ký bị lệch. Sửa nội dung tài liệu được đọc trực tiếp có thể chỉ tạo thông báo. `apply` kiểm quyền sở hữu theo biên nhận trước khi ghi.

## Chọn công cụ và dependency

Dùng `t3lab list` và `t3lab run <tên> --help`. Xem [manifest](../config/lab-capabilities.json) để chọn nhóm công cụ. Có thể kiểm riêng nhóm animation.

```powershell
python tools/doctor.py --require animation
```

Khi gọi trực tiếp script Lab trên Windows, đặt `$env:PYTHONUTF8 = '1'` trước khi chạy. Wrapper `t3lab` đã bật UTF-8. Nếu tiến trình báo lỗi mã hóa, kiểm tra output trên đĩa trước khi thử lại.

[Trang lệnh Lab](../README.md) · [Cài đặt](../../docs/getting-started.md)
