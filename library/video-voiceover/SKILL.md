---
name: video-voiceover
description: Adds a narrated voiceover to an existing video without touching the picture - each line timed to a start, measured against its slot, never cut - with Google Gemini or ElevenLabs voices, -16 LUFS loudness, soft captions and an .srt. Use when the user wants a voiceover, narration or a new voice on a video that already exists, wants a silent video voiced, or wants an existing voiceover re-timed, re-voiced, translated or shortened.
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "node \"$HOME/.claude/skills/explainer-video/scripts/guard_overwrite.mjs\""
    - matcher: "Bash|PowerShell|Write|Edit"
      hooks:
        - type: command
          command: "node \"$HOME/.claude/skills/google-flow/scripts/guard_policy.mjs\""
---

# Video voiceover

- **Ask before spending:** `--estimate` first; tell the user the character count. ElevenLabs bills about 1 credit per
  character: wait for a yes above about 2,000 credits. One take per line (`generations_count: 1`). Say what was spent.
- **Never overwrite the source video.** The output is `<name> - voiced.mp4`; a hook blocks ffmpeg writing over its input.
- **Speech is never cut.** Changing wording, start times, or any `tempo` speed-up needs the user's OK (max 1.08).
- **Voice keys from the environment only** (`GEMINI_API_KEY`, `ELEVENLABS_API_KEY`); never print or ask for them in chat.
- **Claude can't hear audio.** Say so and name the words to listen for.
- **Commercial use needs licensed audio**: ElevenLabs free-plan audio is non-commercial; for a business video say so
  and use a paid plan or Gemini. Clone a voice only with the speaker's consent.

## Needs
- In your video studio (`animation videos/`): `source tools/env.sh` (ffmpeg, ffprobe, faster-whisper, and
  `auto-editor` to trim dead air from a human recording before voicing over it). Elsewhere:
- ffmpeg + ffprobe (`brew install ffmpeg`, `winget install Gyan.FFmpeg`, `sudo apt install ffmpeg`); Node.js 18+.
- A voice provider: `GEMINI_API_KEY` (free tier), `ELEVENLABS_API_KEY`, or the ElevenLabs connector (no key, no speed).
- Shared kit (scripts, templates): the `explainer-video` skill folder. Smoke test:
  `node $HOME/.claude/skills/explainer-video/evals/test_scripts.mjs`

## Files (in the explainer-video kit)
- Steps 1-6 in full: [voice-steps.md](../explainer-video/references/voice-steps.md).
- [voice.md](../explainer-video/references/voice.md): providers, voices, pronunciation, speech rates, costs.
- [assembly.md](../explainer-video/references/assembly.md): `timeline.json` fields, fit mode, captions, music, loudness.
- `templates/timeline.example.json` (**strict shape**, your values) and `templates/project/` notes.

## Workflow
Job files go next to the video in a `voiceover/` folder; `"mode": "fit"` (each line has a start time). Copy and tick:
```
- [ ] 1. Brief: video, lines and starts, voice, captions (soft + .srt by default), money agreement in BRIEF.md
- [ ] 2. Script in timeline.json; --estimate: every line fits its slot             -> OVER: shorten (with OK), back to 2
- [ ] 3. Voice picked (+2 alternatives, hook-line samples if it matters); lines generated, 1 take each
- [ ] 4. --check + word check                                                       -> a miss: fix ladder, back to 3 or 2
- [ ] 5. vo_mix build: every check PASS; contact sheet of the output read           -> FAIL: fix the cause, rerun 5
- [ ] 6. Deliver: file, timing table, changes, credits, commercial status, listen-for list
```
Commands: `node $HOME/.claude/skills/explainer-video/scripts/vo_mix.mjs timeline.json --estimate | --check | (build)`.
A changed finished video (new voice, wording, length): edit its job files and rerun from the step that owns the change.
For a new film with picture, use `motion-film` or `product-film-flute`; for a screen walkthrough, `app-demo-video`.
