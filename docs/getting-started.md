# Cài và cập nhật

Cần Git, Python 3.11 trở lên và trợ lý được liệt kê cho hệ điều hành. CLI của Lab dùng thư viện chuẩn Python. Xem [danh mục skill](../t3/README.md) và [manifest Lab](../lab/config/lab-capabilities.json) để chọn lệnh.

## Windows

Dùng PowerShell 5.1 trở lên. Bộ cài đăng ký skill cho Codex và Claude Code.

```powershell
git clone https://github.com/tuantt-lab/t3-game-art-lab.git
cd t3-game-art-lab
.\setup.ps1
.\setup.ps1 -Apply
.\setup.ps1 -Check
.\t3lab doctor
```

Dùng [bộ cài T3](../t3/docs/portability.md) khi chỉ cần bản chép skill cho Codex.

## macOS (Claude Code)

```sh
git clone https://github.com/tuantt-lab/t3-game-art-lab.git
cd t3-game-art-lab
./setup.sh
./setup.sh --apply
./setup.sh --check
./t3lab.sh doctor
```

Dùng `--host both` để đăng ký thêm hai skill điều hướng `t3-lab` và `t3-work-assistant` cho Codex.

## Linux

Chạy `python3 scripts/t3lab.py doctor` để kiểm CLI và [cài con trỏ trực tiếp](../lab/docs/installation.md) nếu cần dùng Claude Code.

## Cập nhật

Chạy `git pull --ff-only` rồi chạy lại lệnh cài với `-Apply` hoặc `--apply`. Mở phiên trợ lý mới để tải danh mục đã cập nhật. Nếu đã chuyển checkout sang đường dẫn khác, thêm `-Rebind` hoặc `--rebind`. Xem biên nhận khi bộ cài báo xung đột với file đã sửa tại máy.

## Câu hỏi thường gặp

**Chạy lệnh xem trước có cài skill không?** `setup.ps1` hoặc `setup.sh` chạy không đối số chỉ hiện thay đổi dự kiến. Thêm `-Apply` hoặc `--apply` để cài, rồi mở phiên trợ lý mới.

**Codex và Claude Code nhận những gì?** Trên Windows, Codex nhận bản chép các skill T3 và cả hai host nhận con trỏ điều hướng. Claude Code nhận thêm con trỏ theo từng skill. Trên macOS, mặc định chỉ cài cho Claude Code. Chọn `--host both` để cài thêm các con trỏ điều hướng cho Codex.

**Thử cài ở đâu?** Trên Windows dùng `-TargetHome <thư-mục-tuyệt-đối>`, trên macOS dùng `--home <thư-mục-tuyệt-đối>`. Chọn thư mục thử riêng ngoài checkout. Dùng cùng đường dẫn khi chạy xem trước, cài và kiểm.

## Xử lý lỗi cài đặt

| Dấu hiệu | Cách kiểm và xử lý |
| --- | --- |
| Báo thiếu Python hoặc phiên bản quá cũ | Chạy `python --version` trên Windows hoặc `python3 --version` trên macOS. Trỏ tới Python 3.11 trở lên bằng `-Python <đường-dẫn>` hoặc `--python <đường-dẫn>` nếu máy có nhiều bản. |
| Windows báo không được chạy script | Chạy `powershell -ExecutionPolicy Bypass -File .\setup.ps1`, thêm `-Apply` để cài. Cách này chỉ áp dụng cho lệnh đó, không đổi cài đặt của máy. |
| Không tìm thấy lệnh `t3lab` | Mở shell tại thư mục gốc. Chạy `.\t3lab.cmd doctor` trên Windows, `./t3lab.sh doctor` trên macOS hoặc `python3 scripts/t3lab.py doctor` trên Linux. |
| Lệnh kiểm báo nguồn hoặc đường dẫn đã đổi | Chạy lại lệnh xem trước với `-Rebind` hoặc `--rebind` từ checkout mới, rồi áp dụng với cờ tương ứng. Chạy lệnh kiểm và mở lại phiên trợ lý. |
| Báo xung đột với file đã sửa tại máy | Xem đúng file được nêu và biên nhận. Lưu riêng phần chỉnh sửa cần giữ trước khi xử lý xung đột, rồi xem trước lại. [Biên nhận Lab](../lab/docs/installation.md) · [Biên nhận Codex](../t3/docs/portability.md) |
| Cài thành công nhưng phiên đang mở chưa thấy skill | Mở phiên mới của đúng host. `-Check` trên Windows kiểm các đăng ký Lab và con trỏ. Với bản chép skill Codex, kiểm thư mục `~/.agents/skills/` và biên nhận T3. |

## Gỡ đăng ký Lab

```sh
python lab/tools/host_setup.py uninstall --host both
```

Lệnh gỡ các đăng ký do bộ cài Lab quản lý. Bản chép T3 cho Codex trên Windows dùng [biên nhận riêng](../t3/docs/portability.md).
