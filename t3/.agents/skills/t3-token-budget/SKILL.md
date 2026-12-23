---
name: t3-token-budget
description: Manage context and token usage in AI-assisted art, animation, and VFX work. Load relevant skills and excerpts, choose a model, and preserve evidence across sessions.
---

# Token usage for art and animation tasks

1. Define the output and how to check it. Load the skill and excerpts that apply to the current step. Keep shared rules in one place and give file locations for evidence.
2. Use a script for deterministic work and a lower-cost model for bounded reading or classification where sample results meet the criteria. Group recurring independent requests when practical.
3. Preserve a stable reusable prompt prefix when supported. Check usage if available. When context is long or the task changes, use the [handoff template](references/handoff-template.md) to preserve decisions and reopen only the relevant sources.

[Token efficiency guide](https://github.com/tuantt-lab/t3-game-art-lab/blob/main/docs/token-efficiency.md)
