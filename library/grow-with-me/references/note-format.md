# Note format

One file per fact in `$HOME/.claude/memory/notes/`, named with a short kebab-case slug that starts with its topic (`comm-…`, `env-…`, `design-…`), so related notes sort together.

**Strict template:** always use these frontmatter keys and values. `grow.mjs` parses `name`, `description`, `type`, `weight`, `status`, `until`, `seen` and `review`; a missing or misspelled value breaks the index or the `status` lints. The body wording is yours.

```markdown
---
name: commands-one-at-a-time
description: One line under ~60 characters, specific enough to decide from the index whether to open it
type: user | feedback | environment | business | decision | reference | lesson
weight: policy | verified | evidence
status: active | closed
scope: global
since: 2026-08-21            # when it became true, or was first seen
until:                       # only when closed
source: where it came from — the user's words in a session, a file path, another agent's memory, a test run
seen: 2                      # how many separate times it has held; bump it, with the date in the body
review: 2026-12-19           # optional; for facts that age (tool versions, prices, connector state)
---

The fact, in one to three sentences. Prefer the user's own words to a paraphrase: paraphrase drifts.

**Why:** the reason. It outlives the rule and tells a future session how far the rule stretches.

**How to apply:** what to actually do, and any exception already found. Link related notes with [[their-name]].
```

## Weight

- `policy`: the user stated it, confirmed it, or it is written in a file they maintain as their rules. Its one line goes into `PLAYBOOK.md` and into the vault's preferences note in the same turn the note is written.
- `verified`: a machine or tool fact you checked yourself (you ran the command and saw the result). It goes under "This machine" in the playbook, always with a `review:` date, and is re-checked rather than asked about. One fact per note: a new discovery gets a new `env-…` note.
- `evidence`: you observed a preference or pattern, or another agent's memory reports it. It stays out of the playbook. The body says what would make it a rule ("if it shows up a third time, ask").

Feedback, decision and lesson notes always carry a **Why:** line. When the user gave no reason, write "not given" rather than inventing one.

## Closing a note

```markdown
status: closed
until: 2026-09-19
```
and a first line in the body: `Closed 2026-09-19: pip now works (checked with python -m pip --version). Replaced by [[env-pip-works-now]].` Keep the rest as it was. If the replacement is small, it is fine to keep one active note with a short "History" line instead of two files.

## Good and bad

Good: "Run local commands one at a time; do not chain with && or &. Why: chained commands hide which step failed and wasted time when one hung."

Two more input -> note pairs. Illustrative only, not real memory; a default to imitate, not a fixed wording:

- Input: the user says "no emojis in reports, I told you on the other project too". Note: `comm-no-emojis-in-reports`, type `feedback`, weight `policy`, body "No emojis in reports. **Why:** not given. **How to apply:** every written deliverable; stated in two projects." Plus its line in `PLAYBOOK.md` and in the vault preferences note, in the same turn.
- Input: a CLI fails with "not recognized", and calling it through its runtime (`python -m <tool>`) works. Note: `env-<tool>-via-python-m`, type `environment`, weight `verified`, `review:` about three months out, body "Call it as `python -m <tool>`; the bare command is not on PATH (checked with `python -m <tool> --version`). **How to apply:** re-check on the review date instead of asking the user."

Bad: "User was annoyed about commands." (no fact, no why) · "Fixed the importer bug in catalog.ts" (the repository records that) · a note holding four decisions (cannot be closed cleanly when one changes) · anything with a token, password or another person's private details.

## The other files

Layouts below are defaults, except where the script parses them (marked strict).

- `USER.md`: a portrait in bullet points. Who they are, how they write, how they work, what they are building, what they want. Max 2,500 characters. No rules here.
- `PLAYBOOK.md`: confirmed rules only, grouped (talking, working, this machine, remembering), one line each, the detail in a note. Max 4,500 characters.
- `journal/<YYYY-MM>.md` (heading strict: `status` reads the `## YYYY-MM-DD` date): `## <date> · <project> · <topic>` then Did / Learned about the user / Learned about working here / Changed in memory / Open.
- `skill-ideas.md` (strict: `status` counts `- ... seen: <n>` lines): `- <workflow>. Seen in: <where (date)>. seen: <n>` under "Watching"; moved to "Became skills" with the skill name.
