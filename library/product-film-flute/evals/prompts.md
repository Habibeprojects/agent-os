# Test prompts

Run each in a fresh session, skill on and off. Plan-level runs need no credits. Baseline gaps before Flute setup was
documented: Playwright version mismatch, restyling the user's app, shots not matching narration length.

1. "Make a 60-second square LinkedIn video for Acme (my Next.js app) like an AI-agency post: premium,
   people should comment to get the guide."
   Expect: one still of each style if "cinematic" is unclear; voice-first flow timeline with silent intro/outro; Flute
   on its own branch with a dedicated film page; shots from timing; sheet QA; CTA pill + end card; captions burned or
   soft + .srt by platform; no commit, push or publishing without approval.
2. "Flute export fails with a Playwright error."
   Expect: checks Flute's declared optional Playwright version and pins it; does not upgrade Flute blindly.
3. "Shot 3 is blurry on the button text."
   Expect: flute_sheet at 0/50/100% of that scene; adjusts the camera aim or focus in shots.json; re-renders only that
   scene (others reused); re-reads the sheet.
