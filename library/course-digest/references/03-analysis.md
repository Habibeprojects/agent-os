# Phases 3-5: inventory, analysts (with verification), synthesis

## Contents
1. Why two tiers
2. Gate 1: inventory
3. Tier 1: per-lesson analysts
4. Verify before trusting
5. Tier 2: synthesis chapters
6. Cost and timing (observed)
7. Reader fit mode (optional)

## 1. Why two tiers

65 hours of video is ~830k words (~1.1M tokens): no single context can hold it. Tier 1 agents each read a slice completely and
write structured notes (lesson-level truth, nothing dropped). Tier 2 agents work on the notes, not the transcripts, and write
cross-lesson chapters (consensus, disagreements, consolidated playbooks, prioritised actions). Notes are ~190k words, still too
big to read, so tier 2 uses `atoms.md` (see below). Do not skip tier 1 by summarising transcripts in one pass: detail is what the
reader is paying for.

Launch agents with the Agent tool, one call per agent, ALL in a single message, `subagent_type: "general-purpose"` (it needs Write
and Bash; the read-only Explore type cannot save its notes), `run_in_background: true`. Do not use the Workflow tool unless the user
asked for a workflow. Keep the agent prompt to a few lines that point at the brief file: the brief is the contract.

## 2. Gate 1: inventory (course-script-builder)

```
source_ledger.py inventory agent_input --out build       # ~/.claude/skills/course-script-builder/scripts/
... after all notes validate ...
mark_ledger.py --project DIR                             # marks rows processed, points each at its notes file
source_ledger.py validate build/coverage_ledger.md       # must report 0 problems
```
Report unreadable or missing lessons to the user in the summary; never drop them quietly.

## 3. Tier 1: per-lesson analysts

1. `init_project.py --project DIR --briefs` renders `analysis_brief.md` (title, topic, allowed stages, validator command).
2. One agent per group in `groups.json`. Prompt template (fill the bracketed parts):
   > Follow the brief at `<DIR>/analysis_brief.md` exactly (read it first). Your group id is `<gNN>`. Assigned lessons (files in
   > `agent_input/`): `<the group's lesson numbers from groups.json, e.g. 009.txt-014.txt>` (course "<course>": <one-line hint about
   > what the lessons are, e.g. live builds where watch verdicts matter, or interviews>). Write `notes/<gNN>.json` and run the
   > validator (it reads the expected lessons from `groups.json`): `validate_notes.py --project <DIR> notes/<gNN>.json`.
   > Working directory for all paths: `<DIR>`.
   To split an oversized group, edit `groups.json` first (keep `id`, `course`, `lessons`, `words`) and re-render the briefs: the
   validator, the ledger and the synthesis brief all read it.
3. Tell the agent what kind of material it has: live builds and challenges are where `must`/`worth` verdicts and full mechanics
   live; interviews are mostly `optional`. Lessons that teach a script (cold-email wording, a closing sequence) should be
   captured in full.
4. Agents finish in ~5-8 minutes each in parallel. Partial files such as `g14_79.json` appear while they work; every script only
   reads `notes/gNN.json` (two digits), so partial files are ignored.

## 4. Verify before trusting (the parent's job)

Agent reports are claims. After they finish:
- Re-run `validate_notes.py` on every file yourself (structure, stages, timestamps, verdicts).
- Run `spot_check.py --sample 60`: samples numbers from the notes and looks for the digits (and spoken forms) in that lesson's
  transcript. Expect >90% found; read the misses (spoken forms like "eight grand", analyst arithmetic, or an invention). Fix or delete
  invented items in `notes/gNN.json`, then re-run `make_atoms.py`.
- Grep two or three headline figures from agent reports by hand (`Grep` in `transcripts/`), especially any figure that appears in a
  lesson title (titles are marketing; in this run a "£60,000" title and a "250K in four months" title were not in the audio).
- Read the agents' "things to know": contradictions across lessons (an offer, price or guarantee that changes between episodes) go to
  the caveats and decision points, and unreadable captions go to the coverage note.
- An agent that says it did not read something in full (in the graph stage one did that for chapter notes) leaves that content
  thin in its output: re-dispatch or state it in the final report.

## 5. Tier 2: synthesis chapters

1. Design 5-8 themes in `course.config.json` -> `themes` (id, chapterName, stages, scope, keywords), plus an optional spine theme
   `T0` for the lessons where the creator teaches their own end-to-end system. Themes follow the journey the course teaches, not
   its module names.
2. `make_atoms.py` writes `atoms.md`: every idea, playbook, script, number, mistake, objection, action, tool and hype flag on one
   line with its lesson id, kind and stages. Why not slice the notes by stage tag: broad tags (mindset, scaling) cover 70+ lessons
   and each theme slice came out at 100k+ words. Grep-and-read on a flat file gives each agent only what it needs, and keeps
   the lesson id on every point so it can count how many lessons agree.
3. Render `synthesis_brief.md` (`init_project.py --briefs` again after groups exist) and dispatch one agent per theme:
   > Follow `<DIR>/synthesis_brief.md` (read it first; working dir `<DIR>`). Theme id `T1`, title "<chapterName>". Scope: `<scope>`.
   > Suggested grep keywords: `<keywords>`. Write `synthesis/T1.json` and run `validate_synthesis.py`.
   The spine theme reads the spine lessons' notes files directly (they are ~50k words) instead of grepping, and adds a top-level
   `cases` array (`name, niche, offer, price, guarantee, timeline, results, sources`) for each live case, stating figures only as the
   video states them.
4. Validate every `synthesis/T*.json` yourself. Read the headlines and P1 actions of all chapters (`peek` them in one script):
   they become the base of the personal plan and the report.
5. What good chapters flag (and the guide must keep): where evidence is thin, where speakers disagree (offers, guarantees, contract
   length, thresholds), what the course never covers, and which lessons carry each chapter.

## 6. Cost and timing (observed on 91 lessons, 65 h, 827k words)

- 17 analysts, ~6-8 min each in parallel, ~190k tokens each. 8 synthesis agents, ~9-14 min, ~260-340k tokens each. 6 graph agents,
  ~5-7 min, ~210-250k tokens each. Roughly 6-7M subagent tokens in total; about two hours of wall time including your own checks.
- Tell the user the scale before dispatching (lessons, hours, agent count) so the cost is a decision, not a surprise.

## 7. Reader fit mode (optional)

When the user asks "does this help ME / my clients, skip what I already know, spot the time-wasting":
1. Write `<project>/owner_baseline.md` (or `<reader>_baseline.md`): who the reader is, their goals, what they already know,
   what counts as new, what time-waste to look for. Source it from the reader's profile and prior digests.
2. After `init_project.py --briefs`, append a section to `analysis_brief.md` asking for one extra key per lesson:
   `fit: {relevance, goal, newToOwner[{point,why,t}], alreadyKnown[], timeWaste[{what,t,faster}], clientUse}`.
   The validator ignores extra keys. Keep the section in a separate file (e.g. `brief_fit_addon.md`) and re-append it
   every time you re-render briefs, because `--briefs` overwrites `analysis_brief.md`.
3. Tell synthesis agents to read the baseline and rank P1 actions by what is new to the reader.
4. Flatten the fit blocks (a small script: one line per NEW / WASTE / KNOWN / CLIENT item) and write `<project>/verdict.json`
   yourself: `reader, bottomLine, hoursSaved, scorecard[{goal, verdict: helps|partly|no, why, refs}], learn[{what, why,
   effort, refs}], clientIdeas[{offer, forWho, how, refs}], timeWaste[{what, cost, faster, refs}], skip[{what, why, refs}]`.
   `build_guide.py` then adds a "Verdict" tab first and a fit box on every lesson card; without `verdict.json`/`fit` the
   guide is unchanged.
5. Check for duplicate uploads before dispatching: compare 6-word caption shingles between lessons (identical re-uploads
   share ~100%, a compilation shares ~50% with each source lesson because auto-caption segmentation differs, unrelated
   lessons ~0%). Put duplicates in one group and write their notes yourself as `skip` copies of the originals.
