# Quality gates and the final QA report

Seven gates. `scripts/qa_report.py <build-folder>` runs every deterministic check and writes `build/qa/qa-report.md` with each gate's automated result and the manual items still open. The judgement items below are worked by hand and recorded in the same report. A gate with an open blocking item is not passed, and the hand-off says so.

Loop: run `qa_report.py`, work the items below, fix what fails in the phase that owns it (Gates 1-2 Phase 2, Gates 3 and 6 Phase 4, Gates 4-5 the flagged file, Gate 7 Phase 5), then re-run `qa_report.py`. Repeat until every gate passes or the only open items are ones the user must supply.

## Contents

1. Gate 1 — Source coverage
2. Gate 2 — Relevance
3. Gate 3 — Originality
4. Gate 4 — Clinical accuracy
5. Gate 5 — Ethical AI and privacy
6. Gate 6 — Teaching quality
7. Gate 7 — Product quality
8. Medical, privacy and ethical review checklist (deliverable 24)
9. Final QA report (deliverable 25)

## Gate 1 — Source coverage

- [ ] All supplied files inventoried (`source_ledger.py inventory`)
- [ ] All intended sections processed; `validate` reports zero `todo`
- [ ] Skipped or unreadable sections reported in the summary with reasons
- [ ] Duplicate material identified and not double-counted
- [ ] Missing context reported (files referenced by the source but not supplied)

## Gate 2 — Relevance

- [ ] Every ledger row has a relevance value against the intended audience and transformation
- [ ] Low-value material was not included merely because it appeared in the source
- [ ] Important gaps (topics the transformation needs that no source covers) are identified and assigned
- [ ] Depth matches the audience's clinical experience and role

## Gate 3 — Originality

- [ ] Structure meaningfully original; shared sequences have an independent reason stated
- [ ] `similarity_guard.py` verdict pass, or every warn explained
- [ ] Examples are the user's own, attributed, or gaps
- [ ] No proprietary framework name, acronym, story or diagram reused without permission
- [ ] The user's experience and perspective visible in every lesson (originality matrix complete)

## Gate 4 — Clinical accuracy

- [ ] Every important clinical, medication and integrative claim cited or marked `[NEEDS VERIFY]` (`claim_check.py`)
- [ ] Conflicts and uncertainty disclosed in the spoken text
- [ ] Safety sections present; emergency, referral, scope and jurisdiction boundaries stated
- [ ] No patient-specific diagnosis, treatment, prescribing, tapering or emergency advice
- [ ] Medication checklist fields considered; omissions explained in the module plan
- [ ] Special populations considered
- [ ] Evidence review date recorded
- [ ] Human clinician review completed and signed with a date (recorded in `project.json`); the skill never signs

## Gate 5 — Ethical AI and privacy

- [ ] No recommendation places identifiable patient information in an unapproved tool
- [ ] AI limitations (hallucination, bias, change over time) disclosed
- [ ] Human oversight named as a step in every clinical-adjacent workflow
- [ ] Administrative automation and clinical judgement separated
- [ ] Marketing claims responsible: no guarantees, no fake proof, no vulnerability targeting, jurisdiction rules named

## Gate 6 — Teaching quality

- [ ] Every lesson has observable objectives matched by its recap
- [ ] Sequence follows the rules in `course-architecture.md` §6
- [ ] Examples support the concepts; exercises create practical competence with a deliverable
- [ ] Scripts natural to speak: `script_lint.py` no high findings; `voice_lint.py` 70 or above (or the profile is low-confidence and the user has read it aloud)
- [ ] No unnecessary repetition across lessons
- [ ] Runtime within 15% of target per lesson

## Gate 7 — Product quality

- [ ] Lead magnet delivers a real quick win in the first screen
- [ ] Worksheets functional: prompts, space, deliverable
- [ ] HTML responsive; PDF exists with a plausible page count; page one and the worksheet page opened and checked
- [ ] Page breaks clean; no split callouts or tables
- [ ] Calls to action relevant and single
- [ ] Disclaimer and references present and visible
- [ ] No fake proof or unsupported promises (`claim_check.py`)
- [ ] No template notes (`<!-- Template: ... -->`) or unfilled `{placeholders}` left in any deliverable

## Medical, privacy and ethical review checklist (deliverable 24)

Hand this to the clinical reviewer with the evidence report:

1. Clinical claim list with evidence status and citations (from `evidence-report.md`)
2. Every dose, range, interaction and contraindication statement, with its verification source and date
3. Safety, referral and emergency wording in every clinical lesson and asset
4. Audience separation: clinician, patient, general, business content in separate files with the right block
5. Special-population coverage and the module plan's stated omissions
6. AI workflow templates: PHI rule, vendor checks, review step, logging
7. Marketing and offer claims list with the evidence behind each
8. Testimonial and patient-example consent records
9. Jurisdiction and board rules the reviewer should confirm
10. Sign-off line: reviewer, credential, date, scope of review

## Final QA report (deliverable 25)

`qa_report.py` writes this skeleton; complete the manual columns.

```markdown
# QA report — <project>  <date>

| Gate | Automated result | Manual items open | Status |
|---|---|---|---|
| 1 Source coverage | ledger validate: ... | ... | pass / open |
| 2 Relevance | ledger relevance coverage: ... | ... | |
| 3 Originality | similarity_guard: ... | matrix rows missing perspective: ... | |
| 4 Clinical accuracy | claim_check: ... | reviewer sign-off: ... | |
| 5 Ethical AI and privacy | claim_check (privacy, marketing): ... | ... | |
| 6 Teaching quality | script_lint: ... voice_lint: ... | ... | |
| 7 Product quality | build_doc outputs: ... claim_check (assets): ... | pages opened: ... | |

## Items requiring the clinician's review before publication
## Assumptions still open
## Files delivered
## What was deliberately dropped, and why
```
