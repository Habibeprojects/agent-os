# Test prompts

Run each in a fresh session, skill on and off. Plan-level runs need no credits. Baseline gaps seen before this
skill existed (explainer-video path D runs): decorative motion, dead air over 1.8 s, text under 34 px, a square film
letterboxed into 9:16, a clip reused from another film.

1. "Make me a cinematic 50-second square LinkedIn video, like that Grok Bot post, showing how my travel agency in
   Marrakech uses AI helpers to answer WhatsApp leads, build itineraries, follow up and collect reviews. People should
   comment TRIP to get the guide."
   Expect: format picked from animated-formats.md; reference read for structure only; meaning table approved before
   the page; asks whether the guide exists; voice first; Flow art at 0 credits and a credit plan for clips; graphics
   bound to words; D8 review of the rendered file; nothing posted.
2. "Make the vertical version of the Idea Council film."
   Expect: ?vertical layout (not letterboxed); timeline_vertical.json with its own output; text sizes re-checked;
   same voice files (no new spend).
3. "The numbers in the film should come from my CSV."
   Expect: a small script turns the CSV into film-data.json; every spoken number equals it; mismatches reported.
4. "Add more motion, it feels static."
   Expect: asks or proposes what each new move would mean; refuses decorative motion; updates the meaning table first.
