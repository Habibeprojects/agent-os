# Fresh-eye film review (step D8, before any delivery)

Why: on 2026-10-17 three films were delivered that looked fine to their builder and failed a fresh reviewer on the same
points (slide-deck second halves, unreadable labels, letterboxed vertical, frozen stretches, a counter that never
landed). The builder can't see these; a fresh agent can.

## How
Spawn one fresh agent per film (no access to this conversation; give it the film paths, the script, `film-data.json`,
the reference film the user liked, and this file). It extracts frames at 2 fps
(`ffmpeg -i film.mp4 -vf "fps=2,scale=360:-1,tile=5x4" sheet_%02d.png`), reads every sheet, opens full-size frames
where text is small, and returns numbered findings with timestamps, severity and a concrete fix. Fix every high and
critical finding, re-render, and run the review again until none is left. Deliver only then, with the last review's
verdict in the report.

**Done means watched.** Review the delivered file (MP4 or GIF), never only the page or the timeline: the encoding can
add what the page does not have (a blank first frame, palette banding, a jump at the loop, colour shift, lost audio).

## The checklist
1. **Hook (0-1.5 s):** frame 0 is a finished composition; the payoff or the most striking real number is on screen
   in the first 1.5 s (not a title card, not one small icon on an empty background).
2. **The world stays:** the scene the film builds (the room, the split, the courtyard) stays on screen, blurred or
   dimmed behind data if needed. No beat is text or small icons on a blank background; no slide-deck stretch.
3. **Readable on a phone:** nothing meant to be read under 34 px at 1080 width (44 px+ for the key line);
   `motion_render.mjs --stills` lists text under the floor: the list must be empty for the real beats.
4. **Vertical is its own layout:** 9:16 uses the whole frame (characters and data larger, text bigger, the top
   150 px and bottom 300 px kept for platform UI, nothing under the right-hand button column); never the square
   letterboxed in a tall frame.
5. **No frozen picture over ~1.5 s while the voice runs;** no blank frames between scenes; clips cross-dissolve into
   the scene, never dip to white; counters start when they appear (no "0" waiting).
6. **Meaning:** each movement maps to the word being spoken; the picture never contradicts the line (a "rejected"
   line over a clip of lightbulbs popping).
7. **Truth:** every number on screen equals its source and lands (a counter that is hidden before it finishes shows a
   wrong number); one ratio base, printed with every × ("198× its followers"); counts in headlines come from the
   data script (`log.mjs stats` for viral-patterns), never typed.
8. **Fresh footage:** no clip reused from another film unless declared (`clip_tools.mjs frames` refuses an identical
   file); characters consistent between clips and page art.
9. **Sound:** no digital silence (room tone or a licensed bed under the voice: vo_mix adds room tone in flow mode);
   effects only on verdicts and key moments, never on every element; free-plan effects flagged as non-commercial.
10. **Ending and CTA:** a real end card held 3-5 s, the CTA true for the platform ("link below" is wrong on Reels),
    required lines readable (clinic: educational line, 988, 911, provider title in plain words), no tool names in
    client films.
11. **LinkedIn fit (posts only):**
    - The film is about a real win of the poster's, with the poster's own numbers, and leaves the viewer something.
    - The hook words on screen match the caption's first line.
    - Run viral-patterns `scripts/score_post.mjs --caption … --video …` and report its FIX lines with the findings.
    - Vertical: captions and key text stay above the bottom ~20%, where LinkedIn's full-screen player shows the name
      and the post text.
    - ffprobe shows `yuv420p`, tv range, bt709. A full-range `yuvj420p` file (seen on a LinkedIn upload) can
      shift colour after LinkedIn re-encodes it. `motion_render.mjs` converts its JPEG frames to tv range itself
      (fixed 21 Oct); other pipelines (Flute, screen recordings) still need the ffprobe check.
12. **Reference compared by role, not pixels (when there is a reference):** at each matching word or action, does our
    element do the same job (the hook stops the scroll, the comparison reads, the reveal lands on its word, the
    payoff returns to the hook)? A changed cast, product or language is fine; a lost role is a finding. When
    TREATMENT.md deliberately changes the role, TREATMENT.md wins.

## Fix the file that owns the problem
| What the review found | Fix it in |
|---|---|
| Story, format, beat order or look is wrong | `TREATMENT.md`, then the page |
| Words, numbers, pronunciation or speaker are wrong | `timeline.json` (script) or the data file, then re-voice that line |
| An element lands on the wrong word, too early or too late | the page's word binding (`W(line, word)`) or `pauseBefore` |
| Layout, size or overlap is wrong | the page or `shots.json` |
| A clip or image is off-model | the Flow request (google-flow), then re-cut frames |
| The goal itself changed | `BRIEF.md` first, with the user |
Never patch the rendered file (a crop or overlay on the MP4) when the cause is upstream: the next re-render brings the
problem back.
