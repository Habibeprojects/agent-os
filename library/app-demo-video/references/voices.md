# Voices

List everything: `node $HOME/.claude/skills/app-demo-video/scripts/voices.mjs [filter]`
Hear one first:  `node $HOME/.claude/skills/app-demo-video/scripts/voices.mjs --sample en-US-AvaMultilingualNeural "Your text" --rate=+5%`
(then play the mp3, or send it to the user to choose).

## Engines
| `voice.engine` | Quality | Needs | Notes |
|---|---|---|---|
| `edge` (default) | Natural neural voices, 400+ in 100+ languages | `python -m pip install edge-tts`, internet | Free (Microsoft Edge read-aloud service). Gives exact sentence timings for subtitles. |
| `sapi` | Robotic | Windows only, offline | `sapiName: "Microsoft Zira Desktop"` (list with `voices.mjs --sapi`), `sapiRate: -10..10`. |
| `gemini` | Very natural, directable (style text, inline `<short pause>` / `<laugh>` tags), custom designed or cloned voices | `GEMINI_API_KEY` (Google AI Studio), internet, paid per use | Model `gemini-3.8-flash-tts` (or `-lite-`). 30 prebuilt voices (Charon, Kore, Puck, …) plus your own `voice_…` ids. Subtitle timing is estimated. |
| `none` | Silent | nothing | Use `minMs` per scene for timing, or add music. |
| per-scene `audio: "file.mp3"` | Your own recording | the file | A human voice-over: record one clip per scene; the scene holds for the clip's length. |

## Tuning (edge)
- `rate`: speed. `"-10%"` slower/clearer, `"+10%"` punchier. Onboarding `+0%..+5%`, social `+10%`.
- `pitch`: `"-5Hz"` deeper, `"+5Hz"` brighter. Small changes only.
- `volume`: `"+0%"`; the mix is loud enough by default (check `summary.json` → audio.meanDb ≈ -20 to -27).
- Per-scene override: `{ id, say, voice: { name: "en-US-AvaMultilingualNeural" } }`, e.g. a
  second speaker for a dialogue, or a different voice for a quote.

## Recommended voices
**English (US)**
- `en-US-AndrewMultilingualNeural`: male, warm and confident. Default; great for onboarding and investor videos.
- `en-US-AvaMultilingualNeural`: female, expressive and friendly.
- `en-US-BrianMultilingualNeural`: male, casual and approachable. Good for social and release videos.
- `en-US-EmmaMultilingualNeural`: female, cheerful and clear. Good for support videos.
- `en-US-AriaNeural` / `en-US-GuyNeural`: newsreader style.

**English (UK):** `en-GB-SoniaNeural` (F), `en-GB-RyanNeural` (M), `en-GB-LibbyNeural` (F)

**Arabic (Morocco):** `ar-MA-JamalNeural` (M), `ar-MA-MounaNeural` (F). Write the narration in Arabic script.
**Arabic (other):** `ar-SA-HamedNeural` (M), `ar-SA-ZariyahNeural` (F), `ar-EG-SalmaNeural` (F)
**French:** `fr-FR-VivienneMultilingualNeural` (F), `fr-FR-RemyMultilingualNeural` (M), `fr-FR-DeniseNeural` (F), `fr-FR-HenriNeural` (M)
**Spanish:** `es-ES-AlvaroNeural` (M), `es-ES-ElviraNeural` (F), `es-MX-DaliaNeural` (F)
**German:** `de-DE-FlorianMultilingualNeural` (M), `de-DE-SeraphinaMultilingualNeural` (F)
**Portuguese (BR):** `pt-BR-AntonioNeural` (M), `pt-BR-FranciscaNeural` (F)

"Multilingual" voices can also read other languages with the same timbre: handy for one
presenter voice across English and French versions.

Voice availability can change; if edge-tts errors with "No audio was received", the name is
wrong or retired. Run `voices.mjs <locale>` and pick another.

## Moroccan Darija (read this before writing Darija narration)
No engine officially supports Darija, so the voice and the spelling both matter. Always write in Arabic script.

**Engines, best first:**
1. **A native speaker's own recording** per scene (`audio: "vo/03.wav"`). The most authentic option.
2. **Gemini 3.8 Flash TTS with a Moroccan voice** (`voice: { engine: "gemini", name: "voice_…", style: "relaxed, conversational Moroccan Darija" }`).
   Gemini lists standard and Egyptian Arabic, not Darija, and the accent comes from the *voice*, not the style text. So first design one
   (`voices.mjs --gemini-design "A Moroccan man in his 30s from Casablanca who speaks everyday Darija, warm, relaxed"`)
   or clone a consenting native speaker from about 30 s of clean audio (`voices.mjs --gemini-clone me.wav`). Then compare samples before using it.
3. **Microsoft ar-MA voices** (edge: `ar-MA-JamalNeural`, `ar-MA-MounaNeural`): the only voices labelled Moroccan. They're free, with a good accent,
   but they drift toward standard Arabic on standard Arabic words. `+10%` to `+15%`; they're slow by default.

**Writing rules** (they help every engine):
- **Join the one-letter particles** ف، و، ل، ب، ك to the next word, the way Moroccans write: فالحين، فصفحة، والمهام، بالفضاء.
  Set `darija: true` on the language and the engine does this for the voice *and* the subtitles.
- **Link clauses with Darija connectors**: و، ولا، ولكن، حيت، باش، ومن بعد، يعني. Avoid standard Arabic ones (لكن، ثم، إذ، حيث، لذلك):
  they pull the voice into standard Arabic pronunciation. Chain short clauses with و the way people speak.
- **Darija words over standard Arabic**: دابا (not الآن)، بزاف (not كثيرا)، شنو (not ماذا)، كيدير (not يفعل)، ماشي (not ليس).
- **Numbers and dates in words, the Moroccan way**: فاتح أكتوبر، جوج، تلاتة، ميات درهم. Not digits.
- **Loanwords and brand names spelled as said**: السيمانة، الطوموبيل، ديو بايلوت.
- **Punctuation is breathing**: "،" for a short pause and "." between ideas. Keep sentences to one idea.
- Add harakat (short-vowel marks such as shadda and sukun) only to fix a word the voice misreads. Some voices don't know ڭ: test it, and fall back to ك.
- Always render samples of the trickiest lines (`voices.mjs --sample ar-MA-JamalNeural "…"`) and have a native speaker listen before recording the whole video.

## Pronunciation fixes
Brand names, acronyms and jargon are often misread. Add a dictionary. It changes only what's spoken,
so the subtitles keep the real spelling:
```js
pronounce: { "TaskPair": "Task Pair", "SaaS": "sass", "Supabase": "Soopa base", "v2": "version two" },
```
Matches whole words only ("SaaS" is not touched inside "SaaSy"). Per-language dictionaries go in
`languages.<code>.pronounce`. Test a tricky word fast with `voices.mjs --sample <voice> "text"`.

## Several languages from one spec
```js
languages: {
  en: { voice: { name: "en-US-AndrewMultilingualNeural" }, subtitleLanguage: "eng" },
  fr: { voice: { name: "fr-FR-RemyMultilingualNeural" }, subtitleLanguage: "fra" },
  ar: { voice: { name: "ar-MA-JamalNeural" }, subtitleLanguage: "ara" },   // Darija: write in Arabic script
},
scenes: [{ id: "intro", say: { en: "Welcome…", fr: "Bienvenue…", ar: "مرحبا…" }, chapter: { en: "Intro", fr: "Intro", ar: "مقدمة" }, run }]
```
`--lang all` records each one (`walkthrough-en.mp4`, `walkthrough-fr.mp4`, …) in its own subfolder.
Scenes can read `d.lang` to switch the app's own language before recording.

## Speed and cache
All clips are generated at once in one Python process (10 clips: about 7 s instead of 25 s), and
unchanged lines are reused from `~/.cache/app-demo-video/tts`, so re-recording after an action fix
costs about 2 s of voice time. `--no-cache` forces fresh clips; delete that folder to reclaim disk space.

## Subtitles language
For a single-language video, set it at the top level of the spec; with `languages`, set it per language.
Set `subtitleLanguage` (ISO 639-2, e.g. `"eng"`, `"fra"`, `"ara"`, `"spa"`) so players label the track.
