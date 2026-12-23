# Export and import checklist

## Spine skeleton and atlas

- [ ] Match the Spine Editor export major and minor version to the spine-unity runtime. Export JSON or binary data and pack the texture atlas. Use `.atlas.txt` for the atlas and `.skel.bytes` for Unity binary skeleton data.
- [ ] Keep the skeleton data, atlas, and every PNG page together. Match straight or premultiplied alpha to the receiving runtime's texture and material settings. Follow the spine-unity straight-alpha workflow for a Linear Unity project.
- [ ] Import the set into a Unity project with spine-unity installed. Check that the generated SkeletonData Asset references the atlas, preview a clip, and inspect the actual renderer at the intended size and on representative backgrounds.

[Esoteric Software export and import guide](https://esotericsoftware.com/spine-unity-assets) · [Spine versioning](https://esotericsoftware.com/spine-versioning)

## After Effects PNG sequence

- [ ] Set the composition dimensions and frame rate. Add the composition to Render Queue and choose the intended duration in Render Settings. For a partial export, set the work area and select that range.
- [ ] Set Output Module to `PNG Sequence`, include `RGB + Alpha` for transparent frames, and check that the composition background is transparent where required. Choose a destination with a consistent numbered filename pattern.
- [ ] Check the first and last frames, the count and ordering, and translucency over light and dark backgrounds. Set the consumer's playback rate explicitly and check the resulting duration or loop in Unity.

[Adobe still-image sequence export](https://helpx.adobe.com/after-effects/desktop/render-and-export/render-and-export-images/rendering-exporting-still-images-still.html) · [Adobe Render Queue and Output Modules](https://helpx.adobe.com/after-effects/using/basics-rendering-exporting.html)

## Unity pivot and scale

- [ ] For Unity Sprites, set `Pixels Per Unit` and pick a pivot in the Sprite Editor. For a frame sequence, keep a fixed canvas around the moving art or align the individual pivots to the same reference point after cropping.
- [ ] For Spine, check the SkeletonData Asset's scale and the skeleton origin in the source. Compare a reference point on the imported art with the scene object that positions it.
- [ ] In the receiving scene, compare the visible result against a known UI or world reference. Step across frames that change the art bounds and watch for jumps, then rotate or scale around the intended pivot.

[Unity Sprite import settings](https://docs.unity3d.com/6000.0/Documentation/Manual/texture-type-sprite.html) · [Esoteric Software SkeletonData Asset](https://esotericsoftware.com/spine-unity-assets#skeleton-data-asset)
