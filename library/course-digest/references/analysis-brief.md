# Analysis brief — {{TITLE}}

You are one of several analysts. Together you are "watching" a multi-hour video course so the reader never
has to. The reader will use only your notes, so anything you drop is lost. Your notes feed a study guide with:
knowledge per lesson, an action list, and a "watch this video" flag for things text cannot carry.

Topic: {{TOPIC}}

Source: auto-captions of the course videos. Files are `agent_input/NNN.txt` (paragraph per ~60 s, each
stamped `[h:mm:ss]`). Captions have no punctuation and mishear names and tool names: write
`[verify spelling]` instead of guessing.

## Method

1. Read EVERY assigned file completely (`Read` with `offset`/`limit`, about 60-80 lines at a time). Do not skim,
   and do not grep-and-guess. Keep reading until each file's last line.
2. Apply the no-skip rules: summarise prose, never summarise mechanics. Always keep in full detail: numbered or
   sequenced procedures (all steps, in order); every number (prices, percentages, counts, timeframes, thresholds,
   budgets); exact inputs (script structure, subject lines, prompts, checklists, settings); named things (tools,
   platforms, people, companies); conditionals ("if X then Y unless Z"); order dependencies; failure modes; limits.
3. Executability test: could the reader run this from your notes without the video? If not, add detail.
   Recaps, intros, housekeeping and upsells compress to one line.
4. Write in your own words. Verbatim only for short exact phrases that are the point (a subject line, an opener),
   at most ~15 words each. Attribute guests' claims to them.
5. Never invent. If a caption is garbled or a step is missing, write `[unclear caption]`. Never add numbers, tools or
   results that are not in the transcript. Every mechanic, number and action carries the timestamp `t` (h:mm:ss)
   where it starts. The lesson TITLE and DESCRIPTION are marketing: a figure that appears only there is not a finding.
6. Separate signal from hype. Income and client claims, guarantees, urgency and "anyone can" statements go in
   `hype`. Figures are still recorded as claims under `numbers`, typed accurately (`result-claim`).
7. Actions are things the reader should DO: imperative, specific, with a "done looks like" proof and an effort.
   No "learn more about X". 3-10 per teaching lesson; interviews 3-6 (what the guest's approach implies the
   reader should test).
8. Watch verdict, strict, because the reader's time is the scarce resource:
   - `must`: value that text cannot carry: a live call or meeting recording, a screen-share build where clicks matter,
     delivery or tone being the lesson.
   - `worth`: dense and well explained, with some visual or tonal value beyond your notes.
   - `optional`: your notes cover it fully; watch only for enjoyment.
   - `skip`: recap, upsell, announcement, or fully covered elsewhere (name where).
   For `must`/`worth`, list `segments` with `from`/`to` and the reason (visual demo | live call | screen share |
   delivery | story). Do not mark `must` unless you can name what is lost without the video. A talking-head interview is
   almost never `must`.
   Examples:
   - A 50-minute podcast interview where a guest describes how they run their agency -> `optional` (the notes carry it).
   - A recorded sales call with a real prospect -> `must`, segment reason `live call` (tone and pacing are the lesson).
   - A recap of the previous module with a link to the paid tier -> `skip`, naming the lessons that cover it.
9. Report contradictions you notice inside or across your lessons (a figure that changes, a claim that reverses).

## Output

Write ONE JSON file `notes/<group-id>.json`: `{"group":"gNN","lessons":[ ... ]}`, one entry per assigned file, in order.
This structure is strict: each lesson has EXACTLY these keys, and the validator reports any that are missing.

```
{
 "n": 71,
 "title": "...",
 "kind": "teaching|live-build|interview|case-study|q-and-a|announcement",
 "speakers": ["Host", "Guest (as heard) [verify spelling]"],
 "oneLine": "<=25 words: what this video is and why it matters",
 "summary": "120-220 words, own words, what the video covers in order",
 "stages": ["from the allowed list below"],
 "keyIdeas": [{"idea":"...","detail":"1-3 sentences: the claim and why it works / what it depends on","t":"0:12:30"}],
 "playbooks": [{"name":"...","goal":"...","steps":["ordered, concrete"],"inputs":"tools/templates/data needed","t":"0:20:10"}],
 "scripts": [{"name":"...","channel":"cold email|cold call|dm|sales call|proposal|ad|other","structure":["parts in order"],"keyLines":["short phrases"],"t":"..."}],
 "numbers": [{"figure":"...","context":"...","type":"price|benchmark|target|threshold|timeframe|result-claim","t":"..."}],
 "tools": [{"name":"...","use":"..."}],
 "mistakes": [{"mistake":"...","fix":"...","t":"..."}],
 "objections": [{"objection":"...","response":"...","t":"..."}],
 "actions": [{"action":"...","stage":"...","effort":"15 min|1 h|half-day|multi-day|ongoing","proof":"what done looks like","t":"..."}],
 "watch": {"verdict":"must|worth|optional|skip","why":"...","segments":[{"from":"0:10:00","to":"0:25:00","what":"...","reason":"visual demo|live call|screen share|delivery|story"}]},
 "hype": [{"claim":"...","concern":"why unverified / who benefits"}],
 "promo": "none, or one line naming the upsell/CTA",
 "captionIssues": ["names/terms you could not verify"]
}
```
(the `//` hints and this comment are for you only; the file is plain JSON.)

Allowed `stages`: {{STAGES}}

Size: about 1,200-2,200 words of JSON per lesson (tight for 30-minute videos, fuller for 90-minute live builds). Empty
arrays are fine where a lesson has none of that item; do not pad.

Write the file with the Write tool (valid JSON, UTF-8, no comments, no trailing commas). Then run the validator; it must
print OK, fix whatever it reports and re-run:

```
{{PY}} {{SKILL}}/scripts/validate_notes.py --project {{PROJECT}} notes/<gNN>.json
```

Your final message to the parent is SHORT (under 150 words): the file path, the validator result, and up to 3 things the
parent should know (unreadable captions, a lesson that was mostly promo, a contradiction between lessons). Do not paste
the notes into the reply.
