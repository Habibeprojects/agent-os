# Intake — what the user is building, asked in stages

The source material is filtered through these answers. Without them the output is a summary of someone else's course. But a wall of questions is its own failure: ask in stages, highest-value first, with defaults, and only what the files do not already answer.

## How to ask

1. **Inspect first.** Read the digest, file names, any brief or notes the user supplied. Pre-fill every answer you can and show it as pre-filled.
2. **Stage 1 in one message**, numbered, each with a default in brackets. Tell the user they can reply `defaults`.
3. **Stage 2 only when Stage 1 makes it necessary** (clinical content, lead magnet, multi-source, case study).
4. **Stage 3 (clinical depth) only when the course is clinician-facing.**
5. If the user says "just go", fill defaults, write them under "Assumptions I filled in" in `build/brief.md`, and proceed. Never stall; never guess silently.
6. When the user does not know an answer, offer two or three sensible options with the trade-off, and label whichever you pick as an assumption.

## Stage 1 — the six that change everything

**1. Promise.** What can someone do after this course that they could not do before? Push for an outcome, not a subject. ("Integrative medicine" is a subject. "Build a safe, documented protocol for adding lifestyle and supplement interventions to a medication plan" is a promise.)

**2. Audience and credentials.** Who exactly: profession, credential, prescribing authority, years of experience, country or jurisdiction. What have they already tried that failed? *The failed attempt tells you which objections the course must clear; the jurisdiction tells you which guidelines and privacy rules apply.*

**3. Scope and boundaries.** What will the course deliberately not cover? Prerequisites? [default: no patient-specific treatment advice; no emergency management; prerequisites are the audience's existing licence and training.]

**4. Format and length.** [default: 6–10 lessons, 10–15 minutes each, talking-head with slides; case-based where clinical] Options: mini-course / standard / flagship multi-module / webinar / workshop / short-form series.

**5. Voice and delivery.** How do they want to come across? Ask for one 200-word sample of them talking or writing; one sample beats any adjective. If none, offer the labelled voice options in `recording-scripts.md` (warm clinical educator, evidence-focused academic, practical mentor, premium private-practice advisor, calm and patient-centred, direct implementation coach).

**6. Deliverable and business outcome.** [default: scripts + student workbook + one lead magnet, feeding a core course with a group-implementation upsell] What is this for commercially: free lead magnet, paid course, group program feeder, one-to-one funnel, client deliverable? Price point if known.

## Stage 2 — triggered follow-ups

| Ask | When |
|---|---|
| Why are you qualified to teach this, and which parts rest on clinical expertise, documented experience, published evidence, or a developing hypothesis? | Always for clinician-facing courses; it decides the evidence labels. |
| Which source claims do you already disagree with? | The user has watched the sources. Saves extracting material they will reject. |
| What is your unique point of view, the thing the sources would not say? | Positioning and originality both depend on it. |
| What can you demo from your own work (de-identified)? | Format includes demos or case examples. |
| Do you have your own numbers, outcomes or results, and how were they measured? | The source leans on the creator's results; the user needs substitutes or gaps. Never accept a number without a measurement method. |
| Evidence standard: guidelines only, guidelines plus peer-reviewed research, or also expert opinion clearly labelled? | Any clinical or integrative content. |
| What is the CTA and where does it live? | Lead magnet or free course. |
| Brand: colours, logo, fonts, existing brand system? | HTML/PDF deliverable. Default is the Gumroad-inspired editorial theme. |
| Language and region of the audience? | Non-US audience or non-native English; affects wording, spelling, guidelines named. |
| Script density: word-for-word or beats? | Inexperienced on camera → word-for-word; experienced → beats. Default hybrid. |
| Which offer tiers exist today, and which are planned? | Offer ladder or enrolment content requested. |
| What will you implement in your own practice first, and by when? | Case-study mode; the baseline cannot be taken later. |

## Stage 3 — clinical depth (clinician-facing courses only)

| Ask | Why it matters |
|---|---|
| Level of clinical depth: prescriber-level pharmacology, or recognition-and-referral level? | Sets what is taught versus what is signposted. |
| Which special populations must be covered (pregnancy and lactation, older adults, paediatrics, substance use, medical comorbidity)? | Omitting them silently is a safety gap; covering all of them doubles the course. |
| Which guidelines and regulators are authoritative for this audience? | The evidence standard names them; the review date is recorded. |
| Which integrative interventions are in scope, and which are out? | Interaction, product-quality and scope-of-practice work scales with the list. |
| Is AI used clinically, administratively, or both in the practices this course targets? | Decides how much of `ai-privacy-and-ethics.md` becomes lesson content. |
| Who does the human clinical review before publication, and when? | Required by the skill; name the reviewer or leave it as an open item. |

## Recording the answers

Write `build/brief.md`:

```markdown
# Course brief

- **Promise:**
- **Audience:** profession / credential / prescribing authority / experience / jurisdiction / what failed before
- **Scope:** covers / does not cover / prerequisites
- **Format:** N lessons × M minutes, style
- **Voice:** profile or sample path; three exemplar lines
- **Deliverables:** scripts / workbook / assets / lead magnet / theme
- **Business outcome:** offer position, price, next offer
- **Qualification and evidence basis:** expertise / experience / evidence / hypothesis, per pillar
- **Unique point of view:**
- **Their own assets:** demos, numbers (with measurement method), stories (de-identified)
- **Evidence standard and review date:**
- **Clinical depth and special populations:**
- **Constraints:** what must not appear; regulator or board rules
- **Clinical reviewer:**
- **Assumptions I filled in:** (list, so the user can correct them)
- **Unresolved questions:**
```

Then create `build/style-guide.md` from `templates/project-style-guide.md`. Every later phase reads both files, and the user can correct them in one place.
