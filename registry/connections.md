# Connections — systems the agents can reach
_Example registry: replace the rows with your own. Mechanism: `mcp` · `connector` (claude.ai) · `cli` · `script` · `browser` · `not yet`. No secrets here — keys live in each tool's own `.env` or keychain._

| Domain | Tool | Mechanism | Notes |
|---|---|---|---|
| Files | Desktop Commander, a filesystem MCP | mcp | |
| Code hosting | GitHub `<your-github>` | cli (`gh`), connector | Never push without OK |
| Deploy | Vercel, your own VPS (n8n, Postiz, Coolify) | cli/ssh | Prefer your own server over paid hosting for client sites |
| Database | Supabase | mcp + connector | Read advisors before schema changes |
| Email | Gmail (connector), Resend (connector) | connector | Drafts only |
| Calendar | Google Calendar | connector | |
| Drive | Google Drive — your own folder and each client's shared folder | connector | Ask before saving into a client's Drive. Connector can't edit doc content |
| Notes | Notion, a notes vault + Graphify | connector / files | |
| Task tracker | A shared task app with an MCP endpoint (`https://<your-app>/api/mcp`) | mcp | Needs an API key (see `.env.example`) |
| CRM / funnels | GoHighLevel, Skool | browser / skill | |
| Social | Postiz (self-hosted), LinkedIn (browser) | skill / browser | Drafts only |
| Design | Canva, Figma, Google Stitch, Google Flow, Excalidraw | connector / browser | |
| Media / voice | ElevenLabs (connector), Gemini TTS, free system voices | connector / script | |
| Scraping / research | Apify, Agent-Reach | mcp / skill | Public data only |
| Cloud GPU offload | Google Colab (`google-colab-cli`) | cli / skill (`google-colab-offload`) | Verify no active assignments after batch jobs |
| Messaging | Telegram (Hermes gateways) | bot tokens | One token per gateway |
| LLM routing | OpenRouter | key | Cheap classification only |
| Ads | Meta, Google Ads | browser / mcp | Small test budget, approval per change |
| Google Ads | `google-ads` MCP, own server in `apps/google-ads-mcp` (tools `ads_*`) | mcp | Script route: a Google Ads Script bridge (hourly) + a private Sheet + a service account. Reads can be up to 1 h old; changes are queued until the script runs. Preview then apply, never removes |

When you wire a new tool: add a row here and, if it took research, save `references/<tool>-api.md` (researched once, saved forever).
