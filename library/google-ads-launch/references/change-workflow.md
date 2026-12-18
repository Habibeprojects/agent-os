# Change workflow for live accounts

Adapted from jdrhyne/agent-skills (`google-ads/references/mutation-workflow.md`) for browser work in the Google Ads UI. Applies to every change on a live account: budgets, bids, status, keywords, ads, assets, tracking, settings. It does not apply to reading, audits or forecasts.

## Contents
- Stop conditions
- Preview (show before asking)
- Batches
- Doing the change in the browser
- Readback and report

## Stop conditions
Do not change anything when one of these is missing or unclear:
- The account (name and the last 4 digits of the customer ID) and the exact campaigns, ad groups or assets.
- The current values, read just before the preview.
- The new values, from the owner's words or the approved plan.
- the owner's yes to this exact preview.
- A way to read the value back after saving.
- For a pause: the impressions and clicks (last 7–14 days) of every ad or keyword it would pause. Pausing the one that carries the traffic to make room for an untested one is a stop; pause the weakest instead.
- For ad status changes: the list of automated rules that touch the same ads, and the hours they run.
Never widen a change beyond the entities named.

## Preview (show before asking)
One table: entity · field · before → after · effective when · rollback. Under it: the money effect per day (for example "Turkey budget 35 → 65 DH/day, total 100 → 130 DH/day") and any side effect (restarts learning, resets ad review, affects every campaign because it is account-level). A temporary change also states its end hour, the rule that ends it, and the check written in advance (when, which number, what triggers the undo). Ask for a yes to that table.

## Batches
- At most 25 entities per approval. Split bigger jobs; a yes covers one batch only.
- Bulk uploads already show a preview (Changes / Successful / Errors). Show its numbers to the owner with the table above before pressing Apply when the upload changes a live, spending campaign.

## Doing the change in the browser
- Find controls with `find` or `read_page` refs by their visible name, never by remembered positions. Side panels lazy-load and move.
- A ref or a coordinate is good only for the screen it was read from. After a click that opens a menu, a save or any layout shift, run `find` again or take a new screenshot, and click only an item whose text you have just read. In the ad status menu, Remove sits right under Pause.
- Re-read the panel title and the selected rows before each save; stop on an unexpected dialog, an extra selected row or another account.
- Prefer the smallest reversible change: pause, not delete; one setting at a time; about 20% budget steps.
- Deletes are a pause-or-archive conversation. The permission classifier blocks deletes anyway.

## Readback and report
After saving, reopen or refresh and read each changed value. Report one row per entity: before → after · result. Result is one of `verified` (read back and matching), `failed`, `partial failure` or `unknown` (could not read back). A saved form is not `verified`. On `failed` or `unknown`, stop the remaining changes and give the rollback.
