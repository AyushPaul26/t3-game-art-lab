---
name: t3-unity-animation
description: Build and verify Unity animation with Animator Controllers, Blend Trees, Timeline, Animation Events, and UI tweens. Profile mobile playback and check incoming Spine and PNG sequence assets.
---

# Unity animation

Identify the Unity and package versions, the animated properties, the object that owns playback, and the runtime states that must work. Use a disposable object or scene to check one representative clip before wiring the full set.

| Task | Use |
| --- | --- |
| Switch between clips from gameplay state | Animator Controller states, parameters, and transitions |
| Blend motions as a numeric input changes | Blend Tree with clips that have compatible timing |
| Coordinate animation, audio, and signals across objects | Timeline asset bound to a Playable Director in the scene |
| Trigger a visual or audio cue at a point in a clip | Animation Event with a receiver on the animated object |
| Interpolate a UI property from a state change | A UI tween with explicit ownership and interruption behavior |

1. Build one state change or cue using the [Animator and Timeline guide](references/animator-timeline-events.md). Observe entry, exit, loop, and interruption in Play Mode.
2. For UI, exercise repeated input and layout changes. For mobile, collect comparable profiles on a target device. Follow the [UI tween and profiling guide](references/ui-tweens-mobile.md).
3. If the animation uses external assets, verify versions, alpha, time range, scale, and pivot with the [export and import checklist](references/asset-export-checklist.md).

Record the scene, target device if used, input sequence, and observed outcome. Report playback checks and performance measurements at the conditions under which they were collected.
