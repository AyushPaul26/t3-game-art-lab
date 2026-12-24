# Game Art Lab

[![CI](https://github.com/tuantt-lab/t3-game-art-lab/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/tuantt-lab/t3-game-art-lab/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg?logo=python&logoColor=white)](docs/getting-started.md)

**English** · [Tiếng Việt](README.md)

**A loop for making and revising Spine clips with an AI assistant: numeric checks run first, a person marks the exact frames to change, and the assistant edits only those.**

![Three versions of a lantern clip: four faults found, the tassel marked, a revision that changes only the tassel](docs/assets/review-loop.webp)

*The sample in this repository, at real speed. Version 1 has four deliberate faults, version 2 is clean and has one mark, version 3 changes only the tassel.*

## Why a loop

Ask an assistant to fix "the tassel is too stiff" and you often get back a clip where parts you had approved have moved too. This loop holds to three rules:

- **A person decides the look.** The assistant never approves its own work. Handoff requires an approval file made for the exact version being delivered.
- **Only marked areas change.** A mark is a frame range, a part and a note. `compare` checks every frame and reports anything else that moved.
- **Checks run before anyone looks.** Mesh folds, loop seams, single-frame jumps and draw order are tested by number first.

| Step | Who | Result |
| --- | --- | --- |
| 1. Short brief | Person and assistant | Five lines, each one checkable |
| 2. Build or edit | Assistant or artist | A new JSON file; old versions stay |
| 3. `check` | Tool | Faults listed by frame |
| 4. `preview` and `page` | Reviewer | 1× video and a list of changes |
| 5. `brief`, then edit | Assistant | Keys changed inside the marks only |
| 6. `compare` | Tool | Confirmation that the rest did not move |
| 7. `handoff` | Reviewer approves, tool packs | Files with SHA-256 and a list of what is unchecked |

## Try it

You need Git and Python 3.11 or later, nothing else:

```sh
git clone https://github.com/tuantt-lab/t3-game-art-lab.git
cd t3-game-art-lab
python scripts/t3lab.py run review-loop/loop check examples/lantern/lantern-v1.json --clip gust --loop
```

It finds the four deliberate faults and exits with code 1:

```text
ERROR mesh-fold              frames 32-35, tassel: 1 triangle(s) turn over, so the texture folds on itself
ERROR loop-seam              frame 96, tassel: last frame is 14.0 units away from the first
WARN  order-effect-over-body frames 20-32, glow: looks like a back effect by name but is drawn over hook, cord, tassel, lantern
WARN  pop                    frames 50-51, tassel: moves much further in this frame than in the frames around it
check: 2 error(s), 2 warning(s)
```

Now confirm that version 3 changed only what was marked:

```sh
python scripts/t3lab.py run review-loop/loop compare examples/lantern/lantern-v2.json examples/lantern/lantern-v3.json examples/lantern/lantern-v2-marks.json
```

```text
CHANGED  tassel: frames 35-95 (marked)
compare: only the marked parts and frames changed
```

On macOS and Linux, use `python3` if `python` is not available.

### Preview, mark and hand off

These steps also need a Spine runtime (you download it; it has its own license), Chrome or Edge, and FFmpeg. [How to get them](lab/tools/spine-preview/README.md)

```sh
npm install --prefix spine-runtime "@esotericsoftware/spine-webgl@~4.2.0"
python scripts/t3lab.py run spine-preview/preview examples/lantern/lantern-v3.json --output review-v3 --runtime spine-runtime/node_modules/@esotericsoftware/spine-webgl/dist/iife/spine-webgl.js
python scripts/t3lab.py run review-loop/loop page examples/lantern/lantern-v3.json --clip gust --loop --preview review-v3 --lang en
```

Open `review-v3/review.html`. Stop on a frame, drag a box around a part, write a note and download the list of changes, or press Approve to download `lantern-v3-approval.json`. Copy that file to the repository root, then:

```sh
python scripts/t3lab.py run review-loop/loop handoff examples/lantern/lantern-v3.json --clip gust --loop --approval lantern-v3-approval.json --images examples/lantern/images --preview review-v3 --output handoff-v3
```

![The review page in a browser with an orange box around the tassel](docs/assets/review-page.png)

## Current limits

- It reads Spine 4.2 JSON. For clips with IK, transform, path or physics constraints, or linked meshes, the tools print what they did not check.
- The checks do not judge whether motion looks good.
- Nothing here drives Spine, Photoshop, After Effects or Unity. Someone still has to play the clip in the game.

## Use it with Codex or Claude Code

The [`t3-review-loop`](t3/.agents/skills/t3-review-loop/SKILL.md) skill walks the assistant through the seven steps. Install it, start a new session and ask as usual:

> Revise the `gust` clip in `lantern-v2.json` using `lantern-v2-marks.json`. Keep everything that is not marked.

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

## Other skills

The repository also has 13 short skills that the assistant loads when a task calls for them. [Full catalog](t3/README.md)

| Area | Covers |
| --- | --- |
| Spine in Unity | Choosing a runtime and renderer, importing skeletons, checking mixes, events and skins. [Skill](t3/.agents/skills/t3-spine-unity-runtime/SKILL.md) |
| Unity | [Animation](t3/.agents/skills/t3-unity-animation/SKILL.md), [VFX and shaders](t3/.agents/skills/t3-unity-vfx-shaders/SKILL.md), [mobile textures](t3/.agents/skills/t3-unity-mobile-textures/SKILL.md), [asset organization](t3/.agents/skills/t3-unity-asset-organization/SKILL.md) |
| 2D art and Photoshop | Layer naming, sprite cropping, color and alpha checks, batch export. [2D art](t3/.agents/skills/t3-2d-art-prep/SKILL.md) · [Photoshop](t3/.agents/skills/t3-photoshop-assets/SKILL.md) |
| After Effects | Expressions, Render Queue, PNG sequences with alpha. [Basics](t3/.agents/skills/t3-after-effects-basics/SKILL.md) · [Scripting](t3/.agents/skills/t3-after-effects-scripting/SKILL.md) |
| Foundations and handoff | [Timing and easing](t3/.agents/skills/t3-animation-fundamentals/SKILL.md), [Git LFS](t3/.agents/skills/t3-git-lfs-assets/SKILL.md), [cross-app handoff](t3/.agents/skills/t3-cross-app-handoff/SKILL.md) |

Other Python tools: [`motion-study`](lab/tools/motion-study/README.md) summarizes the key rhythm of a clip, [`animation-authoring`](lab/tools/animation-authoring/README.md) helps write Spine 4.2 keys as numbers, and [`refs`](lab/refs/README.md) verifies a reference library with SHA-256.

Most skills are in English; the rest of the documentation is in Vietnamese.

## Repository layout

```text
examples/   The lantern sample and synthetic data to try
lab/        Python tools: check, preview, mark, compare, read timelines
t3/         Skills and reference guides (Markdown), Codex installer
docs/       Installation, architecture, contributor guides
scripts/    The t3lab CLI, link and hygiene checks, test runner
setup.ps1   Windows installer
setup.sh    macOS installer
```

## Documentation

- [Documentation index](docs/README.md)
- [Install and update](docs/getting-started.md)
- [Roadmap](ROADMAP.md)
- [Architecture](docs/architecture.md)
- [Token efficiency for agents](docs/token-efficiency.md)
- [Changelog](CHANGELOG.md)

## Contributing

Bug reports, proposals and pull requests are welcome, in English or Vietnamese. The tools and tests need no Spine, Photoshop or Unity. Pick something from the [roadmap](ROADMAP.md), then see the [contribution guide](CONTRIBUTING.en.md), the [code of conduct](CODE_OF_CONDUCT.md) and [how to report a security problem](SECURITY.md).

## License

[MIT](LICENSE). Spine, Photoshop, After Effects and Unity belong to their respective owners, are licensed separately, and are not included in this repository.
