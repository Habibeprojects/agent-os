# Google voices (Gemini TTS) — the default provider

## Contents
- Models and cost
- Request shape
- Finding a voice in the library
- Designing a voice (no recording needed)
- Cloning a real voice (consent required)
- Controls: style, inline tags, emphasis, pace, pronunciation
- What does not work
- Chirp 3 HD (Google Cloud) for exact pace and phonemes
- Limits and unknowns

Facts read from ai.google.dev on 2026-10-08 unless marked "measured" (our own tests). Re-check prices before quoting.

## Models and cost
| Model | Use | Cost (paid tier) |
|---|---|---|
| `gemini-3.8-flash-tts` | **Default.** Best fidelity and acting, stable voice and room tone on long reads, 130 languages | about $0.014 per audio minute until 2026-12-31, double from 2027; free tier exists |
| `gemini-3.8-flash-lite-tts` | Cheaper drafts, 101 languages | about $0.009 per minute |
| `gemini-3.1-flash-tts-preview`, `gemini-2.5-pro-preview-tts` | Legacy; 2.5 Pro has no free tier and no voice design | higher |
25 audio tokens per second; 8,192 input tokens per request. Free tier: input may be read by Google reviewers (no
confidential scripts); users in the EEA, UK and Switzerland need a paid key; 18+. Google does not claim ownership of output.
Measured: about 8 s to generate a 15 s paragraph. Daily cap (2026-10-09, a "Tier 1" key, i.e. billing attached):
**100 requests per day per model** for `gemini-3.8-flash-tts`, counted separately for `gemini-3.8-flash-lite-tts`;
the 429 says when it resets. Per-minute bursts also return 429 (retry after 60 s works). `gvoice.mjs` retries 3
times, keeps going with other takes and lists failures: rerun later, or switch the whole script to the lite model
(measured with SQUIM on the same paragraph and voice: lite 4.64 vs flash 4.62, equal). Keep one model per film so
the voice stays consistent. A Tier 1 key is billed (about $0.003 per 15 s take): say so before big tests.

## Request shape
`POST https://generativelanguage.googleapis.com/v1beta/interactions`, header `x-goog-api-key`:
```json
{ "model": "gemini-3.8-flash-tts",
  "input": [{ "type": "user_input", "content": [{ "type": "text", "text": "<the transcript>",
    "annotations": [{ "type": "speech_metadata", "style": "warm, confident, conversational" }] }] }],
  "response_format": { "type": "audio", "mime_type": "audio/wav" },
  "generation_config": { "speech_config": [{ "voice": "charon" }] } }
```
Audio: base64 in `steps[].content[]` where `type == "audio"` (WAV, 24 kHz mono 16-bit). Two speakers:
`"speech_config": { "mode": "conversational", "speakers": [{ "speaker": "Joe", "voice": "puck" }, ...] }` and
`speaker` in each turn's `speech_metadata` (prebuilt voices only; with custom voices, one call per turn).
`gvoice.mjs say|takes` wraps this.

## Finding a voice in the library
`GET /v1beta/voices` returns 1,000+ voices, each with `id, language_code, accent, gender, pitch, persona, context,
description` (e.g. "60-year-old Radio Host from the Northwest... deep, velvety, and unhurried"). Filters:
`language_code, region_code, accent, gender, pitch, persona, context, type, search`.
`node scripts/gvoice.mjs find language_code=en-US --grep "voiceover|narrator|radio"`.
Languages seen 2026-10-08: en-US, en-GB, en-IN, en-CA, en-IE, en-ZA, en-AU, en-NZ, ar-EG, ar-001 (Modern Standard),
de-DE, el-GR, cs-CZ, more pages. No Moroccan Darija.
Measured narrator ranking (SQUIM, deterministic, two scripts, every take): en-us-podcaster-5 4.38-4.46 and
en-us-enzo 4.41-4.45 clearly ahead; charon, achird, kira, mako, podcaster-1/11, commercial-10 and the designed
voices 4.13-4.24. Library screen results: see the table at the end of this file.

## Designing a voice (no recording needed)
`POST /v1beta/voices` with `{"store": true, "voice": {"model": "gemini-3.8-flash-tts", "type": "prompted",
"display_name", "gender", "language_code", "prompted": {"input": "<1-2 sentences>"}}}` → `voice_...` id plus a
preview (`sample_audio`). Stored voices: 200 per project, kept 1 year after last use. Use the id anywhere a voice
name goes. `node scripts/gvoice.mjs design <name> male en-US "<description>"`.
- Put permanent traits in the description: age, timbre, texture, accent, baseline delivery. Keep `style` for the
  situational mood. Google: a clear 1-2 sentence description beats long or contradictory paragraphs.
- Example that worked (2026-10-08): "A calm, quietly confident tech founder in his mid-30s with a neutral American
  accent and a warm, low-mid voice, speaking close to the microphone like he's explaining something to a friend."
- Designing a voice that imitates a real, identifiable person is impersonation: don't.

## Cloning a real voice (consent required)
`type: "replicated"` needs `source_audio` (10-30 s of clean speech) **and** `consent_audio` from the same adult
speaker reading Google's exact statement ("I am the user of this voice and I consent to Google using this voice to
create a synthetic voice model."; 30 locales incl. ar-XA, fr-FR), same mic and room. AI-generated audio is rejected.
Only the speaker can give consent: never clone from a video or recording of someone else.

## Controls: style, inline tags, emphasis, pace, pronunciation
- **style** (`speech_metadata.style`): a few words, constant across a project ("warm, confident, conversational").
  Google advises short or no style and warns that long "AUDIO PROFILE / SCENE / DIRECTOR'S NOTES" blocks cause
  drift. Measured with 8 takes each: no clear naturalness difference between none, short and long styles (see
  references/ear.md), so follow Google's advice and let the user's ear decide on auditions.
  Change of mood mid-script → split the turn and give each part its own short style.
- **Inline tags** (3.8, angle brackets, English even in other languages): `<short pause>`, `<long pause>`,
  `<breath>`, `<sigh>`, `<laugh>`, `<chuckle>`, `<gasp>`, `<cough>`, `<throat-clearing>`, `<whispers>`. No
  sound-effect tags. `[sigh]` square brackets are for older models only.
- **Emphasis:** CAPITALISE the word ("in ONE message").
- **Pace:** words in style ("speaking slowly"), commas, ellipses, short sentences. No numeric rate.
- **Disfluencies:** Google suggests writing the text as a real spoken transcript, incl. light "uh", "hm" where a
  person would; use sparingly in ads, more in conversational reads.
- **Pronunciation:** no phoneme field. Respell ("Postiz" → "POST-iz"), spell out numbers, dates, URLs, currencies.
- **Don't put age, gender or accent in style**: choose or design the voice instead.

## What does not work
- `"Say cheerfully: ..."` in the text: 3.8 may read it aloud. Directions go in `style` only.
- Long director's notes and "keep the voice steady" instructions: Google calls them the main cause of voice drift.
- Very short requests (a 3-word line): ElevenLabs documents them as less consistent, and our single takes of short
  lines scored 2.99-3.24 against 3.4+ for paragraphs (indicative). Generate paragraphs, split with split_lines.py.

## Chirp 3 HD (Google Cloud) for exact pace and phonemes
Separate product (Cloud Text-to-Speech, needs a Google Cloud project and billing; $30 per 1M characters, 1M free per
month). Voices `en-US-Chirp3-HD-<Name>`; `speaking_rate` 0.25-2.0; pauses via `input.markup` `[pause]`,
`[pause short]`, `[pause long]`; `custom_pronunciations` with IPA or X-SAMPA. Use it when a line must hit an exact
length or a word needs a phoneme; Gemini otherwise. Not set up on this machine.

## Measured library ranking (en-US narrator-type voices, 2026-10-08)
80 voices whose persona/description matches narrator, voiceover, radio, podcast, host, commercial or storyteller;
one take each of the same 37-word paragraph (takes barely differ); SQUIM averaged over a male and a female human
reference. Median 3.87, range 3.80-4.31. Shortlist for auditions, then let the user choose by ear:
| Rank | Voice | SQUIM | Who |
|---|---|---|---|
| 1 | `en-us-koda` | 4.31 | male, low, Inland Southern, 21, influencer |
| 2 | `en-us-podcaster-7` | 4.30 | male, low, East Coast, 36, podcast interviewer |
| 3 | `en-us-podcaster-5` | 4.26 | male, low, Northwest, 44, radio host (also top on two other scripts) |
| 4 | `en-us-storyteller-10` | 4.16 | male, low, Northwest, 43, philosopher/narrator |
| 5 | `en-us-commercial-9` | 4.16 | male, low, Midwest, 20, influencer |
| 6 | `en-us-commercial-13` | 4.14 | male, low, Northwest, 47 |
| best female | `en-us-podcaster-3` 3.90 (65, West Coast), `en-us-podcaster-10` 3.90 (37, Midwest), `en-us-training-8` 3.90 (23, Gulf Coast, instructional), `en-us-tutor-5` 3.89 (57, East Coast) | | |
Men averaged 3.93, women 3.87: possibly a scorer bias; compare women with women. `charon` 3.90, `en-us-enzo` 4.26
on this script but 4.45 on another: scores move with the script, so audition on the user's own hook.
Rescreen other languages or accents the same way: one take per voice, `squim` averaged over both references.

## Limits and unknowns
- No Moroccan Darija voice (Standard + Egyptian Arabic only). See references/languages.md.
- Rate limits are per project, shown at aistudio.google.com/rate-limit.
- Whether `system_instruction` works as a director prompt is undocumented: don't rely on it.
