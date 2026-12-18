# Recording-ready scripts — types, structure, voice, delivery, lint

Mode 4. A script is a performance document: it has to survive being spoken by a busy clinician looking at a second monitor. It must sound like them, not like the source instructor, and every clinical claim in it must carry its evidence status.

## Contents

1. Script types
2. Runtime math and density
3. The full lesson structure (23 parts)
4. Writing for the mouth
5. Hooks that work for clinicians
6. Voice: capturing it, the fallback options, the rules
7. Evidence and safety inside a script
8. Delivery markers and production cues
9. Gaps and verification markers
10. Lint before it is called done
11. Quality bar

## 1. Script types

Ask which type, or infer from the request. Each changes the structure below.

| Type | What changes |
|---|---|
| Teleprompter | word-for-word throughout; build with `--theme teleprompter` for the on-screen reader |
| Conversational teaching | hybrid density; beats in the middle |
| Case-based lesson | opens on a de-identified case; the framework is derived from the case; the case is resolved at the end |
| Workshop | exercise-driven; pauses for the student to work; instructions are word-for-word |
| Screen-recorded tutorial | numbered demo steps with what appears on screen and the failure case |
| Webinar | frame, three teaching blocks, one demonstration, questions, one offer stated plainly |
| Short-form video | one idea, 45–90 seconds, hook in the first three seconds, no setup |
| Podcast lesson | no visual cues; signpost out loud; longer examples |
| Sales or enrolment video | follows offer-ladder.md; every claim evidenced; no fake urgency |
| Patient-facing educational video | separate file, plain language, reading level stated, patient disclaimer, never individual advice |
| Clinician-facing educational video | the default; clinician-education disclaimer |

## 2. Runtime math and density

- Spoken pace 130–150 words per minute; use 140 unless `recording_review.py` has measured the user's real pace.
- A 15-minute lesson is about 2,100 spoken words. Demo narration counts at half density.
- Print the target runtime and the actual word count at the top of every lesson.

| Always word-for-word | Beats are fine |
|---|---|
| Hook (first 15 seconds) | Explanatory middle |
| Every number, dose range, threshold, interaction statement | Analogies and asides |
| Safety limitations and disclaimers | Recap prose |
| Transitions and the bridge | Demo narration (steps listed, words improvised) |
| The CTA | |

## 3. The full lesson structure

`templates/script-lesson.md` carries the skeleton. Sections keep these headings so `script_lint.py`, `similarity_guard.py`, `voice_lint.py` and the teleprompter theme can tell spoken from non-spoken text.

| # | Section | Heading in the template | Spoken? |
|---|---|---|---|
| 1 | Lesson title | `# M1.L1 — Title` | no |
| 2 | Audience and assumed knowledge | header bullets | no |
| 3 | Intended length | header bullets | no |
| 4 | Opening hook | `## HOOK` | yes, word-for-word |
| 5 | Why it matters | `## FRAME` | yes |
| 6 | Learning objectives | `## OBJECTIVES` | yes, briefly |
| 7 | Context and definitions | `## CONTEXT` | yes |
| 8 | Main teaching sections | `## BEAT 1..n` | yes |
| 9 | Decision framework or process | `## FRAMEWORK` | yes |
| 10 | Original example or case | `## CASE` | yes |
| 11 | Important nuances | `## NUANCES` | yes |
| 12 | Common mistakes | `## MISTAKES` | yes |
| 13 | Safety limitations | `## SAFETY` | yes, word-for-word |
| 14 | Practical exercise | `## EXERCISE` | yes |
| 15 | Recap | `## RECAP + BRIDGE` | yes, word-for-word |
| 16 | Next action | inside recap | yes |
| 17 | Transition to next lesson | inside recap | yes |
| 18 | Optional call to action | `## CTA` | yes, word-for-word |
| 19 | Slide and visual cues | `## PRODUCTION SIDEBAR` → Slides | no |
| 20 | On-screen text | `## PRODUCTION SIDEBAR` → On-screen text | no |
| 21 | B-roll or demonstration | `## PRODUCTION SIDEBAR` → B-roll; `## DEMO` when there is a walkthrough | demo yes |
| 22 | References and fact-check requirements | `## REFERENCES + FACT-CHECK` | no |
| 23 | Repurposable clips | `## REPURPOSE CLIPS` | no |
| — | Gaps | `## GAPS` | no |
| — | Source ledger | `## SOURCE LEDGER` | no |

Short-form and podcast types collapse this to hook, one beat, one example, one safety line, one action. Do not force all 23 parts on a 60-second clip.

## 4. Writing for the mouth

- Short sentences. One idea each. If a line needs a second breath, it is two lines.
- Second person. Contractions. Signposts out loud ("three things here").
- No stacked qualifiers. "Do X. The exception is Y."
- Plain verbs. The avoid list in `voice_profile.py` names the AI tells.
- Precision beats reassurance: "the evidence is two small trials with different doses" is more useful, and more natural, than "the evidence is promising".
- Uncertainty is spoken as uncertainty: "we don't know yet", "the guideline says X, the newer trial says Y, here is what I do and why".

## 5. Hooks that work for clinicians

- The decision they face this week: "A patient on sertraline asks you about St John's wort. Here's the three-step check before you answer."
- The cost of the common move: "Most clinicians add a supplement without a documented interaction check. That's the line a board looks at first."
- The contradiction: "The guideline says one thing. The last two trials say another. Here's how I decide."
- Result first: "By the end of this lesson you'll have a written monitoring plan for any integrative addition."

Never open with a greeting, housekeeping, credentials, or "in this lesson we'll cover".

## 6. Voice

**Capture a real voice first.** Ask for one 200-word sample of the user speaking or writing naturally. Run `scripts/voice_profile.py <sample> --out build --name "<user>"`. It writes the envelope (sentence length, contractions, pronoun mix, hedging, register, signature words, the AI tells they never use). Write three sample lines in that voice and show them before drafting a full lesson. Note non-native patterns and keep them; the accent in the writing is part of why they are trusted.

**Fallback voice options** when no sample exists. Name the choice in the style guide so it can be swapped later.

| Option | Sound | Best for |
|---|---|---|
| Warm clinical educator | patient, plain, defines terms, uses "we" for the profession | foundational modules, mixed-experience audiences |
| Evidence-focused academic | precise, cites as it goes, names uncertainty | integrative evidence lessons, sceptical audiences |
| Practical mentor | "here's what I actually do", short sentences, checklists out loud | implementation and systems lessons |
| Premium private-practice advisor | calm, few words, assumes intelligence, no selling | positioning and offer content |
| Calm and patient-centred | slow, reflective, values-led | patient-facing assets, consent and shared-decision lessons |
| Direct implementation coach | imperative, numbered, deadline-oriented | workshops, action plans, group-call agendas |

**Rules across all voices**: match the user's own slang and profanity level exactly; never write a compliment to the audience they would not say; vary sentence length; the user's recurring words are an asset. Kill AI tells (`delve`, `leverage`, `robust`, `it's important to note`, triads of adjectives). The `no-ai-slop` and `content-humanizer` skills help when a draft reads synthetic.

**When the source's style is strong**: draft from the originality-matrix row, never with the transcript open. Re-read for sentences that sound better than the user's sample; rewrite them.

## 7. Evidence and safety inside a script

- Every clinical, medication or integrative statement in a spoken section carries either a citation in `## REFERENCES + FACT-CHECK` (guideline, label, study) or an inline `[NEEDS VERIFY: ...]`. `script_lint.py` flags uncited figures; `claim_check.py` flags unmarked clinical claims.
- Dose ranges, interactions and contraindications are spoken word-for-word, and the words include the qualifier ("in adults without hepatic impairment", "according to the current label, checked <date>").
- The `## SAFETY` section is mandatory in clinical lessons: scope of the lesson, who it is not for, when to refer, and the clinician-education statement. Templates for the wording are in `clinical-quality-and-safety.md` §7.
- Nothing addressed to an individual patient. Cases are de-identified composites, labelled as such.
- AI-workflow lessons include the oversight and privacy statement from `ai-privacy-and-ethics.md` §6.
- Business lessons include the no-guaranteed-results line.

## 8. Delivery markers and production cues

Sparingly: `[pause]`, `[slow]`, `[emphasis: word]`, `[show: what is on screen]`, `[cut]`. The production sidebar lists slides (one line per slide: title, content, visual), on-screen text callouts, B-roll, assets to prepare, links, lower-thirds and edit notes. `build_doc.py --txt --speakable` strips everything not spoken.

## 9. Gaps and verification markers

```
[GAP: your de-identified case where the interaction check changed the plan]
[GAP: your own screenshot of the intake automation, PHI removed]
[NEEDS VERIFY: dose range stated in source lesson 4 — check current label before recording]
```

Never fill a gap with an invented case or number. `script_lint.py` pulls every marker into `prep-checklist.md`.

## 10. Lint before it is called done

Run, in this order, from the script folder:

```text
script_lint.py build/script --out build/qa
voice_lint.py build/script --profile build/voice_profile.json --out build/qa
similarity_guard.py build/script --sources sources/transcripts --out build/qa
claim_check.py build/script --out build/qa --audience clinician
```

Fix the flagged lines, not the whole script. Re-run. Update `project_tracker.py set <lesson> linted`.

## 11. Quality bar

- [ ] Hook word-for-word, no greeting
- [ ] Word count printed, within 15% of target
- [ ] Objectives observable and matched by the recap
- [ ] Every clinical claim cited or marked
- [ ] Interaction, contraindication and monitoring points present where the topic needs them
- [ ] SAFETY section present in clinical lessons; audience separation intact
- [ ] Every example is the user's or a `[GAP]`
- [ ] At least one line per lesson the source would not have said
- [ ] Demo steps executable; failure case included
- [ ] Reads cleanly aloud; no sentence needs a second breath
- [ ] Similarity guard pass; voice lint 70 or above; claim check clean or explained
- [ ] Repurposable clips identified (2–4 self-contained 30–60 second passages)
