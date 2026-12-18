# episode.json and series.json: the files every script reads

Strict format. The scripts parse these files: keep the field names and add nothing they do not list. Start from a
copy of `examples/the-receipt/` (a `5x93s` series) or `examples/fridge-escape/episode.json` (a one-off).
`story_lint.py` and `series_lint.py` report every mistake with the clip or episode number. Lengths, credits and
timings: [tool-facts.md](tool-facts.md).

## Contents
- series.json (one per series)
- episode.json: series
- cast
- places
- clips
- covers (the two thumbnails)
- card and music
- spend.json (the credit ledger)
- Files the scripts expect beside episode.json

## series.json (one per series)
Written at Stage 3, before any script. The annotated example and the rules are in
[story-engine.md](story-engine.md); `python3 scripts/series_lint.py series.json [episode.json ...]` checks it.
| Field | Notes |
|---|---|
| `title`, `language`, `shape` | the same values as in every `episode.json` of the series (the lint compares them) |
| `premise` | one line, 25 words or fewer |
| `promise` | required: the big question of the whole series, shown in episode 1 ("Will Lima clear the debt by Friday without losing her marriage?") |
| `known_situation`, `contrast`, `viewer_job` | the three other answers of the premise gate |
| `spine.hero`, `spine.opponent` | cast ids |
| `spine.want`, `spine.need` | different from each other |
| `spine.opponent_logic` | the opponent's reason, 12 words or fewer |
| `spine.cost` | what winning takes from the hero; shown in episode 5 |
| `prop.name`, `prop.word` | the planted object; `word` is how the lines say it, in the series language |
| `prop.plant`, `prop.flip`, `prop.payoff` | episode numbers, rising (1, 4 and 5 unless the story needs otherwise) |
| `threads[]` | `{"id", "opens", "closes"}`: every open question closes by episode 5 |
| `cast_changes[]` | optional. `{"from": 2, "who": "rosa", "field": "voice", "why": "<the user's words>"}`: a cast field the user asked to change from that episode on; without it `series_lint.py` fails on the difference |
| `episodes[]` | five objects: `n`, `question`, `turn`, `opens_on` (2 to 5), `cliffhanger` `{kind, moment, new_problem}` (1 to 4, four different kinds), `ending` (5 only), `knows` `{audience, hero, opponent}`: what each knows at the end of the episode. At least one episode lets the audience know more than the hero (dramatic irony) |
| `payoff_words[]` | 2-4 words or short phrases of episode 5's payoff, in the series language. No earlier episode may use them in a line or action (`series_lint.py` fails: the ending would be spent early) |
| `payoff_words_episode` | optional, default 5 |

After the user says yes to the map, `series_lint.py series.json --lock` writes `series.lock`. From then on a change
to `premise`, `promise`, `shape`, `spine`, `prop`, `threads`, `episodes` or `payoff_words` fails until the user approves it
and the lock is written again.

## episode.json: series
| Field | Example | Notes |
|---|---|---|
| `title` | `"القلب فالثلاثة د الليل"` | in the film's language; drawn on the covers and the fallback end card |
| `video_mode` | `"reference"` | default: character sheets + place pictures as reference images, no keyframes. `"keyframe"`: every clip starts on a drawn still (the old way) |
| `title_en` | `"Heart at 3 AM"` | optional note for people; not used by scripts |
| `episode` | `1` | whole number (1 to 5 in `5x93s`) |
| `format` | `"5x93s"` or `"custom"` | `5x93s`: five connected episodes of exactly 93 s, and the full story rules of `story_lint.py`. `custom`: a one-off, the story rules are warnings |
| `target_seconds` | `93` | the episode's length; 93 in `5x93s` |
| `video_tool` | `"veo-lite"` or `"omni-flash"` | Veo 3.1 - Lite or Omni 1.2 Flash |
| `flow_plan` | `"ultra"` or `"pro"` | sets the Veo 3.1 - Lite credit estimate and each clip's `max_credits` |
| `credits_per_clip` | `5` | optional: the rate Flow quoted, when it differs from the table |
| `initial_resolution` | `"360p"` or `"720p"` | 360p only with `omni-flash`, when Flow offers it; the final film is always 1080p |
| `download_quality` | `"upscaled"` or `"original"` | default `upscaled` (Flow's free 1080p download) |
| `enhance` | `true` / `false` | optional local sharpening in `assemble.py`; on by itself for 360p sources |
| `shape` | `"known_format"` | one of the nine shapes in story-engine.md |
| `language` | `"Moroccan Darija (Moroccan Arabic)"`, `"Saudi White Dialect"`, `"Iraqi Arabic (Baghdadi)"`, `"English"`, `"French"` | the exact English name: written before every line in the prompts and used by `make_voices.py` |
| `accent` | `"authentic everyday Baghdadi Iraqi Arabic street accent"` | the spoken accent cue; common dialects get a default when it is left out (voices-and-dialect.md) |
| `voice_mode` | `"flow"` or `"external"` | Flow's own voices, or `make_voices.py` (Gemini TTS) with `sync_voices.py` |
| `dissolve` | `0.0` | optional cross-dissolve at joins, in seconds; default hard cuts |
| `whisper_language` | `"ar"` | ISO 639-1 code for the word check |
| `whisper_model` | `"small"` | default `small`; for Moroccan Darija use `kawtarBld/Morocco-Darija-STT-large-ct2` |
| `style` | `"3D animated family-film"` | an adjective phrase; the scripts add "style", "still", "story" after it |
| `render` | `"Friendly stylised 3D plush-and-glossy CGI, big expressive eyes, shallow depth of field."` | closes every keyframe prompt |
| `aspect` | `"9:16"` | default `9:16` |
| `budget_credits` | `100` | the agreed credit limit for this episode, retakes included. Required in `5x93s`; the lint, the ledger and the spend hook read it |
| `cast_kind` | `"fruits"`, `"vegetables"`, `"people"`, `"animals"`, `"objects"`, `"vehicles"`, `"robots"`, `"fantasy"`, `"body"`, `"food"`, `"hybrid"`, `"custom"` | the user's choice; see cast-archetypes.md, and human-cast.md for people |
| `image_model` | `"Nano Banana 2.1"` | optional image model for portraits, keyframes and covers; `covers.model` wins for the covers |
| `image_max_credits` | `5` | optional. Pictures cost 0, so their cap is 0. Raise it only when Flow shows a stale badge and refuses a free picture; check the balance after the first one |

Switching language or dialect: change `language`, `accent`, `whisper_language`, `whisper_model`, every `line`, the
`card` texts, the `covers` labels and call to action, the fonts when the script changes, and `music.scale`.

## cast (object: id -> character)
The id is a short lowercase word (`qalb`). The first on-screen character listed sets the style for the others.
In a series this block is copied unchanged into every episode: `series_lint.py` fails when `name`, `look`,
`short`, `video_short`, `voice`, `pitch_band` or `tts_voice` differ from episode 1.
| Field | Notes |
|---|---|
| `name` | as written in prompts, in Latin letters (`"Qalb"`) |
| `role` | free note for people; not used by scripts |
| `look` | 40-70 words for the portrait |
| `short` | one clause starting with "the"; used in every keyframe, so body and clothes only: nothing held, no pose |
| `video_short` | optional plainer clause for video prompts; falls back to `short` |
| `video_id` | a short visible label ("the lemon bride"); every clip prompt introduces the character with the same frozen line: `Lima, the lemon bride, is <video_short>.` A warning when missing |
| `signature` | optional, at least one character: an ability or habit only they have ("a spray of lemon juice bursts from her peel when she is cornered"). Shown at least twice (`uses_signature` clips), the second time bigger |
| `voice` | age, sex, pitch, texture, mood, in words |
| `pitch_band` | `"low"`, `"mid"` or `"high"` (ranges in tool-facts.md). `check_clip.py` fails a solo take outside the band unless `--keep-voice` gives a reason |
| `tts_voice` | Gemini TTS voice name for `make_voices.py`; a different one for every speaker |
| `tts_style` | optional delivery direction for `make_voices.py` |
| `on_screen` | `false` for a narrator (voice only); default `true` |
| `person` | `"man"` or `"woman"`; required for on-screen characters when `cast_kind` is `people` |
| `mood` | optional, people cast: one word for the portrait's expression; default `calm` |

## places (object: id -> place)
| Field | Notes |
|---|---|
| `look` | full description for keyframes; starts with "At", "In" or "Inside", ends with a full stop |
| `short` | one sentence for video prompts |
| `ambience` | the background sound, named without "quiet" (the prompt adds "very quiet"); default `room tone` |

## clips (list, in story order)
| Field | Notes |
|---|---|
| `n` | 1, 2, 3 ... without gaps |
| `beat` | first clip: `hook` (episode 1, one-offs) or `answer` (episodes 2 to 5). Last clip: `cliffhanger` or `ending`. In `5x93s`: exactly one `reversal` between 45% and 75% of the clips, and a `cost` beat in episode 5. Episode 1 shows the shape's key beat in the first half. Other labels are free |
| `link` | clips 2 to N: `"but"` or `"so"`, how the clip follows from the one before. Clip 1 has none |
| `cliffhanger_kind` | on a `cliffhanger` clip: `danger`, `revelation`, `decision`, `arrival`, `reversal`, `irony` or `mystery`; equal to the kind planned in `series.json` |
| `place` | a key of `places` |
| `mood` | `tension`, `dark`, `tender` or `hope` (music bed) |
| `seconds` | whole number from `plan_93s.py`: 6 to 8 with `veo-lite`, 6 to 10 with `omni-flash`, summing to 93 in `5x93s` |
| `on_screen` | cast ids in the picture, 1 or 2 (3 at most) |
| `framing` | optional; default `mid shot from the waist up`. A new angle or distance on each clip in the same place |
| `camera` | optional camera movement; default `static locked-off camera` |
| `still` | what the keyframe shows: who is left and right, hands, prop, expression; no clocks or signs in close-ups |
| `light` | optional; only when the same place is shown in a different light |
| `setup` | optional sentence for the video prompt (single prop, nobody leaves, the listener's mouth stays shut) |
| `quote` | optional `true` on a line worth repeating, aimed at another character. Replaces `moral` (still read, with a warning) |
| `risk` | optional `true`: a line Flow may refuse. Made first; with a people cast `secret` and `plot` beats count as risky |
| `plan_b` | optional softer wording for a risky clip; copied into `line` only after the user says yes |
| `timeline` | list of rows; each row runs from the previous row's `to` (or 0) up to its own `to` |
| `shots` | required, 2-4 per clip: `{"to": 2.0, "size": "extreme close-up", "on": "rosa", "camera": "fast push-in", "action": "...", "sfx": "a hard slap of paper on wood"}`. Each shot 1.2-4 s, the last `to` equals `seconds`; `on` is a cast id or `"place"`. One character starts a line per shot. `make_prompts.py` turns them into a cut table with hard cuts in one generation |
| `learns` | what the viewer newly understands in this clip (a secret seen, a motive, a betrayal). At most 15 s between two of them |
| `sfx` | optional clip-level sound cue when there are no `shots`; with shots, put `sfx` on the shot. 60 % of clips or more need one, and clip 1 shot 1 always |
| `uses_signature` | `true` on a clip that shows the hero's `signature` |
| `keyframe` | optional `true`: in reference mode, draw a keyframe for this clip and start the clip on it |
| `sfx_files` | optional `[{"file": "sfx/slap.wav", "at": 0.4, "db": -3}]`: real effect files laid over the clip in assembly (seconds from the clip start) |
| `fx_db` | optional, external voices: the clip's own sound under the voice, default `-4`; `"off"` drops it |

Timeline row: `{"to": 6.4, "who": "qalb", "action": "waves his clipboard", "line": "..."}`. A row has an `action`,
a `line` with its `who`, or both. `to` values rise and never pass `seconds`.
- A row with a line: `action` is a verb phrase about the speaker, without the name.
- A row without a line (a silent beat when it lasts 1.5 s or more), or spoken by a narrator: `action` is a full
  sentence.
- `line` is written exactly as spoken in the dialect, numbers as words.
- An exchange is a clip whose rows are spoken by two different characters. A `5x93s` episode needs two of them,
  one line of six words or fewer, and one silent beat.

## covers (the two thumbnails)
`start` is held as the film's first frames (the picture a profile grid shows); `end` replaces the plain end card.
The art carries no text; `make_cover.py` draws `series.title`, the label and the call to action.
| Field | Notes |
|---|---|
| `covers.start`, `covers.end` | one object each, fields below; a one-off may leave `end` out |
| `.place` | a key of `places` (the background, blurred) |
| `.on_screen` | cast ids, 1-3; faces are the picture |
| `.art` | who is where, each face's emotion, the one object that carries the story. Names as in `cast.name`. No text |
| `.light` | optional: one clause of dramatic light |
| `.mood` | optional word for the prompt: `emotional` (default), `suspense`, `funny` |
| `.label` | the small line: `"Episode 1"`; on `end`: `"Part 1 — To Be Continued"`. Default `card.part` |
| `.cta` | `end` only, layout `top` only; default `card.cta`. In a series it gives the viewer their job (a question, a vote) |
| `.layout` | `top` (default): title and label at the top. `split`: label at top, title at the bottom |
| `.focus` | optional CSS position when the art must be cropped (`"50% 30%"`) |
| `covers.start_seconds` | how long the start cover is held; default 0.25 in `5x93s`, 0.3 in `custom` |
| `covers.model` | optional image model for the cover prompts |
| `covers.title_font`, `covers.text_font` | optional CSS font lists |
| `title_size`, `title_top`, `label_top`, `label_size`, `cta_y`, `cta_size`, `title_stroke` | optional pixels on a 1080x1920 page, inside `covers` (both) or inside `start` / `end` (one) |

## card and music
| Field | Notes |
|---|---|
| `card.title`, `card.part`, `card.cta` | the cover labels, in the film's language |
| `card.question` | required: the viewer's job (who did it? which side?), ending with `?`/`؟`. `finish_film.py` draws it over the last 1.5 s of the cliffhanger picture |
| `card.next` | optional: the small line under it ("Part 2 tomorrow", «الحلقة 2 قريب») |
| `card.seconds` | default 0: no end card. A held card after the cliffhanger is where viewers swipe; `story_lint.py` fails above 0 |
| `hook_text` (top level) | required: the goal, deadline or danger, 12 words or fewer, `\\N` for a line break. On screen for the first 3 s, for viewers on mute |
| `finish` (top level) | optional: `speed` (1.1), `hold` after the last word of a clip (0.6 s), `max_action_tail` kept if the picture moves (1.6 s), `font` |
| `secrets[]` (top level) | `{"word": "crystal", "reveal_clip": 9}`: an object the characters must not see yet. Every `still`, `setup` or `framing` before `reveal_clip` that names it must say where it is hidden |
| `cast.<id>.caption_color` | optional `"#RRGGBB"`: this speaker's caption colour |
| `cast.<id>.voice_exception` | optional: the user's words allowing a voice outside its pitch band |
| `card.background` | hex without `#`; default `1c1014` |
| `card.font` | optional; default Geeza Pro (Arabic, macOS), Noto Naskh Arabic (Arabic, elsewhere), Georgia (Latin) |
| `music.scale` | `comedy` (marimba, pizzicato bass, woodblock), `hijaz` (North African and Middle Eastern drama), `minor`, `major` |
| `music.bpm` | default 92 (116 to 124 for `comedy`) |
| `music.db` | bed level under the voices; default -13 (-18 to -21 for busy `comedy` beds; -1.5 with a pre-mixed `raw` bed) |
| `music.file` | optional: your own licensed track, or a pre-mixed SFX and music wav |
| `music.raw` | optional `true`: a 0.02 s fade-in so a sound timed at 0.00 s stays sharp |

## spend.json (the credit ledger)
Written by `check_clip.py` and `spend.py`, never by hand. Read by `story_lint.py`, `make_prompts.py` and the
spend hook.
```json
{"entries": [{"at": "2026-12-17 14:02", "what": "clip 1 take a", "credits": 5, "estimated": false}],
 "allow_past_80": {"at": "2026-12-17 15:10", "words": "yes, finish the episode"}}
```
`estimated: true` marks a line recorded without `--cost`: replace the guess with Flow's real charge when it is
known (`spend.py E add <difference> "correction clip 1"`).

## Files the scripts expect beside episode.json
```
episode.json
series.json             the series map (Stage 3); kept with episode 1 or in a series folder
spend.json              the credit ledger (Stage 8)
cast/<id>.jpeg          portraits (Stage 2)
keys/k01.jpeg ...       keyframes, one per clip (Stage 7)
covers/start.jpeg, end.jpeg             cover art without text (Stage 7)
covers/start_final.png, end_final.png   written by make_cover.py (Stage 9), with *_small.jpg grid previews
clips/c01_a.mp4 ...     takes, copied in by check_clip.py; a retake is c01_b
voices/v01.wav ...      external voices from make_voices.py (voice_mode "external")
voices/v01_sync.wav ... voices fitted to the mouth movement by sync_voices.py
check/                  frame strips and audio from the checks
checks.json             written by check_clip.py: speech window, score, pitch, kept take
prompts/                written by make_prompts.py
edit.json               written by build_edit.py; may be hand-edited before assemble.py
out/                    the film and its 720p preview (never overwritten: v1, v2 ...)
```
All scripts take the path of `episode.json` and write beside it, whatever the current folder is.
