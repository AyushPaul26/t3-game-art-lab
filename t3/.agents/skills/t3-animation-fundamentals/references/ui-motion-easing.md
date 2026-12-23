# Easing for game UI

Identify which state change the player needs to see. Mark when the first visible response starts and when the new state becomes usable.

## Choose a curve

On an easing graph, the horizontal axis is elapsed time from 0 to 1. The vertical axis is progress from the start value to the target value. A steeper slope changes the property faster at a fixed duration. [W3C easing curves](https://www.w3.org/TR/css-easing-1/)

| Curve | Motion | When to use it |
| --- | --- | --- |
| Ease-in | Starts slowly and speeds up. | A dismissed panel moves offscreen. |
| Ease-out | Changes quickly at first and slows near the target. | A tooltip appears or a menu slides into place. |
| Ease-in-out | Starts and ends gently, with faster change in the middle. | A selection marker moves between two visible items. |
| Overshoot (ease-out back) | Goes past the target and returns to it. | A decorative reward badge scales up with a brief accent. |
| Bounce (ease-out bounce) | Reaches the target, then makes smaller rebounds before settling. | A decorative icon needs a sense of landing. |

Back curves can go beyond the start or target depending on the variant. Check the graph in your tool, keep overshoot on visual properties that can exceed the target safely, and preview for clipping. [Back and bounce diagrams](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/graphics-multimedia/easing-functions)

## Duration quick reference

Use these approximate ranges as starting points for the visual transition. Favor the shorter end for frequent actions and short travel. Check longer transitions at the intended display size. The ranges are adapted from [public UI motion guidance](https://www.carbondesignsystem.com/building-blocks/foundations/motion/overview).

| UI action | Duration | Starting curve |
| --- | --- | --- |
| Button press or toggle feedback | 60–120 ms | Ease-out |
| Focus or selection highlight | 90–160 ms | Ease-out |
| Tooltip or small panel exit | 100–180 ms | Ease-in |
| Toast or small panel entry | 150–240 ms | Ease-out |
| Dialog opening | 180–320 ms | Ease-out |
| Full-screen menu transition | 240–380 ms | Ease-in-out |

Start visible feedback on the triggering input. Set how long a message stays readable independently of its entrance and exit.

## Playback checklist

- **State clarity.** At normal speed and with motion disabled, check that players can tell what changed, where focus is, and what they can do next. Keep a visible state cue after motion ends.
- **Input.** Keep valid actions responsive while visuals settle. Try repeated input, reversal, and dismissal during the transition. Retarget from the current visual value and verify focus and modal input behavior.
- **Reduced motion.** Honor the game setting and supported system preferences. Replace nonessential travel, bouncing, and shaking with an immediate state change or brief fade where appropriate. Check that information and actions are available in both modes. [W3C guidance on motion from interactions](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html)
- **Consistency.** Reuse curve and duration choices for similar actions. Compare related controls at game scale and check that they settle cleanly into their intended states.
