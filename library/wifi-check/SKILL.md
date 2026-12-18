---
name: wifi-check
description: Measures and diagnoses whatever network a Mac is on (home router, office, cafe, hotel, phone hotspot) with one read-only script - speed, band, channel, width, signal, neighbours on the same channel, delay under load - names what is slowing it down, and walks through router or Mac fixes one at a time with a backup first, old and new values, a yes before each change and a speed test after each. Use when the user says the Wi-Fi or internet is slow, asks for a speed test, asks which channel or band they are on, wants router settings checked or tuned, joins a new network and wants it checked, or wants speed before and after a change.
---

# Wi-Fi check

## Rules that must hold

- The script only reads. Any change to a router or to the Mac's network settings needs, in this order: a settings backup, the old and new value shown, the user's yes for that one change, then a new speed test. One change at a time.
- Never type a router password, Wi-Fi password or sign-in page details. The user types them in the browser pane; stop and wait for "continue".
- Only tune a router the user manages. On a cafe, hotel, office or client network, change nothing on their equipment: the fixes are on the Mac side only.
- A speed test moves several hundred MB (about 620 MB on a 170 Mbps line). On a phone hotspot or metered line, run with `--no-speed` unless the user says to spend the data.
- Run the script in the user's terminal (`run_in_terminal`), not the sandboxed Bash tool: the sandbox hides the Wi-Fi state and blocks the speed test.

## Steps

Copy and tick:
- [ ] 1. Measure: `bash "$HOME/.claude/skills/wifi-check/scripts/wifi-check.sh" <label>` (label like `home-before`, `cafe`). Read the printed summary; open the file at `REPORT_PATH` for detail.
- [ ] 2. If it prints `NOT CONNECTED`, `SIGN-IN` or `NOT-WIFI`, fix that first (join, sign in, or note the VPN or cable) and go back to step 1.
- [ ] 3. Turn the flags into causes with [references/reading-the-report.md](references/reading-the-report.md). Say plainly when the Wi-Fi is fine and the internet plan is the cap: ask for the plan speed if it is unknown.
- [ ] 4. Pick the path:
      - the user manages the router → step 5.
      - Someone else's network, or a hotspot → give the Mac-side options from the reference file, then step 8.
- [ ] 5. Open `http://<gateway>` in the browser pane, the user signs in. Export the router's settings backup before anything else and note where the file is. No backup option found → write down every current value you may change and tell the user that is the only backup.
- [ ] 6. List the proposed fixes as a table: setting · old value · new value · why · risk. Biggest expected gain first.
- [ ] 7. For each fix: get the yes, change that one setting, wait for the Wi-Fi to come back, run step 1 with a label like `after-channel-149`. Worse or no better → put the old value back and say so. Go back to step 7 for the next fix.
- [ ] 8. Finish with a before and after table from `history.csv` (path printed as `HISTORY_PATH`): download, upload, delay under load, channel and width. List what was changed, what was put back, and what is left.

Finish only when the last measurement is on the settings that are staying.

## Script

`scripts/wifi-check.sh [label] [output-folder] [--no-speed]`

- Output folder defaults to `$WIFI_CHECK_DIR`, else `~/wifi-check`. Each run writes `report-<time>-<label>.txt` and adds a line to `history.csv`, so runs on different networks and days can be compared.
- Exit 0 = report written, 1 = cannot write the folder, 2 = not connected.
- macOS hides the network name from scripts, so runs are told apart by label and gateway address. Use clear labels.
- The overlap count is an estimate from the Mac's scan (main channel numbers), not a spectrum analysis.

## Needs

- macOS 12 or newer (built-in `networkQuality`, `system_profiler`, `networksetup`, `ping`, `dig`, `curl`). No installs.
- The Claude browser pane for router pages. Windows and Linux are not covered.

## Tests

Test prompts and what a good result looks like: [evals/prompts.md](evals/prompts.md).
