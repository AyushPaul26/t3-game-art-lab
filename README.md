# Game Art Lab

[![CI](https://github.com/tuantt-lab/t3-game-art-lab/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/tuantt-lab/t3-game-art-lab/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg?logo=python&logoColor=white)](docs/getting-started.md)

[English](README.en.md) · **Tiếng Việt**

![Game Art Lab](docs/assets/banner.svg)

**Bộ skill cho Codex và Claude Code về game art 2D (Spine, Photoshop, After Effects, Unity), kèm công cụ Python đọc timeline Spine.**

## Đây là gì, dành cho ai

Trợ lý lập trình viết code tốt nhưng thường thiếu quy trình của artist: chọn alpha mode nào, kiểm mix và event ở đâu, xuất chuỗi PNG ra sao. Game Art Lab đưa các bước đó vào những file Markdown ngắn mà trợ lý tự nạp khi gặp đúng việc.

- **Artist và technical artist** dùng Codex hoặc Claude Code để chuẩn bị, xuất và tích hợp asset.
- **Lập trình viên game** nhận asset 2D, Spine hoặc VFX vào Unity.
- **Người viết skill** cần một ví dụ có manifest, bộ cài và test.

Các skill là hướng dẫn, không điều khiển Spine, Photoshop, After Effects hay Unity thay bạn. Phần lớn skill viết bằng tiếng Anh, tài liệu của repo viết bằng tiếng Việt.

## Tính năng

**16 skill theo công việc** ([danh mục đầy đủ](t3/README.md))

| Mảng | Nội dung |
| --- | --- |
| Spine trong Unity | Chọn runtime và renderer, nhập skeleton, kiểm mix, event và skin. [Skill](t3/.agents/skills/t3-spine-unity-runtime/SKILL.md) |
| Unity animation | Animator, Blend Tree, Timeline, Animation Events, tween UI, đo hiệu năng mobile. [Skill](t3/.agents/skills/t3-unity-animation/SKILL.md) |
| Unity VFX | Particle, vật liệu, thứ tự hiển thị, atlas, overdraw. [Skill](t3/.agents/skills/t3-unity-vfx-shaders/SKILL.md) |
| Art 2D và Photoshop | Đặt tên layer, cắt sprite, đóng atlas, kiểm màu và alpha, xuất theo lô. [Art 2D](t3/.agents/skills/t3-2d-art-prep/SKILL.md) · [Photoshop](t3/.agents/skills/t3-photoshop-assets/SKILL.md) |
| After Effects | Expression, Render Queue, chuỗi PNG có alpha, script. [Cơ bản](t3/.agents/skills/t3-after-effects-basics/SKILL.md) · [Scripting](t3/.agents/skills/t3-after-effects-scripting/SKILL.md) |
| Nền tảng và quy trình | Timing và easing, texture mobile, Git LFS, bàn giao giữa ứng dụng, tiết kiệm token. [Danh mục](t3/README.md) |

**Công cụ Python**, chỉ dùng thư viện chuẩn:

- [`motion-study`](lab/tools/motion-study/README.md) tóm tắt một clip từ JSON export của Spine: thời lượng, nhịp key, thứ tự xương bắt đầu, loại curve.
- [`refs`](lab/refs/README.md) tra thư viện tham khảo theo danh mục và kiểm file bằng SHA-256.
- [`animation-authoring`](lab/tools/animation-authoring/README.md) là các hàm tạo pose track và curve Bézier cho Spine 4.2.

**Bộ cài** xem trước mọi thay đổi, ghi biên nhận, và dừng thay vì ghi đè file bạn đã sửa.

## Bắt đầu nhanh

Cần Git và Python 3.11 trở lên. Thử ngay, chưa cài gì vào máy:

```sh
git clone https://github.com/tuantt-lab/t3-game-art-lab.git
cd t3-game-art-lab
python scripts/t3lab.py run motion-study/study digest examples/spine-tilt.json --anim tilt
```

Kết quả (rút gọn) cho biết clip dài 30 frame, có một xương chuyển động:

```json
"tilt": {
  "durationFrames": 30.0,
  "keys": 3,
  "movingBones": 1,
  "order": [{ "bone": "pointer", "onsetFrame": 0.0 }]
}
```

Trên macOS và Linux, dùng `python3` nếu máy không có lệnh `python`. [Thêm ví dụ](examples/README.md)

### Cài skill cho trợ lý

Windows, cho Codex và Claude Code:

```powershell
.\setup.ps1          # xem trước, không ghi gì
.\setup.ps1 -Apply   # cài
.\t3lab doctor       # kiểm
```

macOS, cho Claude Code:

```sh
./setup.sh
./setup.sh --apply
./t3lab.sh doctor
```

Mở phiên trợ lý mới để thấy skill. Muốn thử trong thư mục riêng, thêm `-TargetHome <thư-mục>` (Windows) hoặc `--home <thư-mục>` (macOS). Cập nhật, gỡ cài, Linux và lỗi thường gặp có trong [hướng dẫn cài đặt](docs/getting-started.md).

## Cấu trúc repo

```text
t3/         Skill và tài liệu tham khảo (Markdown), bộ cài cho Codex
lab/        Công cụ Python: đọc timeline Spine, danh mục tài nguyên, bộ cài host
examples/   Dữ liệu tổng hợp và lệnh chạy thử
docs/       Cài đặt, kiến trúc, hướng dẫn đóng góp
scripts/    CLI t3lab, kiểm link và vệ sinh repo, chạy test
setup.ps1   Bộ cài cho Windows
setup.sh    Bộ cài cho macOS
```

## Tài liệu

- [Mục lục tài liệu](docs/README.md)
- [Cài và cập nhật](docs/getting-started.md)
- [Kiến trúc](docs/architecture.md)
- [Tối ưu token cho agent](docs/token-efficiency.md)
- [Nhật ký thay đổi](CHANGELOG.md)

## Đóng góp

Rất hoan nghênh báo lỗi, đề xuất và pull request, bằng tiếng Việt hoặc tiếng Anh. Nhiều phần không cần Spine, Photoshop hay Unity. Xem [hướng dẫn đóng góp](CONTRIBUTING.md), [quy tắc ứng xử](CODE_OF_CONDUCT.md) và [cách báo lỗi bảo mật](SECURITY.md).

## Giấy phép

[MIT](LICENSE). Spine, Photoshop, After Effects và Unity là sản phẩm của chủ sở hữu tương ứng, có giấy phép riêng và không đi kèm repo này.
