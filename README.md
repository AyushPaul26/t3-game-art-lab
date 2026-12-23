# Game Art Lab

[English](README.en.md) · [CI](https://github.com/tuantt-lab/game-art-lab/actions/workflows/ci.yml) · [macOS CI](https://github.com/tuantt-lab/game-art-lab/actions/workflows/mac.yml)

Game Art Lab tập hợp skill cho Codex và Claude Code về art 2D, animation, VFX và tích hợp Unity. Các hướng dẫn giúp chọn thiết lập, thực hiện một mẫu và kiểm kết quả ngay trong ứng dụng đích. Công cụ Lab đọc timeline Spine và kiểm danh mục tài nguyên chạy bằng Python.

## Năng lực

| Mảng | Công việc | Hướng dẫn |
| --- | --- | --- |
| Spine | Đọc timeline, nhập skeleton, phát clip, xử lý mix, event và skin trong Unity | [Spine runtime](t3/.agents/skills/t3-spine-unity-runtime/SKILL.md) · [Ví dụ timeline](examples/README.md#đọc-một-timeline-spine) |
| Unity animation | Animator Controller, Blend Tree, Timeline, Animation Events, tween UI và đo hiệu năng mobile | [Unity animation](t3/.agents/skills/t3-unity-animation/SKILL.md) |
| Unity VFX | Dựng particle, chọn vật liệu, kiểm sorting, atlas, overdraw và bộ nhớ | [Unity VFX và shader](t3/.agents/skills/t3-unity-vfx-shaders/SKILL.md) · [Ví dụ particle URP](t3/.agents/skills/t3-unity-vfx-shaders/references/particle-system-basics.md) |
| Photoshop và art 2D | Chuẩn bị layer, cắt sprite, đóng atlas, kiểm màu và alpha, xuất theo lô | [Chuẩn bị art 2D](t3/.agents/skills/t3-2d-art-prep/SKILL.md) · [Photoshop](t3/.agents/skills/t3-photoshop-assets/SKILL.md) |
| After Effects | Viết expression, thiết lập Render Queue và xuất chuỗi PNG | [After Effects cơ bản](t3/.agents/skills/t3-after-effects-basics/SKILL.md) · [Scripting](t3/.agents/skills/t3-after-effects-scripting/SKILL.md) |
| Quản lý dự án | Xác định nguồn, phiên bản, yêu cầu bàn giao và cách kiểm đầu ra | [Làm quen dự án](t3/.agents/skills/t3-project-onboarding/SKILL.md) · [Bàn giao giữa ứng dụng](t3/.agents/skills/t3-cross-app-handoff/SKILL.md) |
| Hiệu quả khi dùng AI | Chọn ngữ cảnh và model, kiểm prompt cache, gom việc định kỳ và bàn giao giữa phiên | [Tối ưu token](docs/token-efficiency.md) · [Skill quản lý token](t3/.agents/skills/t3-token-budget/SKILL.md) |

## Thử một ví dụ

Từ thư mục gốc repo, đọc clip Spine tổng hợp bằng Python 3.11 trở lên.

```sh
python scripts/t3lab.py run motion-study/study digest examples/spine-tilt.json --anim tilt
```

Xem thêm [kiểm danh mục bằng SHA-256 và thực hành fade trong After Effects](examples/README.md).

## Cài đặt

Cần Git, Python 3.11 trở lên và Codex hoặc Claude Code.

```powershell
git clone https://github.com/tuantt-lab/game-art-lab.git
cd game-art-lab
.\setup.ps1
.\setup.ps1 -Apply
.\t3lab doctor
```

Trên macOS, dùng `./setup.sh` để xem trước, `./setup.sh --apply` để cài cho Claude Code và `./t3lab.sh doctor` để kiểm. Xem [hướng dẫn cài đặt](docs/getting-started.md) và [xử lý lỗi](docs/getting-started.md#xử-lý-lỗi-cài-đặt).

## Kiến trúc

```mermaid
flowchart LR
    setup["Bộ cài"] --> host["Codex / Claude Code"]
    host --> skills["t3/ · Skill và tài liệu kỹ thuật"]
    host --> cli["t3lab · CLI Python"]
    cli --> lab["lab/ · Timeline và danh mục tài nguyên"]
    examples["examples/ · Dữ liệu và lệnh mẫu"] --> cli
```

Tra [mục lục tài liệu](docs/README.md), [danh mục skill](t3/README.md) hoặc [các lệnh Lab](lab/README.md). Dùng `t3lab list` để tìm lệnh và `t3lab run <tên> --help` để xem đối số. Trên Linux, gọi `python3 scripts/t3lab.py`.

## Cập nhật

Chạy `git pull --ff-only`, chạy lại lệnh cài của hệ điều hành rồi mở phiên trợ lý mới. Xem [changelog](CHANGELOG.md) và [hướng dẫn đóng góp](CONTRIBUTING.md).
