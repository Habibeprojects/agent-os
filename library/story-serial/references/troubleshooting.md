# Troubleshooting: symptom, cause, fix

All of these come from real episodes built in Google Flow (`the-scale`, `the-scale-people`, `king-of-the-dark`,
`body-organs-3am-ep1` v1–v3, `monster-academy-ep1` v1–v2, Dec 2026) unless marked "expected".
Failed and refused generations are not charged. Change the words before every new try.

## Flow refuses, fails, or hits limits
| Symptom | Likely cause | Fix |
|---|---|---|
| "Audio generation failed" | sound words or heavy emotion in `voice` (laughing, whispering through tears), or a written laugh in the line | describe the voice plainly ("an old grandfather's voice, male, slow, low and a little hoarse, calm but firm"); remove laughs and sound words from the line |
| "Audio generation failed" on a split timeline | too many timed parts | give the whole line as one plain sentence in one timeline row |
| Refused: "interests of third-party content providers" | wording resembles a known film character | use plain role words in `video_short` ("the small sand-coloured desert fox merchant"); keep `"original ... story"` |
| Refused: "This generation might violate our policies" (realistic human cast, confession or plotting line) | the spoken line admits or plans a wrong in a realistic photo style (9 refusals on 2 clips) | stop after two tries: ask the user to approve `plan_b` (never reword a spoken line alone), or let the narrator tell it. Make risky clips first |
| Every picture fails / "tile menu has no Download item" / "You've reached your usage limit" on `Nano Banana 3` | Flow's daily picture limit for that model on that account | switch `series.image_model` to `"Nano Banana 2.1"`: it has its own quota in Flow (seen 16 Dec 2026). If every image model is capped: wait, or take an `ffmpeg` frame for the end cover |
| `Omni 1.2 Flash` quotes 60 credits and hides 360p | a shared Ultra session or a browser extension restricts Omni or forces `Veo 3.1 - Lite [Lower Priority]` | tell the user, and with their yes switch `series.video_tool` to `"veo-lite"` (numbers in tool-facts.md). Never pay 60 credits a clip past the limit. A Flow MCP server must match model names exactly first, so `Veo 3.1 - Lite [Lower Priority]` is not clicked for `Veo 3.1 - Lite` |
| The wait call fails with `fetch failed` during a wave | a long wait (35 s or more) dropped the local connection while the job kept running | wait with `timeout_seconds: 15` and retry `fetch failed` / `ECONNRESET` on the wait call only. Never call generate again before looking at Flow's newest tiles |
| "Generation timed out. Please try again." stuck at 99% ("Nothing was charged") | a stall in Flow's lower-priority queue | `retries: 1` (a free retry on error tiles only); if it times out again, skip that clip, finish the wave, then retry it at the end (worked on `monster-academy-ep1` clip 7) |
| Flow shows a stale credit badge (60 after switching from Omni to Veo 3.1 - Lite, or 5 on the image tab) | Flow keeps the previous mode's badge until the model is picked again | pick the target model again in `Select model family`. The image tab can show the video tab's last badge although pictures cost 0: for that case only, set `series.image_max_credits: 5` and check the balance after the first picture |
| `asset:<title>` reference timeout | the picker did not list the asset | pass the local file path (`Upload media`) instead |
| The tool times out after about 12 minutes while the job shows "running" | the tool's own wait limit, not a failure | look at the Flow project's assets before queueing again |
| A saved Flow "Character" cannot be found or attached | unreliable Flow feature | pass portrait image files as reference images |
| The credit quote is higher than expected | over 10 s on Omni, or a higher resolution | `max_credits` refuses it; check the model and the clip length |
| The generate call is blocked by "story-serial spend guard" | the skill's hook | read its reason: a video scene without `max_credits` (send the scenes from `prompts/clips.json` unchanged), no `series.budget_credits`, the limit would be passed, or 80% reached (ask the user, then `spend.py E allow "<their words>"`) |

## The clip came out, but picture or sound is wrong
| Symptom | Fix |
|---|---|
| `Veo 3.1 - Lite` voices all sound the same, garble the dialect (`ما عم فرنيش`, `تخلويني`) or slip into MSA (`الثمانية`) | keep `Veo 3.1 - Lite` for the pictures, switch `series.voice_mode` to `"external"`, make distinct voices with `make_voices.py` (Gemini TTS) and fit them with `sync_voices.py` (done on `body-organs-3am-ep1`) |
| Gemini TTS misreads a loanword or slips into MSA (`كانيطة` read as `كاريثة`, `الثمانية` read formally) | spell the word as spoken (`التمنية`, `التلاتة`, `قرعة د الطاقة`), use Iraqi `گ`/`چ` where needed, send the user the `vNN.wav`, regenerate only that clip (`--clips N`) |
| A dubbed external voice lags behind the mouth at the end of a clip | no fixed `voice_delay`: run `sync_voices.py`, which writes `vNN_sync.wav` fitted to the clip's speech span (`voice_delay: 0.0`, the default in `build_edit.py`) |
| Consecutive clips in the same room look identical | the image model copied the first keyframe's angle: give each clip its own `framing` (low angle, over-the-shoulder close-up, reverse close-up) and `camera` |
| Ghosting or teleporting characters between clips | cross-dissolves in the same room blend two poses: keep `series.dissolve: 0.0` |
| A character walks off or vanishes in the last 0.5 s | trim the clip at `duration - 0.25` or earlier in `edit.json`, or retake with a stronger `setup` |
| A silent character opens the mouth or mouths words | write in `setup`: `"[NAME] keeps their mouth completely shut for the entire clip, never moving their lips"` and retake; check the strip and full frames, not only the word score |
| Garbled letters in alarm lights or a clipped clock at the top edge | keep bulbs and clocks out of close-ups, add `"no clocks, no digital displays, no letters on lights, screens or walls"` to `still`, and look at full-size frames of the clip |
| Words missing or changed (`check_clip.py` FAIL) | check the pace (2.5 words a second or less); put the line in one row; retake once or split over two clips |
| A short opening laugh or sound ("هه", "ha") is skipped or fails | expected: remove written laughs and sounds from the lines |
| The wrong character's mouth moves | make the speaker larger and front-facing in `still`, redraw the keyframe, reinforce `"ONLY X speaks"` |
| A prop is doubled or changes hands (2 hourglasses, 2 horns, even at a 0.99 word score) | add in `setup`: `"ONLY ONE [prop] exists in the scene, already in [NAME]'s [left/right] hand; the other hand stays empty."` Look at the strip and at full frames of every clip: the word score does not see a doubled prop |
| Colloquial Arabic sounds like a newsreader, with case endings (`زئيرٌ`, `قطةٍ`) | do not use `edge-tts` for colloquial Arabic. Use Flow's voices or Gemini TTS (`make_voices.py`), and have a speaker of the dialect hear clip 1 |
| A solo take fails `check_clip.py` on the voice band | the voice is outside the character's `pitch_band`: retake once; or correct `pitch_band` when the character never sounded like that band; or keep the take with `--keep-voice "<reason>"`, which puts the clip on the HEAR list |
| Saudi White Dialect slips an Egyptian `'utta` on `"قطة"` | write the unmistakably Saudi noun (`"بسة"`) in `episode.json` |
| A character is drawn child-sized beside another | state relative heights in `still` (`"both adults, same height"`) and pass an earlier good keyframe of the pair |
| The set changes completely from the last clip | the clip used reference images instead of a first frame: always pass the keyframe as first frame |
| The same character sounds different from clip to clip (`flow` mode) | expected when each clip makes its own voice: read `WARN voice drift` in `check_clip.py`, retake the outlier, or switch to `voice_mode: "external"` |
| Sad music under a comedy or body drama | set `music.scale: "comedy"` (marimba, pizzicato bass, woodblock) and layer cartoon sound effects |

## The checks or the edit fail
| Symptom | Fix |
|---|---|
| `story_lint.py`: no `reversal`, no exchange, no short line, no silent beat, or a secret spoken alone | the script is a row of speeches: rewrite it with the anatomy and dialogue rules in story-engine.md (Stage 5). Do not relabel a beat to pass |
| `series_lint.py`: "cast.<id>.<field> differs from episode 1" | the cast block was edited in a later episode: copy it back from episode 1. A real change of look or voice is a new decision for the user |
| `series_lint.py`: two cliffhangers of the same kind | change one in `series.json` (Stage 3) and on its last clip |
| `series_lint.py`: "series.json changed after the user approved the map" | someone edited the map to make an episode pass. Put it back with `git diff` or the lock's history; a real change is shown to the user, and after their yes, `--lock` again |
| `series_lint.py`: "episode N uses the payoff" | the episode spends the series ending early (monster-academy ep 3 calmed the beast in second 8). Give that episode a different turn; the payoff stays for episode 5 |
| `story_lint.py`: hook_text, first-row action, card.question, lines fill over 80 % | see [retention.md](retention.md). Change the scene: show the event in second 1, cut lines, add a reaction beat. Do not shorten `to` values to fake the speech share |
| `story_lint.py`: a secret is in the picture before its reveal | write where it is hidden ("under his robe", "in a closed box") in every still before the reveal, and keep it out of the light |
| `voice_check.py`: hero too close to another voice, or out of band | change the hero's `tts_voice` (or the other one), re-voice those lines, run it again. Never deliver with "flag for the ear" |
| `voice_check.py --lock`: a voice changed between episodes | the episode used another voice mode or `tts_voice` (ep 3 switched to Flow voices: the hero went from 131 to 349 Hz). Re-voice with the locked voices |
| `retention_check.py`: dead air | `finish_film.py` keeps a tail only when the picture moves; a still tail of 1.5 s or more inside a clip means the take has dead time: trim it in `edit.json` or retake with an action |
| `story_lint.py`: no `shots`, shot too long, two speakers in one shot | plan 2-4 shots of 1.2-4 s per clip in the script; the second speaker's line starts in the next shot, on them. Do not stretch one shot to hide a speaker |
| `story_lint.py`: nothing new to learn for 16 s or more | a clip in that stretch must show a fact (a secret seen, a motive, a betrayal). Writing a `learns` the picture does not show only fools the lint |
| `story_lint.py`: the cliffhanger rests on a phone, a faint or chance | rewrite the last clip so a character causes it: a choice, a reveal, a betrayal |
| `series_lint.py`: `promise` or `knows` missing | write the series question, and per episode what the audience, the hero and the opponent know at its end; let the audience know a secret the hero does not |
| The clip ignores the cut table (one long shot) | Veo follows timed shot lines better when each shot names size, subject and camera; keep 2-3 shots, not 4; one retake |
| The character drifts from its sheet | the sheet has a busy background or several poses at different sizes: redraw it on white, same height in every view; give the clip at most 2 sheets plus the place |
| Sound effects missing in an external-voice film | `fx_db` is `"off"`, or the clip has no audio stream, or the edit was built before 18 Dec 2026: rebuild with `build_edit.py` and `assemble.py`. A double voice under the dub: lower `fx_db` (-8) |
| `retention_check.py`: ending is still | the film ends on a card or a frozen frame: run `finish_film.py` (card removed), or the last clip needs motion in its final second |
| `spend.py` total jumped after a remake | archived ledgers (`_archive*/spend.json`) now count: a remake does not reset what was spent |
| Two agents' files in one episode folder | read `WORKING.md` first; if another agent wrote it in the last 2 hours, stop and ask the user who continues |
| `spend.json` holds estimates | `check_clip.py` ran without `--cost`: pass what Flow charged, or correct with `spend.py E add <difference> "correction"` |
| `check_clip.py` hangs for minutes on a 3 GB model download | `whisper_model: "large-v3"` is not cached: use the cached `"small"` (about 2 s a clip); keep `kawtarBld/Morocco-Darija-STT-large-ct2` for Moroccan Darija only |
| `check_clip.py` scores low on Egyptian, Iraqi, Gulf or Levantine Arabic | the Moroccan Darija model is for Moroccan Darija only. Use `"small"` (or a cached `"medium"`/`"large-v3"`), read the `heard` line, and ask a speaker of the dialect before retaking |
| `assemble.py` hangs on the final mux with a full-length `music.file` | fixed: a track as long as the film is no longer looped |
| A sound at 0.00 s in `music.file` is muted at the start | set `"raw": true` inside `"music"` in `edit.json` (0.02 s fade-in instead of 0.8 s) |
| The speech model invents words on a silent clip | expected on silence; silent clips need no word check |
| `assemble.py`: "exists: never overwrite" | raise the version in `edit.json` (`_v2.mp4`, `_v3.mp4`) |
| The end card shows boxes instead of letters | the font lacks the script: set `card.font` to an installed font |
| Music too loud or too quiet against the voices | change `music.db` in `edit.json` (-13 for quiet drama beds, -18 to -21 for busy `comedy` beds, -1.5 for a pre-mixed `raw` bed) |
| A studio shell script fails under zsh | run it through bash |

## The covers
| Symptom | Fix |
|---|---|
| `make_cover.py` cannot start Chromium ("Operation not permitted") | a sandboxed agent shell cannot launch Chromium: run that command in a normal terminal |
| "Cannot find package playwright" | `npm i playwright` and `npx playwright install chromium`, or set `PLAYWRIGHT_MODULE` |
| The title is drawn in a plain font | set `covers.title_font` to an installed display font (macOS has `Diwan Thuluth`; elsewhere install `Aref Ruqaa` or `Amiri`) |
| The title lands on a face | switch `layout` (`top` <-> `split`), lower `title_size`, change `title_top`, or redraw the art with a calm zone |
| "OUTSIDE 240-1680", or one word wraps onto a second call-to-action line | `make_cover.py` shrinks the call to action onto one line; still adjust `title_top` / `cta_y` when the art sits behind the title |
| Letters appear inside the cover art | remove quoted words from `art`; redraw (free) |
| Arabic cover text drawn with ffmpeg `drawtext` | do not: it breaks Arabic letter joining with macOS system fonts; use `make_cover.py` |
| `review_film.py` thumbnail FAIL | build the covers with `make_cover.py`, then run `build_edit.py` and `assemble.py` again with a new version name |
