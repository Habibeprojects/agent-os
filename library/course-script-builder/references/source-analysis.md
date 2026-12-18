# Source analysis — inventory, extraction, ledgers, synthesis

Mode 1. The job is to understand what makes the source valuable, what is relevant to the user's intended course, what must not be reused too closely, and what the user can add. Sources are research inputs. They are not templates.

## Contents

1. Source inventory and coverage (Gate 1)
2. The extraction taxonomy
3. No-skip rules and the executability test
4. Claim registers: clinical, medication, integrative, AI and business
5. The hype and unverified-claim filter
6. The source ledger schema
7. Multi-source synthesis: consensus, contradictions, gaps
8. The extraction report
9. The persistent value library
10. Working method

## 1. Source inventory and coverage (Gate 1)

Run `scripts/source_ledger.py inventory <sources-folder> --out build` first. It lists every file with size, type, word count, content hash (duplicates), readability (unreadable and empty files are flagged, never dropped), and a `todo` status. It also reads `transcript_manifest.json` when present so failed transcriptions appear in the inventory.

Coverage ledger statuses, one row per file or section:

| Status | Meaning |
|---|---|
| `processed` | read in full and extracted |
| `skimmed` | read with the no-skip rules loaded; nothing extractable |
| `duplicate` | same content hash or same lesson as another file; name the original |
| `unreadable` | binary, corrupt, image-only PDF, empty transcript; say what was tried |
| `skipped` | deliberately not processed; reason required |

Gate 1 passes only when `scripts/source_ledger.py validate build/coverage_ledger.json` reports zero `todo` rows and zero skipped rows without a reason. Report skipped and unreadable items to the user in the summary; do not bury them in the file.

Duplicates are common in course exports (the same welcome video in three modules; a transcript and its SRT). Mark them, do not extract them twice.

## 2. The extraction taxonomy

Every candidate gets a type. The type decides how it may be used later.

| Type | What it is | How it transfers |
|---|---|---|
| `concept` | A core idea the audience must understand | Teach it in the user's words with the user's example |
| `framework` | A named model with parts | Keep the underlying logic if it is general knowledge; rename, restructure and re-example it; never reuse the source's proprietary name, acronym or diagram (see originality-and-ip.md) |
| `mechanic` | An exact procedure, sequence, setting, threshold | Highest value. Keep in substance, verify, cite |
| `teaching_method` | How the source teaches: case-first, worked example, quiz, demo, objection-first | Methods are not protected; reuse the method with new content |
| `example` / `story` | A case, client, patient, before-and-after | Do not transfer. Mark a slot for the user's own de-identified example |
| `exercise` | A worksheet, drill, reflection, quiz | Reuse the idea of the exercise; write a new one |
| `objection` | A doubt the source pre-empts | Transfers; objections are audience-level |
| `clinical_claim` | A statement about diagnosis, prognosis, treatment effect, monitoring | Goes to the clinical register; `needs-verification` until sourced |
| `medication_claim` | Indication, dose, titration, interaction, adverse effect, discontinuation | Clinical register; verify against label, guideline or primary source before use |
| `integrative_claim` | Effect, dose, interaction, product-quality or lab claim about a supplement, lifestyle or mind-body intervention | Clinical register; evidence quality graded (see clinical-quality-and-safety.md) |
| `ai_tactic` | An AI workflow, prompt, automation | Business register; check privacy and oversight before recommending |
| `business_tactic` | Positioning, pricing, marketing, systems | Business register; check ethical-marketing rules |
| `number` | Any figure | Carry with source and confidence; never invent adjacent numbers |
| `tool` | Software, service, template | Exact names; Whisper mangles these |
| `anti_pattern` | What not to do and why | High transfer value |
| `hype` | Unverified market, income, outcome or urgency claim | Quarantine |
| `low_value` | Repetition, upsell, housekeeping, credential-building | Compress to one line in the coverage ledger |

`extract_value.py` assigns the machine-detectable subset (framework, mechanic, exact_input, number, conditional, failure, anti_pattern, tool, objection, story, hype). The human pass adds `concept`, `teaching_method`, `exercise`, `clinical_claim`, `medication_claim`, `integrative_claim`, `ai_tactic`, `business_tactic`, `low_value`.

## 3. No-skip rules and the executability test

Summarise prose. Never summarise mechanics. These always go in with full detail:

1. Any numbered or sequenced procedure, all steps in order.
2. Any number: dose, range, threshold, timeframe, frequency, price, percentage.
3. Any exact input: prompt, formula, checklist item, setting, command.
4. Any named thing: drug, supplement, tool, guideline, scale, regulator.
5. Any conditional: "if X then Y, unless Z". The exceptions are where expertise lives.
6. Any order dependency and any monitoring point.
7. Any failure mode or adverse event the source describes.
8. Any scope, referral or safety boundary the source states.

The test: could the user execute or teach this from the ledger alone, without the video? If not, it was compressed too far. Conversely, introductions, recaps, community pitches and repeated material compress to one line.

## 4. Claim registers

Two registers sit alongside the value bank, because they get different reviewers.

**Clinical register** (`clinical_claim`, `medication_claim`, `integrative_claim`): each row carries the claim, the source citation, whether the source cited anything, the evidence status, the verification requirement, the special populations it touches, and the safety flag (interaction, contraindication, emergency boundary, scope). This register is the input to `evidence-report.md` and is reviewed by the clinician before any claim reaches a script.

**Business and AI register** (`ai_tactic`, `business_tactic`, `hype`): each row carries the tactic, the privacy or oversight question it raises, the ethical-marketing question it raises, and whether it applies in the user's jurisdiction and professional rules.

## 5. The hype and unverified-claim filter

Flag as `hype`, never carry as fact:

- Market size, "the industry is worth", "everyone is doing this"
- Income, client-count and outcome claims about the creator or unnamed students
- Clinical outcome claims with no citation ("patients improve dramatically")
- Guarantees, scarcity, urgency
- Tool claims that are version-dependent (mark `time-sensitive` with the recording date)

Flagging is not dismissal. Note why it is unverified. If the user has their own evidence for the same claim, it becomes theirs, legitimately, with their measurement method attached.

## 6. The source ledger schema

One row per extracted claim or asset. `scripts/source_ledger.py from-bank build/value_bank.json` seeds it from the machine pass; the human pass completes the judgement columns.

| Column | Values |
|---|---|
| `id` | stable id |
| `source_file` | file name |
| `module` / `lesson` | as named in the source |
| `locator` | timestamp `hh:mm:ss` or page |
| `claim` | the extracted teaching or claim, in your words; verbatim only inside quotes labelled `SOURCE-VERBATIM` |
| `category` | taxonomy type |
| `relevance` | `core` / `supporting` / `bonus` / `unused` for the user's intended course |
| `evidence_status` | `verified` / `source-opinion` / `user-experience` / `ai-suggestion` / `needs-verification` / `contradicted` |
| `planned_use` | module.lesson, asset, lead magnet, dropped (reason) |
| `originality_risk` | `low` (general knowledge, reworded), `medium` (source's structure or example is distinctive), `high` (proprietary name, acronym, story, diagram, or a sequence only this source uses) |
| `verification_required` | what must be checked and against what (guideline, label, primary study, user's own data) |
| `notes` | contradictions, special populations, safety flags |

Validate with `scripts/source_ledger.py validate build/source_ledger.json`: every row needs category, relevance, evidence_status, planned_use and originality_risk; `high` risk rows need a planned mitigation; `needs-verification` rows with `planned_use` in a script need a verification_required entry.

## 7. Multi-source synthesis

Mining one course caps the user at "derivative of that course". Mining three to five and cross-referencing answers different questions. `scripts/merge_sources.py bankA bankB ... --out build/merged --must-cover "topic, topic"` writes `consensus.md`:

| Section | What it means | What to do with it |
|---|---|---|
| Consensus | taught by two or more sources | It is convention, not truth. Cover it or the audience notices; verify anything load-bearing before repeating it. Never copy a shared structure just because it is shared. |
| Gaps | topics no source covers well | The user's differentiation. Decide per row: build the lesson or drop the topic and say why. |
| Contradictions | numeric or negation conflicts between sources | Each one is a lesson: "three say X, one says the opposite, here is how to tell which situation you are in". Disclose the disagreement rather than picking silently. |
| Unique to one source | one creator's edge or one creator's opinion | Find a second source, test it, or teach it explicitly as one opinion. HYPE rows never transfer. |

Limits, stated in the report and repeated to the user: similarity is lexical, so the same idea in different vocabulary will not cluster; numeric conflicts compare like units only; silence is not disagreement. Read the citations before teaching a conflict.

## 8. The extraction report

`build/extraction-report.md`, the narrative output of Mode 1. Structure in `output-templates.md` §1. It contains, in order: source inventory summary; coverage map (which topics each source covers, as a table); module and lesson map per source; core concepts; useful frameworks with originality risk; clinical, medication and integrative claim registers; AI and business tactics; examples and case studies (slots, not transfers); exercises and worksheets; objections addressed; teaching methods used; repeated or low-value sections; contradictions; missing topics; claims requiring verification; relevance to the intended course; concepts not to reuse closely; differentiation opportunities; processing ledger.

## 9. The persistent value library

`scripts/value_library.py` accumulates every mined bank into one append-only library under the user's Obsidian vault (override the path with `--library`). Before mining a new course, `value_library.py check <new value_bank.json>` says which "new" frameworks are already banked and from where. `search` finds prior material before scripting a lesson. `export` writes Obsidian notes. A claim repeated across courses is convention or copying, not evidence; the library's own output says so.

## 10. Working method

1. Inventory (`source_ledger.py inventory`). Report unreadables and duplicates immediately.
2. Machine pass (`extract_value.py --goal`). Read the densest lessons in full.
3. Read the rest with the no-skip rules loaded; open any lesson where a skim hits a number, a sequence, a drug or supplement name, or a safety statement.
4. Fill the value bank by type, then the claim registers, then the source ledger judgement columns.
5. Several sources: `merge_sources.py`, then decide every gap and contradiction row.
6. Complete the coverage ledger; run `source_ledger.py validate`.
7. Write the extraction report.
8. Tell the user: the strongest three transferable assets, the biggest gap only they can fill, the claims that need verification before anything is taught, the sections dropped that they might disagree with, and the originality risks found.
