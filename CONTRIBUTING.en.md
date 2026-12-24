# Contributing to Game Art Lab

**English** · [Tiếng Việt](CONTRIBUTING.md)

Thanks for your interest. Issues, pull requests and discussion can be in English or Vietnamese. By taking part you agree to the [code of conduct](CODE_OF_CONDUCT.md).

## What you can work on

| What you have | Good places to help |
| --- | --- |
| Only a browser | Bug reports, proposals, typos, translations, broken links |
| Git and Python 3.11 or later | Tools in `lab/tools/`, the CLI in `scripts/`, tests, synthetic fixtures, the installers |
| Codex or Claude Code | Try a skill on real work and report where the guide is missing a step or wrong |
| Spine, Photoshop, After Effects or Unity | Check the steps in a skill against a specific application version and add what you verified |

The tests need no art application and no Unity. Pick something from the [roadmap](ROADMAP.md). For a large change, open an issue first so nobody has to redo work.

## Set up

1. Fork the repository on GitHub and clone your fork.

   ```sh
   git clone https://github.com/<your-account>/t3-game-art-lab.git
   cd t3-game-art-lab
   git switch -c fix/short-description
   ```

2. Check your machine. The tools and tests use only the Python standard library, so there are no packages to install.

   ```sh
   python scripts/t3lab.py doctor
   ```

On macOS and Linux, use `python3` if `python` is not available. You do not need to run the installer to work on the repository. When you change an installer, try it in an empty folder with `-TargetHome <absolute-folder>` (Windows) or `--home <absolute-folder>` (macOS).

## Check your change

```sh
python scripts/t3lab.py check
python scripts/run_tests.py all --jobs 4
```

`check` covers relative links, files that should stay out of Git, and the CLI tests. `run_tests.py` runs the T3 and Lab tests. Use `--filter` to run one group:

```sh
python scripts/run_tests.py lab --filter review-loop
```

The video test and the Spine runtime comparison skip themselves, with a reason, when a tool is missing. To run them, see [what they need](lab/tools/spine-preview/README.md#cần-chuẩn-bị).

The PowerShell installer tests run only on Windows. CI repeats these commands on Linux and Windows, adds macOS when code changes, and checks Python errors with Ruff.

## Open a pull request

1. Solve one thing per pull request. Keep commits small, with a first line that says what changed, for example `Fix onset order for stepped keys`.
2. Add user-visible changes under "Chưa phát hành" (Unreleased) in [CHANGELOG.md](CHANGELOG.md). English is fine.
3. Push the branch to your fork and open a pull request against `main`. List the commands you ran and anything you could not check.
4. A maintainer reviews and merges. For first-time contributors, CI may wait until a maintainer approves the run.

## Conventions

- **Skills:** read the [naming rules](t3/docs/skill-naming.md) and the [T3 instructions](t3/AGENTS.md). A new skill must be listed in `t3/t3-manifest.json` and the [catalog](t3/README.md). Write skills in English, state application versions, and link official documentation.
- **Tools:** read the [Lab instructions](lab/AGENTS.md). Use only the Python standard library and add tests for new behavior. Git keeps the exact bytes under `lab/`, so do not let your editor change line endings there.
- **README:** update both `README.md` and `README.en.md` so they stay in step.
- **Data:** use synthetic data you made yourself. Keep project or client assets, fonts, plugins, personal paths, keys and tokens out of the repository.
- **AI assistants:** welcome. You are responsible for reading the result and running the tests. See the [assistant guide](docs/contributors/ai-contributor.md).

## License

By contributing, you confirm that you have the right to share the content and agree to release it under the repository's [MIT license](LICENSE). Name the source and license of any third-party content in the pull request.

Do not open a public issue with details of a security problem. See [SECURITY.md](SECURITY.md).
