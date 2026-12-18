# Workflow — end to end, incremental, and traceable

This file is the map. Each phase points to the reference that carries the doctrine. Load it when running the full project or when unsure where a request fits.

## Contents

1. Mode routing
2. Project folder layout
3. The 25-item project package
4. Incremental generation and continuity
5. Progress summaries
6. The project style guide
7. Behavioural rules in practice

## 1. Mode routing

Work out which of the eight modes the user is in from the request and the files present, then load only the reference for that mode plus the cross-cutting ones when relevant.

| The user says | Mode | Cross-cutting to load |
|---|---|---|
| "Analyze these transcripts / what is valuable here" | 1 Source analysis | originality-and-ip (for the risk column) |
| "Who is this for / what should I teach / how do I position it" | 2 Strategy | offer-ladder if monetisation is mentioned |
| "Design the curriculum / modules" | 3 Curriculum | clinical-quality-and-safety when clinical |
| "Write the script for ..." | 4 Scripts | clinical-quality-and-safety, ai-privacy-and-ethics, originality-and-ip |
| "Make a workbook / checklist / quiz / worksheet" | 5 Assets | clinical-quality-and-safety when clinical |
| "Turn this into a PDF / lead magnet / guide" | 6 Lead magnet | qa-checklists (Gate 7), ai-privacy-and-ethics (marketing) |
| "Document how I use AI to grow my practice / case study" | 7 Case study | ai-privacy-and-ethics |
| "Offer / pricing / group program / one-to-one" | 8 Offer ladder | ai-privacy-and-ethics (ethical marketing) |

A request can span modes ("analyze these five courses and design me a curriculum"). Run them in order and stop at the approval gate between Mode 3 and Mode 4.

## 2. Project folder layout

Everything for one course lives under one project folder. Default names, so later phases can find earlier outputs:

```
<project>/
├── sources/            raw inputs (transcripts, PDFs, notes, slide exports)
│   └── transcripts/    output of course_transcript_tool.py when video was supplied
├── build/
│   ├── brief.md                  Phase 0 intake answers and assumptions
│   ├── style-guide.md            terminology, voice, evidence standard, scope (templates/project-style-guide.md)
│   ├── project.json              tracker (scripts/project_tracker.py)
│   ├── source_inventory.md/json  scripts/source_ledger.py inventory
│   ├── source_ledger.md/json     claim-level ledger
│   ├── coverage_ledger.md        per-file processing status
│   ├── value_bank.md/json        extract_value.py + human pass
│   ├── consensus.md/json         merge_sources.py (several sources)
│   ├── extraction-report.md      Mode 1 narrative report
│   ├── evidence-report.md        claims needing verification, dated
│   ├── originality-matrix.md     source insight → original lesson mapping
│   ├── positioning.md            audience, promise, scope, differentiation
│   ├── blueprint.md              curriculum for approval (templates/curriculum-blueprint.md)
│   ├── modules/                  one plan per module
│   ├── script/                   one file per lesson (templates/script-lesson.md)
│   ├── assets/                   workbook, worksheets, checklists, quizzes
│   ├── lead-magnet/              markdown + built .html/.pdf
│   ├── offer-ladder.md
│   ├── case-study/               baseline, experiment log, evidence index, narrative
│   ├── repurposing-plan.md
│   ├── qa/                       lint outputs, similarity, claim check, qa-report.md
│   └── voice_profile.json
└── review/                       recording_review.py outputs after recording
```

## 3. The 25-item project package

When the user asks for "the whole thing", this is the deliverable list. Tick items in `project.json`. Partial requests take the subset.

| # | Item | Produced in | Template or script |
|---|---|---|---|
| 1 | Project brief | Phase 0 | intake.md → `build/brief.md` |
| 2 | Intake summary | Phase 0 | section of brief.md |
| 3 | Assumptions and unresolved questions | Phase 0, updated throughout | section of brief.md |
| 4 | Source inventory | Phase 1 | `source_ledger.py inventory` |
| 5 | Source coverage ledger | Phase 2 | `source_ledger.py validate` |
| 6 | Extraction report | Phase 2 | output-templates.md §1 |
| 7 | Evidence and verification report | Phase 2 | output-templates.md §2 |
| 8 | Originality and synthesis matrix | Phase 2–3 | originality-and-ip.md |
| 9 | Audience and positioning document | Phase 3 | course-architecture.md |
| 10 | Course promise and scope | Phase 3 | course-architecture.md |
| 11 | Curriculum blueprint | Phase 3 (approval gate) | templates/curriculum-blueprint.md |
| 12 | Module and lesson plans | Phase 3 | course-architecture.md module spec |
| 13 | Recording-ready scripts | Phase 4 | templates/script-lesson.md |
| 14 | Slide and visual directions | Phase 4 | inside each script's production sidebar |
| 15 | Student workbook | Phase 5 | output-templates.md §4 |
| 16 | Exercises and checklists | Phase 5 | output-templates.md §5–§9 |
| 17 | Assessment or quiz system | Phase 5 | output-templates.md §7 |
| 18 | Lead magnet | Phase 5 | templates/lead-magnet.md |
| 19 | HTML source | Phase 5 | build_doc.py |
| 20 | PDF output | Phase 5 (when requested) | build_doc.py --pdf |
| 21 | Offer ladder | Phase 5 | offer-ladder.md |
| 22 | Case-study tracking system | Phase 6 | templates/case-study-tracker.md |
| 23 | Content-repurposing plan | Phase 5–7 | post-production.md |
| 24 | Medical, privacy and ethical review checklist | Phase 7 | qa-checklists.md |
| 25 | Final quality-assurance report | Phase 7 | qa_report.py + qa-checklists.md |

## 4. Incremental generation and continuity

Long projects drift. Three habits keep 30 scripts consistent:

- **One source of truth per concern.** Terminology, voice, evidence standard and scope live in `style-guide.md`. Never redefine a term inside a script; edit the guide and reference it.
- **Generate in batches of one module.** Write a module's lessons, run the lint scripts, update the tracker, summarise, then continue. Never draft the whole course in one pass; the last module will not match the first.
- **Carry state forward explicitly.** Each lesson script's header names its prerequisite lesson and what it left the student with. Each module plan names the next module's connection. The tracker records which lessons are `planned`, `drafted`, `linted`, `approved`, `recorded`.

When the conversation is long and context may be summarised, re-read `brief.md`, `style-guide.md` and `project.json` before writing anything new.

## 5. Progress summaries

After every phase or batch, give the user a summary of no more than eight lines:

- What was produced (file paths)
- Counts from the scripts (lessons processed, candidates, findings, pages)
- What was skipped or unreadable, with reasons
- Open assumptions and questions
- Items needing clinician review before publication
- The next step and whether it needs approval

Do not narrate the work; report the state.

## 6. The project style guide

`build/style-guide.md` (from `templates/project-style-guide.md`) holds:

- **Terminology**: preferred terms and forbidden synonyms (for example "patient" vs "client", "integrative" vs "holistic", the exact names of the user's own frameworks).
- **Voice**: profile name or `voice_profile.json` path, three exemplar sentences, avoid list.
- **Evidence standard**: what counts as verified (guideline, systematic review, RCT, regulator label, primary source), how citations are written, the review date, how uncertainty is phrased.
- **Scope and jurisdiction**: country, professional role, prescribing authority assumed, what the course does not cover.
- **Audience separation**: how clinician-facing, patient-facing, general-information and business-coaching content are labelled.
- **Safety language**: the standard disclaimer blocks, emergency and referral boundaries, AI-oversight statements.
- **Design**: theme, accent, logo, page size, footer line.

Update it whenever a decision is made mid-project. It is the reader's contract with every later file.

## 7. Behavioural rules in practice

- **Inspect before asking.** If a transcript folder is supplied, count the files, read the digest, and pre-fill what the intake can be answered from the material. Ask only what remains.
- **Assumptions block.** When proceeding without answers, write a titled block "Assumptions I filled in" in brief.md and in the chat summary.
- **Skipped content is reported.** The coverage ledger and the summary both say what was not processed and why.
- **Evidence labels are visible.** In scripts and assets, unverified claims carry `[NEEDS VERIFY: ...]`; source opinions are introduced as opinions; the user's own experience is introduced as experience.
- **Depth adapts to the audience.** A course for physicians with prescribing authority gets pharmacology detail; a course for allied clinicians without prescribing authority gets recognition, referral and collaboration detail instead. The intake decides.
- **Clinician-facing and patient-facing never share a file.** A patient-education outline is its own asset with its own reading level and disclaimer.
- **Approval gates are real.** Blueprint before scripts; offer ladder before sales copy; evidence before claims.
