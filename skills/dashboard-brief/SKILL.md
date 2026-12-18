---
name: dashboard-brief
description: Plans and builds a dashboard with the five pillars — why (decisions it supports), where (all data sources), what (few metrics), how (layout rules, three layouts first) and when (refresh) — for the owner's own numbers or as a paid deliverable for a client such as a guesthouse or agency. Use when the owner says "dashboard", "KPI page", "tracker", "show my numbers", "command centre widget", or a client asks for reporting.
---
# dashboard-brief
**Client data stays with the client.** No patient or sensitive personal data. Ask before connecting a client account.

1. **Why** — one sentence goal. Type: operational (daily action) / strategic (direction) / analytical (why something happened). List the 1–3 decisions it must support and who looks at it.
2. **Where** — list every source (sheets, Stripe, GA4, Supabase, CRM, Hermes outputs). Connect all first (via `connect-app`), trim later. An app with no connector → CLI or API script.
3. **What** — ≤ 7 metrics. Each: name · formula · source · target · "so what" line.
4. **How** — show **3 layouts** as quick sketches before building. Rules: biggest number top-left · one line under each metric saying what it means · no 3D, gauges, neon or pies with many slices · first screen fits without scrolling · brand book colours.
5. **When** — just the owner: compute fresh when opened. A team or client: store data + scheduled refresh (`routine-designer`).
6. Build (Claude Dashboard artifact, or an HTML page in `apps/` or the client's project). Check every number against its source once. Wrong → fix the formula, go back to 6.
7. Register in `registry/connections.md` (sources) and `artifacts/INDEX.md`.
