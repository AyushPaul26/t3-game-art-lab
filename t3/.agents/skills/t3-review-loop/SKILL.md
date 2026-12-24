---
name: t3-review-loop
description: Make or revise a Spine 4.2 clip with a person approving the look - short brief, numeric checks, 1x video, marks on exact frames, an edit limited to those marks, proof that the rest did not move, handoff. Use for a new clip, a note such as "the tail is too stiff here", or a revision that must keep approved parts.
---

# Review loop for a Spine clip

The person decides how the clip looks. You prepare it, run the checks and change what they marked. You never write an approval, and you never widen a note into a redesign.

Commands run from the repository that contains `t3lab` (`.\t3lab` on Windows, `./t3lab.sh` elsewhere). `CLIP` is the clip name. Add `--loop` when it repeats. The [lantern example](https://github.com/tuantt-lab/t3-game-art-lab/tree/main/examples/lantern) runs the whole loop on a sample.

## 1. Brief

Write five lines before touching a key: what the viewer must read, where it plays and how large, length and whether it loops, what must not change (game events, hit times, approved clips), and what counts as done. Ask only when an answer would change the result. A clear small note needs no brief: go to step 5.

Done when each line can be checked by looking at the clip or the file.

## 2. Build or edit

Work on a new file beside the original and keep every earlier version. Block the main poses first, then timing, then the parts that follow. For editing keys as numbers, use the helpers in `lab/tools/animation-authoring`.

## 3. Check before anyone looks

```sh
t3lab run review-loop/loop check FILE.json --clip CLIP --loop
```

- `error` (mesh fold, weight sum, loop seam): fix it.
- `warn` (effect over the body, pop, order flicker, loop speed): look at the frame. Fix it, or keep it and say why. A fast accent can be a correct `pop`.
- `NOT CHECKED`: the file uses features the sampler does not evaluate. Tell the person.

Done when no error is left and every warning has a reason.

## 4. Show it at real speed

```sh
t3lab run spine-preview/preview FILE.json --anim CLIP --output REVIEW_FOLDER
t3lab run review-loop/loop page FILE.json --clip CLIP --loop --preview REVIEW_FOLDER
```

Watch the video yourself first. Then give the person `REVIEW_FOLDER/review.html`. They stop on a frame, draw a box, write a note and download `FILE-marks.json`, or press Approve and download `FILE-approval.json`. If the preview tools are missing, say so. A still image does not show timing.

## 5. Change only what was marked

```sh
t3lab run review-loop/loop brief FILE.json FILE-marks.json
```

Read the note next to the frame, then use [notes to edits](references/notes-to-edits.md) to find the cause. Edit the listed bones inside the listed frames and save a new file. A bone that also moves an unmarked part stays as it is. When the note cannot be met inside the marks, stop and ask for a wider mark.

If a note came as text without marks, name the version, frames and part you understood, and wait for a yes when any of the three is a guess.

## 6. Prove the rest did not move

```sh
t3lab run review-loop/loop compare OLD.json NEW.json OLD-marks.json
```

`OUTSIDE` means an unmarked part or frame changed: undo that. `MISSED` means a mark had no effect. Repeat steps 3 and 4 on the new file. After three rounds on the same note, stop tuning and ask what the person sees.

## 7. Hand off

```sh
t3lab run review-loop/loop handoff NEW.json --clip CLIP --loop --approval NEW-approval.json --images IMAGES --preview REVIEW_FOLDER --output HANDOFF_FOLDER
```

It refuses an approval made for another version. Report what changed, what was checked, and what nobody has checked yet. The receiving game is always on that last list until someone plays the clip there.
