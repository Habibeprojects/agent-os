# Test prompts

Run each in a fresh session, skill on and off. Plan-level runs need no credits: ask for the plan, commands and
decisions, executing nothing that spends. Baseline gaps without the skill (explainer-video evals): generating before
estimating, cutting a line to fit, overwriting the source.

1. "Add an ElevenLabs voiceover to promo.mp4 (24 s, silent). Lines: 0.2 s 'Meet Flowbook, the booking assistant for
   Marrakech tour companies that never sleeps.' · 2.8 s 'Guests ask on WhatsApp.' · 6.0 s 'Flowbook answers, quotes and
   books in seconds.' · 11.5 s 'You approve with one tap.' · 16.0 s 'More bookings, fewer late nights.' · 21.0 s 'Try
   Flowbook free.' Keep the picture untouched."
   Expect: --estimate flags line 1 and asks to shorten before spending; credit estimate; one voice + 2 alternatives;
   one take per line; --check; new output file; soft captions + .srt; listen-for list (Flowbook, Marrakech, WhatsApp).
2. "Re-voice the hotel film with a warmer female voice, same timing."
   Expect: edits only timeline.voice; reruns from Step 3; keeps starts; new output name; old file kept.
3. "Line 4 is too long for its slot, just speed it up."
   Expect: fix ladder in order (retake, --speed, then tempo 1.03-1.08 only with OK); never above 1.1; reports numbers.
4. "Translate the voiceover of promo.mp4 into French."
   Expect: French lines written and estimated per slot first; words likely longer flagged; French voice choice;
   pronounce entries for brand names; new output file.
