# 10. Course checklist for the agent

Every step the course tells a media buyer to do, in working order, with the lesson it comes from (B = Beginner course, I = Intermediate course). Lines starting with **MA** adapt the step to Morocco. Where this file and an older digest disagree, this file follows the transcripts.

Read it at the start of a run, tick as you go, and say which items you could not do.

## Contents
- A. Before spending anything
- B. Research
- C. Offer
- D. Creative and copy
- E. Tracking and account
- F. Build
- G. Launch and the first days
- H. Assess
- I. Keep, cut or close
- J. Scale and reduce
- K. Creative pipeline
- L. Small fixed budget
- M. Past-winners bid-cap campaign (optional)
- N. Retargeting
- O. Reporting with the Claude connector
- P. When the account stops working
- Always

## A. Before spending anything

- [ ] Confirm people already want this product. Not every product deserves ads: choose the ones with demand and the best margin. (B1.3)
- [ ] Write the one reason to choose this over the alternatives. If there is none, the ad cannot invent it. (B1.3)
- [ ] Note how long buyers think before buying. Longer consideration means more proof, objection and offer ads, and some retargeting. (B1.3, B1.12)
- [ ] Compute margin, break-even ROAS (1 divided by margin), break-even cost per customer, lifetime value to cost ratio (aim 3 to 1 or better) and gross profit collected in the first 30 days. (B1.4, I4.2)
- [ ] **MA** For cash on delivery, compute break-even per order form and per delivered order with `scripts/unit_economics.py`.
- [ ] If break-even leaves no room, stop and fix price, bundle, upsell or product. Chasing an ever lower cost per result is not a plan; cost rises as spend grows. (B1.4, B1.13)
- [ ] Write the decision ladder around break-even: the numbers at which you scale, hold, reduce and close. (B1.10)
- [ ] Work back from the goal to a budget: results needed times allowable cost per result. (I1.2)
- [ ] Map every step from ad to money and decide how each is measured. (B1.8)

## B. Research

- [ ] Own account first: all time, sorted by spend. List the best ads and best ad sets and what they share. (B1.2, I1.6, I1.7) **MA** This is the account audit: `11_account_audit.md`.
- [ ] Collect the brand's reviews, all of them. The middling ones carry the nuance. (I1.4)
- [ ] Propose a customer survey to the owner: an incentive, about 10 open questions, the three most important first with partial submit, a testimonial request at the end. The owner sends it. (I1.5)
- [ ] Find where buyers talk and collect their own words: desires, anxieties, objections, the moment that made them look. (I1.4)
- [ ] Search the web the way a buyer would. (I1.4)
- [ ] Ad Library: competitors' longest-running ads. Record primary text, headline, description and format. Study, never copy. (I1.8)
- [ ] Read competitor reviews, especially complaints. (I1.6)
- [ ] Run AI deep research with all of the above loaded, then read the result yourself. (I1.6)
- [ ] Fill the prioritisation sheet by hand: customer profiles 1 to 3, and for each the angles in order. Angle 1 is the strongest match between what the market wants and what the product gives. (B1.3, I1.6)
- [ ] For each objection, decide where it is answered: headline, image, text or landing page. (I1.4)
- [ ] Note each profile's awareness level; do not pitch a category to people who do not know it exists. (I1.4, B8.2)

## C. Offer

- [ ] The offer is stronger than "free consultation" or "free quote". (B1.3)
- [ ] The gap between price and value is wide and visible; the result looks easy and fast; there is a real reason to act now. (B1.3)
- [ ] Every deadline or stock limit is real and is honoured when it ends. (I3.3)
- [ ] Risk reversal or guarantee is stated. (I3.5)

## D. Creative and copy

- [ ] Message first, format second: who, big idea, headline or hook, then the framework that fits. (I2.5)
- [ ] One big idea per ad. (B8.2)
- [ ] Most of the effort goes into the headline and the hook. (I2.2, B8.2)
- [ ] Headline of about 11 words that stops the right person and pulls them into the next line. Numbers help. (I2.3)
- [ ] Video hook has a spoken line, on-screen text and visible movement, all inside the first 3 to 5 seconds. (I2.4)
- [ ] Write 10 to 20 hooks and about 25 headlines per profile and angle; keep the best. (I2.4, I2.8)
- [ ] The first sentence of the primary text is written as a headline. (I2.7)
- [ ] Headline field short; description field carries proof, guarantee or delivery. (I2.7)
- [ ] The ad says who it is for and who it is not for. This is the targeting. (B4.1, I3.5, B1.3)
- [ ] Clear over clever; biggest benefit first; benefits not features; specific numbers only when true; the last line says exactly what to do next. (I3.2)
- [ ] One AIDA and one PAS primary text per angle. (I3.4, I3.6)
- [ ] The ad feels like content and sells like direct response. (B1.5)
- [ ] Start with statics, add video. Build 9:16 with all content inside the centre square. (I2.1, B6.3)
- [ ] AI output is a draft at about 80%. A person finishes it. Never publish it as is. (I1.7, I2.8)
- [ ] Batch of 3 to 5 ads per angle. (B9.4)
- [ ] For considered purchases, the account holds a mix: content-style ads, objection and proof ads, direct offer ads. (B1.12)
- [ ] Creator content runs as partnership or whitelisted ads, one campaign per creator. (B9.12, B9.13)
- [ ] **MA** Darija and French variants (English, French, Spanish for visitors); text drawn by `scripts/text_overlay.py`; a native speaker reads every line.

## E. Tracking and account

- [ ] Pixel and Conversions API both send the optimised event. (I4.1)
- [ ] Test Events: go through the funnel as a customer; each action fires the right event exactly once. (I4.1)
- [ ] Event match quality for the optimised event is as high as the data allows. (I4.1)
- [ ] The pixel is shared with the ad account. (I4.1)
- [ ] Custom audiences at maximum retention: visitors, each funnel event, purchasers (730 days), page and Instagram engagers (365 days). (B5.1)
- [ ] Audience segments defined: engaged audience (visitors minus buyers) and existing customers. Set during a quiet period; performance can dip briefly. (B5.2)
- [ ] Column preset saved: spend, results, cost per result, ROAS, CPM, frequency, unique outbound clicks, CTR and cost per click, hook rate, hold rate. Colour rules set on break-even. (B1.8, B6.7)
- [ ] One naming convention for campaigns, ad sets and ads, applied without exception. (B1.2, B6.1 to B6.3)
- [ ] Session recording on the site. (B1.8)
- [ ] **MA** Orders file by ad name: forms, confirmed, shipped, delivered.

## F. Build

Campaign
- [ ] Objective is Sales or Leads, optimising for the event you actually want. (I4.8)
- [ ] Tests use ad-set budgets with the campaign as a folder, or a new single-ad-set campaign each time. Budget sharing between ad sets is off. (B9.1, B9.15)
- [ ] Highest volume bidding unless there is a reason. (B3.3)
- [ ] A campaign spending limit whenever bid caps or cost goals are used. (B3.4, B3.5)
- [ ] Built-in A/B test and Advantage+ suggestions skipped. Special ad category declared only when it applies. (B6.1)

Ad set
- [ ] One ad set teaches one thing: an angle, a profile, an offer or a format. (B9.3)
- [ ] Budget lets the ad set reach 1 to 2 results a day. (B7.1, B9.7)
- [ ] Broad audience first; narrow only if broad fails after the message is fixed. (B4.1)
- [ ] Attribution 7-day click and 1-day view; all conversions. (B6.2)
- [ ] Automatic placements; review the placement breakdown once data exists. (B4.4)
- [ ] Dynamic or flexible creative off. (B6.2, B9.6)
- [ ] Daily budget, no end date, start scheduled for early the next morning in the account's time zone. (B4.5, I4.8) **MA** A boost of a dated offer always has an end date: `13_live_account_care.md`.
- [ ] Exclusions chosen knowingly: without them the first days go to warm people; with them early results can look worse. (B5.4)

Ad
- [ ] 3 to 5 ads, up to 10 with a large budget. (B9.4)
- [ ] Switched off after reading each one: promo-code overlay, website highlights, text swapping between fields, automatic translation, automatic music. Music chosen by hand for statics. (B6.3, I2.7)
- [ ] Single media format; URL parameters set. (B6.3)
- [ ] Landing page preferred over instant form for lead quality; if a form is used, add a qualifying step. (B6.3)
- [ ] Every placement preview checked. (B6.3)
- [ ] **MA** Built as drafts; published only after the owner approves the pre-flight sheet.

## G. Launch and the first days

- [ ] Never launched in the evening of the same day. (B4.5)
- [ ] After launch, hands off. Look once a day. (I1.1)
- [ ] The first 24 to 72 hours often go to warm people and look better or worse than what follows. No verdict yet. (B5.4, I4.7)
- [ ] Watch who the first converters are: lead quality, order size. (I4.7)
- [ ] Comments answered professionally. (I4.7) **MA** Proposed replies, posted only with a yes: `13_live_account_care.md`.
- [ ] No verdict before 3 to 5 times the target cost per result has been spent, and usually not in the first two days. (B1.2, B9.7)

## H. Assess

- [ ] Look at 30, 14, 7 and 3 days and yesterday, and at the average of the ad set and campaign, not single ads. (B9.7, B1.11)
- [ ] Business result first: cost per result, ROAS, new-customer cost. (I4.11)
- [ ] Compare with how a past winner behaved at the same stage. (B1.10, I4.11)
- [ ] If results are bad, go in order: the ad's click and attention numbers, then page conversion, then the offline steps. (B1.8)
- [ ] Symptom map: low CTR or dear clicks means new creative; low hook rate means the opening; low hold rate means the body; add-to-cart without purchase means page, price or offer; poor lead quality means the ad's message; low lead volume means offer or friction. (I4.11)
- [ ] CPM is read only beside results. (B1.9)
- [ ] One problem, one fix. Never change several things at once. (B1.8)
- [ ] Breakdowns by placement, age, day and audience segment. (B6.4, B5.2)
- [ ] Compare attribution settings to see how much is view-through. (B6.5, B2.3)
- [ ] A low cost per click is not a win. (I1.3)
- [ ] The learning-phase label is ignored; what matters is not going several days without a result. (I4.8)
- [ ] **MA** Cost per delivered order outranks cost per form (`scripts/daily_brief.py --orders`).

## I. Keep, cut or close

- [ ] Average is good: leave it alone. (B7.2)
- [ ] Do not switch off a top-spending ad with weak numbers of its own if the ad set average is good. (B1.12)
- [ ] Average is not good: turn off the weak ads, or lower the budget. (I4.12, B7.2)
- [ ] Far from target after the full judging spend: close it and launch the next test. (B9.7)
- [ ] More patience where lead quality or order size is good, or the history is long. (B9.7)
- [ ] Never turn off something profitable, including to move it elsewhere. (I4.8, B9.9)
- [ ] Write what the test taught. (B8.4)

## J. Scale and reduce

- [ ] Follow "Scaling" in `08_decision_rules.md`: it carries every course step for this stage. (I4.12, I4.8, I1.1, B1.4, B9.14)

## K. Creative pipeline

- [ ] New ads on a fixed rhythm sized to the budget. (B8.1)
- [ ] A retrospective per batch, kept in a log. (B8.4)
- [ ] Variations of winners, starting with new hooks. (I1.7)
- [ ] Segment first to find the winning message; add diversity afterwards: new headline, then new angle, then new visual. (B8.5, I2.6)
- [ ] Statics and video tested apart when the budget allows. (B8.6)
- [ ] When reach stalls (frequency up, cost per 1,000 accounts reached up), add new angles, profiles and formats. (B5.5)
- [ ] A folder of creatives ready to test. (I4.8)
- [ ] **MA** Every verdict goes in the ledger (`scripts/ledger.py`).

## L. Small fixed budget

- [ ] One campaign, one ad set, 3 to 5 ads. (B7.1, I4.8)
- [ ] One test at a time. (B7.1)
- [ ] If it works, do not try to beat it; improve the offer or the page instead. (B9.14)
- [ ] If it does not, replace the whole test instead of adding to it. (B7.1)

## M. Past-winners bid-cap campaign (optional)

- [ ] Follow "Past-winners bid-cap campaign" in `07_browser_launch.md`. (B3.5, B9.10)

## N. Retargeting

- [ ] Follow "Retargeting ad set" in `07_browser_launch.md`. (B5.3)

## O. Reporting with the Claude connector

- [ ] Write tools on "needs approval"; allow once. (B6.9)
- [ ] Check its totals against Ads Manager before trusting any insight. (B6.9)
- [ ] Useful questions: best days, whether results hold after scaling, which creatives reach new people. (B6.9)

## P. When the account stops working

- [ ] Relaunch the best past ads with the best past settings in a new campaign; switch old winners back on. (B1.2)
- [ ] If a strategy stops working, change strategy; do not rebuild the same thing in the same place. (B1.1)

## Always

- Every launch, edit, budget change or pause disturbs delivery. Make the smallest change with the biggest effect, then leave it. (B1.1, I4.8)
- Think through what a change does to the other ads, ad sets and campaigns before making it. (I4.8)
- Stand by a decision long enough to learn from it. (I1.1)
- Spend only what the owner can afford to lose, and **MA** only after the owner approves.
