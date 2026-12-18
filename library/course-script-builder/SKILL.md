---
name: course-script-builder
description: Turns other people's course material (transcripts, videos, PDFs, slides, notes) into the user's own original course - claim ledgers, curriculum, recording-ready lesson, webinar and short-form scripts in the user's voice, workbooks, quizzes and case exercises, HTML or PDF lead magnets (Gumroad-style by default), an ethical offer ladder, and a measured case study of the user's practice, with medical-accuracy, IP, privacy and ethical-marketing gates. Built for clinician education (safe medication management, evidence-informed integrative care, responsible AI in private practice); works for any expert. Use when the user wants to analyze course transcripts or videos, extract what is valuable from someone else's course, decide what to teach, design a curriculum, write lesson scripts, make a lead magnet, plan offers, or document results. Triggers on "analyze these transcripts", "turn this into my course", "write the lesson script", "make a lead magnet", "curriculum for clinicians", "document my results as a case study".
---

# Course Script Builder

Turns source material (someone else's courses, transcripts, PDFs, notes) into the user's **own** course: original curriculum, recording-ready scripts in their voice, supporting assets, lead magnets, an offer ladder, and a documented case study of their own implementation. The source is research input, never a template to clone.

## Hard rules

1. **Never invent.** No fabricated case-study results, revenue, clinical outcomes, testimonials, credentials, citations, client numbers, source content, or evidence. Where something is missing, write `[GAP: ...]` or `[NEEDS VERIFY: ...]` and say so in the summary.
2. **Never present a source claim as verified fact.** Every clinical, medication, integrative, business or numeric claim carries an evidence status (`verified` / `source-opinion` / `user-experience` / `ai-suggestion` / `needs-verification`) until a human confirms it.
3. **Never copy.** Structure, mechanics and facts transfer; the source's wording, proprietary names, stories, diagrams and distinctive module order do not. Verbatim source text lives only in the ledger, quoted and labelled `SOURCE-VERBATIM`. Run `similarity_guard.py` before any script or asset is called final.
4. **Never skip silently.** Every supplied file and section is inventoried and marked processed, skipped (with reason), duplicate, or unreadable.
5. **Clinician education is not patient care.** No patient-specific diagnosis, prescribing, tapering, dosing or emergency guidance. The skill never acts as the prescriber or final clinical decision-maker; human clinician review is required before anything clinical is published, and the skill never signs that review.
6. **Separate the four result categories** in any case study: business/brand results, practice-operation improvements, educational-product results, patient or clinical outcomes. Business growth never implies clinical effectiveness.
7. **Keep identifiable patient information out of unapproved tools**, and never recommend a workflow that puts it there. Screenshots, demos and examples use synthetic or de-identified data (`references/ai-privacy-and-ethics.md`).
8. **Ask only high-value questions**, after inspecting what the files already answer. State assumptions in one block rather than blocking.
9. **Approve before scale.** Get a yes on the curriculum blueprint before writing more than one sample script; generate incrementally and track progress in `project.json`.
10. **Verify before claiming done.** Read manifest counts, open the built PDF, run the lint scripts, and report their actual output.

## Pick the path

- **New full project** ("the whole thing", several modes) → follow the checklist in "Core workflow" from Phase 0.
- **One deliverable** (one script, one lead magnet, one offer ladder) → find its row in "Operating modes", read only that reference plus the cross-cutting ones it touches, then run that deliverable's check loop. Do not force the full package.
- **Continuing a project** → re-read `build/brief.md`, `build/style-guide.md` and `project_tracker.py status build`, then resume at the first unticked phase.
- **The user has recorded** → `references/post-production.md`.

## Operating modes

| Mode | Trigger | Read | Produces |
|---|---|---|---|
| 1 Source analysis | transcripts, videos, PDFs, notes supplied | `references/source-analysis.md` | source inventory, coverage ledger, extraction report, claim registers, consensus/contradictions/gaps, originality risks |
| 2 Strategy and positioning | "who is this for", "what should I teach", offer questions | `references/intake.md`, `references/course-architecture.md` | audience and positioning doc, course promise and scope, evidence standard, differentiation |
| 3 Curriculum builder | "design the course", "modules", "curriculum" | `references/course-architecture.md` | curriculum blueprint, module and lesson plans, approval gate |
| 4 Script writer | "write the script", "lesson", "webinar", "tutorial", "short" | `references/recording-scripts.md`, `references/style-examples.md` | recording-ready scripts per lesson, slide and visual directions, repurposable clips |
| 5 Asset generator | workbook, worksheet, checklist, quiz, case exercise, agenda | `references/output-templates.md` | student workbook and every supporting asset, each tied to a lesson outcome |
| 6 Lead magnet and guide | "lead magnet", "PDF guide", "workbook PDF", "checklist PDF" | `references/lead-magnet-and-design.md` | self-contained HTML, print-ready PDF, theme choice |
| 7 Case study and proof | "document my results", "track my practice", "case study" | `references/case-study-system.md` | baseline, experiment log, evidence capture, case-study narrative |
| 8 Offer ladder | "offer", "pricing", "group program", "one-to-one", "funnel" | `references/offer-ladder.md` | value ladder with boundaries, proof requirements, ethical claims |

Cross-cutting, read whenever content is clinical, uses AI, or is about to ship: `references/clinical-quality-and-safety.md`, `references/ai-privacy-and-ethics.md`, `references/originality-and-ip.md`, `references/qa-checklists.md`. The full routing table, folder layout, the 25-item project package and the project style guide are in `references/workflow.md`.

## Degrees of freedom

| Step | Freedom | Why |
|---|---|---|
| Intake wording, positioning options, curriculum design, script and asset prose | High: work from the goal and the reference | many good answers; the user's voice and judgement matter |
| Gate checks: ledger validate, the four lint scripts, `build_doc.py` verification, `qa_report.py` | Locked: run the exact commands in "Check loops" | deterministic and cheap; a miss ships copied text or an unmarked clinical claim |
| Publishing anything clinical or client-facing | Locked: clinician sign-off recorded with `project_tracker.py signoff build <what> --by "<name>"`, entered only when the user reports the review is done | patient safety and the clinician's licence |
| Prices, sales claims, testimonials | Medium: the user sets price; claims only from the proof table in `references/offer-ladder.md` §4 | money and advertising rules |

## Core workflow (full project)

Skip phases the request does not need. Every phase ends with a progress summary of no more than eight lines (`references/workflow.md` §5) and an updated `project.json` (`scripts/project_tracker.py`).

Copy and tick:

```
- [ ] Phase 0 Intake: build/brief.md and build/style-guide.md written; assumptions listed
- [ ] Phase 1 Ingest: transcripts ok_count/error_count reported; source_ledger.py inventory run
- [ ] Phase 2 Analyse: value bank, claim registers, source ledger; ledger validate shows zero todo
- [ ] Phase 3 Curriculum: build/blueprint.md presented; approval recorded
- [ ] Phase 4 Scripts: per module, draft then script check loop passes
- [ ] Phase 5 Assets, lead magnet, offers: each asset names its lesson and outcome; PDF verified
- [ ] Phase 6 Case study: baseline dated before any change; claim_check --mode case-study clean
- [ ] Phase 7 QA: qa_report.py run; every gate passed or its open items listed for hand-off
```

### Phase 0 - Intake and brief
Inspect the supplied files first, then ask the staged questions in `references/intake.md` (highest-value first, one batch, defaults offered). Write `build/brief.md` and `build/style-guide.md` (from `templates/project-style-guide.md`): terminology, voice, evidence standard, jurisdiction, scope boundaries. Everything downstream reads from these two files. Start the tracker: `project_tracker.py init build --name "<course>"`.

### Phase 1 - Ingest
Video or audio: `course_transcript_tool.py <media-folder> --output sources/transcripts`, then `course_transcript_digest.py sources/transcripts/transcript_manifest.json --goal "..."`. Check `ok_count` and `error_count`. Text, SRT/VTT, PDF, slides, notes: put them in one folder. Then `source_ledger.py inventory <folder> --out build` so every file is counted, hashed for duplicates, and flagged if unreadable.
If `error_count` is above zero or any file is unreadable, report it to the user now with what was tried; never drop it.

### Phase 2 - Analyse and extract
`extract_value.py <sources> --goal "..." --out build` for a machine candidate pass, then the human-quality pass in `references/source-analysis.md`: concepts, frameworks, teaching methods, examples, objections, exercises, clinical / medication / integrative / AI-business claims, repeated or low-value sections, contradictions, missing topics. Several sources: `merge_sources.py`. Fill the source ledger (`source_ledger.py from-bank`, then the judgement columns): claim, category, relevance, evidence status, planned use, originality risk, verification requirement.
Run `source_ledger.py validate build/coverage_ledger.json` and `source_ledger.py validate build/source_ledger.json`. If either reports `todo` rows, reasonless skips or high-risk rows without mitigation, return to the reading pass in this phase. Close with Gate 1 (coverage) and Gate 2 (relevance) passing.

### Phase 3 - Strategy and curriculum
Follow `references/course-architecture.md`. Define audience, jurisdiction, transformation, scope, evidence standard, delivery format, business outcome and differentiation. Build the curriculum backward from the transformation. Produce `build/blueprint.md` from `templates/curriculum-blueprint.md`. **Stop and get approval**, offering two or three specific alternatives, then record it: `project_tracker.py approve build blueprint --by "<user>"`.
If the user does not approve, revise the blueprint here; write at most one sample script until they do.

### Phase 4 - Scripts
`references/recording-scripts.md`, voice and style pairs in `references/style-examples.md`. One markdown file per lesson from `templates/script-lesson.md`, drafted from the originality-matrix row, never with the transcript open. Capture the user's voice with `voice_profile.py` (ask for a 200-word sample if none exists; otherwise offer the labelled voice options). Generate one module at a time, then run the script check loop below and `project_tracker.py set build <lesson> linted`.
If a fix needs a fact the ledger does not have, return to Phase 2 for it rather than writing it from memory.

### Phase 5 - Assets, lead magnet, offers
Assets from `references/output-templates.md`; each must name the lesson and outcome it serves, or it is not generated. Lead magnets and guides from `templates/lead-magnet.md`, built with `build_doc.py --theme gumroad --pdf` (style catalogue, print rules and A4/Letter in `references/lead-magnet-and-design.md`), then run the build check loop. Offer ladder per `references/offer-ladder.md`; `gtm_seed.py` drafts the cited, gap-marked sales scaffold.

### Phase 6 - Case study and proof
`references/case-study-system.md` with `templates/case-study-tracker.md`. Baseline first, then experiments, then evidence, then narrative. Only what the evidence supports. Run `claim_check.py build/case-study --mode case-study --out build/qa`.
If a result sentence has no metric block or a causal claim has no confounder note, return to the experiment log and rewrite from it.

### Phase 7 - QA and hand-off
Run the QA loop below. Deliver file locations, what the user must still supply, what was dropped and why, and what requires clinician review before publication.

After recording, `recording_review.py <recording> --script build/script --out review` compares what was said to what was planned and mines clips, chapters and a blog outline (`references/post-production.md`).

## Check loops (run until they pass)

Script check loop, from the project folder, after each module (`<skill>` is this skill's folder):

```text
python <skill>/scripts/script_lint.py build/script --out build/qa
python <skill>/scripts/voice_lint.py build/script --profile build/voice_profile.json --out build/qa
python <skill>/scripts/similarity_guard.py build/script --sources sources/transcripts --out build/qa
python <skill>/scripts/claim_check.py build/script --out build/qa --audience clinician
```

Fix the flagged lines, not the whole script, and re-run all four. Repeat until script_lint has no high findings, voice_lint scores 70 or above (or the profile is low-confidence and the user has read it aloud), similarity_guard says `pass` or every `warn` is explained, and claim_check is clean or every finding is explained.

Build check loop, for every HTML/PDF: read the JSON `build_doc.py` prints; `pdf` must not be null and `pdf_pages` must be plausible. Open page one and the worksheet page. Run `claim_check.py <file> --audience <clinician|patient|general>`. If anything fails (overflowing table, split callout, leftover `{placeholder}` or template note, claim finding), fix the markdown and rebuild.

QA loop, before hand-off:
1. `python <skill>/scripts/qa_report.py build` writes `build/qa/qa-report.md` with the seven gates' automated results.
2. Walk the judgement items in `references/qa-checklists.md` and record them in the same report.
3. If a gate is open, return to the phase that owns it: Gates 1-2 to Phase 2, Gate 3 or 6 to Phase 4, Gate 4 or 5 to the flagged file's phase, Gate 7 to Phase 5. Then re-run step 1.
4. Repeat until every gate passes, or the only open items are ones the user must supply (clinician sign-off, real results, consent records), listed in the hand-off.

## Templates

| Template | Strict or default | Use for |
|---|---|---|
| `templates/script-lesson.md` | **Strict**: keep every `##` heading and its order; the lint scripts and teleprompter theme read them. Short-form and podcast collapse per `references/recording-scripts.md` §3 | every lesson script |
| `templates/lead-magnet.md` | **Default**: adapt sections to the document type; always keep the first-screen quick win, disclaimer, references and one CTA | lead magnets and guides |
| `templates/curriculum-blueprint.md` | **Strict**: every section filled or marked `[GAP]` | the Phase 3 approval gate |
| `templates/case-study-tracker.md` | **Strict**: every field and the B/O/P/C categories; metric definitions fixed for the study | Mode 7 |
| `templates/project-style-guide.md` | **Default** structure; the safety-language blocks are pasted verbatim | Phase 0 |

Each template opens with a `<!-- Template: ... -->` note. Delete it when filling in: `build_doc.py` prints HTML comments as visible text.

## Scripts

All standard-library Python 3.10+ except transcription. Each prints JSON and exits non-zero on failure. Run with `--help` for options.

| Script | Job |
|---|---|
| `course_transcript_tool.py` | media to transcripts (needs faster-whisper, see Needs) |
| `course_transcript_digest.py` | manifest to lesson-by-lesson digest |
| `source_ledger.py` | inventory every source file, detect duplicates and unreadables, write and validate the source and coverage ledgers |
| `extract_value.py` | transcripts to cited value-bank candidates |
| `merge_sources.py` | several value banks to consensus, contradictions, gaps |
| `value_library.py` | persistent cross-course library in the Obsidian vault |
| `voice_profile.py` / `voice_lint.py` | fingerprint the user's voice, score a draft against it |
| `script_lint.py` | runtime, speakability, hook, uncited numbers, structure, pre-shoot checklist |
| `similarity_guard.py` | copied wording against the source transcripts (Gate 3) |
| `claim_check.py` | clinical, medication, dosing, patient-directed, AI-autonomy, PHI, fake-proof and marketing-claim scan of any markdown (Gates 4, 5, 7) |
| `project_tracker.py` | `project.json` status of lessons and assets, approvals, sign-offs, progress summary |
| `qa_report.py` | runs the checks above and assembles the seven-gate QA report |
| `build_doc.py` | markdown to self-contained HTML (+ PDF via headless Edge/Chrome); themes in `assets/themes/`, `--page-size a4|letter`, `--css` for a brand system |
| `gtm_seed.py` | value bank + brief to cited sales-page and email scaffold with gaps |
| `recording_review.py` | recording transcript vs planned script; clips, chapters, blog outline |

## Needs

- **Python 3.10+.** Every script except `course_transcript_tool.py` uses the standard library only.
- **faster-whisper** (Phase 1 transcription only): `pip install faster-whisper`
- **ffmpeg** on PATH (Phase 1 only): `winget install Gyan.FFmpeg` (Windows), `brew install ffmpeg` (macOS) or `apt install ffmpeg` (Linux).
- **Microsoft Edge or Google Chrome** for PDF export, auto-detected; override with `--browser <path>` or the `COURSE_PDF_BROWSER` environment variable.
- **Value library location:** `value_library.py` defaults to a path inside an Obsidian vault; on your machine pass `--library <folder>`.
- Install notes and a quick post-install check: `INSTALL.txt`. Agent manifest for other runtimes: `agents/openai.yaml`.

## Reference files

| File | Load when |
|---|---|
| `references/workflow.md` | full workflow, folder layout, project package list, style guide, incremental generation, progress summaries |
| `references/intake.md` | Phase 0, or any time critical information is missing |
| `references/source-analysis.md` | Mode 1, Phase 2: extraction taxonomy, ledgers, multi-source synthesis, value library |
| `references/originality-and-ip.md` | before any script or asset is finalised |
| `references/course-architecture.md` | Modes 2 and 3 |
| `references/recording-scripts.md` | Mode 4: script types, lesson structure, voice, delivery, lint |
| `references/style-examples.md` | Mode 4 and any copy: input/output pairs for voice, evidence marking and ethical claims |
| `references/clinical-quality-and-safety.md` | any clinical, medication or integrative content |
| `references/ai-privacy-and-ethics.md` | any AI workflow, practice-building or marketing content |
| `references/offer-ladder.md` | Mode 8 and the enrolment or sales parts of Mode 4 |
| `references/case-study-system.md` | Mode 7 |
| `references/lead-magnet-and-design.md` | Mode 6 and any HTML/PDF build |
| `references/output-templates.md` | Mode 5 and the project package documents |
| `references/qa-checklists.md` | Phase 7 and any "is this ready" question |
| `references/post-production.md` | after the user has recorded |
| `evals/evals.md` | after any big change to this skill: three test prompts and what a good result looks like |

## Common pitfalls

1. Extracting before knowing what the user is building. Produces a summary of someone else's course.
2. Summarising mechanics. The steps, thresholds, conditions and monitoring points are the value; prose is packaging.
3. Letting the source's voice, structure or names leak into the user's product.
4. Turning a transcript claim into clinical guidance. Source instructors are not primary sources.
5. Writing patient advice inside clinician education. Keep the audiences separate in every asset.
6. Fabricating proof to make a lead magnet or case study look finished. A gap marker is always better.
7. Generating dozens of scripts before the blueprint is approved.
8. Filler assets. A worksheet with no lesson outcome behind it is deleted, not shipped.
9. Claiming the PDF built without opening it.
10. Presenting business metrics as clinical results.
11. Trusting the gates without knowing their rules (first full run, 2026-09-29). `claim_check.py`: business material needs the literal word "guarantee", general or AI-workflow material needs a phrase like "nothing here is guaranteed", and a file with no `Audience:` header counts as clinician-facing. `script_lint.py`: a demo step must start with an action verb from its list. `similarity_guard.py`: prove it works once by planting real transcript text in a scratch script and confirming a `fail`.
12. Scaling with parallel module writers: give them one shared brief file, forbid opening the transcripts, make them write each file as soon as it is drafted, and re-run every gate yourself when they report. A usage-limit cut-off loses nothing that was written; resume the same agents with SendMessage.

## The loop this skill serves

```
LEARN FROM SOURCES -> SYNTHESIZE AN ORIGINAL METHOD -> IMPLEMENT IT IN THE USER'S PRACTICE
-> DOCUMENT PROCESS AND REAL METRICS -> TURN VERIFIED LESSONS INTO EDUCATION -> IMPROVE COURSE AND OFFER
```
