# The story serial playbook

How to make a short vertical series with characters who speak your language, using Google Flow. Written for
people. You can follow it by hand, or give the work to an AI assistant that has the `story-serial` skill. The stage
numbers here are the same as the skill's.

## Contents
- What you are making
- What you need
- What it costs
- The ten stages at a glance
- Stage 0: your choices
- Stage 1: the premise
- Stage 2: the cast and the look
- Stage 3: the series map
- Stage 4: the clip plan
- Stage 5: the script
- Stage 6: the prompts
- Stage 7: voices, keyframes and cover pictures
- Stage 8: the clips
- Stage 9: covers, edit, check, post
- When something goes wrong
- Rules that keep you safe
- Doing it with an assistant
- Checklist to copy
- Where this comes from

## What you are making
A series of 5 connected episodes, each exactly 1 minute 33 seconds (93 s), 7 minutes 45 in all. An episode is 12
to 15 clips of 6 to 10 seconds. Episodes 1 to 4 end on a cliffhanger; episode 5 ends the story. You choose the
characters (fruits, animals, objects, organs, robots, monsters, people, or a mix) and one language or dialect that
stays the same in all five episodes. A shorter one-off is possible when you want one.

## What you need
- A Google account with Google Flow (flow.google.com) and video credits.
- A subject. Stage 1 turns it into a story.
- A way to join clips: any phone or desktop editor, or the scripts that come with the skill (Python and ffmpeg).
- Someone who speaks the language natively, to read the lines aloud before you pay and to hear the film before you
  post. No tool replaces this.

## What it costs
Flow shows the price before each clip. That price is the truth; the table is what we read on 16 and 17 Dec 2026.

| | Veo 3.1 - Lite | Omni 1.2 Flash |
|---|---|---|
| Clip length | 8 s (the only length Flow offered); trimmed to 6 to 8 s in the edit | any whole second, 6 to 10 s |
| Price | 5 credits a clip on Ultra, 10 on Pro | 720p: 3 credits a second. 360p, when offered: 1 a second |
| One 93 s episode | 60 to 75 credits (Ultra) | 93 credits at 360p, 279 at 720p |
| Five episodes | 300 to 375 credits (Ultra) | 465 at 360p, 1,395 at 720p |

Add a quarter for retakes. Pictures (storyboards, portraits, keyframes, covers) cost no Flow credits, but Flow
limits how many you can draw in a day.

## The ten stages at a glance
| # | Stage | Costs video credits? |
|---|---|---|
| 0 | Your choices: characters, language, tool, credit limit | no |
| 1 | The premise: three ideas, one picked | no |
| 2 | The cast and the look: storyboards, then portraits | no |
| 3 | The series map: all five episodes, endings first | no |
| 4 | The clip plan: how many clips, how long each | no |
| 5 | The script of one episode, read aloud and approved | no |
| 6 | The prompts | no |
| 7 | Voices, keyframes and cover pictures | no |
| 8 | The clips | yes, almost all of it |
| 9 | Covers, edit, check, post | no |

Stages 0 to 7 are free. Most weak episodes are weak at Stages 1, 3 and 5, so spend your time there.

## Stage 0: your choices
Decide each one yourself; nothing is assumed.
1. Characters: one kind or a mix.
2. Language and dialect, the same for all five episodes: English, French, Modern Standard Arabic, Moroccan Darija,
   Saudi White Dialect, Iraqi Arabic, or another one named exactly.
3. Video tool: Veo 3.1 - Lite or Omni 1.2 Flash (table above).
4. Format: five episodes of 93 s, or a one-off.
5. Tone and red lines, and a credit limit for each episode, retakes included.
6. Optional: two or three series you like. Watch each one and write down what happens in the first 3 seconds,
   where the story turns, and how each episode ends. Take the structure and the timing. Never the characters, the
   plot, the lines, the name or the music.

## Stage 1: the premise
Write three one-line ideas. Keep one only if all four are true:
1. The line raises a question by itself. "A strawberry cheats on her husband with her boss, an eggplant."
2. It is a situation your audience has lived or gossiped about: an inheritance, a wedding bill, a paternity doubt,
   a stolen recipe. The characters are the costume; the situation is human.
3. Contrast: the cast is small, cute or absurd, and plays the stakes seriously.
4. Nothing about the world needs explaining in the first 8 seconds. If the viewer must learn a rule of magic or a
   history before caring, drop it.

Then pick a story shape: a format everyone knows played by your cast (a court hearing, a dating show, a wedding
negotiation), an escape, a comedy of misunderstanding, a body drama (organs or foods reacting to what a person
did), a rivalry, a mystery, a heartwarming story, a lesson, or an injustice. For your next series take a different
shape and a different world.

## Stage 2: the cast and the look
First draw 3 to 5 pictures of the whole cast together, each in a different style, and pick one. Then write one
cast card per character:
- Name: short, easy to say, from your street.
- Body: what they are, colours, eyes, one or two marks. About 50 words.
- Clothes: one outfit, forever. One colour a muted viewer can tell them by.
- Voice, in words: age, man or woman, high or low, smooth or rough, mood. "An old grandfather's voice, male, slow,
  low and a little hoarse, calm but firm."
- What they want, in five words. The opponent must be right from where they stand.

In Flow, make an image (3:4) for the first character:
```
Full-body character portrait, 3D animated family-film style (soft stylised CGI, big expressive eyes).
[NAME]: [the body description]. [He/She] wears [the clothes]. Neutral standing pose facing the camera, plain warm
beige studio background, soft even light. No text.
```
For each other character, attach the first portrait as a reference:
```
Full-body character portrait in exactly the same 3D animated family-film style, rendering and lighting as the
reference image, but a different character. [NAME]: [body]. [He/She] wears [clothes]. Neutral standing pose facing
the camera, plain warm beige studio background, soft even light. No text.
```
If a portrait reminds you of a character from a known film, change the species, the colours or the shape and draw
again. Save every portrait.

If your cast is people. A short prompt ("a young man in a green djellaba") gives the same handsome face every
time. Write each face like a casting sheet:
- exact age and build; the face shape; the eyes and lids; the brows and nose
- one thing that is not symmetrical ("the left eyebrow sits higher")
- the skin as it is ("large pores", "old acne scars") and one mark (a mole, a scar)
- never the words beautiful, handsome, perfect or model; a different age, build and face shape for each person

For a photo look that is not plastic, start with "An ordinary unedited photograph of a fictional person who does
not exist, like a frame a documentary photographer took in passing", put the person "in the open shade of a
doorway on an overcast day" with "soft flat grey daylight, even on the whole face", name the skin ("matte and dry,
uneven skin tone", two or three flaws), and end with "natural muted colours, light grain, slightly soft focus".
Never use a photo of a real person, and check that nobody looks like someone famous. With people:
- tie each name to its portrait in every keyframe ("Idir is the man in the first reference image, with exactly
  that face");
- lines that admit a wrong may be refused: Flow refused, nine times, two clips in which a man says he cheated
  someone. Write a softer version of such lines before you start, make those clips first, stop after two refusals;
- switch on the platform's AI label when you post.

## Stage 3: the series map
Plan all five episodes before writing any of them, and start from the end.
1. Write episode 5's last picture.
2. Write the four cliffhangers, from episode 4 back to episode 1. Each is a different kind:
   danger (the threat is one step away), revelation (a fact changes what everything meant), decision (two losses,
   not chosen yet), arrival (someone who should not be there), reversal (winner and loser trade places), irony
   (the viewer sees what the hero does not), mystery (an object or line nobody can explain yet).
   A cliffhanger opens a new problem. It does not repeat the old question for one more episode.
3. Write the spine:
   - what the hero wants, and what they must accept instead (they differ);
   - the opponent's reason, in their own words, 12 words or fewer;
   - one object: planted in episode 1, it changes meaning in episode 4 and decides episode 5;
   - what winning costs the hero;
   - what you ask the viewer after each episode (vote, pick a side, name the liar).
4. Give each episode its job:

| Episode | Job |
|---|---|
| 1 | The premise in the first clip, the object planted, the hardest question asked |
| 2 | The hero's first fix works for a moment, then closes a trap |
| 3 | The middle turn: the hero now looks guilty, or the goal was the wrong one |
| 4 | The lowest point: the object changes meaning, a clock starts |
| 5 | The hero chooses what they need over what they wanted; the object pays off; the cost is shown |

Every question you open must close by episode 5. The skill keeps this map in a file, `series.json`, and a script
checks it.

## Stage 4: the clip plan
93 seconds, covers included, in clips of 6 to 10 s. With the skill: `python3 scripts/plan_93s.py --tool veo-lite`
(or `omni-flash`). By hand: 12 clips, for example nine of 8 s and three of 7 s.

## Stage 5: the script
One row per clip. For 12 clips:

| Clips | What they do |
|---|---|
| 1 | Episode 1: the conflict in second 0, no intro. Later episodes: the answer to the last cliffhanger, shown in 6 to 8 s, no recap |
| 2 to 4 | What the hero wants today, and who is in the way |
| 5 to 7 | The plan meets a wall. Two characters talk to each other here |
| one of 6 to 9 | The turn: what the hero believed flips. Give it to a face, without words |
| 10 and 11 | The turn costs something now. The shortest line of the episode |
| 12 | One beat before the answer. In episode 5: the cost, then the ending |

After each clip you must be able to say "but" (something blocks it) or "so" (it causes the next one). If only
"and then" fits, cut the clip.

The lines:
- Every line does something to the person hearing it: accuses, hides, bargains, provokes, confesses. A line that
  only informs becomes a picture.
- Nobody explains the story to nobody. A secret is shown, or told to a partner who objects.
- Nobody states the lesson.
- In each episode: at least two clips where one character answers another, one line of six words or fewer, and
  one moment where a face reacts and nobody speaks.
- Mix short and long lines. Say names and relations often ("cousin", "my wife").
- Two to two and a half words a second: an 8 s clip holds 16 to 20 words. Finish half a second before the end.
- Written exactly as spoken, in the language's own letters, numbers as words, no written laugh ("ha!", "هه").
- A new camera angle or distance on every clip in the same place. Nobody leaves the frame. No clocks, screens or
  signs in close-ups.

Before you go on, answer these in a line each:
1. Swap your cast for another: does the plot change? If not, the premise is generic.
2. Does every line want something from its listener?
3. Does the hero make one choice that costs something they wanted?
4. Is more at stake in each episode than in the last?
5. Does each answer to a cliffhanger cost something?

Then read every line aloud, or have a native speaker do it, and change what nobody would say. Fix the credit limit
now.

## Stage 6: the prompts
By hand, use the templates in Stages 7 and 8. With the skill: `python3 scripts/make_prompts.py episode.json` writes
them all in `prompts/PROMPTS.md`.

## Stage 7: voices, keyframes and cover pictures
Voices. Flow can speak the lines itself, or you can add voices made outside Flow (the skill uses Gemini TTS, then
fits them to the mouth movement). Hear one line per character before going on.

Keyframes. A keyframe is the first instant of a clip as a picture, so the place, the characters and the object
are fixed before you pay. One per clip, as an image (9:16), with the portraits attached; from the second picture
in a place, attach the first picture of that place too.
```
3D animated family-film still, vertical mid shot from the waist up. [The place: light, walls, furniture, objects].
[NAME] is [one line: what they are and what they wear]. [NAME 2] is [one line].
On the left, [NAME] [pose, hands, expression]. On the right, [NAME 2] [pose, hands, expression]. [Where the object is].
Only these two characters in the picture, nobody else. Faces large and clearly visible, mouths closed or just
starting to speak. Soft stylised CGI, shallow depth of field. No text, no letters, no signs.
```
Check each one: only the right characters, the right clothes, the object once, sizes that make sense, no lettering.

Cover pictures (9:16, two variants each), drawn now so the daily picture limit does not block them later:
- Start cover: the episode's feeling in one picture. Faces large, the object between them, a calm area for the
  title.
- End cover: the cliffhanger as a picture, one second before the answer.
```
Vertical poster-style cover picture for an original 3D animated family-film story (soft stylised CGI, big
expressive eyes). [Emotional / Suspense] close-up composition, faces very large and sharp, one strong emotion on
each face, readable at thumbnail size. The top third of the picture has no character in it: only a calm, darker
background. [NAME] is [one line]. [NAME 2] is [one line].
[Who is in front and who is behind, each face's emotion, hands, where the object is].
Background, softly blurred: [the place in one sentence]. Light: [one dramatic light].
Only these 2 characters in the picture, nobody else. No text, no letters, no signs, no logo, no watermark.
```

## Stage 8: the clips
First make clip 1 only. Hear it: is it your dialect, are all the words there, does the voice fit? Play it to a
native speaker. If the model cannot speak your language after two tries with different wording, stop here: you
have spent a few credits instead of the whole budget.

In Flow, make a video: your model, 9:16, the length from your plan. Set the keyframe as the first frame, not as a
reference picture (that draws a new set every time).

One speaker:
```
No subtitles, no captions, no text on screen. One continuous shot, static locked-off camera, original 3D animated
family-film story. [The place in one sentence]. [NAME], [one line]. [NAME 2], [one line].
ONLY [NAME] speaks. [NAME 2] stays silent with the mouth closed for the whole shot.
Timeline: 0-7 s: [NAME] [one gesture] and says in [LANGUAGE]: "[the line, in its own letters]"
7-8 s: [a small silent action].
[NAME]'s voice: [the voice words]. Lip movement matches the words.
Sound: the voice clear and close, very quiet [background sound], no music.
```
Two speakers: replace the "ONLY" sentence and the timeline with
```
They speak one after the other, never at the same time; whoever is not speaking keeps the mouth closed.
Timeline: 0-3 s: [NAME] [one gesture]. ONLY [NAME] speaks, in [LANGUAGE]: "[line]"
3-7.5 s: [NAME 2] [one gesture]. ONLY [NAME 2] speaks, in [LANGUAGE]: "[line]"
```
A silent beat:
```
NOBODY speaks. Timeline: 0-2 s: [NAME] [the reaction: looks at the object, the smile fades].
```
After each clip:
1. Hear it with the script in front of you. Every word, in order?
2. Watch the mouths. Does the right character speak? Does the other stay shut?
3. Look for an object that doubles, a character that changes size, letters in the picture.
4. Good: keep it and write down the credits it cost. Not good: change the prompt words, then try once more. Never
   send the same words twice.

Never write over a clip: name retakes `clip07_b`, `clip07_c`. When four fifths of your limit is spent, stop and
decide what the rest is worth. A character will not sound exactly the same in every clip, because Flow makes the
voice new each time; redo a clip only when it sounds like another person, or use outside voices.

## Stage 9: covers, edit, check, post
Covers. Add the words yourself, in an editor or with `python3 scripts/make_cover.py episode.json`. Never ask the
image model to write the title: it misspells.
- The series title, large, the same font on every episode. A small line: "Episode 1".
- On the end cover: the question or vote for the viewer, and "Part 1 — to be continued".
- No letter on a face. Keep the words in the middle three quarters of the height. Shrink the cover to the size of
  a thumb: can you still read it?

Edit, in any editor:
1. The start cover first, for a quarter of a second, then straight to clip 1.
2. The clips in order, each trimmed to about a third of a second before the first word and half a second after
   the last.
3. Hard cuts. Dissolves make characters ghost between poses.
4. Music that fits the mood, clearly quieter than the voices.
5. The end cover for 2 seconds. The whole film: 93 seconds.
6. Export 1080x1920, 30 frames a second.

With the skill's scripts:
```bash
python3 scripts/build_edit.py episode.json out/ep1_v1.mp4
python3 scripts/assemble.py edit.json
python3 scripts/review_film.py episode.json out/ep1_v1.mp4
python3 scripts/make_preview.py out/ep1_v1.mp4
```

Check, as a person, on a phone, with sound:
- The first three seconds: would a stranger stop?
- Each voice: the right dialect, the same character from clip to clip?
- The mouths, the cuts, the edges of the frame.
- The ending: do you want the next episode?
- Both covers spelled right; the first frame is the start cover.

An assistant can measure the length, the loudness, the words and the pitch, and look at frames. It cannot hear.
The ear check is yours or a native speaker's.

Post: choose the start cover as the cover, ask in the caption the question the episode left open, and turn on the
platform's AI label.

## When something goes wrong
| What you see | What to do |
|---|---|
| "Audio generation failed" | Make the voice description plain. Take out laughs, whispers and sound words. Give the line as one simple sentence. You were not charged. |
| Flow refuses the prompt (a message about third-party content) | Your words are close to a known film. Describe the character by its role and keep "original ... story". You were not charged. |
| Words are missing | Too many words for the seconds. Cut words, or split the line over two clips. |
| The wrong character speaks | Say "ONLY [NAME] speaks" and make the speaker bigger and facing the camera in the keyframe. |
| An object appears twice | Add: "There is only ONE [object] in the scene and it stays in [NAME]'s hands for the whole shot." |
| A character is suddenly small | Write the heights in the keyframe prompt and attach an earlier good picture of the two together. |
| The place changes between clips | You used the picture as a reference. Use it as the first frame. |
| Letters appear in the picture | Start the prompt with "No subtitles, no captions, no text on screen", and check that the keyframe has no signs. |
| The generation seems stuck for many minutes | Look in the Flow project before trying again. The clip may be there already. |
| "This generation might violate our policies", with a cast of people | Does someone admit or plan a wrong in the line? Try once with the scene described plainly. Refused again: use the softer line, or let a narrator tell that moment. You were not charged. |
| Every picture fails, or "You've reached your usage limit" | That model's daily picture limit. Switch to another image model in Flow (each has its own limit), or wait. |
| A face changes during a clip | Compare the clip's last frame with the portrait. Redraw the keyframe with the face larger, then make the clip again. |

## Rules that keep you safe
- Your own characters and your own story. A series you admire can teach you structure and timing. Its characters,
  plot, words, music, name and logo are not yours to take. One viral fruit series lost about half its videos and
  stopped after using a real show's name and theme.
- No real people, and nobody who looks like one. No characters from films or games. No real brand names or logos.
- No cruelty as the joke: no humiliation of a group, no harassment, nothing sexual. A cartoon look reaches
  children. No distressed animal that is rescued at the end: platforms name that pattern.
- No invented facts. A price, a number or a health claim in a line must be true and you must know its source.
- Agree on a credit limit before you start, write down what each clip cost, and stop to decide at four fifths.
- Keep every file. A new name for every retake and every version.
- A different shape and world for each series. Platforms cut the income of series that repeat one template.

## Doing it with an assistant
With the `story-serial` skill installed, you can say:
- "Make me a series with talking vegetables." (It asks your language, tool, format and credit limit first.)
- "Give me three premises for a series about [my subject]."
- "Only write the series map, the script and the prompts. I will make the clips myself."
- "Episode 3." (It reads the series map, asks how the voices of episode 2 sounded, and opens on the answer to
  the last cliffhanger.)

It works through the same ten stages, asks before it spends a credit, keeps a list of what each clip cost, and
tells you what it measured and what only you can hear.

## Checklist to copy
```
[ ] 0. Characters, language and dialect, tool, format and credit limit chosen
[ ] 1. Three premises written; one passes the four tests
[ ] 2. Style picked from storyboards; one portrait and one cast card per character
[ ] 3. Series map: ending, four cliffhangers of four kinds, spine, object, each episode's job
[ ] 4. Clip plan: 12 to 15 clips that sum to 93 s
[ ] 5. Script: the turn, two exchanges, a short line, a silent beat; read aloud by a native speaker; limit fixed
[ ] 6. Prompts written
[ ] 7. Voices heard; every keyframe and both cover pictures drawn and checked
[ ] 8. Clip 1 heard first; then the rest, each checked, each cost written down
[ ] 9. Covers, edit to 93 s, checked on a phone with sound by a person; posted with a question and the AI label
```

## Where this comes from
- A TikTok story serial studied on 12 December 2026: 2.4 million views, 143 seconds, about 16 clips of 8 to 10
  seconds, speech on 89% of the runtime, no captions, one music bed, the secret told at second 34.
- "الميزان" (The Scale), 13 December 2026: 14 clips, 1 minute 59, Moroccan Darija, 441 Flow credits. Speech
  recognition found every scripted line.
- The same story with realistic people, 13 December 2026: 12 of 14 clips made (Flow refused the two confession
  lines), 330 credits. Nobody had judged those voices by ear.
- "Heart at 3 AM", 16 December 2026: 6 clips, 41.8 s, Moroccan Darija, body organs, Veo 3.1 - Lite with outside
  voices, 70 credits over three versions.
- "Monster Academy" episode 1, 16 December 2026: 12 clips, 93 s, Saudi White Dialect, Veo 3.1 - Lite with Flow's
  voices, 70 credits. The words were measured; no person's verdict on the voices is on file.
- The story rules of Stages 1, 3 and 5 come from a study of the viral series of 2026 and of writing guides,
  made on 17 December 2026 from press coverage, not from watching the videos. No series has been made end to end
  with these rules yet: treat the first one as a first try.
