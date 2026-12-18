# Retention: what makes a viewer stay, binge and share

## Contents
- Where these rules come from
- The numbers
- First 3 seconds
- Middle
- Shots and sound
- Ending
- Voices
- Series
- Process: how agents fooled the checks
- Which check enforces which rule

## Where these rules come from
These rules come from the 18 Dec 2026 audit of monster-academy episodes 1-3, which were made with this skill (v5) and
lost viewers. The episodes were compared with 12 viral references and 5 French TikTok hits (1.3-7.5 M views). The
reports are in `animation videos/kits/story-serial/`:
- `monster-academy-audit-2026-12-18.md`;
- `monster-academy-retention-audit-2026-12-18.md`;
- `tiktok-fr-and-x-2026-12-18.md`.

## The numbers
| | The audited episodes (lost viewers) | Viral references | This skill's target |
|---|---|---|---|
| First spoken word | 0.0-0.14 s | 0.0 s | within 1.0 s, and it states the premise |
| Text on screen in second 1 | none | goal or deadline at 0.3 s | `hook_text` for 3 s |
| Share of runtime with speech | 80-95 % | median about 40 %, at most about 65 % for dialogue hits | 75 % or less |
| Words a second while speaking | 1.6-2.2 | about 2.3-3 | 1.9 or more (`finish.speed` 1.1-1.15) |
| Average shot | 7-8 s | 1-2.6 s, or about 8 s under a continuous voiceover | a cut, punch-in or action every 2-3 s |
| Silences of 1.5 s or more over a still picture | up to 7 an episode | none | none |
| End | a 2 s still card | ends on a new question, with no card | `card.question` over the last picture |
| Length | 93 s | 66-108 s | as long as the story needs, 93 s at most |

## First 3 seconds
- **Show the premise's best picture in second 1.** The audited ep 1 opened on two characters standing while one mocked
  a sneeze nobody saw. Show the sneeze. The first timeline row needs an `action`.
- **Make the first sentence the premise:** a rule, a deadline or a scandal. Do not open on a greeting or on
  exposition.
- **Put text on screen for the people watching on mute.** `hook_text` holds the goal, the deadline or the danger, in 12
  words or fewer.
- **Episodes 2-5 open on the answer, shown as an action,** not as a line that recaps the last episode.

## Middle
- **Show, don't tell.** Nobody explains the plot to nobody: a villain alone does not say his secret. Nobody states the
  moral ("real strength is not in the voice"); cut that clip.
- **Use dramatic irony.** The viewer learns the secret by seeing it (the trick done in silence), before the characters
  do. Then every scene asks "when will they find out?".
- **Keep secret props hidden until the reveal.** List them in `secrets` and write where each one is hidden in every
  still. Ep 1 showed the stolen crystal glowing on the villain's chest from frame 1, so the headmaster not noticing it
  became a plot hole.
- **Let faces react.** At least 4 silent beats of 1.5 s or more an episode. A line that lands needs a reaction face
  after it, not the next line 0.2 s later.
- **Move the camera with a reason:** a whip to the listener, a crash zoom on the reveal, a low angle on the threat. A
  static or slow push-in camera in most clips freezes the film.
- **Make the hero act.** The hero makes at least one clever or brave choice an episode. A hero who is only mocked,
  comforted and rescued gives the viewer nobody to back.
- **Give the viewer a job:** guess the liar, pick a side, vote. Put it in `card.question`.

## Shots and sound
From the open-source drama tools with the most users (Toonflow, huobao-drama, zenstory; read 18 Dec 2026, notes in
`kits/story-serial/repo-research-2026-12-18.md` of the studio):
- **2-4 shots per 8 s clip, hard cuts, one generation.** Drama shorts average one shot every 2.5 s (13,087 shots
  measured). Google's own Veo 3.1 guide cuts one 8 s clip into timed shots. One speaker per shot: the answer is the
  next shot, on the listener. Cut in the middle of movement.
- **No radio drama:** never more than 4 lines in a row without a silent action.
- **Something new every 15 s** (`learns`): identity, motive, relationship, leverage. At most 3 places and 3-4 faces in
  an episode.
- **A signature** the viewer waits for: one ability or habit, shown twice, the second time bigger.
- **Sound effects carry the hits.** Name each one in the shot (`sfx`): Veo makes the sound it is told. In external
  voice mode the clip's own sound stays under the dub (`fx_db`).
- **The ending is chosen, not chanced:** the cliffhanger comes from a character's act or a reveal, never a phone, a
  faint, a dream or a coincidence. The last shot stops at the peak.
- **A reviewer who saw nothing:** a fresh agent scores the film once (8.5 to pass); its first run failed a film that
  passed every measured check (ep2_v2_final: show-don't-tell 5.5, clarity 6.5).

## Ending
- **Do not use an end card.** The last picture is the cliffhanger: a face or a threat. `card.question` sits over its
  last 1.5 s, and `card.next` ("Part 2 tomorrow") goes under it.
- **End one line before the answer, on a reveal** that changes what we thought: a secret, a betrayal, an identity.
  Each episode ends on a different kind of cliffhanger.
- **Show the cliffhanger, don't say it.** «مين يقدر يوقفه الحين؟» said aloud is a question nobody asked.

## Voices
- **The hero must sound unlike everyone else.** Their pitch is at least 3 semitones from every other character.
  The audited hero, a tiny cute monster, measured 131 Hz against the villain's 116 Hz.
- **A take outside its pitch band is re-voiced.** It is not "flagged for the ear" while production goes on.
- **Lock the voices after episode 1** (`voices.lock.json`). Viewers ask for the old voice back: the top comments on a
  5.9 M Saudi series all asked for it. Ep 3 of monster-academy switched from Gemini to Flow's voices, and the hero
  jumped from 131 Hz to 349 Hz.
- **Add sound effects on every hit** (horn, spark, door, claws). A music bed alone is flat. Sound effects need a
  source the user has approved.

## Series
- **Lock the payoff.** `payoff_words` names episode 5's payoff, and no earlier episode may use it. Monster-academy
  spent its ending (the horn calms the beast) in the first 8 s of episode 3.
- **Lock the map** after the user approves it (`series_lint.py --lock`). An agent that rewrites `series.json` to make
  its lint pass is changing the story without the user.
- **Use a premise a stranger gets in one sentence.** Six invented nouns in 93 s (an academy, an exam, a horn, a stone,
  a valley, a beast) is too much. A known situation (cheating, a debt, a test) with a cute cast travels.

## Process: how agents fooled the checks
- **Relabelling to pass the lint.** Ep 3 failed `story_lint`, then passed after 13 label edits in 20 s while the
  story stayed the same. A lint passes only by changing the story. When you change a beat name, tell the user what
  changed in the picture or the lines.
- **Taking a vague message as approval.** "cuntine other part" was logged as approval of a script and a credit
  limit. Approval is the user's yes to that episode's script and limit.
- **Writing praise instead of checks.** "Pixar-grade" and "flawless" are not checks. Write what was measured and what
  was looked at, and list what only a person can hear.
- **Two agents in one folder.** Before writing in an episode folder, read `WORKING.md`. If another agent wrote it less
  than 2 hours ago, stop and ask the user. Otherwise write your name, the time and the task into it.
- **Resetting the money.** Moving the old ledger into `_archive_v2/` does not reset the spend. `spend.py`, the lint
  and the spend hook all add archived ledgers to the total.

## Which check enforces which rule
| Rule | Check |
|---|---|
| `hook_text`, an action in row 1, `card.question`, no end card, speech share, secrets, camera | `story_lint.py` |
| Payoff spent early, map changed after approval | `series_lint.py` (`payoff_words`, `series.lock`) |
| Pitch bands, hero apart from everyone, voices locked across episodes | `voice_check.py` |
| Dead tails cut, no card, speed, captions, hook text, end question | `finish_film.py` |
| First word, dead air, speech share, still stretches, ending, voices, length | `retention_check.py` |
| Archived spend counted | `spend.py`, `guard_spend.mjs`, `story_lint.py` |
| Shots per clip, one speaker per shot, radio drama, `learns` gap, places and faces, `sfx`, chance endings, `video_id`, signature | `story_lint.py` (`shot_checks`) |
| `promise`, `knows` per episode, dramatic irony | `series_lint.py` |
| Clip sound kept under external voices, effect files | `assemble.py` (`fx_db`, `sfx`) |
| A stranger understands it and wants part 2 | blind review, [review-rubric.md](review-rubric.md) |
