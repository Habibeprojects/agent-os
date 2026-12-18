---
name: voice-director
description: Produces realistic, human-sounding AI voiceovers and checks them without ears. Writes scripts for the ear, finds or designs voices with Google Gemini TTS (1,000+ library voices, new voices designed from a description) or ElevenLabs, auditions voices for the user, generates several takes per paragraph, scores every take with an automatic "ear" (naturalness models, word and number check, pitch, pace, pauses, loudness) to keep the best, splits paragraphs into per-line files, and finishes audio to platform loudness. Use when the user wants a voiceover, narration, a voice for a video, ad, course or podcast, a more natural or realistic AI voice, to choose, design or compare voices, or to check how a generated voice sounds. Works with explainer-video (its voice step) and app-demo-video.
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "node \"$HOME/.claude/skills/voice-director/scripts/guard_secrets.mjs\""
    - matcher: "PowerShell"
      hooks:
        - type: command
          command: "node \"$HOME/.claude/skills/voice-director/scripts/guard_secrets.mjs\""
---

# Voice director

Realism comes from, in order: the right voice (measured: the only setting that clearly moved naturalness), a script
written for the ear (sets pace and clarity), a clean take (no misread words), and a human listening to the result.
Claude can't hear: `ear.py` measures, the user listens.

## Rules that always hold
- **Keys stay in the environment** (`GEMINI_API_KEY`, `ELEVENLABS_API_KEY`): never print, log or ask for them in
  chat; check one only by length. A hook blocks commands that would print a key or dump all variables. A session
  started before the user set the key loads it per command: PowerShell
  `$env:GEMINI_API_KEY = [Environment]::GetEnvironmentVariable('GEMINI_API_KEY','User'); node ...`; Git Bash
  `GEMINI_API_KEY="$(powershell -NoProfile -Command "[Environment]::GetEnvironmentVariable('GEMINI_API_KEY','User')")" node ...`.
- **No impersonation.** Never design a voice to sound like a real, identifiable person; never clone from someone's
  video or recording. Cloning is only for the speaker themself, through Google's consent flow (they record 10-30 s
  plus Google's consent sentence; see references/google.md); this skill has no clone command on purpose.
- **Claude can't hear.** Scores rank takes of the same script; they are not a verdict. Always tell the user which
  take won, why, and what to listen for; the user's ear decides voice, mood and the final take.
- **Licence and privacy.** ElevenLabs free-plan output is non-commercial; Gemini free-tier input may be read by
  Google reviewers (no confidential scripts there); EEA/UK/Swiss users need a paid Gemini key. Say which applies.
- **Never invent claims to fill time.** A script shorter than its slot: ask for more facts, or accept a shorter read.
- **Disclose AI voices** where the platform or law asks (ads, calls, anything presented as a real person).
- **Files are the memory.** Keep the chosen voice, settings, accepted credit estimate and rejected takes (with the
  reason) in the project's BRIEF.md and PROGRESS.md (templates: explainer-video kit, `templates/project/`), so a later
  re-voice uses the same voice and stays inside the agreed spend.

## Needs
- Node 18+, ffmpeg on PATH (`winget install Gyan.FFmpeg`), Python 3.10+.
- `GEMINI_API_KEY` (aistudio.google.com/apikey), set by the user as a user environment variable.
- The ear: `pip install praat-parselmouth pyloudnorm soundfile scipy librosa jiwer faster-whisper onnxruntime`
  (faster-whisper downloads its small.en model, ~0.5 GB, on first use).
  - DNSMOS (fast, artifact check): download `sig_bak_ovr.onnx` from
    `https://github.com/microsoft/DNS-Challenge/raw/master/DNSMOS/DNSMOS/` into `$HOME/.cache/dnsmos/`.
  - SQUIM (main naturalness score): `pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu`,
    plus two clean human reference clips (male and female; one alone biases the score toward voices like it), into
    `$HOME/.cache/squim/` (create it first):
    `curl -L -o ref_human.wav https://download.pytorch.org/torchaudio/tutorial-assets/Lab41-SRI-VOiCES-src-sp0307-ch127535-sg0042.wav`
    (VOiCES, CC BY 4.0) and
    `curl -L -o ref_human_f.wav https://download.pytorch.org/torchaudio/tutorial-assets/ctc-decoding/1688-142285-0007.wav`
    (LibriSpeech, CC BY 4.0). The SQUIM weights download on first use.
  - UTMOSv2 (optional second opinion, `--utmos`, slow):
    `pip install git+https://github.com/sarulab-speech/UTMOSv2.git`; its downloader calls `wget`, which Windows
    lacks, so fetch `https://huggingface.co/sarulab-speech/UTMOSv2/resolve/main/fold0_s42_best_model.pth` (780 MB)
    with curl into `$HOME/.cache/utmosv2/models/fusion_stage3/`.
- Smoke tests (no API calls): `node $HOME/.claude/skills/voice-director/evals/test_scripts.mjs`

## Files
`S` = `$HOME/.claude/skills/voice-director/scripts` in every command below.
- [scripts/gvoice.mjs](scripts/gvoice.mjs): Gemini `find` (library search), `design` (voice from a description),
  `mine`, `delete`, `takes` (N takes per job; `--more` adds new ones, `--only` picks jobs), `say` (one clip).
- [scripts/ear.py](scripts/ear.py): scores takes, flags problems in plain words, names the best take per group,
  `--copy-best DIR` copies the winners. Accepts the jobs.json itself as `--texts`.
- [scripts/split_lines.py](scripts/split_lines.py): cuts a paragraph take into per-line files in the pauses.
- [scripts/polish.mjs](scripts/polish.mjs): 48 kHz finishing chain, two-pass loudness per platform, `--join`.
- [scripts/guard_secrets.mjs](scripts/guard_secrets.mjs): the key hook.
- [references/craft.md](references/craft.md): writing and directing for the ear, rewrites, listening checklist.
- [references/google.md](references/google.md): Gemini models, request shape, library, design, cloning rules, tags, Chirp 3 HD.
- [references/ear.md](references/ear.md): what each score means, thresholds, what our tests measured.
- [references/elevenlabs.md](references/elevenlabs.md): directing ElevenLabs (stability, tags, stitching, IPA).
- [references/languages.md](references/languages.md): French, Arabic, Darija options and how to test them.
- Templates (**strict keys**, your values): [templates/jobs.example.json](templates/jobs.example.json) (`id, voice,
  text`, optional `style, model`), [templates/lines.example.json](templates/lines.example.json) (`id, text`).

## Pick the path
- **A voice for a video made by explainer-video** → that skill owns timing; use Steps 1-4 here, then
  `split_lines.py` into that timeline's line files (Step 5) and hand them back as `lines[].audio`.
- **A standalone voiceover** (ad, course audio, podcast intro, voice note) → Steps 1-6.
- **Only choosing a voice** → Steps 1 and 3.
- **A language other than English** → read references/languages.md first (no Darija on Google).

## Workflow
Copy and tick:
```
- [ ] 1. Brief: listener, platform, length, language, mood, provider
- [ ] 2. Script for the ear: prep checklist passes, length fits             -> if not, rewrite (user OKs wording)
- [ ] 3. Voice: shortlist 3, audition the hook, user picks by ear
- [ ] 4. Takes: 2 per paragraph, ear.py ranks, flags fixed                  -> WORDS/NUMBERS/FAST: fix, back to 4
- [ ] 5. Finish: split to lines if needed, polish (+ join) to the platform target
- [ ] 6. Deliver: files + score table + listen-for list + licence note
```

### 1. Brief
Who listens (one person), where it plays (sets loudness: LinkedIn/YouTube -14 LUFS, podcast -16), length in
seconds, language, mood in three words, provider (Gemini by default; ElevenLabs when the user wants a specific
ElevenLabs voice or a clone they own). Ask only what changes the result.

### 2. Script for the ear
Follow [references/craft.md](references/craft.md): short sentences, one idea each, numbers, prices, dates and URLs
written as spoken, one CAPS word per sentence at most, ellipsis only before a payoff, no directions in the text.
Length: words ÷ 2.6 ≈ seconds (explainer pace 140-180 wpm). The user's own wording changes only with their OK.
Split the script into paragraphs of 250-800 characters at idea boundaries.

### 3. Voice
- Shortlist three: library (`node $S/gvoice.mjs find language_code=en-US --grep "narrator|voiceover|radio"`), a
  designed brand voice (`node $S/gvoice.mjs design <name> <gender> <lang> "<age, timbre, accent, delivery>" --out
  <project>/voice/samples`), or a voice the user already likes (memory may list designed voice ids).
- Audition: one jobs file with the hook paragraph once per voice (ids `1_<voice>`, `2_<voice>`...), then
  `node $S/gvoice.mjs takes audition.json aud/ --n 2` →
  `python $S/ear.py aud/ --texts audition.json --copy-best aud_best/` →
  `node $S/polish.mjs aud_best/ aud_final/ --target linkedin --join "voice audition.wav" --gap 1.2`.
- Send the reel and the single files (SendUserFile; without it, give the paths) with the order of voices; the user
  chooses by ear. Their choice, not the score, decides.

### 4. Takes and the ear
- One constant short `style` (3-5 words) or none; never long director's notes (Google: main cause of drift).
- `node $S/gvoice.mjs takes jobs.json takes/ --n 2` (takes barely differ in naturalness; the second is insurance
  against a misread word), then
  `python $S/ear.py takes/ --texts jobs.json --copy-best best/ --csv ear.csv`.
- Fix by flag on the winner, then regenerate that paragraph only: script fixed → change the job's `id` (e.g.
  `p2_v2`) and run `takes --only p2_v2`; same script, more chances → `takes --only p2 --more`.
  | Flag | Fix |
  |---|---|
  | WORDS | read `heard`; respell the word or rephrase (with OK) |
  | NUMBERS | a number was skipped or added: check the script and the take |
  | FORM | same letters, different form (URL, acronym): fine, listen once |
  | UNSURE-WORDS | listen-check those words; respell if wrong |
  | FAST | add full stops/ellipses, cut words, or style "unhurried" |
  | SLOW / MONOTONE | another take, a livelier voice, or style "warm, engaged" |
  | UNIFORM-PAUSES | vary sentence length in the script |
  | PEAK / ARTIFACTS | regenerate; never ship clipped audio |
- Stop when every paragraph's winner has no WORDS/NUMBERS/PEAK/ARTIFACTS flag; at most 3 rounds, then tell the
  user what remains.

### 5. Finish
- One file per line (video timelines): `python $S/split_lines.py best/<p>.wav lines_<p>.json lines/`, where
  `lines_<p>.json` is a plain array `[{ "id", "text" }, ...]` of that paragraph's lines (a combined `{ "p1": [...] }`
  file fails with "string indices must be integers"); exit 2 = a line didn't match: try the paragraph's next-best take.
- Standalone audio: name the winners in order (`01_p1.wav`, `02_p2.wav`), then
  `node $S/polish.mjs best/ final/ --target linkedin|youtube|podcast --join final/voiceover.wav`.
  Audio going into explainer-video's `vo_mix.mjs` skips polish (vo_mix normalises the mix).

### 6. Deliver
Send the files. Report: voice and why (+2 alternatives), the ear table for the chosen takes (naturalness, pace, flags),
anything regenerated and why, the listen-for list (names, numbers, flagged words), provider, cost (Gemini free tier,
or about $0.014 per audio minute paid), licence/privacy note. Offer: another voice, slower or warmer read, another language.
