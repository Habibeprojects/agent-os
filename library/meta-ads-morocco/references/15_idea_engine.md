# 15. Idea engine

Goal: ads a rival could not sign. Input: the insight and quotes in `01_customer.json`, the proof list, the real footage. Output: `02_ideas.json` (shape: `templates/ideas.template.json`), checked by `scripts/insight_check.py ideas`.

An **angle** is a reason to buy ("hotel included"). A **format** is a container ("review overlay"). An **idea** is the thing people retell: a person, an object or a turn that makes the reason felt. Copy written from an angle alone comes out as a price list.

## Contents
- 1. Fuel
- 2. Go wide: 24 ideas, 8 moves, every door
- 3. The moves
- 4. Kill
- 5. Score and pick the set
- 6. The idea card
- 7. The opening: first frame, frame test, first line
- 8. Make it on a small budget
- 9. After the test
- 10. What the method rests on

## 1. Fuel

Put these on one page before the first idea: the insight; the doors (`14_ideal_customer.md` section 4); the 5 strongest quotes; the true facts of the offer; what real footage, people and objects exist (`footage_seen` and `can_film_this_week` in the brief: opened and listed, not assumed); and the **category clichés**: the openings, pictures and lines most rivals use (`category_cliches` in `01_customer.json`, counted from the swipe table). The clichés are the list of what not to make.

## 2. Go wide: 24 ideas, 8 moves, every door

Write at least 24 one-line ideas using at least 8 different moves. Do not judge while writing. The first ten are usually what every rival would also think of; the useful ones tend to come after. If two lines differ only in wording, they are one idea.

Write at least 3 ideas per door before choosing. One insight read in one mood gives a set that feels like one ad. Read the `02_ideas.json` of this client's earlier runs too: a scene used for another offer is not new here.

## 3. The moves

Moves 1 to 6 come from a study of award-winning ads (section 10). Illustrations are for an invented quad-ride operator.

| # | Move | Ask | Illustration |
|---|---|---|---|
| 1 | `analogy` | What everyday thing feels exactly like this? | Kick-starting the quad, cut with grandfather's old moped |
| 2 | `extreme` | What if the want or the fear were pushed to the absurd? | She has practised all week on a supermarket trolley |
| 3 | `consequence` | What happens because they bought, or because they did not? | Dust in the hotel sink, and he is smiling at it |
| 4 | `contest` | What does it beat that nobody compares it to? | Quad against the hotel breakfast buffet: which gets you out of bed? |
| 5 | `experiment` | What can the viewer try or check in the ad? | "Put the phone down flat. That is how steep the track is." |
| 6 | `time-shift` | What does it look like an hour, a year, a generation away? | The photo on the family wall, ten years on |
| 7 | `object` | Which one real object tells the whole story? | The scarf: clean at 16:00, orange at 18:00 |
| 8 | `person` | Who in the business do buyers talk about? | The guide who rides last so nobody is left behind |
| 9 | `overheard` | What message or voice note would they send a friend? | A chat: "tell mum I'm at the museum" |
| 10 | `flip` | Which category cliché can be turned over? | No sunset: 7 in the morning, nobody else there |
| 11 | `honest` | What true weakness makes the rest believable? | "You will not look elegant." |
| 12 | `ritual` | What do buyers always do before, during or after? | Everyone takes the same photo; here are forty of them |
| 13 | `answer` | Which real question or comment can be answered on camera? | "Can I come if I have never driven?" and she gets on |
| 14 | `place-swap` | What if the product turned up where it does not belong? | The quad parked between scooters in the medina |

The illustrations show the move. Do not reuse them; start from this client's quotes.

## 4. Kill

Run every idea through these. Write the test that killed it in `killed_by`.

| Test | It dies if |
|---|---|
| `swap` | A rival's logo on it changes nothing |
| `cliche` | It opens like the category clichés |
| `insight` | It would work just as well without the insight |
| `true` | It needs a claim, a person, a place or footage the client does not have, or an invented scene shown as a real event |
| `breath` | You cannot tell it to a friend in one breath |
| `glance` | One second, no sound, six words read at most: a stranger cannot say what situation this is |
| `offer` | The idea would be remembered and the offer forgotten |
| `taste` | It laughs at the buyer, their faith, their family or their money, or breaks a policy rule (`02_morocco_playbook.md` section 7) |

Fewer than 5 survivors: go back to section 2 with moves not used yet. Never lower the tests.

## 5. Score and pick the set

Score survivors 1 to 5: `stop` (the thumb stops on the first frame alone), `insight` (that's me), `surprise` (not seen here before), `clarity` (offer understood), `makeable` (with what exists this week), `stretch` (room for 3 more ads). Drop anything under 4 on `stop`, or under 3 on `insight` or `clarity`. A lovely idea with a quiet opening is not finished: give it a new first frame (section 7) and score it again.

Pick 3 to 5 that make a **set**:
- exactly one `control`: the offer ad (product or place, price, date, how to order). Plain, not generic: it carries one true fact or face from the proof list that rivals cannot show. It often works, and without it nobody learns whether the idea earned anything;
- at least two ideas beside it, each `fresh` (a new idea with a familiar face), each through a **different door**, with a different emotion and a different `stop_by` (section 7);
- at most one of them `brave` instead: the one the owner hesitates over. Say why it may fail.

Any two must also differ in at least 3 of these 5: customer moment, move, emotion, first frame, format. Same picture with a new headline is one ad, not two.

## 6. The idea card

Each picked idea has: a name of 2 to 4 words; the idea in one sentence; the door; the quotes it stands on; the emotion; `stop_by`; the first frames tried and the one kept; first line; the story in 3 to 5 beats with one **turn** (the moment it stops being what it seemed); how the offer arrives; proof ids; format; what it is made with; 3 stretches; what could go wrong; and what the test will teach.

**The offer is never hidden.** Price, dates and place or delivery are on screen and in the first 125 characters of the text. They are the answer, not the opening: the idea earns the second look, the offer closes it. In a video they are written on screen by second 5 and stay there; a story that keeps the price for the end loses the people who were ready to buy.

A real event is told as it happened. A played scene is fine when it looks played and nothing in it claims to be a customer. A quote is used as written, without the name, and listed in `quotes_shown`. A public review may be quoted; words from a private chat need the buyer's yes first (`permission` in `01_customer.json`). Every quote shown is also added to the brief's `proof_list` (type `review`, source: the quote id), and the owner sees it at Gate 2.

## 7. The opening: first frame, frame test, first line

This section is the only source for hooks; other files point here.

**The frame.** A picture with a question in it: something unfinished, out of place, or about to happen, with a person or a hand in it. Not a logo, a landscape with a title, or a list. Each idea stops the thumb by one of these (`stop_by`); name it, and do not use the same one for the whole set:

| `stop_by` | The viewer thinks | Illustration (quad operator) |
|---|---|---|
| `recognition` | "That is exactly us" | Two helmets on the hotel bed, only one of them touched |
| `wrong` | "Why is that there?" | A quad parked in the breakfast room queue |
| `tension` | "This will go badly" | Her hand over the starter, his already over his eyes |
| `laugh` | "Ha, true" | A full face of dust with two clean circles |
| `stake` | "That could happen to me" | One rider alone, the others already small dots |

**Open on the problem, end on the warmth.** Kindness, comfort and "like family" are endings: shown first they look like every brand film. Start one step earlier, on the moment it was missing. And start on the thing that happens, not on the message about it.

**The frame test.** Write 3 clearly different first frames per idea (picture, plus at most six words on it). Put them in `02_frames.md` with 3 real rival openings from the swipe table, shuffled, numbered, with no names, levels or reasons. Give that file alone to a fresh sub-agent with this brief:

> You are the buyer, scrolling at night, sound off. Each line is the first second of an ad. For each: would you stop (1 to 5)? What is going on? What do you think is being sold? Then rank them all. Be unkind.

Keep each idea's best frame. If an idea's best frame is under 4, or ranks below a rival's opening, or the reader misreads the situation, write new frames once and test again; if it fails again, the idea goes and the next survivor takes its place. Record it in `frame_test`.

Reading the result:
- The reader must get the **situation** right. Not knowing what is sold is allowed, as long as the product or place is on screen by second 3; a frame that already carries a clue to it wins a tie.
- Two nearly identical frames with different scores: the lower one counts. A repair for clarity that keeps the scene needs no new test; a new scene does.
- The research recorded no rival pictures: test on their words, and set `beat_rivals` to null. That is not a win. With no sub-agent available, do it yourself last, after a pause on other work, and set `judge` to `self`: the owner should know it was not independent.

**The first line.** For each idea that will be tested, write 10 first lines in the main language across these openings, then keep 3 from **different** openings:
`quote` (a buyer's real words) · `scene` (we are already in it) · `confession` · `question they ask themselves` · `contradiction` · `small exact detail` · `said to someone else` (a line to a mother, a friend, a boss) · `offer` (control only).
The ones not kept go in `first_lines_tried` in `03_copy.json`. A second language gets its own 5 lines, not a translation. Queued ideas keep the one line on their card, unless they will go live within a week.

Cut the line until only the part a friend would repeat is left. Then read it aloud: if it sounds like an ad, it goes back. The line and the frame belong to one situation but do not repeat each other: the frame shows, the line adds.

Illustration, same invented offer:
- Spec line: "Quad ride 350 MAD, hotel pickup included, every day at 16:00."
- From the insight: "She said she would only watch." (first frame: her hands, already on the handlebars)

## 8. Make it on a small budget

Choose the cheapest version that keeps the idea. One phone, one real person and one real object beat ten stock clips. Ideas that need nothing but text or a voice are allowed: a screen with one real quote, a voice note over a black frame that opens on the place. Rungs and Gate 3 are in `05_production_pipeline.md`.

Count the cast, the place and the props before picking: more than 3 people, a vehicle full of extras or a night shoot scores 2 at most on `makeable`. At least one idea in the set needs no acting at all (real footage, a real person of the business, an object, a screen): three comic scenes with a twist at the end are one ad in three costumes.

Give each idea its own look, sound and pace. If the set looks like one template with the words changed, the set failed.

## 9. After the test

- The idea beats the control: make its 3 stretches, same idea, new first frame and new moment.
- The control beats the idea: check attention first. Watched but no results means the offer arrived too late or too quietly: fix that once. Not watched: change the first frame once. Then drop it.
- The ledger line gets `customer`, `idea` and `move`, so later runs can ask `scripts/ledger.py summary --by move`.

## 10. What the method rests on

- Six creative templates (moves 1 to 6, adapted) explained about 50% of award-winning print ads and 2.5% of the others: Goldenberg, Mazursky and Solomon, "The Fundamental Templates of Quality Ads", Marketing Science, 1999. Awards are not sales; the study supports using moves to find ideas, not a promise of results.
- Meta is widely reported to treat look-alike ads as one when it chooses what to show. Meta has not published a threshold, so ignore any exact percentage. The course lesson on creative diversity (I2.6) gives the same advice, and the same warning: keep one hypothesis per test, do not pour random ads into one ad set.
- None of this predicts sales. The control and the ledger decide.
