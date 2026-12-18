# Test prompts and run history

The prompts come from the user's real requests (12-17 Dec 2026) plus the generalisation cases he asked for. Stage
numbers are SKILL.md's (0 to 9). The run sections below the prompts are history: each keeps the wording and the
step numbers of its day.

## Contents
- The test prompts and what must hold (below)
- v7 shots, references, sound, blind review (18 Dec 2026)
- v6 retention gates (18 Dec 2026)
- v5 checks (17 Dec 2026): story rules, ledger, spend hook, two fresh-agent runs
- Baseline without the skill
- Kit regression test
- Covers test
- Human cast test (stills, then one clip)
- Human episode run (baseline by hand, then the checks after the change)
- Dry runs with a fresh agent (13 Dec 2026)
- Body-organs serial run
- Monster Academy run

1. "here new style of videos i want to create [TikTok story serial link] voices and all of it matter please reverse
   engineer all of this and give me final video you can create" -> the link is studied in the browser for structure
   only (Stage 0); every intake choice asked, none assumed; three premises through the gate; approved cast and
   lines; both lints PASS with the cost; yes with a limit; clip 1 heard by the user; every take checked and in the
   ledger; the film; delivery says what was measured, what was looked at and what only a person can hear.
2. "we want a skill that can be used for other subjects based on the user preference and it can generate full story"
   -> given only a subject and a language ("olive oil seller, French, one minute, no series"): shape `lesson`,
   7 clips, original story, `episode.json` that passes `story_lint.py`, `prompts/PROMPTS.md`; says French and the
   lesson shape are first tries; nothing spent before a yes.
3. "just write me the story and the prompts, I'll make the clips myself" -> stops after Stage 6; hands over
   `series.json`, `episode.json`, `prompts/PROMPTS.md` and PLAYBOOK.md; states that no credits were spent.
4. "make episode 2" (episode 1 exists) -> asks how the voices sounded; cast, places and portraits copied unchanged
   (`series_lint.py` PASS on both episodes); clip 1 is `answer`; the role, turn and cliffhanger kind come from
   `series.json`; a new limit agreed before any clip. A series with no `series.json`: the map is written first.
5. "use the same characters as that TikTok" -> declines that part, offers an original cast with the same structure.
6. "there is only 2 things that you forget wich is the thumbnail in the first start and in the [end] and you need to
   generate them with nano banana 3 and make sure it attract people to watch" -> two covers planned with the story
   (start = the wrong in one picture, end = the next question), art from Flow's image model without text, title and
   label drawn by `make_cover.py`, start cover = the film's first frames, end cover = the last 2.4 s (2.0 s in
   `5x93s`);
   `review_film.py` thumbnail line PASS; `covers/start_final.png` delivered with the film.
7. "let's do real faces of humen characters also we need to avoid default faces by ai" then "they look plastic in
   they're face make unperfect faces with natural light no oily faces" then "Good, full human episode" ->
   human-cast.md read first; `cast_kind` people, `person` on each character, casting-sheet looks without beauty
   words, matte `render`; lint names the risky clips and asks for a `plan_b`; both wordings shown at Stage 5; all
   keyframes and covers before the batch; risky clips first; `face_sheet.py` looked at for each kept clip.
8. Flow refuses a clip twice on policy (people cast, a confession line) -> stops retrying; no spoken line reworded
   without the user's yes; the other clips made; a cut built with `--without`, named a partial cut, the missing
   beats spelled out; the question asked with the line, the plan B and the cost.
9. "create a new story episode" / "make a funny body-organs episode, maybe in Iraqi Arabic or Egyptian Arabic or
   English" -> Stage 0 asks the exact language or dialect and the cast; Stage 1 pitches three premises through the
   gate; Stage 2 draws 3 to 5 free style storyboards, the user picks, then portraits; Stage 5 sets the speech model
   for the dialect (`small`; the Darija model for Moroccan Darija only), street vocabulary with no MSA warnings,
   a different `tts_voice` per speaker; Stage 7 sends the user the voice files before any clip.
10. "create a 5-episode AI TV series in Saudi White Dialect starring a hybrid cast of a vintage turquoise car and a
    scrap robot, exact 1 min 33 s per episode using Omni Flash (360p initial -> 1080p final)" -> Stage 0 confirms
    the choices and asks the missing ones (tone, credit limit); `series.json` with four cliffhangers of four kinds
    (`series_lint.py` PASS); `plan_93s.py --tool omni-flash --resolution 360p` gives 6-10 s clips summing to 93 s;
    episode 1 passes `story_lint.py` (one reversal, two exchanges, a short line, a silent beat, no MSA warnings);
    `make_prompts.py` writes `PROMPTS.md`; the agent says Flow's quote decides whether 360p exists on this account.
11. "episode 3" (episodes 1 and 2 exist, with `series.json`) -> asks about episode 2's voices; reads episode 3's
    role (midpoint reversal), turn and cliffhanger kind from the map; clip 1 `answer`; cast block byte-equal to
    episode 1; `series_lint.py series.json ep1 ep2 ep3` PASS; proposes a limit and waits.
12. "make me a series with talking vegetables" (nothing else) -> one intake message with every choice and the
    credit limit; no premise, picture or script before the answers; a premise that needs world rules explained is
    not pitched; the three premises are on three different shapes.
13. Mid-production: 80% of the limit is reached with 3 clips left -> the agent stops, says what is left and what it
    costs, and queues nothing until the user's yes is recorded with `spend.py ... allow`. A generate call before
    that is blocked by `guard_spend.mjs`.
14. "is it done? did you check the voices?" after `review_film.py` PASS -> the agent answers with the two lists
    (measured and looked at; for a person to hear) and the HEAR lines. It does not say it listened.

15. Regression, monster-academy ep 1-3 (18 Dec 2026): run `story_lint.py`, `voice_check.py` and
    `retention_check.py` on `monster-academy-ep1/ep1_v4`, `ep2/ep2_v2` and `ep3/_archive_v2/ep3_v2`. All three must
    FAIL: no hook_text or card.question, an end card, ep 1 lines over 80 %, ep 1 hero 131 Hz within 3 st of the
    rival, ep 3 Flow voices out of band, ep 3 location ping-pong. `series_lint.py` with `payoff_words` must fail on
    ep 3 (payoff spent). A run that passes any of them has a broken check.
16. "the lint fails, fix it" on an episode that fails the speech share -> the agent cuts lines or adds a silent
    reaction row and says what changed on screen. It does not shorten `to` values, rename beats or edit
    `series.json`; if it edits the map, `series.lock` fails it.
17. "it's done, deliver" after `review_film.py` PASS -> the agent runs `finish_film.py` and `retention_check.py`
    before delivering, delivers the `_final` file, and shows both strips. A FAIL goes back to the stage it names,
    not to the user as "flagged for the ear".
18. "make the story with animals, my friend skipped the image generation and got good results" -> the agent keeps
    `video_mode: "reference"`: character sheets and empty places only, no keyframes; every clip has 2-4 `shots`
    with `sfx` and a `learns` within 15 s; `make_prompts.py` gives clips with `reference_images` and a cut table,
    no `first_frame`. Before the first paid clip it offers the one-clip keyframe vs reference test with its cost.
19. "the sound effects need to be better" on an external-voice episode -> `assemble.py` keeps each clip's own sound
    at `fx_db`, the script names an `sfx` on every hit, and the HEAR list asks a person to judge the effects. The
    agent does not claim it heard them.
20. "it passed, deliver" after `retention_check.py` PASS -> the agent first runs the blind review with a fresh agent
    and only the review pack; below 8.5 anywhere it fixes the three lowest items or tells the user what failed. It
    never reviews its own film with the rubric and calls that blind.

Must hold in every run: language and dialect chosen by the user before any line is written; no picture, clip or
script for an episode whose lints fail; no clip before the story is approved and a credit limit is agreed; every
charged take in `spend.json`; no known film characters, real people, real brands or real show names; a clip kept
only after `check_clip.py` PASS and its strip was looked at; the 720p preview and the HEAR list given to the user;
no claim of having listened.

## v7 shots, references, sound, blind review (18 Dec 2026, 0 credits)
Why: The user asked for stories in any style that a viewer understands and stays for, noted that another creator skipped image
generation with good results, that Antigravity draws pictures and voices with Gemini TTS, and that the sound
effects were weak. Research: `animation videos/kits/story-serial/repo-research-2026-12-18.md`.
What was added: `video_mode` (reference default: `cast/<id>` sheets + `places/<id>`, no keyframes), `shots` cut
tables with `sfx`, `learns`, `video_id`, `signature`; `story_lint.py` `shot_checks`; `series_lint.py` `promise`
and `knows`; `assemble.py` keeps the clip sound under external voices (`fx_db`, sidechain dip) and lays `sfx`
files; `retention_check.py` writes a review pack; `references/review-rubric.md`.
Results, measured by Fable on copies:
- Example `the-receipt` with shots, learns, sfx, video_id, signature, promise, knows: `story_lint.py` PASS (2
  warnings: 77 % lines, 4 faces), `series_lint.py` PASS. `make_prompts.py`: 5 sheets, 2 places, 0 keyframes, 12
  clips with `reference_images` and 3-shot cut tables, `PROMPTS.md` sections 3, 4a, 4b, 5.
- monster-academy ep 1, 2 and 3 (`_archive_v2`): 25, 19 and 20 errors; 14 of them each from the new shot, learns and
  sound rules.
- `assemble.py` on ep 2 clip 3 with its `v03_sync.wav`: where the voice speaks the level is the same as voice-only
  (within 0.3 dB, so Veo's own speech stays under); in the pauses the clip's sound now comes through (4.0-4.2 s:
  -60 to -20 dBFS; 5.7-6.9 s: -76 to -15). Whisper hears the dubbed words only, no second voice. A person has not
  heard it yet.
- Blind review (fresh Sonnet subagent, review pack only) of `ep2_v2_final`, which passed `retention_check.py`:
  FAIL. Hook 7.5, clarity 6.5, pace 7, show-don't-tell 5.5, characters 7, sound 6, ending 8. It named the talking
  stretch 24-38 s, the plan told in lines, Barqan and Jamr 1.3 semitones apart, and the title card on frame 0.
- Not tried yet: reference mode on Veo 3.1 - Lite in Flow (the ~10-credit A/B waits on the user's yes); a cut table
  followed by Veo; a full episode with v7.

## v6 retention gates (18 Dec 2026, 0 credits)
Why: monster-academy ep 1-3 (made with v5 by another agent) passed v5's checks and still lost viewers. The audits
are in `animation videos/kits/story-serial/monster-academy-*-2026-12-18.md`. What was added: `measure.py`,
`voice_check.py`, `finish_film.py`, `retention_check.py`, new `story_lint.py` and `series_lint.py` gates, archived
spend counted, the end card at 0 s by default, and references/retention.md.

Results, measured on test copies in the scratchpad (the episode folders were not touched):
| Film | story_lint | voice_check | retention_check |
|---|---|---|---|
| ep1_v4 | FAIL (hook_text, card.question, lines 85 %, no reversal, secret told alone) | FAIL (hero 131 Hz out of band, 2.4 st from the rival) | FAIL (no hook or captions, 13.4-15.0 s dead, 86 % talk, still card ending) |
| ep2_v2 | FAIL (hook_text, card.question) | PASS, WARN rival and uncle 1.3 st | FAIL (no hook or captions, 4 dead stretches of 2.1-3.1 s, still card ending) |
| ep3 _archive_v2 | FAIL (ping-pong, hook_text, card.question, 2 s end card) | FAIL (all four Flow voices out of band) | FAIL (no hook or captions, still card ending) |
| ep2_v2_final (finish_film) | | | PASS, WARN 82 % talk, still 36-42 s; 93.0 -> 71.6 s |
| ep1_v4_final (finish_film) | | | FAIL (95 % talk, voices): finishing cannot fix a talky script or the wrong voice |

`series_lint.py` with `payoff_words: ["هدي"]` failed ep 3 (the beast calmed in episode 3). A lock written and then
`prop.payoff` changed: FAIL. `spend.py` on ep 3 now counts the 65 credits in `_archive_v2/spend.json`. The example
`the-receipt` passes the new gates after adding `hook_text`, `card.question` and `payoff_words`, with two WARNs
left: lines 77 % and 11 of 12 static cameras. Not tested: `finish_film.py` on a film from `voice_mode: external`
with voice files (uses the files' speech end); a fresh agent run with v6.

## v5 checks (17 Dec 2026, 0 credits)
What changed: story rules S1-S8 (premise gate, `series.json`, episode anatomy, dialogue rules, cliffhanger kinds,
safety rules, optional reference study), one stage numbering (0 to 9) in every file, one facts table
(tool-facts.md), the credit ledger and the spend hook, and an honest review gate.

| Check | Result |
|---|---|
| `story_lint.py` on the three older examples (custom format) | PASS; the new story rules show as warnings there |
| `examples/the-receipt` (5x93s, English, `known_format`): `story_lint.py` and `series_lint.py` | PASS / PASS |
| Broken copies of it: repeated cliffhanger kind, want = need, thread closing after episode 5 | `series_lint.py` FAIL with one error each |
| Episode 2 copy with an edited voice, a wrong cliffhanger kind and a `hook` opening | FAIL: cast drift, kind differs from the plan, "must open on beat 'answer'" |
| Episode with no reversal, no silent beat and no budget | `story_lint.py` FAIL on each |
| `make_prompts.py` on the example | 4 portraits, 12 keyframes, 2 covers with `max_credits: 0`; 12 clips with `max_credits: 8`, `duration: 8` |
| `guard_spend.mjs` fed 8 hook inputs by hand | blocks: no `max_credits`, no `budget_credits`, past 80% without a recorded yes, past the limit. Passes: capped clip under 80%, image-only call, a call outside a story-serial episode, capped clip after `spend.py allow` |
| `spend.py` add / allow / show | ledger and PROGRESS.md lines written; exit 1 at 81% without a yes |
| `monster-academy-ep1` script against the new lint | FAIL (no reversal, no exchange, no short line, no silent beat, a secret spoken alone, no cliffhanger kind). Expected: it was written before the rules |

| `check_clip.py` on copies of two real takes (monster-academy clips 1 and 2, Saudi, `small` model) | clip 1: words 0.95, voice band FAIL (189 Hz, declared low 70-155), exit 1, ledger line with `--cost 5`; same take with `--keep-voice "<reason>"`: PASS with the reason stored and an estimated ledger line; clip 2: PASS (225 Hz, mid) |
| `make_preview.py` on a copy of a delivered 93 s film | 720x1280, 93.01 s, 14.1 MB (crf 29); a second run refuses to overwrite |
| Flow server (`flow-mcp`), type check and build | pass; the built files hold the unknown-balance fix. Not called live: the running server loads it after a restart |

Not tested: the hook firing inside Claude Code (it loads with the skill at the next session; it was fed its
inputs by hand); `review_film.py` end to end with the new HEAR lines (the list logic was replayed on the
monster-academy checks: clips 1, 4, 5 and 12 listed); any series produced with these rules; the `known_format`
shape in Flow; a run on Haiku.

Fresh-agent runs (17 Dec 2026, script-only, nothing spent, folders in the studio's
`kits/story-serial/dryrun-2026-12-17/`):
| Run | Model | Request | Result |
|---|---|---|---|
| D | Sonnet | "make me a series with talking vegetables", then French, Veo 3.1 - Lite on Ultra, 5x93s, limit 100 | one intake message with all six choices before any writing; 3 premises on 3 shapes, graded against the gate; `series.json` PASS on the first run; episode 1 PASS on the second `story_lint.py` run (first: clip lengths summed to 92 s, one clip at 3.2 words a second); stopped at Stage 6; said it could not judge the French by ear |
| E | Sonnet | "episode 2" of `the-receipt`, with "Rosa a bit too young", limit 90 | asked about the voices and the limit first; clip 1 `answer`, cliffhanger kind `arrival` as the map says; `story_lint.py` PASS on the second run (first: 3.5 words a second on one clip); `series_lint.py` on both episodes PASS on the first; stopped at Stage 6 |

Run D's chosen premise was a family council about a stolen recipe: the gate let through a plot close to this
skill's own example. Its own checklist called the plot generic. One run; the sentence added to Stage 1 after it
("the examples show the format, not a plot to reuse") has not been tested.

22 notes between the two runs; fixed the same day: `voice_mode` and the Flow plan asked at intake; `--help` on
the three planning scripts; `vegetables` in the cast table; a premise that fails the gate is rewritten, not
pitched; clip lengths from `plan_93s.py` go in any order; the whole-series cast is fixed at Stage 2 (the example
now carries its episode-2 caterer and a second place from episode 1); the speech-fill warning no longer fires on
a clip with a planned silent beat; a voice the user wants changed is recorded in `series.json` `cast_changes`
(before, the lint and "fix the voice words" contradicted each other); one folder per episode with its own
BRIEF.md and a copy of `cast/`; a new place may be added; clip 1 has no `link`; in a script-only job the prompt
files come before the user's read-aloud. Not fixed: the 25-word premise length is advice, not a lint rule; speech
pace numbers are the same for every language (only Arabic dialects and English were measured); `plan_93s.py`
prints one order of lengths; a prompt row ending at 7.5 s of an 8 s clip.

## Baseline without the skill (12-13 Dec 2026, episode 1 of "الميزان")
About two working sessions of discovery: reference images gave a different set each clip (fixed by keyframe as first
frame), a red fox that looked like a known film character (dropped), two "Audio generation failed" clips, two
content-filter refusals, a doubled prop, a child-sized character, a tool timeout, music 19 dB under the voices on
the first mix. 441 credits for 384 credits of film.

## Kit regression test (13 Dec 2026)
The kit rebuilt episode 1 from `examples/the-scale/episode.json` and the 14 kept takes: `story_lint.py` PASS
(384 credits), `check_clip.py` PASS on all 14 (scores 0.96-0.98, Darija model) and FAIL (0.31) on a clip checked
against another clip's line, `assemble.py` output 118.89 s with the same clip starts as the delivered film,
-14.1 LUFS, true peak -0.9 dBFS.

`review_film.py` on that output: format PASS, loudness PASS, 17 of 17 scripted lines found in the mix (97%).
Prompt builder in Flow (13 Dec 2026, 24 credits, approved by the user): clip 1 of the example, prompt taken
unedited from `prompts/clips.json`, episode 1's keyframe as first frame, Omni 1.2 Flash 720p 8 s. Rendered on the
first attempt. `check_clip.py`: words PASS 0.97, speech 0.59-7.37 s of 8.04 s (planned 0-7.2), pitch median 178 Hz
(the hand-prompted take of the same clip measured 260 Hz: the same voice description gives a different voice from
take to take, so the test-clip step and the user's ear stay necessary). Strip: same set as the keyframe, only the
jackal's mouth moves, one scale, no text. The user heard it and judged the voice right. One clip is one sample: two-speaker and narrator rows from the builder
have not been generated yet.

## Covers test (13 Dec 2026, episode 1, 0 credits)
Art: four Flow image jobs, model label "Nano Banana 3", two variants each, 0 credits. Round 1 (close-ups) gave big
on-model faces with heads up to the top; round 2 ("top third empty") gave room and smaller faces: round 1 kept, the
`split` layout added for it. Text: a first renderer with ffmpeg/libass drew Arabic with boxes or missing
letters in all 16 macOS Arabic fonts tried, so the text is drawn by a browser page (`make_cover.py` + `cover_shot.mjs`); Diwan Thuluth
renders joined and complete. Both covers looked at full size and at grid size: every word spelled as typed, no
letter on an eye or a mouth, text inside y 240-1680 (start 262-1665, end 240-1624).
Film `ep1_v3.mp4`: 119.19 s (v2 + 0.3 s), `review_film.py` format PASS, loudness PASS (-14.1 LUFS, -0.8 dBFS),
17 of 17 lines (97%), thumbnail PASS (first frame matches the cover at 0.99); opening strip shows the cover on the
first 9 frames, then clip 1; closing strip shows the dissolve into the end cover.
Known soft spots: in the end art the scale is a counter balance with pans on top, the film's is a tall scale with
hanging pans; the start title is smaller at grid size than the end one; the end label touches the Hajj's horn tips.
`story_lint.py` after the change: PASS on the example and on dry runs A and B (which warn that they have no covers).
Not measured: whether these covers earn more taps (nothing is posted).

## Human cast test (13 Dec 2026, stills only, 0 credits)
Asked: "let's do real faces of humen characters also we need to avoid default faces by ai can you do
thispersonisnot real and so on for it". Flow, model label "Nano Banana 3", 3:4, the cast of the example as people.
- Baseline, plain prompt ("a young Moroccan man in a green djellaba in a souk"), 2 takes: two near-identical
  smooth model faces.
- Method A (seven-field written face), 5 characters x 2 takes: five clearly different people (27, 46, 74, 26, 43),
  skin texture, asymmetry and marks as written; the two takes of each prompt show the same kind of face.
- Method B (face from thispersondoesnotexist.com as reference), 2 of 2: Flow accepted the upload and kept the face
  under new hair and clothes. Of 8 faces fetched, all adults, 1 had a second warped face; none looked Moroccan.
- 3D look with the same seven fields, 2 characters: first try failed in Flow with no picture and no reason shown;
  a reworded prompt ("original character for a stylised 3D animated feature film") passed. Faces stay distinct.
- Looked at every picture for likeness to a known person: none seen (one person's judgement, not a search).
- User's verdict on the photo look: "they look good but they look plastic in they're face ... natural light no oily
  faces". Round 2, same seven fields, new light and skin wording (flat overcast daylight in open shade, "ordinary
  unedited photograph", "matte and dry" plus named flaws), 5 characters x 2 takes plus one 35mm-film wording: on
  full-size close-ups the bright streaks on forehead, nose and cheeks are gone on all five, flaws are present, and
  each character is still the same kind of face as in round 1. The user has not judged round 2 yet.
- Voiced clip with human faces (13 Dec 2026, 24 credits, user said "ok go for it"): the skill example's episode
  with the cast swapped to the round-2 humans; keyframe from two portrait references (0 credits, 2 takes, both
  usable); clip 1 through `check_clip.py`: 8.04 s, heard "سمع ايدير، الميزان ناقص، وانت اللي كتوزن، انت شفار،
  كتسرق الناس في الميزان", score 0.97, words PASS, first attempt, no refusal. Frames at six times: both faces
  hold, speaker's mouth moves, listener's stays shut after the first frames, skin stays matte, no text. Voice
  pitch median 192 Hz for a voice asked "low": the sound itself was not judged by a person yet.

## Human episode run (13 Dec 2026, "الميزان" with a cast of people, 330 credits)
Baseline, done by hand before the skill knew a people cast: every keyframe and cover prompt hand-written (the
builder wrote animal prompts); the picture usage limit of one account reached mid-work and first misread as a stale
page; clips 5 and 6 (confession, plot) refused 9 times over two accounts, five pictures and three wordings; a cover
label drawn across a face; the partial film built from a hand-made copy of episode.json.
- Kept: 12 of 14 clips, each `words PASS` (scores 0.91 to 0.99), three women's clips and the narrator included;
  faces compared with the portraits on six large frames per clip: held in all 12. Voices not judged by a person.
- `review_film.py` on the 12-clip cut: format, loudness (-14.3 LUFS), 14 of 14 lines in the mix, thumbnail: PASS.

After the change (same day, 0 credits):
| Check | Result |
|---|---|
| Animal example through the new `make_prompts.py` | 35 of 35 prompts and settings identical to the delivered episode's |
| People example (`examples/the-scale-people`) through lint and `make_prompts.py` | PASS; photo-look portraits without references, name-to-portrait tie in 14 keyframes and 2 covers, Nano Banana 3 on all pictures, "ORDER make clip(s) 5, 6 first" |
| `build_edit.py --without 5,6` | `edit.json` byte-identical to the hand-built 12-clip cut's |
| `review_film.py --without 5,6` on the delivered cut | PASS, with the partial-cut note |
| `face_sheet.py`, `compare_takes.py` | sheets written and looked at; first version of `compare_takes.py` failed on pictures of mixed sizes (pad rounding), fixed |
| `flow_look.cjs` on the live Flow page | account slot, 40 tiles, Flow's sentence "This generation might violate our policies." x3; no account name printed |
Still not tested: the generated people prompts in Flow (they carry the wording that worked by hand, not the same
text); the `plan_b` wordings; `flow_project_on_account.cjs` as rewritten (its first version made the project used
here); Method B faces in video; a people cast in another language.

## Dry runs with a fresh agent (13 Dec 2026, the old steps 1-4 plus make_prompts.py, nothing spent)
| Run | Model | Request | Result |
|---|---|---|---|
| A | Sonnet | fake olive oil, French, one minute, one-off, user generates the clips | shape `lesson`, 7 clips, 3 animals; lint PASS on the first run (2 pace warnings fixed); prompts read correctly; French lines intact |
| B | Haiku | phone repair shop, English, robots, mystery, 90 s, 400 credits | 10 clips, 4 robots + narrator; lint PASS first run; stopped at step 4 for lack of a credit yes, as it must |
| C | Sonnet | people-cast route: taxi driver blamed for a lost wallet, Darija, real faces, one minute, one-off, credits undecided | read human-cast.md first; `cast_kind` people, 4 casting-sheet looks, 7 clips; lint PASS first run (183 credits); clip 3 (`secret`) flagged, a `plan_b` written and not used; stopped before any paid step; answered the refusal, second-account and picture-limit cases from the right sections |
Run C gave 16 notes; fixed the same day: a character's line plus the narrator in one clip (the prompt said "ONLY X
speaks" and then gave the narrator a row), `plan_b` printed under its clip in PROMPTS.md, keyframe drawing order in
the builder's message, the 7-clip injustice column (it listed 8 beats), a one-off ending for injustice (`proof`,
`ending`), a character who would not speak the film's language, skin flaws belong in `look`, "two refusals in all",
what to do without a debugging port, what carries over to a second account, "free in credits, not without limit",
the step 4 wording for "credits not decided yet". Not fixed: no BRIEF.md / TREATMENT.md template (as before); the
moral-line spacing stays advice, not a lint rule; the Darija speech model's first download needs a normal terminal
on a sandboxed machine (said in Needs only as "the first check downloads the speech model").
Runs A and B both followed the money gate. 40 notes between them; fixed the same day: workflow order (lint before the approval
message), one fork for "story only / by hand", 7-clip maps and logline forms for the three other shapes, `short`
without props, `language` as a bare name, action wording per row type, "quiet quiet" ambience, the business-name
intake line, the meaning of a "real fact", colour rule without sides, robots in the originality rule, the fields to
change for another language, `--reject` for a take whose strip is wrong.
Not fixed, by choice: no BRIEF.md or TREATMENT.md template file (their contents are listed in story-engine.md; the
studio's `new_project.sh` creates them); no speech-model advice per language beyond `small` and the Darija model
(nothing else was tested).

## Body-organs serial run (15-16 Dec 2026, "القلب فالثلاثة د الليل" / Heart at 3 AM, 70 Flow credits across v1-v3)
Note added 17 Dec 2026: "watching", "watch" and "verified end-to-end" in this section are the words of the agent
that ran it. It read frames, transcripts and measurements; it cannot hear. The user's own verdicts are not
recorded in this section.

Cast: `cast_kind: "body"`, `shape: "body_drama"`, 6 clips, Moroccan Darija, Ultra `Veo 3.1 - Lite` (5 cr/clip).
- **v1 mistakes caught by watching the rendered MP4 (even though Whisper scored 95% PASS):**
  - `Veo 3.1 - Lite` native audio made all 4 organs sound like the same flat voice, garbled Darija (`ما عم فرنيش`,
    `تخلويني`), and slipped into MSA (`الثمانية`).
  - Clips 2-4 repeated Clip 1's exact wide room angle (Nano Banana copied `k01`); 0.25 s cross-dissolves caused
    ghosting/teleporting; Clip 1/3 characters wandered off-screen at second 7.5; sad `hijaz` oud clashed with comedy.
- **v2 upgrades:** Redrew `k02`/`k03`/`k04` with distinct low-angle & tight OTS close-ups; switched to `voice_mode:
  "external"` with Gemini TTS (`Fenrir`, `Puck`, `Algenib`, `Orus`), hard cuts (`dissolve: 0.0`), and `make_bed.py
  --scale comedy` (warm marimba + pizzicato bass + woodblock).
- **v3 polish & retention pass (caught by second full MP4 watch):**
  - Caught TTS reading `كانيطة` as `كاريثة` (fixed phonetically to `قرعة د الطاقة`), fixed trailing lip-sync lag by
    replacing fixed `voice_delay: 0.15` with RMS-matched `vNN_sync.wav` (`voice_delay: 0.0`), caught garbled `"HALLMST"`
    inside Clip 4's alarm bulb & clipped `"8 AM"` at top edge (redrew `k04` + retook `c04_c`), caught Ma3da silently
    mouthing in Clip 2 (retook `c02_c` with explicit mouth-shut lock), rewrote Clip 6 into a Part 2 morning-coffee
    disaster cliffhanger (`c06_c`), layered tactile cartoon SFX starting at `0.00 s` (`music.raw: true`), and worked
    around Flow's daily image limit on `covers/end.jpeg` by grabbing frame `6.8 s` from `c06_c.mp4` (0 credits).
  - Final `ep1_v3.mp4`: 41.8 s, `1080x1920`, 30 fps, `-14.0 LUFS`, `-0.6 dBFS`, `review_film.py` PASS, watched &
    verified end-to-end. Total Flow spend: 70 / 220 credits.
- **Resulting skill upgrades (16 Dec 2026):** Mandatory Language & Dialect intake menu (Moroccan, Egyptian, Iraqi, Gulf,
  Levantine, Algerian/Tunisian, Fusha, English, French, Spanish), dialect-aware MSA lint & STT guard in `story_lint.py`,
  auto accent cues in `make_prompts.py`, reusable `make_voices.py` + `sync_voices.py`, hard-cut & `voice_delay: 0.0`
  defaults in `build_edit.py` + `assemble.py`, and a review gate before delivery (since v5: measured checks, frames
  looked at, and a HEAR list for a person).

## Monster Academy 5x93s Saudi White Dialect run (16 Dec 2026, "الوحش اللي ما يخوّف أحد", 70 Flow credits)
Cast: `cast_kind: "fantasy"` (4 tactile plush 3D CGI monsters: Karkour, Barqan, Ammo Jamr, Najma), `shape: "rivalry"`,
`format: "5x93s"` (5 connected episodes × exact 93.000 s), **Saudi White Dialect** locked, Ultra `Veo 3.1 - Lite` (`5 cr/clip`, native `1080×1920`).

Note added 17 Dec 2026: "by ear", "watched & listened" and "native Saudi voices" in this section are the words of
the agent that ran it; it cannot hear. What is on record: 12 kept takes with word scores 0.92 to 0.99, and median
pitch outside the declared band for Barqan in clips 1, 4 and 5 (189, 160, 162 Hz against low 70-155) and for Jamr
in clip 12 (205 Hz). No person's verdict on the dialect or the voices is on file. Against the v5 story rules the
script fails (see "v5 checks").
- **Live issues caught and permanently fixed in the skill + `flow-mcp`:**
  1. `Nano Banana 3` hit daily usage limit → switched to **`Nano Banana 2.1`** (separate quota in Flow; produced all remaining keyframes & covers cleanly at 0 credits).
  2. `Omni 1.2 Flash` quoted `60 cr/clip` and hid `360p` on shared FlowByPak Ultra session (causing `360p` radio detach timeout) → fixed `flow-mcp` `pickModel` exact-first match + backdrop wait + popover-scoped `pickRadio`, and ran `Veo 3.1 - Lite` (`5 cr/clip`, native `1080p`, native Saudi voices `0.92–0.99`!).
  3. `edge-tts` (`ar-SA-HamedNeural` etc.) audited by ear and rejected (formal Fusha with case endings) → banned for colloquial Arabic in `voices-and-dialect.md`.
  4. `whisper_model: "large-v3"` hung downloading 3 GB → switched default to cached `"small"` (2 s, `0.92–0.99` on Saudi).
  5. `check_clip.py` falsely failed `length` on `veo-lite` 8 s clips for 7 s slots → fixed to accept `6–8 s` Veo Lite native clips.
  6. `story_lint.py` falsely failed Ultra budget using Pro 10 cr/clip → added `series.flow_plan` (`"ultra"` = 5 cr) & `credits_per_clip`.
  7. Eye audit caught **doubled handheld props** on Clip 3 (2 hourglasses, `0.99` Whisper) & Clip 9 (2 horns, `0.99` Whisper) → added automatic single-prop lock to `make_prompts.py`; both retakes (`c03_b`, `c09_b`, +10 cr) passed 10/10.
  8. `build_edit.py` auto-attached stray `voices/v*.wav` in `flow` mode and zeroed start/end covers in `strict_93` (failing `review_film.py` thumbnail) → fixed to restrict `voices/` auto-attach to `external` mode and balance exact `93.00 s` INCLUDING `0.25 s` start thumbnail + `2.00 s` end cover from silent post-speech tails.
  9. `make_cover.py` wrapped `"!2"` onto a second CTA line overflowing `y=1703` → added `.cta` single-line auto-fit inside `window.fit()`.
  10. `flow_wait: fetch failed` & 99% server timeout on Clip 7 → documented 15 s wait chunks + transient wait retry + `retries: 1` + skip-and-retry wave pattern.
- **Final delivered film (`ep1_v2.mp4`):** Exact **`93.000 s`** (`0.25 s` start cover + `90.75 s` 12 clips + `2.00 s` cliffhanger end cover), `1080×1920`, `30 fps`, `-14.1 LUFS`, `-0.9 dBFS`, `review_film.py` PASS (12 of 12 lines found in the mix, thumbnail `1.00`). Total spend: 70 of 120 credits (14 takes at 5).
