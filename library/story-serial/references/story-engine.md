# Story engine: from the user's choices to an approved script

Stage numbers are SKILL.md's. Lengths, credits and timings are in [tool-facts.md](tool-facts.md).

## Contents
- Stage 0: intake, and the optional reference study
- Stage 1: three premises and the premise gate
- The nine story shapes
- Stage 2: cast rules
- Stage 3: the series spine and the five-episode map (`series.json`)
- Cliffhanger kinds
- Stage 5: the episode script (anatomy, dialogue, clips, the reader's checklist)
- Safety and platform rules
- Covers
- What to show the user for approval
- Episodes 2 to 5
- Evidence, and what is unproven

## Stage 0: intake
Ask every choice in one message and wait for the answers. No default is imposed on any of them.
1. Character category, one or a mix: fruits, vegetables, humans, animals, everyday objects and tools, cars and
   vehicles, robots, fantasy creatures, food, body organs, anything else.
2. Language and dialect, locked for all five episodes (lines, voices, covers): 1 English · 2 French · 3 Modern
   Standard Arabic · 4 Moroccan Darija · 5 Saudi White Dialect · 6 Iraqi Arabic · 7 another one, named exactly.
3. Video tool: Veo 3.1 - Lite or Omni 1.2 Flash, with the costs from tool-facts.md, and which Flow plan they are
   on. Voices: Flow's own (`voice_mode: "flow"`, judged on clip 1) or voices made outside Flow (`"external"`); when
   the user has no preference, start with `flow` and say that clip 1 decides.
4. Format: five episodes of 93 s (the standard), or a shorter one-off when the user asks for one.
5. Tone, red lines (family-friendly unless told otherwise), and the credit limit, which is agreed before any clip.
6. Optional: two or three links to series the user likes (reference study, below).

For a business, also ask whether its name or product may appear (default: end card only).

### Reference study (optional, free)
Press articles do not describe what a viral series does in its first seconds; only the videos do. When the user
gives links, open each one in the browser and write down, with timestamps:
- 0 to 3 s: the picture, the first words, the sound.
- The premise in one line, and the everyday situation behind it.
- Where the turn falls, and every episode's last five seconds: which cliffhanger kind.
- What the viewer is asked to do (vote, pick a side, guess).
Take structure and timing from it. Never its characters, plot, lines, name or music. A login or CAPTCHA wall: stop
and tell the user.

## Stage 1: three premises and the premise gate
Pitch three premises, each on a different shape. A premise passes only when all four hold:
1. One line, and the line raises a question by itself. "A strawberry cheats on her husband with her boss, an
   eggplant." "A cat raises a human baby."
2. It is a situation the audience has lived or gossiped about: an inheritance, a wedding bill, a paternity doubt, a
   stolen recipe, a group chat that leaked. The cast is the costume; the situation is human.
3. Contrast: the cast is small, cute or absurd, and plays the stakes straight.
4. Nothing about the world must be explained in the first 8 s. A premise that needs a rule of magic, a map or a
   history before the viewer cares fails here.

A premise that fails a test is not pitched: rewrite it or replace it until three pass. Under each premise write:
the shape, the known situation, the contrast, the prop, the hero's want, and what the viewer will be asked to do.
Recommend one. The user picks or changes it; then Stage 2.

The examples in this skill show the format, not a plot to reuse. A new series takes its own situation, beat
names, prop and order of cliffhanger kinds; a family council around a paper is already taken by `the-receipt`.

Failing example: "At a monster academy, a small monster who scares nobody must win the roar trial with a stone his
rival swapped." It needs a school, a trial, a stone and a rival explained before anyone cares.
The same cast, passing: "A monster fails his scare exam because he is too polite, and his mother is on the jury."

## The nine story shapes
`series.shape`. In episode 1 and in a one-off, the key beat must be on screen in the first half (`story_lint.py`).
Use each shape's world once: a new series takes a different shape and a different world from the last one.

| Shape | Key beat | What drives it |
|---|---|---|
| `known_format` | `ritual` | A format every viewer knows (a court hearing, a dating show, a wedding negotiation, a talent contest, a family group chat) played by the cast. The ritual is the vote, the verdict, the test or the reveal |
| `escape` | `obstacle` | A clock and a plan; something blocks the way out |
| `comedy` | `misread` | One proud character misunderstands what the viewer understood at once; each fix makes it worse |
| `body_drama` | `trigger` | Organs, foods or objects react to what a person just did. A health or money claim needs a source in BRIEF.md |
| `rivalry` | `challenge` | Two rivals, one prize; the test is set on screen |
| `mystery` | `clue` | Something is gone in second 0; each clip gives a suspect or a clue |
| `heartwarming` | `sacrifice` | The outcast steps up, at a cost, for someone who mocked them |
| `lesson` | `mistake` | A likeable character makes the audience's own mistake; the cost is shown, not explained |
| `injustice` | `secret` | Someone close wrongs the hero while the viewer sees the trick |

`known_format` borrows the shape of a format, never a real show's name, logo, set, catchphrase or music.

One-off maps (custom format only; a 93 s episode follows the anatomy in Stage 5):
- `escape`, 7 clips: hook · plan · obstacle · near_miss · bold_move · twist · ending.
- `comedy`, 7: hook · misread · first_mess · warning · worse · reveal · ending.
- `body_drama`, 6: hook · trigger · chain_reaction · argument · crisis · ending.
- `rivalry`, 7: hook · challenge · flex · stumble · turn · verdict · ending.
- `mystery`, 7: hook · accusation · clue · suspect_two · doubt · second_clue · ending.
- `heartwarming`, 7: hook · quiet_worth · crisis · hesitation · sacrifice · recognition · ending.
- `lesson`, 7: hook · mistake · cost · mentor_question · proof · rule · ending.
- `injustice`, 7: hook · victim · secret · hurt · comfort · proof · ending.
- `known_format`, 7: hook · ritual · first_side · second_side · surprise_witness · verdict · ending.

## Stage 2: cast rules
- 2 to 6 characters for the whole series, decided now: a character who first appears in episode 3 is still in
  every episode's cast block and gets a portrait at this stage (`make_prompts.py` writes a portrait prompt for
  each cast member, seen in this episode or not). Read [cast-archetypes.md](cast-archetypes.md), or
  [human-cast.md](human-cast.md) for people.
- One colour, outfit or accessory per character that a muted viewer reads in a glance.
- Names from the street of the chosen language, short and easy to say. Not Elias, Elara or Mara: these names mark
  machine-written fiction (lint warns).
- `look`: 40 to 70 words for the portrait. `short`: one clause starting with "the", body and clothes only.
  `video_short`: a plainer clause for video prompts.
- `voice`: age, sex, pitch, texture, mood in plain words, with no laugh or sound word in it (Flow fails the audio).
  Add `pitch_band`, and `tts_voice` for external voices ([voices-and-dialect.md](voices-and-dialect.md)). Two speakers
  in one clip need different bands or voices.
- Each side character has a want you can say in five words. The opponent is right from where they stand.
- Original only: no known character, real person or brand.

## Stage 3: the series spine and the five-episode map (`series.json`)
Written before any script, endings first: decide episode 5's last picture, then each cliffhanger from 4 back to 1,
then what each episode needs so that its ending is earned. `python3 scripts/series_lint.py series.json` must pass
before Stage 4. A FAIL goes back to this stage, not forward.

The spine:
- `want`: what the hero chases, visible on screen. `need`: what they must accept to get out. They differ.
- `opponent_logic`: the opponent's reason, as they would say it, in 12 words or fewer.
- `prop`: one object, planted in episode 1, whose meaning flips in episode 4, and which decides episode 5.
- `cost`: what winning takes from the hero. Episode 5 shows it.
- `threads`: every open question, with the episode that opens it and the one that closes it. None stays open.
- `viewer_job`: what the audience does after each episode (vote, pick a side, name the liar).

The map:
| Ep | Role | Ends on |
|---|---|---|
| 1 | Hook and rule. The premise in the first clip, the prop planted, the hardest question of the series asked | a cliffhanger that makes the premise worse |
| 2 | Wrong solution. The hero's first fix works for a moment, then closes a trap | a new problem the fix created |
| 3 | Midpoint reversal. The hero now looks guilty, or the goal turns out to be the wrong one | the reversal itself, or a decision |
| 4 | Lowest point. The prop changes meaning; a clock starts | the hardest choice, one beat before it is made |
| 5 | Need over want. The prop pays off, the cost is shown, every thread closes | an ending |

```json
{
  "title": "...", "language": "Moroccan Darija (Moroccan Arabic)", "shape": "known_format",
  "premise": "one line, 25 words or fewer",
  "known_situation": "the everyday situation behind it",
  "contrast": "who the cast is against what is at stake",
  "viewer_job": "what the audience is asked after each episode",
  "spine": {"hero": "cast id", "want": "...", "need": "...", "opponent": "cast id",
            "opponent_logic": "12 words or fewer", "cost": "..."},
  "prop": {"name": "the receipt", "word": "the word for it as spoken in the lines", "plant": 1, "flip": 4, "payoff": 5},
  "threads": [{"id": "who_paid", "opens": 1, "closes": 5}],
  "episodes": [
    {"n": 1, "question": "...", "turn": "the reversal near 60%, one line",
     "cliffhanger": {"kind": "revelation", "moment": "the last picture and line", "new_problem": "what is now at stake"}},
    {"n": 2, "opens_on": "the answer to episode 1's cliffhanger", "question": "...", "turn": "...",
     "cliffhanger": {"kind": "arrival", "moment": "...", "new_problem": "..."}},
    {"n": 5, "opens_on": "...", "question": "...", "turn": "...", "ending": "the last picture, every thread closed"}
  ]
}
```

## Cliffhanger kinds
Each of episodes 1 to 4 ends on a different kind (`cliffhanger_kind` on the last clip; lint checks it). Cut one
beat before the answer. A cliffhanger opens a new problem: repeating the old question for one more episode is the
format's most common failure, and the next episode's answer must cost something.

| Kind | The last picture |
|---|---|
| `danger` | the threat is one step from the hero |
| `revelation` | a fact lands that changes what everything meant |
| `decision` | the hero must choose between two losses, and has not chosen |
| `arrival` | someone enters who should not be there |
| `reversal` | the winner and the loser trade places |
| `irony` | the viewer sees what the hero does not |
| `mystery` | an object or a line that nobody can explain yet |

## Stage 5: the episode script
Read [voices-and-dialect.md](voices-and-dialect.md) before writing a line. Write `episode.json`
([episode-schema.md](episode-schema.md)), then run `story_lint.py` and `series_lint.py series.json <every episode
written so far>` until both pass. A FAIL is fixed in the script; a FAIL the script cannot fix (the map itself is
wrong) goes back to Stage 3.

### Anatomy of a 93 s episode (12 clips; with 13 to 15, add clips to the two middle zones)
| Clips | Zone | What it must do |
|---|---|---|
| 1 | `hook` in episode 1, `answer` in 2 to 5 | Episode 1: the conflict in second 0, no intro. Later episodes: the answer to the last cliffhanger, shown in 6 to 8 s, no recap |
| 2-4 | want under pressure | What the hero wants today and who is in the way. Episode 1 puts the shape's key beat here or by clip 6 |
| 5-7 | obstacle | The plan meets a wall. The exchanges live here |
| one of 6-9 | `reversal` | What the hero believed flips. One per episode, between 45% and 75% of the clips. Give it to a face: a silent beat |
| 10-11 | consequence | The turn costs something now. The shortest line of the episode |
| 12 | `cliffhanger`, or `ending` in episode 5 | One beat before the answer. Episode 5 has a `cost` beat before its ending |

Each clip after the first carries `"link": "but"` (something blocks the last beat) or `"so"` (the last beat causes
this one). A clip that only joins by "and then" is cut.

### Dialogue rules
- Every line does something to the person hearing it: accuses, hides, bargains, provokes or confesses. A line
  that only informs becomes a picture or is cut.
- Nobody explains the story to nobody. A secret is shown without words, or told to a partner who objects.
- No lesson is spoken. `"quote": true` marks a line worth repeating, and it is aimed at someone in the scene.
- Each 93 s episode holds at least two exchanges (two speakers in a clip, one answers the other), one line of six
  words or fewer, and one silent beat (a timeline row of 1.5 s or more with an action and no line). The lint fails
  without them.
- Mix the lengths. Twelve lines of thirteen words sound recited.
- Say names and relations often ("cousin", "my wife"): a viewer who joins late must follow.
- Written exactly as spoken in the dialect, numbers as words, no written laugh or sound word.

### Clip rules
- A new camera angle or shot size on every clip in the same place (`framing`, `camera`): establishing mid shot,
  low angle, over-the-shoulder close-up, reverse close-up, tight eye-level close-up for the payoff.
- `setup` states that everyone stays in frame until the end, and that a silent listener keeps the mouth shut for
  the whole clip.
- No clocks, screens or signs in close-ups: the video model writes garbled letters on them.
- One speaker a clip, or two one after the other, never three. One prop per beat, in frame and named in the line.
- `mood` drives the music: `tension`, `dark`, `tender`, `hope`. Comedy and body drama use `music.scale: "comedy"`.

### The reader's checklist (what the lint cannot judge)
Read the script once as a stranger and answer each in a line before showing it to the user:
1. Swap the cast for another: does anything in the plot change? If nothing does, the premise is generic.
2. Does every line want something from its listener?
3. Does the hero make one choice in episode 4 or 5 that costs them something they wanted?
4. Is more at stake in each episode than in the one before?
5. Is the opponent right from where they stand?
6. Does each answer to a cliffhanger cost something, or is the danger simply waved away?
7. Would a native speaker say each line out loud, on that street, to that person?

## Safety and platform rules
- No real show's name, logo, set, catchphrase or music. Fruit Love Island lost about half its videos and its
  creator stopped after using a real show's name and theme (March 2026).
- No cruelty as the appeal: no humiliation of a group, no harassment or assault, nothing sexual. A cartoon look
  draws children, so insults and bullying are not the joke.
- No distressed animal that is rescued at the end. YouTube's monetisation rules name that pattern as off-limits,
  along with generic, repetitive or template-based series (policy explained 20 Jul 2026).
- A different shape and world from the user's last series: the anti-reskin rule is also a monetisation rule.
- A price, a number or a health claim in a line needs a source in BRIEF.md.
- Posting is the user's. Remind them of the platform's AI label; a photoreal human cast needs it most.

## Covers
- Start cover: the episode's hook emotion in one picture. One to three faces filling the middle, the prop between
  them, a calm zone for the title, no text in the art.
- End cover: the cliffhanger as a picture (a series) or the outcome (a one-off). Same fonts and layout on every
  episode so the profile grid reads as one series.
- When Flow's picture limit blocks the end cover, take the clearest frame of the last clip with ffmpeg and pass it
  to `make_cover.py`.

## What to show the user for approval
After both lints pass, in one message:
- the premise, the language and dialect, the shape, the tool and the voice mode
- the five-episode map from `series.json` (once, with episode 1)
- the cast table (name, what they are, colour, voice, band)
- the beat table (clip, zone, who, the spoken line, the link)
- the reader's checklist answers, soft spots named
- clip count, seconds, the credit estimate with 25% for retakes, and the proposed limit
- a request to read every line aloud and change what a native speaker would not say

Save the tables in TREATMENT.md. Write the agreed limit in BRIEF.md and in `series.budget_credits`: the spend hook
and the lint read it there. No clip is queued before the user's yes to both the script and the limit.

## Episodes 2 to 5
- One folder per episode beside `series.json` (`ep1/`, `ep2/`, ...), each with its own `episode.json`, BRIEF.md
  (the limit agreed for that episode) and `spend.json`. Copy episode 1's `cast/` folder into the new one: the
  prompt builder looks for portraits there.
- Copy `series`, `cast` and `places` from episode 1 unchanged (`series_lint.py` fails on any drift). A new place
  may be added; an existing one keeps its words.
- Ask how the last episode's voices sounded before writing. When the user wants a voice changed ("she sounds too
  young"), change that character's `voice` words (or `pitch_band`) from this episode on and record it in
  `series.json`: `"cast_changes": [{"from": 2, "who": "rosa", "field": "voice", "why": "<the user's words>"}]`.
  Delivered episodes and their files stay as they are. Without that record the lint fails on the drift.
- Clip 1 is `answer` and has no `link`. The role, the turn and the cliffhanger kind come from `series.json`;
  change the map there first when the story needs it, with the user's yes.
- A script-only episode: run both lints, then `make_prompts.py`, and hand over. The user's read-aloud and the
  limit are asked in the handover message; they gate the clips, not the free prompt files.

## Evidence, and what is unproven
What a person or a measurement confirmed:
- `the-scale` (Moroccan Darija, `injustice`, 14 clips, Omni 1.2 Flash, 441 credits): delivered 13 Dec 2026.
- `body-organs-3am-ep1` (Moroccan Darija, `body_drama`, 6 clips, Veo 3.1 - Lite with external voices, 70 credits
  over three versions): delivered 16 Dec 2026.
- `monster-academy-ep1` (Saudi White Dialect, 12 clips, Veo 3.1 - Lite with Flow's voices, 70 of 120 credits):
  93.000 s measured, `review_film.py` passed, word scores 0.92 to 0.99. The project holds no person's verdict on
  its voices; two characters measured outside their declared pitch band in 4 of 6 kept clips. Its story breaks the
  rules above (no reversal, no exchange, a secret spoken alone): those rules were written after it.

Where the story rules come from (research of 17 Dec 2026):
- Viral series of 2026 (Fruit Love Island, the cheating strawberry, Fruit Paternity Court, The Cat Daddy
  Chronicles): press coverage and a Wikipedia page, numbers as reported. Nobody on this skill watched the videos.
- Episode anatomy, endings first, cliffhanger kinds, dialogue rules: practitioner guides (StudioBinder, Invideo).
  No published data says which cliffhanger kind works best.
- Machine-written tells: Cornell (Oct 2026) for the recurring names; the rest from a secondary summary.

Unproven here: any series made end to end with these story rules; the `known_format` shape; Iraqi, Egyptian, Gulf,
Levantine, English, French and Spanish episodes; whether these rules raise views. Name a first try as a first try
at intake and at delivery.
