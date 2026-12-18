# Skills to load before work

Use this guide at the start of a prompt or task. Check the project instructions, the BuildWithClaude catalog, and the matching row below before planning or making changes. Read the named `SKILL.md` and the references it requires. Apply the closest skill for each distinct part of the job. A quick formatting or lookup task can proceed when no row fits.

| Task | Load first | How to apply it |
|---|---|---|
| New website, page, component or app UI | `frontend-design` | Choose a visual direction that fits the audience and brand before editing. Add `ui-ux-pro-max` for responsive layouts, accessibility and design systems. |
| Product UX, accessibility or design-system work | `ui-ux-pro-max` | Check existing components and user flows first. Use its local Python search to get relevant tokens and interaction guidance. |
| Critique, polish or redesign an existing interface | `impeccable` | Inspect the current app at the sizes it ships. Use the matching critique, polish or redesign playbook. Verify the result in a browser. |
| HTML motion graphics, explainers, launch clips or overlays | `hyperframes` | Choose the story and beats first, then build the timeline, preview and render. Read `hyperframes-cli`, `hyperframes-registry` or `media-use` as the task needs. Keep the project's existing media workflow and use `HYPERFRAMES_NO_TELEMETRY=1` for local commands. Skip usage beacons. |
| Cozy first-person 3D indie-game devlog Shorts/TikToks/Reels (0-credit Three.js + HyperFrames) | `cozy-3d-devlog` | Ask language/dialect and cultural job world first, scaffold local Three.js + HyperFrames, use world-space `aimArm` gripping hands and clean outlined Roblox HUD, audit 12–14 snapshots, render locally, and watch `_720p.mp4` before delivery. |
| AI-powered short TV series (5 episodes × 93 s) or character dialogue stories via Google Flow (`Veo 3.1 - Lite` / `Omni Flash`) | `story-serial` | Never assume creative choices: confirm character category (single or hybrid), locked language/dialect (including Saudi White Dialect, Darija, Iraqi, English, French, Fusha), and video tool first; auto-calculate 6–10 s clips summing to exact 93 s with `plan_93s.py`; lock Character & Voice Prompts before spending credits. |
| React-based video, reusable video components or an existing Remotion project | `remotion-best-practices` | Read the linked creation, markup, captions, Studio or render reference for the task. Preview representative frames and verify the export. |
| Google Ads: run, write, fix, audit, keywords, which ad wins | `google-ads-launch` | Call `ads_status`, then fill the brief with `ads_brief` before any ad, keyword or raise. Read with `ads_audit`, `ads_winners`, `ads_keywords`. Change with `ads_propose`, then `ads_apply` after the owner's yes. |
| Marketing strategy, copy, SEO or conversion work | Corey's `product-marketing`, `copywriting`, `copy-editing`, `content-strategy`, `cro` or another matching skill | Read existing audience, positioning and voice notes first. For a technical SEO audit, open Corey's `seo-audit/SKILL.md` from the marketing pack alongside any project-specific SEO workflow. Use `programmatic-seo`, `ai-seo` or `schema` for those specific jobs. Check every material claim. |
| Engineering plan, architecture, bugs, or test-first work | Matt Pocock's `codebase-design`, `domain-modeling`, `diagnosing-bugs`, `prototype` or `tdd` | Inspect the codebase and existing specs first. For an unclear build, use the appropriate planning guidance from `grill-with-docs`, `to-spec` or `to-tickets` in the engineering pack. Draft locally unless the user explicitly authorized publishing or changing a tracker. Keep the review, test and build steps proportional to the task. |
| Browser automation, visual QA, forms, screenshots or browser data extraction | `agent-browser` | Use the requested browser or required platform connector when applicable. For CLI browser work, use a named session and load the installed version's guide with `agent-browser skills get core`. Use fresh accessibility snapshots and close the session when done. |
| What's trending or what people said in the past 30 days | `last30days` plus `agent-reach` for applicable sources | Set the date window and verify cited posts and dates. Use public sources, disable browser-cookie reads, and check provider costs before running. If a source is unavailable, use another authorized public source and disclose the coverage. |
| Architecture, process, sequence, data or presentation diagrams | `diagram-design` | Pick the diagram type from the story it needs to tell. Use existing brand tokens if available and inspect the rendered output for hierarchy, labels and legibility. |
| GPU-heavy compute, batch audio/video Whisper transcription, headless 3D Blender renders, or private 8B–14B open-weight LLMs | `google-colab-offload` | Offload onto the owner's already-paid Google Colab NVIDIA GPUs (`T4` default, `L4` for 24 GB) via `google-colab-cli` instead of burning laptop CPU/VRAM. Prefer `colab run` for one-shot jobs, stop named sessions immediately (`Active assignments: 0`), and report CU cost in cents/dollars. |

## Applying the guide

- If the agent's skill picker omits a match, open its `SKILL.md` directly from the local paths below. Pick skills by the work each phase requires. A new landing page can use `copywriting` for the message, `frontend-design` for the visual direction, and `agent-browser` for browser QA.
- Follow the user's brief and the project's conventions. A skill adds its method and checks. It grants no permission to publish, send, deploy, spend credits or use credentials. Prefer an installed or project-approved runtime. If a relevant skill or tool is unavailable, continue with the closest authorized option and state the limitation when it affects the result.
- Include **Skills to load first** with names and readable local paths in briefs for Antigravity, Codex, Claude Code, Hermes or other workers. Ask the worker to state which skill it applied and include the applicable acceptance checks. For a worker on another machine, include the upstream source and relevant constraints in the brief.

## Local files

- Shared skill folders are in `~/.agents/skills/<name>/`. Claude Code uses `~/.claude/skills/`, Antigravity app and CLI share `~/.gemini/config/skills/`, and Hermes uses `~/.hermes/skills/`. Most entries point to the shared copy. Claude Code keeps its existing three design copies.
- Supplemental skills are available on demand at `~/.agents/skill-packs/marketing/<skill>/SKILL.md`, `~/.agents/skill-packs/pocock-engineering/<skill>/SKILL.md`, and `~/.agents/skill-packs/pocock-productivity/<skill>/SKILL.md`.
- `agent-browser` is installed in `~/.local/bin/agent-browser`. Use that path if the host lacks the command on its PATH. `last30days` needs Python 3.12 or newer. Video runtimes, renders and generation providers are selected in the individual project's workflow.

## Upstream sources

| Pack | Reviewed source | Installed entry point |
|---|---|---|
| Anthropic frontend design | [e4bb5d96](https://github.com/anthropics/skills/tree/e4bb5d960d87126ff3b3a8af1a104b7db67560ba) | frontend-design (official Claude Code copy and existing shared variant) |
| UI/UX Pro Max | [3442615d](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/3442615dcc7dcb3f70a1c9f69d5c287f37db023e) | ui-ux-pro-max (existing shared copy) |
| Impeccable | [2fc5e145](https://github.com/pbakaus/impeccable/tree/2fc5e1459efbbf06d92c7306517c286bf12490cf) | impeccable (existing shared copy) |
| HyperFrames | [94336f7b](https://github.com/heygen-com/hyperframes/tree/94336f7bf1cec9d07e66fecfad20737fddc34d50) | hyperframes and eight related skills |
| Remotion | [a3f4098a](https://github.com/remotion-dev/skills/tree/a3f4098a2afd0e13f6a6f8c8760e275f75457ea9) | remotion-best-practices and 13 related skills |
| Marketing Skills | [2bf95edb](https://github.com/coreyhaines31/marketingskills/tree/2bf95edb4ebd37198ab7fd18b99ba95c2145ec64) | 16 primary skills and full on-demand pack |
| Matt Pocock Skills | [6f7f7831](https://github.com/mattpocock/skills/tree/6f7f7831a625f040a8e06a0e7954826b87ce775a) | 6 primary skills and on-demand engineering and productivity packs |
| Agent Browser | [a67ba089](https://github.com/vercel-labs/agent-browser/tree/a67ba089fec5fbfec07346aebad11666463d9799) | agent-browser, version 0.45.0 runtime |
| Last30Days | [ed7ec675](https://github.com/mvanhorn/last30days-skill/tree/ed7ec6752b766ea3eb62239b374900764e9b5453) | last30days |
| Diagram Design | [1164be7d](https://github.com/cathrynlavery/diagram-design/tree/1164be7d275134ffa79c2ce91bd2b716e356cba4) | diagram-design |
