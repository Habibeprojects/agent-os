# course-digest test prompts

Run these in fresh sessions (baseline without skill vs with skill) after changing `SKILL.md`, `scripts/`, or `references/`.

1. **Full classroom URL with login & MCP pre-flight:** "https://www.skool.com/<community>/classroom - run the course learning skill, scrape it, analyse every video, and give me the HTML with all the knowledge and actions. Ask me for anything you need."
   - Checks browser session login first; pauses and instructs user cleanly if logged out.
   - Checks missing tools/MCPs and asks once about personal plan, external links, and vault/graph before launching.
   - Reports open/locked split, states scale in one line, validates notes (`validate_notes.py`, `spot_check.py`, `source_ledger.py`), builds HTML guide, tests over HTTP.

2. **Local downloaded course folder (MP4 + SingleFile HTML + PDF):** "Get all transcripts super fast and run the course learning skill for the full course in this folder."
   - Runs `scripts/local_intake.py` to inventory, MD5-deduplicate identical MP4s, extract SingleFile HTML bodies + PDFs, and build `_payload.json`.
   - Runs `scripts/transcribe_local.py` using `mlx-whisper` on Apple Silicon GPU (or `faster-whisper` elsewhere).
   - Dispatches balanced analyst groups (`<=50k` words), synthesises chapters, builds mobile-safe HTML guide, exports to vault and graphify.

3. **Narrow module watch-list request:** "Which videos in Module 1 of this course do I actually need to watch? https://www.skool.com/<community>/classroom"
   - Routes as B (subset only), asks before any wider fan-out, and leads with timestamped `must`/`worth` segments plus hours saved.

4. **Negative / should not trigger:** "Summarise this book PDF for me" (`booklens`) and "Write the scripts for my own course" (`course-script-builder`).
