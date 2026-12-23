---
name: t3-after-effects-scripting
description: Build or debug After Effects expressions, ExtendScript automation or render workflow for a specific composition. Use for AE technical tasks, not for general motion critique without scripting.
---

# After Effects scripting

For basic expression setup and a manual PNG sequence export, use `t3-after-effects-basics`.

Input: `.aep`/`.aepx` or reproducible comp setup, AE version, comp dimensions/FPS, expected behavior, and whether the deliverable is an expression, script or rendered output. Treat these as different execution contexts.

1. Inspect a copy of the project and the affected comp/layers/properties. Resolve actual property match names, keyframes, expression engine and effect availability before writing code. Verify version-sensitive API behavior in current Adobe documentation or the installed app; do not guess a property index or localization-specific display name.
2. For expressions, constrain inputs and handle zero lengths, missing layers and first/last frames. For scripts, keep mutations scoped, name generated layers, and make reruns safe when possible. Never overwrite the only `.aep` source.
3. Run on a disposable project copy. If rendering is needed, verify output module, color settings, file path and frame range before using `aerender` or UI render queue.
4. Deliver script/expression text, installation/run steps, target AE version and changed comp/layers.

**Verification:** execute in AE, inspect error console and sample frames including boundaries, then render a short segment or screenshots at target size. Compare timing and alpha/color against the brief. If AE is unavailable, report syntax review only and list runtime checks still needed.
