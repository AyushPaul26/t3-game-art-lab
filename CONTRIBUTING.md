# Đóng góp cho Game Art Lab

[English](CONTRIBUTING.en.md) · **Tiếng Việt**

Cảm ơn bạn đã quan tâm. Issue, pull request và trao đổi có thể viết bằng tiếng Việt hoặc tiếng Anh. Khi tham gia, bạn đồng ý với [quy tắc ứng xử](CODE_OF_CONDUCT.md).

## Bạn có thể góp gì

| Có gì trong máy | Phần phù hợp |
| --- | --- |
| Chỉ có trình duyệt | Báo lỗi, đề xuất, sửa lỗi chữ, bản dịch, link hỏng |
| Git và Python 3.11 trở lên | Công cụ trong `lab/tools/`, CLI trong `scripts/`, test, fixture tổng hợp, bộ cài |
| Codex hoặc Claude Code | Thử một skill trên việc thật, báo chỗ hướng dẫn thiếu hoặc sai |
| Spine, Photoshop, After Effects hoặc Unity | Kiểm các bước trong skill với đúng phiên bản ứng dụng, bổ sung điều đã kiểm được |

Test không cần ứng dụng đồ họa hay Unity. Xem [lộ trình](ROADMAP.md) để chọn việc. Với thay đổi lớn, mở issue trao đổi trước để khỏi làm lại.

## Cài môi trường

1. Fork repo trên GitHub rồi clone bản fork của bạn.

   ```sh
   git clone https://github.com/<tài-khoản>/t3-game-art-lab.git
   cd t3-game-art-lab
   git switch -c fix/mo-ta-ngan
   ```

2. Kiểm máy. Công cụ và test chỉ dùng thư viện chuẩn Python nên không cần cài thêm gói.

   ```sh
   python scripts/t3lab.py doctor
   ```

Trên macOS và Linux, dùng `python3` nếu máy không có lệnh `python`. Không cần chạy bộ cài để sửa repo. Khi đổi bộ cài, thử trong một thư mục trống bằng `-TargetHome <thư-mục-tuyệt-đối>` (Windows) hoặc `--home <thư-mục-tuyệt-đối>` (macOS).

## Kiểm thay đổi

```sh
python scripts/t3lab.py check
python scripts/run_tests.py all --jobs 4
```

`check` kiểm link tương đối, file không nên vào Git và test của CLI. `run_tests.py` chạy test của T3 và Lab. Chạy riêng một nhóm bằng `--filter`:

```sh
python scripts/run_tests.py lab --filter review-loop
```

Test dựng video và test đối chiếu Spine Runtime tự bỏ qua, có ghi lý do, khi máy thiếu công cụ. Muốn chạy chúng, xem [cần chuẩn bị](lab/tools/spine-preview/README.md#cần-chuẩn-bị).

Test bộ cài PowerShell chỉ chạy trên Windows. CI chạy lại các lệnh này trên Linux và Windows, thêm macOS khi thay đổi chạm mã, và kiểm lỗi Python bằng Ruff.

## Gửi pull request

1. Mỗi PR giải quyết một việc. Commit nhỏ, dòng đầu nói rõ thay đổi, ví dụ `Fix onset order for stepped keys` hoặc `Sửa thứ tự bắt đầu của key stepped`.
2. Ghi thay đổi người dùng nhìn thấy vào mục "Chưa phát hành" của [CHANGELOG.md](CHANGELOG.md).
3. Đẩy nhánh lên bản fork và mở PR vào `main`. Nêu lệnh đã chạy và phần chưa kiểm được.
4. Người bảo trì xem và merge. Với người đóng góp lần đầu, CI có thể chờ người bảo trì cho phép chạy.

## Quy ước

- **Skill:** đọc [quy ước đặt tên](t3/docs/skill-naming.md) và [chỉ dẫn T3](t3/AGENTS.md). Skill mới cần có trong `t3/t3-manifest.json` và [danh mục](t3/README.md). Viết skill bằng tiếng Anh, ghi rõ phiên bản ứng dụng và dẫn tài liệu chính thức.
- **Công cụ:** đọc [chỉ dẫn Lab](lab/AGENTS.md). Chỉ dùng thư viện chuẩn Python và thêm test cho hành vi mới. Git giữ nguyên byte trong `lab/`, vì vậy đừng để editor đổi ký tự xuống dòng ở đó.
- **README:** sửa cả `README.md` và `README.en.md` để hai bản cùng nội dung.
- **Dữ liệu:** dùng dữ liệu tổng hợp bạn tự tạo. Không đưa vào repo asset của dự án hay khách hàng, font, plugin, đường dẫn cá nhân, khóa hoặc token.
- **Trợ lý AI:** được dùng. Bạn chịu trách nhiệm đọc lại và chạy test. Xem [hướng dẫn cho trợ lý](docs/contributors/ai-contributor.md).

## Giấy phép

Khi gửi đóng góp, bạn xác nhận mình có quyền chia sẻ nội dung đó và đồng ý phát hành theo [giấy phép MIT](LICENSE) của repo. Nội dung của bên thứ ba phải nêu rõ nguồn và giấy phép trong PR.

Lỗi bảo mật thì không mở issue công khai có chi tiết. Xem [SECURITY.md](SECURITY.md).
