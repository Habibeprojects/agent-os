# Writing ads that can win, and knowing which one did

Nobody can promise a winning ad. What can be done every time: start from a true reason to choose this offer, test different reasons and not different words, and let numbers decide.

## Contents
- Order of work
- Reasons to click
- Build one ad
- Two ads per group
- Examples
- The server's checks
- The winner loop
- What this account already taught

## Order of work
1. Read `why_us`, `objections`, `audience` and `proof` in the brief. Read the Google reviews for the exact words buyers use.
2. Run `ads_winners` on a live account: which lines to KEEP and REPLACE, and which reasons were never tried.
3. Search the 3 main keywords in Ad preview and the Transparency Center. Write down what every rival says. A line all rivals can sign is not an angle.
4. Choose two reasons per ad group from the table below. Write one ad on each.

## Reasons to click
| Reason | Use it when | Line from a fact |
|---|---|---|
| price | The price is good, or the clicks must be filtered | "Istanbul dès 8 300 DH" |
| proof | The name is unknown (nearly always for an agency) | "Noté 5/5 sur Google" |
| included | Rivals hide extras | "Vol + hôtel 4 étoiles" |
| fear | The same question comes in every chat | "Payer en 2 fois ?", only if it is true |
| who | One buyer type dominates | "Istanbul en famille" |
| date | The person searches with a date, or the date is rare | "Départ le 16 janvier" |
| urgency | Seats are counted and the number is in the brief | "3 places pour le 29 décembre" |
| action | Always, in one headline and one description | "Réservez sur WhatsApp" |

Match the search: "prix voyage istanbul" gets the price first, "agence voyage turquie" gets proof first, a place name alone gets what is included.

## Build one ad
- 15 headlines (30 characters), 4 descriptions (90). Each headline must make sense alone and beside any other.
- 3 to 5 headlines use the searched words. At least 5 different reasons. At least one price, one proof, one action.
- Pins: position 1 = the offer with the searched words, 2 or 3 variants. Leave the rest free. One single pinned line lowers the ad strength.
- One language per ad, and a page in that language that shows the same price and the same date.
- No "!" in headlines, emoji, phone number, "meilleur", "n°1" or "garanti" without proof.
- Add what makes the ad bigger: 4+ sitelinks, 4+ callouts, 1 snippet, images of things the trip includes.

## Two ads per group
Ad A carries the proven reason (or price for a new group). Ad B carries a different reason in its pinned lines and first description. The same reason in new words is not a test. A third ad only when the group gets more than about 1,000 impressions a month.

## Examples
Brief: 8 days, RAM, 4-star hotel, Arabic-speaking guide, 8 300 DH, 60 reviews at 5/5.
- Weak: "Voyage Istanbul pas cher" · "Le meilleur voyage" · "Partez avec nous". Any rival can sign it, and "meilleur" has no proof.
- Strong, price first: "Voyage Istanbul : 8 300 DH" · "Vol RAM + hôtel 4 étoiles" · "Noté 5/5 par 60 voyageurs".
- Strong, fear first: "Première fois à Istanbul ?" · "Guide arabe avec vous" · "8 jours, tout est organisé" (only if the program covers every day).
- Arabic: "رحلة إسطنبول 8 أيام" · "ابتداء من 8300 درهم" · "مرشد يتحدث العربية".

## The server's checks
`ads_propose` refuses an ad when a price, a date, a number or a promise is not in the brief, when the page does not answer or does not show that price or date, when the language of ad and page differ, or when it scores under 60. The score measures completeness (searched words, different reasons, price, proof, action, pins). It is not a forecast: an ad at 95 can lose. Fix what it names and propose again until nothing is REFUSED. A "NOT CHECKED" line is yours to check by eye. A price must match its own buyer (child, double room) and currency, a date its own role (departure, return, last booking day). The check reads words from lists in French, Arabic and English, so a person still reads every line once before it goes live.

## The winner loop
1. After 7 days or 10 leads in a group, whichever is later: `ads_winners`.
2. WINNER (5+ leads, beats every other ad that had 100 impressions, under 5% chance that it is luck) → keep it, and write one challenger: its KEEP lines plus one reason never tried. Pause the weakest ad only when the challenger has impressions.
3. LEADING, NO FAIR RIVAL, NO WINNER YET or NOT ENOUGH DATA → change nothing. COUNT PROBLEM (more leads than clicks) → fix the tag before judging any ad. Say how many leads are missing.
4. MORE CLICKS but few leads → the promise works and the page or the offer does not. Look at the page before rewriting the ad.
5. Ask how many leads paid. An ad with fewer messages and more sales wins.
6. Write the result and the next test in the client's notes, then go back to step 1 next week.
Google splits traffic by its own choice, so ads in one group are not a clean experiment. Use a campaign experiment in the browser when a decision is worth real money.

## What this account already taught
Client A, November and December 2026, one account, so a starting point and not a law:
- Istanbul sold through Search with general ads (date-free, price and rating first). Ads for one single departure got 54 clicks and no WhatsApp tap.
- Approved ads stayed at almost no impressions beside an older ad. Approved is not served.
- Trips inside Morocco failed on Search. Demand Gen spent 270 DH for 5 clicks and no tap.
