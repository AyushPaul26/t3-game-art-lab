# Common After Effects expressions

On the intended property, hold Alt (Windows) or Option (macOS) and select the stopwatch. Enter the expression, then scrub the composition to check the evaluated value. `time` is composition time in seconds and `value` is the property's value before applying the expression.

| Property | Expression | What to check |
| --- | --- | --- |
| Rotation | `value + 30 * (time - inPoint)` | The layer starts at the base rotation at its In point and adds 30 degrees per second. |
| Opacity | `ease(time - inPoint, 0, 0.4, 0, 100)` | Opacity rises from 0 to 100 over 0.4 seconds after the layer starts. `linear` gives a constant rate between the endpoints. |
| Position | `wiggle(2, 10)` | The existing position receives variations with a frequency of two wiggles per second and an amplitude of ten position units. |
| Keyframed one-dimensional Rotation | `loopOut("pingpong")` | With at least two keys, the segment plays back and forth after the last key through the end of the layer. Use `cycle` for a repeating forward segment and check the join. |

Choose an expression that produces the type the property expects. For example, Opacity takes a number and a regular 2D Position takes two coordinates. With separated Position dimensions, each property takes one number. If an expression errors, inspect the property's expression warning and check any referenced layer or effect names. Preview before and after the expression to confirm it affects the intended property.

[Adobe expression basics](https://helpx.adobe.com/after-effects/desktop/work-with-expressions/expression-basics/expression-basics.html) · [Adobe expression language reference](https://helpx.adobe.com/after-effects/desktop/work-with-expressions/expression-language-reference/expression-language-reference.html)
