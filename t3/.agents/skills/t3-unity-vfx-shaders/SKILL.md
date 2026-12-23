---
name: t3-unity-vfx-shaders
description: Set up, profile, and optimize Unity particle systems, materials, texture atlases, and shaders.
---

# Unity VFX performance

Identify the Unity version, render pipeline, target hardware, and representative scene. Capture a baseline in the Profiler and inspect draw events in the Frame Debugger. Check CPU simulation, GPU frame time, draw calls, overdraw, and texture residency as relevant.

- For simulation cost, inspect the active particle count and enabled modules. Change the settings that contribute to the measured cost and verify that lifecycle and playback still work.
- For rendering cost, check transparent coverage, shader passes, and how frequently the effect overlaps other transparent layers. Verify blend, mask, and sorting behavior after changes.
- Reuse compatible materials and evaluate atlasing when texture switches matter. Preserve the UV layout for flipbooks, trails, and custom shaders.
- Verify the result with the same scene, camera, and playback conditions. Record the platform and measurements. Check performance in a target build when available.

Use the [URP Particle System example](references/particle-system-basics.md) to set up modules, materials, and sorting. See [material and atlas optimization](references/optimization.md) for compatibility checks, the profiling checklist, and the bundled read-only asset collector. Use `t3-animation-fundamentals` when the issue is cue timing or motion readability.
