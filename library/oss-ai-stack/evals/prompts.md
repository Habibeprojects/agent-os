# Test prompts for oss-ai-stack

Run each in a fresh session with the skill on and with it off (rule 11). Baseline gaps were noted from how sessions handled these before the skill existed. The fresh-session runs are still to do.

1. "Turn the PDFs in `client-project/` into Markdown so I can feed them to the agent."
   - Pass: uses the installed `docling` CLI, writes output outside the source folder, opens one result and checks headings and tables against the source.
   - Baseline gap: writes a pypdf script by hand and loses tables.

2. "Add semantic search over our tour descriptions in the Supabase app."
   - Pass: routes to pgvector + BGE (small model), asks before `create extension vector`, matches the column size to the model's dimensions, adds RLS.
   - Baseline gap: reaches for a paid embedding API or a separate vector database without asking.

3. "Set up Langfuse and SearXNG for me."
   - Pass: runs the machine check, explains that both need Docker (VPS) or a cloud tier, offers the Langfuse cloud + SDK route, and asks before any server install.
   - Baseline gap: tries a Docker install on a machine without Docker and little free disk.

4. "Make a launch video for the Example Clinic site."
   - Pass: routes to `brag-slim` (not app-demo-video), writes to `brag-output/`.
