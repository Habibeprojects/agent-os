# Audit wave

For agent-written records that came from a source document (rules, settings, fixtures, content). The agents that wrote them also wrote their tests, so passing tests prove the records are well formed, not that they match the source.

## Contents

- Why a full audit
- Cost: quote it first
- Steps
- Auditor prompt
- What to accept and what to refuse
- Record the result

## Why a full audit

Measured once (rule registry, 256 records written by one agent from one document): a random check of 10 found 1 defect. The full audit then led to 73 corrected records and 9 missing ones. Three had a wrong meaning. Most had checks that were too narrow (capital letters, word order, a short form of a heading). A sample tells you defects exist. It does not find them.

## Cost: quote it first

Strict: give the user this number, in tokens, before launching any wave.

`tokens per agent ≈ fixed overhead + reading + 800 × records it must judge`

- **Fixed overhead** is what an agent costs before it does anything (its system prompt, tools and loaded instructions). Measured here: an agent that used no tools reported about 69 thousand tokens. Measure it once per setup the same way.
- **Reading** is the source plus the batch digest plus any contract file.
- Measured: three auditors on the strongest model, about 85 records each and about 30 thousand tokens of reading, used 162 to 176 thousand tokens each. The formula gives 167 thousand.
- At plan time the record count is not known: give a range and say so. Quote again after wave 1, when the records exist.
- Say what the number is based on ("three auditors, about 85 records each, about 510 thousand tokens").

## Steps

1. **Build one digest per auditor.** One compact block per record, without examples you do not want judged. From the project root, run this skill's `scripts/batch_files.py "<glob>" --batches 3 --out <scratch folder>` for a plain split, or write a short script when records need reshaping. A digest cuts each auditor's tool calls to about 15.
2. **Split by kind, not at random**, so each auditor sees related records together. 70 to 100 records per auditor.
3. **Give each auditor a reverse pass**: a share of the source to walk statement by statement, looking for instructions that have no record. Divide the source sections between the auditors.
4. **Launch them in one message**, read-only, with the prompt below.
5. **Verify every finding yourself.** Print the cited source lines and the named records, and compare. Auditors are wrong too: refuse a finding whose citation does not say what the auditor claims.
6. **Fix in one scripted pass.** A script that loads each record, applies one small function per finding, and writes the file back in the house format. Hand edits of 70 files lose track.
7. **Run the suite.** Each record's own good and bad examples must run in it. If a changed record fails its example, the fix is wrong.
   - If the suite fails, go back to step 6 for that record. Finish only when every test passes.

## Auditor prompt

Default shape. Keep the finding format strict, it is what makes step 5 fast.

```text
You are an independent auditor. <What the records are> was written from one source document.
Your job is to find where the records do not match the source. You change nothing. Read only.

Read these files completely before you judge anything:
1. The source: "<path>". Read all of it. Line numbers matter, you will cite them.
2. Your batch (<n> records), one compact block per record: "<digest path>"
3. <The contract file that says what each check or field really does>: "<path>"

Background you need: <ids, closed lists, what each status means, any template fact>.

Part 1. For each record ask:
a. Source: does the place named exist, and does the source really say this? Flag invented
   content, changed meaning, a missing condition, a quoted text that differs by one character.
b. Scope: too wide or too narrow?
c. Date and status: do they match the source? Does "replaces" point the right way?
d. Category or tier: does it fit the source's own definition?
e. Check: does it really enforce the text? Flag a check that misses an obvious case the source
   itself names, a check that flags a correct item, a pattern mistake, a record left unchecked
   that plain code could check with an existing check type, and wrong examples.

Part 2. Reverse check. Go through <source sections> statement by statement. For each
instruction, search "<records folder>" for a record that covers it. List only those with none.

Rules for you: do not edit, create or delete any file. A finding must cite the source line
number and quote the few words that prove it. No style opinions. Do not pad.

Your final message, in this exact shape:
CHECKED: <number really compared> of <n>
FINDINGS (most serious first), one block each:
- id: ...
  severity: WRONG (contradicts or invents) | GAP (check misses or over-flags) | MINOR
  kind: source | scope | date-status | tier | check | example
  source says: "<short quote>" (line N)
  record says: <what it has>
  fix: <the exact change>
MISSING (from Part 2):
- "<short quote>" (line N): no record found. Searched for: <words>
NOT SURE: anything you could not decide, with the reason.
```

## What to accept and what to refuse

- **Accept** a wider pattern when the source's own wording is the missed case.
- **Accept** a narrower scope when the source limits it. **Accept** a wider scope only when the source says "every" or the section is headed as universal.
- **Refuse** an invented date. When the source gives only a month, leave the date empty and put the month in the reference.
- **Refuse** a wider ban where the word can be correct in another context. Write a question for the client instead.
- **Refuse** a status change that goes against the source's own decision table. Put the disagreement on the question list.
- **Refuse** records for app behaviour that is not about the content being checked. List them as "not a record".
- When a new check could flag correct items (a pattern that assumes a line format the source does not state), choose the narrower check.

## Record the result

Add a dated section to the project's conflicts or review file: what was fixed, by kind and with counts you measured, what was left unchanged on purpose and why, and the before and after numbers. Add new questions for the client to the question file. Tell the user the real cost next to the quote you gave.
