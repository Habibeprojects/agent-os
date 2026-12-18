---
name: motion-transfer
description: Recreates the movement in a reference video - a person's body, gestures and expressions or an object's motion - on our own character or on the user himself, with a motion-control service (Kling Motion Control via Higgsfield or a reseller, Runway Act-Two or Aleph, or Wan Animate on fal.ai), then checks, stitches and labels the result. Use when the user wants our mascot or himself to move like the person in a video, to remake a trending clip with our character, or asks for Higgsfield-style motion control, character replacement or "copy this movement".
---

# Motion transfer

- **Ask before every paid run**, with the service, clip length and price; record the accepted budget in BRIEF.md.
  The service is the user's choice (Google Flow cannot do this; any other service needs his named OK).
- **Likeness, the halal way:** only the user's own face or our own characters. Never a real person, celebrity, lookalike,
  client or child without written consent; nothing indecent; never words put in a real person's mouth.
- **Re-stage, don't clone:** a creator's exact dance, performance or script is theirs. Take the idea and the kind of
  movement; change the setting, words and timing, or get permission.
- **Label it:** "made with AI" in the caption plus the platform's AI label. Keep the source files and a note of tool and date.
- **The user signs in himself** to any service; keys only from the environment (e.g. `FAL_KEY`), never in chat.

## Needs
- The video studio (`animation videos/`): `source tools/env.sh` (ffmpeg, yt-dlp, scenedetect).
- The `google-flow` skill for the character image; an account or API key on the chosen service.

## Files
- [references/services.md](references/services.md): which service for which job, prices and inputs, open source,
  failure modes. Research behind it: `agent-os/audits/motion-transfer-research-2026-11-20.md`.

## Workflow
Copy and tick:
```
- [ ] 1. Brief (video-director): what moves, whose character, platform, budget, the rights check of the reference
                                                                                  -> rights unclear: re-stage or ask
- [ ] 2. Reference: download only with OK (yt-dlp), cut to 3-10 s pieces with one person, steady camera, visible
         hands (scenedetect for cuts); contact sheet of each piece                 -> unusable piece: drop or reshoot
- [ ] 3. Character image in Flow: full body, same pose and framing as the piece's first frame, plain background
- [ ] 4. Price the run (services.md, the service's own page); ask; run 2-3 takes per piece
- [ ] 5. Contact sheet per take: identity stable, hands, proportions, no extra people  -> fails: another take, shorter
         piece, or a better-matched character image (back to 3)
- [ ] 6. Stitch picks with ffmpeg; add voice, music, captions in the owning skill (motion-film or long-to-shorts)
- [ ] 7. Deliver with the AI label line, credits spent, takes rejected and why; PROGRESS.md updated
```
Browser route: drive the service in the user's Chrome (Claude in Chrome), you sign in; read the price on its confirm
screen before generating. API route: a small script per service with the key from the environment.
