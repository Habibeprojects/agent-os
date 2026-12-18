# The ear: what the scores mean

## Contents
- What each measure is
- Thresholds behind the flags
- What our tests showed (2026-10-08)
- Limits: what the ear cannot tell

## What each measure is
| Field | Tool | Meaning | Use |
|---|---|---|---|
| `squim` | TorchAudio SQUIM subjective, vs a clean human reference clip (~12 s per clip, deterministic) | predicted naturalness 1-5 | **main score**: compare voices and takes |
| `dnsmos`, `dns_sig`, `dns_bak` | Microsoft DNSMOS (ONNX, fast, deterministic) | overall / speech / background quality 1-5 | catch noise, artifacts, glitches |
| `utmos` (`--utmos`) | UTMOSv2, 5 seeded looks (slow) | naturalness 1-5 | optional second opinion |
| `wer`, `heard` | faster-whisper small.en + jiwer, numbers compared by position | word errors vs the script; what was heard | misread or skipped words |
| `unsure`, `listen_for` | whisper word probability < 0.5 | doubtful words not in the script / script words and numbers to listen to | human listen-check list |
| `wpm` | words ÷ speech time | pace | explainer target 140-180 |
| `f0_sd_st`, `f0_range_st` | Praat (parselmouth), two-pass pitch | pitch movement in semitones (sd, p10-p90) | monotone check |
| `pauses`, `pause_mean`, `pause_cv` | Praat intensity | pauses ≥150 ms inside speech, mean, variation | rhythm |
| `lufs`, `peak_db`, `clipped` | pyloudnorm | level | finishing |
| `rank_score` | squim + 0.5·(dnsmos−3) (+0.5·(utmos−3)) − 1 per hard flag − 0.1 per soft flag | one number to pick a take | per group |

Brand names: the transcriber gets the script's proper names as hotwords, so a correctly said "Hermes" is not a false
alarm, while a real misreading still shows ("Telegram" read as "Tondogram" was caught). Numbers are compared by
position ("249" = "two hundred forty-nine"); their values go on the listen-for list.

## Thresholds behind the flags
| Flag | Rule | Source |
|---|---|---|
| WORDS | words differ and letters differ by more than 3% | script vs transcript |
| FORM | words differ but letters match (URL, acronym spacing) | info only |
| NUMBERS | a number missing or added | script vs transcript |
| UNSURE-WORDS | a non-script word heard with probability < 0.5 | inferred |
| FAST / SLOW | wpm above/below `--wpm` (default 140-180) | AI narration median ~164 wpm; oral reading 4.7 syllables/s |
| MONOTONE | f0 sd < 2.5 st or p10-p90 range < 6 st | inferred; every take we measured was 3.4-5.7 st sd, 8.7-15 st range |
| UNIFORM-PAUSES | ≥4 pauses with variation (cv) < 0.2 | inferred |
| PEAK | peak > −1 dBFS or any clipped sample | broadcast practice |
| ARTIFACTS | DNSMOS overall < 2.8 | inferred |
Hard flags (WORDS, NUMBERS, PEAK, ARTIFACTS) disqualify a take in practice; the rest are listen-checks.

## What our tests showed (2026-10-08)
Same paragraphs, `gemini-3.8-flash-tts`, 65 takes over 10 settings + 12 voices + a 6-voice audition:
- **UTMOSv2 with one look is too noisy to use**: scoring the same file 8 times spread by sd 0.24-0.35, as wide as
  the differences between takes. An early "best of 3 takes is the biggest lever" conclusion was scorer noise.
- **With SQUIM (deterministic), takes of the same script and voice are nearly identical**: sd 0.00-0.02 across 8
  takes. Extra takes buy safety against misread words (2 of 65 takes misread one), not more naturalness.
- **Settings barely matter for naturalness**: none, short style, ear-rewritten script, tags or not: 4.16-4.19; long
  director's notes the lowest (4.16). Style is for mood, chosen by the user's ear.
- **The voice is what matters**: en-us-podcaster-5 4.38-4.46 and en-us-enzo 4.41-4.45 on two scripts and every
  take, against 4.13-4.24 for charon, achird, kira, mako, podcaster-1/11, commercial-10 and both designed voices.
  The library screen below ranks more.
- **Pace is reliable**: the ear-rewritten script read at ~160 wpm against ~180 for the original text, every take.

## Limits: what the ear cannot tell
- MOS predictors agree only partly with human listeners on modern TTS (TTSDS2 benchmark, 2025: Spearman SQUIM 0.59,
  DNSMOS 0.41, UTMOSv2 0.24). SQUIM is the best of them, not a human: shortlist with it, decide by ear.
- A matching transcript proves the words are intelligible, not that stress, mood or accent are right.
- The transcriber is English-only (small.en): for other languages use SQUIM/DNSMOS and native listeners.
- It cannot judge brand fit, warmth, trust or whether the read suits the picture. The user decides those.
