# The agent board (who does what, what they hand over)

## Contents
- How the board runs
- The ten agents
- Handoff files

## How the board runs
One job = one folder `viral/<client>/<date>-<topic>/` in the client's project (or the vault for the user's own brand).
Agents run as Claude Code subagents (Agent tool) or through `workflows/viral.js` (Workflow tool, only when the user
asks for the orchestrated run). Browser work is sequential: one agent holds the browser at a time. Every agent writes
its handoff file; the next agent reads only that file plus the playbook for its platform. Nothing is published by any
agent: publishing is the user's click (or the `postiz` skill after the user approves the post).

## The ten agents
| # | Agent | Mission | Inputs | Browser tasks | Queries | Output (file) | Hands to |
|---|---|---|---|---|---|---|---|
| 1 | Auditor | Score the current content process and the last 10 posts; find the gaps; write the account median | client brief (with the facts file path), last posts' URLs, analytics screenshots | read the client's own profile and posts (logged in by the user) | the client's handle; `log.mjs top --niche <client>` | `00-audit.md`: scores 1-10 on the 8 dimensions, gaps, quick wins | Viral Researcher |
| 2 | Viral Researcher | Find 20-50 outlier posts in the niche across the chosen platforms and log them | niche, platforms, playbook queries | search with the playbook filters; open posts; read numbers; never interact | the playbook's "Search queries" tables; velocity rule from evidence.md | rows via `log.mjs add` + `01-research.md` (what worked, login walls) | Platform Algorithm |
| 3 | Platform Algorithm | Re-check the playbook's official claims and timing for THIS month; flag changes | playbook file, date | official pages only (newsrooms, help centres, the X repo) | "site:newsroom.tiktok.com", "LinkedIn feed update <month>" | `02-platform-notes.md`: changed / unchanged / UNCONFIRMED, with URLs | Reverse-Engineering |
| 4 | Reverse-Engineering | Turn the top 3-5 logged posts into Pattern Cards | `log.mjs top`, the posts | watch the posts; read comments to see what people reacted to | none | `log.mjs card <id>` (cards live next to the log in the vault's `pattern-cards/`; the job folder keeps only the paths) + the Transfer section filled + `update <id> reusability_score=N` | Creative Ideation |
| 5 | Creative Ideation | 10 variations per Pattern Card for the client; pick 3 | Pattern Cards, client facts file | none | none | `03-ideas-<pattern>.md` (idea-sheet template) | Script/Storyboard |
| 6 | Script/Storyboard | Beats, on-screen meaning, voice lines, length per platform | picked idea, client facts, playbook length rules | none | none | `04-script-<idea>.md` (script-storyboard template) | Copywriting |
| 7 | Copywriting/Caption | Platform-native caption, hook line, CTA, hashtags, first comment | script, playbook caption rules | none | none | `05-captions-<idea>.md` (one block per platform) | QA/Compliance |
| 8 | Skill Builder | Fold what the run taught into this skill: new query that worked, a hook that failed, a platform change | all handoff files | none | none | edits to playbooks/evidence + `evals/evals.md` results line | (end) |
| 9 | QA/Compliance | Originality (`originality.mjs`), facts with sources, client constraints (medical claims, patient privacy, music licence, trademarks), platform don'ts | script, captions, source post texts | none | none | `06-qa.md`: PASS/FAIL per item, fixes applied | user (approve) → production skills |
| 10 | Analytics & Iteration | 24 h / 72 h / 7 d numbers of our post vs the account median; what to change next | the published post URL, Insights screenshots from the user | read our own post page (logged in by the user) | none | `07-results.md` + a `log.mjs add` row for our own post (niche = client) | Skill Builder, next cycle |

Production (after QA and the user's OK): `voice-director` → `explainer-video` (path D, art and clips from
`google-flow`) or `app-demo-video`; publishing by the user, replies by `linkedin-comment-replies`.

## Handoff files
All in the job folder, numbered as above so the next agent finds its input by prefix. Each file starts with: client,
platform(s), date, inputs used (paths), and ends with "Open questions for you" (empty allowed). Agents never invent a
number: an unknown fact is written as `[needs: <who can give it>]` and QA blocks publishing until it is filled.
