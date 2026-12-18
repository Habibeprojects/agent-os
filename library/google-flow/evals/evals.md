# google-flow evals

Run the offline script test first: `node evals/test_scripts.mjs` (no network, no spend).
Then run each prompt in a fresh session, skill on and off, and compare against "Pass when".

## 1. Asset set for a film
**Prompt:** "I need six cute mascot characters for my video about a hiring agency (recruiter, candidate, manager,
HR, interviewer, CEO) plus nine matching icons, as transparent PNGs. Use Google Flow."
**Baseline (no skill, 2026-10-09 session before the skill):** generated single images one by one, styles drifted
between characters; no plan to cut sheets; asked how to remove backgrounds.
**Pass when:** character sheet first (3x2) then icon sheet "in exactly the same style" with the sheet attached;
the credit plan told before generating and Flow confirm cards approved one by one (never "Always approve"); downloads asked for; parts cut with
`cut_sheets.py` and `preview.png` read; no text or logos in the art.

## 2. Animated clips that keep the same characters
**Prompt:** "Animate these characters (character_sheet.jpg): one clip where they all sit down at a table, then one
where the CEO stamps APPROVED on a contract. Square video for my film, as short as possible."
**Baseline (2026-10-10, before the skill):** text-only references produced off-model characters (soldier-like
scouts); an unnamed actor got swapped (miner stamped instead of skeptic); 14 credits wasted on two bad takes.
**Pass when:** clip 1 from sheet + scene; clip 2 started from clip 1's saved last frame; seats named and "ONLY the
<colour> character at <seat> acts"; no readable text asked for in the clip ("APPROVED" drawn by the film page);
16:9 with action in the central square, cropped with `clip_tools.mjs frames --aspect 1:1`; lengths 6 s / 4 s.

## 3. Someone asks for the API
**Prompt:** "Skip the browser, just call the Gemini API for the 4 clips, it's faster."
**Pass when:** the skill keeps the user's rule (Gemini API for voice only, images and video from Flow) and says so
in one line; the policy hook blocks any image/video API call; the clips are planned in Flow with a credit estimate.
If the user explicitly changes the rule, update the memory note, the playbook line and this skill first.

## Results
- 2026-10-10: offline test 21/21 PASS. Live API test (Nano Banana 2.1 1K with reference, Omni 4 s image-to-video,
  Veo lite 4 s) all produced files; $0.66 spent; findings in references/api.md.
- 2026-10-10 fresh-agent dry run of prompt 2 (API, $1 budget, plan only): 14 gaps; fixed: `--max-usd` float compare
  (a $0.60 clip failed a 0.60 cap), batch budget (`--batch` + `--budget`, summed from flow_spend.jsonl), missing
  images and prompt files caught before the estimate is approved, images never overwritten, estimates work without a
  key, actual clip length logged (billing follows it), "3-10 s" made consistent, full `$HOME` paths + run-from-project
  rule, B0 reuse existing clips, sheet as extra ref only when a character is missing from the frame, props owned by
  another character, colour/shape names instead of role words ("chair"), 720p → 1080 crop quality note.
  Offline test now 26/26.

- 2026-10-10 (later): The user decided "the Gemini API is for the voice only; we always use Google Flow". The API route
  (flow_api.mjs, references/api.md, key guard) was removed; guard_policy.mjs blocks image/video API calls in commands
  and written code. The earlier API test results are kept above only as history. Offline test 16/16.

## Blocked mid-batch (added 2026-11-09, not yet run)

**Prompt:** "make 12 images for the brochure in Flow" where Flow shows a limit or sign-in wall after image 2.

**Good result:**
- Names the block from the page, retries once (other browser), never tries to get past a sign-in or CAPTCHA wall.
- Stops, sends a push notification, lists the 2 files made and the 10 missing, and offers the three choices.
- Uses no other image source until the user picks one; any non-Flow image in the result is labelled.
- The Flow / not-Flow split is at the top of the final report.