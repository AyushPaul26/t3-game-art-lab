# T3 Work Assistant

T3 cung cấp các skill hỗ trợ art, animation, VFX và công việc kỹ thuật trong game 2D. [Manifest](t3-manifest.json) liệt kê thành phần đi cùng bộ cài.

## Danh mục skill

| Skill | Dùng khi |
| --- | --- |
| [`t3-help`](.agents/skills/t3-help/SKILL.md) | Tìm hướng dẫn cài đặt và sử dụng |
| [`t3-task-workflow`](.agents/skills/t3-task-workflow/SKILL.md) | Thực hiện và kiểm tra thay đổi trong dự án |
| [`t3-token-budget`](.agents/skills/t3-token-budget/SKILL.md) | Chọn ngữ cảnh và model, kiểm cache và giữ bằng chứng khi chuyển phiên |
| [`t3-project-onboarding`](.agents/skills/t3-project-onboarding/SKILL.md) | Xác định nguồn và phiên bản của dự án |
| [`t3-animation-fundamentals`](.agents/skills/t3-animation-fundamentals/SKILL.md) | Chọn timing, spacing và pose chính cho animation và hiệu ứng. Tra [easing và thời lượng cho UI game](.agents/skills/t3-animation-fundamentals/references/ui-motion-easing.md). |
| [`t3-unity-animation`](.agents/skills/t3-unity-animation/SKILL.md) | Thiết lập Animator, Blend Tree, Timeline và Animation Events, kiểm tween UI và đo hiệu năng animation trên mobile |
| [`t3-spine-unity-runtime`](.agents/skills/t3-spine-unity-runtime/SKILL.md) | Cài và nhập spine-unity, chọn renderer và kiểm mix, track, event, skin |
| [`t3-after-effects-basics`](.agents/skills/t3-after-effects-basics/SKILL.md) | Dùng expression phổ biến, Render Queue và xuất chuỗi PNG có alpha |
| [`t3-after-effects-scripting`](.agents/skills/t3-after-effects-scripting/SKILL.md) | Viết hoặc sửa script và expression After Effects |
| [`t3-git-lfs-assets`](.agents/skills/t3-git-lfs-assets/SKILL.md) | Quản lý file asset lớn và khóa file bằng Git LFS |
| [`t3-unity-mobile-textures`](.agents/skills/t3-unity-mobile-textures/SKILL.md) | Chọn định dạng, kích thước, mipmap và atlas texture mobile |
| [`t3-unity-asset-organization`](.agents/skills/t3-unity-asset-organization/SKILL.md) | Tổ chức asset Unity và giữ GUID khi di chuyển |
| [`t3-unity-vfx-shaders`](.agents/skills/t3-unity-vfx-shaders/SKILL.md) | Thiết lập, kiểm và tối ưu particle, vật liệu và shader Unity |
| [`t3-2d-art-prep`](.agents/skills/t3-2d-art-prep/SKILL.md) | Đặt tên layer, cắt sprite, đóng atlas và kiểm không gian màu, alpha |
| [`t3-photoshop-assets`](.agents/skills/t3-photoshop-assets/SKILL.md) | Xuất layer bằng Generator hoặc Export As và chạy Actions theo lô |
| [`t3-cross-app-handoff`](.agents/skills/t3-cross-app-handoff/SKILL.md) | Chuyển asset giữa các ứng dụng |

## Cài và cập nhật

Để cài cả T3 và Lab, dùng [bộ cài ở thư mục gốc](../docs/getting-started.md). Để cài riêng T3 cho Codex trên Windows, chạy từ thư mục `t3/`.

```powershell
.\scripts\install-user.ps1
.\scripts\install-user.ps1 -Apply -Upgrade
```

Lệnh đầu xem trước thay đổi. Khi nâng cấp, bộ cài tạo bản sao của file nó từng quản lý trước khi cập nhật hoặc gỡ file đó. [Biên nhận và phục hồi](docs/portability.md)

```text
python scripts/validate.py
python scripts/check-portable.py
```

[Trạng thái](STATE.md) · [Kiến trúc](docs/architecture.md) · [Nhật ký phiên bản](CHANGELOG.md)
