---
name: course-digest
description: Autonomous full-course learning engine that turns any accessible video course (live Skool/Kajabi/Teachable/Circle/YouTube/Drive via browser, or a local folder of MP4/HTML/PDF files) into a "watched all of it" study package. Checks missing tools, MCPs, and platform logins upfront and asks the user before proceeding, drives browser scraping/login pauses, transcribes local videos at GPU speed (mlx-whisper/faster-whisper), dispatches parallel lesson analysts and chapter synthesisers, and builds a self-contained HTML guide, personal 4-week plan, Obsidian vault notes, and Graphify knowledge graph. Use when the user says "run the course learning skill", "learn this full course", "get all transcripts", "scrape this classroom", "I did not watch the course", "analyse every video in this course", "digest this course into an HTML", "which videos must I watch", "add this course to my vault and graph", or pastes a course URL or folder path. Not for building the user's own course (course-script-builder) or books (booklens).
---

# Course Digest

Turns any accessible video course into a complete study package: lesson notes, cross-lesson playbooks, a prioritised action checklist, and a strict watch list.

## Ground rules (must never be missed)

1. **Only what the user's account can already open.** Locked lessons are recorded and reported, never fetched or bypassed. Never type passwords, create accounts, or join paid tiers; ask the user to log in inside the browser and wait.
2. **Never invent.** Figures, tools, quotes, and results come from transcripts. Titles, descriptions, and upsells are marketing claims; label speaker numbers as claims and keep `[verify spelling]` tags.
3. **Nothing disappears silently.** Every lesson is analysed or listed as not analysed with its reason.
4. **Verify agent output yourself.** Re-run `validate_notes.py`, `spot_check.py`, `validate_synthesis.py`, and `source_ledger.py validate`, and grep headline figures against transcripts.
5. **Personal study material.** Keep files local, notes paraphrased, quotes under 15 words; never publish or share third-party course content unless asked.
6. **Ask once upfront, then execute autonomously.** State the scale (lessons, hours, agent count) and run all approved phases end-to-end without stopping mid-way ("use as much tokens as needed").

## Pre-flight ask-first gate (read `references/00-preflight-and-intake.md` first)

Check everything needed before starting and ask the user **once** for missing prerequisites or choices:
1. **Tools, GPU & MCPs:** Verify `ffmpeg`, `ffprobe`, `pdftotext`, `uv`, GPU Whisper (`mlx-whisper` on Apple Silicon / `faster-whisper` elsewhere), `yt-dlp`, `graphifyy`, and Browser / Chrome DevTools MCP. Ask before installing or enabling anything missing.
2. **Browser login & external docs:** Open live URLs in the browser; if gated or redirected to login, pause and ask the user to sign in and reply `"continue"`. Ask whether to inspect linked Google Docs/Sheets/Notion resources inside lessons.
3. **Scope & outputs:** Confirm full course vs one module, 4-week personal plan (`plan.json`), Reader-Fit Verdict (`verdict.json`), Obsidian vault + Graphify update, and project directory.

## Pick the route

- **A. Full digest (URL or local folder):** Run Phases 1–7 end-to-end; run Phases 8–9 when requested.
- **B. Narrower request (one module or watch list):** Run the same pipeline on the subset; ask before wider fan-out.
- **C. Existing digest -> vault & graph:** Jump straight to Phases 8–9 with `--project`.
- **D. Small graph update (1–2 notes):** Use `graph_update.py place` in `references/05-vault-and-graph.md`.
- **E. Reader-fit verdict mode:** Route A plus `references/03-analysis.md` section 7 (`verdict.json`).

## Checklist (tick in order; follow the go-back line on any failure)

```
- [ ] -1. Pre-flight check: tools/MCPs/GPU verified; login/external-doc/scope questions asked once
- [ ]  0. Route picked (A-E); scale stated in one line; read references/07-pitfalls.md
- [ ]  1. Intake: browser scrape (references/01-scrape-skool.md) or local_intake.py -> prep_lessons.py
          -> counts mismatch: wait and re-run 2_scrape_lessons.js or inspect source folder (Phase 1)
- [ ]  2. Transcripts: fetch_captions.py (YouTube/external/body) or transcribe_local.py (GPU Whisper) -> make_agent_inputs.py
          -> words/min far below 130 or oversized group: fix captions / split groups.json, re-render briefs (Phase 2)
- [ ]  3. Inventory & briefs: course-script-builder source_ledger.py inventory -> init_project.py --briefs
- [ ]  4. Analysts: parallel agents per group -> validate_notes.py, spot_check.py >=80%, mark_ledger.py + ledger validate 0 problems
          -> any failure: fix notes/gNN.json or re-dispatch group, then re-run all three checks (Phase 4)
- [ ]  5. Synthesis: make_atoms.py -> parallel theme agents -> validate_synthesis.py OK; read headlines + P1 actions
          -> chapter fails or contradicts notes: re-dispatch theme (Phase 5)
- [ ]  6. Personal plan (plan.json) and/or Reader-Fit verdict (verdict.json) if requested
- [ ]  7. Guide: build_guide.py -> test over http (console 0 errors, refs resolve, #L003 opens, 375px mobile OK)
          -> any failure: fix data or rebuild, reload with ?v=N, re-test (Phase 7)
- [ ]  8. Vault: export_to_vault.py --dry-run (0 unresolved wikilinks), then write + skill note if created
          -> unresolved > 0: fix note names or vault.related and dry-run again (Phase 8)
- [ ]  9. Graph: graph_update.py detect -> prep -> chunk agents -> merge -> cluster -> export html -> finish -> query check
          -> shrink guard trips: stop and inspect old vs extract doc ids, never force (Phase 9)
- [ ] 10. Close: deliver 5-part report using counts from the built HTML page; save project memory
```

## Pipeline summary

1. **Phase 1 — Scrape / Local intake:** Use `scripts/pane/*.js` in a signed-in browser (`references/01-scrape-skool.md`) OR `scripts/local_intake.py` for local folders (`references/00-preflight-and-intake.md`), then `prep_lessons.py --project DIR`.
2. **Phase 2 — Transcripts:** Use `scripts/transcribe_local.py` (Apple Silicon `mlx-whisper` / `faster-whisper`) for local media into `_external/NNN.vtt`, then `fetch_captions.py` + `make_agent_inputs.py` (`references/02-transcripts.md`). Split groups > ~50k words in `groups.json`.
3. **Phase 3 — Inventory & Config:** Fill `stages`, `themes`, `guide.caveat`, and `vault` in `course.config.json` (`references/06-config-schema.md`), run `course-script-builder/scripts/source_ledger.py inventory`, then `init_project.py --project DIR --briefs`.
4. **Phases 4–5 — Analysts & Synthesis:** Dispatch parallel subagents using `analysis_brief.md` and `synthesis_brief.md`, then verify (`references/03-analysis.md`).
5. **Phases 6–7 — Plan & HTML Guide:** Write `plan.json` (adapted to user constraints), run `build_guide.py`, verify over local HTTP in the browser (`references/04-guide-html.md`).
6. **Phases 8–10 — Vault, Graph & Report:** Run `export_to_vault.py`, incremental `graph_update.py` (`references/05-vault-and-graph.md`), and deliver the 5-part report (guide summary & counts, watch list, coverage gaps, hype/contradictions, user follow-ups).

## Reference index (every file, one level deep)

| File | Read when |
|---|---|
| [references/00-preflight-and-intake.md](references/00-preflight-and-intake.md) | before starting (ask-first gate, browser/MCP checks, local folder + GPU Whisper, config/env) |
| [references/07-pitfalls.md](references/07-pitfalls.md) | before starting anything |
| [references/06-config-schema.md](references/06-config-schema.md) | filling `course.config.json` |
| [references/01-scrape-skool.md](references/01-scrape-skool.md) | Phase 1 browser scraping & fallback exporters |
| [references/02-transcripts.md](references/02-transcripts.md) | Phase 2 caption routing & grouping |
| [references/03-analysis.md](references/03-analysis.md) | Phases 3–5 analysts, spot-check, synthesis, reader-fit mode |
| [references/04-guide-html.md](references/04-guide-html.md) | Phases 6–7 personal plan, HTML build, visual testing |
| [references/05-vault-and-graph.md](references/05-vault-and-graph.md) | Phases 8–9 Obsidian export & Graphify update |
| [references/analysis-brief.md](references/analysis-brief.md) | rendered by `init_project.py --briefs` for Phase 4 |
| [references/synthesis-brief.md](references/synthesis-brief.md) | rendered for Phase 5 |
| [references/graph-agent-spec.md](references/graph-agent-spec.md) | rendered for Phase 9 |
| [assets/course.config.template.json](assets/course.config.template.json) | default starting config |
| [assets/example.course.config.json](assets/example.course.config.json) | worked example of the config shape (fictional course) |
| [evals/evals.md](evals/evals.md) & [evals/prompts.md](evals/prompts.md) | test prompts & grading rubric |
