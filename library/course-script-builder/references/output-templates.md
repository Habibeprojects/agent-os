# Output templates — project documents and course assets

Mode 5 and the written deliverables of every other mode. Each asset states its purpose, the lesson or outcome it serves, and its audience kind. An asset that cannot name those three things is filler and is not generated.

Fill-in skeletons that are long enough to deserve their own file are in `templates/`: `script-lesson.md`, `lead-magnet.md`, `curriculum-blueprint.md`, `case-study-tracker.md`, `project-style-guide.md`. Everything else is defined here.

## Contents

1. Extraction report
2. Evidence and verification report
3. Lesson summary and completion roadmap
4. Student workbook
5. Medication decision-support worksheet
6. Integrative-intervention evidence worksheet
7. Knowledge checks and quizzes
8. Clinical case exercise and case formulation template
9. Clinical assessment and monitoring checklists
10. Patient education outline
11. AI workflow template
12. Practice-building action plan and implementation scorecard
13. Brand-positioning worksheet
14. Content calendar
15. Ethical marketing checklist
16. Private-practice systems checklist
17. Reflection questions
18. Resource and reference list
19. Group-call and one-to-one agendas
20. Asset header (every asset)

## 20. Asset header (every asset)

```markdown
# <Asset title>
- **Type:** worksheet | checklist | quiz | case | template | agenda | outline | plan
- **Serves:** M<n>.L<n> — <lesson outcome it makes practical>
- **Audience:** clinician | patient | general | business
- **Evidence review date:** <date>   **Version:** <n>
- **Disclaimer:** <block name from the style guide>
```

## 1. Extraction report

Sections, in order: source inventory summary (files, duplicates, unreadables); coverage map (topics × sources table); module and lesson map per source; core concepts; useful frameworks (with originality risk); clinical claim register; medication claim register; integrative claim register; AI and business tactics; examples and case studies (as slots); exercises and worksheets; objections addressed; teaching methods used; repeated or low-value sections; contradictions between sources; missing topics; claims requiring verification; concepts relevant to the intended course; concepts not to reuse closely; differentiation opportunities; processing ledger (from `source_ledger.py`).

## 2. Evidence and verification report

Table: claim id; claim; where it will be taught; evidence status; grade (`clinical-quality-and-safety.md` §3); source to verify against; special populations touched; safety flag; reviewer; date verified; outcome (confirmed / amended / removed). Header records the review date and the named clinical reviewer. Unverified rows at delivery are listed in the QA report.

## 3. Lesson summary and completion roadmap

Lesson summary (one per lesson, 120–200 words): outcome, the three points, the exercise, the safety line, the next lesson. Completion roadmap: modules in order with hours, deliverables, and the touchpoints where group or one-to-one support fits.

## 4. Student workbook

One section per lesson: objectives; key definitions; the framework as a fill-in diagram or table; the exercise with space to write; the lesson's checklist; the reflection question; the deliverable the student completes. Build as one document with `build_doc.py --extra` and page breaks between lessons.

## 5. Medication decision-support worksheet

A structured prompt sheet for the clinician's own reasoning, never a decision engine. Rows: indication and differential; treatment goals and measures; evidence strength for the candidate option; first-line and alternatives considered; contraindications checked; drug and supplement interactions checked (source and date); baseline and ongoing monitoring; adverse effects to discuss; risk-benefit and consent points; titration, switching, discontinuation plan; special-population considerations; safety planning; follow-up and documentation; consultation or referral considered. Footer: clinician-education block; "for use by licensed clinicians within their scope".

## 6. Integrative-intervention evidence worksheet

The table from `clinical-quality-and-safety.md` §5 as fill-in rows, with a "verified against" and "date" column per row and a do-not-delay statement at the bottom.

## 7. Knowledge checks and quizzes

Per lesson, 3–6 items mixing formats: single-best-answer with an explanation for each option; short scenario with "what is the next appropriate step" (clinician-level, general, not patient-specific); true/false with the evidence citation; ordering exercises for procedures. Every answer explanation cites the lesson section and, for clinical items, the evidence status. No item asks for a dose from memory unless the lesson taught it with a citation.

## 8. Clinical case exercise and case formulation template

Case exercise: a de-identified composite (labelled), presenting situation, what is known, three prompts (assessment, options with evidence, monitoring and safety), a model answer with the reasoning and its limits, and the referral or escalation line. Case formulation template: predisposing, precipitating, perpetuating, protective; current medication plan; integrative considerations with evidence grade; risks and monitoring; shared-decision points; documentation notes.

## 9. Clinical assessment and monitoring checklists

Assessment checklist: history elements, scales (named), risk screening, medical review, medication reconciliation including supplements, labs where indicated. Monitoring checklist: what, baseline, interval, threshold for action, who is informed. Both carry the clinician-education block and the jurisdiction assumption.

## 10. Patient education outline

Separate asset, plain language, reading level stated (target grade 6–8), sections: what this is; what it is for; what the evidence says in one paragraph; what to expect; what to watch for; questions to ask your clinician; when to seek urgent help. Patient block at top and bottom. Never individualised. Reviewed by the clinician before use.

## 11. AI workflow template

Purpose; inputs and the PHI rule; tool class and vendor checks (`ai-privacy-and-ethics.md` §3); the prompt or procedure; human review step and reviewer; storage and logging; failure modes; measurement plan (minutes before and after, over N cases). Oversight block at the bottom.

## 12. Practice-building action plan and implementation scorecard

Action plan: 30/60/90-day rows with action, owner, metric, evidence to capture, dependency. Scorecard: the metrics from the case-study baseline, scored monthly, with category tags and a notes column for confounders.

## 13. Brand-positioning worksheet

Who I serve; who I do not; the problem in their words; my method and its name; my evidence basis by pillar; my boundaries; proof I actually have; claims I will never make; three-sentence positioning statement.

## 14. Content calendar

Weekly grid: pillar, format, source lesson or clip, audience kind, disclaimer needed, CTA, status. Seeded from the repurposing plan (`post-production.md`).

## 15. Ethical marketing checklist

The Gate 5 marketing items from `ai-privacy-and-ethics.md` §8–§9 as tick boxes, plus jurisdiction rules to verify and the testimonial-consent record.

## 16. Private-practice systems checklist

Intake; scheduling; documentation; billing; communication; privacy and security; AI tools inventory with approval status; backups; policies; review cadence. Each row: current state, owner, gap, next action.

## 17. Reflection questions

Three per lesson: one on practice ("where does this show up in your week"), one on evidence ("what would change your mind"), one on boundaries ("where does this stop being your role").

## 18. Resource and reference list

Grouped by lesson: guidelines and regulators; peer-reviewed sources; labels; tools (with vendor-check status); the user's own documents. Each entry dated; review date at the top.

## 19. Group-call and one-to-one agendas

Group call (60–90 min): check-in on the week's implementation (10); teaching refresh on the sticking point (15); two student cases or workflows reviewed (30); commitments and metrics for next week (10); safety and privacy reminder (5). One-to-one (60 min): review of the client's actual protocol, workflow or positioning document; three decisions to make; evidence to gather; next-session deliverable. Both agendas state that no patient care is delivered on the call.
