---
name: google-flow
description: "Makes consistent illustrations, character and icon sheets, and short animated video clips in Google Flow (flow.google.com: Nano Banana images, Omni 1.1 Flash and Veo video) through the user's browser, on their Flow plan credits. Keeps characters the same across clips (character sheet first, every later clip started from a saved frame), cuts sheets into transparent parts, times clip actions from contact sheets, and hands frames to a motion film. Never uses the Gemini API for images or video (that API is for voice only). Use when the user wants unique art, mascots, icons or props for a video or page, an animated clip or \"Flow animation\", Omni, Veo or Nano Banana, image-to-video from a frame, or the Flow look without stock assets."
hooks:
  PreToolUse:
    - matcher: "Bash|PowerShell|Write|Edit"
      hooks:
        - type: command
          command: "node \"$HOME/.claude/skills/google-flow/scripts/guard_policy.mjs\""
---

# Google Flow (images and animated clips)

## Rules that always hold
- **Google Flow only, in the browser.** The user's rule (2026-10-10): the Gemini API is for the voice only; every
  image and video comes from flow.google.com. A hook blocks Gemini API calls to image or video models. No other
  image/video service either, unless the user asks for it by name.
- **Credits are spent only through Flow's confirm card.** Keep Agent settings → "Confirm before generating =
  Always"; read the credits on each card, click **Approve**, never **Always approve**. Before a batch, tell the user
  the plan and its credits ("4 clips: 6 s + 3 × 4 s ≈ 31 credits"); report what was spent (refunds included) at the end.
  The accepted plan goes into the project's BRIEF.md ("Money agreement") and each spend into PROGRESS.md, so another
  chat continues under the same limit (templates: explainer-video kit, `templates/project/`).
- **The user signs in themselves** (never type a password). **Ask before downloading**, naming the files.
- **Same characters every time:** the character sheet is made first and attached to every image prompt; every clip
  after the first starts from a **saved frame** of an earlier clip; prompts name each seat and who acts ("ONLY the
  RED character at front-left"). Without this, characters drift and actors swap (both measured).
- **No text in generated media.** Flow's models garble words and numbers: names, numbers, quotes and captions are
  drawn by the film page on top. Real platforms get generic icons, no trademarks, no real people.
- **Never overwrite** a downloaded file: new name per take (`c3_skeptic_b.mp4`).
- **Blocked is a stop, not a detour.** When Flow cannot be used, follow "When Flow is blocked" below: say so at once, never swap in another image source without the user choosing it, and never deliver a mix of Flow and non-Flow images without labelling which is which.

## Needs
- A Flow plan on the user's Google account (Pro measured) and a browser tool: Claude in Chrome on the user's browser
  (Edge "Browser 1" here) or the built-in browser pane. Optional on Windows: the Windows-MCP server for native file
  pickers, downloads and the Tools builder; it takes over the user's screen (references/browser.md, last section).
- **ffmpeg + ffprobe** on PATH: `winget install Gyan.FFmpeg` (Windows), `brew install ffmpeg` (macOS), `sudo apt install ffmpeg` (Linux).
- **Node.js 18+** for `clip_tools.mjs` (built-in modules only). **Python 3 + Pillow** for cutting sheets: `pip install pillow`.
- Smoke test, offline: `node $HOME/.claude/skills/google-flow/evals/test_scripts.mjs`

## Files
Paths are relative to this skill folder; in commands write `node $HOME/.claude/skills/google-flow/scripts/...` and
run from the project folder.
- [references/browser.md](references/browser.md): driving flow.google.com: settings and credits, references with the
  arrow keys, Save frame, downloads (1080p upscaled), freezes, uploading a local file.
- [references/prompts.md](references/prompts.md): sheet and clip prompt templates and measured failure → fix pairs.
- [scripts/clip_tools.mjs](scripts/clip_tools.mjs): `probe`, `sheet` (contact sheet + time legend), `frames` (cropped JPEG
  sequence + manifest for a film page), `lastframe` (a still to upload when a frame wasn't saved in Flow).
- [scripts/cut_sheets.py](scripts/cut_sheets.py): cuts a sheet into transparent PNGs (`--tol`, `--inset`, `--whole`, preview.png).
- [scripts/guard_policy.mjs](scripts/guard_policy.mjs): the hook above (Flow only for images and video).

## Pick the job
- **Art only** (characters, icons, props, one scene image) → Workflow A.
- **Animated clips** for a film → Workflow A first if there is no character sheet yet, then B, then C.
- **Changing a clip** (wrong actor, wrong action) → B6-B7 for that clip only; earlier clips and their saved frames stay.

## Workflow A: an asset set (characters, icons, props)
Copy and tick:
```
- [ ] A1. List what the film or page needs: each character (role, colour, prop), each icon/prop, one scene image
- [ ] A2. Flow settings: image 1:1, ×2 variations, Nano Banana 2.1; character sheet first (references/prompts.md)
- [ ] A3. Icon/prop sheets "in exactly the same style", character sheet attached; scene image the same way
- [ ] A4. Check each sheet: same style, plain background, no text, items not touching      -> if not, back to A2/A3
- [ ] A5. Ask, then download the chosen variations at 2K; copy into the project (assets/flow/)
- [ ] A6. Cut: python cut_sheets.py <sheet> <cols> <rows> <names> <outDir>; read outDir/preview.png
- [ ] A7. Holes in white objects -> --tol 6; slivers of neighbours -> --inset 40; stray bits -> --whole  -> back to A6
```

## Workflow B: animated clips
Copy and tick:
```
- [ ] B0. Look for clips and saved frames the Flow project already has: reuse beats a new spend
- [ ] B1. Meaning first: which beats need characters acting (clips) and which need exact numbers (film page)
- [ ] B2. Length per clip = what the action needs (Flow offered 4 s and 6 s; 4 s for one action, 6 s for six arrivals)
- [ ] B3. Flow settings: video 16:9 (or 9:16), ×1, Omni 1.1 Flash. Clip 1 from the character sheet + scene image,
         action "inside the central square of the frame"
- [ ] B4. Ask, download clip 1 (1080p upscaled), clip_tools.mjs sheet <clip> --fps 6 --aspect 1:1: on-model, right action
         -> if not, retry once (B3)
- [ ] B5. In Flow: open clip 1, jump to its end, Save frame = the FIRST FRAME of every later clip
- [ ] B6. Each later clip: saved frame attached + seats named + "ONLY <who> acts" + who must NOT act (sheet as an
         extra reference only when a character is not in the frame); a prop owned by another character: say where it comes from
- [ ] B7. Download, sheet: right actor, right action, no text   -> wrong actor: name seats harder, back to B6
- [ ] B8. Read action times off a 6/12 fps sheet (landings, hits, the cheer): list them for sound cues and timing
```
Two failed takes of the same beat: change the approach (simpler action, calmer verbs, fewer actors), not the wording
again. Omni 1.1 Flash acts scenes out; Veo Lite (the only model Flow's Extend offers) moved characters very little.

## Workflow C: into a film
1. Frames for each clip: `node $HOME/.claude/skills/google-flow/scripts/clip_tools.mjs frames assets/flow/video/c1.mp4 motion/public/flow/c1 --aspect 1:1`
   (1080p upscaled downloads crop to a sharp 1080 square; 9:16 films use the same square in the tall frame, or 9:16 clips).
2. The film page plays them with `flow-layer.js` from the `explainer-video` skill (motion starter): windows keyed to
   spoken words, scene sounds inside a clip dropped, clip action times as cues. Its path D owns the rest.
3. Keep the downloaded clips in the project (`assets/flow/video/`) next to their sheets, for re-cuts.

## When Flow is blocked
On 2026-11-09 Flow stopped after the cover image and the rest of a 19-page brochure was finished with free-licence photos. So that the user decides that swap, not Claude:
1. Name the block from what the page shows: sign-in or "unusual traffic" wall, credits used up, daily limit, page frozen (references/browser.md, "When the page freezes"), or the site not opening in this browser.
2. One retry, in the other browser if there is one (Claude in Chrome <-> the built-in browser pane). A sign-in, CAPTCHA or "unusual traffic" wall is never retried or bypassed: the user clears it himself.
3. Still blocked: stop generating, send a push notification, and tell the user in three lines: what blocked, what is already made (file names), what is still missing (count). Then offer the choices: (1) wait, he clears the block and says "continue"; (2) finish with his own photos or free-licence photos, labelled as such; (3) another service, only if he names it.
4. Go on with the parts of the job that need no images while waiting. Resume from the saved frames and sheets, never from zero (Workflow B0).
If the user is away and the deadline is his, choose (2), and put the Flow / not-Flow split at the top of the report, not at the bottom.

## Deliver
Say: every file made (and which takes were rejected and why), the action times found, and the credits spent from the
confirm cards (refunds for failed takes included). Name anything not checked (Claude can't hear Flow's generated
audio; films drop it and add their own sound).
