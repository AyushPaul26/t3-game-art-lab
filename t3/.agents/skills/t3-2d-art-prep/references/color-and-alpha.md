# Color space and transparency

## Color management and PNG

1. Check the source profile and the color space expected by the importer. In Photoshop, `Convert to Profile` transforms color values to another profile while preserving appearance as closely as possible. `Assign Profile` changes their interpretation and keeps the existing values.
2. Export as PNG with transparency for art that needs an alpha channel. Check image size, soft edges, and the chosen profile on a reopened file. Compare it with the source in a color-managed view.
3. In Unity, use `sRGB (Color Texture)` for ordinary sRGB-encoded color art and leave it off for channels used as numerical data. Unity's project color space determines how rendering calculations are performed. Confirm that the texture is sampled as intended in the actual material.

[Adobe color profiles](https://helpx.adobe.com/photoshop/desktop/adjust-color/color-profiles/change-color-profile-for-documents.html) · [Adobe export settings](https://helpx.adobe.com/photoshop/desktop/save-and-export/export-files-to-different-formats/export-settings-and-export-location-preferences.html) · [Unity Sprite texture import](https://docs.unity.com/en-us/engine/6000.0/manual/materials-and-shaders/textures/textures-reference/texture-type-sprite)

## Straight alpha and premultiplied alpha

- **Straight alpha** stores the color and opacity independently. A typical source-over blend weights the source RGB by source alpha. Unity ShaderLab expresses that RGB blend as `Blend SrcAlpha OneMinusSrcAlpha`.
- **Premultiplied alpha (PMA)** means the source RGB passed to the blend is already weighted by source alpha. For source-over blending of that RGB, Unity ShaderLab uses `Blend One OneMinusSrcAlpha`. A shader can premultiply straight input before blending, or consume already-premultiplied atlas data according to the runtime workflow.
- Confirm that export, import, and shader agree. A dark or bright rim can indicate a blend mismatch, filtering at a transparent edge, or sampling of a neighboring region. Check the issue at the original resolution and at reduced size over light and dark backgrounds. For Spine atlases in a Linear Unity project, use the straight-alpha workflow documented by Esoteric Software.

[Unity blend modes](https://docs.unity3d.com/6000.0/Documentation/Manual/writing-shader-blending-modes.html) · [Spine atlas texture workflows](https://esotericsoftware.com/spine-unity-assets)
