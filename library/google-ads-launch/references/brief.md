# The brief: questions before any ad

No new ad, keyword, campaign, raise or restart before the person who wants the ads has answered. The `google-ads` server enforces it: `ads_propose` refuses with `BRIEF_NEEDED` or `BRIEF_NOT_READY`. Without the server, hold the same gate yourself and keep the answers in the client's `docs/ads/` folder.

## Interview
1. **Read first, ask second.** Open the offer page, the latest flyer and the last reports. Send what they say with `ads_brief` as `found`, with `source`. Never put your own guess in `found`.
2. **Ask the rest, 4 questions at a time**, with AskUserQuestion (or plain chat), in the person's language. `ads_brief` returns the next four. Offer answers as buttons only when they come from a real source; a price, a date or a number of seats is always typed by the person or shown with its source.
3. **Push once on a vague answer.** The server refuses "I don't know", "TBD" or "not tested yet" on a question that decides money, so do not try to record it. "Everyone" → "Who were your last three buyers?" "Good price" → "Cheaper than whom, and by how much?" "Soon" → a date. "I don't know" is accepted only where the question says UNKNOWN is allowed.
4. **Solve every CONFLICT line** with the person (ads running after the last booking day, a price that expires before the ads stop, a date that has passed).
5. **Read the money lines out loud.** The most one message may cost = profit per sale × buyers out of 10. If the account's real cost per lead is already above it, say that before anything else and recommend not to launch, or to fix the offer, the page or the reply time first.
6. **Show the whole summary.** The person says yes → `ads_brief` with `confirm` = their words, in a call of its own: the server refuses a confirm sent with answers, before the summary was shown, or whose words are not a clear yes ("non, change le prix", "oui mais 150", "maybe"). Only then is it READY. Any changed answer, or 30 days, asks for a new yes. If it is not READY, go back to step 2.

## Questions that decide whether ads can win
Ask these even when the person is in a hurry; the rest can come from the page.

| Question | What a weak answer means |
|---|---|
| Why do people choose you and not another agency? | No angle. Read the Google reviews for the words buyers use, then ask again |
| Profit per sale, and buyers out of 10 who write | Nobody can say if the ads make money. Ads can run, but call nothing a winner |
| In which currency, and is each price per person, per room or per child? | An ad shows a child price as if it were everyone's |
| Who answers messages, when, how fast? | Ads outside those hours pay for messages nobody reads |
| What do people ask before they pay? | The page and the ads leave the main fear unanswered |
| What did you try before, and what happened? | The same mistake gets paid twice |
| How much can you lose in total with no sale? | No stop rule: write the number before the first click |

## Examples
- Page says "8 300 DH, 16 janvier". `found: {"prices": {"double": 8300}, "dates": ["2027-01-16"]}`, `source: "offer page, read 17 Dec 2026"`. Then ask: "The page says 8 300 DH for a double room and 16 January. Still true today, and until when can people book it?"
- "Put 300 a day and make it work." → "Fine. If 1 500 DH are gone with no sale, do we stop? And what do you keep from one sale?"
- "Say visa guaranteed." → It goes in `never_say`: nobody can promise a visa. Offer a true line instead: "Aide pour le dossier", only if the agency does it.

## When the gate does not apply
Pausing, lowering a budget or a bid, and adding negatives need no brief. Stopping money must never wait for an interview.
