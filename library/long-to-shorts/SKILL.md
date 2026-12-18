---
name: long-to-shorts
description: Turns a long video (a talk, lesson, webinar, podcast or product tour) into vertical shorts for Reels, TikTok, Shorts and LinkedIn - transcribes it with word times, picks the strongest self-contained moments, cuts them, optionally removes dead air, reframes 16:9 to 9:16 following the speaker's face, burns word captions and checks each short on a contact sheet. Use when the user wants clips, shorts, reels or highlights from a long video, or asks to repurpose a recording for social media.
---

# Long video to shorts

- **Only footage the user owns or has permission to use.** Client footage needs the client's OK; never clip someone
  else's channel, game footage or a film to repost. Never post: publishing goes through `linkedin-publish` or the user.
- **Moments stand on their own and stay true.** A cut never changes what the speaker meant (no splicing two halves of
  different sentences into a new claim). Titles and captions use the speaker's words.
- **Clinical or client content** (a clinic client's practice): no patient details on screen or in captions; the client approves the clips.
- **Never overwrite**: every run writes to a new `--out` folder.

## Needs
- The video studio tools: `source "<animation videos>/tools/env.sh"` (ffmpeg with libass, faster-whisper, OpenCV,
  auto-editor). Check with `bash tools/doctor.sh`. Elsewhere: `pip install faster-whisper opencv-python-headless auto-editor`
  and an ffmpeg with libass.
- First transcription downloads the whisper model (about 460 MB into `tools/models`). On the Mac, Claude's sandbox
  cannot download it or reach Hugging Face: run the transcription in the user's terminal (`run_in_terminal`).

## Files
- [scripts/transcript_view.py](scripts/transcript_view.py): words.json to a timed, one-sentence-per-line transcript.
- [scripts/make_shorts.py](scripts/make_shorts.py): `shorts.json` to finished shorts (cut, `--trim-silence`,
  `--reframe auto|face|fit|center|none`, `--captions burn|srt|none`, `--names`), a contact sheet per short and
  `summary.json` (layout used, face share, caption words).
- [references/picking-moments.md](references/picking-moments.md): what makes a moment work, length, hooks, examples.
- Word times: the explainer-video kit's `scripts/transcribe_words.py`. Project notes: kit `templates/project/`.

## Workflow
Copy and tick:
```
- [ ] 1. Brief: source, owner/permission, platform, how many shorts, length, captions style   (BRIEF.md)
- [ ] 2. Words: transcribe_words.py <video> words.json --lang <xx>; transcript_view.py words.json
- [ ] 3. Pick 3-10 moments (references/picking-moments.md); write shorts.json; show the list to the user
                                                                                    -> user changes: back to 3
- [ ] 4. Look at one source frame: burned-in subtitles already? then --captions srt (or none). Names in the talk?
         --names "Acme Studio,Sam". make_shorts.py shorts.json --out shorts-v1 [--trim-silence]
                                                                                    -> an error: fix the input, rerun into a new --out
- [ ] 5. Read every <id>_sheet.png: face in frame, captions readable and not cut, no black frames,
         first second strong; summary.json face_found_share                         -> a miss: adjust start/end or --reframe center, back to 4
- [ ] 6. Captions: read <id>.srt against the transcript (names, numbers)            -> wrong word: fix the .ass, re-burn, back to 5
- [ ] 7. Deliver: files, the moment list with source times, what was not checked (audio); a caption draft per short
```

### Notes
- `--reframe auto` follows the face when one is found in 40% or more of samples, else uses `fit` (the whole frame
  over a blurred fill), which suits screen recordings and slides: on one product tour faces were
  found in 0-26% of samples and a crop cut the screen and its subtitles; fit kept both. The face crop uses OpenCV's
  offline detector and was tested only on a cartoon presenter so far: check its sheet closely on real people.
- `--trim-silence` shortens pauses, so the short no longer matches the source times; captions are made after it, so
  they stay in sync.
- Claude can't hear: say so, and name the words to listen for (names, numbers, brand words).
