# Offer ladder — from free education to high-touch support, ethically

Mode 8. A coherent value ladder where each step earns the next by delivering real value, and where the higher-touch offers exist because they add something recorded lessons cannot. Clinician education, business coaching and patient services stay separate offers with separate claims.

## Contents

1. The default ladder
2. Offer specification
3. Why the higher-touch offer exists
4. Proof requirements and what may be claimed
5. Objections
6. The email and nurture sequence
7. Sales and enrolment content rules
8. Using gtm_seed.py

## 1. The default ladder (a model, not a mandate)

| Step | Offer | Purpose | Typical form |
|---|---|---|---|
| 1 | Free educational content | earn attention with genuine teaching | short videos, articles, clips from lessons |
| 2 | Lead magnet | one quick win in exchange for an email | checklist, clinical reference guide, scorecard (`lead-magnet-and-design.md`) |
| 3 | Educational nurture sequence | teach the method, show the evidence, disqualify honestly | 5–7 emails |
| 4 | Introductory workshop or mini-course | the student does one thing end to end | live 90 minutes or 3 short lessons |
| 5 | Core clinician course | the full method and the deliverables | recorded lessons, workbook, assets |
| 6 | Implementation group program | apply the method to their own practice with feedback | cohort calls, reviews, agendas (`output-templates.md` §19) |
| 7 | High-ticket one-to-one advisory | their specific protocol, workflow or positioning, built with them | sessions, document review, implementation support |

Remove or merge steps the user cannot deliver well. Fewer honest offers beat a full ladder of thin ones.

## 2. Offer specification

For each offer, `build/offer-ladder.md` records:

| Field | Content |
|---|---|
| Intended audience | who, and who it is not for |
| Problem solved | in the audience's words |
| Transformation | observable outcome |
| Deliverables | exactly what they receive; counts and formats |
| Boundaries | what it does not include; no patient care; no guarantees |
| Price-positioning logic | why this price relative to the step below and above; anchored on deliverables and access, never on promised outcomes |
| Proof required | what evidence must exist before this offer is sold at this claim level (§4) |
| Objections | top three and the honest answer |
| Ethical claims | the exact claims permitted, per `ai-privacy-and-ethics.md` §8 |
| Connection to the next offer | the specific moment a buyer naturally needs the next step |

## 3. Why the higher-touch offer exists

State the reason in plain terms in the offer spec and in any sales content. Acceptable reasons: the student's own protocol, documentation or workflow needs review by someone qualified; positioning requires critique of their specific market; implementation needs accountability and troubleshooting on their real systems; regulated or clinical work benefits from a second qualified opinion. Unacceptable reason: "more lessons". If the higher offer is only more content, fold it into the course.

## 4. Proof requirements and what may be claimed

| Claim level | Requires |
|---|---|
| "Taught by a practising clinician" | the credential, stated accurately |
| "Built from N sources and my own practice" | the source inventory and the case-study baseline |
| "In my practice this saved X hours per week" | experiment-log entries with measurement method, dates and limits (`case-study-system.md`) |
| "Students report ..." | real, consented feedback with dates; nothing composite |
| Any clinical outcome claim | never for business offers; for clinical education, only cited evidence, never the user's uncontrolled observations presented as outcomes |

No income guarantees, no patient-acquisition guarantees, no "results typical". Where the proof does not exist yet, the offer sells the method, the deliverables and the access, and says so.

## 5. Objections

Take objections from the ledger (`objection` type) and from the user's real conversations. For each: acknowledge in the buyer's words, reframe with the mechanism, prove with the user's own evidence or a refund policy, never with borrowed numbers. Answer the top two inside the page body; the rest in the FAQ.

## 6. The email and nurture sequence

Six emails, one job each, over roughly a week. Subject lines are rewritten from the seed, never lifted.

| # | Job | Content |
|---|---|---|
| 1 | Name the problem | one problem described precisely; no pitch |
| 2 | Show the mechanism | teach the actual method; offer is one line at the end |
| 3 | Proof or demonstration | the user's own walkthrough; if no number exists, show the process |
| 4 | Kill the top objection | one objection answered completely |
| 5 | Who it is not for | disqualify honestly |
| 6 | Close | real deadline or none; recap deliverables, price, refund policy; stop |

When nobody buys: one email a week later asking non-buyers what stopped them; reply by hand. That thread is the next sales page.

## 7. Sales and enrolment content rules

- Every claim evidenced or absent. Guarantee the refund, never the result.
- The "not for you" block is specific and present.
- Deliverables are counted and named; "not included" is stated.
- Testimonials only with a real name, consent and date, and only where professional rules allow them.
- Clinician-education offers never imply patient outcomes; patient-service offers are never sold inside the clinician course.
- The general-information or no-guaranteed-results block appears where the audience could read the content as advice.

## 8. Using gtm_seed.py

`scripts/gtm_seed.py build/value_bank.json --brief build/brief.md --price 497 --out build` writes `gtm-seed.md`: do-not-claim list (quarantined hype), headline slots, fit and not-for lists, "already tried" bullets, objections drafted as acknowledge-reframe-prove, proof points marked unverified, curriculum blocks, pricing tiers, the six-email sequence, launch assets, and the gap checklist. Every quoted line is `SOURCE-VERBATIM` working material; rewrite before anything ships. Run `claim_check.py` on the final page.
