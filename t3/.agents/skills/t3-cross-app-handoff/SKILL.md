---
name: t3-cross-app-handoff
description: Plan and verify an asset handoff across two or more apps such as Photoshop, Spine, After Effects and Unity. Use when file/version/color/timing contracts cross app boundaries, not for a single-app task.
---

# Cross-app handoff

Input: source app/file, receiver app/project, expected use and all intermediate formats. Apply the relevant source and receiver skill for their internal mechanics; this skill owns the **contract between them**.

1. In an unfamiliar project, first find the editable source, the export or build command and the app versions in project settings, manifests or export metadata. Reproduce one existing export into a separate folder before changing anything.
2. Trace a single representative asset from editable source to runtime consumer. Record app/editor and runtime versions, export format, naming, dimensions, scale/pivot, coordinate origin, frame rate or event times, alpha mode, color profile/space and compression.
3. Define what is authoritative: layered PSD, Spine source, AE project, Unity prefab, or other file. Keep generated exports distinguishable and reproducible. Avoid silently overwriting either source or a checked-in generated artifact.
4. Write a compact handoff manifest with paths relative to the project, exact export settings, owner/consumer and expected visual checks. For missing facts, mark unknown rather than inventing a default.
5. Use a temporary export and import one representative asset through the real receiver. Check scaling, pivot, transparency, colors, ordering, animation length/events and playback in context. Fix the first failed boundary before automating batch export.

Verify the imported result against the agreed contract and record any fields that could not be checked. For a Spine export, match the editor and runtime versions, keep skeleton data, atlas, and page textures together, then exercise the relevant skins, clipping, deformation, and events in the receiver.
