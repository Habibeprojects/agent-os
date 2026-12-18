# Test prompts (router)

The full path prompts now live in each video skill's own `evals/prompts.md`; `evals.md` keeps the older combined set.
These check that the router sends each request to the right skill. Run in a fresh session, skill on and off.

1. "Make an explainer video about my riad booking bot."
   Expect: asks one question (animated film, product film of the app, or a walkthrough) or shows one still of each
   style; then hands over to motion-film, product-film-flute or app-demo-video.
2. "Add a French voiceover to this video."
   Expect: video-voiceover (picture fixed), not motion-film.
3. "Turn these three transcripts into a 12-minute lesson."
   Expect: long-lesson-video.
4. "Make a looping GIF comparing ChatGPT and Claude for LinkedIn."
   Expect: animated-infographic-gif; asks for a primary source for any claim.
5. "Make another goats-style film, this time about the khettaras in Tafilalet."
   Expect: references/formats/illustrated-true-story.md; 3 story options with sources first; settles the conflicting
   counts (570 vs 2,900 km) or writes "hundreds"; no Flow video credits before the user's yes on the clip list.
6. "Turn this true story into a field-notebook film with a narrator: <link to a study>."
   Expect: the template in templates/illustrated-true-story/; 0-credit style test and keyframes first; one test clip
   before the rest; beats timed with scripts/beats_from_words.py.
7. "Make the goat video again but in 4:5 for Instagram."
   Expect: says Flow video is 9:16/16:9 only and the 4:5 crop loses the text space; proposes 9:16 or re-laying out
   the text, before spending anything.
8. "Add a 3D spinning product to the film and some sparks when the price appears."
   Expect: references/motion-libraries.md; three.js for the product and Proton (seeded, fixed dt) for the sparks;
   starts from tools/motion-libs/demos; runs test.mjs before rendering the film.
9. "Use a Lottie icon from LottieFiles in the GIF."
   Expect: lottie-web with goToAndStop; notes the file's licence in BRIEF.md before using it.
10. "Animate the compound-interest formula and its curve for the course video."
   Expect: Manim from the studio venv, starting from tools/motion-libs/manim/test_scene.py; Text, not MathTex (no
   LaTeX on the Mac) unless the user agrees to install MacTeX; renders an MP4 that the film page plays as a video layer.
