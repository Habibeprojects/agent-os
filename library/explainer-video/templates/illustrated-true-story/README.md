# Template: illustrated true story

Copy into a studio project made with `bash tools/new_project.sh "<name>"`, then follow the steps in
[../../references/formats/illustrated-true-story.md](../../references/formats/illustrated-true-story.md).

| File | What it is |
|---|---|
| film/index.html | The film page (strict: do not edit per film; everything per film goes in beats.js) |
| film/beats.example.js | Copy to film/beats.js: FILM title/header + one entry per beat (clip, diagram, path, counter examples) |
| film/render.mjs | Frame renderer (`stills` / `frames`); finds the newest installed headless Chromium |
| film/make.sh | Frames + narration -> ../out/<name>.mp4 with an explicit length |
| film/linkedin_copy.sh | ~3 MB 720p upload copy for LinkedIn |
| scripts/transcribe_words.py | Narration -> word times (faster-whisper small.en) |
| scripts/beats_from_words.py | Word times + beats.txt -> each beat's dur and each line's `at` |
| flow-prompts.md | Style-test, keyframe and clip prompts that worked |

Project folders the template expects: `assets/flow/keys/` (stills), `assets/flow/video/` (clips),
`assets/voice/narration.mp3` (+ `narration.words.tsv`), `out/`.

Needs: Node 18+ with Playwright, ffmpeg, python3; faster-whisper for word times; the flow MCP for art and clips.
In the studio all of these come from `tools/env.sh`. Renders and edge-tts run from the terminal panel (sandbox).

Quick order:
```bash
cp -R "<library>/explainer-video/templates/illustrated-true-story/film" .
cp film/beats.example.js film/beats.js
HF_HUB_OFFLINE=1 "$STUDIO_PYTHON" -I scripts/transcribe_words.py assets/voice/narration.mp3 > assets/voice/narration.words.tsv
python3 scripts/beats_from_words.py assets/voice/narration.words.tsv assets/voice/beats.txt
node film/render.mjs stills 2,10,20,30,40,50
zsh film/make.sh "<name> v1.mp4"
```
