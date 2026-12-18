# Pre-flight readiness, ask-first gate, and intake

## Contents
1. Ask-first pre-flight gate (before doing real work)
2. Checking tools, MCPs, and GPUs
3. Browser login and external-link gate
4. Local course folder intake (videos, SingleFile HTMLs, PDFs)
5. Config, dependencies, and environment notes

## 1. Ask-first pre-flight gate

Before launching a multi-hour scrape, transcription, or agent fan-out, inspect what the task needs and ask the user **once** for every missing prerequisite or preference. After they reply, commit to full autonomous execution ("use as much token needed") across every phase without stopping mid-way.

Check and ask about these four things upfront:

1. **Missing tools or MCPs:** Run the environment check (section 2). If `ffmpeg`, `yt-dlp`, `pdftotext`, GPU Whisper (`mlx-whisper` / `faster-whisper`), `graphifyy`, or Browser / Chrome DevTools MCP is missing or needs enabling, list what is missing with its install/enable step and ask the user before installing anything new.
2. **Platform authentication (live URLs):** Open the target course URL in the Browser pane / `browser` subagent / `agent-browser` / Chrome DevTools MCP. If it redirects to `/login` or `/about`, or if a video host (Loom, Drive, Vimeo) or linked doc requires sign-in, pause, bring up the login page, tell the user exactly which account/platform to log into, and wait for `"done"` / `"continue"`. Never enter passwords, create accounts, join paid tiers, or bypass paywalls.
3. **External links inside lessons:** When lessons link to Google Docs, Sheets, Slides, Notion, or Figma templates, ask whether to keep them as references or inspect/export accessible links (and pause for Google sign-in if private).
4. **Scope and outputs (ask once):**
   - Full course vs specific module/question?
   - Write a 4-week personal adaptation plan (`plan.json`) using the user's profile?
   - Run Reader-Fit Verdict mode (`verdict.json`, Route E)?
   - Export linked notes to Obsidian vault and run incremental Graphify update?
   - Where to save the `_digest` project directory?

## 2. Checking tools, MCPs, and GPUs

Run a fast diagnostic check on the host before choosing the pipeline route:

- **Mac (Apple Silicon M-series):** Check `uname -m` (`arm64`), `ffmpeg`, `ffprobe`, `pdftotext`, `uv`. Fast GPU transcription uses `uv run --with mlx-whisper` (`mlx-community/whisper-large-v3-turbo`, ~40-46x real-time with model loaded once in memory). Graphify runs via `uvx --from graphifyy python`.
- **Windows / Linux:** Check `ffmpeg`, `ffprobe`, `yt-dlp`, `faster-whisper` (CUDA GPU or CPU), and `python -m graphify`.
- **Browser / MCP:** Prefer built-in Browser pane / `browser` subagent, `agent-browser`, or connected Chrome extension (`list_connected_browsers`) when scraping signed-in sessions.

## 3. Browser actions for live courses

For Skool, Kajabi, Teachable, Circle, Thinkific, YouTube playlists, or Drive folders:
1. Check session auth in the browser first (`references/01-scrape-skool.md` for Skool's 3-script pane flow).
2. Report the open vs locked split and total lesson count before scraping all lesson bodies.
3. For Loom / Drive / Vimeo / Mux videos inside scraped lessons, check if transcripts can be fetched via browser/caption endpoints (`_external/NNN.vtt`), downloaded locally for `transcribe_local.py`, or flagged honestly as missing so the user can supply/authorize them.

## 4. Local course folder intake

When the user points to an existing local course directory (`.mp4`/`.mkv`/`.mov`/`.mp3`, SingleFile `.html` Skool exports, `.pdf`, `.txt`, `.pagefly`, `.zip`):

1. Run `scripts/local_intake.py --source <COURSE_DIR> --project <P> --slug <slug> --title "<Title>"`.
   - Walks module/section subfolders in natural numeric + chronological order.
   - MD5-deduplicates identical video files (transcribed once, copied to duplicate lesson slots).
   - Pairs each video with its matching `.html` / `.txt` file, extracts clean lesson/post bodies + comments + resource URLs (automatically redacting any leaked third-party passwords/usernames), and extracts `.pdf` handbooks with `pdftotext` (while keeping large standalone bonus books separate).
   - Writes `raw_plan.json` and `_payload.json`.
2. Run `prep_lessons.py --project <P>`.
3. Run `scripts/transcribe_local.py --project <P>` (uses `mlx-whisper` on Apple Silicon GPU or `faster-whisper` elsewhere; writes atomic `_external/NNN.vtt` files and is 100% resumable).
4. Continue straight into `fetch_captions.py`, `make_agent_inputs.py`, Gate 1 `source_ledger.py`, and parallel Tier 1 / Tier 2 agents.

## 5. Config, dependencies, and environment notes

- **Paths (expand `$HOME` in `course.config.json`):**
  - `VAULT`: `<your Obsidian vault>` (`30 Resources` for course notes, `10 Projects` for plans)
  - `PROFILE`: your own profile or playbook file, if you keep one
  - `YTDLP_PY`: the Python interpreter that has yt-dlp (Git Bash: `env -u PYTHONPATH "$PY"` if needed)
- **Packages:** `python3` (stdlib for most scripts), `ffmpeg`/`ffprobe` + `pdftotext` (poppler), `uv` + `mlx-whisper` (macOS Apple Silicon GPU) or `faster-whisper` (Windows/Linux), `yt-dlp` (YouTube captions), `graphifyy` (`uvx --from graphifyy python` on Mac, `py -m graphify` on Windows), `course-script-builder` sibling skill (`scripts/source_ledger.py`), and Browser pane / `browser` subagent / Chrome DevTools MCP.
- **Guardrails:** On Windows/Mac with `dcg`, avoid `rm -rf`, `find -delete`, and inline `python -` heredocs (write `.py` files and overwrite cleanly). Quote paths with spaces when passing `--project`.

