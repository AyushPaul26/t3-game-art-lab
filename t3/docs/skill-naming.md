# Skill naming

A skill name tells a reader which skill owns a task.
The `description` decides when the skill loads; the name must not contradict it.

## Pattern

All names are lowercase words joined by hyphens, starting with `t3-`.

| Kind | Pattern | Examples |
| --- | --- | --- |
| Bound to one application | `t3-<application>-<job>` | `t3-photoshop-assets`, `t3-after-effects-scripting`, `t3-unity-vfx-shaders` |
| Craft knowledge | `t3-<craft>-<job>` | `t3-animation-fundamentals` |
| Process | `t3-<job>` | `t3-task-workflow`, `t3-project-onboarding`, `t3-cross-app-handoff`, `t3-help` |
| Installed by the host installer | fixed | `t3-lab` (Lab tools), `t3-work-assistant` (router) |

- Write the application name in full (`after-effects`, not `ae`), so skills for one application sort together.
- Name the job the skill owns, not a quality ("better", "pro") or a single game.
- Keep an application name when the steps depend on its features or UI. Use a craft name if the guidance applies across tools.
- `t3-lab` and `t3-work-assistant` are reserved; a T3 skill may not use them.

## Checks

- `python scripts/validate.py` fails on a name outside the pattern, a reserved name, or a `name:` field that differs from the folder.
- The rest (application in full, job not quality) is a review question: read the name next to the existing list.

## Renaming an installed skill

A rename is a breaking change for every machine that installed the old name.

1. Update the folder, `name:` field, manifest, and skill index.
2. Update the current skill names in [the host installer](../../lab/tools/host_setup.py). Add the SHA-256 of the prior name (UTF-8 without a newline) to `RETIRED_T3_DIGESTS` for receipt-based upgrades.
3. Test both installers with a temporary home and a prior receipt. Verify that known older registrations are retired during upgrade and that local edits produce a conflict.
4. Update the version and changelogs.
