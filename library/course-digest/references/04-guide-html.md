# Phases 6-7: personal plan and the HTML guide

## Contents
1. What the guide contains
2. The personal plan (optional, use judgement)
3. Building and testing the HTML
4. Design decisions and bugs already fixed
5. Delivering it

## 1. What the guide contains

`build_guide.py --project DIR` writes one self-contained, offline HTML file (~3 MB for 91 lessons):

| Section | Source | Purpose |
|---|---|---|
| Hero and stats | notes + index | videos, hours, must/worth counts, time if you watch only the flagged parts |
| Start here | synthesis headlines + `plan.json` | chapter cards, personal plan with tick-boxes, progress bar |
| Playbook | `synthesis/T*.json` | per chapter: agreement, consolidated playbook, disagreements, templates, benchmarks, mistakes, tools, caveats |
| Actions | synthesis actions | priority filter P1/P2/P3, tick-boxes saved in localStorage |
| Watch list | notes `watch` | must/worth videos with segment timestamps that deep-link to the right second |
| Lesson library | notes | every lesson, searchable, stage filter, expand all, opens from `#L003` links |
| Scripts, Numbers, Caveats | notes | every script by channel, every figure with its type, every hype flag |
| Coverage | index + locked | per-lesson status, locked courses, method, limits |

"I watched the whole course" means the reader gets knowledge (library + playbook), actions (checklists) and a short honest
list of what to actually watch. The watch list is deliberately small: in a course of talking-head interviews, only a handful of videos are a must or worth watching. Do not inflate it to look useful.

## 2. The personal plan (optional)

If the user has a profile or playbook (a profile file with their goals, hours and constraints), write
`plan.json` adapting the course to them; otherwise skip it (the builder omits the section). The JSON shape below is strict (the
builder reads exactly these keys); the content is judgement within the rules after it.

```
{"title": "...", "intro": "...", "weeks": [{"week": "Week 1: ...", "focus": "...", "tasks": ["..."], "milestone": "..."}]}
```
Rules that made this good: say in the intro that it is an adaptation, not something the course teaches; keep the course's
sequence and swap in the user's service, market, channels, time budget and rules (for example: ~10-15 h/week, a near-zero tool budget,
channel preferences, no promises of rankings or bookings, so a delivery promise replaces a results guarantee);
point tasks at specific watch-list segments (if the user's named skill gap is discovery selling, the live meetings come in the week
they help); mark prices as hypotheses from the user's own offers file, never invent numbers; keep it 4 weeks, 6-7 tasks a week.
Do not send messages, publish or spend on the user's behalf in a plan; tasks are things they do.

## 3. Building and testing

```
build_guide.py --project DIR [--out FILE]
```
Test it visually, because a 3 MB file can look fine in code and wrong on screen:
- `file://` is refused by the Browser pane. Add `<project root>/.claude/launch.json` (the pane looks for it in the session's project
  root, not the project subfolder):
  `{"version":"0.0.1","configurations":[{"name":"guide-preview","runtimeExecutable":"<python>","runtimeArgs":["-m","http.server","8765","--bind","127.0.0.1","--directory","<relative dir>"],"port":8765}]}`
  then `preview_start` and `navigate` to `http://localhost:8765/<file>.html`. Delete `launch.json` and stop the server afterwards.
- The pane caches: after a rebuild append `?v=2` to the URL, or you will debug a stale page.
- Large pages render late; wait 3-4 s before a screenshot. `scroll-behavior: smooth` also delays hash jumps.
- Check with JS: console errors (`read_console_messages`), every `a.ref` href resolves, no horizontal overflow, checkbox counts,
  lesson opens from `#L003`; check desktop and the mobile preset (375 px), then reset the viewport to desktop.
- Local courses: the build must print no `WARNING ... local video(s) not found`. Serve the course folder (not `_digest/`) so
  `../` video links resolve, and confirm one `a.ts` link returns `video/mp4` with its `#t=` matching the label.
  If the check fails, set `source.root` in the config (references/06-config-schema.md) and rebuild.

## 4. Design decisions and bugs already fixed

- CSS class collision: the badge colours were `.v-must` etc. and the watch card carried the same class, so whole cards turned red.
  Badge rules are scoped `.badge.v-must`.
- The progress bar counts only priority actions and plan tasks (keys starting `s-` / `plan-`), not the ~500 per-lesson checkboxes,
  which would drown the real to-do list.
- Only `notes/g[0-9][0-9].json` are loaded (partial agent files are ignored).
- Every figure is labelled a claim; the caveat paragraph comes from `guide.caveat` in the config and must say who profits from the
  course. Keep `[verify spelling]` tags visible.
- localStorage is wrapped in try/catch; the page works without it.

## 5. Delivering it

Send the file with `SendUserFile` (`display: render`). It is personal study material of third-party content: keep it local, do not
publish it as an Artifact or share link unless the user asks. State plainly what it does not cover (locked lessons, on-screen-only
content).
