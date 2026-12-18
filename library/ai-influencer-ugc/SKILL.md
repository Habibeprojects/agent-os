---
name: ai-influencer-ugc
description: Builds consistent AI influencers and sound-designed AI UGC video ads end-to-end using Antigravity, Google Flow (Nano Banana 2.1 images, Omni 1.1 Flash and Veo 3.1 video), and the user's existing skills (voice-director, video-director, explainer-video, app-demo-video, long-to-shorts, viral-patterns, postiz) with zero extra paid SaaS subscriptions. Runs forensic Character DNA design, neutral Base Portrait locking, a 10-12 image Character Bible, iPhone-native scenes, two-reference product placement, custom voice auditioning, one-pass native-audio or multi-scene talking videos, four-category consistent B-roll, three-layer audio mixing, and client hand-off packaging. Use when the user asks to create an AI influencer, build a consistent AI character or Character Bible, produce AI UGC ads or product-placement reels in Google Flow, or turn a product/service into recurring UGC demos.
hooks:
  PreToolUse:
    - matcher: "Bash|PowerShell|Write|Edit"
      hooks:
        - type: command
          command: "node \"$HOME/.claude/skills/google-flow/scripts/guard_policy.mjs\""
    - matcher: "Bash"
      hooks:
        - type: command
          command: "node \"$HOME/.claude/skills/explainer-video/scripts/guard_overwrite.mjs\""
---

# AI Influencer & AI UGC Studio (Antigravity + Google Flow)

## Rules that always hold
- **Approval gates first:** Ask before spending Google Flow video credits, downloading media, sending outreach, or publishing (`postiz` / `linkedin-publish`). Keep Flow Agent settings at **Confirm before generating = Always**; click **Approve** per card, never **Always approve**. Record the agreed budget in the project brief and actual credits spent in the progress log.
- **Google Flow only for images and video; Gemini TTS for voice.** Zero Higgsfield, HeyGen, Tapebot, CapCut, or Midjourney subscriptions. Nano Banana 2.1 stills run at 0 credits on Google AI Pro; Omni 1.1 Flash / Veo 3.1 clips run on Flow credits. A hook blocks Gemini API image/video calls.
- **Halal likeness & disclosure:** Original synthetic characters or the user's own face/voice only. Never use another real person's likeness or voice without signed written consent. Never fabricate testimonials or metrics. Include explicit AI disclosure where platforms or laws require it.
- **Linear identity lock:** Never skip Character DNA -> Base Portrait -> Character Bible. Once `CharacterBase_Final.png` is locked, **stop re-describing the face in text**—let Flow's attached Character / Reference 1 carry facial geometry.
- **Never overwrite source media** (hook-enforced) and keep every generated asset inside the character's workspace tree.

## Needs
- **Google Flow** (`flow.google.com`) via Antigravity `browser` subagent / `browser-operator` (user signs in themselves; never enter passwords).
- **Existing skills:** `google-flow`, `voice-director`, `video-director`, `explainer-video`, `app-demo-video` (screen-recording B-roll), `long-to-shorts` (9:16 captions), `viral-patterns` (hook research & originality check), `postiz` (scheduling on approval).
- **Local CLI tools:** `python3` (stdlib), `ffmpeg` + `ffprobe` (`brew install ffmpeg`), Node 18+ (for `google-flow` and `explainer-video` scripts).
- **Offline smoke test (0 credits, 0 network):** `python3 ~/.agents/skills/ai-influencer-ugc/evals/test_scripts.py`

## Files
- [references/dna-and-bible.md](references/dna-and-bible.md): Phase 1–3 forensic DNA interview, passport prompt template, 4/5 consistency gate, 7-point Base QC, 10–12 image Character Bible, Flow Characters setup, iPhone UGC scenes, and 2-reference product placement.
- [references/voice-and-video.md](references/voice-and-video.md): Phase 4–5 voice brief (`voice-director`), speakable 7–14 word scripts, Mode 1 One-Pass Native-Audio Flow clips, Mode 2 Multi-Scene Chained Flow + Voiceover, 9:16 safe areas, and 3-pt / 7-pt QC.
- [references/broll-and-sound.md](references/broll-and-sound.md): Phase 6–7 four-category consistent B-roll (Flow + `app-demo-video`), 2–7 s cutaway pacing, 3-layer audio loudness stack (-6/-8, -10/-12, -15/-18, -20/-25 dB), beat cuts, and eyes-closed listen test.
- [references/monetization-and-handoff.md](references/monetization-and-handoff.md): Phase 8 client hand-off package, spec-demo portfolio, outreach templates (WhatsApp/Morocco & Email/International), usage-rights separation, and compliance checklist.
- [scripts/ugc_studio.py](scripts/ugc_studio.py): Deterministic CLI (`init`, `dna-check`, `script-check`, `mix`, `qc-sheet`).

## Pick the entry point
- **New AI influencer from scratch** -> run Phases 0–8 in order.
- **New product/campaign for an existing locked character** -> skip Phases 1–2; start at Phase 3c (2-ref product/scene) then Phases 5–7.
- **Fast 5–6 s UGC hook or product-hero clip only** -> Mode 1 (Phase 5A) from a locked Character Bible or product still.
- **Client pitch & offer prep** -> jump to [references/monetization-and-handoff.md](references/monetization-and-handoff.md).

## End-to-End Workflow
Copy and tick; follow the go-back arrow on any failure:
```
- [ ] 0. Scaffold & brief: python3 scripts/ugc_studio.py init <dir> --name <Char>; fill brief (goal, niche, emotion via video-director, budget, AI-disclosure note)
- [ ] 1. Character DNA: run 8-category forensic Q&A (dna-and-bible.md) -> save plain DNA + passport prompt; python3 scripts/ugc_studio.py dna-check Character_DNA_Plain.txt -> fail: fix flagged trait, re-run dna-check
- [ ] 2. Base Portrait lock (0 Flow credits): Flow Nano Banana 2.1 (1:1, x2, 4-8 candidates) -> >=4/5 same face + 7-point QC -> fail: tweak one DNA trait (v2), back to 2; lock CharacterBase_Final.png + register as Flow Character
- [ ] 3. Character Bible, Scenes & Products (0 Flow credits): attach Flow Character / Base as Ref 1 (drop face text); build 10-12 Bible stills (front, 3/4 L/R, profiles L/R, up/down, 3 micro-expressions, 3 outfits) + iPhone scenes + 2-ref product stills -> profile/face drift: tighten DNA (back to 1)
- [ ] 4. Voice Design: write 7-trait Voice Brief (voice-and-video.md); audition 3 voices via voice-director (gvoice.mjs + ear.py) while viewing Base portrait; user picks by ear -> lock voice_base.wav
- [ ] 5. Script & Video (Flow spending gate): write 7-14 word speakable script -> python3 scripts/ugc_studio.py script-check <script.txt> -> fail: tighten lines; generate Mode 1 (4-8 s native-audio Flow Omni/Veo) or Mode 2 (chained Save-frame clips + voice-director); check via google-flow clip_tools.mjs sheet -> off-model/bad sync: retry once simpler, back to 5
- [ ] 6. B-Roll (4 types): Flow Lifestyle/Cinematic/Product stills (+ subtle 3-5 s motion) + app-demo-video for Screen Recordings; trim cutaways 2-3 s (short) / 3-5 s (medium) -> stock mismatch: regenerate from Base Ref 1, back to 6
- [ ] 7. 3-Layer Sound Mix & Captions: python3 scripts/ugc_studio.py mix (Voice -6/-8 dB, Music -10/-12 dB, Action SFX -15/-18 dB w/ 0.05 s fades, low-passed Ambient -20/-25 dB, -14 LUFS); burn 9:16 safe-area captions (long-to-shorts / explainer-video) -> audio/layout issue: adjust mix, back to 7
- [ ] 8. QA & Deliver: python3 scripts/ugc_studio.py qc-sheet <final.mp4> <sheet.png>; inspect portrait safe areas + 7-pt QC; user runs Eyes-Closed Listen Test; package client deliverables (exports, 3-5 thumbnails, Avatar_Profile.md, consent/AI note)
```
Finish only when `dna-check`, `script-check`, contact sheets, and the human listen test all pass.

## When Flow is blocked
Follow `google-flow` ("When Flow is blocked"): never bypass sign-in, CAPTCHA, or "unusual activity" walls. Stop generating, report what is built vs missing, write ready-to-paste Flow prompts (`image ref + prompt`) for the user to paste manually, and continue offline audio/script/mix steps while waiting.

## Deliver
Report: files created (base, bible, scenes, b-roll, voice, motion, client deliverables), rejected takes and why, exact Flow credits spent from confirm cards (including refunds), `ear.py` voice metrics, and what still needs the user's eyes/ears (audio listen test, lip-sync sign-off, approval before posting or outreach).
