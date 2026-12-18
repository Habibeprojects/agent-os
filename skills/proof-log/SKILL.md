---
name: proof-log
description: Appends the owner's daily proof-log line (BUILT · LEARNED · NEXT) to the OS and, when reachable, his Obsidian daily note. Use when he says "log it", "proof log", "what did I do today", at end of day, or from os-close.
model: haiku
---
# proof-log
**Real facts only, no client-private details** — these lines may feed public content.

1. Collect from the session, or ask one question: what was BUILT/shipped, what was LEARNED, what is NEXT.
2. Append to `memory/proof-log.md`: `YYYY-MM-DD · <project> · BUILT … · LEARNED … · NEXT …` (one line, specific nouns and numbers).
3. Obsidian vault reachable (path in `areas/ops.md`) → add the same line under `## Proof log` in today's daily note.

Example
- Input: "fixed the RTL menu on Client A's site and learned Tailwind logical props"
- Output: `2026-11-16 · Client A · BUILT RTL menu fix (AR) · LEARNED Tailwind ms-/me- logical props · NEXT test on iPhone Safari`
