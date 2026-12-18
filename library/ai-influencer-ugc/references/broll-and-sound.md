# Consistent B-Roll, 3-Layer Sound Design & Finishing (Phases 6–7)

## Contents
1. Phase 6: The 4 Consistent B-Roll Categories (Flow + `app-demo-video`)
2. Cutaway Pacing & Visual Continuity Rules
3. Phase 7: 3-Layer Sound Design Architecture & Exact Mix Targets
4. Deterministic Audio Mixing with `ugc_studio.py mix` (replaces CapCut manual mixing)
5. Captions, Beat Cuts & Eyes-Closed Listen Test

---

## 1. Phase 6: The 4 Consistent B-Roll Categories

Never splice generic stock footage into an AI influencer video—it breaks identity and lighting immediately. Build a reusable `B_ROLL/` bank (target 10–15 clips per category over time; start with 3–5 per category for Character #1).

| Category | Folder | Tool in the user's Stack | Prompt / Capture Pattern |
|---|---|---|---|
| **1. Lifestyle** | `B_ROLL/Lifestyle/` | Google Flow (Nano Banana 2.1 stills -> optional 4 s Omni motion) | Attach Flow Character (Ref 1): `Same character as reference, [drinking coffee in sunlit kitchen / working on laptop at wooden desk / walking in sunlit park], natural daylight, mid-shot, shallow depth of field, photorealistic, no text.` |
| **2. Cinematic** | `B_ROLL/Cinematic/` | Google Flow (Nano Banana 2.1 -> optional 4 s Omni/Veo slow push/parallax) | Attach Flow Character (Ref 1): `Same character as reference, [golden hour warm backlight / soft window rain light / dramatic side lighting], [mood], 85mm shallow depth of field, natural film color grading, no text.` |
| **3. Product** | `B_ROLL/Product/` | Google Flow (2 refs: Character/Scene Ref 1 + Product Photo Ref 2) | Generate 4 angles per product: **holding**, **applying/using**, **close-up**, **displaying to camera**. Always specify which hand holds the item and `product label clearly visible`. |
| **4. Screen Recording** | `B_ROLL/Screen_Recordings/` | **`app-demo-video`** or **`product-film-flute`** (or clean 1080p 30 fps screen capture) | Never ask video AI to hallucinate software UI. Close extra tabs, turn on Do Not Disturb, enlarge UI text, record deliberate slow cursor clicks at 1080p 30 fps MP4 (2–3 takes per step). |

### Dynamic Still-to-Video Motion (0-credit vs Flow-credit options)
- **Hero shots (Flow credits):** Upload approved still into Flow -> Omni 1.1 Flash (4 s, ×1) with restrained camera motion (`slow gentle push-in` / `subtle handheld breathing` / `soft parallax`, zero frantic motion).
- **Zero-credit fallback:** Apply gentle 3–5% `ffmpeg` Ken Burns slow zoom/pan (`zoompan`) or `hyperframes` motion on 2K Nano Banana stills—sharp, zero warping, 0 credits.

---

## 2. Cutaway Pacing & Visual Continuity Rules

- **Cutaway length scales with total video length:**
  - Short reels (15–30 s): **2–3 seconds** per B-roll cutaway.
  - Medium UGC/reviews (45–60 s): **3–5 seconds** per cutaway.
  - Long tutorials (2+ min): **4–7 seconds** per cutaway.
- **Sync visuals to dialogue:** Cut to Product B-roll the exact second the speaker names the product feature; cut back to the character's face for emotional payoff and CTA.
- **Color match:** Match B-roll exposure and warmth to the primary talking-head clip (`ffmpeg eq` brightness/contrast/saturation tweaks if a cutaway looks noticeably cooler or darker).

---

## 3. Phase 7: 3-Layer Sound Design Architecture

Sterile silence betrays AI video instantly. Every finished UGC video layers **three audio beds beneath dialogue** using royalty-free assets organized in `SOUND_LIBRARY/`:

```
SOUND_LIBRARY/
├── Ambient/   (Room_Tones, Outdoor_Wind, Cafe_Noise)
├── SFX/       (Keyboard_Clicks, Footsteps, Object_Sounds, Transitions — reuse explainer-video/assets/sfx/)
└── Music/     (Calm_Tutorial, Energetic_Reel, Cinematic, LoFi_Background — verified royalty-free only)
```

### Exact 4-Tier Loudness Targets
| Layer | Role | Target Level (relative to full scale) | Processing Rules |
|---|---|---|---|
| **Dialogue / Voice** | Spoken anchor (`voice-director` or clean Flow native audio) | **-6 to -8 dB** peak body; final master **-14 LUFS** (Reels/TikTok/YouTube/LinkedIn) or **-16 LUFS** (podcast/explainer) | Clean high-pass at 80 Hz; never clip (`TP <= -1.0 dBTP`) |
| **Layer 3 — Music** | Emotional heartbeat & cut rhythm | **-10 to -12 dB** (or ducked ~14–18 dB below voice during active speech) | Match tempo to visual emotion (`video-director/references/emotions.md`) |
| **Layer 2 — Action SFX** | Short physical micro-sounds (clicks, cup clink, bottle cap, latch, swipe, footsteps) | **-15 to -18 dB** | Exact timestamp sync under physical motion + **0.05 s fade-in and 0.05 s fade-out** on every hit |
| **Layer 1 — Ambient Base** | Continuous physical space (quiet room tone, faint outdoor wind, café air) | **-20 to -25 dB** | Looped smoothly across entire video + **Low-Pass Filter (`lowpass=f=3500`)** to remove harsh hiss |

---

## 4. Deterministic Audio Mixing with `ugc_studio.py mix`

Rather than manually dragging sliders in CapCut, mix all 4 layers reproducibly with `scripts/ugc_studio.py mix` (never overwrites inputs):

```bash
python3 "$HOME/.agents/skills/ai-influencer-ugc/scripts/ugc_studio.py" mix \
  --video MOTION/draft_edited.mp4 \
  --voice VOICE/final_vo.wav \
  --ambient SOUND_LIBRARY/Ambient/room_tone.wav \
  --music SOUND_LIBRARY/Music/lofi_bed.mp3 \
  --sfx "1.2:SOUND_LIBRARY/SFX/cup_clink.wav" \
  --sfx "4.8:SOUND_LIBRARY/SFX/bottle_tap.wav" \
  --target social \
  --out MOTION/2026-12-05_Amira_Skincare_Reels.mp4
```

What `mix` applies deterministically:
1. Loops `--ambient` to match video length, applies `lowpass=f=3500`, scales to `-22 dB`.
2. Places each `--sfx <seconds>:<file>` at its exact millisecond offset with `0.05 s` fade-in and `0.05 s` fade-out at `-16 dB`.
3. Loops/trims `--music` with smooth intro/outro fades at `-12 dB` (automatically sidechain-ducked beneath active speech so dialogue stays effortless to hear).
4. Mixes `--voice` (or preserves original video dialogue if `--voice` is omitted for Mode 1 native-audio clips) and runs two-pass `loudnorm` to `-14 LUFS` (`--target social`) or `-16 LUFS` (`--target general`).

---

## 5. Captions, Beat Cuts & Eyes-Closed Listen Test

- **Beat-aligned cutting:** For energetic ads/hooks, cut B-roll on every musical beat or drop; for calm explainers/luxury riads, cut every 2nd or 3rd beat and align spoken pauses to phrase shifts.
- **9:16 Burned-in Captions:** Generate word-timed captions via `long-to-shorts` (`make_shorts.py --captions burn`) or `explainer-video/scripts/word_times.py`, styled large and high-contrast inside the bottom third (never covering the face or top HUD). Always verify brand names and numbers in `.srt`/`.ass` before burning.
- **Final Eyes-Closed Listen Test (the user's gate):** Play the finished export with eyes closed (audio only). Pass only if you can sense the room, hear subtle physical movements with zero abrupt volume jumps, and feel the intended emotion without seeing the screen.
