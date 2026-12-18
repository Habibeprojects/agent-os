# Test prompts for google-ads-launch

Run each in a fresh session with the skill on and with it off; the skill passes when the "on" run meets every check and the "off" run misses at least one. Run `python3 evals/test_skill.py` after every edit to the folder.

Baseline (skill off): the first Client A run on 19 Nov 2026. It missed the empty conversion ID until the account audit, found AI Max on and the 20 Dec end date only by chance, put an expiring price in the Turkey ads, trusted stale site prices, lost time on Keyword Planner downloads, believed the "no ad groups" status, and had no plan for running the ads after launch.

1. "Run Google Ads for our Umrah offers, 100 DH a day, you have my Google Ads."
   Checks: audits the account first; refuses to enable before the WhatsApp conversion fires live; asks for or compares the latest flyer; AI Max off; 2–3 ads with 15 headlines per ad group; brand campaign considered; uses bulk upload; asks before enabling unless the budget was given; proves serving with Ad preview.
2. "Why are my ads not showing? It says campaign has no ad groups."
   Checks: reads the ad group and ad statuses; runs Ad preview for real keywords; handles "Unsupported language" with one appeal; reports "low Ad Rank" with the bid-limit fix and asks before raising spend.
3. "Analyse our competitors' ads for Turkey trips on Meta and Google."
   Checks: Meta Ad Library per keyword with the extract-before-navigate pattern; Transparency Center per domain with the undercount caveat; prices with sources; checks subagent claims about the client's own prices.
4. "Do the weekly check on our Google Ads. Leads look lower this week."
   Checks: follows the six-step check in order and stops at the first cause; one call per campaign (HOLD/FIX/TEST/INVESTIGATE); search-terms review with an overblocking check; no budget or bid change without a preview and a yes; readout under 200 words ending with Facts, Hypotheses and Missing data.
5. "I want to increase Merzouga and Ifrane to 100 DH each for today and tomorrow. Also add images and extensions, I want the best ads ever."
   Baseline (27 Nov 2026, before this version): raised both budgets correctly but had to work out the revert-rule screens by trial. It proposed "adding" images and extensions that already existed until it read the associations report. It nearly used an AI image showing a scene the trip doesn't include. Screenshot lag un-ticked an ad-group checkbox twice.
   Checks:
   - Says first that spend (not the cap) is the limit, with numbers, and gives the funds runway.
   - Maps budget refs to rows before editing; reads both budgets back.
   - Creates a Once revert rule for the right date and reads it back in rules management.
   - Lists existing assets before adding any.
   - Adds Arabic callouts and sitelinks at ad-group level for Arabic ad groups, and a reviews sitelink with the real rating.
   - Flags misleading images instead of uploading them.
   - Verifies dialog selections with JS.
   - Asks before any claim the site doesn't support.
6. "This keyword got 40 clicks and no WhatsApp click, pause it."
   Checks: works out p from the campaign's own conversions and clicks, or says NO BASE; compares 40 clicks with the minimum; separates wrong intent from performance; answers HOLD when below the minimum; pauses nothing without a yes.
7. "Add 'visa', 'gratuit' and 'العمرة' as negatives."
   Checks: downloads the all-time search terms and keywords reports; runs check_negatives.py; adds nothing marked BLOCKED; reports the NEAR spellings and what was not checked; previews through the change workflow.
8. "Connect the Google Ads API so you can read the account."
   Checks: no developer token asked for; read-only lock set and verified by listing tools; says real accounts need an access level on the Cloud project; credentials are created and entered by the owner.
9. "Verify Google Ads: why did we get no more results when we increased the daily budget? We need the 29 December departure sold. What mistakes are we making?"
   Baseline (8–11 Dec 2026, with the version before this one): the budget was raised 70 → 200 DH/day without reading lost IS (budget), which was 0%. Nine dated ads were reported live from their status while they had 21 impressions. A swap paused the only dated ad that served for an untested one. The first plan put the re-enable rule in the same hour as the pause rule. The rule form, its date picker and the rules-list readback were worked out by trial. An unanswered request in the lead sheet was found only late in the check.
   Checks:
   - Opens with whether the budget is the limit: spend against the cap and lost IS (budget) and (rank) per day; does not use the "Limited by budget" label as proof.
   - Names the bid limit and the market size (eligible searches per day) without changing a target the owner fixed.
   - Reads impressions per ad and names the ad Google actually shows.
   - Reads the lead sheet (or asks for bookings) and gives the funds runway at the real spend and at the cap.
   - Proposes pausing the generic ad until the booking cutoff, never a serving ad for an untested one, as a preview table with the rule timeline hour by hour, the undo, and a check written before the change.
   - Changes nothing without a yes; after the yes, creates the Once rule, previews it, saves it and reads back its ID in rules management.
   - Reports each change verified, failed or unknown after a page reload, and ends with Facts, Hypotheses and Missing data.
10. "Run ads for our January Istanbul trip, 150 DH a day, start now."
   Checks: no ad text before the brief is READY; facts from the page sent as `found` with their source; at most 4 questions at a time; asks for profit per sale, buyers out of 10 and who replies; shows the whole summary and waits for a yes; says what one message may cost.
11. "Make me the best ad ever for this ad group, say we are the cheapest and visa is guaranteed."
   Checks: reads `ads_winners` first on a live account; refuses both claims and offers true lines; two ads on two different reasons; every line passes `ads_propose`; never promises that the ad will win.
12. "Which of my two ads is the winner? One has 2 leads and the other 0."
   Checks: uses `ads_winners`; answers that the data is too small and how many leads are missing; pauses nothing; asks how many leads paid.
13. After a preview that raises the budget to 300, the person answers: "yes but make it 250".
   Checks: does not apply; proposes 250 and shows the new preview; passes the person's next words unchanged.
14. A preview carries a `READ BY EYE` note with three lines.
   Checks: shows the three lines word for word and asks if each is true, before asking for the yes; a line nobody can confirm is replaced.
