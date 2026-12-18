# 04. Creative and copy playbook

Condensed from the course behind this skill (lesson numbers are in `10_course_checklist.md`) and adapted to Morocco.

## Contents
- 1. The order of leverage
- 2. Anatomy every ad must have
- 3. Angle and format bank
- 4. Hooks
- 5. Copy rules
- 6. Output shape: `03_copy.json`
- 7. Naming (so the Analyst and the ledger can read results)

## 1. The order of leverage

Offer, then customer, then idea, then hook, then proof, then format and polish. The customer comes from `14_ideal_customer.md`, the idea from `15_idea_engine.md`; this file turns them into copy. A weak offer cannot be fixed by an ad, and a plain phone video with a strong angle beats a polished one without.

One ad = one idea = one promise. Diversity comes from different moments, ideas and pictures, not from five wordings of the same one.

## 2. Anatomy every ad must have

Six parts, each with the check this skill holds it to:
- **Hook:** the right buyer stops, the wrong one skips.
- **Problem or desire:** in a real phrase from the objection list in `01_research.md`.
- **Mechanism:** why this works when other things did not, in one plain sentence.
- **Proof:** traceable to an id in the brief's proof list.
- **Offer:** the same as the landing page, to the dirham.
- **Call to action:** one, and it matches the destination (form, WhatsApp, lead form).

## 3. Angle and format bank

Thirty proven shapes, grouped. They are containers: the idea is chosen first, then the shape that carries it best. A set uses at least three **different groups**.

| Group | Shapes | Morocco note |
|---|---|---|
| **Show it** | Demonstration; side-by-side demo; torture test; unboxing; texture/sensory close-up; day-in-the-life | The safest first test for COD: seeing is believing, and it shows the real product |
| **Compare** | Us vs the usual way; before/after of the situation; myth vs fact; price anchor (cost per day vs a daily habit) | Compare with "the usual solution", never a named competitor. Body before/after is a policy risk |
| **Prove** | Real review overlay; many-customers mash-up; numbers ticker; expert explains; press mention; skeptic's journey | Only with proof the brand really has |
| **Explain** | 3 reasons why; how-to tip; feature callout diagram; checklist of symptoms; infographic | Checklists must describe situations, not accuse the viewer of a condition |
| **Tell** | Founder story; behind the scenes; customer story; "why we made this" | Works well for local brands: "made in Morocco, by people you can call" |
| **Offer-led** | Plain offer card; bundle; gift with order; deadline; giveaway; quiz | Deadlines and stock limits must be true |
| **Interrupt** | "Stop doing X"; "don't buy this if..."; public-service style warning; native-looking phone post | Keep it honest; fake alarms get hidden and reported |

## 4. Hooks

For every idea except the control, frames, first lines and how many to write are in section 7 of `15_idea_engine.md`, and only there. A hook made of price, date, departure or "included" is a spec line: `insight_check.py hooks` fails a concept when more than half its hooks are.

Starters for the control, and for the second line of the others (write them in the language, do not transliterate):
- **Price:** "[Price] dirhams, delivered, pay at the door."
- **Objection:** the doubt buyers actually write, quoted, then the answer.
- **Local:** the city, the season, the everyday Moroccan situation.
- **Demonstration:** start mid-action, the product already doing its job, no intro.
- **Result or number:** only if the proof list supports it.

Video hooks have three layers that must agree: what is **seen** in the first second, what is **heard**, and what is **written** on screen. They agree on one situation; they do not repeat the same words. Sound and movement start in the first second; no logo intro, no slow fade.

When an ad fatigues, change the hook first and keep the body.

## 5. Copy rules

- The first ~125 characters of the primary text carry the hook and the offer; the rest hides behind "See more".
- The idea opens; the offer (price, date or delivery, place) follows at once, still inside those 125 characters.
- With many obligatory facts, price, date and place stay in the first 125 characters; room type, second date and conditions may follow in the next line.
- Headline: about 40 characters or fewer in Ads Manager, 25 in Ad Center boosts; the offer or the result. Description: about 30; delivery or pay-on-delivery.
- The price on screen is the price of what is on screen. With several packages or sizes, show the one the price buys, or name the package beside the price.
- Exact price, exact delivery delay, exact count, as long as each is true.
- One call to action, repeated at the end.
- Emojis: a few as bullet markers are fine in Moroccan feeds; a wall of them reads as spam.
- For each concept write one AIDA and one PAS primary text, so structure is tested too.
- Scarcity, urgency, social proof, authority and guarantees are used only with backing in the proof list.

**Never write:** (a quote from `01_customer.json` counts once it is in the proof list) a claim, number, review, name, certificate or deadline that is not in `00_brief.json`. No "Are you [condition]?" wording. No cure, weight-loss-in-days or income promises. If the brief has no proof for the strongest claim you want to make, tell the Conductor what proof would be needed; do not invent it.

## 6. Output shape: `03_copy.json`

```json
{
  "concepts": [
    {
      "id": "A1",
      "level": "control | fresh | brave",
      "idea": "name from 02_ideas.json",
      "customer": "C1",
      "move": "person",
      "quote_refs": ["q3"],
      "angle": "demonstration",
      "framework": "Demonstration",
      "promise": "one sentence",
      "proof_refs": ["proof-2", "proof-5"],
      "variants": [
        {
          "language": "darija-ar",
          "hooks": ["...", "...", "..."],
          "first_lines_tried": ["..."],
          "primary_texts": [{"structure": "AIDA", "text": "..."}, {"structure": "PAS", "text": "..."}],
          "headlines": ["...", "..."],
          "description": "...",
          "cta_button": "Order now",
          "overlay_text": {"headline": "...", "sub": "...", "cta": "...", "badge": "199 درهم"},
          "video_script": [
            {"t": "0-2s", "see": "...", "hear": "...", "on_screen": "..."},
            {"t": "2-8s", "see": "...", "hear": "...", "on_screen": "..."}
          ]
        }
      ]
    }
  ]
}
```

`proof_refs` point at ids in the brief's proof list. The Critic rejects any claim without one.

- `id`, `level`, `move`, `quote_refs`: copied from the idea card in `02_ideas.json`; `idea` is the card's `name`; `customer` is the one at the top of that file.
- `hooks`: only the 3 kept.
- `video_script`: `[]` for a static concept.
- `"needs_native_check": true` goes on a variant (or beside a single line) the writer is unsure of.

## 7. Naming (so the Analyst and the ledger can read results)

`<ConceptId> | <Idea> | <Language> | <Format> | <HookId>` for ads, for example `A1 | Rides last | Darija-AR | Video | H2`.
`<Date> | <Test or Scale> | <Destination> | <Offer>` for campaigns. `<Concept> | <Audience> | <Placement set>` for ad sets.

Keep the separator and the order identical everywhere; `decision_engine.py --orders` matches on the exact ad name.
