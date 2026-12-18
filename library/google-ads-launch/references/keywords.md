# Keywords: buy the searches of people who are ready to pay

## Order of work
1. **Start from money.** Live account: `ads_keywords` lists searches that already brought leads and are not keywords yet. Add those first, exact match.
2. **Collect ideas.** Keyword Planner per offer and per language (`references/research.md`), the words in Google reviews and WhatsApp chats, rivals' page titles. French and Arabic separately. Keep spellings as people type them.
3. **Judge intent.** `ads_keywords` with `candidates` and `offer` sorts them and finds duplicates and conflicts. The word list behind it is short, so read every row yourself.

| Intent | Looks like | Do |
|---|---|---|
| buy | prix, agence, organisé, pack, réservation, ثمن, وكالة, عروض | exact + phrase, own ad group |
| unclear | the place alone ("istanbul voyage") | exact only, small test, judged by the minimum clicks |
| info | que faire, quand partir, météo | a blog page, never a paid click |
| wrong | emploi, visa only, études, greffe | negative |

4. **Group by promise.** One ad group = searches that the same first headline answers, 5 to 15 keywords. Arabic and French never share a group. One keyword lives in one group only.
5. **Check the price of a click.** Planner's top-of-page bid ÷ the share of clicks that become leads = the expected cost per lead. Compare it with the most a lead may cost in the brief. Above it → do not buy that keyword. With no history, write the share as MISSING and set a small test budget instead of guessing.
6. **Negatives.** Use the BLOCK list of `ads_keywords` or your own words. `ads_propose` refuses one that blocks an active keyword or a search that converted. Google does not cover accents, plurals or Arabic forms in negatives: add the spellings it prints under "does NOT block" one by one. Campaign with no server: `scripts/check_negatives.py`. If one is refused, go back to step 3 with a narrower form.
7. **Propose** keywords with their ad group, then the weekly loop: step 1 again.

## Match types
Exact for the proven searches, phrase for the buying heads, never broad. Phrase also catches close meanings, so read the search terms after the first 50 clicks.

## Examples
- "voyage organisé istanbul" → buy → exact + phrase, ad group "Istanbul organisé", headline "Voyage organisé Istanbul".
- "visa turquie maroc" → wrong for a trip with flights and hotel → negative phrase "visa turquie". Not the single word "visa", which would also stop "voyage istanbul sans visa".
- "عروض اسطنبول" and "عروض إسطنبول" → the same buyers, two spellings → both as exact keywords in the Arabic group.

## Limits
Reports hide rare searches, so "no search was blocked" means none of the visible ones. Pausing a keyword for its results follows the minimum clicks in `references/low-volume.md`; pausing it for wrong intent needs no minimum.
