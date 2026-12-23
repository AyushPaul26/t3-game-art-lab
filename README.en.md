# Game Art Lab

[![CI](https://github.com/tuantt-lab/t3-game-art-lab/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/tuantt-lab/t3-game-art-lab/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg?logo=python&logoColor=white)](docs/getting-started.md)

**English** · [Tiếng Việt](README.md)

![Game Art Lab](docs/assets/banner.svg)

**Skills that teach Codex and Claude Code 2D game art work (Spine, Photoshop, After Effects, Unity), plus Python tools that read Spine timelines.**

## What it is and who it is for

Coding assistants write code well but often miss the artist's process: which alpha mode to pick, where to check mixes and events, how to export a PNG sequence. Game Art Lab puts those steps into short Markdown files that the assistant loads when a task calls for them.

- **Artists and technical artists** who use Codex or Claude Code to prepare, export and integrate assets.
- **Game developers** who bring 2D art, Spine or VFX into Unity.
- **Skill authors** who want an example with a manifest, an installer and tests.

The skills are guides. They do not drive Spine, Photoshop, After Effects or Unity for you. Most skills are written in English; the repository documentation is in Vietnamese.

## Features

**16 task-based skills** ([full catalog](t3/README.md))

| Area | Covers |
| --- | --- |
| Spine in Unity | Choosing a runtime and renderer, importing skeletons, checking mixes, events and skins. [Skill](t3/.agents/skills/t3-spine-unity-runtime/SKILL.md) |
| Unity animation | Animator, Blend Trees, Timeline, Animation Events, UI tweens, mobile profiling. [Skill](t3/.agents/skills/t3-unity-animation/SKILL.md) |
| Unity VFX | Particles, materials, sorting, atlases, overdraw. [Skill](t3/.agents/skills/t3-unity-vfx-shaders/SKILL.md) |
| 2D art and Photoshop | Layer naming, sprite cropping, atlas packing, color and alpha checks, batch export. [2D art](t3/.agents/skills/t3-2d-art-prep/SKILL.md) · [Photoshop](t3/.agents/skills/t3-photoshop-assets/SKILL.md) |
| After Effects | Expressions, Render Queue, PNG sequences with alpha, scripting. [Basics](t3/.agents/skills/t3-after-effects-basics/SKILL.md) · [Scripting](t3/.agents/skills/t3-after-effects-scripting/SKILL.md) |
| Foundations and process | Timing and easing, mobile textures, Git LFS, cross-app handoff, token use. [Catalog](t3/README.md) |

**Python tools**, standard library only:

- [`motion-study`](lab/tools/motion-study/README.md) summarizes a clip from a Spine JSON export: duration, key rhythm, the order in which bones start, curve types.
- [`refs`](lab/refs/README.md) searches a reference library by catalog and verifies files with SHA-256.
- [`animation-authoring`](lab/tools/animation-authoring/README.md) provides functions that build pose tracks and Bézier curves for Spine 4.2.

**The installer** previews every change, writes a receipt, and stops instead of overwriting files you have edited.

## Quick start

You need Git and Python 3.11 or later. Try it without installing anything:

```sh
git clone https://github.com/tuantt-lab/t3-game-art-lab.git
cd t3-game-art-lab
python scripts/t3lab.py run motion-study/study digest examples/spine-tilt.json --anim tilt
```

The output (shortened) shows a 30-frame clip with one moving bone:

```json
"tilt": {
  "durationFrames": 30.0,
  "keys": 3,
  "movingBones": 1,
  "order": [{ "bone": "pointer", "onsetFrame": 0.0 }]
}
```

On macOS and Linux, use `python3` if `python` is not available. [More examples](examples/README.md)

### Install the skills for your assistant

Windows, for Codex and Claude Code:

```powershell
.\setup.ps1          # preview, writes nothing
.\setup.ps1 -Apply   # install
.\t3lab doctor       # verify
```

macOS, for Claude Code:

```sh
./setup.sh
./setup.sh --apply
./t3lab.sh doctor
```

Start a new assistant session to see the skills. To try the installer in a separate folder, add `-TargetHome <folder>` (Windows) or `--home <folder>` (macOS). Updating, uninstalling, Linux and common errors are covered in the [installation guide](docs/getting-started.md).

## Repository layout

```text
t3/         Skills and reference guides (Markdown), Codex installer
lab/        Python tools: Spine timeline reader, reference catalog, host installer
examples/   Synthetic data and commands to try
docs/       Installation, architecture, contributor guides
scripts/    The t3lab CLI, link and hygiene checks, test runner
setup.ps1   Windows installer
setup.sh    macOS installer
```

## Documentation

- [Documentation index](docs/README.md)
- [Install and update](docs/getting-started.md)
- [Architecture](docs/architecture.md)
- [Token efficiency for agents](docs/token-efficiency.md)
- [Changelog](CHANGELOG.md)

## Contributing

Bug reports, proposals and pull requests are welcome, in English or Vietnamese. Many parts need no Spine, Photoshop or Unity. See the [contribution guide](CONTRIBUTING.en.md), the [code of conduct](CODE_OF_CONDUCT.md) and [how to report a security problem](SECURITY.md).

## License

[MIT](LICENSE). Spine, Photoshop, After Effects and Unity belong to their respective owners, are licensed separately, and are not included in this repository.
