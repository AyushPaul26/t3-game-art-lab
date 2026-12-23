---
name: t3-after-effects-basics
description: Use common After Effects expressions, configure Render Queue, and export and verify a transparent PNG sequence for a game asset.
---

# After Effects basics

1. Identify the composition, property, output dimensions, frame rate, and receiving application. Use a small test composition or a copy of the working composition.
2. Add or edit the property expression using the [expression reference](references/expressions.md). Check the value before the first key, between keys, and near the end of the layer, including any repeat boundary.
3. Send a short range to Render Queue and configure the [PNG sequence output](references/render-queue-png.md). Verify numbering, dimensions, frame count, and transparency in the receiver before rendering the full range.

Use `t3-after-effects-scripting` for ExtendScript, more involved expression debugging, or automated rendering.
