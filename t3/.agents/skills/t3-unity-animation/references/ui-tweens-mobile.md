# UI tweens and mobile animation profiling

## UI transition with DOTween

For a Unity UI panel, use the installed DOTween version to interpolate `CanvasGroup.alpha` for a fade or `RectTransform.anchoredPosition` for a slide. Confirm the project has the required package and UI support before choosing its tween API. The Unity Asset Store lists the package and publisher. [DOTween on the Unity Asset Store](https://assetstore.unity.com/packages/tools/animation/dotween-hotween-v2-27676)

1. Define the visible and hidden end values and which states accept input. `CanvasGroup` exposes opacity, interactability, and UI raycast blocking as separate controls. For a slide inside a layout, target a child whose position the layout does not drive.
2. Give the panel one owner for the animated property. On a repeated or reversed request, stop or replace the active tween and start from the current value. Remove the panel's active tween when it is disabled or returned to a pool.
3. Set the end value and input state for the final request. Test rapid open and close, disabling mid-tween, and a size or orientation change. A hidden panel should behave according to its intended input policy, including whether pointer events pass through it.

[Unity Canvas Group](https://docs.unity3d.com/Packages/com.unity.ugui@2.0/manual/class-CanvasGroup.html) · [RectTransform anchored position](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/RectTransform-anchoredPosition.html)

## Mobile profiling

1. Connect Unity Profiler to a Development Build on a representative target device. Record a baseline in a repeatable scene with its normal visible and offscreen object counts. Capture CPU Timeline samples during playback, including animation work, UI or rendering work if relevant, and GC allocations.
2. Pick a change supported by the baseline. For an Animator evaluating offscreen objects, test a suitable `Culling Mode` and exercise offscreen state, cue delivery, and the first visible frame after re-entry. When controllers use layers that contribute no motion, check their weights and retain the layers needed by the state design.
3. For a UI transition that causes layout work, isolate the animated property or child and check the corresponding Profiler samples. With the same build settings, device, scene, and interaction, compare representative and slow frames with the baseline.
4. Report the measured frame costs and verify playback in the target-device build. Document any animation, input, or cue behavior affected by culling or interruption.

[Unity animation optimization](https://docs.unity3d.com/6000.0/Documentation/Manual/MecanimPeformanceandOptimization.html) · [Collecting Profiler data](https://docs.unity3d.com/6000.0/Documentation/Manual/profiler-profiling-applications.html)
