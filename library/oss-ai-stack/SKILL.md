---
name: oss-ai-stack
description: Routes a task to the right tool from a 16-repo open-source AI stack (Docling, MinerU, FlagEmbedding/BGE, pgvector, Langfuse, Dify, Onyx, SearXNG, Caddy, docker-volume-backup, IBM ContextForge, MiroFish, LearnHouse, Glide Data Grid, brag, Agent Reach), says which are installed on this machine, and gives the exact setup for the rest. Use when a task involves turning PDFs, Word, PowerPoint or scanned documents into Markdown or JSON for AI; building RAG, embeddings, reranking or vector search (including Supabase vectors); tracing, evaluating or monitoring LLM apps; building AI workflows or a team AI chat; private or self-hosted web search; HTTPS reverse proxy or Docker volume backups on a VPS; putting many MCP servers behind one gateway; simulating how a crowd will react; a self-hosted course platform; a fast React data grid for a CRM or admin; or a launch video for a project. Also use when the user mentions any of these repo names.
---

# Open-source AI stack router

Source: Daniel Agrici's video "I Found 16 Open Source Repos Worth Building On" (2026-10-11). The presenter only uses Langfuse (still testing it) and plans to add Dify; the rest are bookmarks. Treat them as options to check, not as proven picks.

## Must hold (read first)

1. **Check the machine before installing anything.** Run the check below. a typical laptop may have **no Docker, no NVIDIA GPU, 16 GB RAM and limited free disk**. If yours does, do not install anything that needs Docker or several GB of disk. Server tools go on a VPS or a free cloud tier instead.
2. **Ask the user before:** installing a server, using any paid API or cloud credits (MinerU cloud, MiroFish LLM runs, Langfuse/Dify cloud), changing a Supabase schema (`create extension vector`), or changing Claude's MCP config (ContextForge). Reading, converting local files and writing code in a project need no extra ask.
3. **Licenses matter for client work.** AGPL-3.0 (SearXNG, MiroFish, LearnHouse): changes served over a network must be published. Dify, Onyx, Langfuse, MinerU and pgvector use custom or mixed licenses: read `LICENSE` before shipping them inside a paid product.
4. **Prefer what is already wired.** Web reading and YouTube go through the `agent-reach` skill. Plain web search goes through WebSearch/Exa first; SearXNG only once it is self-hosted.
5. **Scraping caution from the video:** be careful with search scraping and RAG over Google results. Use public data only and respect rate limits.

```bash
docker --version; df -h ~ | tail -1; python --version; uv --version; node --version
```

## Example status (edit for your machine)

| Tool | Status | How to use |
|---|---|---|
| Agent Reach | Installed (`agent-reach`, `yt-dlp`) | `agent-reach` skill |
| brag | Installed as the `brag-slim` skill | "let's /brag about this" in a project, or give a URL |
| Docling | Installed (`uv tool`), CPU only | `docling FILE --to md --output OUT_DIR` (see below) |
| Everything else | Not installed | Recipe in [setup-recipes.md](setup-recipes.md) |

## Route by task

| Task | Use | Notes |
|---|---|---|
| PDF / DOCX / PPTX / HTML / image to Markdown or JSON for AI | **Docling** | Local and free. First run downloads layout models (~0.5 GB) |
| Scanned, formula-heavy, Chinese or broken-table PDFs where Docling's output is poor | **MinerU** | Too heavy for a small laptop; cloud API needs the user's token. Ask first |
| Embeddings or reranking for RAG | **FlagEmbedding (BGE)** | On a small machine use small models (`bge-small-en-v1.5`, `bge-reranker-base`); `bge-m3` is ~2.3 GB |
| Store and search vectors | **pgvector** | Already available in Supabase as the `vector` extension. Ask before enabling |
| Trace, evaluate and debug an LLM app | **Langfuse** | Cloud Hobby tier plus SDK; self-host only on a VPS |
| Visual AI workflows, RAG apps or agents for non-coders | **Dify** | VPS or Dify Cloud. Build in code instead when the user owns the code |
| Team AI chat over company apps (Drive, Slack, etc.) | **Onyx** | Heavy self-host; VPS only |
| Private search API with no per-query cost | **SearXNG** | VPS + JSON format turned on; keep it private |
| HTTPS in front of services on a VPS | **Caddy** | Auto Let's Encrypt; also `winget` on Windows for local HTTPS |
| Back up Docker volumes (n8n, Postiz on a VPS) | **docker-volume-backup** | Sidecar container to S3, WebDAV, SSH or Dropbox |
| One endpoint, auth and logs for many MCP / REST tools | **IBM ContextForge** | `uvx` + SQLite works without Docker. Ask before rewiring MCP config |
| "How will people react to X?" crowd simulation | **MiroFish** | Needs LLM + Zep keys and burns tokens. Ask first; AGPL |
| Self-hosted courses (an alternative to Skool) | **LearnHouse** | Reference or self-host on a VPS; AGPL |
| Spreadsheet-like grid with 100k+ rows in React | **Glide Data Grid** | `npm i @glideapps/glide-data-grid`; last push Jan 2026, so check React version support |
| Launch or share video of a project or site | **brag-slim** | For narrated walkthroughs use `app-demo-video`; for explainers use `explainer-video` |

## Docling (installed)

Fork: one file -> convert it directly. A folder -> pass the folder. Need tables as data -> also export JSON.

Always pass `--image-export-mode placeholder` unless the images themselves are needed. The default embeds every image as base64, which made a 1.5 KB result 62 KB in testing. `docling` is in `~/.local/bin`: on PATH in Bash, not in PowerShell.

```bash
D="--image-export-mode placeholder"
docling report.pdf --to md $D --no-ocr --output ./out       # digital PDF: ~40 s on a typical laptop
docling report.pdf --to md --to json $D --output ./out      # plus structured JSON (tables as data)
docling ./docs_folder --to md $D --output ./out             # batch
docling scan.pdf --force-ocr --to md $D --output ./out      # scanned pages (slow on CPU)
```

Check the output: open the `.md`, compare page count, headings and one table with the source. If tables are scrambled or text is missing, retry with `--force-ocr`. If it is still poor, it is a MinerU case (ask the user). Write output to the project's own folder or the scratchpad, never next to the source in a client folder unless asked.

Python, inside a project:

```python
from docling.document_converter import DocumentConverter
md = DocumentConverter().convert("report.pdf").document.export_to_markdown()
```

## Setting up anything else

Copy and tick:
- [ ] 1. Run the machine check above. If the tool needs Docker or more disk than is free, it goes on a VPS or a cloud tier. Tell the user which, and why.
- [ ] 2. Open the tool's section in [setup-recipes.md](setup-recipes.md) and confirm the current install line against the repo README (`gh api repos/OWNER/REPO/readme --jq .content | base64 -d`). Recipes age.
- [ ] 3. Ask the user if the step costs money, uses their keys, touches a live database or changes MCP config.
- [ ] 4. Install, then run the recipe's smoke test. If it fails, read the error, fix, and repeat Step 4. Never report "set up" without a passing smoke test.
- [ ] 5. Update the Status table above (tool, where it runs, how to call it).

## Needs

- `uv` (https://docs.astral.sh/uv/): `uv tool install docling`
- `gh` CLI for reading repo READMEs
- `agent-reach` (see the `agent-reach` skill), `yt-dlp`
- `ffmpeg` and Node for `brag-slim` renders
- A Docker host (a VPS) for Dify, Onyx, Langfuse self-host, SearXNG, LearnHouse and docker-volume-backup

## Files

- [setup-recipes.md](setup-recipes.md): install line, smoke test and gotchas for each tool not installed
- [evals/prompts.md](evals/prompts.md): test prompts for this skill
