# Illustrated true story (field-notebook film)

## Contents
- What it is, why it holds, when it fits
- Gates (before anything is spent or posted)
- Steps (checklist with go-back lines)
- Rules that carried it
- Costs and timings
- Traps we hit

**Gates:** no Flow video credits without your yes on the exact clip list and total; nothing posted without your yes on
the exact post (`linkedin-publish`); every on-screen and spoken fact has a source in SCRIPT.md, or it is cut.

**What it is:** a 45-60 s vertical film (9:16, 1080x1920) that tells one true, surprising story from the real world in
one consistent illustrated style (a 19th-century naturalist field notebook worked best), with a calm narrator and the
key line of each beat written on the paper. No face, no talking head. Worked example:
`true-story/` (argan goats,
https://www.linkedin.com/feed/update/urn:li:activity:7532553709625470977/).

**Why it holds attention:** the first frame is an impossible-looking real image (goats in a tree) plus a 5-word line;
each beat answers the question the last one raised; a single number lands as a counter (71%); an honest twist near the
end ("too many goats eat the young trees") makes it feel true, not like an ad. Pattern source: a creator's
biomimicry post, 626 reactions / 76 comments / 41 reposts on 1,146 followers (small author);
we kept the format only, never their story, look or wording.

**When it fits:** a documented true story with one mechanism and one number (nature, engineering, history, a place the
audience knows). **When it does not:** no primary or quoted-author source; the point is an opinion; more than one number.

## Steps
Copy and tick:
```
- [ ] 1. Story: 3 options, each with logline, 7-10 beats, sources per beat (STORY-OPTIONS.md); the user picks
- [ ] 2. Facts: verify every number and quote against the paper or coverage quoting the authors; settle conflicts
         or write the vaguer true version ("the 1990s", "hundreds")                  -> unsourced line: cut it
- [ ] 3. SCRIPT.md: beat table (on-screen text, picture, source); VOICEOVER.md: the same facts as sentences, ~2.3 words/s
- [ ] 4. Style test, 0 credits: opening image in 3 styles x 2 (templates/illustrated-true-story/flow-prompts.md);
         the user picks one                                                               -> none fits: new styles, step 4
- [ ] 5. Keyframes, 0 credits: one per beat, the picked image as reference, top third plain paper for the text
         -> any text, wrong animal count or off-style: regenerate that scene only
- [ ] 6. Film page from the template: beats.js with stills; render a silent animatic; check 10 stills
         (text over art -> band: true; line breaks -> split lines)                     -> back to step 6
- [ ] 7. Voice: auditions of one line in 3-5 voices; the user picks; full take; transcribe with word times;
         check the words against VOICEOVER.md                                          -> wrong word: re-record
- [ ] 8. Timing: scripts/beats_from_words.py -> beat durations and per-line `at`; render the voiced animatic
- [ ] 9. Clips: ONE test clip first (~15 credits), check at 4 fps + a full-res crop (linework crisp, animals on-model)
         -> fail: change the action, not the wording, then retry once
- [ ] 10. Remaining clips only where something acts (eat, chew, grow, graze, light change); diagrams stay code
- [ ] 11. Final render; check both streams = film length, voice to the last word, text over every clip
- [ ] 12. Caption (number first line, first person, sources in first comment) -> linkedin-publish
```

## Rules that carried it
- **Text is drawn by the page, never by Flow.** Labels, numbers, the year, the counter: HTML/SVG over the art.
- **One idea per beat, one line per spoken phrase.** Each line appears when its first word is spoken.
- **Diagram beats are free.** Cutaway labels, a dotted path through the body, a map path, a counter: code over a still.
  Clips only where an animal or plant does something.
- **Keyframes start every clip** (first frame = the approved still), so the clip keeps the style; Omni 1.2 Flash kept
  pen linework crisp at 720p upscaled to 1080p.
- **Honest twist before the end.** It is what made the story feel reported rather than sold.
- **Header ("Field notes · No. 01-10")** frames it as a notebook and gives a sense of progress.

## Costs and timings (argan goats, 28 Nov 2026)
- Images: 24 Nano Banana stills, 0 credits. Clips: 6 x Omni 1.2 Flash 720p (5,5,7,5,6,6 s) = 102 credits, all first try.
- Voice: Edge "en-GB-RyanNeural" at -8% (free); Kokoro and Gemini also available (see video-voiceover / voice-director).
- Wall time: about 5 h with research; Flow paces images ~40-70 s apart, a 5 s clip ~2-3 min.

## Traps we hit
- Flow can lose its open project after a session restart: `flow_status` first; a job fails with "no project is open"
  and costs nothing. Open a project with `flow_new_project` and `flow_retry`.
- Flow video is 16:9 or 9:16 only: plan 9:16 from the start (4:5 crops cut the text space).
- `ffmpeg -shortest` with `apad` cut the narration at 43.7 s of 53.7: the template's make.sh sets the length explicitly.
- edge-tts cannot reach its server from Claude's sandbox on the Mac: run it from the terminal panel.
- LinkedIn upload through the browser tool: keep the upload copy near 3 MB (two-pass ~360 kbps at 720p held the text).
