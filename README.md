# Game Art Lab

[![CI](https://github.com/tuantt-lab/t3-game-art-lab/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/tuantt-lab/t3-game-art-lab/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg?logo=python&logoColor=white)](docs/getting-started.md)

[English](README.en.md) · **Tiếng Việt**

**Vòng làm và sửa clip Spine cùng trợ lý AI: máy soát lỗi trước, người xem đánh dấu đúng khung cần sửa, trợ lý chỉ sửa chỗ đó.**

![Ba bản của một clip đèn lồng: máy báo bốn lỗi, người xem đánh dấu tua đèn, bản sửa chỉ đổi tua đèn](docs/assets/review-loop.webp)

*Mẫu có sẵn trong repo, chạy đúng tốc độ. Bản 1 có bốn lỗi cố ý, bản 2 đã sạch lỗi và có một chỗ được đánh dấu, bản 3 chỉ đổi tua đèn.*

## Vì sao có vòng này

Nhờ trợ lý sửa "tua đèn cứng quá", bạn thường nhận lại một clip mà vài chỗ đã duyệt cũng đổi theo. Vòng này giữ ba điều:

- **Người chốt hình.** Trợ lý không tự duyệt. Bước bàn giao đòi file duyệt đúng bản đang giao.
- **Chỉ sửa chỗ được đánh dấu.** Mỗi dấu gồm khoảng frame, phần hình và ghi chú. Lệnh `compare` so từng frame và báo nếu phần khác bị đổi.
- **Máy soát trước.** Lưới gấp, điểm lặp hở, frame nhảy và thứ tự vẽ được kiểm bằng số trước khi gửi người xem.

| Bước | Ai làm | Kết quả |
| --- | --- | --- |
| 1. Đề bài ngắn | Người và trợ lý | Năm dòng, mỗi dòng kiểm được |
| 2. Dựng hoặc sửa clip | Trợ lý hoặc artist | File JSON mới, bản cũ còn nguyên |
| 3. `check` | Máy | Danh sách lỗi theo frame |
| 4. `preview` và `page` | Người xem | Video 1× và danh sách chỗ cần sửa |
| 5. `brief` rồi sửa | Trợ lý | Chỉ đổi key trong vùng được đánh dấu |
| 6. `compare` | Máy | Xác nhận phần còn lại đứng yên |
| 7. `handoff` | Người duyệt, máy gom file | Bản giao kèm SHA-256 và phần chưa kiểm |

## Chạy thử

Cần Git và Python 3.11 trở lên. Chưa cần cài gì khác:

```sh
git clone https://github.com/tuantt-lab/t3-game-art-lab.git
cd t3-game-art-lab
python scripts/t3lab.py run review-loop/loop check examples/lantern/lantern-v1.json --clip gust --loop
```

Lệnh tìm ra bốn lỗi cố ý và trả mã 1:

```text
ERROR mesh-fold              frames 32-35, tassel: 1 triangle(s) turn over, so the texture folds on itself
ERROR loop-seam              frame 96, tassel: last frame is 14.0 units away from the first
WARN  order-effect-over-body frames 20-32, glow: looks like a back effect by name but is drawn over hook, cord, tassel, lantern
WARN  pop                    frames 50-51, tassel: moves much further in this frame than in the frames around it
check: 2 error(s), 2 warning(s)
```

Kiểm rằng bản 3 chỉ đổi phần được đánh dấu:

```sh
python scripts/t3lab.py run review-loop/loop compare examples/lantern/lantern-v2.json examples/lantern/lantern-v3.json examples/lantern/lantern-v2-marks.json
```

```text
CHANGED  tassel: frames 35-95 (marked)
compare: only the marked parts and frames changed
```

Trên macOS và Linux, dùng `python3` nếu máy không có lệnh `python`.

**[Chạy trọn vòng trên mẫu đèn lồng](examples/lantern/README.md)**, gồm video và trang đánh dấu. Hai bước đó cần thêm Spine Runtime (bạn tự tải, có giấy phép riêng), Chrome hoặc Edge, và FFmpeg.

![Trang đánh dấu trong trình duyệt, ô cam quanh tua đèn](docs/assets/review-page.png)

## Giới hạn hiện tại

- Đọc JSON của Spine 4.2. Clip dùng IK, transform, path, physics hoặc linked mesh thì công cụ in rõ phần chưa kiểm.
- Máy soát không chấm chuyển động đẹp hay xấu.
- Công cụ không điều khiển Spine, Photoshop, After Effects hay Unity. Clip trong game vẫn cần người mở kiểm.

## Dùng với Codex hoặc Claude Code

Skill [`t3-review-loop`](t3/.agents/skills/t3-review-loop/SKILL.md) hướng dẫn trợ lý đi đúng bảy bước trên. Cài xong, mở phiên mới và giao việc như bình thường:

> Sửa clip `gust` trong `lantern-v2.json` theo `lantern-v2-marks.json`. Giữ nguyên phần không được đánh dấu.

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

## Các skill khác

Ngoài vòng soát, repo có 13 skill ngắn mà trợ lý tự nạp khi gặp đúng việc. [Danh mục đầy đủ](t3/README.md)

| Mảng | Nội dung |
| --- | --- |
| Spine trong Unity | Chọn runtime và renderer, nhập skeleton, kiểm mix, event và skin. [Skill](t3/.agents/skills/t3-spine-unity-runtime/SKILL.md) |
| Unity | [Animation](t3/.agents/skills/t3-unity-animation/SKILL.md), [VFX và shader](t3/.agents/skills/t3-unity-vfx-shaders/SKILL.md), [texture mobile](t3/.agents/skills/t3-unity-mobile-textures/SKILL.md), [sắp xếp asset](t3/.agents/skills/t3-unity-asset-organization/SKILL.md) |
| Art 2D và Photoshop | Đặt tên layer, cắt sprite, kiểm màu và alpha, xuất theo lô. [Art 2D](t3/.agents/skills/t3-2d-art-prep/SKILL.md) · [Photoshop](t3/.agents/skills/t3-photoshop-assets/SKILL.md) |
| After Effects | Expression, Render Queue, chuỗi PNG có alpha. [Cơ bản](t3/.agents/skills/t3-after-effects-basics/SKILL.md) · [Scripting](t3/.agents/skills/t3-after-effects-scripting/SKILL.md) |
| Nền tảng và bàn giao | [Timing và easing](t3/.agents/skills/t3-animation-fundamentals/SKILL.md), [Git LFS](t3/.agents/skills/t3-git-lfs-assets/SKILL.md), [bàn giao giữa ứng dụng](t3/.agents/skills/t3-cross-app-handoff/SKILL.md) |

Công cụ Python đi kèm: [`motion-study`](lab/tools/motion-study/README.md) tóm tắt nhịp key của một clip, [`animation-authoring`](lab/tools/animation-authoring/README.md) giúp soạn key Spine 4.2 bằng số, [`refs`](lab/refs/README.md) kiểm thư viện tham khảo bằng SHA-256.

Phần lớn skill viết bằng tiếng Anh, tài liệu viết bằng tiếng Việt.

## Cấu trúc repo

```text
examples/   Mẫu đèn lồng và dữ liệu tổng hợp để chạy thử
lab/        Công cụ Python: soát, xem trước, đánh dấu, so bản, đọc timeline
t3/         Skill và tài liệu tham khảo (Markdown), bộ cài cho Codex
docs/       Cài đặt, kiến trúc, hướng dẫn đóng góp
scripts/    CLI t3lab, kiểm link và vệ sinh repo, chạy test
setup.ps1   Bộ cài cho Windows
setup.sh    Bộ cài cho macOS
```

## Tài liệu

- [Mục lục tài liệu](docs/README.md)
- [Cài và cập nhật](docs/getting-started.md)
- [Lộ trình](ROADMAP.md)
- [Kiến trúc](docs/architecture.md)
- [Tối ưu token cho agent](docs/token-efficiency.md)
- [Nhật ký thay đổi](CHANGELOG.md)

## Đóng góp

Rất hoan nghênh báo lỗi, đề xuất và pull request, bằng tiếng Việt hoặc tiếng Anh. Công cụ và test không cần Spine, Photoshop hay Unity. Xem [lộ trình](ROADMAP.md) để chọn việc, [hướng dẫn đóng góp](CONTRIBUTING.md), [quy tắc ứng xử](CODE_OF_CONDUCT.md) và [cách báo lỗi bảo mật](SECURITY.md).

## Giấy phép

[MIT](LICENSE). Spine, Photoshop, After Effects và Unity là sản phẩm của chủ sở hữu tương ứng, có giấy phép riêng và không đi kèm repo này.
