# Voice Design, UGC Scripting & Video Generation (Phases 4–5)

## Contents
1. Phase 4: Custom Character Voice via `voice-director` (replaces ElevenLabs-only flow)
2. Speakable UGC Scripting Rules & Fill-in-the-Blank Templates
3. Phase 5 Mode 1: One-Pass Native-Audio UGC Clips in Google Flow (replaces Kling 2.6 Pro)
4. Phase 5 Mode 2: Multi-Scene Chained Flow + Voiceover (replaces HeyGen)
5. Portrait Safe Areas & Pre-Publish QC Checklists

---

## 1. Phase 4: Custom Character Voice via `voice-director`

Skip only if the project uses rotating characters with one-pass native audio. Otherwise, lock a persistent vocal identity using the user's existing **`voice-director`** skill (Google Gemini TTS by default — free tier / ~$0.014/min paid — or ElevenLabs only when the user explicitly requests it).

### 7-Trait Voice Brief (`VOICE/Character_Voice_Settings.txt`)
Define all 7 parameters before auditioning:
1. **Age** (matches Character DNA integer)
2. **Gender**
3. **Tone:** `calm` | `friendly` | `assertive` | `warm`
4. **Energy:** `low` | `medium` | `high` (avoid hyper-energetic shouting or ultra-deep robotic tones)
5. **Accent:** `neutral international English` | `American` | `British` | `French` | `local` (check `voice-director/references/languages.md` for non-English support; note Google TTS lacks Darija)
6. **Pacing:** slower for authority/tutorials, slightly brisker for casual UGC
7. **Context:** short-form lifestyle/product review, hospitality showcase, or SaaS explainer

**Default example brief:**
> 28-year-old female voice, calm, confident, warm tone, medium balanced energy, neutral international English with subtle American influence, steady clear pacing slightly slower than casual conversation, relatable for short-form UGC.

### Audition & Lock Steps (`voice-director`)
1. Shortlist 3 candidates via Gemini TTS (`gvoice.mjs design` from the brief or `gvoice.mjs find`) and generate 2 takes of a 2-sentence hook line (`gvoice.mjs takes`).
2. Score automatically with `ear.py` (naturalness, WER, pace, pitch, loudness) and join an audition reel with `polish.mjs`.
3. **Human face-voice check:** the user listens while viewing `BASE/CharacterBase_Final.png` on screen (agents cannot hear).
4. Tune in tiny steps if needed:
   - Too flat/monotone -> livelier voice or 3–5 word style `"warm, engaged"` (never long director notes; they cause drift).
   - Too rushed (`FAST`) -> add periods/line breaks in script or style `"unhurried"`.
   - Too robotic -> switch voice candidate rather than forcing prompts.
5. Lock the chosen voice ID, style tag, and sample audio as `VOICE/<character>_voice_base.wav` + `VOICE/Character_Voice_Settings.txt`.

---

## 2. Speakable UGC Scripting Rules & Templates

Before generating any clip or voiceover, write for the ear (`voice-director/references/craft.md` + lip-sync rules):
- **7–14 words per sentence.** Use commas for micro-pauses, periods for full beats, and blank line breaks for breaths.
- **0:00–0:03 pattern-interrupt hook** in Line 1.
- **Duration pacing:** `words / 2.6 ≈ seconds` (15–30 s first tests = ~40–75 words; 5–6 s single-shot Flow clip = **7–15 words max**).
- **Verified facts only:** Never invent client claims, fake results, or made-up testimonials. Run `viral-patterns/scripts/originality.mjs` if adapting a researched hook pattern.
- Validate mechanically before spending credits:
  ```bash
  python3 "$HOME/.agents/skills/ai-influencer-ugc/scripts/ugc_studio.py" script-check MOTION/script.txt
  ```

### Reusable UGC Script Templates (default; swap bracketed facts with verified truth)
- **30-Second Product Review (3 scenes: Front Hook -> Product Demo -> Lifestyle CTA):**
  > Quick take: this actually solves [specific real problem].
  > I tested [product] for [verified timeframe]—here is what stood out.
  > The difference is [verified feature], not flashy packaging.
  > Use [exact practical usage tip] and check the feel right away.
  > Want the full breakdown? [Single clear CTA].
- **20-Second Transparent AI UGC Showcase (ideal for portfolio / Builder OS):**
  > Watch closely—this presenter was built completely with AI.
  > Same face, same voice, same room across every scene.
  > No studio booking, no reshoots, just one repeatable workflow.
  > Want to see how this works for [niche]? [Single clear CTA].
- **45-Second Brand / Agency Story:**
  > Most teams wait two weeks just to film one short video.
  > With one locked character system, you produce consistent reels in a day.
  > Same brand face. Same voice. Same lighting across every campaign.
  > Every clip is clearly labeled AI-assisted and built from real product shots.
  > Message me "[keyword]" if you want a custom sample for your brand.

---

## 3. Mode 1: One-Pass Native-Audio UGC Clips in Google Flow

Best for **4–8 second scroll-stopping hooks, product-in-hand hero shots, and short talking beats** where synchronized dialogue, micro-gestures, and room ambience happen in one pass.

### Flow Settings & Spending Gate
- **Settings:** Video **9:16** (Reels/TikTok/Shorts) or **16:9** (YouTube), **×1 variation**, **Omni 1.1 Flash** (4 s ≈ 7 credits, 6 s ≈ 10 credits; or **Veo 3.1 Fast/Quality** — always read exact credits off the Flow confirm card!).
- Quote batch credits to the user first, keep **Confirm before generating = Always**, click **Approve** per card.

### Workflow B — Image-to-Video + Native Audio (ALWAYS preferred for locked identity)
Attach a sharp 1080p+/2K **Character Bible**, **Scene**, or **2-ref Product still** as Frame 1. **Do NOT re-describe the face** — describe only what moves and sounds after Frame 1:

> **[Motion]:** [Single natural action after Frame 1, e.g., leans slightly forward with direct eye contact / gently tilts the product bottle toward camera in right hand / relaxed head nod while speaking].
> **[Camera]:** [Gentle handheld iPhone medium close-up with slow subtle push-in / locked-off eye-level desk shot], natural window daylight.
> **[Audio]:** Says "[Exact 7–15 word spoken line]" in a [calm, warm, conversational] tone. [Slight natural breath before speaking / subtle realistic object click]. Soft room tone, faint [location ambience].
> **[Mood & Guardrails]:** Authentic organic UGC, eyes in upper third of frame, no on-screen text, no logos invented, no extra people. [4 s / 6 s].

### Prompt Hygiene Rules
- **ONE outcome per clip** (never cram 3 actions into 6 seconds).
- **ONE coherent style** (never mix "cinematic 85mm film" with "raw handheld iPhone").
- **Calmer verbs** (`presses`, `tilts`, `smiles`, `nods`) avoid Flow safety refusals and motion warping.
- **Two failed takes on one beat:** Simplify the motion/line instead of repeating the same wording.

### 3-Point Basic Pass/Fail QC (verify visually + human listen)
1. Download clip (ask the user first, 1080p upscaled or 720p + ffmpeg lanczos if upscaler fails) and run:
   `node "$HOME/.claude/skills/google-flow/scripts/clip_tools.mjs" sheet <clip.mp4> --fps 6`
2. Check contact sheet: identity matches Bible, hands/product stable, zero garbled text.
3. **The user listens (agents cannot hear):** (a) spoken line clear on first listen, (b) lip movement tracks words, (c) zero immediate visual distraction.

---

## 4. Mode 2: Multi-Scene Chained Flow + Voiceover (15–60 s Ads)

Use Mode 2 whenever a script runs **15–60+ seconds** or requires guaranteed exact wording/voice consistency (e.g., Moroccan French/English client ads, explainers, product reviews):

1. **Generate the master voiceover first** using **`voice-director`** (`gvoice.mjs takes` -> `ear.py` -> `split_lines.py`) so every beat's exact duration is known before spending Flow video credits.
2. **Plan 3 scene beats** matching the voiceover timeline:
   - **Scene 1 (0–4 s): Front/3-4 Hook** (Flow Mode 1 talking clip OR silent gesturing clip cut to B-roll).
   - **Scene 2 (4–20 s): Product / Demo / B-Roll** (Flow Product + Lifestyle B-roll clips chained via Flow **Save frame**, or `app-demo-video` screen recording — voiceover continues seamlessly underneath!).
   - **Scene 3 (20–30 s): Lifestyle Reaction & CTA** (Flow clip from `SCENES/` lifestyle look).
3. **Cross-clip continuity trick (from `google-flow`):** When chaining two clips in the same room, open Clip 1 in Flow's editor -> jump to the end -> **Save frame** -> attach that saved frame as Frame 1 of Clip 2.
4. **Audio rule:** For silent or voiceover-driven segments, mute/drop Flow's raw audio track and mix the locked `voice-director` track + 3-layer soundscape in Phase 7 (`ugc_studio.py mix`).

---

## 5. Portrait Safe Areas & 7-Point Pre-Publish QC

### 9:16 Portrait Safe Areas (Reels / TikTok / Shorts)
- Keep **eyes in the upper third** (top ~25–38% of frame, below top platform HUD).
- Keep the **bottom third clear** (bottom ~28–33%) for burned-in high-contrast captions and platform buttons.
- Keep logos/props away from the right-hand 15% engagement-button margin.

### 7-Point Pre-Publish QC Checklist
Run `python3 "$HOME/.agents/skills/ai-influencer-ugc/scripts/ugc_studio.py" qc-sheet <final.mp4> <out_qc.png>` and check:
- [ ] Face matches `BIBLE/` (eyes, jawline, hairline, age) across every cut
- [ ] Voice matches locked `VOICE/` tone/energy (or native-audio clip passed first-listen check)
- [ ] Script reads naturally (7–14 words/line, verified facts only, 0–3 s hook)
- [ ] 9:16 portrait safe areas respected and captions readable without overlapping face
- [ ] Named cleanly: `MOTION/YYYY-MM-DD_[Character]_[Topic]_[Platform].mp4`
- [ ] 3–5 open-eye micro-smile thumbnail frames exported to `CLIENT_DELIVERABLES/Thumbnails/`
- [ ] Clear CTA + AI-disclosure label + signed likeness consent (if any real person appears)
