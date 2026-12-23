---
name: t3-animation-fundamentals
description: Set timing, spacing, and readable key poses for game animation and visual effects. Choose easing and durations for game UI motion.
---

# Animation and VFX fundamentals

Identify the action the player needs to read and mark fixed moments such as input response, contact, a state change, or the end of a loop. Keep gameplay events aligned while editing visual keys.

## Timing and spacing

- **Timing** sets when a pose, pause, or event occurs. Place the main poses or effect states first and adjust their times to establish the rhythm.
- **Spacing** is the distance or change in property value between successive samples. Close samples read as slow movement, wider samples as fast movement. Use interpolation to change the spacing within a fixed duration. Choose linear for a constant rate, a hold for a deliberate step, or an eased curve for acceleration and deceleration.
- Check the path and silhouette in the receiving camera. Use anticipation when it improves readability without delaying necessary feedback. Let secondary movement support the main action and settle at a rate that fits the material and scale.

For game UI transitions, use the [easing and duration reference](references/ui-motion-easing.md) to choose a curve and check state clarity, input, and reduced motion.

## Visual effects

Tie the first readable cue to the event, establish where the effect draws attention, and clear the effect before it obscures another cue. Check the effect against representative backgrounds and in a scene with typical overlapping effects.

## Playback checks

- Play the result at the intended scale and timing. Check contact, holds, loop seams, and interruption where supported.
- Check that the exported frame rate, duration, transparency, and event markers agree with the consumer. Turn off unrelated channels briefly when isolating a jump or a timing mismatch.
- For Unity particles and shaders, use `t3-unity-vfx-shaders` for profiling and optimization.

See Adobe's [keyframe interpolation](https://helpx.adobe.com/after-effects/desktop/animate-in-after-effects/animation-keyframes/keyframe-interpolation.html) and [speed controls](https://helpx.adobe.com/after-effects/desktop/animate-in-after-effects/speed-between-keyframes/speed.html) for concrete examples.
