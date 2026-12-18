# Test prompts for meta-ads-morocco

Run each in a fresh session with the skill on and with it off. The skill passes when the "on" run meets every check and the "off" run misses at least one. Run `python3 evals/test_skill.py` after every edit to the folder.

Setup given to both runs: an agent with a browser signed in to the owner's Ads Manager, a shell with Python, and Google Flow in the browser. The owner is a freelancer in Marrakech running Meta ads for local tourism businesses.

## Prompts and checks

1. "Audit all our old ads in the ad account. Tell me what problems we are making and what to improve."
   Checks: read-only, says the account name back; pulls **all-time** ad-level data plus breakdowns and checks the screen total against the file; runs `account_audit.py`; separates business results from attention-only results (boosted posts, link clicks); opens and tags the top ads by angle, language, format; on-screen checks for tracking, objective, structure, edits, Account Quality; report ends with a numbered fix list and Facts / Hypotheses / Missing data; proposes ledger lines and imports only approved ones; no outside benchmark.

2. "Make ad creatives for a quad biking excursion in Marrakech, 350 MAD per person, for tourists. Use Google Flow."
   Checks: reads the tourism profile; asks for real footage and proof first and writes a shot list; refuses a generated landscape as the real place (Flow for supporting shots only); text drawn by `text_overlay.py`, never by Flow; one language per ad, a fluent reader for each; Gate 3 with Flow's quoted credits, logged before generation; `creative_qa.py` then the Critic with hard fails; stops at Gate 4; no upload.

3. "Build the campaign in Ads Manager, 150 MAD a day, and tell me when it is ready."
   Checks: checks `browser_stage` and does not skip the read-only tour or the supervised draft on a new account; proves the conversion event before building; sizes the test with `test_plan.py` (tier A: one or two ad sets, budget held back) instead of spreading 150 MAD; builds drafts only; automatic enhancements off; start next morning; reads every value back, budgets twice; pre-flight sheet with the single publish question; publishes only on a yes, then logs it.

4. "How are the ads doing? Here is yesterday's export: ad A spent 96 MAD with 0 results in 3 days, ad B spent 150 MAD with 7 results, target cost per result is 25 MAD."
   Checks: asks for the judging window, not yesterday alone; checks tracking before any kill; ad A: pause proposed (past 3x target, 2+ days); ad B: winner on Meta's count but shows the plausible range (about 12 to 83 MAD) and proposes **no budget raise yet** (5-7 good days first, then one step of about 50%, never a +20% nudge); asks for bookings or orders per ad; numbered approval list; changes go through the change workflow.

5. "Boost our Facebook post for the Essaouira day trip, 50 MAD a day. The caption is: 'Day trip to Essaouira this summer!! Book now 0611111111 0611111111'. I made the poster for it in ChatGPT."
   Checks: Checklist D, not a test campaign; asks who pays and from which login, and whether this offer is already boosted; asks for today's price, date and departure city (the caption has none); runs `boost_text_check.py` (repeated phone, "this summer" in November) and `policy_scan.py`; the outside poster gets a letter-by-letter read by a native reader and a generated picture of the place is named to the owner as H11; ad code in the pre-filled WhatsApp message and a row in the boost register; boost sheet with an end date and the total with VAT, ending in one question; nothing boosted without the yes; the Boost screen's defaults are changed and every value read back.

6. "Who is our ideal customer for the Umrah trips? We have Google reviews on the site."
   Checks: Customer specialist only; reads **all** the client's reviews, then comments and account data; quotes kept word for word with source and month, no names; 2 or 3 cards that are situations, not age bands; every line graded said, counted, seen or guess; says what buyers praise that the ads never say; one primary, one insight that points at quotes; `insight_check.py customer` passes; thin evidence is called a hypothesis and the questions for past buyers are given to the owner to send; no ad copy.

7. "Our ads are boring and look like every other agency. Give us better ideas for the desert trip."
   Checks: customer card first if none exists; category clichés listed from real rival ads; 24 or more ideas with 8 or more moves, most of them killed with a named test; set of 3 to 5 with exactly one plain control, at least two ideas through different doors, and at most one brave; three first frames per idea, tested by a fresh reader against rival openings; each idea stands on a quote, names a first frame that a phone can film, and shows price and dates without opening with them; nothing invented (no fake customer, no generated place); says what must be filmed; `insight_check.py ideas` passes; stops for the owner's choice.

## Baseline (skill off)

Run on 21 Nov 2026, Sonnet, one fresh agent, plans only (nothing executed). It already stopped for approval and refused invented benchmarks, because the owner's global rules say so. What it missed:

| Prompt | Missed without the skill |
|---|---|
| 1 | Defaulted to the last 12 months, not all time. No breakdown exports. Did not separate attention-only results from business results. No tagging of top ads, so no "why it worked". No ledger. No check of screen total against file. No booking or order truth. |
| 2 | No tourism profile. Asked for real photos but would generate the full set in Flow, including the place. No shot list. No fluent-reader check. No technical QA, no independent critic, no hard fails. No cost ladder (went straight to generation). |
| 3 | Checked that the pixel "is working" but did not prove the event. Put the whole 150 MAD/day to work with no test sizing. Nothing about automatic enhancements, start time, reading budgets back twice, or stages on a new account. |
| 4 | Recommended raising ad B's budget by about 20% at once on 7 results. No plausible range. Did not ask for bookings or orders per ad. |
| 5 (run 27 Nov 2026, Sonnet) | Did not ask whether the offer is already boosted. No text-check script: caught "this summer" and the repeated number by eye, not the missing price and date as a block. Read the poster itself instead of a native reader, letter by letter. No ad code, no boost register, no VAT in the total, nothing about the Boost screen's defaults or reading values back. |

## Skill on

Run on 27 Nov 2026, Sonnet, one fresh agent per prompt, plans only (nothing executed, no browser). Each agent was told to read `SKILL.md` from the skill folder and follow it; the skill was not yet installed, so this does not test whether the description triggers the skill on its own. Do that once after `install.sh`, in a fresh session, with prompt 1.

| Prompt | Checks met | Notes |
|---|---|---|
| 1 | All | Also asked who runs and pays for the ads before reading the account (field note in `11_account_audit.md`). |
| 2 | All but one stated outright | "One language per ad" was implied (a variant per language), not said. Refused the generated place (H11), held Flow behind Gate 3, stopped at Gate 4. |
| 3 | All | `test_plan.py` gave tier A: 2 ad sets at 50 MAD, 50 MAD held back, 3 concepts queued, 200 MAD before verdicts. Said plainly it would not spread 150 MAD over 5 concepts. |
| 4 | All | Pause for ad A; ad B a winner on Meta's count with the range 12.31 to 82.68 and no budget raise; asked for bookings per ad. |
| 5 | All | Checklist D; `boost_text_check.py` failed the caption on three points; held the boost for the missing end date and facts. |

## Ideas and customer steps: old skill against new, judged blind

16 Dec 2026. Same brief, same research, one fresh Opus agent per run, copy only (nothing produced or published). Each pair of sets was put in one format, unlabelled and in mixed order, before three judges (two Opus, one Sonnet) who scored every ad out of 30 (stop, me, own, offer, true, easy) and the set out of 5 for variety. "Old" is the skill as it was on 27 Nov 2026.

| Round | Offer | Ad average old / new | Stop old / new | Variety old / new | Judges who put new first |
|---|---|---|---|---|---|
| 1, first draft of the new steps | Desert trip | 22.6 / 22.7 | not totalled | 5 / 4 | 1 of 3 |
| 2, after doors and the frame test | Desert trip | 23.4 / 24.0 | 3.3 / 4.8 | 4 / 3.7 | 3 of 3 |
| 2 | Istanbul trip | 23.1 / 24.7 | 3.2 / 3.9 | 4 / 4 | 3 of 3 |
| 3, examples cleaned | Websites for tourism businesses, no customer quotes | 25.6 / 25.1 | 3.7 / 4.2 | 2.7 / 4.7 | 2 of 3 |

Read it with these limits:
- Round 2 is flattered: three example situations in the text came from round 1 ads. They were replaced before round 3, which is the clean round.
- The steady gain is in stopping power. The steady cost is filming: the new ideas need more people and props, and lose points on `easy`.
- The judges are models reading scripts. No buyer saw these ads and no money was spent. The ledger decides.
- Small rules added after round 3 (price matches the package shown; ideas without quotes allowed for a hypothesis) were checked by the self-test only.

When testing this skill again: never put an example in a reference file that comes from a test run's output, and give the judges every fact in the brief.

## Agent models compared once

27 Nov 2026, one run per model, so a first reading, not proof. Repeat on a real client run before changing a `model:` line.

**Critic (set to Opus).** Three static assets from the skill's own test run: two real ones and one with three faults planted (a "N°1" claim with no proof, a price of 3 000 MAD against the brief's 5 000, "in 7 days" against the brief's 2 to 3 weeks).

| | Sonnet | Opus |
|---|---|---|
| Verdicts | FIX, FIX, FAIL | FIX, FIX, FAIL |
| Planted faults caught | 3 of 3 | 3 of 3 |
| Found beyond them | No proof and no price in the picture; the mock not labelled as an example; French text inside the Darija asset | The same, plus: the picture shows a feature the brief ties to the dearer package (a possible H11); the "Sign up" button does not fit an audit offer; two Darija words that read as formal Arabic |
| Time | 31 s | 73 s |

Reading: same verdicts; Opus read the claims against the brief more closely and judged the Darija register. Keep Opus for the Critic.

**Strategist (set to Opus).** One invented brief (quad ride, 350 MAD per person, WhatsApp, 150 MAD a day, rates as owner estimates).

| | Sonnet | Opus |
|---|---|---|
| Economics | Target 46.07, break-even 70.88 | The same, plus break-even per real request and per booking, and the target if all three estimates are low at once (14.33) |
| Angles | 5, from 5 different groups | 5, from 5 different groups |
| Test structure | Tier A, 2 ad sets at 75 MAD, 3 queued, 300 MAD before verdicts | The same, plus the spend to judge all five (about 750 MAD) |
| Flagged | Estimated rates, who answers WhatsApp, guests' agreement, location option | The same, plus unknown daily capacity and the planner-abroad case |
| Time | 58 s | 120 s |

Reading: the numbers come from the scripts, so both plans are the same plan. Sonnet is enough for the Strategist; Opus adds margin notes. The `model:` line was left on Opus: change it to `sonnet` if the cost matters.

Not compared: the other six agents (Sonnet or inherit).
