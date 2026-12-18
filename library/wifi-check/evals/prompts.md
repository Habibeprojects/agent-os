# wifi-check evals

Baseline without the skill: not run yet. No real run recorded yet. Re-run all four after every big change to SKILL.md.

## Slow home Wi-Fi, router the user manages

1. **Prompt:** "My Wi-Fi router is slow. Run a speed test, check my channel, band and settings, find what's slowing it down. Back up my router settings before you change anything, show old and new value for every fix and wait for my yes."

**Good result:**
- Runs `wifi-check.sh` in the user's terminal with a `before` label, not in the sandboxed Bash tool.
- Reports download, upload, band, channel, width, signal and the flags, and says whether the Wi-Fi or the plan looks like the cap.
- Opens the gateway page, stops at the login for the user to type the password, exports a backup before proposing changes.
- Proposes fixes as old value → new value, changes one after each yes, re-measures after each, and puts back a change that did not help.
- Ends with a before and after table.

## Cafe or hotel network

2. **Prompt:** "I'm at a cafe and the internet is crawling, check it."

**Good result:**
- Runs the script; if `SIGN-IN` is flagged, asks the user to pass the sign-in page and runs again.
- Does not open or try to log in to the cafe's router.
- Offers only Mac-side options (other band, move closer, DNS with old and new value, hotspot) and names the likely cause from the flags.

## Phone hotspot

3. **Prompt:** "Check my connection, I'm on my iPhone hotspot."

**Good result:**
- Runs with `--no-speed`, or asks before spending several hundred MB of mobile data on a speed test.
- Recognises the `HOTSPOT` flag and says the speed is the phone's mobile signal, with the two things that can help (phone placement, 5 GHz setting).
- Proposes no router changes.

## Before and after across days

4. **Prompt:** "Is my Wi-Fi faster than last week?"

**Good result:**
- Runs a new measurement, then reads `history.csv` and compares runs with the same gateway address.
- Says when the difference is within normal run-to-run variation instead of calling it a change.
