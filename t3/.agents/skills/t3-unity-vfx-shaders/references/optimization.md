# Unity VFX materials and atlases

## Compatibility

- Compare shader, alpha and blend mode, keywords, render queue, passes, and vertex streams before sharing a material. Use `sharedMaterials` when inspecting renderers to avoid instantiating a material. Check masks and stencil state for UI effects.
- Use Texture Sheet Animation in Sprites mode when the receiver can share a material across sprites. Preserve sprite IDs, rectangles, pivots, order, and playback settings. For Grid flipbooks, trails, tiling shaders, and meshes with custom UVs, verify that changing the texture preserves the coordinate mapping.
- Group textures by actual use and residency, then check filtering, color space, mipmaps, compression, padding, and platform limits. Inspect the packed pages in the build. A larger atlas can raise memory usage even if it reduces texture changes.

## Read-only asset audit

The included Python collector generates a Unity Editor method body. The method reads assets and resolves nested prefabs. Save code and reports outside the Unity `Assets`, `Packages`, and `ProjectSettings` directories. Check collector support for the project's Unity version and rendering packages.

1. Generate code for the assets to inspect.

   ```text
   python <skill>/scripts/audit-vfx.py collect-code --scope Assets/Effects --out <reports>/collect-vfx.cs
   ```

2. Run the generated method body in the target Editor and save the returned inventory JSON to `<reports>/vfx-inventory.json`.
3. Analyze the inventory.

   ```text
   python <skill>/scripts/audit-vfx.py audit --project <Unity> --inventory <reports>/vfx-inventory.json --out <reports>/vfx-audit.json
   ```

   Exit 0 means the report has no unresolved findings, 2 means there are open findings, and 1 means invalid input or a tool error. Recollect the inventory if dependencies, importer settings, or scoped assets change.

For material or atlas candidates you choose to leave separate or defer, provide an optional `--review` JSON file with the report's `inventorySha256` and a `decisions` list. Each decision has the finding `id`, `decision` (`keep_separate` or `defer`), `reason`, and `evidence`. Correct asset errors in source and collect a new inventory.

The optional `check --base <commit>` command also checks inventory coverage for changed files in the audited scope. It requires a clean index and worktree for the relevant assets.

## Optimization checklist

- Capture CPU and GPU frame time in a representative scene on target hardware. Include the beat with the most particles on screen and a typical interval of repeated triggers. Keep the build, quality settings, resolution, camera, and trigger pattern comparable.
- Check live particle count and lifetime. On a simulation bottleneck, inspect emission, collision, trails, and other enabled modules for work the effect can omit. Verify that stopping or replaying the effect clears particles at the expected time.
- Check transparent coverage and overlap. On a rendering bottleneck, inspect draw events, shader passes, and texture bindings. Trim unused transparent area or reduce overlapping layers where the cue still reads. Check sorting, masks, and blending in the receiving scene.
- Review texture memory as well as draw events before sharing materials or packing an atlas. Verify sprite order, padding, sampling at target scale, and residency of packed pages.
- Compare the same playback conditions after the change. Check readability, color, pivots, trails, and frame order. Record the target and measured change alongside the asset that was tested.

See the Unity manuals for [Particle System Main module](https://docs.unity.com/en-us/engine/6000.0/manual/visual-effects/particle-systems/particle-system-modules/part-sys-main-module), [Texture Sheet Animation](https://docs.unity3d.com/6000.0/Documentation/Manual/PartSysTexSheetAnimModule.html), [Frame Debugger](https://docs.unity.com/en-us/engine/6000.0/manual/analysis/graphics-performance-profiling/profile-rendering/frame-debugger/frame-debugger), and [Unity Profiler](https://docs.unity.com/en-us/engine/6000.0/manual/analysis/profiler).
