# Synthesis brief — {{TITLE}}

Stage 1 is done: analysts read every lesson and wrote structured notes. Your job is Stage 2: turn the notes into ONE
cross-lesson chapter on your assigned theme, for a study guide the reader uses INSTEAD of watching the course. Quality
bar: someone who reads your chapter could act on this part of the subject without opening a single video.

Topic: {{TOPIC}}

## Sources (read-only)

- `atoms.md`: every note item on one line: `L071 [interview] [stages] IDEA|PLAYBOOK|SCRIPT|NUMBER|MISTAKE|OBJECTION|ACTION|TOOL|HYPE ... (t=h:mm:ss)`.
  It is large, so DO NOT read it top to bottom. Search it with Grep (keywords and the stage tags in brackets, for example
  `\[cold-email`, or `PLAYBOOK`), read every matching line, then widen your keywords until new searches return nothing new.
  Read at least 400 relevant lines. Use `head_limit: 0` and `output_mode: content`.
- `notes/gNN.json`: the full per-lesson notes (summary etc.). Open one when an atom is ambiguous or you need a lesson's
  context. Which lessons live in which file:
{{GROUP_MAP}}
- Lessons the creator teaches as their own system are the spine; interviews and case studies are field evidence.
  {{SPINE}} Agreement across many independent speakers is the strongest signal. Guests are often students or friends of the
  creator, so their results are self-reported.

## Rules

1. Only use what the atoms and notes say. Never invent a step, script line, number or tool. If atoms disagree (a figure
   differs between lessons, garbled captions), report the disagreement instead of picking silently.
2. Cite sources as lesson numbers (integers) in `sources`; every principle, step, benchmark and action needs at least one.
   `agreement`: `"many"` (>=5 lessons/speakers), `"some"` (2-4), `"one"` (single speaker; say so in the detail).
3. Consolidate, do not concatenate. Merge duplicates, keep the sharpest wording of each mechanic, keep exact numbers and
   thresholds, and keep ORDER in playbooks. Drop stories, filler and upselling (mention upsell only in `caveats`).
4. `decisionPoints` are real disagreements or situational choices between speakers, with how to choose.
5. `actions` are things the reader does, imperative and specific, ranked: P1 = do first / highest leverage for a beginner,
   P2 = next, P3 = later or situational. 8-15 actions, each with effort, proof (done when), why (one sentence), sources.
6. Numbers are the speakers' claims; label `claimType`: price|benchmark|target|threshold|timeframe|result-claim.
7. Plain, direct English. No hype words. Do not moralise about the course; state what it says and where it is weak.

## Output: `synthesis/<theme id>.json` (valid JSON, UTF-8, no comments)

This structure is strict: use exactly these keys; the checker below reports any that are missing.

```
{
 "theme": "T1",
 "title": "chapter title",
 "headline": "2-3 sentences: what this part boils down to, including where the evidence is thin",
 "principles": [{"principle":"short","detail":"1-3 sentences","sources":[9,12],"agreement":"many|some|one"}],
 "playbook": {"name":"...","steps":[{"step":"imperative","detail":"how, with exact numbers/thresholds","sources":[..]}]},
 "decisionPoints": [{"question":"...","views":[{"position":"...","sources":[..]}],"howToChoose":"..."}],
 "scripts": [{"name":"...","channel":"...","template":"the consolidated script as usable text with [placeholders]","notes":"when/how to use","sources":[..]}],
 "benchmarks": [{"metric":"...","value":"...","claimType":"...","sources":[..]}],
 "mistakes": [{"mistake":"...","fix":"...","sources":[..]}],
 "tools": [{"name":"...","use":"...","sources":[..]}],
 "caveats": ["what is thin, contradicted, promo-driven or unverified in this theme"],
 "actions": [{"priority":"P1|P2|P3","action":"...","why":"...","effort":"15 min|1 h|half-day|multi-day|ongoing","proof":"...","sources":[..]}]
}
```

Counts: 8-14 principles, 8-18 playbook steps, 2-6 decision points, 6-20 benchmarks, 5-10 mistakes, 8-15 actions.
`sources` are plain integers. Script templates must be genuinely usable (fill-in-the-blank), built only from what was taught;
mark any gap with `[not covered in the course]`.

When done, run the checker (must print OK) and fix what it reports:

```
{{PY}} {{SKILL}}/scripts/validate_synthesis.py --project {{PROJECT}} synthesis/<id>.json
```

Your final message to the parent: under 120 words: file path, checker result, and up to 3 things the parent must know
(a big contradiction, a gap the course never fills, an especially strong lesson). Do not paste the chapter.
