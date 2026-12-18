# Case-study and proof documentation system

Mode 7. The user applies the method to their own practice and coaching business first, documents the process, measures real results, and uses the journey as a transparent case study. The system exists to make the case study honest: baseline before change, experiments with metrics, evidence captured, and a narrative that claims only what the evidence supports.

## Contents

1. The four result categories
2. Prohibitions
3. Baseline
4. Experiment log
5. Evidence capture
6. Metrics that are actually measurable
7. Privacy in a practice case study
8. Case-study narrative
9. Turning verified lessons into education
10. Templates and files

## 1. The four result categories

Every metric, experiment and sentence in the narrative is tagged with exactly one category. They are never mixed, and none implies another.

| Category | Examples | What it can prove |
|---|---|---|
| Business and brand | leads, consultations, conversion, email list, reach, revenue (if tracked) | that a marketing or positioning change moved a business number |
| Practice operations | hours per recurring task, turnaround time, no-show rate, documentation time | that a system or AI workflow changed how the practice runs |
| Educational product | course sales, completion, student feedback, lead-magnet downloads | that the course or lead magnet performs |
| Patient or clinical outcomes | validated-scale scores, adherence, adverse events | only with a proper measurement design, appropriate consent and ethics considerations; usually **out of scope** for a business case study |

Business growth never proves clinical effectiveness. Operational time savings never prove better care. The narrative says so explicitly.

## 2. Prohibitions

- No invented, estimated-as-if-measured, rounded-up, or "polished" results.
- No metric without a starting value, an ending value, dates, and a measurement method.
- No causal claim without naming the confounders (season, referrals, price change, other campaigns).
- No testimonial without written consent and a date; no patient story without de-identification and, where required, consent.
- No clinical-outcome claim from uncontrolled practice observation presented as evidence of effectiveness.
- No revenue figures unless the user chooses to track and disclose them.

`claim_check.py --mode case-study` flags results language without a metric block, causal verbs without a confounder note, and testimonial or patient-story patterns without a consent tag.

## 3. Baseline

Taken before any change, dated. Fields (`templates/case-study-tracker.md` §1):

current offer; current audience; website status; brand positioning statement; content output (per week, by channel); email list size and growth; social reach by channel; leads per month and source; consultations per month; consultation-to-client conversion; new clients or patients per month; retention or follow-up rate; revenue (only if the user chooses to track it); current operational bottlenecks; current AI workflows and tools; current time spent on each recurring task (measured over at least one representative week, not guessed).

A baseline field that cannot be measured now is recorded as `not measured` with the reason, not as a guess.

## 4. Experiment log

One entry per change (`templates/case-study-tracker.md` §2): date; category (§1); hypothesis; action taken; tool used; intended result; metric; starting value; ending value; measurement window; evidence captured (link to §5 index); what worked; what failed; confounding factors; lesson learned; next experiment.

One change at a time where possible; when several run together, say so and do not attribute the result to one of them.

## 5. Evidence capture

An evidence index (`build/case-study/evidence-index.md`) with one row per item: id; date; type; file or link; what it shows; PHI check (who confirmed none is present); consent record where applicable.

Types: screenshots (PHI removed); analytics exports; content links; before-and-after workflow documentation; time tracking logs; lead-source tracking; consultation tracking; conversion data; user or student feedback (with consent status); consent records for testimonials; privacy-safe examples; version history of the assets changed.

## 6. Metrics that are actually measurable

| Good metric | Poor metric |
|---|---|
| Minutes per intake summary, timed over ten cases | "saves loads of time" |
| Consultation requests per month by source, from the booking system | "more enquiries" |
| Lead-magnet downloads and email opt-ins from the platform export | "went well" |
| Days from enquiry to first appointment | "faster" |
| Completion rate from the course platform | "students love it" |

Define each metric once in the tracker, including its source system, and keep the definition fixed for the whole study.

## 7. Privacy in a practice case study

- Practice metrics are aggregates. No patient is identifiable in any number, screenshot or example.
- Screenshots of any system that holds patient data are taken with data removed or replaced by dummy records.
- AI-workflow evidence shows the workflow on synthetic or de-identified inputs.
- Staff are named only with consent.
- The evidence index records the PHI check for every item.

## 8. Case-study narrative

`build/case-study/narrative.md`, in this order, each section tagged with its result categories:

1. Initial problem
2. Constraints (time, budget, regulation, credentials, market)
3. Hypothesis
4. Strategy
5. Implementation (what was actually done, in sequence, with dates)
6. Evidence (references to the index; the numbers as measured)
7. Actual result (starting and ending values; the measurement window; nothing else)
8. Limitations (confounders, sample size, duration, what was not measured)
9. Lessons
10. What will change next

Write the result section from the experiment log, not from memory. If the log shows no change or a negative change, the narrative says so; a case study that reports a failed experiment honestly is more credible and more teachable than a polished one.

## 9. Turning verified lessons into education

A lesson learned in the user's own practice may enter the course when: the experiment log entry is complete; the evidence exists in the index; the result category is stated; the limitations are stated; and the claim in the lesson matches the measured result. It enters with the "documented experience" label from `course-architecture.md` §2. A hypothesis that has not been tested is taught as a hypothesis or not at all.

## 10. Templates and files

- `templates/case-study-tracker.md`: baseline, experiment log, evidence index, metric definitions, narrative skeleton.
- `build/case-study/`: the working folder.
- `claim_check.py --mode case-study`: the deterministic check before the narrative is shared.
- `project_tracker.py`: records the baseline date and each experiment as a tracked item.
