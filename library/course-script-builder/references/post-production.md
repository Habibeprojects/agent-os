# Post-production and content repurposing

After the user has recorded. `scripts/recording_review.py <recording-transcript|folder|manifest> --script build/script --out review` compares what was said to what was planned, measures real pace, and mines the recording for clips, chapters and a blog outline. This file is the doctrine for acting on it and for the content-repurposing plan (deliverable 23).

## Reading the review

| Section | Act on it |
|---|---|
| Skipped beats | a skipped mechanic, number, safety statement or step is a re-shoot; a skipped aside or transition is an edit or nothing. `uncertain` means listen at the timestamp before deciding; it usually landed in other words |
| Runtime reality | the measured words per minute replaces the 140 default for the next module's word budgets |
| Drift on hook and recap | rewritten hook → decide whether the delivered version is better and update the script; not-found → re-shoot, it is where the viewer decides |
| Improvised material | often the best content; paste it into the value bank as the user's own material, with the timestamp |
| Chapters | paste `chapters.txt` into the video description |
| Clip candidates | check the opening line stands alone; run `claim_check.py` on any clip text before posting; a clip containing an unverified claim is cut or qualified |
| Blog outline | hand to a writing pass; never publish the transcript |

Safety after recording: a delivered clinical statement that differs from the scripted, verified wording (a dose said differently, a qualifier dropped) is a re-shoot or a cut, not an edit note. Check the SAFETY and FRAMEWORK sections' drift first.

## The content-repurposing plan

`build/repurposing-plan.md`, one table:

| Source | Format | Audience kind | Disclaimer block | CTA | Channel | Status |
|---|---|---|---|---|---|---|
| M2.L3 clip 1 (00:04:10–00:04:55) | short-form video | clinician | clinician-education | lead magnet | LinkedIn | planned |
| M2.L3 blog outline | article | general | general-information | newsletter | website | drafted |
| Lesson summary M2.L3 | email | clinician | none (educational) | course | list | scheduled |

Rules: every repurposed piece keeps its audience kind and disclaimer; patient-facing derivatives are rewritten for reading level and reviewed, never cut from clinician footage; no piece carries a claim its source lesson did not verify; each piece names one CTA from the offer ladder.

Feed the plan into the content calendar (`output-templates.md` §14) and log any measurable effect in the case-study experiment log.
