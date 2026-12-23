# Animator, Blend Trees, Timeline, and Animation Events

These steps use the Unity 6.0 Manual and Timeline 1.8 documentation. Check the package version in the receiving project before following editor steps.

## Animator Controller

1. Create an Animator Controller, assign it to the object's Animator, and add Animation Clips as states. Set the default state to the animation expected on entry.
2. Add parameters that match the state input. For example, use a float for speed, a bool for a sustained mode, and a trigger for a one-shot request. Connect states with transitions and set conditions on those connections.
3. Set `Has Exit Time` when the transition should wait for a point in the source state's normalized playback. Inspect `Fixed Duration` to determine whether transition duration is in seconds or normalized source time. Set interruption rules when input can change while blending.
4. In Play Mode, watch the states and parameter values in Animator. Exercise the default state, every outgoing transition, a return to the default state, and a second input during the transition. Check for late responses, unexpected restarts, and clips that fail to exit.

[Unity Animator Controller](https://docs.unity3d.com/6000.0/Documentation/Manual/class-AnimatorController.html) · [Transition properties and interruption](https://docs.unity3d.com/6000.0/Documentation/Manual/class-Transition.html)

## Blend Tree

1. Create a Blend Tree state. Use 1D for a single continuous input such as speed, or a 2D blend type that fits the two inputs and motion samples.
2. Assign clips and place thresholds or 2D positions in the same units as the parameters the game writes. Use compatible clips and line up recurring contacts at similar normalized times when blending cyclic locomotion.
3. Preview the tree at sample positions and between them. Sweep the same values in Play Mode in both directions. Watch contact, pose continuity, and direction at those intermediate values.

[Unity Blend Trees](https://docs.unity3d.com/6000.0/Documentation/Manual/class-BlendTree.html)

## Timeline

1. Create a Timeline asset for a scene object with a Playable Director. Bind each Animation Track to its intended Animator and assign its clips. Add Audio or Signal tracks for cues that belong to the sequence.
2. Scrub the Timeline window to check clip alignment and overlaps. Press Play in the scene and exercise start, end, stop, and replay. Compare the object's pose at the end with its intended state. Check the Director's Wrap Mode and track bindings when it differs.
3. For a Signal Track, link the emitter's signal asset to a reaction on its bound Signal Receiver. Verify the reaction with the scene instance that ships.

[Timeline tracks and bindings](https://docs.unity3d.com/Packages/com.unity.timeline@1.8/manual/trk-add.html) · [Playable Director](https://docs.unity3d.com/Packages/com.unity.timeline@1.8/manual/playable-director.html)

## Animation Events

1. Add an event at the cue frame in the Animation window, or in the Animation import settings for an imported clip. Set its function to the matching method on a component attached to the animated GameObject. If passing a parameter, use the supported type the receiver declares.
2. Play the clip at runtime and record the cue count and its timing relative to the pose. Repeat with a loop, a transition that crosses the cue, and an interruption before it. For signals that must reach gameplay even when a clip is interrupted, drive the gameplay state from its own logic and use the event for presentation.

[Unity Animation Event API](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/AnimationEvent.html) · [Events on imported clips](https://docs.unity3d.com/6000.0/Documentation/Manual/AnimationEventsOnImportedClips.html)
