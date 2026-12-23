# Install, import, and render Spine in Unity

## Install a compatible runtime

1. Find the Spine Editor major and minor version that exported the skeleton. Choose a matching spine-unity release supported by the installed Unity version. Check the package and migration instructions before moving an existing project across Spine versions.
2. Install the official `.unitypackage` with `Assets > Import Package > Custom Package`, or install `spine-csharp` and `spine-unity` through `Window > Package Manager` using the matching Git URLs from Esoteric Software. For a Git installation, use the same runtime revision for both packages. The examples package is optional.
3. Let Unity recompile and review the Console before importing art. For world-space rendering in URP, check Esoteric's URP shader extension and its installation method. The Git-based URP extension expects both runtime packages to be installed through Package Manager.

[Esoteric spine-unity installation](https://esotericsoftware.com/spine-unity-installation) · [Spine version matching](https://esotericsoftware.com/spine-versioning)

## Import one asset set

1. Put the Spine `.json` or `.skel.bytes`, `.atlas.txt`, and all atlas page PNGs in the Unity project's `Assets` folder. Use the runtime version's recommended export and alpha workflow. Linear Unity projects use the documented straight-alpha atlas workflow.
2. Let the importer create the skeleton data asset, atlas asset, and page materials. In the `SkeletonDataAsset` Inspector, verify the atlas reference, import scale, default skin, and one animation in Preview. If a part is missing, check the atlas page list and region names against the exported set.
3. In a scratch scene, instantiate the asset and check the actual material, origin, scale, and alpha edges. Use the Console to resolve import or shader errors before evaluating playback.

[Esoteric spine-unity assets and alpha settings](https://esotericsoftware.com/spine-unity-assets)

## Select the renderer

| Destination | Setup | Verify |
| --- | --- | --- |
| Scene object | Drag the `SkeletonDataAsset` into the scene and choose `SkeletonAnimation`. In 4.3 this creates `SkeletonRenderer` to draw the skeleton and `SkeletonAnimation` to animate it. In 4.2 the `SkeletonAnimation` component inherits rendering behavior. | Check the relevant material, sorting layer, and Order in Layer against neighboring scene objects. |
| Unity UI Canvas | Instantiate the asset as `SkeletonGraphic (UI)` under a Canvas. In 4.3, `SkeletonGraphic` draws the skeleton and `SkeletonAnimation` drives animation. In 4.2, `SkeletonGraphic` also exposes its own `AnimationState`. | Use CanvasRenderer-compatible Spine materials. Check RectTransform bounds, masks, hierarchy sorting, and any CanvasGroup fade. |

For UI, start with a single atlas page where possible. If the skeleton needs multiple pages, enable `Multiple CanvasRenderers` and check rendering and draw events with the mask and blend modes used by the UI.

[Spine components in 4.3](https://esotericsoftware.com/spine-unity-main-components-4.3) · [Spine components in 4.2](https://esotericsoftware.com/spine-unity-main-components-4.2)
