---
name: t3-spine-unity-runtime
description: Install spine-unity, import Spine exports, and verify SkeletonAnimation, SkeletonGraphic, mixes, tracks, events, and skins in Unity.
---

# Spine runtime in Unity

1. Identify the Spine Editor version, Unity version, render pipeline, and whether the skeleton renders in a scene or on a Unity UI Canvas. Use the [installation and renderer guide](references/install-import-render.md) to select the matching runtime and import one exported asset set.
2. Verify the generated `SkeletonDataAsset` and choose the renderer for the destination. Check an idle loop, scale, sorting, and the material on the actual scene object or Canvas.
3. Exercise a mix, an interruption, a keyed event, and a skin change using the [playback and skins guide](references/playback-events-skins.md). Check setup attachments, callbacks, and loop and replay behavior in Play Mode.

Record the versions, render component, alpha workflow, clip names, and observed result. Use `t3-cross-app-handoff` when the issue comes from the export-to-import contract.
