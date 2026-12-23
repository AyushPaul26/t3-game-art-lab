---
name: t3-unity-mobile-textures
description: Choose Unity mobile texture import formats, dimensions, mipmaps, and sprite atlas settings for Android and iOS builds.
---

# Mobile texture import in Unity

1. Identify the texture's role, alpha needs, on-screen size, and minimum device tier. Use platform overrides. Evaluate ASTC on supported hardware and consider ETC2 for compatible Android fallback targets. Check the actual fallback for each target graphics API. Use sRGB for color and the appropriate linear import for data textures.
2. Set a size limit from displayed pixel density and check the imported dimensions. Try a smaller size or a coarser compression block on a representative asset and inspect gradients and alpha edges on device. Use mipmaps for textures seen at smaller projected sizes and weigh their memory cost for fixed-scale UI. Disable Read/Write unless a CPU consumer needs it.
3. Group sprites by when they load and render together. Set atlas format and size for each platform. Check padding against filtering and mip levels. Preserve any rotation, tight-packing, and sampling constraints the renderer or UI requires.

## Checklist

- Check the packed page dimensions, actual runtime format, alpha edges, and pixels sampled near tile borders.
- Check texture memory after opening and leaving the relevant scene or UI. Verify that the expected atlas pages load and that source textures are not also resident unnecessarily.
- Compare representative builds at the same render scale. Check download size, memory, and draw events according to the goal.

See Unity's [GPU texture format guide](https://docs.unity.com/en-us/engine/6000.0/manual/materials-and-shaders/textures/textures-getting-started/texture-compression-formats/texture-choose-format-by-platform) and [Sprite Atlas settings](https://docs.unity.com/en-us/engine/6000.0/manual/unity2d/sprite/atlas/sprite-atlas-reference).
