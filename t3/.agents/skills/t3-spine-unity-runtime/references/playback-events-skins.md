# Playback, events, and skins

## Mix and track

1. Use the initialized component's `AnimationState`. Set the base clip on track `0` with `SetAnimation`. Use `AddAnimation` to queue a clip on a track and set its loop flag and delay. Call `SetAnimation` on the state change to avoid restarting the clip on every update.
2. Set the asset's default mix duration and, where necessary, a custom mix for a specific pair of clips. Check the transitions in each direction since the pair is ordered.
3. For an overlay, use a higher track with a clip keyed on the properties it should influence. Check how it affects the base motion while both play. Use `SetEmptyAnimation` to mix the overlay out and verify that the expected underlying pose returns.
4. Test a full loop, a queued one-shot, and a new request during a mix. Observe the track entries and pose after the transitions.

[Spine animation state and tracks](https://esotericsoftware.com/spine-applying-animations) · [spine-unity mix settings](https://esotericsoftware.com/spine-unity-assets)

## Events and callbacks

1. Key an event in the Spine animation for a cue such as a sound or effect. Subscribe to `AnimationState.Event` for events across tracks or `TrackEntry.Event` for a particular queued entry. Match the event by name in the handler.
2. Use `Complete` for an elapsed animation duration and check loop behavior. Use `End` when entry removal matters, including after an interruption and mixing out. Keep the handler from recursively starting animations from a global `End` callback. Unsubscribe state-level listeners when their owner is disabled or disposed.
3. Record the event count when the clip plays normally, loops, and mixes out before and after the keyed time. Inspect the outgoing entry's `EventThreshold` when a crossfade changes which cues arrive. Release references to entries after `Dispose`.

[Esoteric spine-unity events and mixing](https://esotericsoftware.com/spine-unity-events)

## Change skin

1. Check that the skin exists in the imported skeleton data. Set it on the active `Skeleton` using `SetSkin`. Reset slots to their setup pose when you want the new skin's default attachments. The C# method is `SetupPoseSlots` in 4.3 and `SetSlotsToSetupPose` in 4.2.
2. Let the animation state reapply animated attachment keys. If the preview must update before the next animation tick, apply the current state when appropriate. Apply custom attachment overrides after the setup and animation steps when they must win.
3. Switch skins during idle and during a clip that swaps attachments, then switch back. Inspect for stale parts, missing regions, and changes to clipping, order, or material behavior in the selected renderer.

[Spine runtime skins](https://esotericsoftware.com/spine-runtime-skins) · [spine-unity 4.3 components](https://esotericsoftware.com/spine-unity-main-components-4.3) · [spine-unity 4.2 components](https://esotericsoftware.com/spine-unity-main-components-4.2)
