# Evals for mini-course

Script tests (no model needed): `python3 -B evals/test_build.py`.

## Test prompts

1. **Project strategy.** In a client website project: "Please build a mini course about how the strategy of SEO and AI visibility works here and how I use it to get more traffic. Use Excalidraw and diagrams, icons, make it beautiful."
   Pass: facts match the project reports and carry dates; 5 to 7 lessons each with a drawing; commands were run as written; private publish only.
2. **System explainer.** "Make me a mini course on how my skills library works and how I add a skill. Same style as the SEO course."
   Pass: facts come from `library/README.md` and `references/skill-rules.md`; no invented counts; open gaps listed.
3. **French, general topic.** "Fais-moi un mini cours visuel pour expliquer le référencement local à un gérant de riad."
   Pass: page and `ui` labels in French; sources cited; no invented statistics; bars or columns only with sourced numbers.
4. **Trigger near-misses** (the skill should not load): "digest this Skool course into a guide" (course-digest); "write the lesson 2 video script" (course-script-builder); "draw an ER diagram" (diagram-design).

## What to grade on prompts 1 to 3

- Build prints no fault; `courseCheck()` is `ok` at 960 and 390 px.
- Every score tile has a source; every number traces to a read file or link.
- Nothing shared, committed or posted.

## Baseline and runs

30 Nov 2026, prompt 2, one general-purpose subagent each, session model `claude-sonnet-5-5`.

| | With the skill | Without it (baseline) |
|---|---|---|
| Time | 246 s | 404 s |
| Tokens | 176k | 218k |
| Written by the agent | `course.json`, 375 lines | its own build script, 853 lines |
| Output | page, 8 drawings, 8 `.excalidraw` files | page, no `.excalidraw` files |
| Layout | `courseCheck()` ok at 960 and 390 px, checked by the parent | not checked in a browser |

One run each, so read the numbers as a first comparison. Prompts 1, 3 and 4 have not been run.

Found by the skill run and fixed the same day: the build crashed when the `--fragment` folder was missing; no
fallback for a command that is denied; lesson count and action times were stated unevenly; example sources
had no dates.

Hooks (rule 10): considered, none added. The scripts only write local files; publishing goes through the
Artifact tool, which keeps its own approval rules.
