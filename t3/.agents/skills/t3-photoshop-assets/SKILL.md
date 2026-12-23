---
name: t3-photoshop-assets
description: Prepare layered Photoshop assets for games and animation. Export transparent images with Generator or Export As and automate repeatable edits with Actions and Batch.
---

# Photoshop asset preparation

1. Inspect the PSD or PSB for canvas dimensions, color profile, masks, visibility, and linked assets. Use a copy for destructive edits.
2. Export individual layers or groups with the dimensions, padding, and trim settings the receiver expects. Record the layer-to-file mapping, positions or pivots, and color profile.
3. For separations, check the alpha edge and any area that becomes visible when the pieces move. Preserve layer effects or rasterize them according to the output requirements.
4. Reopen the exported files and check dimensions, transparency, and color in the receiving application.

Use the [Generator and Export As reference](references/generator-export-as.md) for layer exports and [Actions and Batch](references/batch-actions.md) to process multiple source files. For atlas packing or alpha and color checks, use `t3-2d-art-prep`.

When an exported layer will be used in another application, confirm the file format, pivot or origin, and alpha mode with `t3-cross-app-handoff`.
