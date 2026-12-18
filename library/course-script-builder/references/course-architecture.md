# Course strategy, positioning and curriculum architecture

Modes 2 and 3. Positioning decides what the course promises and to whom; the curriculum is built backward from that promise. The source courses' module order is not a starting point.

## Contents

1. Positioning document (Mode 2)
2. Evidence basis by pillar
3. Example content pillars for a clinician-education course
4. Backward design
5. Module specification
6. Sequencing rules
7. Separating clinical education from business education
8. Group and one-to-one touchpoints
9. The curriculum blueprint and the approval gate

## 1. Positioning document (Mode 2)

`build/positioning.md` answers, in this order. Where the intake left a gap, propose two options with the trade-off and mark the choice as an assumption.

| Field | What good looks like |
|---|---|
| Exact audience | profession, credential, prescribing authority, experience level, setting |
| Jurisdiction | country or countries; which guidelines, regulators and privacy laws apply |
| Primary problem | stated the way the audience says it, not the way the user says it |
| Desired transformation | observable: "can do X, has built Y, stops doing Z" |
| Course scope | what is covered, at what depth |
| Not covered | explicit exclusions, especially emergency care and patient-specific advice |
| Prerequisites | licence, training, existing systems |
| Unique point of view | the claim the sources would not make; the user's method and its name |
| Evidence standard | what counts as verified, how uncertainty is disclosed, review date |
| Delivery format and length | lessons, minutes, live components |
| Clinical depth | prescriber-level or recognition-and-referral level |
| Business outcome | the offer this course sits in, and the next offer it leads to |
| Differentiation | versus the sources and versus other courses the audience already saw |
| Qualification | why the user can teach this, with the evidence basis by pillar (§2) |

## 2. Evidence basis by pillar

For each pillar, state which basis the teaching rests on. This drives the evidence labels in scripts and the honesty of the marketing.

| Basis | Label used in content | Marketing may say |
|---|---|---|
| Clinical expertise | "In practice, I ..." | "taught by a practising clinician" |
| Documented experience | "In my practice, measured over N months, ..." with the measurement method | the measured result, with its limits |
| Published evidence | citation to guideline, review, trial, label | "evidence-informed" |
| Developing hypothesis | "My working hypothesis is ..." | nothing; hypotheses are not proof |

## 3. Default content pillars (customise, do not impose)

1. Foundations of safe medication management.
2. Evidence-informed integrative care.
3. Clinical integration and decision-making.
4. Responsible AI use in clinical and business workflows.
5. Private-practice positioning, systems, branding and client acquisition.
6. Implementation, measurement and continuous improvement.

Use a pillar only if the transformation needs it. A course promising "a documented integrative protocol for your practice" needs pillars 1–3 and 6 in depth and pillar 4 only as far as documentation tooling; a course promising "an AI-assisted practice that attracts the right patients ethically" needs 4–6 in depth and 1–3 only as boundaries.

## 4. Backward design

1. Write the transformation as a list of observable capabilities ("can grade the evidence for a supplement in ten minutes", "has a written interaction-check step before any addition").
2. For each capability, name the deliverable the student produces to prove it (a completed worksheet, a protocol draft, a documented workflow).
3. Group deliverables into modules by dependency, not by topic.
4. Only then map source material onto lessons. Anything in the sources that supports no capability goes to `unused` in the ledger, not into the course.

## 5. Module specification

Every module plan (`build/modules/M<n>.md`) carries these fields. Missing fields are filled or marked `[GAP]`; never left blank.

| Field | Content |
|---|---|
| Purpose | one sentence |
| Transformation | the capability this module delivers |
| Learning objectives | 3–5, observable, using verbs that can be assessed |
| Lessons | title, one-line outcome, target minutes |
| Sequence and rationale | why each lesson sits where it does |
| Evidence and fact-checking | the claims this module makes and their verification requirements, from the clinical register |
| Practical exercise | what the student does, and the deliverable |
| Clinical or business example | the user's own, de-identified, or `[GAP]` |
| Student deliverable | the artefact they complete |
| Common mistakes | 3–5, from anti-patterns in the ledger plus the user's experience |
| Scope and safety boundaries | what this module does not do; referral and emergency lines; audience separation |
| Estimated teaching time | sum of lessons at 140 wpm plus exercise time |
| Connection to the next module | what the student now has that the next module builds on |
| Group or one-to-one touchpoint | the natural place where live support adds what recorded lessons cannot |

## 6. Sequencing rules

- Safety boundaries and scope come before any technique that could be misapplied.
- Assessment before intervention; monitoring before optimisation.
- Foundations of conventional management before integrative additions, so the additions are always framed as additions to a safe plan.
- Privacy and oversight before any AI workflow lesson.
- Positioning before marketing tactics; systems before scale.
- Measurement lesson placed where the student has something to measure, then revisited at the end.
- One "opinion lesson" per module where the user's point of view is explicit.

## 7. Separating clinical education from business education

They share a course but not a lesson. Rules:

- A lesson is either clinical, business, or AI-workflow; the header says which. A clinical lesson may mention a business implication in the recap and no more.
- Disclaimers differ: clinical lessons carry the clinician-education and non-patient-specific statement; business lessons carry the no-guaranteed-results statement; AI lessons carry the human-oversight and privacy statement (`clinical-quality-and-safety.md`, `ai-privacy-and-ethics.md`).
- Patient-facing material is never a lesson in a clinician course; it is an asset (patient-education outline) with its own reading level and review.
- Case-study material from the user's own practice is labelled by result category (business, operations, product, clinical) wherever it appears.

## 8. Group and one-to-one touchpoints

Recorded lessons teach the method. Live support is justified where the student must apply it to their own situation and get feedback: protocol review, workflow audit, positioning critique, documentation review, first-month implementation. In each module plan, name the specific touchpoint and what it adds; this becomes the honest justification in `offer-ladder.md` for why the higher-touch offers exist.

## 9. The curriculum blueprint and the approval gate

`build/blueprint.md` from `templates/curriculum-blueprint.md`: promise, who it is for and not for, pillars used and why, module map with lesson outcomes and minutes, evidence and safety requirements per module, what comes from sources (adapted) versus the user's own versus gaps, assets and lead magnet plan, offer touchpoints, and the structure comparison against each source (originality-and-ip.md §4).

Present it and ask for a yes, with two or three specific alternatives offered rather than an open "what do you think". Do not write more than one sample lesson script until the blueprint is approved. Record the approval in `project.json`.
