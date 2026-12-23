# A one-shot Unity Particle System in URP

Create a Particle System in a Unity scene using the project's URP renderer. Use the Inspector to configure a burst of textured billboards and test how it overlaps a scene sprite.

## Set up the modules

| Module | Settings to try | What to observe |
| --- | --- | --- |
| Main | Turn off `Looping`. Set `Start Lifetime`, `Start Speed`, and `Start Size`. Use `Local` simulation space to follow the emitter or `World` to leave existing particles in the scene when it moves. | The burst finishes and behaves as intended if the emitter moves. |
| Emission | Set `Rate over Time` to zero and add a Burst at time zero. | Each play produces a single pulse and the particle count returns to zero. |
| Shape | Use a Cone for a directed spread and point the emitter at the test target. | The spawn volume and direction read in the Game view. |
| Color over Lifetime | Add a gradient with alpha that fades near the end. | Particles soften before disappearing. |
| Renderer | Use Billboard render mode and assign the URP particle material. | The material and texture render correctly from the intended camera. |

For a controlled trigger, turn off `Play On Awake` and call `ParticleSystem.Play()`. Calling `Play()` while the system is already playing leaves it running. To restart from zero on a repeated trigger, stop with `StopEmittingAndClear` before playing again. Test the intended behavior both during playback and after the system finishes.

[Unity Main module](https://docs.unity.com/en-us/engine/6000.0/manual/visual-effects/particle-systems/particle-system-modules/part-sys-main-module) · [Emission](https://docs.unity3d.com/6000.0/Documentation/Manual/PartSysEmissionModule.html) · [Shape](https://docs.unity3d.com/6000.0/Documentation/Manual/PartSysShapeModule.html) · [Color over Lifetime](https://docs.unity3d.com/6000.0/Documentation/Manual/PartSysColorOverLifeModule.html) · [ParticleSystem.Play](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/ParticleSystem.Play.html)

## Material and sorting

1. Create a material that uses URP's `Particles/Unlit` shader under `Universal Render Pipeline`. Choose `Transparent` and `Alpha` blending for a textured puff. Assign the texture to `Base Map` and put the material in the Particle System's Renderer module. Compare the color and opacity on a bright and a dark surface.
2. For overlap with other scene objects, check the Renderer module's Sorting Layer and Order in Layer along with the camera's transparency sorting. `Sort Mode` orders particles within a system. `Sorting Fudge` biases sorting of the entire system relative to other transparent objects.
3. Move the emitter across a neighboring sprite with the production camera settings. If sorting appears wrong, check the layer, order, and depth relationship in Frame Debugger. If the effect shows pink, check shader compatibility with the active render pipeline and any compile errors.

[URP Particles Unlit](https://docs.unity3d.com/6000.0/Documentation/Manual/urp/particles-unlit-shader.html) · [Unity Renderer module](https://docs.unity.com/en-us/engine/6000.0/manual/visual-effects/particle-systems/particle-system-modules/part-sys-renderer-module)
