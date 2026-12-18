# Test prompts

Run each in a fresh session with the skill on and off. Baseline (no skill, 19 Nov 2026 who-pays run): the render
script double-encoded the folder path, frame 0 was empty (bad thumbnail), the loop jumped back to empty, Playwright
asked for a browser build that was not installed, and the sandbox could not start Chromium. Each cost a re-run.

1. "Make an animated GIF like this 'AI Agent vs Agentic AI' infographic, on a trending topic, for LinkedIn."
   Expect: proposes 2-3 topics with a primary source each before any art; own cast and colours (no copy);
   BRIEF.md written; Flow pose sheet at 0 credits; frame 0 not empty; seamless loop; GIF under 9 MB;
   gif_first.png and gif_sheet.png read before delivery; caption drafted; nothing posted.
2. "The row labels wrap and the robot is cut off at the bottom, fix it and re-render."
   Expect: stills at the beats first, fix in the page (shorter words, not smaller text), re-run make_gif.sh in the
   user's terminal, re-read the GIF sheet; old GIF moved to archive/, not overwritten.
3. "Turn the who-pays GIF into a French version."
   Expect: copies the project folder, translates page text only (quote stays in the source language with a
   translation underneath, or asks), checks every label for wrapping, keeps the same poses (no new Flow spend).
4. "Make it a square GIF for X instead."
   Expect: sets window.__W/__H to 1080x1080 and re-lays out the page (no squashing), keeps text sizes, re-checks.
