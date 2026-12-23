# Game Art Lab

[Tiếng Việt](README.md) · [CI](https://github.com/tuantt-lab/game-art-lab/actions/workflows/ci.yml) · [macOS CI](https://github.com/tuantt-lab/game-art-lab/actions/workflows/mac.yml)

Game Art Lab provides Codex and Claude Code skills for 2D art, animation, VFX, and Unity integration. The guides cover setup and checks in the receiving application. The Lab's Python tools inspect Spine timelines and verify reference catalogs.

## Capabilities

| Area | Tasks | Guides |
| --- | --- | --- |
| Spine | Inspect timelines and use imported skeletons, mixes, events, and skins in Unity | [Spine Unity runtime](t3/.agents/skills/t3-spine-unity-runtime/SKILL.md) · [Timeline example](examples/README.md#đọc-một-timeline-spine) |
| Unity animation | Set up Animator, Blend Trees, Timeline, Animation Events, and UI tweens. Profile mobile playback | [Unity animation](t3/.agents/skills/t3-unity-animation/SKILL.md) |
| Unity VFX | Set up particle modules, materials, and sorting. Check atlases, overdraw, and memory | [VFX and shaders](t3/.agents/skills/t3-unity-vfx-shaders/SKILL.md) · [URP particle example](t3/.agents/skills/t3-unity-vfx-shaders/references/particle-system-basics.md) |
| Photoshop and 2D art | Prepare layers, crop sprites, pack atlases, check color and alpha, and export in batches | [2D art preparation](t3/.agents/skills/t3-2d-art-prep/SKILL.md) · [Photoshop](t3/.agents/skills/t3-photoshop-assets/SKILL.md) |
| After Effects | Write expressions, configure Render Queue, and export PNG sequences | [After Effects basics](t3/.agents/skills/t3-after-effects-basics/SKILL.md) · [Scripting](t3/.agents/skills/t3-after-effects-scripting/SKILL.md) |
| Project management | Identify sources, versions, handoff requirements, and verification steps | [Project onboarding](t3/.agents/skills/t3-project-onboarding/SKILL.md) · [Cross-app handoff](t3/.agents/skills/t3-cross-app-handoff/SKILL.md) |
| AI efficiency | Choose context and models, measure cache reuse, batch recurring jobs, and hand off across sessions | [Token efficiency guide (Vietnamese)](docs/token-efficiency.md) · [Token budget skill](t3/.agents/skills/t3-token-budget/SKILL.md) |

## Try an example

Run the synthetic Spine timeline example from the repository root with Python 3.11 or later.

```sh
python scripts/t3lab.py run motion-study/study digest examples/spine-tilt.json --anim tilt
```

See the [examples](examples/README.md) for catalog verification and an After Effects fade.

## Installation

Install Git, Python 3.11 or later, and Codex or Claude Code.

```powershell
git clone https://github.com/tuantt-lab/game-art-lab.git
cd game-art-lab
.\setup.ps1
.\setup.ps1 -Apply
.\t3lab doctor
```

On macOS, use `./setup.sh` to preview, `./setup.sh --apply` to install for Claude Code, and `./t3lab.sh doctor` to verify. See the [installation guide](docs/getting-started.md) and [troubleshooting](docs/getting-started.md#xử-lý-lỗi-cài-đặt) for host and verification options.

## Architecture

```mermaid
flowchart LR
    setup["Installer"] --> host["Codex / Claude Code"]
    host --> skills["t3/ · Skills and technical guides"]
    host --> cli["t3lab · Python CLI"]
    cli --> lab["lab/ · Timelines and reference catalogs"]
    examples["examples/ · Sample data and commands"] --> cli
```

Browse the [documentation index](docs/README.md), [skill catalog](t3/README.md), or [Lab CLI documentation](lab/README.md). Use `t3lab list` to find commands and `t3lab run <name> --help` for options. On Linux, use `python3 scripts/t3lab.py`.

## Updating

Run `git pull --ff-only`, re-run the installer for your platform, and start a new assistant session. See the [changelog](CHANGELOG.md) and [contribution guide](CONTRIBUTING.md).
