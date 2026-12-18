# Voice

## Contents
- Choosing the provider
- Choosing the voice
- Route 1: ElevenLabs API (key in the environment)
- Route 2: ElevenLabs connector (no key)
- Route 3: free voices (edge-tts)
- Route 4: Google Gemini TTS (key in the environment)
- Pronunciation
- Speech rate and fitting
- Costs seen in practice

## Choosing the provider
Checked 2026-10-08; prices and terms change, so re-check before quoting them.
| Provider | Use it when | Watch out |
|---|---|---|
| **Gemini TTS** (`google_tts.mjs`, `GEMINI_API_KEY`) | Default when the key exists: free tier, paid about $0.02 per minute of audio, pace and mood steered in words, free word check (`--transcribe`) | No numeric speed; free-tier input may be read by Google reviewers (no confidential scripts); EEA/UK/Swiss users need a paid key; 18+ |
| **ElevenLabs API** (`eleven_tts.mjs`, `ELEVENLABS_API_KEY`) | A specific ElevenLabs voice, a cloned voice, numeric speed 0.7-1.2 | Paid plan needed for commercial use (see below) |
| **ElevenLabs connector** (`creative_*` tools) | No key at all, quick drafts | No speed/seed; free tier flags bursts and even single calls ("Unusual activity"); free plan output is non-commercial |
| **edge-tts** (app-demo-video skill) | Free drafts, Darija/French | Flatter delivery |
**Licence before publishing:** per third-party summaries (2026), ElevenLabs free-plan output (voice *and* sound effects)
has no commercial licence, and upgrading later does not license old files: regenerate on a paid plan. A business
promo on LinkedIn counts as commercial. Google's Gemini API terms do not claim ownership of generated audio.
Tell the user which provider made the audio and what that means for publishing.

For realism (Gemini voice library and design, best-of-3 takes ranked by an automatic ear, paragraph-to-line
splitting, writing for the ear), use the `voice-director` skill; this file covers fitting voices to timelines.

## Choosing the voice
List what the account has first (API: `eleven_tts.mjs --list --search "narrator"`; connector: `creative_list_voices`
with `languages: ["en"]`, and again with `gender`, `descriptives: ["calm","deep"]`, `use_cases: ["narrative_story"]`).
Prefer voices already on the account (premade or added) over library voices, which may need adding and can cost more.

Brief → what to look for:
| Brief | Look for | Candidates (ElevenLabs premade voices) |
|---|---|---|
| Luxury, hospitality, finance | calm, low, warm, measured; neutral accent | Brian `nPczCjzI2devNBz1zQrb` (deep, resonant, American, premade; used for the hotel film); George `JBFqnCBsd6RMkjVDRZzb` (warm British storyteller, premade); Jonathan `eocOcfJL8piTXLNNpSCR` (library, "luxury brands", low register) |
| SaaS launch, tech | confident, clear, mid pace | Eric `cjVigY5qzO86Huf0OWal` (smooth tenor), Roger `CwhRBWXzGAHq8TQ4Fs17` (laid-back, resonant) |
| Teaching, tutorials | friendly, clear, patient | Alice `Xb7hH8MSUJpSbSDYk0k2` (British educator), Matilda `XrExE9yKIg1WjnnlVkGX` (alto) |
| Social, energetic | bright, quick | Liam `TX3LPaxmHKxFdv7VOQHJ`, Jessica `cgSgspJ2msm6clMCkdW9` |
All of these are ElevenLabs premade voices (IDs are the same on every account); confirm with a listing anyway.

Always tell the user: the voice picked, one line on why (match to brief words), and two alternatives. If the voice
really matters, render 2-3 samples of the hook line and let them choose before generating everything.
One voice and identical settings for the whole video; a second voice only as a deliberate second speaker.

## Route 1: ElevenLabs API (key in the environment)
`ELEVENLABS_API_KEY` must be in the environment of the shell that runs the script. On Windows, check without
printing it: `[Environment]::GetEnvironmentVariable('ELEVENLABS_API_KEY','User')` length only. The script reads the
process environment; a user-level variable set after the app started is invisible until the app restarts.

Timeline voice block (strict keys):
```json
"voice": { "voice_id": "nPczCjzI2devNBz1zQrb", "model_id": "eleven_v4",
           "settings": { "stability": 0.5, "similarity_boost": 0.75, "style": 0, "use_speaker_boost": true },
           "seed": 41, "context": true }
```
- `model_id`: `eleven_v4` (docs' top pick for narration, 2026-10), `eleven_multilingual_v2` (most stable long-form).
  `eleven_flash_v2_5` for cheap drafts. Turbo models are deprecated.
- `settings.speed` per line (`"speed": 1.1`) or `--speed` for a retake: allowed 0.7-1.2, default 1.0; extreme values
  can hurt quality. If a model rejects a setting (HTTP 422), drop it or switch model.
- `seed`: best-effort repeatability. `context: true` sends the neighbouring lines as `previous_text`/`next_text` for
  smoother prosody across separately generated lines.
- Output is `mp3_44100_128` (all plans). Takes are cached by text+voice+settings: reruns cost nothing; `--force` regenerates.
- Endpoints (checked 2026-10-08): `POST /v1/text-to-speech/{voice_id}`, `GET /v2/voices`, header `xi-api-key`.

## Route 2: ElevenLabs connector (no key)
The connector (tools `creative_*`) generates speech in an ElevenLabs Flow. It has **no speed, stability or seed
controls** (only voice and model), so fitting relies on retakes, `tempo`, or wording.
1. `creative_create_flow` once; pass its `flow_id` to every call.
2. Per line: `creative_generate_speech` with `prompt` = the line text, `model_id: "eleven_v4"`, the voice_id,
   `generations_count: 1`. One call at a time: a parallel burst got a free account flagged ("Unusual activity...
   Free Tier access has been disabled") for those calls; single calls kept working. Retry a failed line alone.
3. `creative_get_flow_run_status` with all `session_ids` until `all_completed`; it returns `duration_secs` (file length,
   including trailing silence) and a signed `content_url` per take.
4. Download each with `curl -sSf -o voiceover/takes/<id>_take1.mp3 "<url>"` right away (links expire after 2 hours),
   set `lines[].audio`, then `vo_mix.mjs --check` (it measures speech, not file length).
5. A retake of a line: `creative_run_flow_nodes` with that line's `node_id` and `generations_count: 1`.

## Route 3: free voices (edge-tts)
The `app-demo-video` skill's `scripts/tts_batch.py` makes edge-tts clips (400+ voices, no key). Generate one MP3 per
line with it, set `lines[].audio`, and continue with `vo_mix.mjs --check`. Good for drafts and for Darija/French.

## Route 4: Google Gemini TTS (key in the environment)
The user creates a key at aistudio.google.com/apikey and sets `GEMINI_API_KEY` as a user environment variable
themselves (never paste it in chat); a new terminal or app restart is needed before scripts see it.
**Tested live 2026-10-08:** a Charon sample (WAV 24 kHz mono), `--transcribe` matched the script, measured 3.9 syllables/s.
```json
"voice": { "provider": "gemini", "voice": "Charon", "model": "gemini-3.8-flash-tts",
           "style": "calm, confident narrator; warm; clear; unhurried but brisk" }
```
- Voices: `google_tts.mjs --voices` (30 built-in, each with a tone word). Narration picks: Charon (informative),
  Orus/Alnilam/Kore (firm), Sadaltager (knowledgeable), Sulafat (warm), Achird (friendly). Side-by-side samples:
  `--sample Charon,Orus,Sulafat "<the hook line>"` → `voiceover/samples/gemini-<voice>.wav`, let the user pick.
- `style` is sent as a speech annotation, never spoken. A line may add its own `"style"`. Text is read verbatim:
  stage directions go in style, not in the text.
- Fix ladder step 2 for Gemini: `--only v4 --extra-style "a little faster, same voice and mood"`, then `--check`.
- Word check (any provider's takes, mp3 or wav): `google_tts.mjs timeline.json --transcribe` prints OK/DIFF per line.
- Output: WAV, 24 kHz mono (vo_mix resamples). Free tier limits per minute/day: on HTTP 429 the script waits and
  retries 3 times; see aistudio.google.com/rate-limit.
- Endpoint (2026-10-08): `POST /v1beta/interactions` with `response_format: {type: "audio"}` and
  `generation_config.speech_config: [{voice}]`; header `x-goog-api-key`. Older models: `gemini-3.1-flash-tts-preview`,
  `gemini-2.5-flash-preview-tts` (pass `"model"`).

## Pronunciation
- `eleven_v4`/`eleven_v3`: keep numbers as written ("2026"); fix a misread word with IPA between slashes in the text
  sent to the voice, via the timeline's `"pronounce"` map, e.g. `{ "Siobhan": "/ʃɪˈvɔːn/" }` (captions keep the real
  spelling). Only add an entry after the user reports a misreading or the word is clearly ambiguous.
- Other models: respell (`"Hermes": "HER-meez"`).
- Brand words to always flag for the user's ear: product names, tool names (Hermes, Postiz, Telegram), foreign place names.
- Punctuation shapes delivery: a comma adds ~0.25 s, a sentence break ~0.35 s. Removing a comma is the cheapest way to
  shave a quarter second (it is still a wording change: ask).

## Speech rate and fitting
Measured with Brian on `eleven_v4` (8 lines, 2026-10-08): 3.3-5.0 syllables/s per line, mean ~4.0 with pauses;
about 2.6 words/s. `vo_mix --estimate` uses 4.0 syllables/s + pauses + 0.15 s; `--check` prints the real rate per
line and overall; put it into `"syllablesPerSec"` for the next estimate with the same voice.

Budget per slot ≈ slot seconds × 4 syllables. A 2.8 s slot holds ~11 syllables ("Luxury hotel content in 2026" = 13
syllables = 2.9 s: too long; "This is how a luxury hotel runs its content in 2026" = 4.1 s in three takes).
Takes of the same line vary by about ±3%, so retakes rescue lines that are a few percent over, never 30%.

## Costs seen in practice
Connector, `eleven_v4`: about 1 credit per character; a 50-character line ≈ 50 credits ≈ $0.005. The hotel video
(8 lines, 12 retakes) used ~800 credits. Report credits spent on delivery.
