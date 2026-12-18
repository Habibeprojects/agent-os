---
name: cache-cleaner
description: >-
  Cleans only rebuildable caches across all of the user's folders (Next.js build cache, node_modules/.cache and .vite, Python
  __pycache__/.pytest_cache/.mypy_cache/.ruff_cache, .turbo, .parcel-cache, tsbuildinfo, npm/yarn debug logs, Thumbs.db,
  .DS_Store, %TEMP% entries older than 7 days and known build leftovers), never source, node_modules, .git, build outputs,
  venvs, Obsidian vaults or the "not important" folder. Project caches are held 3 days so any run can be undone; a daily
  scheduled task does it automatically for projects untouched 7+ days. Also reports what uses the disk. Use when the user
  says clean the cache / cash, free disk space, clean temp, junk files, auto cleaner, asks why the disk is full, or wants
  to undo a clean.
---

# cache-cleaner

## Rules that must hold

This skill deletes files. Every delete goes through `scripts/clean.mjs` with the exact commands below; nothing else.

- Never delete anything by hand (`rm`, `Remove-Item`, `del`) as part of a clean. The script holds project caches for 3 days so a run can be undone; a hand delete cannot be.
- Never pass `--delete` (skips the 3-day hold) or `--purge --all` (empties every hold now). Both remove the undo; use them only when the user asks for that exact thing in this session.
- Dry run first, every time. `--apply` only after the dry-run output has been checked (Step 2) and the user asked to clean.
- Never add targets (dist, build, .next, node_modules, package-manager caches) and never change `skip`, `mode`, `holdDays` or `temp` in `config.json` without the user asking. New targets cost a rebuild or a re-download, which is not "cache only"; the other fields are the safety net.
- Protected, never touched: source code, `node_modules` itself (only its `.cache`/`.vite` go), `.git`, build outputs (dist, build, out, .next apart from `.next/cache`, coverage), venvs, Obsidian vaults (any folder holding `.obsidian`), any folder you mark as do-not-touch (for example one named "not important"), AppData, OneDrive, home dot-folders such as `~/.claude`.
- The Recycle Bin is never emptied by this skill: The user does that.
- Never delete inside a project that has a live process, and never touch `C:/ProgramData/Package Cache` or `C:/Windows/Installer`. Both have gone wrong in hand cleans outside this skill: `node_modules` deleted under a running `next start` takes that site down until reinstall, and a cleared Package Cache can break installers and updates. The check is in "Beyond cache" below.

## Pick the path

- "Why is the disk full?", "how much can I free?" → **Report only**. No `--apply`.
- "Clean the cache / cash", "free disk space", "clean temp", "junk files" → **Clean**.
- "Undo the clean", "something broke after cleaning" → **Undo**.
- Asked for more space than caches give (node_modules, .next, build folders, system folders) → **Beyond cache**.
- Scheduled task, config fields, exactly what is skipped → [references/how-it-works.md](references/how-it-works.md).

## Clean

Copy and tick:
- [ ] 1. Dry run: `node "$HOME/.claude/skills/cache-cleaner/scripts/clean.mjs"`
- [ ] 2. Check the dry-run output: every path under "biggest" is a project folder holding caches, and no listed kind or path falls in the protected list above. If anything protected appears, stop: do not apply, leave `config.json` alone, and show the user the line.
- [ ] 3. Tell the user the total and the biggest items in 2-3 lines.
- [ ] 4. Apply: `node "$HOME/.claude/skills/cache-cleaner/scripts/clean.mjs" --apply`
- [ ] 5. Verify: the output names a held run (`held 3 days (…, run <run-id>)`). Confirm it with `node "$HOME/.claude/skills/cache-cleaner/scripts/clean.mjs" --list`. If the run is missing from the list, stop and tell the user; do not apply again. Items reported as "skipped (in use or protected)" stay where they are: report them, never force them.
- [ ] 6. Report the freed space (`Get-PSDrive C` in the PowerShell tool) and the undo command: `node "$HOME/.claude/skills/cache-cleaner/scripts/clean.mjs" --restore <run-id>`.

`--apply` on its own cleans caches of any age, including active projects (they rebuild on the next run). For only caches untouched 7+ days, which is what the scheduled task does, use `--apply --min-age-days 7`.

## Report only

1. `node "$HOME/.claude/skills/cache-cleaner/scripts/clean.mjs" --report-big` (dry run, plus the biggest node_modules and build folders, which are never cleaned: The user decides on those).
2. For the whole drive: `node "$HOME/.claude/skills/cache-cleaner/scripts/space.mjs" --min-gb 0.5 --out report.json` (read-only; default root is the C drive; about 8 minutes for all of it).
3. Tell the user what is cache (cleanable here) and what is not (their call).

## Undo

1. `node "$HOME/.claude/skills/cache-cleaner/scripts/clean.mjs" --list` shows held runs and sizes.
2. `node "$HOME/.claude/skills/cache-cleaner/scripts/clean.mjs" --restore <run-id>` (no id: the latest run).
3. Read the result line. Items skipped because the original path exists again (the tool rebuilt it) or the held copy is gone are listed as skipped.

`%TEMP%` items are deleted at once, not held, so they cannot be restored. Held runs older than 3 days are purged at the next `--apply`.

## Beyond cache (only when the user asks for it in this session)

`clean.mjs` never removes node_modules, build outputs or system folders. When the user asks for them anyway, copy and tick:
- [ ] 1. Sizes first: `node "$HOME/.claude/skills/cache-cleaner/scripts/clean.mjs" --report-big`. Show the user the list and what each item costs to rebuild (reinstall, rebuild, re-download). Wait for their pick, by name.
- [ ] 2. List live processes, from Bash: `wmic process where "name='node.exe' or name='bun.exe' or name='python.exe' or name='pythonw.exe'" get ProcessId,CommandLine`
- [ ] 3. For each picked folder: if any command line or working folder points into that project, skip the folder and tell the user which process holds it (they stop it, or it stays). Do not stop the process yourself.
- [ ] 4. Delete only the picked, process-free folders, one at a time, and name each one in the report with its rebuild command (`npm install`, `pnpm install`, `bun install`).
- [ ] 5. Check again with step 2 that every dev server that was running still answers. If one fails, say so first in the report and give the reinstall command.

Never on this path, whatever the wording of the request: `C:/ProgramData/Package Cache`, `C:/Windows/Installer`, `C:/Windows/WinSxS` by hand (use `DISM /Online /Cleanup-Image /StartComponentCleanup`), `.git` folders, anything under "not important".

## Commands

| Command | Does |
|---|---|
| `clean.mjs` | dry run: what would go, sizes, biggest projects |
| `clean.mjs --apply` | clean now (manual: any age) |
| `clean.mjs --apply --min-age-days 7` | only caches untouched for 7+ days (what the scheduled run does) |
| `clean.mjs --report-big` | also lists the biggest node_modules / build folders (never cleaned) |
| `clean.mjs --list` / `--restore [run]` | held runs; undo one |
| `--roots "C:/a;C:/b"` | limit to some folders (temp is skipped then) |
| `--no-temp` | skip `%TEMP%` |
| `--json` / `--quiet` | machine-readable output / no output |
| `space.mjs [root] --min-gb 0.5 --out report.json` | read-only disk report: every folder of 0.5 GB or more |

All scripts live in `$HOME/.claude/skills/cache-cleaner/scripts/`; settings are in `config.json` next to this file.

## Needs

- Node.js 18 or later (zero dependencies): `winget install OpenJS.NodeJS.LTS`
- Windows PowerShell for `Get-PSDrive` and the scheduled-task cmdlets (built in).

## Tests

Test prompts and what a good result looks like: [evals/evals.md](evals/evals.md).
