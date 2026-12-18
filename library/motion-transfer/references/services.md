# Motion transfer services (checked 20 Nov 2026)

Full research with sources: `agent-os/audits/motion-transfer-research-2026-11-20.md`. Labels: verified = official
page; search-only = secondary source. Re-check the price on the service's own page before every first spend.

## Contents
- Pick by the job
- Prices and inputs
- Open source
- Known failure modes

## Pick by the job
| Job | First choice | Second |
|---|---|---|
| Our mascot or the user copies a person's body movement and gestures | Kling Motion Control (3.0 for quality, 2.6 for cheap tests) via Higgsfield or a reseller | Wan 2.2 Animate "Move" on fal.ai |
| Keep a video's background, camera and light, swap the subject | Runway Aleph 2 | Wan 2.2 Animate "Mix" |
| Drive a character from the user's own performance (talking, acting) | Runway Act-Two | Kling Motion Control |
| Face and expression only | LivePortrait (open source; check its InsightFace licence for commercial use) | Runway Act-Two |
Google Flow has no motion transfer (its ingredients keep characters consistent, they do not copy movement).

## Prices and inputs
| Service | Input | Output | Price | Access |
|---|---|---|---|---|
| Kling Motion Control 3.0 / 2.6 | reference video (about 3-30 s) + clear full-body image + prompt | 720p/1080p | 2.6 Std about $0.065/s, 3.0 Pro about $0.26/s at PiAPI (search-only) | Higgsfield (plans from about $19/month, search-only), PiAPI, Hedra, Segmind |
| Runway Act-Two | performance video + character image | per Runway | $0.05/s (verified) | Runway app or API (credits $0.01) |
| Runway Aleph 2 | video + edit prompt / reference | per Runway | $0.28/s, 56-credit minimum (verified) | Runway app or API |
| Wan 2.2 Animate Move / Replace | video + image | 480p-720p | about $0.04-0.08/s (search-only) | fal.ai API (`FAL_KEY`) |
| Luma Modify Video | video + prompt | restyle | about $1.75 per 5 s 720p (search-only) | Luma API |

## Open source
Wan-Animate-2 (Apache-2.0 per its README, 7 Aug 2026) and Wan 2.2 Animate are the open models worth it. They are
NVIDIA-first (CUDA, flash_attn): rent a 24 GB+ GPU by the hour with ComfyUI + Kijai's WanVideoWrapper, or use the
hosted fal.ai version. On the M3 Max untested; related Wan models took 18-60 min for a few seconds.

## Known failure modes
Identity drift on head turns and long clips; hands, fingers and props; very different body proportions (a round
mascot copying a tall person); fast camera moves, cuts and several people in the reference. Fix by: shorter pieces
(3-10 s), a character image in the same pose and framing as the reference's first frame, 2-3 takes per piece.
