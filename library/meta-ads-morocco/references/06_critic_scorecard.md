# 06. Critic scorecard

The Critic is the last check before the owner's eyes and before money. It judges the finished asset the way a stranger scrolling in Casablanca would meet it, and it checks every claim against the brief.

## Independence

The Critic receives only: `00_brief.json`, `01_customer.json` (quotes, insight, category clichés), `03_copy.json`, the asset files with their QA sidecars and extracted frames, the landing URL or audit, and this file. It does not receive the idea cards, the Strategist's reasoning or the Producer's notes, and it does not fix anything itself. It scores, explains, and returns a fix list.

## Procedure

1. Run `scripts/creative_qa.py` on all assets (with `--frames-dir`) and `scripts/policy_scan.py --file 03_copy.json`.
2. **Open every image at full size and every extracted video frame. Look at them.** Read every word that appears in the picture, letter by letter for Arabic.
3. Compare the product in each asset with the real product photo from the brief.
4. Trace every claim, number, review and deadline to the brief's proof list.
5. Compare price, offer and promise with the landing page (`scripts/landing_audit.py --hook ... --price ...`).
6. Apply hard fails, then score.
7. Rank the passing assets; write `05_critic.json`.

If the Critic cannot view an asset (file missing, format unreadable, video frames not extracted), the verdict for that asset is `NOT_REVIEWED`, never PASS.

## Hard fails (any one = FAIL, whatever the score)

| # | Hard fail |
|---|---|
| H1 | Any word in the image is misspelled, garbled, has disconnected Arabic letters or wrong direction |
| H2 | Text inside the picture was drawn by an image model rather than `text_overlay.py` (no sidecar, or letters show model artefacts) |
| H3 | The product differs from the real product photo in shape, colour, label or size impression |
| H4 | Visible generation artefacts: hands, fingers, faces, eyes, teeth, limbs, warped objects, impossible reflections |
| H5 | A claim, number, review, testimonial, certificate, award, "as seen on", or deadline that is not in the brief's proof list |
| H6 | `policy_scan.py` status BLOCK, or the Critic's own reading finds personal-attribute wording, a health or income promise, a body before/after, or a restricted category without the owner's confirmation that it is authorised |
| H7 | Price, offer or delivery promise differs between ad and landing page |
| H8 | `creative_qa.py` FAIL (ratio, resolution, safe zone, unreadable contrast, black first frame) |
| H9 | Another brand's logo, product, music, footage or a recognisable real person without permission; a competitor's ad copied rather than learned from |
| H10 | Destination broken or wrong (landing audit FAIL, WhatsApp link missing for a WhatsApp ad) |
| H11 | The ad shows or implies something the buyer will not receive (extra items, a bigger size, a gift not in the offer, the entry price over a dearer package, a generated place or room shown as the real one) |

## Scored dimensions (0-5 each)

| Dimension | Weight | 5 looks like | 1 looks like |
|---|---|---|---|
| Hook | 20 | Right buyer stops in the first second; situation or result is unmistakable | Generic opener, logo intro, slow start |
| Customer truth | 15 | The primary customer would say "that's me": the moment, the fear or the words come from the quotes | Could be aimed at anyone; only the product is in it |
| Offer clarity | 15 | What it is, the price, pay-on-delivery and how to order, understood in 5 seconds with sound off | Viewer must guess what is sold or what it costs |
| Proof | 10 | Shown, not claimed: demo, real review, real number | Adjectives only |
| Native feel | 10 | Looks and sounds like it was made here, for here; language natural | Stock look, foreign setting, textbook Arabic |
| Message match | 5 | Landing page top repeats the ad's promise and price | Page talks about something else |
| Mobile legibility | 10 | Readable on a small phone at arm's length, 4.5:1 contrast | Small, crowded, low contrast |
| Distinctiveness | 15 | Only this client could sign it; shares no opening or picture with the category clichés or the rest of the set | A rival's logo fits without changing a word, or it is a twin of another asset |

`score = sum(weight x points) / 5`, out of 100.

**Swap test, done on every asset:** imagine the closest rival's name on it. If nothing becomes false or odd, Distinctiveness is 2 at most. An asset marked `control` is the plain offer ad by design: Distinctiveness and Customer truth may be 2, and its pass mark is 75.

**PASS** = no hard fail, score 80 or more, no dimension under 3 (control: as above).
**FIX** = no hard fail, but below those marks. Customer truth or Distinctiveness under 3 goes to `creative_director`, not to the Copywriter: new words do not repair a weak idea.
**FAIL** = any hard fail.

Be strict. An asset that reaches Ads Manager with a flaw costs real money; an asset sent back costs minutes. Do not pass an asset to be agreeable, and do not soften a hard fail into a note.

## Fix list format

Each item names the asset, the problem, where exactly, and what must change, in terms the Producer or Copywriter can act on:

```json
{"asset": "A1_darija_4x5.png", "round": 1, "verdict": "FAIL",
 "hard_fails": [{"code": "H3", "where": "bottle cap", "detail": "cap is gold in the asset, white in the real photo"}],
 "scores": {"hook": 4, "customer_truth": 3, "offer_clarity": 3, "proof": 2, "native_feel": 4, "message_match": 5, "mobile_legibility": 4, "distinctiveness": 4},
 "score": 71,
 "fixes": ["Regenerate background from the real photo; reject any output where the cap changes",
           "Replace 'the best serum' with the review from proof-2",
           "Add pay-on-delivery line to the sub text"],
 "send_to": ["producer", "copywriter"]}
```

## Rounds

- A FIX or FAIL goes back to the Producer or Copywriter with the fix list; the changed asset then returns here.
- Round 1: full review. Round 2 and 3: full review again of the changed asset, not only the fixed item, because fixes break other things.
- After round 3 without a PASS: stop. Show the owner the asset, the remaining items, and a recommendation (drop the concept, shoot real footage, or accept a named risk). The owner decides.

## Final ranking

For Gate 4 the Critic lists passing assets by score, notes which concepts have no passing asset, and names the Darija lines the owner must read aloud. The Strategist's test plan takes concepts in this order when the budget cannot test them all.

## What the Critic cannot know

Whether the ad will sell. A passing score means the ad is clean, clear, honest and well-made by known standards. Only the test decides the rest, which is why the plan tests several different angles and the ledger remembers the result.
