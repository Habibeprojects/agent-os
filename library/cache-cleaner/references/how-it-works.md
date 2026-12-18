# How cache-cleaner works

Background for `scripts/clean.mjs` and `config.json`. The rules and exact commands are in SKILL.md; this file explains what sits behind them.

## Contents
- What it removes
- What it never touches
- Hold, purge and undo
- Age rules
- Scheduled task
- config.json fields

## What it removes

Only names listed in `config.json` `targets`, found by walking the roots (default: the home folder).

- Folders, wherever found: `__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.turbo`, `.parcel-cache`, `.sass-cache`.
- Cache subfolders only: `node_modules/.cache`, `node_modules/.vite`, `.next/cache`, `.angular/cache`.
- Files: `Thumbs.db`, `ehthumbs.db`, `.DS_Store`, `.eslintcache`, `.stylelintcache`.
- File patterns: `npm-debug.log*`, `yarn-debug.log*` / `yarn-error.log*`, `pnpm-debug.log*`, `lerna-debug.log*`, `*.tsbuildinfo`.
- `%TEMP%`: top-level entries whose newest file is 7+ days old (the `claude` folder itself is kept); `wa-*` and `HeadlessChrome<n>` leftovers from the user's own tools after 1 day; old Claude Code session folders `%TEMP%/claude/<project>/<session>` idle 7+ days (a live session keeps touching its folder).

## What it never touches

- Folder names skipped anywhere: AppData, Application Data, Local Settings, OneDrive, scoop, go, venv, .venv, env, site-packages, not important, Obsidian Vault, $RECYCLE.BIN, System Volume Information.
- Paths skipped: `~/.claude`, `~/.hermes`, `~/.cache`, `~/.cargo`, `~/.conda`, `~/.m2`, `~/.gradle`, `~/.docker`, `~/.vscode`, `~/.cursor`, `~/.windsurf`, `~/node_modules`, and every dot-folder directly in the home folder (tool configs and global caches).
- Never descended into: `.git`, `.venv`, `venv`, `bower_components`, `vendor`, `Pods`, plus `node_modules`, `.next` and `.angular` (only their listed cache subfolder goes).
- Any folder that contains `.obsidian` (an Obsidian vault).
- Junctions and symlinks: never followed, never removed.
- Files in use: skipped and reported as "skipped (in use or protected)".
- Report-only (sized by `--report-big`, never cleaned): `node_modules`, `dist`, `build`, `out`, `.next`, `coverage`.

## Hold, purge and undo

- `mode: "hold"`: project caches are moved (a rename on the same drive, so instant) to `~/.claude/cache-cleaner/hold/<run-id>/`, with a `manifest.json` of where each item came from.
- Holds older than `holdDays` (3) are purged automatically at the end of every `--apply`, or by `--purge`.
- `%TEMP%` items use `temp.mode: "delete"`: removed at once, not held, not restorable.
- `--restore [run-id]` moves items back. It skips an item when its original path exists again or the held copy is missing, and deletes the hold folder only if nothing was skipped.
- Log: `~/.claude/cache-cleaner/logs/<YYYY-MM>.log` (one line per clean, purge and restore).

## Age rules

- Manual `--apply`: any age (minimum 0 days).
- `--min-age-days N`: only items whose newest file is at least N days old.
- `--scheduled`: uses `scheduledMinAgeDays` (7) and writes to the log only, so active projects keep their caches.
- `%TEMP%` entries always use their own ages above, whatever the flags.

## Scheduled task

- Name **Cache Cleaner (Claude)**: daily at 13:00, runs at the next start if the PC was off, one-hour limit, no console window. The action runs `scripts/run-hidden.vbs`, which calls `node clean.mjs --apply --scheduled`.
- Registering, changing or removing it is persistent configuration: only when the user asks.
- Re-register (for example after moving the skill): run the cmdlets inside `scripts/install-schedule.ps1` directly in PowerShell. The dcg hook blocks `powershell -File`.
- Run it now: `Start-ScheduledTask -TaskName 'Cache Cleaner (Claude)'`
- Remove it: `Unregister-ScheduledTask -TaskName 'Cache Cleaner (Claude)' -Confirm:$false`

## config.json fields

| Field | Value now | Meaning |
|---|---|---|
| `roots` | `["~"]` | folders walked recursively |
| `mode` | `hold` | `hold` moves targets for `holdDays`; `delete` removes them at once |
| `holdDays` | 3 | days a held run is kept for undo |
| `scheduledMinAgeDays` | 7 | minimum cache age for the scheduled run |
| `dataDir` | `~/.claude/cache-cleaner` | holds and logs |
| `targets` | see "What it removes" | the only things ever removed |
| `skip` | see "What it never touches" | names, paths, home dot-folders, no-descend list |
| `reportOnly` | node_modules, dist, build, out, .next, coverage | sized, never cleaned |
| `temp` | enabled, delete, 7 days | `%TEMP%` rules, `always` patterns, `keep`, `sessionRoots` |

`mode`, `holdDays`, `skip`, `temp` and `targets` change only when the user asks (see SKILL.md).
