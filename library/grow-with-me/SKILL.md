---
name: grow-with-me
description: Maintains long-term memory and self-improvement across every project and session, in the spirit of the Hermes agent. Keeps one global memory of who the user is, how they want to work, what failed, what the machine is like and which workflows keep repeating, and turns repeated workflows into new skills. Use whenever the user says remember this, don't forget, you forgot, I already told you, again, like last time, forget that, that's wrong, what do you know about me, what did you learn, update or upgrade memory, grow with me; whenever the user corrects Claude or states a preference that applies beyond the current task; when Claude discovers something about the machine or tools the hard way; when starting work in a project not yet seen this session; and at the end of any substantial session to reflect and save what was learned. Also use to consolidate memory, promote project lessons to global memory, and review skill ideas.
---

# Grow with me

One global memory in `$HOME/.claude/memory/`, loaded in every session, so the user never teaches the same thing twice. (Claude Code's own memory is per project; a lesson learned in one project is invisible in the next.)

## Must hold (read these even if nothing else survives)

1. **Capture in the same turn.** Sessions can end without warning; waiting for the end is how memories get lost.
2. **Tell the user in one line what you saved** ("Saved to memory: one command at a time, no chains"). They should never be surprised by what you remember.
3. **Never save** secrets or tokens of any kind, personal data about third parties, file contents, what the repository already records, the current task's state, or anything the user called temporary.
4. **A `policy` note gets its line in `PLAYBOOK.md` and in the vault's preferences note in the same turn** (path in a reference note you create about your shared vault (for example `shared-brain-obsidian-graphify`)). Tell the user a graph update is due; **do not run it, it costs money.**
5. **Observed preferences wait as `evidence`.** Never promote to the playbook on your own: a wrong rule there steers every future session.
6. **Close, do not delete,** a note that stopped being true. Delete only a note that was false from the start.
7. **Never edit other agents' memory** (section 4). Read them only.
8. **Never drop a confirmed rule to save space.** Shorten it instead.
9. **Keep `USER.md` and `PLAYBOOK.md` clean:** no third-party names or details (they load into every session and every subagent), no exact version numbers (they go stale; keep them in a note with a `review:` date).

## Which section?

| Situation | Go to |
|---|---|
| Starting work, "again", "like last time", "I already told you" | 1. Recall |
| A correction, preference, decision, machine fact or failure just happened | 2. Capture (+ 3. Weights) |
| "Forget that", "that's wrong", "I changed my mind" | 4. Close or change |
| Final message of a session that did real work | 5. Reflect |
| `status` flags `[OVER]`, unreviewed memories, stale notes; "consolidate memory" | 6. Consolidate |
| A workflow repeated, or "give me the reusable version" | 7. Skills |
| "What do you know about me?" | 8. Answer |
| `status` says the memory folder or wiring is MISSING | [references/first-time-setup.md](references/first-time-setup.md) |

## Files and helper

`USER.md` (who the user is), `PLAYBOOK.md` (confirmed rules) and `INDEX.md` (one line per note) are imported by `$HOME/.claude/CLAUDE.md`, so they are normally already in context. Subagents often do not receive them: if they are missing from your context, read the three files from disk. Everything else is read on demand. Note and file shapes: [references/note-format.md](references/note-format.md).

Helper script (read-only except for `INDEX.md` and the harvest ledger). Write the path with `$HOME`, which works in PowerShell and Git Bash; `~` fails in PowerShell. Run these exactly:

```bash
node "$HOME/.claude/skills/grow-with-me/scripts/grow.mjs" status
node "$HOME/.claude/skills/grow-with-me/scripts/grow.mjs" search <words> [--projects]
node "$HOME/.claude/skills/grow-with-me/scripts/grow.mjs" index
node "$HOME/.claude/skills/grow-with-me/scripts/grow.mjs" harvest
node "$HOME/.claude/skills/grow-with-me/scripts/grow.mjs" harvest --mark <file> [<file> ...]
```

## Needs

- Node.js 18 or newer (the script uses only built-in modules, no npm install): `winget install OpenJS.NodeJS.LTS`
- Optional: `graphify` for the Obsidian vault graph (see a reference note you create about your shared vault (for example `shared-brain-obsidian-graphify`)). Never run a graph update from this skill; the user decides, because it costs money.

## 1. Recall, before acting

The playbook is already loaded: follow it without announcing it. Open notes when:

- you start work in a project, or on a kind of task, that an INDEX line mentions
- the user says "again", "like last time", "as we agreed", "you know how I like it"
- you are about to choose a tool, a workflow or a style where a preference could exist
- something fails in a way that smells like the machine (shell, hooks, PATH, a connector)

Search with the user's own words. One broader query if the first finds nothing, then proceed without memory. When the user says they already told you ("I told you this in another project"), add `--projects`: it also searches every project's own memory, where lessons saved before this global memory existed live. Found there: promote it now. Found nowhere: save it now and say honestly you had no record of the first time. Skip recall for self-contained questions: it costs context and buys nothing.

For the user's projects, decisions and research, the Obsidian vault is the deeper source: a reference note you create about your shared vault (for example `shared-brain-obsidian-graphify`) says how to query it.

## 2. Capture, the moment it happens

| Signal | Example | Type |
|---|---|---|
| The user corrects you (strongest signal there is) | "stop chaining commands" | feedback |
| A preference that reaches beyond this task | "always give me the reusable version" | feedback |
| A decision that will still matter next week | "flat fees only, no commission" | decision (project memory if it is about one project) |
| Something about the machine learned the hard way | a hook that blocks a command, a tool not on PATH | environment |
| An approach failed, and why | 11 parallel research agents got rate-limited | lesson |
| A fact about the user or their businesses | a new client, a new goal | user / business |
| The same multi-step workflow for the second time | research -> plan -> parallel prompts | line in `skill-ideas.md` |

Where it goes: **true outside this project -> global note** in `$HOME/.claude/memory/notes/`. **True only here -> the project's own Claude memory.** When unsure: would you want to know it on a different project next month?

Read [references/note-format.md](references/note-format.md) before your first note in a session (its frontmatter is strict: the script parses it). Essentials: one note, one fact; the user's own words where possible; say why, where it came from and when; set the weight (section 3). A new machine fact gets its own note, so it can be closed alone when it stops being true.

After writing or changing notes: run `grow.mjs index`, then `grow.mjs status`. If `status` names your note under a lint (no **Why:** line, bad weight, closed without `until:`), fix the note and run both again until it is clean. Then send the one-line "Saved to memory" message.

## 3. Three weights: policy, verified, evidence

| Weight | What it is | Goes in the playbook? |
|---|---|---|
| `policy` | The user stated or confirmed it, or it is written in a file they maintain as their rules | Yes, **at capture time**: its one line in `PLAYBOOK.md` and in the vault's canonical preferences note, same turn, so the other agents learn it. Graph update: tell, do not run. |
| `verified` | A machine or tool fact you checked yourself (ran the command, saw the error, confirmed the fix) | Yes, under "This machine", with a `review:` date. Never ask the user about it: re-check it. |
| `evidence` | You observed a preference or pattern, or another agent's memory says so, and the user has not confirmed it to you | No. It waits in `notes/`. |

Evidence becomes policy when the user states or confirms it, or when it has held three times (`seen: 3`): then ask in one line, "I've noticed X three times. Make it a rule?" `seen` counts separate occasions a note proved relevant; on a policy note a rising count means the rule keeps being broken, which is worth telling the user.

## 4. Close or change, do not quietly delete

When a fact stops being true, the old note was not wrong: close it. Set `status: closed`, add `until:` and one line saying what replaced it, and write the new note beside it. The closed note explains every decision made while it was true. When two memories disagree, do not quietly pick one: check the real state if you can (run the command, read the file), otherwise show the user both with their dates.

When the user says "forget that", "that's wrong" or "I changed my mind", copy and tick:

- [ ] 1. Decide the fork. **False from the start** -> delete the note. **True, now fully replaced** -> close it and write the new note. **Only partly changed** ("Latin is fine for social posts") -> keep the note, narrow it, record the exception with the date and their words. Unsure how far it reaches: make the narrow change and ask one short question about the rest.
- [ ] 2. Run `grow.mjs search <topic>` and fix **every** hit: the note, the line in `PLAYBOOK.md`, any mention in `USER.md`, the line in the vault's preferences note. A rule that survives in one place comes back.
- [ ] 3. Run `grow.mjs search <topic>` again. If any active hit still states the old rule, return to Step 2.
- [ ] 4. Run `grow.mjs index`. Name what you cannot change: other agents (for example Hermes) keep their own memory and profile files. Tell the user which of those still says the old thing.
- [ ] 5. Confirm in one line.

## 5. Reflect, at the end of substantial work

Before the final message of a session that did real work (not a quick question), copy and tick:

- [ ] 1. What did the user correct, prefer or decide that is not saved yet? Capture it.
- [ ] 2. What did the machine or the tools teach? Capture it.
- [ ] 3. Did a workflow repeat? Add or bump a line in `skill-ideas.md`.
- [ ] 4. Append a journal entry to `journal/<YYYY-MM>.md` (heading format in note-format.md): date · project · what was done · learned about the user · learned about working here · what changed in memory · open questions. Six to ten lines.
- [ ] 5. Run `grow.mjs index`, then `grow.mjs status`. Fix anything flagged that takes under a minute, then run `status` again; if a fix you made is still flagged, return to it. Larger items (a budget `[OVER]`, many unreviewed project memories): mention them to the user for a consolidate pass.

If the session could end abruptly (long agent runs, an unstable machine), do steps 1-2 as you go and the journal before the last big step, not after it.

## 6. Consolidate, when `status` asks or the user says "consolidate memory"

Copy and tick:

- [ ] 1. **Budgets.** `USER.md` (2,500 chars), `PLAYBOOK.md` (4,500) and `INDEX.md` (6,000) load in every session. When one is over, tighten wording, merge overlapping lines, move detail into notes. Shorten confirmed rules; never drop them. (`INDEX.md` is generated, one `- name — description` line per note: keep descriptions under ~60 characters, merge overlapping notes, then re-index.)
- [ ] 2. **Harvest project memories.** `grow.mjs harvest` lists project memory files that are new or changed. Read each; promote what is true outside its project (new global note, or bump `seen` on an existing one); leave the original where it is; then `grow.mjs harvest --mark <files>`.
- [ ] 3. **Merge duplicates, close the superseded, review** notes past their `review:` date by checking whether they are still true.
- [ ] 4. **Check the shared lines.** Every `policy` note has its playbook line and its line in the vault's preferences note (added at capture time; this is the safety net). Edit the canonical vault note; never create a duplicate.
- [ ] 5. **Read other agents' memory, never write it.** Other agents (for example Hermes) keep their own memory files, with their own size limits and lock files. Anything learned there is `evidence` with the source named, unless it is in a file the user wrote as their rules.
- [ ] 6. **Clean the always-loaded files** against Must-hold rule 9.
- [ ] 7. Run `grow.mjs index`, then `grow.mjs status`. If any file is still `[OVER]` or a lint remains, return to Step 1 (budgets) or Step 3 (notes).

## 7. Turn repetition into skills

When a line in `skill-ideas.md` reaches `seen: 3`, or the user asks for "the reusable version", propose a skill in two sentences: what it would do and what it would save. If they agree, build it with the skill-creator skill, following the skill standard in `$HOME/.claude/standards/skill-rules.md`; test it with a fresh agent that has seen none of the conversation (that dry run finds faults the author cannot see), and move the line to "Became skills". When an existing skill let you down during a session, fix the skill in the same session and note it in the journal: a skill not corrected after it fails will fail the same way again.

## 8. "What do you know about me?"

Answer from `USER.md`, the playbook and the index, in the user's preferred style: a short answer, not a dump. Name sources by group (the list at the foot of `USER.md`), say which items are still evidence, offer the detail of any line on request, and invite corrections. Apply corrections at once with the checklist in section 4.
