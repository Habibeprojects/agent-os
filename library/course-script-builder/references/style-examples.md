# Style examples — input and output pairs

Four pairs showing the transformation this skill makes: source material in, the user's original, evidence-marked output out. The inputs are invented illustrations of typical source material, not quotes from any real course. Copy the moves, not the sentences. Voice comes from the user's own sample (`recording-scripts.md` §6); these outputs use the "practical mentor" fallback voice.

## Contents

1. Source wording to an original hook
2. Source clinical claim to an evidence-marked script line
3. Source hype to an ethical lead-magnet line
4. Vague practice claim to a case-study metric

## 1. Source wording to an original hook

**Input** (source transcript, lesson opening):
> "Hey everyone, welcome back! So today we're going to talk about my SAFE-STACK protocol, which honestly changed my whole practice. Before you add any supplement, you've got to run SAFE-STACK."

**Output** (`## HOOK`, user's voice):
> A patient asks whether they can add a supplement to their antidepressant. Before you answer, run three checks. Skip one and that's the gap a reviewer reads first.

What changed: no greeting; the decision the clinician faces this week leads; the proprietary name "SAFE-STACK" is dropped and the underlying logic is taught later under `{user's framework name}`; the source line is recorded only in the ledger as `SOURCE-VERBATIM` with its timestamp; the script's `## SOURCE LEDGER` lists the ledger id, never the quote.

## 2. Source clinical claim to an evidence-marked script line

**Input** (source transcript):
> "St John's wort is basically fine with SSRIs if you keep the dose low. I do it all the time."

**Output** (`## BEAT 2`, spoken):
> St John's wort with an SSRI raises a serotonergic interaction question, so this is a check, not a habit. `[NEEDS VERIFY: interaction severity and any dose dependence, against the current product label and an interaction database, checked <date>]` Some clinicians say they combine them. That's one person's practice, not evidence.

Ledger row: category `medication_claim`; evidence status `source-opinion` moved to `needs-verification`; verification required "label and interaction database"; safety flag `interaction`. The dose the source implied is not repeated anywhere until verified.

## 3. Source hype to an ethical lead-magnet line

**Input** (source sales page):
> "My students add $10k a month within 90 days. Guaranteed, or you're doing it wrong."

**Output** (lead magnet, "What to do next"):
> This guide is the intake checklist I use in my own practice. `[GAP: your measured result: start value, end value, dates, how it was measured]` Results depend on your market, credentials and effort; no income or patient-acquisition result is guaranteed.

What changed: the income claim goes to the `gtm_seed.py` do-not-claim list as `hype`; no borrowed number appears; the no-guaranteed-results wording from `clinical-quality-and-safety.md` §7 is adapted; the CTA stays single.

## 4. Vague practice claim to a case-study metric

**Input** (the user, in chat):
> "Since I started using AI for intake summaries it saves me loads of time. Put that in the case study."

**Output** (case-study experiment log row and narrative sentence):

| Metric | Start | End | Window | Method | Category |
|---|---|---|---|---|---|
| Minutes per intake summary | `[GAP]` | `[GAP]` | `[GAP: dates]` | timed over `[GAP: n]` cases, de-identified inputs | O (operations) |

> Narrative: "Time per intake summary went from `[GAP]` to `[GAP]` minutes over `[GAP]` cases. This is an operational result; it does not show better care."

What changed: "loads of time" becomes a defined, measurable metric with gaps for the user to fill; the result is tagged with one category; the narrative says what the number cannot prove. Ask the user for the measurements rather than estimating them.
