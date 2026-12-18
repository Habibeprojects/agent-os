# Tool facts: the one place for lengths, credits and timings

Every other file links here instead of repeating these numbers. Each fact carries the date it was read. Flow's own
quote, shown before a clip is queued, beats this table: read it before every batch and correct the table when it
differs.

## Video tools (Google Flow)
| | Veo 3.1 - Lite (`video_tool: "veo-lite"`) | Omni 1.2 Flash (`video_tool: "omni-flash"`) |
|---|---|---|
| Length Flow generates | 8 s. The composer showed no length control on 17 Dec 2026, and the Flow server refuses another length when none is shown. An earlier note listed 4, 6 and 8 s: not seen | any whole second from 3 to 15 |
| Slot lengths in a 93 s episode | 6 to 8 s; every slot is generated at 8 s and trimmed by `build_edit.py` | 6 to 10 s, generated at the slot's length |
| Clips in a 93 s episode | 12 to 15 | 10 to 15 |
| Resolution generated | 720p (no 360p) | 360p when Flow offers it, or 720p |
| Credits (read 16 Dec 2026) | 5 a clip on Ultra, 10 on Pro | 720p: 3 a second up to 10 s, 6 a second after. 360p: a third of that |
| One 93 s episode, before retakes | 60 to 75 (Ultra), 120 to 150 (Pro) | 93 at 360p, 279 at 720p |
| Plan for retakes | add 25% | add 25% |
| Final file | 1080x1920 from Flow's free upscaled download | the same, plus `assemble.py` enhance on 360p sources |
| Voices | Flow's own (made new in each clip) or external (`voice_mode`) | the same |

Seen once (16 Dec 2026): on a shared Ultra session Omni 1.2 Flash quoted 60 credits a clip and offered no 360p, while
Veo 3.1 - Lite quoted 5. The quote decides, not this table.

Several shots in one clip: Google's Veo 3.1 prompting guide (read 18 Dec 2026) writes one 8 s clip as timed shots
("[00:00-00:02] ..."); `make_prompts.py` writes them as "Shot 1 (0-2 s), on X: ...". Reference images: Flow takes
at most 3 and never with a first frame. Neither was tried on Veo 3.1 - Lite in this skill before 18 Dec 2026: the
first clip of a series tests them.

## What costs nothing in Flow credits
Storyboards, portraits, keyframes and covers (image jobs carry `max_credits: 0`), and Gemini TTS voices (its free
tier allowed 10 requests a day when read on 16 Dec 2026). Flow limits pictures per day and per model: when
`Nano Banana 3` reports its usage limit, `Nano Banana 2.1` has its own.

## Film timing
| | `format: "5x93s"` | `format: "custom"` |
|---|---|---|
| Film length | 93.00 s exactly, covers included | whatever the clips give |
| Start cover held | 0.25 s (`covers.start_seconds`) | 0.3 s |
| End cover or card held | 2.0 s (`card.seconds`) | 2.4 s |
| Joins | hard cuts (`dissolve: 0.0`) | hard cuts |
| Master | h264 1080x1920, 30 fps, about -14 LUFS, true peak -0.5 dBFS or lower | the same |

## Speech
- Pace: 2.0 to 2.5 words a second; the lint fails over 3.0. The last word ends 0.5 s before the clip does.
- Pitch bands (`cast.<id>.pitch_band`, median of the take): low 70-155 Hz, mid 135-225 Hz, high 205-370 Hz.
- Word check: a take passes at 0.80 (`check_clip.py`), a line in the mix at 0.70 (`review_film.py`). The score says
  the words are there. It cannot judge the dialect or the voice.
