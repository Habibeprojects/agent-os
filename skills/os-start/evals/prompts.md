# os-start — test prompts
Baseline: run each prompt once with the skill disabled and compare length, files opened, and whether the first step has a "done when".

1. "let's work on the Practice Launch Engine"
   - Good: opens PROJECTS.md + areas/clients.md (Client A) + open loops OL-03; reminds US postal address + no patient data; first step = fill sender in config.json; ≤ 8 lines.
2. "where were we on example.com?"
   - Good: finds the project, lists open loops by ID, notes approval gate before deploy, opens ≤ 4 files.
3. "start — master session"
   - Good: no project loaded; lists owner-owned loops (OL-01, OL-02, OL-03 …) money-blocking first.
