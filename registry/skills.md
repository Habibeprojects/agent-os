# Skills registry — which skill for which job

Start with the [task-to-skill guide](../references/skill-routing.md). Two sets of skills ship in this repo:
- **OS skills** in `skills/` (the agent OS itself): see `skills/README.md`.
- **Library skills** in `library/` (video, SEO, ads, writing, research): listed below. Manage them with `python3 scripts/skills_library.py status` (link or import with `--apply`).

## How to pick (routing order)
1. Is there an OS skill for it? Use it.
2. SEO, AEO or GEO anything → `seo-routing` first. Video → `video-director` first.
3. Narrow yes/no, scoring, triage → `jev-decision-routing` (needs an OpenRouter key).
4. Nothing fits → search the BuildWithClaude catalog (`buildwithclaude-catalog`, if installed) before inventing a workflow.
5. Fixed-step, simple skills → pin to a small model (`model: haiku`).

## Library skills
| Skill | What it does |
|---|---|
| `ai-influencer-ugc` | Builds consistent AI influencers and sound-designed AI UGC video ads end-to-end using Antigravity, Google Flow |
| `animated-infographic-gif` | Makes looping animated infographic GIFs for LinkedIn and X, such as an "X vs Y" comparison where two character |
| `antigravity-delegate` | Hand well-scoped coding tasks to the Antigravity CLI (agy, Gemini on the owner's Google account) so work runs  |
| `app-demo-video` | Records narrated walkthrough videos of any web app. Drives the app in a real browser like a user, with a visib |
| `booklens` | "Distills a book chapter by chapter into attributed Obsidian vault notes (30 Resources/Book Notes) with a glos |
| `browser-operator` | Operates websites in a browser the way a careful person would, through Claude in Chrome, the Claude desktop br |
| `cache-cleaner` | >- |
| `compact-keywords-seo` | Bottom-of-funnel "compact keywords" SEO system (Edward Sturm method) adapted for Marrakech tourism and local-b |
| `content-monetization-funnels` | "Use when turning content into leads, bookings, or sales." |
| `course-digest` | Autonomous full-course learning engine that turns any accessible video course (live Skool/Kajabi/Teachable/Cir |
| `course-script-builder` | Turns other people's course material (transcripts, videos, PDFs, slides, notes) into the user's own original c |
| `cozy-3d-devlog` | Builds 0-credit cozy first-person 3D indie-game devlog Shorts, TikToks and Reels (9:16 vertical with a 1:1 Thr |
| `explainer-video` | Holds the shared video kit every video skill uses - voice and mixing scripts, word timing, the motion-film sta |
| `faceless-reels` | Makes faceless vertical reels from two proven kits in the owner's video studio - a black-and-white mindset ree |
| `google-ads-launch` | Plans, writes, builds, launches and improves Google Ads Search campaigns for a client website. Interviews the  |
| `google-colab-offload` | Offloads GPU-heavy compute, batch Whisper audio/video transcription, headless 3D Blender Cycles rendering, and |
| `google-flow` | "Makes consistent illustrations, character and icon sheets, and short animated video clips in Google Flow (flo |
| `grow-with-me` | Maintains long-term memory and self-improvement across every project and session, in the spirit of the Hermes  |
| `idea-council` | Runs an Idea Council, a multi-agent team that finds and validates a SaaS idea from real public evidence. Scout |
| `jev-decision-routing` | Sends narrow structured decisions (fixed-label classification, routing, triage, prioritization, rubric scoring |
| `linkedin-comment-replies` | Replies to the comments on one of the owner's LinkedIn posts from his logged-in browser (Edge via Claude in Ch |
| `linkedin-publish` | Publishes a post on the owner's LinkedIn from his signed-in Chrome (Claude in Chrome) - text pasted block by b |
| `local-business-growth-intelligence` | Turns a raw local-business export into a field-ready sales CRM that ranks prospects by buying readiness for we |
| `long-lesson-video` | Makes long teaching and explainer videos (3-30 minutes) by splitting a lesson into segments - voiced concept f |
| `long-to-shorts` | Turns a long video (a talk, lesson, webinar, podcast or product tour) into vertical shorts for Reels, TikTok,  |
| `meta-ads-morocco` | Audits, plans, builds and runs Meta (Facebook and Instagram) ads for Moroccan businesses and Marrakech tourism |
| `mini-course` | Builds a short, beautiful visual course as one web page with hand-drawn Excalidraw-style diagrams, icons, scor |
| `morocco-travel-lead-scraper` | Use when collecting public Morocco Maps leads safely. |
| `motion-film` | Makes short narrated motion-graphics films for LinkedIn, Instagram and Reels where every move shows a real ste |
| `motion-transfer` | Recreates the movement in a reference video - a person's body, gestures and expressions or an object's motion  |
| `note` | Parks the owner's feedback about a skill in that skill's own NOTES.md without breaking his flow, then folds al |
| `oss-ai-stack` | Routes a task to the right tool from a 16-repo open-source AI stack (Docling, MinerU, FlagEmbedding/BGE, pgvec |
| `palette-reels` | Makes "palette reels" - 22-30 s vertical reels where three brands (a category such as hotels, riads, restauran |
| `product-film-flute` | Makes short cinematic product films with a camera moving over live React UI (depth of field, focus pulls, prem |
| `prompt-vault` | "Finds proven AI image and video prompts in a local vault of 1,270 entries (Nano Banana and GPT Image prompt c |
| `refero-design-inspiration` | "Use Refero MCP for UI/UX and web-design inspiration." |
| `seo-audit` | Create plain-language, evidence-led SEO audit reports using the structure developed with the user. Use when as |
| `seo-geo-content-engineering` | "Runs evidence-based SEO audits, Generative Engine Optimization (GEO) for ChatGPT/Perplexity/AI Overviews, blo |
| `seo-routing` | "Entry point for SEO work: picks which SEO skill handles a task (seo-technical, seo-geo-content-engineering, c |
| `story-serial` | Produces vertical AI short series for TikTok, Reels and Shorts - five connected 93-second episodes, or a short |
| `stuck-tasks` | Checks a Claude Code session's background tasks, monitors, wait loops and leftover local servers, flags the on |
| `task-breakdown` | Break a big task into small, ordered steps (15 to 45 minutes each) that the owner or a partner can tick off one by o |
| `video-director` | Directs any video, GIF or animation request from start to delivery - audits the goal, the audience and any ref |
| `video-voiceover` | Adds a narrated voiceover to an existing video without touching the picture - each line timed to a start, meas |
| `viral-patterns` | Finds high-performing niche posts and videos (LinkedIn, Instagram, Facebook, TikTok, YouTube Shorts, X), logs  |
| `voice-director` | Produces realistic, human-sounding AI voiceovers and checks them without ears. Writes scripts for the ear, fin |
| `wave-build` | Runs a build as waves of parallel agents with one lead. Writes a plan file with shared rules, contracts and fi |
| `wifi-check` | Measures and diagnoses whatever network a Mac is on (home router, office, cafe, hotel, phone hotspot) with one |
| `wireframe-reels` | Makes faceless 9:16 mindset reels in the format of The Flint Mind - glowing white wireframe objects on black i |

## OS skills
See `skills/README.md` for the full table. Overlaps to decide on: `calibrate` vs `note` + `grow-with-me` (same NOTES.md convention); `build-delegate` routes to `antigravity-delegate` as a worker; `level-up` uses `be-ambitious` ideas inside.
