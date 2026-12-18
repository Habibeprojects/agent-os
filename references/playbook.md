# Playbook — how to get more from Claude and the other agents
_What top practitioners converge on (Anthropic docs, the AGENTS.md / Agent Skills open standards, AIS-OS, community courses), applied to a solo operator's setup. Sources at the bottom._

## The 12 changes that matter most for the owner
1. **One source of truth.** AGENTS.md is the cross-tool standard (Codex, Cursor, Copilot, Gemini CLI, Jules, Windsurf, Devin… now Claude Code too). Keep tool files as one-line pointers. → done in this repo; run `python scripts/os.py install` so global configs point here too.
2. **Keep the always-loaded file short (<200 lines).** Long CLAUDE.md files get ignored. Put details in files the agent opens on demand (progressive disclosure). → AGENTS.md is ~60 lines + a map.
3. **Fewer, sharper skills.** Only the skill *name + description* is always loaded; 160 skills ≈ thousands of tokens every session and more mis-triggers. Archive overlaps (many SEO skills, duplicate code-graph skills, several business mentors).
4. **Put rules where they are enforced.** Advice in CLAUDE.md is a wish; hooks and permission deny-rules are guarantees. Add deny rules for `.env*`, `git push`, `rm -rf`, Drive writes.
5. **Define "done" in every prompt.** Audits often find multi-job prompts with no finish line. Template: *Goal · Done when · Don't touch · Verify by · Ask me before*.
6. **Close loops before opening new ones.** Repeated audits with the same items still open waste time. `os-audit` now reviews `memory/open-loops.md` first.
7. **Route by model.** Haiku/Flash for fixed steps, Sonnet/Codex for builds, Opus for architecture and final review. Pin in skill frontmatter.
8. **Plan → parallel → review.** Claude Code plans and splits; Codex/`agy` each take a worktree; Claude reviews and integrates. Never merge unreviewed.
9. **Small contexts.** One project per session, `/clear` between unrelated tasks, subagents for wide searches, compaction rule (keep decisions, paths, TODOs, approvals).
10. **Passive, capped routines.** Message only on change/error/decision; cap runs and cost; run when the computer is on or on a VPS.
11. **Selling is the bottleneck, not tooling.** Every new system should cut time between "lead" and "paid". If it doesn't, it waits. Weekly scoreboard in `context/priorities.md`.
12. **Treat instruction files as attack surface.** A planted AGENTS.md or skill can steer agents. Only install skills you've read; keep your own fork private if it holds client data; review diffs to AGENTS.md.

## Prompt template (copy this)
```
Goal: <one sentence>
Context: read AGENTS.md, then <project>/CLAUDE.md
Done when: <observable result + how you'll prove it>
Don't touch: <files, accounts, client folders>
Verify by: <tests / build / screenshot / live check>
Ask me before: commit · push · deploy · send · spend · Drive
At the end: run os-close
```

## Weekly rhythm (30 min total)
- **Mon** — `os-start` → set the week in `context/priorities.md` (3 outcomes max).
- **Daily** — `proof-log` line (BUILT / LEARNED / NEXT).
- **Fri** — `os-audit` (loops first) + Hermes routine scout report → `level-up` picks ONE improvement.

## Sources
- Anthropic — Best practices for Claude Code: https://code.claude.com/docs/en/best-practices · Extend Claude Code: https://code.claude.com/docs/en/features-overview
- Anthropic — Equipping agents for the real world with Agent Skills (progressive disclosure; open standard since 2025-12-18): https://claude.com/blog/equipping-agents-for-the-real-world-with-agent-skills
- Agent Skills best practices (Gemini CLI docs): https://geminicli.com/docs/cli/skills-best-practices/
- AGENTS.md as cross-tool standard under the Linux Foundation's Agentic AI Foundation: https://www.tembo.io/blog/agents-md · https://codex.danielvaughan.com/2026/06/05/agentic-ai-foundation-agents-md-mcp-linux-foundation-codex-cli-developers/ · security angle: https://neuraltrust.ai/blog/agents-md
- AIS-OS (Nate Herk): https://github.com/nateherkai/AIS-OS

**Applied in:** `AGENTS.md`, `CLAUDE.md`, `scripts/os.py`, `scripts/hooks/os_guard.py`, `memory/open-loops.md`, `context/priorities.md`.
