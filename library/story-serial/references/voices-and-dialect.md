# Voices and real spoken language

## Contents
- Part 1: the language and dialect choice, and the lock
- Part 2: street speech rules and dialect cheat sheets
- Part 3: voice modes, Gemini TTS voices and lip-sync

Read this file before writing lines and before making clips or voices. Two failures ruin a series: translated or
formal dialogue (or a dialect that changes between episodes), and flat, garbled or drifting voices.

An agent cannot hear. It measures the words (a speech model's score) and the pitch. Whether the dialect is right
and the voice fits is judged by the user or another speaker of the language, on clip 1 and on the final film.

## Part 1: the language and dialect choice
No default is imposed. Before a new series, show this menu and lock the answer for all five episodes: the lines,
the voices, the covers and the on-screen text. Never switch during a series.

| # | Choice | `series.language` | `whisper_language` | `whisper_model` | Default `series.accent` cue |
|---|---|---|---|---|---|
| 1 | English | `"English"` | `"en"` | `"small"` | `"natural everyday conversational English (name the region: American, British ...)"` |
| 2 | French | `"French"` | `"fr"` | `"small"` | `"natural everyday spoken French (casual cadence, contractions, never textbook French)"` |
| 3 | Modern Standard Arabic | `"Modern Standard Arabic (Fusha)"` | `"ar"` | `"small"` | `"clear expressive Modern Standard Arabic storytelling cadence, crisp pronunciation"` |
| 4 | Moroccan Darija | `"Moroccan Darija (Moroccan Arabic)"` | `"ar"` | `"kawtarBld/Morocco-Darija-STT-large-ct2"` | `"authentic everyday Moroccan Darija accent (Casablanca/Marrakech street cadence), never Modern Standard Arabic, never Egyptian or Gulf"` |
| 5 | Saudi White Dialect (اللهجة السعودية البيضاء) | `"Saudi White Dialect (Modern Urban Saudi Arabic)"` | `"ar"` | `"small"` | `"authentic everyday Saudi White Dialect (modern urban Saudi Arabic of Riyadh and Jeddah, relaxed colloquial pronunciation), never Modern Standard Arabic, never Egyptian or Levantine"` |
| 6 | Iraqi Arabic | `"Iraqi Arabic (Baghdadi)"` | `"ar"` | `"small"` | `"authentic everyday Baghdadi Iraqi Arabic street accent (natural Iraqi g/ch cadence), never Modern Standard Arabic, never Egyptian or Levantine"` |
| 7 | Another one (Egyptian, Gulf, Levantine, Algerian, Tunisian, Spanish ...) | its exact English name | ISO 639-1 code | `"small"` | name the region or city plainly and forbid drifting to other dialects |

The Moroccan Darija speech model is for Moroccan Darija only. Every other language uses the cached `"small"` model
(about 2 s a clip) rather than a 3 GB download.

What is proven, per language, is in story-engine.md ("Evidence"). A language with no delivered episode is a first
try: say so at intake.

## Part 2: street speech rules
Write each line the way a native speaker says it out loud inside a 6 to 10 s beat. Never translate English prose,
and never mix dialects in a series.
- Short breath clauses: 4 to 8 words, broken by natural pauses (`،`, `!`, `؟`).
- Spoken openers where they fit: `فيق!`, `اسمعني!`, `يمعود!`, `يا عم!`, `Hold on!`, `Attends !`.
- Concrete everyday nouns (`الكوكوط`, `كاسة موية`, `گلاص مي`) rather than literary abstractions (`المصير`,
  `العدالة`, `الوفاء`).
- Spell for the ear: numbers and street words as pronounced (`التلاتة`, `تمنية`, `الحين`, `موية`, `هسّه`), and
  replace loanwords a voice model misreads (Moroccan `كانيطة` was read as `كاريثة`; `قرعة د الطاقة` was read right).
- The dialogue rules of story-engine.md apply on top: every line does something to its listener.

### Colloquial Arabic: no Modern Standard Arabic
Audio models slip into MSA when given literary words (`سوف`, `ينبغي`, `لذلك`, `حيث`, `الذي`, `التي`, `حسناً`,
`أمانة`, `المصير`, `الوفاء`, `سأنتقم`, `لماذا`, `لا أصدق`). `story_lint.py` flags them whenever the language is a
colloquial Arabic dialect.

### Cheat sheets
1. English: contractions (`don't`, `you're`, `gonna`, `no way`), 5 to 10 word clauses, no essay filler (`unleash`,
   `little did he know`, `chaos ensued`).
2. French: everyday spoken French (`t'as vu`, `n'importe quoi`, `laisse tomber`, `attends`, `t'es sérieux là ?`,
   `j'en peux plus`); drop the written `ne ... pas` in casual lines.
3. Modern Standard Arabic: clear, rhythmic storytelling Arabic in short sentences, not archaic textbook prose.
4. Moroccan Darija (Casablanca, Marrakech, Rabat).
   Use: `دابا`, `واش`, `علاش`, `فين`, `شكون`, `كيفاش`, `بزاف`, `شوية`, `ماشي`, `صافي`, `بلّاتي`, `خونا`, `آ صاحبي`,
   `حشومة عليك`, `سير فحالك`, `الله يرحم الوالدين`, `غادي`, `خاصّ`, `داكشي علاش`, `اللي`, `ما كاين والو`.
   Avoid: `سوف`, `لذلك`, `حسناً`, `الآن`, `لماذا`, `ماذا`, `هكذا`.
5. Saudi White Dialect (modern urban Riyadh and Jeddah): clear, widely understood Saudi speech without heavy local
   slang or stiff Fusha.
   Use: `إيش` / `وش`, `ليش`, `الحين`, `خلاص`, `عشان`, `مرّة`, `شوي`, `تخيل`, `لا تشيل هم`, `مستحيل`, `والله`, `طيب`,
   `ياخي`, `اسمعني`, `موية`, `بكرة`, `بس لحظة`, `وين رايح؟`, `وش السالفة؟`, `ما يصير كذا`, `جد تتكلم؟`, `على طول`,
   `خلّينا نشوف`, `عادي`, `الله يستر`, `بسة` (rather than `قطة`, which a model can read the Egyptian way).
   Avoid: MSA (`سوف`, `لماذا`, `الآن`, `حسناً`, `ينبغي`), nouns that invite case endings, and other regions' slang
   (`إيه يا عم`, `واش`, `شكو ماكو`, `هلق`).
6. Iraqi Arabic (Baghdadi).
   Use: `شكو ماكو`, `ليش`, `هسّه`, `مو`, `يمعود`, `صدگ`, `شبيك`, `عوفني`, `والله عيب`, `خوش`, `شجاك`, `ماكو شي`,
   `تعال هنا`, `وين رايح`, `خلي ننام`, `باچر عندي دوام`, `هذا شمسوي`, `تخبلت؟`, `بس گلي`, `گلاص مي`.
   Spelling: `گ` (`صدگ`, `گلي`) and `چ` (`باچر`, `چاي`) help a voice model reach Baghdadi sounds.
   Avoid: `لماذا`, `الآن`, `سوف`, `لا يوجد`, `حسناً`.
7. Others.
   Egyptian: `إيه يا عم`, `ماشي`, `ازاي`, `عشان`, `دلوقتي`, `خلاص`, `مفيش`, `اوعى`, `استنى شوية`, `انت بتهزر؟`.
   Gulf: `وش السالفة`, `شفيك`, `الحين`, `ما يصير`, `زين`, `صج`, `تكفى`, `خلك مكانك`.
   Levantine: `شو هاد`, `ليش`, `هلق`, `مش معقول`, `يا زلمة`, `عن جد`, `يلا`, `شو بك`.
   Algerian (`واش`, `درك`, `راني`, `برك`) or Tunisian (`شنوّة`, `توّا`, `برشا`, `موش`, `باهي`): never mixed.
   Spanish: everyday speech locked to one region.

These lists are starting points written by an agent, not a native speaker's review. The gate is the user reading
every line aloud at Stage 5 and changing what they would not say.

## Part 3: voice modes (`series.voice_mode`)
Every character keeps one voice description for the whole series: `cast.<id>.voice`, `pitch_band`, `tts_voice`,
`tts_style`. `make_prompts.py` prints them in `prompts/PROMPTS.md`; `series_lint.py` fails when they change
between episodes.

| Mode | What makes the voice | Known so far | Choose it when |
|---|---|---|---|
| `"flow"` | Flow's own audio, made new in every clip, lip-synced by Flow | `monster-academy-ep1` (Saudi White Dialect, Veo 3.1 - Lite): 12 clips with word scores 0.92 to 0.99, but two characters measured outside their pitch band in 4 of 6 kept clips, and no person's verdict is on file. `the-scale` (Darija, Omni 1.2 Flash): delivered | clip 1 passes the user's ear. Lowest effort |
| `"external"` | `make_voices.py` (Gemini TTS, 0 Flow credits, 10 requests a day on its free tier when read on 16 Dec 2026) fitted to the mouth by `sync_voices.py`, or the user's own recording | `body-organs-3am-ep1` (Darija): chosen after Flow's voices sounded alike and garbled the dialect | the same voice must hold across five episodes, or clip 1 fails in `flow` mode |

`edge-tts` voices (`ar-SA-HamedNeural` and the like) read colloquial Arabic as newsreader Fusha with case endings
(`زئيرٌ`, `قطةٍ`): not used for a dialect.

### External mode, step by step
1. Set `"voice_mode": "external"` and give each speaker a different `tts_voice`, the same in every episode.
   Male-leaning: `Fenrir` (stressed, young), `Puck` (cheeky), `Algenib` (deep, grumpy), `Orus` (firm), `Charon`
   (calm, deep), `Enceladus` (soft), `Iapetus` (clear, warm).
   Female-leaning: `Kore` (firm), `Aoede` (warm), `Zephyr` (bright, fast), `Leda` (youthful), `Autonoe` (mature),
   `Callirrhoe` (friendly).
2. `python3 scripts/make_voices.py episode.json`, then send the user the files of clip 1 and of each character's
   first line. A misread word: spell it as spoken and regenerate that clip (`--clips N`).
3. Generate the clips: the prompts still carry the lines, so Flow animates matching mouth movement.
4. `python3 scripts/sync_voices.py episode.json` writes `voices/vNN_sync.wav`; `build_edit.py` picks them up.

### Flow mode
1. Set `series.accent`, and a different `pitch_band` for each speaker who shares a clip.
2. Clip 1 is the audition: the user hears it before any other clip is queued.
3. `check_clip.py` fails a solo take whose pitch is outside the band, and warns on drift between takes. Retake the
   outlier once; when the voices keep drifting, switch to `"external"` rather than paying for retakes.
