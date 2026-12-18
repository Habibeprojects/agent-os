# Originality and intellectual-property safety

The supplied courses are learning inputs. The user's product must be meaningfully original in structure, language, examples and framework, while remaining traceable internally so every claim can be checked. This file defines the workflow, the risk classes, the checks, and the originality report that ships before final delivery.

## Contents

1. The originality workflow
2. What transfers and what does not
3. Risk classes and mitigations
4. Structural originality
5. Attribution, citation and permission
6. Traceability without leakage
7. The originality check (Gate 3)

## 1. The originality workflow

Every lesson passes through these steps, and the originality matrix (`build/originality-matrix.md`) records them:

```
SOURCE INSIGHT        what the source taught (ledger id)
→ GENERAL PRINCIPLE   the underlying, non-proprietary knowledge
→ RELEVANCE           why the user's audience needs it, or why not
→ USER'S PERSPECTIVE  the user's opinion, experience, disagreement, extension
→ ORIGINAL EXAMPLE    the user's own de-identified case, demo or data, or a [GAP]
→ ORIGINAL FRAMEWORK  the user's own structure and naming for the method
→ EVIDENCE            guideline, primary source, user data, or a verification marker
→ FINAL LESSON        written from the matrix row, not from the transcript
```

Matrix row format:

| Ledger id | General principle | Relevance | User's perspective | Original example | Original framework | Evidence | Lesson |
|---|---|---|---|---|---|---|---|

A lesson whose row has an empty "User's perspective" column is a paraphrase, however well worded. Fill it or flag it.

## 2. What transfers and what does not

| Transfers freely | Transfers with rework | Does not transfer |
|---|---|---|
| Facts, guidelines, published evidence | The logic of a general framework, restructured and renamed | The source's sentences and phrasing |
| Teaching methods (case-first, worked example, quiz) | Objections and their answers, in the user's words | Proprietary names, acronyms, mnemonics |
| Common knowledge of the field | Exercise ideas, rewritten | The source's stories, patients, clients, diagrams |
| The user's own experience | The consensus topic list, in the user's order | The source's distinctive module order or lesson sequence |

## 3. Risk classes and mitigations

| Risk | Signal | Mitigation |
|---|---|---|
| `low` | General knowledge, reworded, different example | None beyond the normal rewrite |
| `medium` | Distinctive structure or example; a memorable framing | Restructure at section level; new example; note in matrix |
| `high` | Proprietary name, acronym, story, diagram, or a sequence only this source uses; a claim only this source makes | Do not reuse the name or story. Either teach the general principle under the user's own name and structure, cite the source as the origin of the idea, or obtain permission. Record the decision in the ledger |

`similarity_guard.py` catches copied and lightly reworded wording (8-word windows by default, fail at 12 words or 5% overlap). It does not catch copied structure, sentence-by-sentence paraphrase, or copied ideas. Those need the matrix and a human read.

## 4. Structural originality

Build the curriculum backward from the promised transformation (course-architecture.md). Then compare against each source's module map in the extraction report:

- Same topics in the same order as one source → restructure unless there is an independent reason (a guideline's own sequence, a clinical workflow's natural order). State that reason in the blueprint.
- Same lesson titles or the same distinctive lesson pairing → rename and regroup.
- The user's pillars, the user's method name, and the user's implementation sequence should be visible in the blueprint. If they are not, the curriculum is derivative.

## 5. Attribution, citation and permission

- A concept that is genuinely the source creator's own contribution (not general knowledge) is attributed by name when taught: "X describes this as ..." Then the user adds their own perspective.
- A short verbatim quotation may be used with quotation marks and attribution, kept short.
- A proprietary framework, diagram, worksheet or assessment requires permission before reuse. Recommend asking; otherwise build an original one.
- Clinical facts are cited to the guideline, label or study, never to the course instructor.
- Recommend citation or permission explicitly in the ledger's `notes` column and in the originality report.

## 6. Traceability without leakage

Internal traceability is mandatory; leakage is forbidden. The two live in different places:

- **Ledger and value bank**: source citations, timestamps, `SOURCE-VERBATIM` quotes. Working material only.
- **Script's SOURCE LEDGER section**: ledger ids and citations, never quoted text. Not spoken, not published; `build_doc.py --speakable` strips it.
- **Published assets**: only the user's expression, the user's citations to primary sources, and any deliberate attributed quotation.

Never draft prose with the transcript open. Draft from the matrix row. After drafting, re-read for any sentence that sounds better than the user's own sample; that is usually the source talking.

## 7. The originality check (Gate 3)

Before final delivery, produce `build/qa/originality-report.md`:

1. `similarity_guard.py <script-folder> --sources <transcripts>` verdict per lesson, with the flagged passages and how each was rewritten.
2. Structure comparison: the user's module map beside each source's map, with the independent reason for any shared sequence.
3. Framework and naming audit: every named framework, acronym and diagram in the product, with `own` / `attributed` / `permission-needed`.
4. Example audit: every case, story and demo with `user's own` / `gap` / `attributed`.
5. Matrix completeness: rows with an empty "User's perspective" column, listed.
6. Recommendations for citation or permission still outstanding.

Gate 3 passes when the guard verdict is `pass` or every `warn` is explained, no `high` risk row lacks a mitigation, and the user's perspective is visible in every lesson.
