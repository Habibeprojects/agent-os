# Phase 2: transcripts

## Route by video host

`fetch_captions.py` tries, per lesson: YouTube captions (yt-dlp) -> an external transcript file in `<project>/_external/` ->
the lesson body when the lesson has no video and 200+ characters of text. Everything else is recorded as MISSING with the file
name to supply. Nothing is dropped silently.

| Host | Route | Notes |
|---|---|---|
| YouTube | automatic (yt-dlp, captions only, no video) | manual subtitles first, then auto captions; add `--cookies-from-browser chrome` if YouTube answers "confirm you're not a bot" |
| Loom | get a transcript file, save as `_external/NNN.vtt` (NNN = lesson number) | Loom shows a transcript on the share page; `python_exporter/transcript_download.py` / `loom_download.py` fetch the WebVTT track or JSON transcription. Untested inside this skill: check the output is real text before analysing |
| Google Drive | the recipe in memory `drive-video-transcripts` (signed-in tab, SAPISIDHASH, `timedTextBaseUrl`), export to `.vtt`/`.txt` | copy out with the clipboard-button trick |
| Skool-hosted (Mux) | no captions are published: `skool_course_export.py --transcripts --whisper` (local faster-whisper) writes a `.vtt` -> `_external/` | slower; the Mux path was written without a live sample, expect to adjust |
| Vimeo/Wistia/other | ask the user for the caption file, or run Whisper on the audio | any `.vtt` / `.srt` / `.txt` works |
| Text-only lesson | automatic when no video and a written body of 200+ characters | flagged NO TIMESTAMPS |

External files: `.vtt` and `.srt` keep their timestamps; `.txt` has none, so the lesson is flagged `NO TIMESTAMPS` and analysts
use `0:00:00` (watch segments for it will be vague, which is honest). Re-run `fetch_captions.py` after adding files; it is
resumable and only converts what is new.

## Interpreter

Install with `python -m pip install yt-dlp` in any Python. If yt-dlp lives in a separate virtual environment, point `$YTDLP_PY` (SKILL.md) at that interpreter and, if an injected `PYTHONPATH` interferes,
run as `env -u PYTHONPATH <python> ...` in Git Bash (in PowerShell: `Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue`, and
`$env:PYTHONIOENCODING='utf-8'`). Lesson text contains emoji and currency symbols; the
scripts reconfigure stdout to UTF-8 themselves, but set `PYTHONIOENCODING=utf-8` for other tools.

## Run and check

```
fetch_captions.py --project DIR            # 3 workers; ~5 min for 91 videos
```
Read its closing lines: transcripts N/N, total words, words per minute (roughly 130-220 for speech; far below means truncated
captions), counts by source, and every MISSING lesson. Fix or record gaps before analysing: a lesson without a transcript stays out
of the analysis but appears in the guide's coverage table as NOT ANALYSED with the reason, and in the Gate 1 ledger as skipped.
Tell the user which lessons are missing and how to unblock them.

## What auto-captions look like

No punctuation, no speaker labels, mangled proper nouns and tool names ("Renault reach" for "Reno Reach"), numbers sometimes
spelled and sometimes digits, occasional gaps of a few minutes (a caption cut-off), and unrelated B-roll passages. Analysts tag
`[verify spelling]` / `[unclear caption]`; keep those tags all the way to the guide. Do not "fix" a name by guessing.

## Agent inputs

`make_agent_inputs.py` writes `agent_input/NNN.txt`: one stamped paragraph per ~60 s, with the lesson description on top (chapter
timestamps in podcast descriptions often anchor timestamps). It also writes `lesson_index.json` and `groups.json` (groups of
lessons inside one course, ~52k words each; lessons without a transcript are left out, so lesson numbers in a group can have gaps).
Two traps:
- The `words` figure must count only the plain transcript block, not the timestamped copy beneath it (the scripts do; if you write
  your own counter, do the same or every figure doubles).
- A group over ~1.25x the target is flagged. Split it by editing `groups.json` (new ids continue the sequence), then re-run
  `init_project.py --briefs` so the lesson-to-file map in the synthesis brief stays right.
