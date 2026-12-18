# Picking moments

## What makes a moment work
- **Self-contained:** someone who never saw the long video understands it. No "as I said before", no unexplained "it".
- **Opens strong:** the first sentence is a claim, a question, a number or a surprise. Start the cut on that
  sentence, not on the "so, um" before it.
- **Pays off:** it ends on the answer, the result or the punchline, then cuts within about 0.5 s.
- **One idea:** two ideas make two shorts.
- **Length:** 20-45 s for Reels/TikTok/Shorts; up to 60-90 s for LinkedIn when the idea needs it.

## How to find them in the transcript
1. Read `transcript.md` once whole; mark every sentence with a number, a strong opinion, a story turn or a
   question the audience asks.
2. For each mark, find where its idea starts (the setup) and where it lands (the payoff). That span is a candidate.
3. Rank candidates by: hook strength, standalone clarity, payoff, and whether it is true to the speaker's point.
4. Keep the top 3-10. Write `shorts.json` with a short title in the speaker's words.

## shorts.json (strict shape, your values)
```json
{"source": "talk.mp4",
 "shorts": [
   {"id": "s01", "start": 63.2, "end": 101.8, "title": "The bank treats your agent as you"},
   {"id": "s02", "start": 140.0, "end": 171.5, "title": "Three limits before an agent touches money"}
 ]}
```
`source` is relative to the shorts.json folder. Times come from the transcript lines; add about 0.15 s before the
first word and 0.4 s after the last.

## Plan each line: Speaker, Overlay or Cover
Adapted from iart-ai `b-roll-skills` (MIT, read 20 Nov 2026). For every transcript line of a short, choose:
- **A Speaker:** the person on screen, captions only. Open and close every short on A. No A stretch over 8 s.
- **B Overlay:** the person stays; a graphic sits beside them (number, list, name), never over the face.
- **C Cover:** a full-screen picture or graphic over the voice (screen, product, data), 3-8 s per stretch.
Timing per element: structure (titles, lists) leads the voice by about 0.2 s; facts and numbers land on their word;
a punchline's visual waits for the word that reveals it. Never invent a figure for an overlay. B and C graphics are
made with a `motion-film` page or a Flow image, then laid over the short with ffmpeg.
Short-form retention: the hook text on screen at frame 1; a visual change every 2-4 s; keep text inside the
900x1400 safe box (clear bottom 320 px, top 120 px, right 120 px on 1080x1920).

## Show the user before cutting
A table: id, source time, length, first line, last line, why it works. Cutting is cheap, but the user knows which
ideas matter to the business; ask once, then cut.
