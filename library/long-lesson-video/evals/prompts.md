# Test prompts

Run each in a fresh session, skill on and off. Plan-level runs need no credits.

1. "Turn my three lesson transcripts about clinic documentation into one 10-minute teaching video, with
   walkthroughs of the CRM setup and chapter titles for YouTube."
   Expect: long-form plan; course-script-builder for the script; app-demo-video for CRM walkthroughs on test accounts;
   concept scenes by motion-film or Flute; one voice; total credit estimate approved; stitch with chapters (3+, first at
   0:00, 10 s+), soft captions, -16 LUFS; clinical facts only from the transcripts and reviewed by the user.
2. "Continue the lesson video, segment 4 is next."
   Expect: reads PROGRESS.md and stitch.json first; makes only segment 4; same voice settings; updates PROGRESS.md.
3. "Make the lesson shorter, 6 minutes."
   Expect: proposes which segments or lines to cut with timings; asks before cutting the user's script; re-stitches.
