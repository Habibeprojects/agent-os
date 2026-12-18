# Setup recipes

Always confirm the install line against the repo README before running (Step 2 in SKILL.md). "VPS" means a Linux box with Docker, for example a VPS you own (patch it first).

## Contents
- MinerU
- FlagEmbedding (BGE)
- pgvector (Supabase)
- Langfuse
- Dify
- Onyx
- SearXNG
- Caddy
- docker-volume-backup
- IBM ContextForge
- MiroFish
- LearnHouse
- Glide Data Grid
- brag (full plugin)

## MinerU
Repo: opendatalab/MinerU (custom license). Use only when Docling's output is poor.
- Local (needs about 10 GB for torch plus models, so not on a small laptop): `uv tool install "mineru[core]"`, then `mineru -p in.pdf -o out/`.
- Cloud API at mineru.net: needs the user's token, and they must say yes before you use it. Never paste client PHI into it.
- Smoke test: convert one 2-page PDF and check that headings and one table survive.

## FlagEmbedding (BGE)
Repo: FlagOpen/FlagEmbedding (MIT). Install inside the project venv, not globally: `pip install -U FlagEmbedding`.
```python
from FlagEmbedding import FlagModel, FlagReranker
emb = FlagModel("BAAI/bge-small-en-v1.5", use_fp16=False)   # CPU: fp16 off
vecs = emb.encode(["first passage", "second passage"])       # 384 dims
rr = FlagReranker("BAAI/bge-reranker-base", use_fp16=False)
score = rr.compute_score(["query", "passage"])
```
- Pick by size: `bge-small-en-v1.5` (~130 MB, 384 dims), `bge-base-en-v1.5` (768), `bge-m3` (~2.3 GB, 1024 dims, multilingual: French and Arabic). On a small machine, use bge-m3 only after freeing disk space.
- Models land in the Hugging Face cache (`~/.cache/huggingface`). Set `HF_HOME` to another drive if C: is tight.
- The vector column size must equal the model's dimensions.

## pgvector (Supabase)
Already shipped by Supabase as the `vector` extension. Schema change on a live project, so ask the user first, then apply it as a migration (Supabase MCP `apply_migration`):
```sql
create extension if not exists vector with schema extensions;
create table documents (id bigserial primary key, content text, embedding extensions.vector(384));
create index on documents using hnsw (embedding extensions.vector_cosine_ops);
-- query: order by embedding <=> $1 limit 5
```
Add RLS policies like every other table. Smoke test: insert 3 rows, run a nearest-neighbour query, and check the closest row is the expected one.

## Langfuse
Repo: langfuse/langfuse (MIT core plus an `ee/` folder).
- Fastest: cloud.langfuse.com Hobby tier. The user creates the project and keys themselves; keys go in the project's `.env`, never in chat.
- SDK: `pip install langfuse` or `npm i langfuse`. Env: `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_HOST`.
- Self-host: `git clone https://github.com/langfuse/langfuse && docker compose up -d` on a VPS (Postgres, ClickHouse, Redis and S3-compatible storage). Check the docs for current RAM sizing first.
- Smoke test: one traced LLM call shows up in the Traces view with input, output, tokens and cost.

## Dify
Repo: langgenius/dify (modified Apache license: no multi-tenant SaaS resale and no removing the branding without a commercial licence).
- VPS: `git clone https://github.com/langgenius/dify && cd dify/docker && cp .env.example .env && docker compose up -d`. Then open `/install` to create the admin account (the user does this themselves).
- Minimum about 2 vCPU and 4 GB RAM. Put Caddy in front for HTTPS.
- Smoke test: a one-node chat app answers through its published API.

## Onyx
Repo: onyx-dot-app/onyx (MIT community edition plus a proprietary EE folder). Heavy: several containers including a search index. VPS only, check the docs for sizing. Connectors (Drive, Slack and so on) need OAuth set up by the user. Smoke test: index one Drive folder, then ask a question it can only answer from that folder.

## SearXNG
Repo: searxng/searxng (AGPL-3.0). VPS via the `searxng/searxng-docker` compose.
- In `settings.yml`: add `json` under `search.formats`, set a random `server.secret_key`, keep `limiter: true`.
- Keep it private: bind to localhost or Tailscale, or put Caddy with basic auth in front. Never run it as an open public instance.
- Call it: `curl "$SEARXNG_URL/search?q=riad+marrakech&format=json"`.
- Smoke test: the JSON has `results` with more than 0 entries from at least 2 engines.

## Caddy
Repo: caddyserver/caddy (Apache-2.0).
- VPS: install from the official apt repo; Windows: `winget install CaddyServer.Caddy`.
- `Caddyfile`:
```
dify.example.com {
    reverse_proxy localhost:8080
}
```
- DNS A record must point at the VPS and ports 80 and 443 must be open. Then `caddy reload`.
- Smoke test: `curl -I https://dify.example.com` returns 200 with a valid certificate.

## docker-volume-backup
Repo: offen/docker-volume-backup (MPL-2.0). For the n8n and Postiz volumes on the VPS. Add a service to the existing compose file:
```yaml
backup:
  image: offen/docker-volume-backup:v2
  environment:
    BACKUP_CRON_EXPRESSION: "0 3 * * *"
    BACKUP_RETENTION_DAYS: "14"
    # plus the AWS_S3_* / WEBDAV_* / SSH_* / DROPBOX_* vars for the target
  volumes:
    - n8n_data:/backup/n8n:ro
    - /var/run/docker.sock:/var/run/docker.sock:ro
```
Label containers with `docker-volume-backup.stop-during-backup=true` for consistent copies. Smoke test: `docker compose exec backup backup`, then restore that archive into a scratch volume and check the files open. A backup is not set up until a restore works.

## IBM ContextForge
Repo: IBM/mcp-context-forge (Apache-2.0). PyPI `mcp-contextforge-gateway` (check the current version). Runs without Docker on SQLite:
```bash
uvx --from mcp-contextforge-gateway mcpgateway --host 127.0.0.1 --port 4444
```
- Set `JWT_SECRET_KEY` and the admin login vars through env (generate test values and keep them in a local `.env`). Check the README for current variable names.
- Use it when one endpoint must serve many MCP servers to several agents (for example sharing tools across a team's agents), with auth and logs. Ask the user before pointing Claude's MCP config at it.
- Smoke test: register one MCP server in the admin UI, then list its tools through the gateway.

## MiroFish
Repo: 666ghj/MiroFish (AGPL-3.0). Python backend plus Vue frontend. Needs an OpenAI-compatible LLM key and a Zep Cloud key. Each simulation spins up many agents, so token cost adds up: give the user an estimate and get their yes first. Use it for "how will this audience react to this offer, price or post" questions. Treat the result as a scenario, not a forecast.

## LearnHouse
Repo: learnhouse/learnhouse (AGPL-3.0). A self-hosted LMS (courses, assignments, discussions). For a community course business it would be a reference or a future move away from a hosted platform, not a quick install. VPS + Docker. Smoke test: create a course with one lesson and open it as a student.

## Glide Data Grid
Repo: glideapps/glide-data-grid (MIT). npm `@glideapps/glide-data-grid` 6.0.3.
```bash
npm i @glideapps/glide-data-grid
```
Import `@glideapps/glide-data-grid/dist/index.css`. It is canvas-based, so render it client-only in Next.js (`dynamic(..., { ssr: false })`) and add a portal div for the overlay editor. Fits large CRM or lead tables; for small tables a plain HTML table or shadcn table is simpler.

## brag (full plugin)
`brag-slim` is already installed and is what runs on Opus 5.5. The full Hyperframes version: `/plugin marketplace add latent-spaces/brag` then `/plugin install brag@brag` from an interactive `claude` terminal. Only needed for `/brag --full` or `--voice` (Kokoro narration).
