# LibreGet playbook (for Claude Code, Codex, Antigravity, Hermes)

Repo: https://github.com/OpenSelena/libreget (GPL-3.0, ~7.7k stars, created 2026-07). Desktop app (Tauri/Rust) with 158 local tools, a 37-tool MCP server, and a Claude Code plugin.
Status: optional tool. Install only with the owner's OK. Source: its README.

## When an agent should reach for it

### Find clients and research competitors (your own business, client accounts, agency leads)
| Need | LibreGet tool | Use for |
|---|---|---|
| How a competitor's Instagram performs | Instagram > Profile analytics, Compare profiles (up to 6) | Engagement rate, best days/hours, top posts, hashtags. Benchmark competitors in your market before an ad or a pitch. |
| What people search | Instagram > Hashtag explorer, Pinterest > Keyword ideas | Post/ad angles, SEO keywords, related hashtags. |
| People asking for a service right now | X > Advanced search, Profile X-ray | Find "looking for a web designer / desert tour" posts and see when an account is active. |
| Who is interested in a topic | Instagram > Export comments, Who liked | Research audience language and objections for ad copy. |
| Back up inspiration | Pinterest > Board backup, Color palette | Moodboards for landing pages and ads. |

### Viral content production (reels, clips, promos)
| Need | LibreGet tool |
|---|---|
| Captions | Speech > Transcribe (whisper.cpp, Metal on Mac), Video > Convert subtitles (burn in) |
| Tighter clips | Video > Cut silence, Cut a clip, Compress to a size, Video to GIF |
| Voice | Speech > Text to speech (Edge voices, free), Dub from subtitles (beta) |
| Sound quality | Audio > Normalize loudness, Remove noise |
| Idea mining | YouTube > Comments and chapters, Real thumbnail, Metadata |
| Captions in other languages | Speech > Translate subtitles (keeps timing) |

### Save tokens and time
- Claude Code plugin, no desktop app needed:
  - `/libreget:research <url>`: a video becomes a Markdown note with [mm:ss] references. Read the note instead of the raw transcript.
  - `/libreget:transcribe`, `/libreget:fetch`, `/libreget:doctor`
- PDF > PDF to Markdown: clean Markdown for agents, much cheaper than raw PDF text.
- AI > Compare prices and AI spending: check model cost before a big run.
- MCP server: Tools > AI > MCP server. 37 tools on a local bridge with a token. It ships config snippets for Claude Code, Claude Desktop and Cursor. Codex and Antigravity can use the same MCP config.

### Learning
Courses plugin (only courses the owner owns), Translate subtitles / bilingual subtitles, Google Docs and SlideShare to PDF, Reddit > Archive thread. Save takeaways to your notes vault.

## Hard rules for agents
- **Install only with the owner's OK.** The Mac build is unsigned. Opening it means running `xattr -cr` + an ad-hoc `codesign`. That is the owner's call.
- **Instagram/X tools use the owner's own logged-in session.** Read-only research is fine. Do NOT use Unfollow, Remove fans, Publish or Schedule automation on business accounts: Meta and X ban automated actions, and a lost business account costs more than it saves. Publishing stays manual, the same rule as every other posting workflow.
- Use public data only. No private accounts, no scraping people to message them in bulk.
- Third-party video you download is for research and drafts. Publishing someone else's footage needs their permission.
- Client work: no sensitive personal data, and every post needs the client's approval.
- Cheaper overlaps already installed: yt-dlp, ffmpeg, mlx-whisper, Agent-Reach. If one of these already does the job, use it and skip LibreGet.
