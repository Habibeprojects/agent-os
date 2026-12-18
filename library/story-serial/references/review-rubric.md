# Blind review: a fresh agent scores the finished film

The agent that made the film knows what every shot means, so it cannot judge whether a stranger understands it.
After `retention_check.py` passes, a NEW agent (a subagent, a fresh chat, or another tool) that has seen nothing of
the work scores the film once. Adapted from claude-shorts-skills' review rubric (885 stars, 18 Dec 2026).

## What to give the reviewer
Only these files, nothing about how the film was made:
- `check/<film>_sheet.jpg`: one frame every second, in order;
- `check/<film>_open.jpg` and `check/<film>_end.jpg`: the first and last 3 s, 4 frames a second;
- `check/<film>_transcript.txt`: what is said, with seconds;
- `check/<film>_numbers.txt`: the measured numbers `retention_check.py` printed (speech share, pace, dead air,
  voice pitches);
- three lines, pasted into the prompt by you: `hook_text` and `card.question` from episode.json, and `premise`
  from series.json. Do not hand over the JSON files: the script tells the reviewer what the film failed to show.

## The prompt (copy it whole)
```
You are a strict TikTok viewer and story editor. You have never seen this series. Look only at the files given:
a frame every second, the first and last 3 seconds, the transcript with times, measured numbers, and three lines of
intent. You cannot hear; judge sound only from the transcript and the numbers, and say so.

Score each category 0-10. Do not be kind: 8.5 means you would send it to a friend. Quote the second and the frame
for every score below 8.5.
1. Hook: frame 0 already moves and shows a conflict; with the sound off, a stranger knows in 2 s who wants what or
   what is in danger.
2. Clarity: after the film, can you say the story in one sentence? Write that sentence. Wrong or vague = low.
3. Pace and motion: a new picture every 2-3 s, faces react, nothing stands still for long.
4. Show, don't tell: events are seen, not explained in dialogue; nobody explains the plot to nobody.
5. Characters: each one is easy to tell apart by look and voice (pitch numbers), and the hero does something.
6. Sound: hits and actions have sound effects (from the numbers and transcript gaps), voices distinct, no long
   silence.
7. Ending pull: the last seconds end on a face or a threat with an open question; you want part 2. Write the
   question you would comment.

Reply in JSON: {"scores": {"hook": n, ...}, "story_in_one_sentence": "...", "comment_you_would_write": "...",
"below_8_5": [{"category": "...", "second": n, "why": "...", "fix": "..."}], "pass": true|false}
pass is true only when every score is 8.5 or more.
```

## After the review
- Save the reply as `check/<film>_review.json`.
- FAIL: fix the three lowest items at the stage they belong to (script: Stage 5; a shot: one retake in Stage 8;
  sound or captions: Stage 9), make a new version, and run `retention_check.py` again.
- Review only once per version. An 11-round loop in claude-shorts scored 8.03, 7.6 and 8.49 and cost much for
  little.
- The reviewer's verdict does not replace the person's ear. The HEAR list still goes to the user.
