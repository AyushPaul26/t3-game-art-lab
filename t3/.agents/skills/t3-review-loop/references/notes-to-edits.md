# From a note to a key

Find the cause on the marked frames before changing a value. Change one cause, then play the clip at 1x.

| The note says | Look at | Try first | It worked when |
| --- | --- | --- | --- |
| Stiff, moves as one piece | Do the follower's extremes fall on the same frame as its driver's? | Move the follower's extremes 2-4 frames later per joint, and let the last joint travel furthest | The tip is still moving when the body turns back |
| Floaty | Is the contact or the push visible? Does every arrival ease out? | Speed up into the contact, stop on it, and ease only the recovery | The contact frame can be named by someone watching once |
| Too heavy, slow to react | How many frames pass between the cause and the first change? | Shorten the lead-in, keep the peak pose | The response reads on the event frame |
| Weak | Is the peak pose clear as a still? | Push the pose or hold it 2-3 frames longer before adding speed | The peak reads at game size |
| Busy | Do several parts peak together? Are there reversals without a reason? | Remove one reversal or delay one part | The main action is noticed first |
| Jumps | Compare the frame before and after. One stray key, or a missing one? | Delete the stray key before smoothing anything | `check` no longer lists the frame |
| Does not loop | First and last key, then the speed across the seam | Match the value, then the direction of travel | No `loop-seam` or `loop-speed` |

## Keep the edges of a mark still

A Bezier segment that starts before the marked range also bends inside it. Put the first change after a key that lies on or inside the mark, and keep that key's value. `splice_at_key` in `lab/tools/animation-authoring` keeps everything before a key exactly as it was. At a turning point the speed is zero, so a join there does not show.

## Keep facts and wishes apart

- A defect (a fold, a gap, a jump) has a cause in the file. Find it. Do not ask the person to diagnose it.
- A wish ("softer") is a direction. Choose one change that serves it, and say which one you chose.
- A question ("why does it dip here?") asks for an answer, not an edit.
- "The start is good" protects the start. It says nothing about the end.
