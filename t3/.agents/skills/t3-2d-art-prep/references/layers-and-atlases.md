# Layer naming, cropping, and atlas packing

## Name and crop

1. Name exportable layers or groups by the role they serve, using a unique, stable file stem such as `panel_frame` or `panel_fill`. Group components that must export together. Check for collisions after the exporter adds extensions, scale suffixes, or case changes.
2. Decide which sprites need a shared canvas or a pivot. For an independently placed sprite, trim fully transparent margins on an export copy if the receiver can restore the original placement. In Photoshop, use `Image > Trim` with `Transparent Pixels`. Retain the cropped rectangle, its offset from the source origin, and the intended pivot when alignment depends on the source.
3. For frame sequences, test the first, last, and widest frames together. A fixed canvas preserves alignment. If a packer trims individual frames, confirm that its metadata is used during playback. Inspect soft edges and layer effects before accepting the crop bounds.

[Adobe organize layers](https://helpx.adobe.com/photoshop/desktop/create-manage-layers/get-started-layers/organize-layers-in-the-layers-panel.html) · [Adobe trim transparent pixels](https://helpx.adobe.com/photoshop/desktop/crop-resize-transform/resize-adjust-resolution/crop-and-straighten-images.html)

## Pack and inspect

1. In Unity, import independently cut images as Sprites or define the regions of a source sheet in Sprite Editor. Add the Sprites or their folder to `Objects for Packing` in a Sprite Atlas. If using the Spine Texture Packer, retain its atlas metadata and all page textures together.
2. Choose the platform-specific page size and format. Set padding between neighboring regions to prevent sampling across them. Disable rotation for Unity Canvas UI as specified by Unity. For other consumers, check that the atlas format and renderer understand rotated or tightly packed regions before enabling those settings.
3. Use Unity's Pack Preview or inspect the Spine packer's output to check for missing regions, unexpected pages, and padding. In the destination, inspect neighbor boundaries at the actual scale and mip levels and verify the references to the expected sprites or attachments.

[Unity Sprite Atlas settings](https://docs.unity.com/en-us/engine/6000.0/manual/unity2d/sprite/atlas/sprite-atlas-reference) · [Spine Texture Packer](https://esotericsoftware.com/spine-texture-packer)

## Power-of-two texture dimensions

Power of two describes each texture dimension separately. A `256 × 512` page has two power-of-two dimensions. A `300 × 512` page has one non-power-of-two (NPOT) dimension.

Check the target importer, platform, and texture format to decide whether the runtime texture or atlas page needs power-of-two dimensions. Small source images can retain their authored dimensions when packed into a compatible page. Inspect the actual imported width, height, aspect ratio, and runtime format after scaling, compression, and platform overrides.

[Unity texture import and NPOT behavior](https://docs.unity3d.com/6000.0/Documentation/Manual/ImportingTextures.html) · [Unity platform texture formats](https://docs.unity.com/en-us/engine/6000.0/manual/materials-and-shaders/textures/textures-getting-started/texture-compression-formats/texture-choose-format-by-platform)
