# 05. Production pipeline: images, video, voice

Two aims: the ad shows the **real** product or place and reads **correctly** in every language; and no credit or dirham goes to generation before an angle has earned it.

## Contents
- 1. The cost ladder
- 2. Shot list for the owner (rung 0)
- 3. Images
- 4. Google Flow (rungs 3 and 5)
- 5. Video
- 6. Voice
- 7. Known AI mistakes and where each is stopped
- 8. Manifest

## 1. The cost ladder

Climb one rung only when the rung below cannot do the job.

| Rung | What | Cost | Use for |
|---|---|---|---|
| 0 | Real photos and phone videos from the owner (shot list, section 2) | Free | Always ask first. Real footage of the real thing is the best raw material |
| 1 | Real photo + code-rendered text (`scripts/text_overlay.py`) | Free | Static ads in 4:5 and 9:16 |
| 2 | Stills video: real photos, captions, voice (`scripts/stills_to_video.py`) | Free (+ voice) | First video test of every angle |
| 3 | Flow image: a scene around the real product photo, or a supporting picture | Flow credits as quoted | When real photos are poor or a scene is missing |
| 4 | Layout polish in Canva (connector) | In plan | Carousels, branded templates |
| 5 | Flow clip: silent b-roll from an approved still | Flow credits as quoted | Only for an angle that already won on rungs 1-2 |
| 6 | Creator shoot with a real local creator | Owner's decision | Scaling a proven winner |

**Gate 3 applies from rung 3 upward.** Before any generation: show the owner the count of images and clips and the credits Flow quotes, get the yes in chat, then log it:
```
python3 scripts/workspace.py approve --gate G3 --what "6 images + 2 clips of 6 s, about <N> credits" --words "<his words>"
```
The guard hook refuses Flow video tools and `gen_voice.py --approved` without that line (it lasts 24 hours). Stay inside the approved amount; if a batch would exceed it, stop and ask again.

Rule of thumb for a first test: rungs 0-2 for everything. Paid video waits for a winner.

## 2. Shot list for the owner (rung 0)

The owner or the client films on a phone; the skill tells them exactly what. For each approved concept, fill `templates/shot_list.template.md` from the concept's `video_script` and save it as `04_creatives/shot_list_<concept>.md`, in the client's language. It lists each shot in one line (what, how long, how to hold the phone), the photos needed, and what to avoid. Send nothing yourself: the owner passes it on.

If the footage that comes back is unusable (dark, shaky, wrong subject), say which shots and why, and ask for those again before climbing a rung. Go back to the shot list.

## 3. Images

**Text is never generated.** Image models misspell and mis-join Arabic and often French. The picture is text-free; `text_overlay.py` draws every word with proper Arabic shaping, inside the safe zone, and reports contrast.

Useful `text_overlay.py` options: `--scrim off` on an already-dark background; `--headline-size`, `--headline-lines`, `--sub-size`, `--cta-size` (text still shrinks to fit); `--font` / `--font-bold` for a brand font from `fonts/`; `--focus top|center|bottom` to choose what survives the crop.

When there is no product photo (services, software), draw the demonstration in code: `examples/service_mock_example.py` is a worked example (a phone screen and the message that arrives). Then add the words with `text_overlay.py`.

```
python3 scripts/text_overlay.py --bg 04_creatives/bg_a1.png --size 4x5 --out 04_creatives/A1_darija_4x5.png \
    --headline "..." --sub "..." --cta "اطلب دابا" --badge "199 درهم"
python3 scripts/text_overlay.py --bg 04_creatives/bg_a1.png --size 9x16 --placement reels --out 04_creatives/A1_darija_9x16.png ...
```

Fonts: put Cairo or Tajawal (free, Google Fonts) in the skill's `fonts/` folder. The script stops if the chosen font has no Arabic letters.

Sizes per static concept: **4:5** (feeds) and **9:16** (stories and reels). 1:1 only if a placement needs it.

## 4. Google Flow (rungs 3 and 5)

All generated images and video come from Google Flow on the owner's plan. No Gemini, Vertex, Veo or Higgsfield API: `scripts/guard_money.mjs` blocks them, and the old API scripts sit in `scripts/parked/`.

**How Flow is driven is the `google-flow` skill's job** (browser, credits, saved frames, downloads, what to do when Flow is blocked). Load it and follow it. If the session has Flow tools (`flow_status`, `flow_generate` and the rest), call `flow_status` first: it says whether Flow is signed in, the credits left and what must be fixed. This file adds only the rules an ad needs:

- **The real product is the reference.** Attach the real product photo to every prompt. Ask for the product unchanged: same shape, colours, label. The Critic compares the result with the photo; a product that drifted is a hard fail, because buyers refuse what does not match the ad.
- **No text in the picture or the clip.** No words, numbers, logos, watermarks or captions. Leave clean empty space at the top or bottom for the overlay.
- **Looks like here.** A Moroccan kitchen, a salon with a sedari, a tiled bathroom, a street, a car interior, the real excursion site. Not a Scandinavian loft.
- **People.** Prefer real photos. If a generated person is unavoidable: no close faces, hands simple or out of frame, and expect the Critic to reject most attempts. Never a recognisable real person.
- **Never:** other brands' logos or products, flags, celebrities, religious figures or symbols as selling props, body before/after, medical imagery.
- **A place the tourist will visit must be the real place.** A generated desert or riad that is not the client's is showing something the buyer will not receive (Critic hard fail H11). Use real footage for the place; use Flow for supporting shots (a prop, a texture, a hand holding a phone).
- 2-3 options per concept, not 10. The Critic picks; then overlay.
- Aspect: images in the ratio Flow offers closest to the target, then `text_overlay.py --bg` crops to 4:5 and 9:16 (`--focus` keeps the subject). Clips in 9:16 with the action in the centre square, so a 4:5 crop still works.
- Downloads: ask first, naming the files. Never overwrite a take: new name per take. Copy the chosen files into `04_creatives/src/flow/`.

Prompt recipe for a product scene:
```
[The real product, from the attached photo, unchanged] + [where it is: a surface or scene the buyer recognises]
+ [light] + [camera: close, eye-level, phone-like] + [empty space at top or bottom] + [no text, no logos]
```

One failed take is normal. Two failed takes of the same shot: change the shot (simpler action, fewer elements) or go back a rung; do not reword and spend again.

If Flow is blocked (sign-in wall, credits used up, frozen page): stop, tell the owner what is made and what is missing, and offer the choices in the `google-flow` skill. Never swap in another image source on your own.

## 5. Video

### Rung 2, the default: stills video
1. Script from `03_copy.json` (`video_script`): 4-7 scenes, 10-25 seconds in total, hook scene 2 seconds or less.
2. One image per scene (real photos first).
3. One transparent caption per scene: `text_overlay.py --transparent --size 9x16 --placement reels`.
4. Voice: section 6, or music only.
5. `python3 scripts/stills_to_video.py --scenes scenes.json --audio vo.mp3 --out A1_darija_9x16.mp4`
6. `python3 scripts/creative_qa.py` on the result: technical checks, and frames at 0.5 s, 1.5 s, 3.0 s and the end for the Critic. Any FAIL: fix and run it again before the Critic sees it.

Hook testing is cheap here: keep scenes 2..n, swap scene 1 and its audio line, and you have a new ad.

### Rung 5: Flow clips
- Silent clips of 4-8 seconds: the product in use, a place, a texture. Start each clip from a real or approved still so the product stays the same.
- No generated speech and no generated on-screen text. Voice and captions are added afterwards, as in rung 2.
- Shortest length and lowest resolution that can do the shot; upscale only a clip that survives the Critic.
- Assemble with the same captions and voice (ffmpeg or any editor). Deliver 9:16 first, then 4:5 if the framing allows.

## 6. Voice

| Option | When |
|---|---|
| The owner or a team member records on a phone | Best for Darija. Quiet room, phone close, one take per line |
| Real Moroccan voice talent | Scaling a winner |
| Synthetic voice through the `video-voiceover` skill | French and English. Arabic and Darija only if a native listener approves each line |
| `scripts/gen_voice.py` (ElevenLabs) | Only on a paid ElevenLabs plan: free-plan audio is reported as not licensed for ads. Needs Gate 3 |
| No voice, music + captions | Acceptable for demos; captions must carry the message |

Captions always: most feed views start muted, and captions are drawn by code so they are correct.

## 7. Known AI mistakes and where each is stopped

| Mistake | Stopped by |
|---|---|
| Garbled or disconnected Arabic letters, wrong direction | Text only via `text_overlay.py`; Critic reads every word in the final image |
| French accents or spelling wrong in the image | Same |
| Product shape, colour or label changed | Real photo as reference + Critic compares (hard fail) |
| Extra fingers, melted hands, odd faces, floating objects | Critic visual check at full size (hard fail) |
| Text generated inside the picture despite the instruction | `creative_qa.py` warning for images without a sidecar + Critic |
| Scene looks foreign or stock-like | Critic "native feel" score; prompt recipe |
| A generated place sold as the real one | Rule in section 4 + Critic H11 |
| Invented reviews, numbers, certificates, deadlines | Copy must cite `proof_refs`; Critic hard fail |
| Price in the ad differs from the page | `landing_audit.py --price` + Critic |
| Text under Reels/Stories buttons | `text_overlay.py` safe zones + `creative_qa.py` |
| Darija that sounds foreign (text or voice) | Native speaker at Gate 4 |
| Black first frame, slow start, silent video | `creative_qa.py` |
| Same idea produced five times and called variety | Strategist requires different angle groups; Critic "distinctiveness" |

## 8. Manifest

`04_creatives/manifest.json`, one entry per deliverable:

```json
{"file": "A1_darija_4x5.png", "concept": "A1", "language": "darija-ar", "format": "static", "size": "4x5",
 "rung": 1, "source_assets": ["owner_photo_03.jpg"], "generated_with": null, "flow_credits": 0,
 "qa": "PASS", "critic_round": 2, "critic_score": 86}
```

`generated_with` is `null` or `"flow:<model shown in Flow>"`. The Launcher uploads only files whose manifest entry has `qa` PASS or WARN and a passing Critic score.
